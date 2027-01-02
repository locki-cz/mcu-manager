import { describe, expect, it, vi } from 'vitest'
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


it('requires confirmation before cancelling a conversion', async () => {
  const confirm = vi.fn().mockReturnValueOnce(false).mockReturnValueOnce(true)
  const alert = vi.fn()
  vi.stubGlobal('window', { confirm, alert })
  const core = new FirmwareController()
  const fetch = vi.spyOn(core as any, 'fetchApi').mockResolvedValue({ status: 'ok' })
  vi.spyOn(core, 'refresh').mockResolvedValue(undefined)
  await core.cancelCartographerConversion('can_to_usb', 'id1')
  expect(fetch).not.toHaveBeenCalled()
  await core.cancelCartographerConversion('can_to_usb', 'id1')
  expect(JSON.parse((fetch.mock.calls[0][1] as any).body)).toEqual({ direction: 'can_to_usb', conversion_id: 'id1' })
  expect(confirm.mock.calls[0][0]).toContain('bootloader may already have changed')
  expect(alert).toHaveBeenCalled()
  core.$destroy()
  vi.unstubAllGlobals()
})


it('only requests USB deployer recovery for a saved conversion with an identified Katapult', async () => {
  const core = new FirmwareController()
  const run = vi.spyOn(core, 'runRequest').mockResolvedValue()
  const device = { id: 'cartographer_usb_to_can_pending', workflow: { conversion_id: 'saved', usb_recovery_available: false } } as any
  await core.resumeCartographerUsbDeployer(device)
  expect(run).not.toHaveBeenCalled()
  device.workflow.usb_recovery_available = true
  await core.resumeCartographerUsbDeployer(device)
  expect(run).toHaveBeenCalledWith('cartographer_usb_to_can', device, { phase: 'resume_deployer', conversion_id: 'saved' })
  core.$destroy()
})
