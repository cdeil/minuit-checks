import { byId as $, engines, methods, number, fatal } from '../engines.js'
const limitData = await fetch('../limits/native.json').then((r) => r.json())
const properties = {
  values: ['x', 'y'],
  fval: ['Fmin'],
  errors: ['x step / error', 'y step / error'],
  covariance: ['Cov xx', 'Cov xy', 'Cov yy'],
  minos: ['x lower', 'x upper', 'y lower', 'y upper'],
}
const cost = ([x, y]) => x * x + ((y - 0.45 * x - 0.18 * x * x) / 0.55) ** 2
const fmt = (x) => (typeof x === 'number' ? number(x, 14) : String(x))
const row = (label, x, ref, tol) => ({
  label,
  x,
  ref,
  delta: Math.abs(x - ref),
  ok: Number.isFinite(x) && Number.isFinite(ref) && Math.abs(x - ref) <= tol,
})

function fitChecks(actual, ref) {
  const fields = [row('Calls', actual.calls.length, ref.calls, 0), row('Valid', +actual.valid, +ref.valid, 0)]
  for (const [key, labels] of Object.entries(properties)) {
    if (actual[key] === null && ref[key] === null) continue
    const values = [actual[key]].flat(2),
      expected = [ref[key]].flat(2)
    labels.forEach((name, i) => fields.push(row(name, values[i], expected[i], 1e-10)))
  }
  let max = 0
  for (const point of [...actual.calls, [...actual.values, actual.fval]]) {
    const f = cost(point)
    max = Math.max(max, Math.abs(point[2] - f) / Math.max(1, Math.abs(f)))
  }
  fields.push(row('Largest scaled F residual', max, 0, 1e-10))
  return fields
}
async function limits(api, ref, id) {
  const { x, lower, upper, rows } = limitData
  return Promise.all(
    upper.map(async (b, i) => {
      const expected = ref.roundTrips?.[i].value ?? rows[id === 'fortran' ? 'cernlib' : 'rust'][i]
      return row(
        'b = ' + b.toExponential(),
        await api.roundTrip(x, lower, b),
        expected,
        Math.abs(expected) * 1e-10,
      )
    }),
  )
}
function inspect(btn, title, fields) {
  document
    .querySelectorAll('#results button')
    .forEach((b) => b.setAttribute('aria-pressed', String(b === btn)))
  $('target').textContent = title
  $('stat').innerHTML =
    '<div class="scroll"><table class="numbers"><thead><tr><th>Quantity</th><th>Browser</th><th>Reference</th><th>Absolute gap</th></tr></thead><tbody>' +
    fields
      .map(
        ({ label, x, ref, delta, ok }) =>
          '<tr><th>' +
          label +
          '</th><td>' +
          fmt(x) +
          '</td><td>' +
          fmt(ref) +
          '</td><td class="' +
          (ok ? 'pass' : 'bad') +
          '">' +
          (delta === 0 ? '0' : delta.toExponential(3)) +
          '</td></tr>',
      )
      .join('') +
    '</tbody></table></div>'
}
let include = false
async function run() {
  $('check').disabled = $('include').disabled = true
  $('verdict').textContent = 'Running…'
  $('results').replaceChildren()
  $('target').textContent = $('stat').textContent = ''
  let failures = 0,
    passed = 0
  await Promise.all(
    Object.entries(engines).map(async ([id, engine]) => {
      const tr = $('results').insertRow()
      tr.insertCell().textContent = engine.name
      const status = tr.insertCell()
      status.colSpan = 5
      const url = '../wasm/' + id + '-native.json'
      tr.insertCell().innerHTML = '<a href="' + url + '">JSON ↓</a>'
      if (id === 'iminuit' && !include) {
        status.textContent = 'Optional download · select Include Python'
        return
      }
      status.textContent = id === 'iminuit' ? 'Loading Python…' : 'Running…'
      try {
        const [api, ref] = await Promise.all([engine.load(), fetch(url).then((r) => r.json())])
        const sets = []
        for (const name of methods) {
          const res = await api.fit(name, ...ref.start)
          sets.push(fitChecks(res, ref.fits[name]))
        }
        sets.push(await limits(api, ref, id))
        status.remove()
        sets.forEach((fields, i) => {
          const cell = tr.insertCell(i + 1)
          const good = fields.every((x) => x.ok)
          const method = methods[i]?.toUpperCase() ?? 'Limits'
          if (good) passed++
          else failures++
          cell.innerHTML =
            '<button class="cell ' +
            (good ? 'pass' : 'bad') +
            '">' +
            (good ? 'Match' : 'Differs') +
            '</button>'
          const btn = cell.firstChild
          btn.setAttribute('aria-label', engine.name + ' ' + method + ' ' + btn.textContent)
          btn.onclick = () => inspect(btn, engine.name + ' · ' + method, fields)
          if (id === 'goofit' && i === 4 && !$('target').textContent) btn.click()
        })
      } catch (error) {
        fatal(status, error)
        failures += 5
      }
    }),
  )
  $('verdict').textContent = passed + ' of ' + (passed + failures) + ' checks match'
  $('verdict').className = failures ? 'bad' : 'pass'
  $('check').disabled = $('include').disabled = false
}
$('check').onclick = run
$('include').onclick = () => {
  include = true
  $('include').hidden = true
  run()
}
run()
