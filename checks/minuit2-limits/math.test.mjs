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

test('the flux example and all four mappings agree on the start', async () => {
  const { cases, exampleCode, sample } = await import('../../docs/transforms/example.mjs')
  const limits = ['(0, 4)', '(0, None)', '(None, 4)', '(None, None)']
  for (const [i, model] of cases.entries()) {
    const code = exampleCode(model, 2)
    assert.ok(code.includes('m = Minuit(cost, x=1)'))
    assert.ok(code.includes('m.limits["x"] = ' + limits[i]))
    assert.ok(exampleCode(model, model.outside).includes(i === 2 ? '(x - 6)**2' : '(x + 2)**2'))
    const start = sample(model, model.u(1), 2)
    assert.ok(Math.abs(start.x - 1) < 1e-14)
    assert.ok(Math.abs(start.cost - 1) < 1e-14)
  }
})

test('the tutorial distinguishes a true boundary minimum from a flat transformed slope', async () => {
  const { cases, sample, lossExample } = await import('../../docs/transforms/example.mjs')
  for (const model of cases) {
    for (const u of [-1.4, 0, 1.3]) {
      const cost = (t) => sample(model, t, 2).cost
      const numerical = (cost(u + 1e-5) - cost(u - 1e-5)) / 2e-5
      assert.ok(Math.abs(sample(model, u, 2).internal - numerical) < 1e-8)
    }
    if (model.edge === null) continue
    for (const t of [2, model.outside]) {
      const edge = sample(model, model.edge, t)
      assert.equal(Math.abs(edge.physical), 4)
      assert.equal(Math.abs(edge.internal), 0)
      for (const delta of [-0.01, 0.01])
        assert.equal(sample(model, model.edge + delta, t).cost < edge.cost, t === 2)
    }
  }
  const { naive, stable } = lossExample(-9)
  assert.equal(naive, 0)
  assert.ok(Math.abs(stable - 5e-19) < 1e-33)
})

test('the recorded HESSE comparisons include controls and distinguish the mixed derivative', () => {
  const text = readFileSync(new URL('../../docs/limits/stress.tsv', import.meta.url), 'utf8')
  const rows = text
    .trim()
    .split('\n')
    .slice(1)
    .map((l) => l.split('\t'))
  assert.equal(rows.length, 50)
  function error(variant, mode, b) {
    const hits = rows.filter(([v, m, upper]) => v === variant && m === mode && Number(upper) === b)
    assert.equal(hits.length, 1)
    assert.deepEqual(hits[0].slice(4, 6), ['1', '1'])
    return Number(hits[0][3])
  }
  for (const mode of ['smooth', 'correlated', 'central', 'offset', 'rounded']) {
    for (const b of [0, 1e9, 1e12, 1e14, 1e16]) {
      const orig = error('narrow', mode, b),
        capped = error('step', mode, b)
      if (!b) assert.equal(capped, orig)
    }
  }
  assert.ok(error('narrow', 'correlated', 1e14) > 3)
  assert.ok(error('step', 'correlated', 1e14) > 1.02)
  assert.ok(Math.abs(error('step', 'central', 1e14) - 1) < 1e-4)
  assert.ok(error('step', 'rounded', 1e14) < 0.95)
})
