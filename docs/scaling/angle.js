const $ = (id) => document.getElementById(id)
const { probes, fits } = await fetch('./angle.json').then((response) => {
  if (!response.ok) throw new Error('Missing ROOT measurements')
  return response.json()
})
function fmt(value) {
  return Math.abs(value) >= 1e5 || (value !== 0 && Math.abs(value) < 1e-3)
    ? value.toExponential(2).replace('e+', 'e').replace('e-', 'e−')
    : String(Number(value.toPrecision(5)))
}

function draw(name, [, , , first, second, sigma]) {
  const centre = 1.5
  const dx = Math.max(Math.abs(first - centre), Math.abs(second - centre))
  const lo = Math.max(0, centre - dx)
  const hi = centre + dx
  const X = (x) => 56 + (308 * (x - lo)) / (hi - lo)
  const Y = (x) => 118 - 94 * ((x - centre) / dx) ** 2
  const fail = Math.abs(sigma - 1) > 0.01
  const color = fail ? 'var(--orange)' : 'var(--green)'
  $(name + '-error').textContent = 'σ = ' + fmt(sigma)
  $(name + '-error').classList.toggle('inaccurate', fail)
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
  svg.setAttribute('viewBox', '0 0 420 150')
  svg.setAttribute('role', 'img')
  svg.setAttribute(
    'aria-label',
    'HESSE probes at x = ' + fmt(first) + ' and ' + fmt(second) + ' for a minimum at 1.5',
  )
  const points = Array.from({ length: 161 }, (_, i) => {
    const x = lo + ((hi - lo) * i) / 160
    return X(x) + ',' + Y(x)
  })
  svg.innerHTML =
    '<path class="axis" d="M33 8V118H404" fill="none"/>' +
    '<text x="10" y="23">F</text><text x="405" y="139">x</text>' +
    '<polyline points="' +
    points.join(' ') +
    '" stroke="#73928a" stroke-width="2.5" fill="none"/>' +
    '<circle cx="' +
    X(centre) +
    '" cy="118" r="5" stroke="var(--green)" stroke-width="2.5" fill="white"/>' +
    '<text x="' +
    X(centre) +
    '" y="140" text-anchor="middle">1.5</text>'
  const overlap = Math.abs(X(first) - X(second)) < 8
  for (const [i, x] of [first, second].entries()) {
    const crowded = Math.abs(X(x) - X(centre)) < 62 || (i === 1 && Math.abs(X(x) - X(first)) < 62)
    const vertical = crowded ? Y(x) - 14 : 140
    svg.innerHTML +=
      '<line x1="' +
      X(x) +
      '" x2="' +
      X(x) +
      '" y1="' +
      Y(x) +
      '" y2="118" stroke="' +
      color +
      '" stroke-dasharray="3,3"/>' +
      '<circle cx="' +
      X(x) +
      '" cy="' +
      Y(x) +
      '" r="5" fill="' +
      color +
      '"/>'
    if (!overlap || i === 0)
      svg.innerHTML +=
        '<text x="' + X(x) + '" y="' + vertical + '" text-anchor="middle">' + fmt(x) + '</text>'
  }
  $(name).replaceChildren(svg)
}

function render() {
  const width = Number($('width').value)
  const pair = probes[width]
  for (const name of ['root', 'scaled']) draw(name, pair[name])
  const [, spacing, centre] = pair.root
  $('reason').textContent =
    width <= 1e9
      ? 'Both sample on either side of the minimum. The curvature gives the right uncertainty.'
      : width <= 1e12
        ? 'The ROOT probes are unevenly spaced around the minimum. The error starts to drift.'
        : width <= 1e16
          ? 'Step choice. Both ROOT probes land to the right of 1.5. The next representable angle changes x by only ' +
            fmt(spacing) +
            '. There is enough precision to take much smaller steps.'
          : 'Rounding matters too. ROOT stores the centre at x = ' +
            fmt(centre) +
            '. The next angle changes x by ' +
            fmt(spacing) +
            '. Both probes are so far away that they overlap in this plot.'
}
$('width').addEventListener('change', render)
render()

const names = {
  'root-none': 'ROOT draft',
  'scaled-none': 'Local angle',
  'scaled-restart': '+ Restart',
  'scaled-all': '+ Extra checks',
}
const buttons = [...$('starts').querySelectorAll('button')]
function show(index) {
  buttons.forEach((b, i) => b.setAttribute('aria-pressed', String(i === index)))
  const data = fits[index ? 'opposite2' : 'near2']
  $('results').replaceChildren()
  for (const [mode, label] of Object.entries(names)) {
    const [pass, lost, , calls] = data[mode]
    const row = $('results').insertRow()
    const heading = document.createElement('th')
    heading.scope = 'row'
    heading.textContent = label
    row.append(heading)
    for (const value of [5000 - pass, mode === 'root-none' ? '—' : lost, Math.round(calls / 5000)])
      row.insertCell().textContent = value
  }
  $('cross').textContent = index
    ? 'The local angle loses precision at the far end. Restarting there resets the zero. Extra checks for lower costs help further, but two earlier successes are lost.'
    : 'Starting near the answer saves calls. The restart rule rarely triggers here. Trying a few steps away from the limit catches the 17 remaining misses.'
}
buttons.forEach((button, i) => button.addEventListener('click', () => show(i)))
show(1)
