import { expect, test } from '@playwright/test'

test('Fluidd sidebar survives a reconnect and opens the local panel once', async ({ page }) => {
  await page.setContent('<div class="v-navigation-drawer"></div>')
  await page.addScriptTag({ url: 'http://127.0.0.1:5192/fluidd-nav.js' })
  const drawer = page.locator('.v-navigation-drawer')
  const link = page.getByRole('link', { name: 'MCU Update Manager' })
  for (let i = 0; i < 2; i++) {
    await drawer.evaluate(el => {
      el.innerHTML = '<div class="nav-items"><a class="v-list-item" href="#/">Home</a></div>'
    })
    await expect(link).toHaveCount(1)
    await expect(link).toHaveAttribute('href', '/server/mcu-update-manager/')
    await expect(link).toHaveAttribute('target', '_blank')
    await expect(page.getByText('Home')).toBeVisible()
  }
})
