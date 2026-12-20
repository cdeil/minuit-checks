const $ = (id) => document.getElementById(id)
const rows = await fetch('./photons.json').then((response) => {
  if (!response.ok) throw new Error('Missing native fit results')
  return response.json()
})
function fmt(value) {
  return value !== 0 && Math.abs(value) < 1e-4
    ? value.toExponential(1).replace('e-', 'e−')
    : String(Number(value.toPrecision(5)))
}
function profile(on, x) {
  const signal = 10 * x
  const v = on + 50 - 6 * signal
  const disc = Math.hypot(v, 2 * Math.sqrt(300 * signal))
  const b = v >= 0 ? (v + disc) / 12 : (100 * signal) / (disc - v)
  const cost = (n, mu) => 2 * (mu - n + n * Math.log(n / mu))
  return cost(on, signal + b) + cost(50, 5 * b)
}
function draw(on, upper, { best, lo, hi, x, good }) {
  const w = hi - lo
  const start = Math.max(0, lo - 0.4 * w)
  const end = Math.min(upper, Math.max(hi + 0.4 * w, x + 0.12 * w))
  const max = good ? 2.5 : 6
  const X = (f) => 48 + (348 * (f - start)) / (end - start)
  const Y = (d) => 168 - (136 * d) / max
  const base = profile(on, best)
  const delta = (f) => profile(on, f) - base
  const points = Array.from({ length: 251 }, (_, i) => {
    const f = start + ((end - start) * i) / 250
    return X(f) + ',' + Y(delta(f))
  })
  const text = (x, y, s, anchor = 'middle') => `<text x="${x}" y="${y}" text-anchor="${anchor}">${s}</text>`
  const tick = (f) => text(X(f), 190, Number(f.toPrecision(3)))
  const fitMarker = good
    ? ''
    : `<circle cx="${X(x)}" cy="${Y(delta(x))}" r="5" fill="var(--orange)"/>` +
      text(X(x) - 10, Y(delta(x)) + 4, 'Fitted x', 'end')
  $('profile').innerHTML =
    `<svg viewBox="0 0 442 202" role="img" aria-label="Profile cost versus flux x. Reference interval from ${fmt(lo)} to ${fmt(hi)}.">
  <defs><clipPath id="window"><rect x="46" y="23" width="352" height="148" /></clipPath></defs>
  <rect x="${X(lo)}" y="${Y(1)}" width="${X(hi) - X(lo)}" height="${Y(0) - Y(1)}" fill="#d2eadb"/>
  <path class="axis" d="M48 22V168H396" fill="none"/>
  <path d="M48 ${Y(1)}H396" stroke="var(--orange)" stroke-width="1.8" stroke-dasharray="6 4"/>
  <polyline clip-path="url(#window)" points="${points.join(' ')}" fill="none" stroke="var(--green)" stroke-width="2.8"/>
  <path d="M${X(lo)} 168H${X(hi)}" stroke="var(--green)" stroke-width="4"/>
  <circle cx="${X(best)}" cy="168" r="5" fill="white" stroke="var(--green)" stroke-width="2.5"/>
  ${fitMarker}${text(8, 15, 'Δcost', 'start')}${text(35, Y(0) + 4, '0', 'end')}${text(35, Y(1) + 4, '1', 'end')}${text(35, Y(max) + 4, max, 'end')}
  ${tick(lo)}${tick(hi)}${text(428, 173, 'x')}
  </svg>`
}
function interval(label, result) {
  const td =
    result === null
      ? '<td colspan="2">Skipped</td>'
      : result.valid
        ? `<td>${fmt(result.low)}</td><td>${fmt(result.high)}</td>`
        : '<td colspan="2" class="inaccurate">Invalid</td>'
  return `<tr><th>${label}</th>${td}<td>${result?.calls ?? '–'}</td></tr>`
}
function render() {
  const on = +$('on').value
  const limit = $('range').value
  const upper = limit === 'none' ? Infinity : +limit
  const mode = $('scale').value
  const { fit, base, minos } = rows[[on, limit, mode].join('/')]
  draw(on, upper, fit)
  $('reference').textContent = 'Best x = ' + fmt(fit.best)
  $('first').textContent = 'First x = ' + fmt(fit.first)
  $('estimate').innerHTML = `MIGRAD reports <b>x = ${fmt(fit.x)}</b> as valid in ${fit.n} calls.`
  $('intervals').innerHTML =
    interval('Reference', { low: fit.lo, high: fit.hi, valid: true }) +
    interval('MINOS', base) +
    interval('With patch', minos)
  let result
  if (!fit.good)
    result = `<b class="inaccurate">MIGRAD missed the minimum.</b> The cost is ${fmt(fit.excess)} too high. We skip MINOS. Switch the scale to <b>Initial step</b> to see the same data fitted again.`
  else if (!base.valid)
    result = `<b>There is no room to move left.</b> MINOS tries anyway, then flags its fallback of ${fmt(base.low).replace('-', '−')} as invalid. The patch stops at zero and searches only to the right.`
  else if (fit.hi === upper)
    result =
      '<b>The upper limit cuts the interval short.</b> The cost is still below the threshold at x = 4. Both builds stop there.'
  else if (fit.lo === 0)
    result =
      '<b>The lower limit cuts the interval short.</b> The fit left a small positive distance to zero. MINOS detected the limit in both builds.'
  else
    result =
      '<b>Both crossings are inside the limits.</b> MINOS finds them by fitting the background again at each trial flux. The patch leaves this search unchanged.'
  $('result').innerHTML = result
  $('units').innerHTML =
    mode === 'step'
      ? 'Divide by the initial physical step, 0.1 × 10⁻¹². One step becomes <b>1</b>. This manual choice works even with zero initial flux.'
      : 'The default power-of-ten rule uses the initial flux. At zero, Gammapy keeps the existing scale of 1. One step stays at <b>10⁻¹³</b>.'
  $('example').textContent = fit.good ? 'Try a failed fit' : 'Back to zero flux'
}
for (const id of ['on', 'range', 'scale']) $(id).addEventListener('change', render)
$('example').addEventListener('click', () => {
  const showFailure = $('example').textContent === 'Try a failed fit'
  $('on').value = showFailure ? '55' : '3'
  $('range').value = 'none'
  $('scale').value = showFailure ? 'power' : 'step'
  render()
})
render()
