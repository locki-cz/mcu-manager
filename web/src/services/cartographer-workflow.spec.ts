import { describe, expect, it } from 'vitest'
import FirmwareController from './FirmwareController'

describe('Cartographer firmware progress', () => {
  it('shows the operation for the selected transport', () => {
    const core = new FirmwareController()
    ;(core as any).$t = (key: string) => key
    const device = { id: 'cartographer_usb', transport: 'usb', vendor_firmware: { manager: 'cartographer' } } as any
    core.busyAction = 'cartographer_usb:cartographer_flash'
    expect(core.activeCartographerWorkflowSteps(device).map(step => step.label)).toEqual(['Updating USB firmware'])
    core.busyAction = 'cartographer_usb:cartographer_usb_to_can'
    expect(core.activeCartographerWorkflowSteps(device).map(step => step.key)).toContain('reconnect_can')
    core.busyAction = ''
    expect(core.activeCartographerWorkflowSteps(device)).toEqual([])
    core.$destroy()
  })
})
