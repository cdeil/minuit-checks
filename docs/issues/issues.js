import { observation, velocity, interpolation, spacing, start, level, score, miss } from './numeric.mjs'
const $ = (id) => document.getElementById(id)
const line = (points, color, width = 2, dash = '') =>
  `<polyline points="${points.join(' ')}" fill="none" stroke="${color}" stroke-width="${width}" stroke-dasharray="${dash}"/>`
const dot = (x, y, r, fill) =>
  `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke="white" stroke-width="1"/>`
const label = (x, y, s, anchor = 'middle') => `<text x="${x}" y="${y}" text-anchor="${anchor}">${s}</text>`
const orange = '#ad4317',
  green = '#126552'
const names = { rust: 'minuit2-rs 0.7.1', pr64: 'minuit2-rs #64 · 815880c', goofit: 'ROOT C++ 6.42.00' }
const percent = (v) => (v < 1e-10 ? '&lt;10⁻⁸%' : (100 * v).toPrecision(4) + '%')
const round = (v) => Number(v.toFixed(5))

function initContours(data) {
  let key = 'rust',
    n = 8
  const px = (v) => 215 + 123 * v
  const py = (v) => 152 - 123 * v
  const rows = Object.entries(names).map(([id, name]) => {
    const row = $('levels').tBodies[0].insertRow()
    row.innerHTML = `<th><button class="cell">${name}</button></th><td></td><td></td>`
    row.querySelector('button').onclick = () => {
      key = id
      draw()
    }
    return { row, id }
  })
  const density = $('density').querySelectorAll('button')
  for (const b of density)
    b.onclick = () => {
      n = Number(b.dataset.n)
      draw()
    }

  function draw() {
    for (const b of density) b.setAttribute('aria-pressed', Number(b.dataset.n) === n)
    for (const { row, id } of rows) {
      const { error, outside } = score(data[id][n])
      row.querySelector('button').setAttribute('aria-pressed', id === key)
      row.cells[1].textContent = outside + ' / ' + n
      row.cells[1].className = outside ? 'bad' : 'pass'
      row.cells[2].innerHTML = percent(error)
    }
    const points = data[key][n]
    const {
      worst: [x, y],
      error,
    } = score(points)
    $('solver-name').textContent = names[key]
    let svg = '<path d="M56 152H374 M215 8V296" class="axis"/>'
    for (const v of [-1, 1]) {
      svg += label(px(v) + 19 * v, 177, v) + label(190, py(v) - 9 * v + 4, v, 'end')
    }
    svg += label(387, 157, 'x') + label(228, 17, 'y')
    svg +=
      '<circle cx="215" cy="152" r="123" fill="none" stroke="#698880" stroke-width="2.5" stroke-dasharray="6 4"/>'
    svg += line(
      [...points, points[0]].map(([x, y]) => [px(x), py(y)]),
      green,
      1.3,
    )
    for (const p of points) svg += dot(px(p[0]), py(p[1]), n === 8 ? 6 : 3.7, miss(p) > 0.01 ? orange : green)
    if (error > 1e-10)
      svg += `<circle cx="${px(x)}" cy="${py(y)}" r="9" stroke="#142b2e" fill="none" stroke-width="1.7"/>`
    $('circle').innerHTML = svg
    $('circle-caption').textContent =
      error < 1e-10
        ? 'All eight vertices lie on the circle to roundoff. Lines connect the returned vertices.'
        : `Largest miss (ring) at (${round(x)}, ${round(y)}). Profile cost ${round(level([x, y]))}, target 1.`
    const [title, reason] =
      key === 'rust'
        ? [
            'Holding z fixed changes the answer',
            'The old midpoint search keeps z = 0. At (−1/√11, 1/√11) that gives a cost of 1. Let z move and the cost drops to 2/11.',
          ]
        : key === 'pr64'
          ? [
              'Refitting z restores the circle',
              'The proposed minuit2-rs change profiles the other parameters during the search. All returned points in both runs are within 0.1% of the target cost.',
            ]
          : n === 8
            ? [
                'Try 64 points',
                'More points make the polygon look smoother. Check the cost at the new vertices to see whether it is also more accurate.',
              ]
            : [
                'A correction goes too far',
                'ROOT accepts a chord midpoint within 1%, then returns a predicted offset. None of the 24 vertices outside 1% was evaluated at its final coordinates.',
              ]
    $('why-title').textContent = title
    $('why').textContent = reason
  }
  draw()
}
fetch('points.json')
  .then((r) => r.json())
  .then(initContours)
  .catch(() => {
    $('circle-caption').textContent = 'Cannot read the recorded points. Serve this site over HTTP.'
  })

function orbit() {
  const n = 4 ** Number($('samples').value)
  const t = observation
  const x = (t) => 54 + (462 * (t - start)) / spacing
  const y = (v) => 99 - v * 1.35
  const path = (count) =>
    Array.from({ length: count + 1 }, (_, i) => {
      const t = start + (spacing * i) / count
      return [x(t), y(velocity(t))]
    })
  const v = velocity(t),
    projected = interpolation(n)
  let svg = ''
  for (const val of [-50, 0, 50])
    svg += `<path class="grid" d="M54 ${y(val)}H516"/>` + label(46, y(val) + 4, val, 'end')
  for (const day of [0, 2, 4, 6]) svg += label(x(start + day), 207, '+' + day + ' d')
  svg += `<path d="M${x(t)} 12 V185" stroke="#92a29f" stroke-dasharray="3 4"/>`
  svg += line(path(400), green, 3) + line(path(n), orange, 2.4, '6 4')
  svg += dot(x(t), y(v), 5, green) + dot(x(t), y(projected), 4, orange)
  svg += label(516, 207, 'time', 'end')
  $('orbit').innerHTML = svg
  $('sample-count').textContent = (239 * n + 1).toLocaleString('en-US') + ' total'
  $('samples').setAttribute('aria-valuetext', $('sample-count').textContent)
  const signed = (v) => (v > 0 ? '+' : '') + v.toFixed(2)
  $('orbit-note').innerHTML =
    `At the marked observation time, <strong class="cool">model ${signed(v)}</strong>, <strong class="hot">dashed line ${signed(projected)}</strong> m/s. Grid spacing ${(spacing / n).toPrecision(3)} days.`
}
$('samples').oninput = orbit
orbit()
