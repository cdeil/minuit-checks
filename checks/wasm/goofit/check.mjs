// Run with Node 22.12+ to compare the shipped Wasm module to the saved native results.
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { readFile, writeFile } from 'node:fs/promises'
import { fit, roundTrip, minimize } from '../../../docs/wasm/goofit.js'

const fixture = new URL('../../../docs/wasm/goofit-native.json', import.meta.url)
const methods = ['migrad', 'simplex', 'hesse', 'minos']
const start = [-2.7, 1.6]
const cases = [1e6, 1e9, 1e12].map((upper) => [1.5, 0, upper])

function measure(executable, commit) {
  const input = [start, ...cases].map((row) => row.join(' ')).join('\n') + '\n'
  const lines = execFileSync(executable, { input, encoding: 'utf8' }).trim().split('\n')
  assert.equal(lines.length, methods.length + cases.length)
  const fits = {}
  for (const name of methods) {
    const row = lines.shift().split(/\s+/).map(Number)
    assert.equal(row.length, 14)
    assert.equal(row[0], 1, name)
    assert.ok(Number.isInteger(row[13]) && row[13] > 0, name)
    fits[name] = {
      valid: true,
      values: row.slice(1, 3),
      fval: row[3],
      errors: row.slice(4, 6),
      covariance: name === 'simplex' ? null : row.slice(6, 9),
      minos: name === 'minos' ? [row.slice(9, 11), row.slice(11, 13)] : null,
      calls: row[13],
    }
  }
  const roundTrips = cases.map(([x, lower, upper], i) => ({ x, lower, upper, value: Number(lines[i]) }))
  return { commit, start, fits, roundTrips }
}

// The fit quantities are order one or smaller, including values close to zero.
// The sine conversion spans six decades and needs a relative comparison.
function checkField(actual, expected, label) {
  if (Array.isArray(expected)) {
    assert.equal(actual.length, expected.length, label)
    return Math.max(...expected.map((x, i) => checkField(actual[i], x, `${label}[${i}]`)))
  }
  if (expected === null) {
    assert.equal(actual, null, label)
    return 0
  }
  const delta = Math.abs(actual - expected)
  assert.ok(
    Number.isFinite(actual) && Number.isFinite(expected) && delta <= 1e-10,
    `${label} Wasm ${actual}, native ${expected}`,
  )
  return delta
}

const [executable, commit, option] = process.argv.slice(2)
const reference = executable ? measure(executable, commit) : JSON.parse(await readFile(fixture, 'utf8'))
assert.deepEqual(reference.start, start)
assert.deepEqual(
  reference.roundTrips.map((r) => [r.x, r.lower, r.upper]),
  cases,
)

// The browser loader fetches a sibling file. Node can read that URL directly.
globalThis.fetch = async (url) => new Response(await readFile(url))
for (const name of methods) {
  const result = await fit(name, ...start)
  const expected = reference.fits[name]
  assert.equal(result.valid, true, name)
  assert.equal(expected.valid, true, name)
  assert.equal(result.calls.length, expected.calls, name)
  const fields = ['values', 'fval', 'errors', 'covariance', 'minos']
  const error = Math.max(...fields.map((k) => checkField(result[k], expected[k], `${name}.${k}`)))
  console.log(`${name} · ${expected.calls} calls · max absolute error ${error.toExponential(3)}`)
}

for (const { x, lower, upper, value } of reference.roundTrips) {
  const actual = await roundTrip(x, lower, upper)
  const error = Math.abs((actual - value) / value)
  assert.ok(error <= 1e-10, `upper ${upper} Wasm ${actual}, native ${value}`)
  console.log(`upper ${upper} · relative error ${error.toExponential(3)}`)
}

for (const [start, upper, target] of [
  [1.5, 1e9, 1.5],
  [0, 10, 2],
  [0, 10, -2],
]) {
  const { first, x, fval, calls, valid } = await minimize(start, upper, target)
  assert.equal(first, await roundTrip(start, 0, upper))
  assert.equal(valid, true)
  assert.ok(calls > 0 && Math.abs(x - Math.max(0, target)) < 0.001)
  assert.ok(Math.abs(fval - (x - target) ** 2) < 1e-10)
}

if (option === '--write') await writeFile(fixture, JSON.stringify(reference, null, 2) + '\n')
