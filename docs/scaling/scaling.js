const $ = (id) => document.getElementById(id)
const data = await fetch('./measurements.json').then((r) => {
  if (!r.ok) throw new Error('Could not load recorded fits')
  return r.json()
})
function number(value) {
  return String(Number(value.toPrecision(6))).replace('e-', 'e−')
}
function addRow(body, label, values, inaccurate = false) {
  const row = body.insertRow()
  const header = document.createElement('th')
  header.scope = 'row'
  header.textContent = label
  row.append(header)
  for (const value of values) row.insertCell().textContent = number(value)
  if (inaccurate) row.className = 'inaccurate'
}
const policies = ['raw', 'scale10']
const choices = [...$('policy').querySelectorAll('button')]
function gammapy(index) {
  choices.forEach((b, i) => b.setAttribute('aria-pressed', String(i === index)))
  const rows = data.gammapy.filter((r) => r.method === policies[index])
  const [input, step] = rows[0].values
  $('flow').innerHTML =
    '<span>Start <strong>' +
    number(input) +
    '</strong></span><span>Step <strong>' +
    number(step) +
    '</strong></span><span>Divisor <strong>' +
    (index ? '10⁻¹²' : '1') +
    '</strong></span>'
  $('gammapy').replaceChildren()
  const labels = { inf: '≥ 0', 4: '[0, 4]', '1e+09': '[0, 10⁹]' }
  for (const { upper, values } of rows) addRow($('gammapy'), labels[upper], values.slice(2, 5))
}
choices.forEach((b, i) => b.addEventListener('click', () => gammapy(i)))
gammapy(1)

function root() {
  const bounds = $('bounds').value
  $('root').replaceChildren()
  const labels = { '1e-12': '10⁻¹²', 1: '1', 1000000000000: '10¹²' }
  for (const row of data.root.filter((r) => r.bounds === bounds))
    addRow($('root'), labels[row.unit], row.values, !row.accurate)
  $('why').textContent = {
    free: 'No limits at all. In large units ROOT replaces a small positive curvature by 1. MIGRAD stops 12σ away and flags the covariance as inaccurate.',
    lower:
      'The tiny flux now works. At the other extreme the curvature looks tiny. ROOT stops at 0.3 and flags the covariance as inaccurate. The proposed fixes recover 1.5 ± 0.1.',
    box: 'The angle depends on the fraction of the interval. These three fits follow the same path and start where requested.',
    wide: 'The same fraction now puts the start inside the guard band. All three fits start at 953.674, then work their way back.',
  }[bounds]
}
$('bounds').addEventListener('change', root)
root()
const names = { base: 'Stock ROOT', both: 'Two ROOT fixes', scale10: 'Power of ten', step: 'Starting step' }
for (const [key, label] of Object.entries(names)) {
  const n = data.misses[key]
  const row = document.createElement('div')
  row.innerHTML =
    label + '<span><i style="width:' + (100 * n) / data.misses.base + '%"></i></span><b>' + n + '</b>'
  $('bars').append(row)
}
