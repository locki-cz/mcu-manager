export interface AldisEvent { mcu?: string | null; phase?: string; message?: string }
export interface AldisStep { id: string; label: string; status: string }

export function aldisSteps(events: AldisEvent[], fallbackName: string, running: boolean, failed: boolean): AldisStep[] {
  const normalize = (name: string) => name.trim().toLowerCase().replace(/^mcu\s+/, '')
  const names: string[] = []
  for (const event of events) {
    if (event.mcu && !names.some(name => normalize(name) === normalize(event.mcu!))) names.push(event.mcu)
  }
  if (!names.length && fallbackName && fallbackName !== 'Aldis') names.push(fallbackName)
  const phases = [['build', 'Build firmware'], ['enter-bootloader', 'Enter bootloader'], ['flash', 'Flash firmware'], ['verify', 'Wait for MCU restart']]
  const steps: AldisStep[] = [{ id: 'stop-klipper', label: 'Stop Klipper', status: 'pending' }]
  for (const name of names) for (const [phase, label] of phases) steps.push({ id: `${name}:${phase}`, label: `${name}: ${label}`, status: 'pending' })
  steps.push({ id: 'start-klipper', label: 'Start Klipper', status: 'pending' }, { id: 'reconnect', label: 'Verify MCU reconnect', status: 'pending' })
  const observed = new Set<number>()
  let current = -1
  for (const event of events) {
    const name = names.find(item => normalize(item) === normalize(event.mcu || ''))
    const key = name && phases.some(([phase]) => phase === event.phase) ? `${name}:${event.phase}` : event.phase
    const index = steps.findIndex(step => step.id === key)
    if (index >= 0) { current = index; observed.add(index) }
  }
  if (current < 0) return steps
  steps.forEach((step, index) => {
    if (index < current) step.status = observed.has(index) ? 'done' : 'skipped'
    else if (index === current) step.status = failed ? 'failed' : running ? 'running' : 'done'
    else if (!running && !failed) step.status = 'skipped'
  })
  return steps
}
