import { describe, expect, it } from 'vitest'
import FirmwareController from './FirmwareController'

describe('device hardware name', () => {
  it('does not present a guessed or draft profile as the device hardware', () => {
    const core = new FirmwareController()
    core.status = { devices: [], profile_catalog: [{ id: 'ebb42', name: 'EBB42', verification: { ready: true, reasons: [] } }, { id: 'h36', name: 'FYSETC H36' }] }
    const device = { id: 'H36_combo', transport: 'can', detected_chip: 'stm32g0b1xx', likely_profiles: [{ id: 'ebb42', name: 'EBB42', score: 85 }] }
    expect(core.basicHardwareName(device)).toBe('Select correct hardware')
    core.setSelectedHardwareProfile(device, 'ebb42')
    expect(core.basicHardwareName(device)).toBe('Select correct hardware')
    expect(core.basicHardwareName({ ...device, confirmed_by_user: true, confirmed_profile: 'h36' })).toBe('FYSETC H36')
    expect(core.basicHardwareName({ id: 'host', transport: 'linux' })).toBe('Linux host MCU')
    expect(core.basicHardwareName({ id: 'dfu', transport: 'dfu', name: 'STM32 DFU' })).toBe('STM32 DFU')
    core.$destroy()
  })
})
