import test from 'node:test'
import assert from 'node:assert/strict'
import { maps, roundTrip, fraction } from '../../docs/limits/math.mjs'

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
