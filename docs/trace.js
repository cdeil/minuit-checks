import { engines, byId as $, number, fatal } from './engines.js'
const caption = {
  migrad:
    'Follow the long trial step down the valley. Short probes estimate the slope, then MIGRAD updates its estimate of the inverse Hessian.',
  simplex:
    'Three corners form a simplex. Compare their costs, then reflect, expand or contract the triangle to replace the worst corner.',
  hesse:
    'Zoomed in around the fit. Probes along each axis estimate curvature. A diagonal probe measures how x and y vary together.',
  minos:
    'Fix x, minimize over y, then swap axes. The two crossings of F = Fmin + 1 give the lower and upper errors for each parameter.',
}
if (location.hash === '#sources') location.replace('./code/')
if (location.hash === '#reading') location.replace('./reading/')
const names = Object.keys(engines)
const methods = document.querySelectorAll('[data-method]')
const frame = $('frame')
const requested = new URLSearchParams(location.search).get('method')
let method = Object.hasOwn(caption, requested) ? requested : 'migrad',
  engine = 'goofit',
  start = [-2.7, 1.6],
  results = {},
  active,
  timer,
  project,
  generation = 0
let python = false
const reduced = matchMedia('(prefers-reduced-motion: reduce)')
const fmt = (x, n = 5) => number(x, n)
const signed = (x) => (x > 0 ? '+' + fmt(x) : fmt(x))
const relative = () => method === 'hesse'
function plot() {
  const close = relative()
  const origin = close ? active.values : [0, 0]
  const max = (i) => Math.max(...active.calls.map((p) => Math.abs(p[i] - origin[i])), 1e-10)
  const scale = Math.min(290 / max(0), 143 / max(1), close ? Infinity : method === 'minos' ? 200 : 92)
  project = ([x, y]) => [320 + (x - origin[0]) * scale, 165 - (y - origin[1]) * scale]
  let svg = ''
  if (!close) {
    for (let i = 32; i >= 1; i--) {
      const r = i / 5
      const points = Array.from({ length: 181 }, (_, j) => {
        const t = (Math.PI * j) / 90,
          x = r * Math.cos(t)
        return project([x, 0.45 * x + 0.18 * x * x + 0.55 * r * Math.sin(t)]).map((a) => a.toFixed(2))
      })
      const highlight = i === 5
      svg +=
        '<polygon points="' +
        points.join(' ') +
        '" fill="#239583" fill-opacity=".039" stroke="' +
        (highlight ? '#12594d' : '#3b9186') +
        '" stroke-opacity="' +
        (highlight ? 1 : 0.32 + 0.42 * Math.exp(-r / 2.5)) +
        '" stroke-width="' +
        (highlight ? 2.3 : 1.15) +
        '"/>'
    }
  }
  const power = 10 ** Math.floor(Math.log10(68 / scale))
  const step = [1, 2, 5, 10].find((i) => power * i * scale >= 66) * power
  for (let i = -5; i <= 5; i++) {
    const x = 320 + scale * step * i,
      y = 165 - scale * step * i
    const text = fmt(step * i * (close ? 1e6 : 1), 3)
    svg += '<path class="' + (i ? 'grid' : 'axis') + '" d="M' + x + ' 0v330M0 ' + y + 'h640"/>'
    if (x > 37 && x < 590) svg += '<text x="' + x + '" y="316" text-anchor="middle">' + text + '</text>'
    if (y > 32 && y < 288) svg += '<text x="8" y="' + (y + 5) + '">' + text + '</text>'
  }
  const [u, v] = project(active.values)
  if (method === 'minos' && active.minos) {
    const [[lo, hi], [bottom, top]] = active.minos
    svg +=
      '<rect x="' +
      (u + lo * scale) +
      '" y="' +
      (v - top * scale) +
      '" width="' +
      (hi - lo) * scale +
      '" height="' +
      (top - bottom) * scale +
      '" stroke="#214978" stroke-width="1.8" stroke-dasharray="6 4" fill="none"/>'
  }
  svg +=
    '<text x="628" y="316" text-anchor="end">' +
    (close ? 'Δx' : 'x') +
    '</text><text x="8" y="19">' +
    (close ? 'Δy' : 'y') +
    '</text>'
  $('map').innerHTML =
    svg +
    '<g id="track"></g><path stroke="#124438" stroke-width="2.8" d="M' +
    (u - 7) +
    ' ' +
    v +
    'h14M' +
    u +
    ' ' +
    (v - 7) +
    'v14"/>'
  $('legend').textContent = close
    ? 'Axes show millionths from the fitted point (+). Orange marks curvature probes.'
    : method === 'minos'
      ? 'Dashed lines mark the MINOS intervals. The green curve shows F = 1. Orange dots mark profile evaluations.'
      : 'Orange dots show all calls, including rejected trials. Dark green marks F = 1. The cross marks the final fit.'
}
function draw() {
  const i = +frame.value
  const points = active.calls.slice(0, i).map(project)
  const [x, y] = points.at(-1)
  $('track').innerHTML =
    '<polyline points="' +
    points.join(' ') +
    '" stroke="#ab450e" stroke-width="1.8" stroke-linejoin="round" fill="none" />' +
    points
      .map(([u, v]) => '<circle cx="' + u + '" cy="' + v + '" r="3.9" fill="#dc5b1d" stroke="#fff"/>')
      .join('') +
    '<circle cx="' +
    x +
    '" cy="' +
    y +
    '" r="9" fill="#fff5" stroke="#a23300" stroke-width="2.2"/>'
  $('counter').textContent = 'Call ' + i + ' / ' + active.calls.length
  $('cost').textContent = 'F = ' + fmt(active.calls[i - 1][2], 6)
}
function stop() {
  clearInterval(timer)
  timer = null
  $('play').textContent = frame.value === frame.max ? 'Replay' : 'Play'
}
function play() {
  if (timer) return stop()
  if (frame.value === frame.max) frame.value = 1
  draw()
  $('play').textContent = 'Pause'
  timer = setInterval(
    () => {
      frame.stepUp()
      draw()
      if (frame.value === frame.max) stop()
    },
    Math.max(32, 4700 / active.calls.length),
  )
}
function show(id, animate = false) {
  if (!results[id]?.calls.length) return
  stop()
  engine = id
  active = results[id]
  $('engine').textContent = engines[id].name + ' · WASM'
  $('method').textContent = method.toUpperCase()
  for (const b of document.querySelectorAll('[data-engine]'))
    b.setAttribute('aria-pressed', b.dataset.engine === id)
  frame.disabled = $('play').disabled = false
  frame.value = frame.max = active.calls.length
  plot()
  draw()
  stop()
  $('log').innerHTML = active.calls
    .map(
      (a, i) =>
        '<tr><td>' + (i + 1) + '</td>' + a.map((v) => '<td>' + fmt(v, 12) + '</td>').join('') + '</tr>',
    )
    .join('')
  if (animate && !reduced.matches) play()
}
function columns(r) {
  const err = method === 'minos' ? r.minos?.map((err) => err.map(signed).join(' / ')) : null
  if (method === 'minos') return err ?? ['—', '—']
  if (method === 'hesse') return (r.covariance ?? [null, null, null]).map((x) => fmt(x, 6))
  return [...r.values, r.fval].map((x) => fmt(x, 6))
}
async function run(animate = true) {
  const token = ++generation
  stop()
  active = null
  results = {}
  $('map').replaceChildren()
  $('counter').textContent = $('cost').textContent = $('log').textContent = $('legend').textContent = ''
  $('engine').textContent = 'Running…'
  $('play').disabled = frame.disabled = true
  $('method').textContent = method.toUpperCase()
  $('caption').textContent = caption[method]
  $('summary').textContent = 'Start (' + start.join(', ') + ') · ' + method.toUpperCase()
  for (const b of methods) b.setAttribute('aria-pressed', b.dataset.method === method)
  const fields =
    method === 'minos'
      ? ['x errors', 'y errors']
      : method === 'hesse'
        ? ['Cov xx', 'Cov xy', 'Cov yy']
        : ['Fit x', 'Fit y', 'Fmin']
  $('run-head').innerHTML =
    '<tr><th>Engine</th><th>Status</th><th>Calls</th>' +
    fields.map((v) => '<th>' + v + '</th>').join('') +
    '</tr>'
  $('run-rows').replaceChildren()
  await Promise.all(
    names.map(async (id) => {
      const { name, version, load } = engines[id]
      const row = $('run-rows').insertRow()
      const head = row.insertCell()
      head.innerHTML =
        '<button data-engine="' +
        id +
        '" class="cell" disabled>' +
        name +
        '</button> <small>' +
        version +
        '</small>'
      const btn = head.firstChild
      const status = row.insertCell()
      status.colSpan = fields.length + 2
      if (id === 'iminuit' && !python) {
        status.innerHTML = '<button class="cell">Load Python &amp; run</button>'
        status.firstChild.onclick = () => {
          python = true
          engine = id
          run(false)
        }
        return
      }
      status.textContent = id === 'iminuit' ? 'Loading Python…' : 'Running…'
      try {
        const api = await load()
        if (token !== generation) return
        const r = await api.fit(method, ...start)
        if (token !== generation) return
        if (!r.calls.length) throw Error('No calls recorded')
        results[id] = r
        btn.disabled = false
        btn.onclick = () => show(id, true)
        status.colSpan = 1
        status.textContent = r.valid ? 'Valid' : 'Invalid'
        status.className = r.valid ? 'pass' : 'bad'
        row.insertCell().textContent = r.calls.length
        for (const v of columns(r)) row.insertCell().textContent = v
        if (id === engine) show(id, animate)
      } catch (e) {
        fatal(status, e)
      }
    }),
  )
  if (token !== generation) return
  if (!active) {
    const first = names.find((id) => results[id])
    if (first) show(first, false)
    else $('engine').textContent = 'No engine available'
  }
}
methods.forEach(
  (btn) =>
    (btn.onclick = () => {
      method = btn.dataset.method
      const url = new URL(location.href)
      url.searchParams.set('method', method)
      history.replaceState(null, '', url)
      run()
    }),
)
$('start').onsubmit = (e) => {
  e.preventDefault()
  start = [$('x').valueAsNumber, $('y').valueAsNumber]
  run()
}
$('start').onreset = () => {
  start = [-2.7, 1.6]
  run(false)
}
frame.oninput = () => {
  stop()
  draw()
}
$('play').onclick = play
run(false)
