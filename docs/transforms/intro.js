import { cases, exampleCode, lossExample, sample } from './example.mjs'
import { runtime } from '../wasm/iminuit.js'

const $ = (id) => document.getElementById(id)
const text = (id, value) => {
  $(id).textContent = value
}
const fmt = (value) => String(+value.toFixed(3)).replace('-', '−')
const position = $('position')
const models = Array.from($('cases').children)
const goals = Array.from($('goals').children)
const sineTicks = ['−π', '−π/2', '0', 'π/2', 'π']
let model,
  target,
  plots,
  outside = false,
  animation = 0,
  selection = 0

function label(x, y, value, anchor = 'middle') {
  return `<text x="${x}" y="${y}" text-anchor="${anchor}">${value}</text>`
}

// Cost panels share a vertical scale. Only the horizontal coordinate changes.
function plot(id, [a, b], [low, high], fn, horizontal, vertical) {
  const X = (v) => 38 + ((v - a) * 295) / (b - a)
  const Y = (v) => 152 - (130 * (v - low)) / (high - low)
  const angle = horizontal === 'u' && model === cases[0]
  const folded = horizontal === 'u' && model.edge !== null
  let body = ''
  if (folded) {
    const from = X(angle ? -Math.PI / 2 : 0)
    const to = X(angle ? Math.PI / 2 : b)
    body += `<rect fill="#1e846b" opacity=".07" x="${from}" y="22" height="130" width="${to - from}"/>`
  }
  for (let i = 0; i <= 4; i++) {
    const t = a + ((b - a) * i) / 4
    body +=
      `<path class="grid" d="M${X(t)} 22 V152"/>` +
      label(X(t), 170, angle ? sineTicks[i] : fmt(+t.toFixed(2)))
  }
  for (const i of [0, 0.5, 1]) {
    const v = low + (high - low) * i
    body += `<path class="grid" d="M38 ${Y(v)} H333"/>` + label(29, Y(v) + 4, fmt(v), 'end')
  }
  body += `<path class="axis" d="M38 18 V152 H337" fill="none"/>
    <text class="axis-name" x="30" y="13">${vertical}</text>
    <text class="axis-name" x="186" y="188" text-anchor="middle">${horizontal}</text>`
  for (let q = 0; q < 4; q++) {
    const points = Array.from({ length: 101 }, (_, i) => {
      const v = a + ((b - a) * (q + i / 100)) / 4
      return X(v) + ',' + Y(fn(v))
    })
    const dashed = folded && (angle ? q === 0 || q === 3 : q < 2)
    body += `<polyline fill="none" stroke="#146552" stroke-width="2.7" stroke-dasharray="${dashed ? '5 4' : 'none'}" points="${points.join(' ')}"/>`
  }
  $(id).innerHTML =
    body +
    `<clipPath id="clip-${id}"><rect x="32" y="15" width="307" height="143"/></clipPath><g id="dot-${id}"></g>`
  const marker = $('dot-' + id)
  return (v, slope) => {
    const x = X(v),
      y = Y(fn(v)),
      half = (b - a) * 0.1
    const tangent = `M${X(v - half)} ${Y(fn(v) - slope * half)}L${X(v + half)} ${Y(fn(v) + slope * half)}`
    marker.innerHTML = `
      <path d="M${x} 152V${y}H38" stroke="#526962" stroke-dasharray="4 3" fill="none"/>
      <path d="${tangent}" stroke="#b53f0c" stroke-width="3.5" clip-path="url(#clip-${id})"/>
      <circle cx="${x}" cy="${y}" r="5.6" stroke="white" stroke-width="1.8" fill="#b53f0c"/>`
  }
}

function update(u) {
  const { x, dx, cost, physical, internal } = sample(model, u, target)
  plots[0](u, dx)
  plots[1](x, physical)
  plots[2](u, internal)
  position.value = u / model.span
  const uText = 'u = ' + fmt(u)
  text('u', uText)
  position.setAttribute('aria-valuetext', uText)
  text('trial', uText)
  text('forward', model.rule + ' ≈ ' + fmt(x))
  text('score', `cost(${fmt(x)}) ≈ ${fmt(cost)}`)
  text('x', 'x = ' + fmt(x))
  text('dx', 'dx/du = ' + fmt(dx))
  text('physical', 'dF/dx = ' + fmt(physical))
  text('internal', 'dF/du = ' + fmt(internal))
  for (const id of ['outcome', 'same-cost']) text(id, 'F = ' + fmt(cost))
  const upper = model === cases[2] || (model === cases[0] && u > 0)
  text('move', model.edge === null ? 'Go to zero' : upper ? 'Try x = 3.9' : 'Try x = 0.1')
  let message
  if (dx === 0) {
    const better = (x === model.range[0] && physical < 0) || (x === model.range[1] && physical > 0)
    message = better
      ? 'The slope in u is zero. Your cost still falls when you move ' +
        (physical < 0 ? 'right' : 'left') +
        ' in x. Switch the measurement and compare.'
      : 'The slope in u is zero. Any allowed change to x raises the cost. Staying at this limit is correct.'
  } else if (model.edge === null) {
    message = 'Without limits, x and u are identical. The minimum is at x = ' + fmt(target) + '.'
  } else if (Math.abs(physical) < 1e-10) {
    message = 'The measurement is allowed. Both costs reach zero at the same physical flux.'
  } else if (Math.abs(x - 1) < 1e-12) {
    message =
      'At the start, your function receives x = 1. Try “At limit” and compare the slopes in the two cost plots.'
  } else {
    message =
      (dx < 0 ? 'Increasing u decreases x here.' : 'Increasing u increases x here.') +
      ' Both cost plots show the same F at different horizontal coordinates.'
  }
  if ($('lesson').textContent !== message) text('lesson', message)
}

function stop() {
  cancelAnimationFrame(animation)
  animation = 0
  text('swing', 'Play')
}
function goTo(u) {
  stop()
  update(u)
}
const best = () => (outside && model.edge !== null ? model.x(model.edge) : target)
function choose(index, newOutside, trial) {
  selection++
  model = cases[index]
  outside = newOutside
  target = outside ? model.outside : 2
  models.forEach((b, i) => b.setAttribute('aria-pressed', i === index))
  goals.forEach((b, i) => b.setAttribute('aria-pressed', Boolean(i) === outside))
  goals[1].textContent = 'Measured ' + (model.outside > 0 ? '+' : '') + fmt(model.outside)
  text('measurement', fmt(target) + ' ± 1')
  const noise =
    target < 0
      ? ' A background subtraction can give a negative measurement.'
      : target > 4
        ? ' Measurement noise can put the estimate above the total.'
        : ''
  text('choice', model.note + noise)
  text('why', model.why)
  text('python', exampleCode(model, target))
  text('best', 'x = ' + fmt(best()))
  text('result', 'iminuit 2.33.0 · loads Python on first run')
  text('copy-code', 'Copy code')
  text(
    'inverse',
    model.edge === null ? 'u = x = 1' : model.inverse.replaceAll('x', '1') + ' ≈ ' + fmt(model.u(1)),
  )
  text('rule', model.rule)
  text('cost', 'F(x) = (x ' + (target < 0 ? '+' : '−') + ' ' + Math.abs(target) + ')²')
  text('turn', model.edge === null ? 'No limit' : 'At limit')
  $('turn').disabled = model.edge === null
  const urange = [-model.span, model.span]
  const height = [0, Math.max(...model.range.map((v) => (v - target) ** 2))]
  plots = [
    plot('map-curve', urange, model.range, model.x, 'u', 'x'),
    plot('physical-curve', model.range, height, (x) => (x - target) ** 2, 'x', 'F'),
    plot('internal-curve', urange, height, (u) => sample(model, u, target).cost, 'u', 'F'),
  ]
  goTo(trial ?? model.u(1))
}

$('swing').onclick = () => {
  if (animation) return stop()
  const start = performance.now()
  function frame(now) {
    const t = Math.min(1, Math.max(0, (now - start) / 8200))
    update((2 * t - 1) * model.span)
    if (t < 1) animation = requestAnimationFrame(frame)
    else stop()
  }
  animation = requestAnimationFrame(frame)
  text('swing', 'Pause')
}
position.oninput = () => goTo(+position.value * model.span)
$('turn').onclick = () => goTo(model.edge)
$('reset').onclick = () => goTo(model.u(1))
$('move').onclick = () => {
  const upper = model === cases[2] || (model === cases[0] && +position.value > 0)
  goTo(model.u(model.edge === null ? 0 : upper ? 3.9 : 0.1))
}
$('optimum').onclick = () => goTo(model.u(best()))
models.forEach((b, i) => (b.onclick = () => choose(i, outside)))
goals.forEach(
  (b, i) => (b.onclick = () => choose(cases.indexOf(model), Boolean(i), Number(position.value) * model.span)),
)
document.querySelectorAll('[data-test]').forEach(
  (button) =>
    (button.onclick = () => {
      choose(0, button.dataset.test === '1', cases[0].edge)
      $('explore').scrollIntoView({ block: 'start' })
    }),
)
$('copy-code').onclick = async () => {
  try {
    await navigator.clipboard.writeText(exampleCode(model, target))
    text('copy-code', 'Copied')
  } catch {
    window.getSelection().selectAllChildren($('python'))
    text('copy-code', 'Code selected')
  }
}
$('run-fit').onclick = async () => {
  const current = selection
  const code = exampleCode(model, target)
  $('run-fit').disabled = true
  text('result', 'Loading Python and iminuit…')
  try {
    const py = await runtime()
    if (current !== selection) return
    const answer = py.runPython(code + '\n(m.values["x"],m.nfcn,m.valid)')
    const [value, calls, valid] = answer.toJs()
    answer.destroy()
    text('result', `x = ${+value.toPrecision(6)} · ${calls} calls · ${valid ? 'valid' : 'invalid'}`)
  } catch (e) {
    if (current === selection) text('result', 'Python unavailable. Copy the code to run locally.')
  } finally {
    $('run-fit').disabled = false
  }
}
choose(0, false)
function rounding() {
  const { u, squared, naive, stable } = lossExample(Number($('tiny').value))
  text('tiny-u', u.toExponential(0))
  text('sum', String(1 + squared))
  text('naive', naive === 0 ? '0' : naive.toExponential(5))
  text('stable', stable.toExponential(5))
  text(
    'tiny-note',
    1 + squared === 1
      ? 'The addition already rounded to 1. Subtracting 1 after the square root gives zero.'
      : naive === 0
        ? 'The square root rounded to 1. The final subtraction gives zero.'
        : 'The direct formula differs from the stable one by ' +
          (Math.abs(naive / stable - 1) * 100).toPrecision(3) +
          '%.',
  )
}
$('tiny').oninput = rounding
rounding()
