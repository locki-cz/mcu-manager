import { afterEach, describe, expect, it, vi } from 'vitest'
import McuEngine from './services/FirmwareController'

const engines: InstanceType<typeof McuEngine>[] = []
afterEach(() => { engines.splice(0).forEach(engine => engine.$destroy()); vi.restoreAllMocks() })

describe('bulk updater preference and profile fallback', () => {
  it('shows preparation while planning and submitting the confirmed batch', async () => {
    const { engine } = setup()
    let resolvePlan!: (value: any) => void
    let resolveStart!: (value: any) => void
    vi.spyOn(engine, 'fetchApi').mockImplementationOnce(() => new Promise(resolve => { resolvePlan = resolve }))
      .mockImplementationOnce(() => new Promise(resolve => { resolveStart = resolve }))
    vi.spyOn(engine, 'startProgressRefresh').mockImplementation(() => {})
    vi.spyOn(engine, 'refreshOperation').mockResolvedValue()
    const planning = engine.openBulkReview()
    expect(engine.bulkPreparation).toBe('checking')
    resolvePlan({ status: 'confirmation_required', confirmation_token: 'token', devices: [{ id: 'ebb', engine: 'profile', version: 'old', target_version: 'new' }] })
    await planning
    expect(engine.bulkPreparation).toBe('')
    engine.updateAllConfirmed = true
    const starting = engine.updateAllWithAldis()
    expect(engine.bulkPreparation).toBe('starting')
    resolveStart({ job_id: 'job' })
    await starting
    expect(engine.bulkPreparation).toBe('')
  })
  it('updates only the selected Linux host MCU through Aldis without a board profile', async () => {
    const { engine } = setup()
    const host = { id: 'sensor_pi', transport: 'linux', serial: '/tmp/klipper_host_mcu', host_accelerometers: ['adxl345 bed'] }
    engine.status = { devices: [host] }
    engine.aldisMcus = [{ name: 'mcu sensor_pi', state: 'update_available', actions: ['update'] }]
    engine.aldisConnected = false
    expect(engine.aldisCanUpdate(host)).toBe(false)
    expect(engine.bulkUpdateCandidates).toEqual([])
    expect(engine.canUpdateLegacy(host)).toBe(false)
    engine.aldisConnected = true
    expect(engine.basicHardwareName(host)).toContain('adxl345 bed')
    expect(engine.bulkUpdateCandidates.map(row => row.id)).toEqual(['sensor_pi'])
    const agent = vi.spyOn(engine, 'mcuAgentRequest').mockResolvedValue({})
    vi.spyOn(engine, 'refreshAldisStatus').mockResolvedValue(undefined)
    await engine.updateWithAldis(host)
    expect(agent).not.toHaveBeenCalled()
    engine.singleUpdateConfirmed = true
    await engine.confirmSingleUpdate()
    expect(agent).toHaveBeenCalledWith({ agent: 'aldis', method: 'update', arguments: { mcus: ['mcu sensor_pi'] } })
  })
  it('offers bulk downgrade with Aldis and with profile fallback after host rollback', () => {
    const { engine, device } = setup()
    device.firmware_version = 'v2026.12.00-3-gabcdef12'
    engine.aldisHostVersion = 'v2026.12.00-1-gabcdef10'
    expect(engine.bulkActionLabel).toBe('Downgrade all eligible MCU')
    expect(engine.bulkUpdateCandidates.map(row => row.id)).toEqual(['ebb'])
    engine.aldisConnected = true
    engine.aldisMcus = [{ name: 'mcu ebb', state: 'current', message: 'MCU firmware is newer than host' }]
    expect(engine.aldisCanDowngrade(device)).toBe(true)
    expect(engine.bulkUpdateCandidates.map(row => row.id)).toEqual(['ebb'])
    engine.bulkPlanRows = [{ id: 'ebb', engine: 'aldis', version: device.firmware_version, target_version: engine.aldisHostVersion, allow_downgrade: true }]
    expect(engine.bulkReviewDowngrade).toBe(true)
    engine.status!.devices!.push({ ...device, id: 'older', firmware_version: 'v2026.11.00-1-gabcdef11' })
    expect(engine.bulkActionLabel).toBe('Update / downgrade eligible MCU')
    expect(engine.firmwareDirection('unknown', 'old')).toBe(0)
  })
  function setup() {
    const engine = new McuEngine(); engines.push(engine)
    const device = { id: 'ebb', firmware_version: 'old', confirmed_by_user: true, confirmed_profile: 'board', actions: { can_build: true, can_flash: true } }
    engine.status = { devices: [device, { ...device, id: 'cartographer', actions: { vendor_managed: true } }, { ...device, id: 'unconfirmed', confirmed_by_user: false }] }
    engine.aldisHostVersion = 'new'
    vi.spyOn(engine, 'printerIsPrinting', 'get').mockReturnValue(false)
    return { engine, device }
  }
  it('offers confirmed profiles without Aldis and excludes vendor/unconfirmed devices', () => {
    const { engine, device } = setup()
    expect(engine.bulkUpdateCandidates.map(row => row.id)).toEqual(['ebb'])
    expect(engine.aldisSupportLabel(device)).toContain('Aldis unavailable')
    engine.aldisConnected = true; engine.aldisMcus = [{ name: 'mcu ebb', state: 'update_available', actions: ['update'] }]
    expect(engine.aldisSupported(device)).toBe(true)
    expect(engine.aldisCanUpdate(device)).toBe(true)
  })
  it('reviews a server-bound profile batch and queues it without a browser-side Aldis request', async () => {
    const { engine } = setup()
    const fetch = vi.spyOn(engine, 'fetchApi').mockResolvedValueOnce({ status: 'confirmation_required', confirmation_token: 'bulk-plan', devices: [{ id: 'ebb', engine: 'profile', version: 'old', target_version: 'new' }] }).mockResolvedValueOnce({ job_id: 'job' })
    const agent = vi.spyOn(engine, 'mcuAgentRequest')
    vi.spyOn(engine, 'startProgressRefresh').mockImplementation(() => {})
    vi.spyOn(engine, 'refreshOperation').mockResolvedValue()
    await engine.openBulkReview()
    expect(engine.bulkReviewOpen).toBe(true)
    expect(engine.bulkPlanRows[0].engine).toBe('profile')
    expect(fetch).toHaveBeenCalledTimes(1)
    engine.updateAllConfirmed = true
    await engine.updateAllWithAldis()
    expect(JSON.parse(String(fetch.mock.calls[1][1]?.body)).confirmation_token).toBe('bulk-plan')
    expect(engine.operationKind).toBe('bulk')
    expect(agent).not.toHaveBeenCalled()
  })
  it('excludes adapters even when Aldis offers an update and build actions are true', () => {
    const { engine, device } = setup()
    engine.status!.profile_catalog = [{ id: 'board', category: 'adapter' }]
    engine.aldisConnected = true
    engine.aldisMcus = [{ name: 'mcu ebb', state: 'update_available', actions: ['update'] }]
    expect(engine.aldisCanUpdate(device)).toBe(false)
    expect(engine.canUpdateLegacy(device)).toBe(false)
    expect(engine.bulkUpdateCandidates).toEqual([])
    expect(engine.hardwareProfileOptions(device)).toEqual([])
  })
  it('does not send SD-card, BOOTSEL-only CAN or vendor-tool targets to Aldis bulk update', () => {
    const { engine, device } = setup()
    device.actions = { ...device.actions, manual_flash_only: true } as typeof device.actions
    engine.aldisConnected = true
    engine.aldisMcus = [{ name: 'mcu ebb', state: 'update_available', actions: ['update'] }]
    expect(engine.aldisCanUpdate(device)).toBe(false)
    expect(engine.canUpdateLegacy(device)).toBe(false)
    expect(engine.bulkUpdateCandidates).toEqual([])
    expect(engine.aldisSupportLabel(device)).toContain('Manual flashing required')
    expect(engine.aldisSupported(device)).toBe(false)
  })
})
