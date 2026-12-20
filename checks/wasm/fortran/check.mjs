// SPDX-License-Identifier: GPL-2.0-or-later
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { readFileSync, writeFileSync } from 'node:fs'

const limits = JSON.parse(readFileSync(new URL('../../../docs/limits/native.json', import.meta.url)))
globalThis.fetch = async (url) => new Response(readFileSync(url))
const { roundTrip, fit, minimize } = await import('../../../docs/wasm/fortran.js')

function near(a, b) {
  assert.ok(Math.abs(a - b) <= 1e-10 + 1e-10 * Math.abs(b), `${a} vs ${b}`)
}
for (const [i, upper] of limits.upper.entries()) {
  near(await roundTrip(limits.x, limits.lower, upper), limits.rows.cernlib[i])
}
const fits = {}
for (const [x, y] of [
  [-2.7, 1.6],
  [1.5, -1],
]) {
  for (const [i, method] of ['migrad', 'simplex', 'hesse', 'minos'].entries()) {
    const input = `${i + 1} ${x} ${y} 0\n`
    const output = execFileSync('./native', { input, encoding: 'utf8' })
    const parse = (row) => row.split(/\s+/).slice(1).map(Number)
    const lines = output
      .trim()
      .split('\n')
      .map((line) => line.trim())
    const d = parse(lines.find((line) => line.startsWith('RESULT')))
    const calls = lines
      .filter((line) => line.startsWith('VISIT'))
      .slice(d[14])
      .map(parse)
    if (x === -2.7)
      fits[method] = {
        valid: d[3] === 1,
        values: d.slice(0, 2),
        fval: d[2],
        errors: d.slice(4, 6),
        covariance: d[6] > 0 ? d.slice(7, 10) : null,
        minos: method === 'minos' ? [d.slice(10, 12), d.slice(12, 14)] : null,
        calls: calls.length,
      }
    const result = await fit(method, x, y)
    assert.equal(result.valid, d[3] === 1)
    assert.equal(result.calls.length, calls.length)
    assert.ok(calls.length > 0)
    assert.equal(result.covariance !== null, d[6] > 0)
    assert.equal(result.minos !== null, method === 'minos')
    const actual = [
      ...result.values,
      result.fval,
      ...result.errors,
      ...(result.covariance ?? []),
      ...(result.minos ?? []).flat(),
      ...result.calls.flat(),
    ]
    const expected = [
      ...d.slice(0, 3),
      ...d.slice(4, 6),
      ...(d[6] > 0 ? d.slice(7, 10) : []),
      ...(method === 'minos' ? d.slice(10, 14) : []),
      ...calls.flat(),
    ]
    assert.equal(actual.length, expected.length)
    actual.forEach((value, j) => near(value, expected[j]))
    console.log(`Matched gfortran for ${method} from (${x}, ${y}), ${calls.length} calls`)
  }
}

for (const [start, upper, target] of [
  [1.5, 1e9, 1.5],
  [0, 10, 2],
  [0, 10, -2],
]) {
  const input = `5 ${start} ${target} ${upper}\n`
  const output = execFileSync('./native', { input, encoding: 'utf8' })
  const calls = output.match(/VISIT.*/g)
  const d = output
    .match(/RESULT.*/)[0]
    .split(/\s+/)
    .slice(1)
    .map(Number)
  const r = await minimize(start, upper, target)
  console.log('Fortran MIGRAD', r)
  near(r.first, Number(calls[0].split(/\s+/)[1]))
  near(r.x, d[0])
  near(r.fval, d[2])
  assert.equal(r.valid, d[3] === 1)
  assert.equal(r.calls, calls.length)
}

if (process.env.WRITE_FIXTURES) {
  writeFileSync(
    new URL('../../../docs/wasm/fortran-native.json', import.meta.url),
    JSON.stringify({ start: [-2.7, 1.6], fits }, null, 2) + '\n',
  )
}
