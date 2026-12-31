// A link can point into a folded block. Open every block around the target, then show it.
function reveal() {
  const target = document.getElementById(decodeURIComponent(location.hash.slice(1)))
  if (!target) return
  let folded = false
  for (let box = target.closest('details'); box; box = box.parentElement.closest('details')) {
    folded ||= !box.open
    box.open = true
  }
  if (folded) target.scrollIntoView({ block: 'start' })
}
reveal()
window.addEventListener('hashchange', reveal)
// The same link clicked twice changes no hash, but the reader may have folded the block again.
document.addEventListener('click', (event) => {
  const link = event.target.closest('a[href^="#"]')
  if (link?.getAttribute('href') === location.hash) reveal()
})
