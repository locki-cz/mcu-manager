// Fluidd rebuilds its navigation after Moonraker reconnects.
(() => {
  const href = '/server/mcu-update-manager/'
  const selector = '.v-navigation-drawer .nav-items'
  function mount() {
    for (const nav of document.querySelectorAll(selector)) {
      if (nav.querySelector('a[href="' + href + '"]')) continue
      const item = nav.querySelector('a.v-list-item')
      if (!item) continue
      const link = document.createElement('a')
      link.href = href
      link.target = '_blank'
      link.rel = 'noopener noreferrer'
      link.title = 'MCU Update Manager'
      link.setAttribute('aria-label', link.title)
      link.className = 'v-list-item v-list-item--link'
      const icon = document.createElement('span')
      icon.className = 'v-list-item__icon'
      icon.style.cssText = 'width:24px;height:24px;background:currentColor;mask:url(' + href + 'favicon.svg) center/contain no-repeat'
      const content = document.createElement('span')
      content.className = 'v-list-item__content'
      content.textContent = link.title
      link.append(icon, content)
      nav.append(link)
    }
  }
  mount()
  new MutationObserver(records => {
    if (records.some(record => Array.from(record.addedNodes).some(node =>
      node.nodeType === 1 && (node.closest(selector) || node.querySelector('.nav-items'))
    ))) mount()
  }).observe(document.body, { childList: true, subtree: true })
})()
