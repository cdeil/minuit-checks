import { engines, number, fatal } from '../engines.js'
import { enablePython } from './compare.js'
import { e, fraction, roundTrip, maps } from './math.mjs'

const $ = (id) => document.getElementById(id)
const line = (d, attrs) => `<path d="${d}" fill="none" ${attrs}/>`
const label = (x, y, text, anchor = 'middle') =>
  `<text x="${x}" y="${y}" text-anchor="${anchor}">${text}</text>`
const dot = (x, y, color) =>
  `<circle cx="${x}" cy="${y}" r="6" stroke="#fff" stroke-width="2" fill="${color}"/>`
const orange = '#c24c16',
  mint = '#146552'
const fmt = (x) => x.toLocaleString('en-US', { maximumSignificantDigits: 7 })
const power = $('power')
const px = (log) => 73 + (log - 6) * 82
const py = (value) => 267 - 39 * Math.log10(value)
const threshold = Math.log10(1.5 / fraction)
const stock = (log) => roundTrip(1.5, 0, 10 ** log, false)
const presets = document.querySelectorAll('#presets button')

function drawJump() {
  let svg = label(73, 16, 'x after conversion', 'start') + label(319, 320, 'Upper limit b')
  for (let i = 0; i <= 6; i++) {
    const x = px(6 + i),
      y = py(10 ** i)
    svg += line(`M${x} 24V268M73 ${y}H565`, 'class="grid"')
    svg += label(x, 298, '10' + ['⁶', '⁷', '⁸', '⁹', '¹⁰', '¹¹', '¹²'][i])
    svg += label(59, y + 6, ['1', '10', '100', '1k', '10k', '100k', '1M'][i], 'end')
  }
  const step = px(threshold)
  svg += `<rect x="${step}" width="${565 - step}" y="22" height="246" fill="${orange}" opacity=".05"/>`
  svg += line(`M73 ${py(1.5)}H565`, `stroke="${mint}" stroke-width="4"`)
  svg += line(
    `M73 ${py(1.5)}H${step}M${step} ${py(stock(threshold + 0.000001))}L565 ${py(stock(12))}`,
    `stroke="${orange}" stroke-width="3"`,
  )
  svg += line(
    `M${step} ${py(1.5)}V${py(stock(threshold + 0.000001))}`,
    `stroke="${orange}" stroke-dasharray="4 4"`,
  )
  svg += label(step - 13, 217, '×64', 'end')
  $('jump').innerHTML = svg + '<g id="cursor"></g>'
}

function updateJump() {
  const log = Number(power.value),
    width = 10 ** log
  const moved = (3 / width - 1) ** 2 > 1 - e
  const old = stock(log),
    fix = roundTrip(1.5, 0, width, true)
  const x = px(log)
  $('cursor').innerHTML =
    line(`M${x} 22V268`, 'stroke="#4f635d" stroke-dasharray="5 4"') +
    dot(x, py(fix), mint) +
    dot(x, py(old), orange)
  $('upper').textContent = 'b = ' + width.toExponential(3)
  $('stock').textContent = fmt(old)
  $('fixed').textContent = fmt(fix)
  const raw = (width / 2) * (1 + Math.sin(Math.asin(3 / width - 1)))
  $('unguarded').textContent = raw.toPrecision(14)
  $('width').textContent = fmt(width * fraction)
  $('explain').textContent = moved
    ? `To avoid a flat slope at zero, ROOT C++ gives every start in this band the same angle. All return as ${fmt(old)}. The proposed change preserves 1.5.`
    : '1.5 is outside the near-limit band. Both versions use the ordinary sine formula. Increase the upper bound to cross the threshold.'
  requestConversion(width)
  for (const b of presets) b.setAttribute('aria-pressed', Number(b.dataset.power) === log)
}

let animation
function stopSweep() {
  cancelAnimationFrame(animation)
  animation = null
  $('sweep').textContent = 'Sweep'
}
$('sweep').onclick = () => {
  if (animation) return stopSweep()
  const start = performance.now()
  $('sweep').textContent = 'Pause'
  function tick(now) {
    power.value = 6 + (now - start) / 1000
    updateJump()
    if (power.value === power.max) stopSweep()
    else animation = requestAnimationFrame(tick)
  }
  animation = requestAnimationFrame(tick)
}
power.oninput = () => {
  stopSweep()
  updateJump()
}
presets.forEach(
  (b) =>
    (b.onclick = () => {
      power.value = b.dataset.power
      power.oninput()
    }),
)

let serial = 0,
  python = false,
  scheduled,
  lastConversion = -Infinity
const live = $('live')
const cells = {}
for (const [id, info] of Object.entries(engines)) {
  const tr = live.insertRow()
  tr.hidden = id === 'iminuit'
  tr.innerHTML = '<th>' + info.name + ' <small>' + info.version + '</small></th><td></td><td></td><td></td>'
  cells[id] = tr
}
function requestConversion(width) {
  const request = ++serial
  clearTimeout(scheduled)
  scheduled = setTimeout(
    async () => {
      lastConversion = performance.now()
      for (const [id, engine] of Object.entries(engines)) {
        if (id === 'iminuit' && !python) continue
        const row = cells[id]
        row.hidden = false
        const [, b, returned, delta] = row.cells
        b.textContent = width.toExponential(3)
        returned.textContent = '…'
        delta.textContent = ''
        try {
          const mod = await engine.load()
          if (request !== serial) return
          const x = await mod.roundTrip(1.5, 0, width)
          if (request !== serial) return
          returned.textContent = number(x, 13)
          delta.textContent = number(x - 1.5, 7)
          delta.className = Math.abs(x - 1.5) > 1e-6 ? 'hot' : 'cool'
          if (id === 'iminuit') $('py').hidden = true
        } catch (error) {
          fatal(returned, error)
          delta.textContent = '—'
          if (id === 'iminuit') $('py').hidden = true
        }
      }
    },
    Math.max(0, 100 - (performance.now() - lastConversion)),
  )
}
$('py').onclick = () => {
  python = true
  enablePython()
  $('py').disabled = true
  $('py').textContent = 'Loading Python…'
  requestConversion(10 ** Number(power.value))
}
const labels = {
  acwh: 'Fortran MINUIT · 1975',
  cernlib: 'Fortran MINUIT · 96.03',
  atan8: 'Fortran MINUIT · 96.03 · double ATAN',
  stock: 'ROOT C++',
  rust: 'minuit2-rs',
  narrow: 'ROOT C++ · proposed',
}
fetch('./native.json')
  .then((r) => r.json())
  .then(({ rows }) => {
    for (const [k, name] of Object.entries(labels)) {
      $('native').insertRow().innerHTML =
        '<th>' +
        name +
        '</th>' +
        rows[k].map((x) => '<td class="' + (x > 10 ? 'hot' : '') + '">' + number(x, 13) + '</td>').join('')
    }
  })
  .catch((e) => fatal($('native').closest('.scroll'), e))
drawJump()
updateJump()

const angle = $('angle')
const kinds = document.querySelectorAll('#kinds button')
let map
const X = (u) => 310 + (247 * u) / map.span
const Y = (x) => 246 - (207 * (x - map.ymin)) / (map.ymax - map.ymin)
function updateCurve() {
  const u = (Number(angle.value) * map.span) / 1000
  const x = map.x(u),
    slope = map.slope(u)
  const du = map.span * 0.22
  $('internal').textContent = 'u = ' + u.toFixed(3)
  $('external').textContent = x.toFixed(5)
  $('slope').textContent = (Math.abs(slope) < 1e-14 ? 0 : slope).toFixed(5)
  $('marker').innerHTML =
    line(`M63 ${Y(x)}H${X(u)}V246`, 'stroke="#4f635d" stroke-dasharray="4 4"') +
    line(
      `M${X(u - du)} ${Y(x - du * slope)}L${X(u + du)} ${Y(x + du * slope)}`,
      `stroke="${orange}" stroke-width="3"`,
    ) +
    dot(X(u), Y(x), orange)
}
function choose(index) {
  map = maps[index]
  kinds.forEach((b, i) => b.setAttribute('aria-pressed', i === index))
  $('mapping').textContent = map.label
  $('expression').textContent = map.formula
  $('bounds').textContent = map.bounds
  $('slope-note').textContent = map.note
  $('edge').disabled = map.edge === null
  $('edge').textContent = map.edge === null ? 'No edge' : 'At edge'
  angle.value = index ? 280 : -395
  let svg = ''
  for (let i = 0; i <= 4; i++) {
    const x = map.ymin + (i * (map.ymax - map.ymin)) / 4,
      u = (map.span * (i - 2)) / 2
    svg += line(`M63 ${Y(x)}H557M${X(u)} 39V246`, 'class="grid"')
    svg +=
      label(52, Y(x) + 5, Number(x.toFixed(2)), 'end') +
      label(X(u), 276, index ? u : ['−π', '−π/2', '0', 'π/2', 'π'][i])
  }
  for (let i = 0; i < 4; i++) {
    const points = Array.from({ length: 101 }, (_, j) => {
      const u = (map.span * (i - 2 + j / 100)) / 2
      return [X(u), Y(map.x(u))]
    })
    const folded = index === 0 && (i === 0 || i === 3)
    svg += line(
      'M' + points.join('L'),
      `stroke="${mint}" stroke-width="3" stroke-dasharray="${folded ? '6 6' : 'none'}"`,
    )
  }
  $('curve').innerHTML = svg + label(583, 276, 'u') + label(42, 20, 'x') + '<g id="marker"></g>'
  updateCurve()
}
kinds.forEach((b, i) => (b.onclick = () => choose(i)))
angle.oninput = updateCurve
$('edge').onclick = () => {
  angle.value = (1000 * map.edge) / map.span
  updateCurve()
}
choose(0)
