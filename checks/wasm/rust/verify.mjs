// SPDX-License-Identifier: LGPL-2.1-or-later
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { readFileSync, writeFileSync } from 'node:fs'
import { fit, roundTrip, minimize } from '../../../docs/wasm/rust.js'

globalThis.fetch = async (url) => new Response(await readFile(url))
const lines = readFileSync(0, 'utf8').trim().split('\n')
assert.equal(lines.length, 14)
const fits = {}
for (const line of lines) {
  if (line.startsWith('bounded')) {
    const [start, upper, target] = line.split(' ').slice(1, 4).map(Number)
    const r = await minimize(start, upper, target)
    console.log('Rust MIGRAD', r)
    const expected = JSON.parse(line.slice(line.indexOf('[')))
    for (const [i, v] of [r.first, r.x, r.fval].entries())
      assert.ok(Math.abs(v - expected[i]) <= 1e-12 * Math.max(1, Math.abs(expected[i])))
    assert.deepEqual([r.calls, +r.valid], expected.slice(3))
    continue
  }
  if (line.startsWith('roundTrip')) {
    const [x, a, b, expected] = line.split(' ').slice(1).map(Number)
    const actual = await roundTrip(x, a, b)
    assert.ok(Math.abs(actual - expected) <= 1e-12 * Math.max(1, Math.abs(expected)))
    continue
  }

  const [index, x, y, sx, sy] = line.split(' ', 5).map(Number)
  const expected = JSON.parse(line.slice(line.indexOf('[')).replaceAll('NaN', 'null'))
  const method = ['migrad', 'simplex', 'hesse', 'minos'][index]
  if (x === -2.7)
    fits[method] = {
      valid: expected[0] === 1,
      values: expected.slice(1, 3),
      fval: expected[3],
      errors: expected.slice(4, 6),
      covariance: expected[6] === null ? null : expected.slice(6, 9),
      minos: expected[9] === null ? null : [expected.slice(9, 11), expected.slice(11, 13)],
      calls: (expected.length - 13) / 3,
    }
  const result = await fit(method, x, y, sx, sy)
  assert.ok(result.valid)
  assert.ok(result.calls.length > 0)
  assert.equal(result.covariance === null, method === 'simplex')
  assert.equal(result.minos !== null, method === 'minos')
  for (const [u, v, f] of result.calls) {
    const residual = (v - 0.45 * u - 0.18 * u * u) / 0.55
    assert.equal(f, u * u + residual * residual)
  }
  assert.deepEqual(
    [
      +result.valid,
      ...result.values,
      result.fval,
      ...result.errors,
      ...(result.covariance ?? [null, null, null]),
      ...(result.minos?.flat() ?? [null, null, null, null]),
      ...result.calls.flat(),
    ],
    expected,
  )
  console.log(`${method} from (${x}, ${y}) matches native Rust, ${result.calls.length} calls`)
}

if (process.env.WRITE_FIXTURES) {
  writeFileSync(
    new URL('../../../docs/wasm/rust-native.json', import.meta.url),
    JSON.stringify({ start: [-2.7, 1.6], fits }, null, 2) + '\n',
  )
}
