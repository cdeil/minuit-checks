// Extract the measured rows for the scaling page. Never run a simulated fit in the UI.
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

const [flux, builds, grid] = process.argv.slice(2).map((path) => readFileSync(path, 'utf8'))
const rows = (s) =>
  s
    .trim()
    .split('\n')
    .map((line) => line.trim().split(/\s+/))
const gammapy = rows(flux)
  .slice(1)
  .map(([upper, method, ...values]) => ({
    upper,
    method,
    values: values.map(Number),
  }))
assert.equal(gammapy.length, 6)
const base = builds.split('\nPR ')[0]
assert.match(base, /Base 13fa475/)
const root = rows(base)
  .filter(
    ([bounds, unit, start]) =>
      ['free', 'lower', 'wide', 'box'].includes(bounds) &&
      [1e-12, 1, 1e12].includes(Number(unit)) &&
      start === '0.3',
  )
  .map(([bounds, unit, , , first, fit, sigma, valid, accurate]) => {
    assert.equal(valid, '1')
    return { bounds, unit: Number(unit), values: [first, fit, sigma].map(Number), accurate: accurate === '1' }
  })
assert.equal(root.length, 12)
const misses = Object.fromEntries(
  rows(grid)
    .filter(([variant]) => ['base', 'both', 'scale10', 'step'].includes(variant))
    .filter(([, total]) => total === '2160')
    .map(([variant, total, pass]) => [variant, Number(total) - Number(pass)]),
)
assert.deepEqual(Object.keys(misses), ['base', 'both', 'scale10', 'step'])
assert.equal(misses.both, 76)
for (const row of [...gammapy, ...root]) assert.ok(row.values.every(Number.isFinite))
console.log(JSON.stringify({ gammapy, root, misses }, null, 2))
