import { describe, expect, it } from 'vitest'
import { conciseOperationLog } from './operation-log'

describe('concise operation log', () => {
  it('keeps build output, results and errors while hiding polling and debug entries', () => {
    const log = [
      'updating mcu',
      '2026-12-30T21:10:47.524Z DEBUG ureq::run: GET http://localhost',
      'debug continuation',
      '2026-12-30T21:10:48.075Z INFO aldis::agent::connection: request method="status"',
      '2026-12-30T21:10:59.793Z INFO run{program=make args=-j4}: aldis::logging::command: command finished exit="success" stdout=  Compiling out/src/sched.o',
      '  Linking out/klipper.elf',
      ' stderr=',
      '2026-12-30T21:11:20.000Z WARN aldis: check firmware',
      '2026-12-30T21:11:21.000Z INFO run{program=make}: aldis::logging::command: command finished exit="failure" stdout=',
      'error: build failed',
      'All firmware updates complete',
    ].join('\n')
    const result = conciseOperationLog(log)
    expect(result).toContain('Compiling out/src/sched.o')
    expect(result).toContain('Linking out/klipper.elf')
    expect(result).toContain('WARN aldis: check firmware')
    expect(result).toContain('error: build failed')
    expect(result).toContain('All firmware updates complete')
    expect(result).not.toContain('DEBUG')
    expect(result).not.toContain('debug continuation')
    expect(result).not.toContain('request method="status"')
    expect(result).not.toContain('stderr=')
  })
})
