import { expect, test } from '@playwright/test'
import type McuEngine from '../src/services/FirmwareController'

for (const kind of ['manager', 'aldis'] as const) {
  test(`shows the active ${kind} update on an older operation route`, async ({ page }) => {
    await page.goto('/?demo=1#/devices')
    await page.locator('.device-row').first().waitFor()
    await page.evaluate(async mode => {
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
      engine.operationKind = mode
      engine.operationJobId = mode === 'manager' ? 'new-job' : ''
      engine.aldisRunId = mode === 'aldis' ? 'new-run' : ''
      engine.operationRunning = true
      engine.operationPhase = 'Flashing and verifying'
      engine.operationOpen = true
      if (mode === 'manager') engine.operationFlashLog = 'Live manager output'
      else engine.aldisRunMessages = ['Live Aldis output']
      await engine.$nextTick()
      location.hash = '#/activity/old-job'
    }, kind)
    const panel = page.getByRole('region', { name: 'Firmware operation' })
    await expect(panel).toBeVisible()
    await expect(page).toHaveURL(/#\/devices\/operation\/current\/progress$/)
    await expect(panel.getByText('Flashing and verifying', { exact: false })).toBeVisible()
    await expect(panel.getByText(kind === 'manager' ? 'Live manager output' : 'Live Aldis output')).toBeVisible()
    await expect(panel.getByText('The requested operation is not the current operation.', { exact: false })).toHaveCount(0)
    await page.evaluate(async () => {
      type VM = { $root: VM; $children: VM[]; $options: { name?: string } }
      const root = (document.querySelector('.v-application') as HTMLElement & { __vue__?: VM }).__vue__?.$root
      const queue = root ? [root] : []
      while (queue.length) {
        const current = queue.shift()!
        if (current.$options.name === 'FirmwareController') {
          const engine = current as unknown as InstanceType<typeof McuEngine>
          if (engine.operationKind === 'aldis') { engine.aldisRunId = 'newer-run'; engine.aldisRunMessages = ['New Aldis result'] }
          else { engine.operationJobId = 'newer-job'; engine.operationFlashLog = 'New manager result' }
          engine.operationRunning = false
          engine.serverJobActive = false
          await engine.$nextTick()
          break
        }
        queue.push(...current.$children)
      }
    })
    await expect(page).toHaveURL(/#\/devices\/operation\/current\/progress$/)
    await expect(panel.getByText(kind === 'manager' ? 'New manager result' : 'New Aldis result')).toBeVisible()
    await expect(panel.getByText(kind === 'manager' ? 'Live manager output' : 'Live Aldis output')).toHaveCount(0)
    await expect(panel.getByText('The requested operation is not the current operation.', { exact: false })).toHaveCount(0)
  })
}

test('does not present a finished newer operation as an older record', async ({ page }) => {
  await page.goto('/?demo=1#/devices')
  await page.locator('.device-row').first().waitFor()
  await page.evaluate(async () => {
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
    engine.operationKind = 'manager'
    engine.operationJobId = 'new-job'
    engine.operationRunning = false
    engine.operationFlashLog = 'Newer finished output'
    await engine.$nextTick()
    location.hash = '#/activity/old-job'
  })
  const panel = page.getByRole('region', { name: 'Firmware operation' })
  await expect(panel.getByRole('link', { name: 'Open recorded log' })).toHaveAttribute('href', '#/logs/old-job')
  await expect(panel.getByText('The requested operation is not the current operation.', { exact: false })).toHaveCount(0)
  await expect(panel.getByText('Newer finished output')).toHaveCount(0)
})


for (const kind of ['manager', 'aldis'] as const) {
  test(`shows active ${kind} progress on a device detail page`, async ({ page }) => {
    await page.goto('/?demo=1#/devices/mcu/overview')
    await expect(page.locator('.device-page')).toBeVisible()
    await page.evaluate(mode => {
      type VM = { $root: VM; $children: VM[]; $options: { name?: string } }
      const root = (document.querySelector('.v-application') as HTMLElement & { __vue__?: VM }).__vue__?.$root
      const queue = root ? [root] : []
      while (queue.length) {
        const current = queue.shift()!
        if (current.$options.name === 'FirmwareController') {
          const engine = current as unknown as InstanceType<typeof McuEngine>
          engine.operationKind = mode
          engine.operationJobId = mode === 'manager' ? 'detail-job' : ''
          engine.aldisRunId = mode === 'aldis' ? 'detail-run' : ''
          engine.operationOpen = false
          engine.operationRunning = true
          engine.operationPhase = 'Flashing and verifying'
          if (mode === 'manager') engine.operationFlashLog = 'Device manager output'
          else engine.aldisRunMessages = ['Device Aldis output']
          break
        }
        queue.push(...current.$children)
      }
    }, kind)
    const panel = page.getByRole('region', { name: 'Firmware progress' })
    await expect(panel.getByText('Flashing and verifying', { exact: false })).toBeVisible()
    await expect(panel.getByText(kind === 'manager' ? 'Device manager output' : 'Device Aldis output')).toBeVisible()
    await panel.getByRole('button', { name: 'Hide' }).click()
    await expect(panel).toHaveCount(0)
  })
}
