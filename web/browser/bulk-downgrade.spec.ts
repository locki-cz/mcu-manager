import { expect, test } from '@playwright/test'

test('host rollback offers a reviewed bulk downgrade without including Cartographer', async ({ page }, testInfo) => {
  await page.goto('/?demo=1#/devices')
  await page.locator('.device-row').first().waitFor()
  await page.evaluate(() => {
    type VM = { $options: { name?: string }; $children: VM[]; [key: string]: any }
    const root = (document.querySelector('.v-application') as any).__vue__.$root as VM
    const queue = [root]
    while (queue.length) {
      const vm = queue.shift()!
      if (vm.$options.name === 'FirmwareController') {
        vm.aldisHostVersion = 'v2026.12.00-1-gabcdef10'
        for (const device of vm.devices) if (device.id !== 'cartographer') device.firmware_version = 'v2026.12.00-3-gabcdef12'
        vm.aldisMcus = vm.devices.filter((device: any) => device.id !== 'cartographer').map((device: any) => ({ name: device.id, state: 'current', message: 'firmware is newer than host' }))
        Object.defineProperty(vm, 'printerIsPrinting', { get: () => false })
        Object.defineProperty(vm.$parent, 'blocked', { get: () => false })
        vm.fetchApi = async (path: string, init?: RequestInit) => {
          if (path.endsWith('/operation')) return { job: { job_id: 'demo', action: 'bulk_update', phase: 'ebb: flashing', status: 'running', bulk_log: 'Programming ebb', bulk_steps: [{ id: 'build', label: 'ebb: Build firmware', status: 'done' }, { id: 'flash', label: 'ebb: Flash firmware', status: 'running' }, { id: 'verify', label: 'ebb: Wait for MCU restart', status: 'pending' }] } }
          if (JSON.parse(String(init?.body)).confirmation_token) return { job_id: 'demo' }
          return { status: 'confirmation_required', confirmation_token: 'demo-plan', devices: vm.bulkUpdateCandidates.map((device: any) => ({ id: device.id, engine: 'aldis', version: device.firmware_version, target_version: vm.aldisHostVersion, allow_downgrade: true })) }
        }
        vm.refresh = async () => {}
        ;(window as any).finishBatch = async () => {
          vm.fetchApi = async () => ({ job: { job_id: 'demo', action: 'bulk_update', status: 'ok', bulk_steps: [{ id: 'build', label: 'ebb: Build firmware', status: 'done' }, { id: 'flash', label: 'ebb: Flash firmware', status: 'done' }, { id: 'verify', label: 'ebb: Wait for MCU restart', status: 'done' }] } })
          await vm.refreshOperation()
        }
      }
      queue.push(...vm.$children)
    }
  })
  await page.getByRole('button', { name: 'Downgrade all eligible MCU', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Review firmware downgrade', exact: true })).toBeVisible()
  await expect(page.locator('.review-device-list')).not.toContainText('cartographer')
  await expect(page.locator('.review-device-list')).toContainText('v2026.12.00-3-gabcdef12 → v2026.12.00-1-gabcdef10')
  await expect(page.getByRole('button', { name: 'Confirm downgrade', exact: true })).toBeDisabled()
  await page.screenshot({ path: testInfo.outputPath('bulk-downgrade.png'), fullPage: true })
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1)).toBe(true)
  await page.getByRole('button', { name: 'Abort', exact: true }).click()
  await expect(page).toHaveURL(/#\/devices$/)
  const action = page.getByRole('button', { name: 'Downgrade all eligible MCU' })
  await expect(action).toBeEnabled()
  await expect(page.getByText('Another firmware operation is in progress.')).toHaveCount(0)
  await action.click()
  await page.getByRole('checkbox').check({ force: true })
  await page.getByRole('button', { name: 'Confirm downgrade' }).click()
  await expect(page).toHaveURL(/#\/devices$/)
  await expect(action).toBeDisabled()
  await expect(page.locator('.inventory .device-operation pre')).toHaveText(/Programming ebb/)
  await expect(page.locator('.operation-steps li[data-state="done"]')).toHaveCount(1)
  await expect(page.locator('.operation-steps li[data-state="running"]')).toHaveCount(1)
  await expect(page.locator('.operation-steps li[data-state="pending"]')).toHaveCount(1)
  await expect(page.locator('.operation-steps li[data-state="running"] svg')).toBeVisible()
  await expect(page.locator('.operation-steps li[data-state="done"]')).toHaveCSS('color', 'rgb(105, 191, 81)')
  await expect(page.locator('.operation-steps li[data-state="running"]')).toHaveCSS('color', 'rgb(255, 172, 34)')
  await expect(page.locator('main pre')).toHaveCount(1)
  await page.evaluate(() => {
    Object.defineProperty(navigator, 'clipboard', { configurable: true, value: {
      writeText: async (value: string) => { (window as any).copiedLog = value },
    } })
  })
  await page.getByRole('button', { name: 'Copy log' }).click()
  await expect(page.getByText('Copied', { exact: true })).toBeVisible()
  expect(await page.evaluate(() => (window as any).copiedLog)).toBe('Programming ebb')
  await page.evaluate(() => (window as any).finishBatch())
  await expect(page.locator('.operation-steps li[data-state="done"]')).toHaveCount(3)
  await expect(page.locator('.operation-steps li[data-state="running"]')).toHaveCount(0)
  await page.locator('.device-operation').getByRole('button', { name: 'Close', exact: true }).click()
  await expect(page.locator('.device-operation')).toHaveCount(0)
  await expect(action).toBeEnabled()
})
