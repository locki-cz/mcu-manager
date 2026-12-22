export async function copyText(text: string) {
  try { await navigator.clipboard.writeText(text) }
  catch {
    // Local printer pages are often served over HTTP without Clipboard API access.
    const previous = document.activeElement as HTMLElement | null
    const input = document.createElement('textarea')
    input.value = text
    input.style.position = 'fixed'
    input.style.opacity = '0'
    document.body.appendChild(input)
    try { input.select(); if (!document.execCommand('copy')) throw new Error('Clipboard unavailable') }
    finally { input.remove(); previous?.focus({ preventScroll: true }) }
  }
}
