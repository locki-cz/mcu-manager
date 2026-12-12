export function logDayHeading(value: string, now = new Date()): string {
  const date = new Date(value)
  if (!value || !Number.isFinite(date.getTime())) return 'Time not recorded'
  const key = (day: Date) => `${day.getFullYear()}-${day.getMonth()}-${day.getDate()}`
  const yesterday = new Date(now)
  yesterday.setDate(yesterday.getDate() - 1)
  const prefix = key(date) === key(now) ? 'Today' : key(date) === key(yesterday) ? 'Yesterday' : ''
  const label = date.toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' })
  return prefix ? `${prefix} · ${label}` : label
}
