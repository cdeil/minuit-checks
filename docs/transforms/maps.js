const el = (id) => document.getElementById(id)
const upper = [...el('limits').children]
const sqrt2 = Math.sqrt(2)
const quadratic = (u) => {
  const d = Math.abs(u - 4 * sqrt2 * Math.round(u / (4 * sqrt2)))
  return d <= sqrt2 ? d * d : 4 - (2 * sqrt2 - d) ** 2
}
const maps = [
  [
    [
      'Local sine',
      '4 sin²(u/2)',
      (u) => 4 * Math.sin(u / 2) ** 2,
      'Smooth turn at each end. The lower limit is at u = 0.',
      'The same curve as MINUIT, with the origin and units changed. The next peak is at π.',
    ],
    [
      'Two parabolas',
      'u² near zero',
      quadratic,
      'Same flat ends. Curvature jumps at the middle.',
      'Join x = u² to x = 4 − (2√2 − u)² at u = √2. Reflect at each end. The slope matches where the two pieces join.',
    ],
    [
      'Sigmoid',
      '4 / (1 + exp(−u))',
      (u) => 4 / (1 + Math.exp(-u)),
      'Smooth, but reaches neither end at finite u.',
      'The steeper middle makes a familiar S shape. Pushing x closer to either limit needs larger and larger |u|.',
    ],
    [
      'Linear fold',
      '|u| near zero',
      (u) => 4 - Math.abs(4 - Math.abs(u)),
      'Keeps a slope, but has a sharp corner at each end.',
      'A tiny step across the corner flips the slope. A quadratic approximation there is unreliable.',
    ],
  ],
  [
    [
      'Square root',
      '√(1 + u²) − 1',
      (u) => (u * u) / (Math.hypot(u, 1) + 1),
      'Flat at zero. Nearly linear far away.',
      'MINUIT uses this curve for a single lower bound. Near zero, x is approximately u²/2.',
    ],
    [
      'Parabola',
      'u²',
      (u) => u * u,
      'Simple and smooth. Steps grow far from zero.',
      'A step of 0.1 from u = 0 changes x by 0.01. The same step from 1 changes x by 0.21.',
    ],
    [
      'Softplus',
      'log(1 + exp u)',
      (u) => Math.log1p(Math.exp(u)),
      'Nearly linear on the right. Zero requires u → −∞.',
      'A smooth alternative for a positive value. There is no finite internal start for an exact zero.',
    ],
    [
      'Absolute value',
      '|u|',
      Math.abs,
      'Linear away from zero. The slope jumps there.',
      'At zero, any small step in u moves x to the right. There is no unique derivative to give MIGRAD.',
    ],
  ],
]
let selected = 0
function show(group) {
  upper.forEach((b, i) => b.setAttribute('aria-pressed', String(i === group)))
  const options = el('options')
  options.replaceChildren()
  maps[group].forEach(([name, , , note], i) => {
    const b = document.createElement('button')
    b.innerHTML = '<b>' + name + '</b><span>' + note + '</span>'
    b.onclick = () => draw(group, i)
    options.append(b)
  })
  draw(group, selected)
}
function draw(group, index) {
  selected = index
  const [name, formula, fn, , caption] = maps[group][index]
  el('formula').textContent = name + ' · x = ' + formula
  el('caption').textContent = caption
  Array.from(el('options').children).forEach((b, i) => b.setAttribute('aria-pressed', String(i === index)))
  const X = (u) => 38 + 49 * (u + 3.5)
  const Y = (x) => 167 - 36 * x
  const lines = [
    '<defs><clipPath id="window"><rect x="36" y="6" width="399" height="164"/></clipPath></defs>',
  ]
  for (let y = 0; y <= 4; y++)
    lines.push(
      '<path d="M37 ' +
        Y(y) +
        ' H432" stroke="var(--line)"/><text x="21" y="' +
        (Y(y) + 5) +
        '">' +
        y +
        '</text>',
    )
  for (let u = -3; u <= 4; u++)
    lines.push('<text x="' + X(u) + '" y="188" text-anchor="middle">' + u + '</text>')
  lines.push(
    '<path d="M37 9V167H432M' +
      X(0) +
      ' 9V167" fill="none" stroke="#82968f"/><text x="5" y="14">x</text><text x="431" y="188">u</text>',
  )
  if (!group) lines.push('<path d="M37 23H432" stroke="var(--orange)" stroke-dasharray="4,3"/>')
  lines.push('<g clip-path="url(#window)">')
  for (const [i, [, , curve]] of maps[group].entries()) {
    if (i === index) continue
    lines.push(polyline(curve, '#bdcec8', 1.5))
  }
  lines.push(
    polyline(fn, 'var(--green)', 3),
    '<circle cx="' + X(0) + '" cy="' + Y(fn(0)) + '" r="4" fill="var(--orange)"/></g>',
  )
  el('mapplot').innerHTML = lines.join('')
  el('mapplot').setAttribute('aria-label', name + ', x = ' + formula + '. ' + caption)
  function polyline(fn, color, width) {
    const points = Array.from({ length: 401 }, (_, j) => {
      const u = -3.5 + j / 50
      return X(u) + ',' + Y(fn(u))
    })
    return (
      '<polyline points="' +
      points.join(' ') +
      '" fill="none" stroke="' +
      color +
      '" stroke-width="' +
      width +
      '"/>'
    )
  }
}
upper.forEach((b, i) => (b.onclick = () => show(i)))
show(0)

const methods = [
  ['minuit', 'MINUIT limits'],
  ['scaled', '+ step scaling'],
  ['local', 'Local sine / root'],
  ['simple', 'Parabolas'],
  ['logistic', 'Sigmoid / softplus'],
  ['inset', '+ larger inset'],
  ['fold', 'Linear fold'],
]
const direct = [
  ['lbfgsb', 'L-BFGS-B'],
  ['lbfgsb60', '+ longer search'],
  ['trf', 'TRF'],
  ['dogbox', 'Dogbox'],
  ['bobyqa', 'BOBYQA'],
]
const row = (name, values) =>
  '<tr><td>' + name + '</td>' + values.map((v) => '<td>' + v + '</td>').join('') + '</tr>'
const data = await fetch('./maps.json').then((r) => r.json())
function score() {
  const values = data.methods[el('platform').selectedIndex]
  const suffix = el('grad').selectedIndex === 0 ? 'A' : 'N'
  for (const [id, labels] of [
    ['maps', methods],
    ['direct', direct],
  ]) {
    el(id).innerHTML = labels
      .map(([key, label]) => {
        const tag = key + (key === 'bobyqa' ? 'N' : suffix)
        const [a, b] = [values[tag + 'near'], values[tag + 'far']]
        return row(label, [a[0], b[0], a[1] + b[1]])
      })
      .join('')
  }
  const [, misses, caught] = values['local' + suffix + 'far']
  el('interpretation').textContent =
    'The local sine missed the answer and reported success ' +
    misses +
    ' times on long searches. A trial against the physical gradient found a better allowed point in ' +
    caught +
    ' of them.'
}
el('grad').onchange = el('platform').onchange = score
score()
const labels = {
  'base-native': 'Parent · long double',
  'base-double': 'Parent · double',
  'draft-native': 'Draft · long double',
  'draft-double': 'Draft · double',
  'narrow-double': 'Old band · double',
  'percent-double': 'Outer 1% · double',
}
el('engine').innerHTML = Object.entries(labels)
  .map(([k, label]) =>
    row(
      label,
      data.precision.map((d) => d[k][0][0]),
    ),
  )
  .join('')
el('counts').textContent = data.precision.map((d) => d['draft-native'][2][0]).join(' / ')
