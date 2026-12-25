import { afterEach, describe, expect, it, vi } from 'vitest'
import McuEngine from './services/FirmwareController'

const engines: InstanceType<typeof McuEngine>[] = []
afterEach(() => engines.splice(0).forEach(engine => engine.$destroy()))

describe('Cartographer hardware identity', () => {
  function setup(transport: string) {
    const engine = new McuEngine()
    engines.push(engine)
    const profile = (id: string, mode: string) => ({ id, name: id, chips: ['stm32g431xx'], transports: [mode],
      verification: { ready: false, reasons: ['Not a local Klipper build'] },
      settings: { update_method: 'cartographer_prebuilt_bin' } })
    engine.status = { profile_catalog: [profile('cartographer_can', 'can'), profile('cartographer_usb', 'usb'),
      { id: 'unrelated', verification: { ready: true, reasons: [] } } ] }
    const device = { id: 'probe', transport, detected_chip: 'stm32g431xx', vendor_firmware: { manager: 'cartographer' },
      likely_profiles: [{ id: `cartographer_${transport}`, name: 'Cartographer', score: 90 }] }
    return { engine, device }
  }
  it('includes physical identity in the single backend confirmation review', async () => {
    const { engine, device } = setup('pending_can')
    Object.assign(engine, { $t: (key: string) => key })
    const probe = { ...device, canbus_uuid: 'bbbbbbbbbbbb', workflow: { conversion_id: 'test', matched_can_uuid: 'bbbbbbbbbbbb' } }
    const request = vi.spyOn(engine, 'runRequest').mockResolvedValue(undefined)
    await engine.flashCartographerUsbToCanFirmware(probe)
    expect(request).toHaveBeenCalledOnce()
    await engine.flashCartographerUsbToCanFirmware({ ...probe, canbus_uuid: 'aaaaaaaaaaaa' })
    expect(request).toHaveBeenCalledTimes(2)
    const review = engine.requestReview('/cartographer_usb_to_can', { phase: 'flash_can', canbus_uuid: 'aaaaaaaaaaaa' })
    expect(review.fields).toContainEqual({ label: 'Physical device', value: expect.stringContaining('probe you reconnected') })
  })

  for (const transport of ['can', 'usb']) {
    it(`allows explicit ${transport} identity confirmation without Klipper build settings`, () => {
      const { engine, device } = setup(transport)
      expect(engine.hardwareProfileOptions(device).map(option => option.value)).toEqual([`cartographer_${transport}`])
      expect(engine.selectedHardwareProfile(device)).toBe('')
      expect(engine.selectedHardwareProfile({ ...device, confirmed_by_user: true, confirmed_profile: `cartographer_${transport}` })).toBe(`cartographer_${transport}`)
      engine.setSelectedHardwareProfile(device, `cartographer_${transport}`)
      expect(engine.canConfirmHardwareProfile(device)).toBe(false)
      engine.setCartographerRevision(device, 'v4.1')
      expect(engine.canConfirmHardwareProfile(device)).toBe(true)
      expect(engine.hardwareProfileOptions(device)[0].label).not.toContain('needs build settings')
      engine.setSelectedHardwareProfile(device, 'unrelated')
      expect(engine.canConfirmHardwareProfile(device)).toBe(false)
    })
  }
  it('does not offer vendor profiles to a generic Klipper device or accept the wrong transport', () => {
    const { engine, device } = setup('can')
    engine.setSelectedHardwareProfile(device, 'cartographer_usb')
    expect(engine.canConfirmHardwareProfile(device)).toBe(false)
    expect(engine.hardwareProfileOptions({ ...device, vendor_firmware: undefined }).map(option => option.value)).toEqual(['unrelated'])
  })
  it('keeps every physical revision distinct and rejects an unknown selection', () => {
    const { engine, device } = setup('can')
    engine.setSelectedHardwareProfile(device, 'cartographer_can')
    for (const revision of ['v2', 'v3', 'v4.0', 'v4.1', 'v4.2']) {
      engine.setCartographerRevision(device, revision)
      expect(engine.cartographerRevision(device)).toBe(revision)
      expect(engine.canConfirmHardwareProfile(device)).toBe(true)
    }
    engine.setCartographerRevision(device, 'v5')
    expect(engine.canConfirmHardwareProfile(device)).toBe(false)
    expect(engine.cartographerRevision({ ...device, id: 'another-probe' })).toBe('')
  })
})
