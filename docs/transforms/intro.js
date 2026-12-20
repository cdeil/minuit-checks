import { cases, lossExample, sample } from './example.mjs'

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
  animation = 0

function label(x, y, value, anchor = 'middle') {
  return '<text x="' + x + '" y="' + y + '" text-anchor="' + anchor + '">' + value + '</text>'
}

// Use the same vertical scale on both cost plots. Only the horizontal coordinate changes.
function plot(id, left, right, range, height, fn, title, angle = false) {
  const [a, b] = range
  const X = (v) => left + ((v - a) * (right - left)) / (b - a)
  const Y = (v) => 199 - (159 * (v - height[0])) / (height[1] - height[0])
  const ticks = right - left > 300 ? 4 : 2
  let body = label((left + right) / 2, 20, title)
  for (let i = 0; i <= ticks; i++) {
    const t = a + ((b - a) * i) / ticks
    const name = angle ? sineTicks[(4 * i) / ticks] : +t.toFixed(1)
    body += '<path class="grid" d="M' + X(t) + ' 40 V199"/>' + label(X(t), 224, name)
  }
  for (const i of [0, 0.5, 1]) {
    const v = height[0] + (height[1] - height[0]) * i
    body += `<path class="grid" d="M${left} ${Y(v)} H${right}"/>` + label(left - 9, Y(v) + 5, fmt(v), 'end')
  }
  const main = id !== 'external' && model.edge !== null
  if (main) {
    const from = X(angle ? -Math.PI / 2 : 0)
    const to = X(angle ? Math.PI / 2 : b)
    body += `<rect fill="#1e846b" opacity=".065" x="${from}" y="40" height="159" width="${to - from}"/>`
  }
  for (let q = 0; q < 4; q++) {
    const points = Array.from({ length: 101 }, (_, i) => {
      const v = a + ((b - a) * (q + i / 100)) / 4
      return X(v) + ',' + Y(fn(v))
    })
    const dashed = main && (angle ? q === 0 || q === 3 : q < 2)
    body += `<polyline fill="none" stroke="#146552" stroke-width="3"
        stroke-dasharray="${dashed ? '6 4' : 'none'}" points="${points.join(' ')}"/>`
  }
  body += `<clipPath id="clip-${id}"><rect x="${left - 6}" y="30" width="${right - left + 12}" height="180"/></clipPath><g id="dot-${id}"></g>`
  function point(v, slope) {
    const x = X(v),
      y = Y(fn(v)),
      half = (b - a) * 0.105
    const tangent = `M${X(v - half)} ${Y(fn(v) - slope * half)}L${X(v + half)} ${Y(fn(v) + slope * half)}`
    $('dot-' + id).innerHTML = `
      <path d="M${x} 199V${y}H${left}" stroke="#526962" stroke-dasharray="4 3" fill="none"/>
      <path d="${tangent}" stroke="#b53f0c" stroke-width="3.5" clip-path="url(#clip-${id})"/>
      <circle cx="${x}" cy="${y}" r="6.5" stroke="white" stroke-width="2" fill="#b53f0c"/>`
  }
  return { body, point }
}

function update() {
  const u = (Number(position.value) * model.span) / 1000
  const { x, dx, cost, physical, internal } = sample(model, u, target)
  plots[0].point(u, dx)
  plots[1].point(x, physical)
  plots[2].point(u, internal)
  text('u', 'u = ' + fmt(u))
  text('x', 'x = ' + fmt(x))
  text('dx', 'dx/du = ' + fmt(dx))
  text('physical', 'dF/dx = ' + fmt(physical))
  text('internal', 'dF/du = ' + fmt(internal))
  text('outcome', 'F = ' + fmt(cost))
  const atEdge = dx === 0
  let message
  if (atEdge) {
    const better = (x === model.range[0] && physical < 0) || (x === model.range[1] && physical > 0)
    message = better
      ? 'The internal slope is zero. Yet a step ' +
        (physical < 0 ? 'right' : 'left') +
        ' in x lowers the cost. Try moving inward.'
      : 'The internal slope is zero. Here any allowed move raises the cost. Staying at this limit is correct.'
  } else if (model.edge === null) {
    message = 'Both plots show the same parabola. Its lowest point is at x = ' + fmt(target) + '.'
  } else if (Math.abs(physical) < 1e-10) {
    message = 'The model has reached the target. Its own slope is zero here, even before conversion.'
  } else {
    message =
      'Multiply the physical slope by the conversion slope to get MINUIT’s slope. ' +
      (dx < 0 ? 'Here increasing u decreases x.' : 'Here increasing u increases x.')
  }
  if ($('lesson').textContent !== message) text('lesson', message)
}

function stop() {
  cancelAnimationFrame(animation)
  animation = 0
  text('swing', 'Play')
}
function goTo(value) {
  stop()
  position.value = value
  update()
}
function choose(index, newOutside) {
  stop()
  model = cases[index]
  outside = newOutside
  target = outside ? model.outside : 2
  models.forEach((b, i) => b.setAttribute('aria-pressed', i === index))
  goals.forEach((b, i) => b.setAttribute('aria-pressed', Boolean(i) === outside))
  goals[1].textContent = 'Target ' + (model.outside > 0 ? '+' : '') + fmt(model.outside)
  text('bounds', model.bounds)
  text('rule', model.rule)
  text('cost', 'F(x) = (x ' + (target < 0 ? '+' : '−') + ' ' + Math.abs(target) + ')²')
  text('shape', model.note + (model.edge === null ? '' : ' Solid = branch used for the inverse.'))
  text('turn', model.edge === null ? 'At zero' : 'At limit')
  text('move', model.edge === null ? 'Go to target' : 'Try a step inward')
  const urange = [-model.span, model.span]
  const height = [0, Math.max(...model.range.map((v) => (v - target) ** 2))]
  const angle = index === 0
  plots = [
    plot('transform', 50, 510, urange, model.range, model.x, 'x against u', angle),
    plot('external', 45, 245, model.range, height, (x) => (x - target) ** 2, 'Your cost F(x)'),
    plot(
      'internal',
      315,
      515,
      urange,
      height,
      (u) => sample(model, u, target).cost,
      'MINUIT’s cost F(x(u))',
      angle,
    ),
  ]
  $('map-curve').innerHTML = plots[0].body
  $('cost-curves').innerHTML = plots[1].body + plots[2].body
  goTo(index === 0 ? -500 : 0)
}

$('swing').onclick = () => {
  if (animation) return stop()
  const start = performance.now()
  function frame(now) {
    const t = Math.min(1, Math.max(0, (now - start) / 8200))
    position.value = -1000 + 2000 * t
    update()
    if (t < 1) animation = requestAnimationFrame(frame)
    else stop()
  }
  animation = requestAnimationFrame(frame)
  text('swing', 'Pause')
}
position.oninput = () => {
  stop()
  update()
}
$('turn').onclick = () => goTo(model === cases[0] ? -500 : 0)
$('move').onclick = () =>
  goTo(
    model === cases[0] ? (Number(position.value) > 0 ? 333 : -333) : model.edge === null ? 250 * target : 225,
  )
models.forEach((b, i) => (b.onclick = () => choose(i, outside)))
goals.forEach((b, i) => (b.onclick = () => choose(cases.indexOf(model), Boolean(i))))
document.querySelectorAll('[data-test]').forEach(
  (button) =>
    (button.onclick = () => {
      choose(0, button.dataset.test === '1')
      $('cases').scrollIntoView({ block: 'start' })
    }),
)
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
