import { expect, test } from '@playwright/test'

test('host channel selector exposes official choices with an explicit Apply and Update', async ({ page }) => {
  await page.goto('/?demo=1#/klipper')
  await page.getByRole('textbox', { name: 'Firmware channel', exact: true }).click()
  for (const name of ['Klipper · master', 'Kalico · main', 'Kalico · bleeding-edge-v2 (experimental)']) await expect(page.getByRole('option', { name, exact: true })).toBeVisible()
  await page.getByRole('option', { name: 'Kalico · bleeding-edge-v2 (experimental)', exact: true }).click()
  await expect(page.getByText('Experimental Kalico branch.', { exact: false })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Apply', exact: true })).toBeDisabled()
  await expect(page.getByRole('button', { name: 'Update', exact: true })).toBeDisabled()
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1)).toBe(true)
})

test('History offers exact host rollback but never executes in demo or on refresh', async ({ page }) => {
  const writes: string[] = []
  page.on('request', request => { if (request.method() !== 'GET' && request.url().includes('/machine/')) writes.push(request.url()) })
  await page.goto('/?demo=1#/history/demo-host')
  await expect(page.locator('.history-inspector')).toContainText('a'.repeat(40))
  await expect(page.getByRole('button', { name: 'Review host rollback', exact: true })).toBeDisabled()
  await page.reload()
  await expect(page.getByRole('button', { name: 'Review host rollback', exact: true })).toBeDisabled()
  expect(writes).toEqual([])
})

test('confirmed device has one page, a checked green hardware status and Aldis support', async ({ page }, testInfo) => {
  await page.goto('/?demo=1#/devices/mcu/overview')
  await expect(page.locator('.device-tabs')).toHaveCount(0)
  await expect(page.getByRole('checkbox', { name: 'Hardware confirmed', exact: true })).toBeChecked()
  await expect(page.locator('.device-page .v-alert.success--text')).toBeVisible()
  await expect(page.locator('.device-page')).toContainText('Aldis supported')
  for (const section of ['firmware', 'hardware', 'connection', 'advanced']) await expect(page.locator(`[data-device-section="${section}"]`)).toBeVisible()
  await expect(page.getByRole('link', { name: 'advanced', exact: true })).toHaveCount(0)
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1)).toBe(true)
  await page.screenshot({ path: testInfo.outputPath('device-one-page.png'), fullPage: true, animations: 'disabled' })
})
