// A table above the linked heading can load after the browser jumps to it.
// Keep the initial section in view until the reader takes over.
const section = document.getElementById(location.hash.slice(1))
if (section) {
  const events = new AbortController()
  const observer = new ResizeObserver(() => section.scrollIntoView({ block: 'start' }))
  observer.observe(document.querySelector('main'))
  function stop() {
    observer.disconnect()
    events.abort()
  }
  for (const event of ['pointerdown', 'touchstart', 'wheel', 'keydown', 'hashchange', 'pagehide']) {
    window.addEventListener(event, stop, { passive: true, signal: events.signal })
  }
}
