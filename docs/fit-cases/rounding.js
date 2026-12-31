import { domain, offsets, probe, reference } from './rounding.mjs'

const byId = (id) => document.getElementById(id)
const offsetButtons = document.querySelectorAll('[data-offset]')
const xInput = byId('x')
const colors = ['#12584a', '#a33f14']
const joint = '#233933'
const names = ['left', 'right']
const left = 54,
  width = 431,
  top = 14,
  height = 172
const xPixel = (x) => left + ((x / domain + 1) * width) / 2
const fmt = (v, places) => v.toFixed(places).replace('-', '−')
let offset = offsets[0]

function append(parent, tag, attrs, text) {
  const el = document.createElementNS('http://www.w3.org/2000/svg', tag)
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v)
  if (text !== undefined) el.textContent = text
  parent.appendChild(el)
  return el
}

function chart(field) {
  const svg = byId(field)
  svg.replaceChildren()
  const common = field === 'seen' && offset === offsets[0]
  const lo = common ? -65 : 438,
    hi = common ? 1070 : 513
  const ticks = common ? [0, 250, 500, 750, 1000] : [440, 455, 470, 485, 500]
  const yPixel = (v) => top + ((hi - v) / (hi - lo)) * height
  for (const value of ticks) {
    const y = yPixel(value)
    append(svg, 'line', { x1: left, y1: y, x2: left + width, y2: y, class: 'rule' })
    append(svg, 'text', { x: left - 8, y: y + 4, 'text-anchor': 'end' }, value)
  }
  for (const x of [-0.02, -0.01, 0, 0.01, 0.02]) {
    const px = xPixel(x)
    append(svg, 'text', { x: px, y: top + height + 23, 'text-anchor': 'middle' }, x === 0 ? '0' : fmt(x, 2))
  }
  const samples = Array.from({ length: 1801 }, (_, i) => {
    const x = domain * (i / 900 - 1)
    return [xPixel(x), ...probe(x, offset).map((p) => yPixel(p[field]))]
  })
  const strokes = common ? [joint] : colors
  for (const [i, color] of strokes.entries()) {
    const d = samples.map((p, j) => (j ? 'L' : 'M') + p[0].toFixed(2) + ' ' + p[i + 1].toFixed(2)).join('')
    append(svg, 'path', { d, stroke: color, class: 'curve' + (i ? ' dash' : '') })
  }
  const line = append(svg, 'line', { y1: top, y2: top + height, class: 'pointer' })
  const marks = strokes.map((color) => append(svg, 'circle', { r: 5.2, fill: color, class: 'mark' }))
  return (x, rows) => {
    const px = xPixel(x)
    line.setAttribute('x1', px)
    line.setAttribute('x2', px)
    marks.forEach((mark, i) => {
      mark.setAttribute('cx', px)
      mark.setAttribute('cy', yPixel(rows[i][field]))
      mark.setAttribute('fill', rows[0][field] === rows[1][field] ? joint : strokes[i])
    })
  }
}

let updateExact, updateSeen
function move() {
  const x = xInput.valueAsNumber / 1e6
  const rows = probe(x, offset)
  byId('position').value = fmt(x, 6)
  xInput.setAttribute('aria-valuetext', x.toFixed(6))
  updateExact(x, rows)
  updateSeen(x, rows)
  names.forEach((name, i) => {
    byId('before-' + name).textContent = fmt(rows[i].exact, 3)
    byId('after-' + name).textContent = fmt(rows[i].seen, 3)
  })
}

function redraw() {
  for (const button of offsetButtons) button.setAttribute('aria-pressed', Number(button.dataset.offset) === offset)
  byId('outcome').textContent =
    offset === offsets[0]
      ? 'At 8192.5 the two curves collapse to a single staircase. Both minima lie on its flat bottom.'
      : offset === 0
        ? 'Without the offset, the two curves are distinct after rounding. At this scale they follow the original costs closely.'
        : 'At 64.5 the steps are small enough to distinguish the curves, though some parameter values still give the same reading.'
  updateExact = chart('exact')
  updateSeen = chart('seen')
  move()
}
for (const button of offsetButtons) {
  button.addEventListener('click', () => {
    offset = Number(button.dataset.offset)
    redraw()
  })
}
for (const button of document.querySelectorAll('[data-pick]')) {
  button.addEventListener('click', () => {
    const sign = Number(button.dataset.pick)
    xInput.value = sign === 0 ? 0 : Math.round(1e6 * reference(sign).center)
    move()
  })
}
xInput.addEventListener('input', move)
redraw()
byId('lab').hidden = false
