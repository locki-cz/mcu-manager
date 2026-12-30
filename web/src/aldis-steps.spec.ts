import { describe, expect, it } from 'vitest'
import { aldisSteps } from './aldis-steps'

describe('single Aldis operation progress', () => {
  it('moves from build to flash to completion and retains pending steps', () => {
    const events = [{ phase: 'stop-klipper' }, { phase: 'build', mcu: 'rpi' }]
    const build = aldisSteps(events, 'rpi', true, false)
    expect(build.find(step => step.id === 'rpi:build')?.status).toBe('running')
    expect(build.find(step => step.id === 'rpi:flash')?.status).toBe('pending')
    const flash = aldisSteps([...events, { phase: 'flash', mcu: 'rpi' }], 'rpi', true, false)
    expect(flash.find(step => step.id === 'rpi:build')?.status).toBe('done')
    expect(flash.find(step => step.id === 'rpi:flash')?.status).toBe('running')
    expect(aldisSteps([...events, { phase: 'flash', mcu: 'rpi' }], 'rpi', false, true).find(step => step.id === 'rpi:flash')?.status).toBe('failed')
  })
})
