const $ = (id) => document.getElementById(id)
const descriptions = {
  migrad: $('caption').textContent,
  simplex:
    'SIMPLEX compares three corners of a triangle and replaces the worst one. It explores the surface using function values alone. Look for its expanding steps, then the short probes near the bottom.',
  hesse:
    'HESSE measures local curvature to estimate covariance. It probes each axis on both sides of the fit and then offsets both parameters together to measure their coupling.',
  minos:
    'MINOS fixes one parameter and fits the other again. Follow the vertical and horizontal probes until the profiled cost rises by one. The two sides can give different errors.',
}
const frame = $('frame')
let trace, timer, project, name
const F = ([x, y]) => x * x + ((y - 0.45 * x - 0.18 * x * x) / 0.55) ** 2

function background() {
  const close = name === 'hesse'
  const scale = close ? 2e6 : name === 'minos' ? 139 : 81
  const origin = close ? trace[0] : [0, 0]
  project = ([x, y]) => [300 + (x - origin[0]) * scale, 184 - (y - origin[1]) * scale]
  let paths = ''
  if (!close) {
    // Parameterize the exact level set F = r².
    for (let i = 30; i >= 1; i--) {
      const r = i / 5
      const points = Array.from({ length: 301 }, (_, j) => {
        const t = (2 * Math.PI * j) / 300,
          x = r * Math.cos(t)
        return project([x, 0.45 * x + 0.18 * x * x + 0.55 * r * Math.sin(t)]).map((a) => a.toFixed(2))
      })
      const alpha = 0.12 + 0.85 * Math.exp(-r / 2.5)
      const highlight = i === 5
      paths += `<polygon points="${points.join(' ')}" fill="#116688" fill-opacity=".039" stroke="${highlight ? '#61e3cf' : '#53b5df'}" stroke-opacity="${highlight ? 1 : alpha}" stroke-width="${highlight ? 2.4 : 1.45}"/>`
    }
  }
  const step = close ? 100 : scale
  for (let i = -3; i <= 3; i++) {
    const x = 300 + step * i,
      y = 184 - step * i
    const label = close ? i * 50 : i
    paths += `<path class="${i ? 'grid' : 'axis'}" d="M${x} 0v368M0 ${y}h600"/>`
    if (x > 30 && x < 570) paths += `<text x="${x}" y="354" text-anchor="middle">${label}</text>`
    if (y > 24 && y < 334) paths += `<text x="10" y="${y + 5}">${label}</text>`
  }
  $('map').innerHTML =
    paths +
    `<text x="574" y="354">${close ? 'Δx' : 'x'}</text><text x="10" y="21">${close ? 'Δy' : 'y'}</text><g id="track"></g>`
  $('legend').textContent = close
    ? 'Offsets from the MIGRAD result in millionths. The last call probes the mixed derivative.'
    : 'Orange dots mark calls, including rejected trials. The mint contour is F = 1. Blue curves join points of equal cost.'
}

function draw() {
  const n = Number(frame.value)
  const points = trace.slice(0, n).map(project)
  const [x, y] = points.at(-1)
  $('track').innerHTML =
    `<polyline points="${points.join(' ')}" stroke="#ffb167" stroke-width="2.2" stroke-linejoin="round" fill="none"/>
    ${points.map(([u, v]) => `<circle cx="${u}" cy="${v}" r="3.7" fill="#ffb167" stroke="#26303c"/>`).join('')}
    <circle cx="${x}" cy="${y}" r="12" fill="#ffb16744" stroke="#ffb167"/>
    <circle cx="${x}" cy="${y}" r="5" fill="#fff"/>`
  $('counter').textContent = `Call ${n} / ${trace.length}`
  $('cost').textContent = 'F = ' + F(trace[n - 1]).toPrecision(4)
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
  timer = setInterval(() => {
    frame.stepUp()
    draw()
    if (frame.value === frame.max) stop()
  }, 5200 / trace.length)
}
function select(button, animate) {
  stop()
  name = button.textContent.toLowerCase()
  trace = calls[name]
  for (const other of buttons) other.setAttribute('aria-pressed', other === button)
  $('caption').textContent = descriptions[name]
  $('method').textContent = button.textContent
  frame.value = frame.max = trace.length
  background()
  draw()
  if (animate && !matchMedia('(prefers-reduced-motion: reduce)').matches) play()
  else stop()
}

const buttons = document.querySelectorAll('.choices button')
const calls = await fetch('./calls.json').then((response) => response.json())
buttons.forEach((button) => (button.onclick = () => select(button, true)))
frame.oninput = () => {
  stop()
  draw()
}
$('play').onclick = play
select(buttons[0], false)
