import { expect, test } from '@playwright/test'

test('single Aldis update displays live stages and colors', async ({ page }) => {
  await page.goto('/?demo=1#/devices')
  await page.locator('.device-row').first().waitFor()
  await page.evaluate(() => {
    const root = (document.querySelector('.v-application') as any).__vue__.$root
    const queue = [root]
    while (queue.length) {
      const vm = queue.shift()
      if (vm.$options.name === 'FirmwareController') {
        vm.openOperation('rpi', 'aldis')
        vm.aldisRunId = '123'
        vm.aldisRunEvents = [{ phase: 'stop-klipper' }, { phase: 'build', mcu: 'rpi' }]
        ;(window as any).advanceAldis = () => { vm.aldisRunEvents = [...vm.aldisRunEvents, { phase: 'flash', mcu: 'rpi' }] }
        break
      }
      queue.push(...vm.$children)
    }
  })
  const build = page.locator('.operation-steps li').filter({ hasText: 'rpi: Build firmware' })
  const flash = page.locator('.operation-steps li').filter({ hasText: 'rpi: Flash firmware' })
  await expect(build).toHaveAttribute('data-state', 'running')
  await expect(build).toHaveCSS('color', 'rgb(255, 172, 34)')
  await expect(flash).toHaveAttribute('data-state', 'pending')
  await page.evaluate(() => (window as any).advanceAldis())
  await expect(build).toHaveAttribute('data-state', 'done')
  await expect(build).toHaveCSS('color', 'rgb(105, 191, 81)')
  await expect(flash).toHaveAttribute('data-state', 'running')
})
