import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { maps, roundTrip, fraction, e } from '../../docs/limits/math.mjs'

test('the 1.5 example jumps only when the guard activates', () => {
  const critical = 1.5 / fraction
  assert.ok(Math.abs(critical - 100663294.5) < 0.1)
  assert.ok(Math.abs(roundTrip(1.5, 0, critical - 10, false) - 1.5) < 1e-8)
  assert.ok(Math.abs(roundTrip(1.5, 0, critical + 10, false) - 96) < 0.001)
  assert.ok(Math.abs(roundTrip(1.5, 0, 1e9, false) - 953.67401326) < 1e-6)
})

test('the narrow branch keeps both interior distances and leaves endpoints alone under the old policy', () => {
  for (const sign of [-1, 1]) {
    const a = sign < 0 ? -1e12 : 0
    const b = sign < 0 ? 0 : 1e12
    assert.ok(Math.abs(roundTrip(sign * 1.5, a, b, true) - sign * 1.5) < 1e-8)
    for (const x of [a, b, sign * 1e8]) {
      assert.equal(roundTrip(x, a, b, true), roundTrip(x, a, b, false))
    }
  }
})

test('each plotted tangent is the derivative and flattens at a finite edge', () => {
  for (const m of maps) {
    for (const u of [-1, 0, 0.25, 1]) {
      const h = 1e-5
      const numerical = (m.x(u + h) - m.x(u - h)) / (2 * h)
      assert.ok(Math.abs(m.slope(u) - numerical) < 1e-9)
    }
    if (m.edge !== null) assert.ok(Math.abs(m.slope(m.edge)) < 1e-15)
  }
})

const native = JSON.parse(readFileSync(new URL('../../docs/limits/native.json', import.meta.url), 'utf8'))

// Allow for libm rounding and for platforms where C++ long double has extra precision.
function close(actual, expected, label) {
  const atol = 1e-10
  const rtol = 1e-10
  assert.ok(
    Math.abs(actual - expected) <= atol + rtol * Math.abs(expected),
    `${label}: got ${actual}, expected ${expected}`,
  )
}

test('binary64 formulas reproduce all six compiled transformations', () => {
  const { x, lower, upper, rows } = native
  assert.equal(x, 1.5)
  assert.equal(lower, 0)
  assert.deepEqual(upper, [1e6, 1e9, 1e12])
  for (const [i, b] of upper.entries()) {
    const y = (2 * (x - lower)) / (b - lower) - 1
    const external = (u) => lower + ((b - lower) / 2) * (1 + Math.sin(u))
    // PINTF, cards ACWH2150–2151, for strictly interior values.
    const acwh = external(Math.atan(y / Math.sqrt(1 - y * y)))
    // MNINIT computes pi/2 with ATAN(1.0) before assigning it to a double.
    const offset96 = Math.fround(Math.PI / 2) - 8 * Math.sqrt(e)
    const angle96 = y * y >= 1 - e ? Math.sign(y) * offset96 : Math.asin(y)
    close(acwh, rows.acwh[i], `ACWH, b=${b}`)
    close(external(angle96), rows.cernlib[i], `CERNLIB, b=${b}`)
    for (const name of ['atan8', 'stock', 'rust', 'narrow']) {
      close(roundTrip(x, lower, b, name === 'narrow'), rows[name][i], `${name}, b=${b}`)
    }
  }
})

if (process.env.NATIVE_REPLAY) {
  test('freshly compiled routines reproduce the published table', () => {
    const { rows } = JSON.parse(readFileSync(process.env.NATIVE_REPLAY, 'utf8'))
    for (const [name, values] of Object.entries(native.rows)) {
      for (const [i, value] of values.entries()) {
        close(rows[name][i], value, `${name}, b=${native.upper[i]}`)
      }
    }
  })
}
