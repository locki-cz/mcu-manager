import { expect, test } from '@playwright/test'

test('complete catalog separates adapters, vendor firmware and reference-only boards', async ({ page }, testInfo) => {
  const errors: string[] = []
  page.on('pageerror', error => errors.push(error.message))
  await page.goto('/?demo=1#/profiles')
  await expect(page.locator('.profile-list > button').first()).toBeVisible()
  await page.evaluate(() => {
    const root = document.querySelector('#app') as HTMLElement & { __vue__?: any }
    const queue = [root?.__vue__]
    while (queue.length) {
      const current = queue.shift()
      if (!current) continue
      if (current.workspace?.core?.status) {
        current.workspace.core.status.profile_catalog = [
          { id: 'manta', name: 'BigTreeTech Manta M8P V2.0', vendor: 'BigTreeTech', category: 'mcu', verification: { ready: true }, settings: { klipper: { processor: 'STM32H723' } } },
          { id: 'reference', name: 'DragonDinghy', vendor: 'Replimat Labs', category: 'mcu', verification: { ready: false }, reference: { settings: { processor: 'STM32F072' }, variant: 'DragonDinghy' }, missing_settings: ['bootloader_offset', 'communication'] },
          { id: 'u2c', name: 'BigTreeTech U2C', vendor: 'BigTreeTech', category: 'adapter', verification: { ready: false }, settings: { sources: ['https://global.bttwiki.com/U2C.html'] } },
          { id: 'rodent', name: 'BigTreeTech Rodent', vendor: 'BigTreeTech', category: 'vendor', verification: { ready: false } },
        ]
        current.$forceUpdate()
        break
      }
      queue.push(...current.$children)
    }
  })
  await expect(page.locator('.catalog-count')).toHaveText('4 / 4 profiles')
  await expect(page.locator('.profile-list > button')).toHaveCount(4)
  await expect(page.locator('.catalog-group')).toHaveCount(3)
  await page.locator('.profile-list > button').filter({ hasText: 'DragonDinghy' }).click()
  await expect(page.locator('.inspector')).toContainText('Missing build settings: bootloader_offset, communication')
  await expect(page.locator('.inspector')).toContainText('EZFlash reference')
  await page.getByRole('textbox', { name: 'Hardware type', exact: true }).click()
  await page.getByRole('option', { name: 'USB-CAN adapters', exact: true }).click()
  await expect(page.locator('.catalog-count')).toHaveText('1 / 4 profiles')
  await expect(page.locator('.profile-list > button')).toHaveCount(1)
  await expect(page.locator('.inspector')).toContainText('Not included in Klipper / Kalico Update all')
  await expect(page.locator('.inspector').getByRole('button', { name: 'Customize profile' })).toHaveCount(0)
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1)).toBe(true)
  await page.screenshot({ path: testInfo.outputPath('adapter-catalog.png'), fullPage: true, animations: 'disabled' })
  expect(errors).toEqual([])
})
