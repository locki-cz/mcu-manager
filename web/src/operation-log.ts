/** Hide noisy Aldis diagnostics in the default view; the original is kept intact. */
export function conciseOperationLog(log: string): string {
  const lines: string[] = []
  let skipEntry = false
  for (const line of log.split('\n')) {
    const entry = /^\d{4}-\d\d-\d\dT\S+\s+(TRACE|DEBUG|INFO|WARN|ERROR)\s+/.exec(line)
    if (entry) {
      skipEntry = ['TRACE', 'DEBUG'].includes(entry[1]) || /\bINFO aldis::agent::connection: request method="status"/.test(line)
      if (skipEntry) continue
      const successfulCommand = /\bINFO run\{.*\}: aldis::logging::command: command finished exit="success" stdout=(.*)$/.exec(line)
      if (successfulCommand) {
        if (successfulCommand[1]) lines.push(successfulCommand[1])
        continue
      }
    } else if (skipEntry) {
      continue
    }
    if (/^\s*stderr=\s*$/.test(line)) continue
    lines.push(line)
  }
  return lines.join('\n').replace(/\n{3,}/g, '\n\n').trim()
}
