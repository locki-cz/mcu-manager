import { afterEach, describe, expect, it, vi } from 'vitest'
import FirmwareController from './FirmwareController'
import type { McuManagerOperationStatus } from '../types/firmware'

const engines: FirmwareController[] = []
afterEach(() => { engines.splice(0).forEach(engine => engine.$destroy()); vi.restoreAllMocks(); vi.unstubAllGlobals() })
function engine(snapshot: McuManagerOperationStatus) {
  const core = new FirmwareController(); engines.push(core)
  vi.stubGlobal('window', globalThis)
  vi.spyOn(core, 'refresh').mockResolvedValue()
  const api = vi.spyOn(core, 'fetchApi').mockResolvedValue(snapshot)
  return { core, api }
}
const job = { job_id: 'job-1', action: 'flash', device_id: 'ebb', started_at: '2026-12-11T00:00:00Z' }
describe('operation restoration and recovery boundary', () => {
  it('hides a previously finished operation on initial opening but keeps active and interrupted operations visible', async () => {
    for (const status of ['ok', 'running', 'interrupted']) {
      const { core } = engine({ job: { job_id: 'saved', action: 'bulk_update', status } })
      await core.restoreCachedOperation()
      expect(core.dismissedOperationId === 'saved').toBe(status === 'ok')
    }
  })
  it('restores bulk update steps and live log without mixing another operation', async () => {
    const steps = [{ id: '0', label: 'ebb: compiling firmware', status: 'done' }, { id: '1', label: 'mcu: flashing firmware', status: 'running' }]
    const { core, api } = engine({ job: { job_id: 'bulk-1', action: 'bulk_update', status: 'running', bulk_steps: steps, bulk_log: 'live Aldis log' } })
    await core.refreshOperation()
    expect(core.operationKind).toBe('bulk')
    expect(core.operationSteps).toEqual(steps)
    expect(core.operationText).toContain('live Aldis log')
    api.mockResolvedValueOnce({ job: { job_id: 'bulk-1', action: 'bulk_update', status: 'ok', bulk_steps: steps, bulk_log: 'completed Aldis log' } })
    await core.refreshOperation()
    expect(core.operationRunning).toBe(false)
    expect(core.operationText).toContain('completed Aldis log')
  })
  it('does not leave a started notification after a flash job', async () => {
    const { core, api } = engine({})
    api.mockResolvedValueOnce({ status: 'queued', job_id: 'job-1' })
    vi.spyOn(core, 'startProgressRefresh').mockImplementation(() => {})
    vi.spyOn(core, 'refreshOperation').mockResolvedValue()
    const toast = vi.spyOn(core, 'mcuToast')
    await core.runRequest('cartographer_flash', { id: 'cartographer' }, { firmware_version: '6.3.0' })
    expect(core.operationJobId).toBe('job-1')
    expect(toast).not.toHaveBeenCalled()
  })
  it('clears a restored busy state only after the server reports idle', async () => {
    const { core, api } = engine({ job: { ...job, status: 'running' } })
    await core.refreshOperation()
    core.resolveConfirmation(false)
    expect(core.busy).toBe(true)
    api.mockRejectedValueOnce(new Error('offline'))
    await core.refreshOperation()
    expect(core.busy).toBe(true)
    api.mockResolvedValueOnce({ status: 'idle', job: null })
    await core.refreshOperation()
    expect(core.busy).toBe(false)
    expect(core.operationRunning).toBe(false)
  })
  for (const status of ['queued', 'running', 'ok', 'failed', 'blocked', 'interrupted']) it(`restores ${status} without replaying a firmware command`, async () => {
    const { core, api } = engine({ job: { ...job, status, error: status === 'failed' ? 'Verification failed' : '' }, operation: { started_at: '2026-12-11T00:00:01Z', log_tail: 'Recorded firmware output', steps: [{ id: 'verify', label: 'Verify image', status }] } })
    await core.restoreCachedOperation()
    expect(api.mock.calls.every(([path, init]) => path.endsWith('/operation') && !init)).toBe(true)
    expect(core.operationJobId).toBe('job-1'); expect(core.operationRunning).toBe(['queued', 'running'].includes(status))
    expect(core.operationRecoveryRequired).toBe(status === 'interrupted')
    expect(core.operationText).toContain('Recorded firmware output')
  })
  it('does not associate stale output or verification steps with the current job', async () => {
    const { core } = engine({ job: { ...job, status: 'running' }, operation: { started_at: '2026-12-10T00:00:00Z', log_tail: 'OTHER DEVICE', steps: [{ id: 'verify', status: 'ok' }] } })
    await core.refreshOperation(); expect(core.operationText).not.toContain('OTHER DEVICE'); expect(core.operationSteps).toEqual([])
  })
  it('acknowledgement never retries or flashes and cancelling does not acknowledge', async () => {
    const { core, api } = engine({ job: { ...job, status: 'interrupted' } })
    await core.refreshOperation(); api.mockClear()
    const confirmation = vi.spyOn(core, 'confirmAction').mockResolvedValue(false)
    await core.acknowledgeRecovery(); expect(api).not.toHaveBeenCalled()
    confirmation.mockResolvedValue(true); await core.acknowledgeRecovery()
    expect(api.mock.calls.filter(([, init]) => init?.method === 'POST').map(([path]) => path)).toEqual(['/machine/mcu-manager/acknowledge_recovery'])
    expect(JSON.parse(String(api.mock.calls[0][1]?.body))).toEqual({ job_id: 'job-1', device_checked: true })
  })
  it('retains explicit per-device Aldis outcomes without inventing success', () => {
    const { core } = engine({}); core.operationKind = 'aldis'
    core.aldisRunResult = { mcus: [{ name: 'ebb', outcome: 'success' }, { name: 'mcu', outcome: 'failed', message: 'Reconnect failed' }, { name: 'other' }, { outcome: 'success' }] }
    expect(core.operationResults).toEqual([{ name: 'ebb', status: 'success', message: '' }, { name: 'mcu', status: 'failed', message: 'Reconnect failed' }, { name: 'other', status: 'Not reported', message: '' }])
  })
  it('does not replace the current Aldis result with an old terminal manager job', async () => {
    const { core } = engine({ job: { ...job, status: 'failed', error: 'OLD RESULT' } })
    core.operationKind = 'aldis'; core.aldisRunMessages = ['New Aldis result']; core.aldisRunResult = { outcome: 'success' }
    await core.refreshOperation()
    expect(core.operationKind).toBe('aldis'); expect(core.operationText).toBe('New Aldis result'); expect(core.operationError).not.toContain('OLD RESULT')
  })
  it('restores a finished Aldis run when no manager job is retained', async () => {
    const { core } = engine({ job: null }); core.aldisRunId = '123'; core.aldisRunResult = { outcome: 'failed' }
    await core.restoreCachedOperation()
    expect(core.operationKind).toBe('aldis'); expect(core.operationRunning).toBe(false); expect(core.operationError).toContain('Aldis reported a failed update')
  })
})


it('shows detected USB config guidance only for the current job', () => {
  const { core } = engine({})
  core.operationJobId = 'conversion'
  core.latestJob = { job_id: 'conversion', status: 'ok', result: { config_guidance: 'serial: /dev/serial/by-id/usb-Cartographer_1\nRemove canbus_uuid' } }
  expect(core.operationText).toContain('serial: /dev/serial/by-id/usb-Cartographer_1')
  expect(core.operationText).toContain('Remove canbus_uuid')
  core.operationJobId = 'another'
  expect(core.operationText).not.toContain('serial:')
})
