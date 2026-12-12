import { afterEach, describe, expect, it } from 'vitest'
import { logDayHeading } from './log-presentation'
import FirmwareController from './services/FirmwareController'

const engines: InstanceType<typeof FirmwareController>[] = []
afterEach(() => engines.splice(0).forEach(engine => engine.$destroy()))
describe('log presentation', () => {
  it('groups by local calendar day, including month boundaries', () => {
    const now = new Date(2026, 11, 1, 0, 15)
    expect(logDayHeading(new Date(2026, 11, 1, 0, 1).toISOString(), now)).toMatch(/^Today/)
    expect(logDayHeading(new Date(2026, 10, 30, 23, 58).toISOString(), now)).toMatch(/^Yesterday/)
    expect(logDayHeading(new Date(2026, 10, 29).toISOString(), now)).not.toMatch(/Today|Yesterday/)
    expect(logDayHeading('invalid', now)).toBe('Time not recorded')
  })
  it('distinguishes different binaries with the same version and timestamp', () => {
    const engine = new FirmwareController()
    engines.push(engine)
    const options = engine.artifactHistoryOptions({ id: 'ebb', artifact_history: [
      { ref: 'history:a', label: 'v1', created_at: '2026-12-12T10:00:00Z', sha256: 'a'.repeat(64) },
      { ref: 'history:b', label: 'v1', created_at: '2026-12-12T10:00:00Z', sha256: 'b'.repeat(64) },
    ] })
    expect(options[0].text).toContain('aaaaaaaa')
    expect(options[1].text).toContain('bbbbbbbb')
    expect(options[0].text).not.toBe(options[1].text)
    engine.setSelectedArtifactRef({ id: 'ebb' }, 'current')
    expect(engine.selectedArtifactRef({ id: 'ebb', artifact_history: [{ ref: 'history:a', exists: true }] })).toBe('')
  })
})
