import { afterEach, describe, expect, it, vi } from 'vitest'
import FirmwareController from './FirmwareController'

const engines: FirmwareController[] = []
afterEach(() => { engines.splice(0).forEach(engine => engine.$destroy()); vi.restoreAllMocks() })

describe('firmware operation confirmation', () => {
  it('reviews a server-bound wizard flash once and sends its one-use token', async () => {
    const core = new FirmwareController(); engines.push(core)
    vi.spyOn(core, 'printerIsPrinting', 'get').mockReturnValue(false)
    core.status = { devices: [{ id: 'dfu_001_011_2e8a_0003', transport: 'dfu', usb_device: { vid_pid: '2e8a:0003' } }],
      profile_catalog: [{ id: 'erb', vendor: 'FYSETC', name: 'ERB', supports_dfu: true, verification: { ready: true, reasons: [] },
        settings: { klipper: { processor: 'RP2040', architecture: 'rp2040' }, katapult: { communication: 'canbus' } },
        initial_flash: { boot_vid_pid: '2e8a:0003' }, targets: [{ kind: 'katapult', communication: 'canbus', label: 'Katapult (CAN)' }] }] }
    core.wizardProfileId = 'erb'; core.wizardTarget = 'katapult:canbus'; core.wizardDeviceId = 'dfu_001_011_2e8a_0003'
    core.wizardScanned = true
    const bodies: Record<string, unknown>[] = []
    vi.spyOn(core, 'mcuFetch').mockImplementation(async (path, init) => {
      if (path.endsWith('/protocol')) return new Response(JSON.stringify({ result: { api_version: 2 } }))
      const body = JSON.parse(String(init?.body)); bodies.push(body)
      return new Response(JSON.stringify({ result: body.confirmation_token ? { status: 'queued', job_id: 'job' } :
        { status: 'confirmation_required', confirmation_token: 'one-use', summary: 'Server plan' } }))
    })
    const review = vi.spyOn(core, 'confirmAction').mockResolvedValue(true)
    vi.spyOn(core, 'openOperation').mockImplementation(() => {})
    vi.spyOn(core, 'startProgressRefresh').mockImplementation(() => {})
    vi.spyOn(core, 'refreshOperation').mockResolvedValue()
    await core.flashFromWizard()
    expect(review).toHaveBeenCalledOnce()
    expect(bodies).toHaveLength(2)
    expect(bodies[0].confirmation_token).toBeUndefined()
    expect(bodies[1].confirmation_token).toBe('one-use')
    expect(bodies[1].device_id).toBe('dfu_001_011_2e8a_0003')
  })
})
