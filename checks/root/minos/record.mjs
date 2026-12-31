// Extract the two native runs behind the photon example, with identical MIGRAD inputs and outputs.
import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'
import { join } from 'node:path'

const rows = {}
for (const engine of ['base', 'minos']) {
  const lines = readFileSync(join(process.argv[2], engine + '.rows'), 'utf8')
    .trim()
    .split('\n')
  assert.match(lines.shift(), /^on upper unit start step mode best low high first x /)
  assert.equal(lines.length, 2430)
  for (const line of lines) {
    const [on, upper, unit, start, step, mode, ...raw] = line.split(/\s+/)
    if (+unit !== 1e-12 || +start !== 0 || +step !== 0.1 || mode === 'raw') continue
    const [best, lo, hi, first, x, excess, valid, good, n, low, high, reported, accurate, calls] =
      raw.map(Number)
    const key = [on, upper === 'inf' ? 'none' : +upper, mode].join('/')
    assert.ok([best, lo, hi, first, x, excess, n, calls].every(Number.isFinite))
    assert.equal(valid, 1)
    assert.equal(good, Number(excess >= -1e-8 && excess <= 0.01))
    assert.equal(reported, accurate)
    const fit = { best, lo, hi, first, x, excess, n, good: Boolean(good) }
    if (engine === 'base') {
      assert.ok(!rows[key])
      rows[key] = { fit }
    }
    assert.deepEqual(rows[key].fit, fit)
    assert.ok(!rows[key][engine])
    if (good) {
      assert.ok([low, high].every(Number.isFinite))
      if (accurate) assert.ok(Math.max(Math.abs(lo - low), Math.abs(hi - high)) < (hi - lo) * 0.01)
      rows[key][engine] = { low, high, valid: Boolean(reported), calls }
    } else {
      assert.equal(calls, 0)
      rows[key][engine] = null
    }
  }
}
assert.equal(Object.keys(rows).length, 36)
for (const row of Object.values(rows)) assert.ok('minos' in row)
console.log(
  '{\n' +
    Object.entries(rows)
      .map(([key, row]) => '  ' + JSON.stringify(key) + ': ' + JSON.stringify(row))
      .join(',\n') +
    '\n}',
)
