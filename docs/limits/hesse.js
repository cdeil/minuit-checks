const byId = (id) => document.getElementById(id)
const format = (x) => Number(x.toPrecision(6)).toString()
const pretty = (x) =>
  '10' +
  String(Math.log10(x))
    .split('')
    .map((d) => '⁰¹²³⁴⁵⁶⁷⁸⁹'[d])
    .join('')

function show(row, button) {
  for (const b of byId('hrows').querySelectorAll('button')) b.setAttribute('aria-pressed', b === button)
  // After the gradient estimate, MnHesse evaluates the center, then +h and -h.
  const [center, plus, minus] = row.narrow.calls.slice(3, 6)
  const folded = minus > center
  const b = row.upper
  // Reconstruct the sine curve between the three native calls.
  const a = Math.asin(Math.sqrt(center / b))
  const step = Math.asin(Math.sqrt(plus / b)) - a
  const value = (t) => b * Math.sin(a + t * step) ** 2
  const left = step >= a ? 0 : minus
  const x = (t) => 270 + 185 * t
  const y = (v) => 164 - (122 * (v - left)) / (plus - left)
  const path = Array.from({ length: 121 }, (_, i) => {
    const t = i / 60 - 1
    return x(t) + ',' + y(value(t))
  }).join(' ')
  const points = [minus, center, plus]
    .map((v, i) => {
      const u = x(i - 1),
        cy = y(v)
      return `<path class="grid" d="M${u} 22 V184"/>
      <circle cx="${u}" cy="${cy}" r="6" fill="${i === 1 ? 'var(--green)' : 'var(--orange)'}"/>
      <text x="${u}" y="${cy - 14}">${format(v)}</text>
      <text x="${u}" y="208">${['u − h', 'u', 'u + h'][i]}</text>`
    })
    .join('')
  byId('probes').innerHTML = `<g text-anchor="middle">
    <path d="M25 ${y(center)}H515" stroke="var(--green)" stroke-dasharray="4 4"/>
    <text x="24" y="24">x</text>
    <polyline points="${path}" fill="none" stroke="var(--green)" stroke-width="2.5"/>
    ${points}</g>`
  byId('probe-bound').textContent = 'Narrow · b = ' + pretty(b)
  byId('probe-note').textContent =
    (folded
      ? 'The negative step folds back. Both probes land above the minimum.'
      : 'The two probes straddle the minimum.') +
    ' First diagonal pair at x = ' +
    format(minus) +
    ' and ' +
    format(plus) +
    '. Reported error ' +
    format(row.narrow.error) +
    '.'
}

async function start() {
  const { rows } = await (await fetch('hesse.json')).json()
  for (const row of rows) {
    const tr = byId('hrows').insertRow()
    const { upper, stock, narrow } = row
    const err = (v) => `<td class="${Math.abs(v - 1) > 0.01 ? 'bad' : ''}">${v.toFixed(5)}</td>`
    tr.innerHTML = `<th><button class="cell" aria-pressed="false">${pretty(upper)}</button></th>
      <td>${format(stock.first)}</td><td>${format(narrow.first)}</td>${err(stock.error)}${err(narrow.error)}`
    const button = tr.querySelector('button')
    button.onclick = () => show(row, button)
    if (upper === 1e14) show(row, button)
  }
}
start().catch(() => {
  byId('probe-note').textContent = 'Cannot load the recorded HESSE calls. Serve this site over HTTP.'
})
