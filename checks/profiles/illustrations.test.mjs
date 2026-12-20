import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { velocity, observation, interpolation, score } from '../../docs/issues/numeric.mjs'

const read = (path) => JSON.parse(readFileSync(new URL('../../docs/' + path, import.meta.url)))
const vertices = read('issues/points.json')
const hesse = read('limits/hesse.json')

test('score the returned points against the exact profile, independent of z', () => {
  for (const [solver, expected] of Object.entries({ rust: [4, 60], pr64: [0, 0], goofit: [0, 24] })) {
    for (const [i, n] of [8, 64].entries()) {
      const points = vertices[solver][n]
      assert.equal(points.length, n)
      assert.ok(points.every((p) => p.length === 2 && p.every(Number.isFinite)))
      const { error, outside } = score(points)
      assert.equal(outside, expected[i])
      if (solver === 'pr64') assert.ok(error < 0.001)
    }
  }
  assert.ok(Math.abs(score(vertices.rust[8]).error - 9 / 11) < 1e-8)
  const r = Math.cos(Math.PI / 32)
  const predicted = (r + (2 * (1 / r - 1)) / Math.cos((7 * Math.PI) / 32)) ** 2 - 1
  assert.ok(Math.abs(score(vertices.goofit[64]).error - predicted) < 1e-9)
})

test('coarse time samples reverse the sign of the model prediction at an APF observation', () => {
  assert.equal(velocity(observation).toFixed(2), '-48.73')
  assert.equal(interpolation(1).toFixed(2), '43.86')
  assert.ok(Math.abs(interpolation(256) - velocity(observation)) < 0.011)
})

test('recorded HESSE calls bracket the center at 1e12, fold over at 1e14', () => {
  assert.deepEqual(
    hesse.rows.map((r) => r.upper),
    [1e6, 1e8, 1e9, 1e12, 1e14, 1e16],
  )
  for (const { upper, stock, narrow } of hesse.rows) {
    assert.ok(stock.valid && narrow.valid)
    const [center, plus, minus] = narrow.calls.slice(3, 6)
    assert.equal(center, narrow.first)
    assert.ok(Math.abs(center - 1.5) < 1e-7)
    assert.ok(plus > center)
    assert.equal(minus > center, upper >= 1e14)
    if (upper === 1e14) assert.equal(narrow.error.toFixed(5), '0.54737')
  }
})

test('only interpolation overshoots the 0.75 box, although it fits the unbounded arc well', () => {
  const cases = read('issues/boxes.json')
  assert.deepEqual(
    cases.map((c) => c.bound),
    [0.25, 0.75, 1.5],
  )
  for (const [i, { bound, raw, cubic, stats }] of cases.entries()) {
    assert.equal(raw.length, [5, 17, 17][i])
    assert.equal(cubic.length, 201)
    for (const [mode, points] of [
      ['cubic', cubic],
      ['raw', raw],
    ]) {
      const peak = points.map(([x, y]) => Math.max(Math.abs(x), Math.abs(y)))
      assert.equal(Math.max(...peak), stats[mode].peak)
      assert.equal(peak.filter((n) => n > bound + 1e-9).length, stats[mode].outside)
      assert.deepEqual(points[0], points.at(-1))
    }
    assert.equal(stats.cubic.outside, [0, 114, 0][i])
    assert.equal(stats.linear.outside, 0)
    assert.equal(stats.raw.outside, 0)
  }
  assert.ok(cases[1].stats.linear.deviation < cases[1].stats.cubic.deviation)
  assert.ok(cases[2].stats.linear.deviation > cases[2].stats.cubic.deviation)
})
