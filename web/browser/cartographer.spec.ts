import { expect, test, type Page } from '@playwright/test'
import type McuEngine from '../src/services/FirmwareController'

async function openProbe(page: Page, transport: string) {
  await page.goto('/?demo=1#/devices')
  await page.locator('.device-row').first().waitFor()
  await page.evaluate(mode => {
    type VM = { $root: VM; $children: VM[]; $options: { name?: string } }
    const root = (document.querySelector('.v-application') as HTMLElement & { __vue__?: VM }).__vue__?.$root
    const queue = root ? [root] : []
    let engine: InstanceType<typeof McuEngine> | undefined
    while (queue.length) {
      const current = queue.shift()!
      if (current.$options.name === 'FirmwareController') { engine = current as unknown as typeof engine; break }
      queue.push(...current.$children)
    }
    const device = engine?.devices.find(row => row.id === 'cartographer')
    if (!device) throw new Error('Demo probe not found')
    device.transport = mode
    device.serial = '/dev/serial/by-id/usb-Cartographer_demo-if00'
    device.vendor_firmware = { ...device.vendor_firmware, status: 'ok', probe_version: 'v4',
      dfu_available_versions: { USB: [{ version: '6.3.0' }], CAN: [{ version: '6.3.0' }] } }
    device.actions = { ...device.actions, vendor_flash_ready: true, cartographer_usb_update_ready: true,
      cartographer_can_to_usb_ready: true, cartographer_usb_to_can_ready: true,
      cartographer_usb_to_can_flash_ready: true, cartographer_dfu_usb_ready: true, cartographer_dfu_can_ready: true }
    if (mode === 'pending_can') device.workflow = { conversion_id: 'demo', status: 'can_uuid_detected' }
  }, transport)
  await page.locator('.device-row').filter({ hasText: 'cartographer' }).click()
  await expect(page.locator('[data-device-section="firmware"]')).toBeVisible()
  return page.locator('.cartographer-controls')
}

for (const [mode, actions] of [
  ['can', ['Update CAN firmware', 'CAN → USB']],
  ['usb', ['Update USB firmware', 'USB → CAN']],
  ['pending_can', ['Flash CAN after reconnect']],
  ['dfu', ['DFU → USB 6.3.0', 'DFU → CAN 6.3.0']],
] as const) {
  test(`Cartographer ${mode} exposes the legacy actions without allowing demo writes`, async ({ page }, testInfo) => {
    const controls = await openProbe(page, mode)
    await expect(controls).toBeVisible()
    await expect(controls.locator('.cartographer-hardware')).toContainText('V4')
    await expect(controls.locator('.cartographer-hardware')).toContainText('ADXL345')
    await expect(controls.locator('.cartographer-hardware')).toContainText('6.2.0')
    for (const action of actions) {
      const button = controls.getByRole('button', { name: action, exact: true })
      await expect(button).toBeVisible()
      await expect(button).toBeDisabled()
    }
    await expect(page.getByText('Saved firmware images', { exact: true })).toHaveCount(0)
    expect(await controls.evaluate(element => element.scrollWidth <= element.clientWidth + 1)).toBe(true)
    await page.screenshot({ path: testInfo.outputPath('cartographer-controls.png'), animations: 'disabled' })
  })
}

test('Cartographer versions are immediately available, including older and Lite firmware', async ({ page }) => {
  const controls = await openProbe(page, 'can')
  await controls.locator('.v-select').click()
  await page.getByRole('option', { name: 'Cartographer v4 6.3.0 Lite', exact: true }).click()
  await expect(controls.locator('.v-select__selection')).toHaveText('Cartographer v4 6.3.0 Lite')
  await controls.locator('.v-select').click()
  await page.getByRole('option', { name: 'Cartographer v4 6.2.0', exact: true }).click()
  await expect(controls.locator('.v-select__selection')).toHaveText('Cartographer v4 6.2.0')
  await expect(controls.getByRole('button', { name: 'Update CAN firmware', exact: true })).toBeDisabled()
})


test('conversion setup makes reconnect and device confirmation clear in both directions', async ({ page }, testInfo) => {
  await page.goto('/?demo=1#/devices')
  await page.locator('.device-row').first().waitFor()
  await page.evaluate(() => {
    type VM = { $root: VM; $children: VM[]; $options: { name?: string } }
    const root = (document.querySelector('.v-application') as HTMLElement & { __vue__?: VM }).__vue__?.$root
    const queue = root ? [root] : []
    let engine: InstanceType<typeof McuEngine> | undefined
    while (queue.length) {
      const current = queue.shift()!
      if (current.$options.name === 'FirmwareController') { engine = current as unknown as typeof engine; break }
      queue.push(...current.$children)
    }
    if (!engine?.status) throw new Error('Demo status not found')
    engine.$set(engine.status, 'cartographer_can_to_usb', { conversion_id: 'test', hardware_revision: 'v4.1', firmware_version: '6.3.0', flavour: 'full', canbus_uuid: '123456abcdef' })
    engine.$set(engine.status, 'serial_devices', [{ name: 'usb-katapult_stm32g431xx_1234-if00' }])
    engine.status.devices.push({ id: 'cartographer_usb_to_can_pending', name: 'Cartographer', transport: 'pending_can', can_interface: 'can0', workflow: { type: 'cartographer_usb_to_can', conversion_id: 'test', status: 'awaiting_can_reconnect' } } as any)
  })
  const usb = page.getByRole('region', { name: 'Cartographer CAN to USB setup' })
  const can = page.getByRole('region', { name: 'Cartographer USB to CAN setup' })
  await expect(usb.getByRole('heading', { name: 'Connect the probe by USB' })).toBeVisible()
  await expect(usb.getByText('switch off power', { exact: false })).toBeVisible()
  await expect(usb.getByText('I confirm this USB device is the Cartographer probe I reconnected.')).toBeVisible()
  await expect(usb.getByRole('button', { name: 'Review and flash USB firmware' })).toBeDisabled()
  await expect(can.getByRole('heading', { name: 'Connect the probe to CAN' })).toBeVisible()
  await expect(can.getByText('Waiting for a new Katapult device', { exact: false })).toBeVisible()
  for (const section of [usb, can]) {
    expect(await section.evaluate(element => element.scrollWidth <= element.clientWidth + 1)).toBe(true)
  }
  await page.screenshot({ path: testInfo.outputPath('conversion-setup.png'), animations: 'disabled', fullPage: true })
})


test('conversion review and operation stay on the same page', async ({ page }) => {
  await page.goto('/?demo=1#/devices')
  await page.locator('.device-row').first().waitFor()
  const runOnEngine = async (action: 'review' | 'operation') => page.evaluate(mode => {
    type VM = { $root: VM; $children: VM[]; $options: { name?: string } }
    const root = (document.querySelector('.v-application') as HTMLElement & { __vue__?: VM }).__vue__?.$root
    const queue = root ? [root] : []
    let engine: InstanceType<typeof McuEngine> | undefined
    while (queue.length) {
      const current = queue.shift()!
      if (current.$options.name === 'FirmwareController') { engine = current as unknown as typeof engine; break }
      queue.push(...current.$children)
    }
    if (!engine) throw new Error('Demo engine not found')
    if (mode === 'review') void engine.confirmAction('Review the plan', { title: 'Review Cartographer connection change', fields: [{ label: 'Phase', value: 'flash_usb' }] })
    else { engine.busyAction = 'cartographer:cartographer_usb_to_can'; engine.openOperation('Cartographer', 'manager') }
  }, action)
  await runOnEngine('review')
  const review = page.getByRole('region', { name: 'Review Cartographer connection change' })
  await expect(review).toBeVisible()
  await expect(review.getByText('flash_usb')).toBeVisible()
  await expect(review.getByRole('button', { name: 'Continue' })).toBeDisabled()
  expect(new URL(page.url()).hash).toBe('#/devices')
  await review.getByRole('button', { name: 'Abort' }).click()
  await expect(review).toHaveCount(0)
  await runOnEngine('review')
  await expect(review).toBeVisible()
  await page.evaluate(() => { location.hash = '#/history' })
  await expect(review).toHaveCount(0)
  await page.evaluate(() => { location.hash = '#/devices' })
  await expect(page.locator('.device-row').first()).toBeVisible()
  await runOnEngine('operation')
  await expect(page.getByRole('region', { name: 'Cartographer conversion progress' })).toBeVisible()
  expect(new URL(page.url()).hash).toBe('#/devices')
  await page.getByRole('link', { name: 'Operation in progress' }).click()
  await expect(page.getByRole('region', { name: 'Cartographer conversion progress' })).toBeVisible()
  expect(new URL(page.url()).hash).toBe('#/devices')
})
