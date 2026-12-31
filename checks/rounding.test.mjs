import test from 'node:test'
import assert from 'node:assert/strict'
import { reference, rise, rounded, radius, spacing, domain, offsets, probe, up } from '../docs/fit-cases/rounding.mjs'

test('both costs emit the rounded quadratic throughout the shared bin, including its edges', () => {
  for (let i = -24000; i <= 24000; i++) {
    const x = (radius * i) / 20000
    const target = Math.fround(offsets[0] + x * x) - offsets[0]
    assert.equal(rounded(x, 1, offsets[0]), target)
    assert.equal(rounded(x, -1, offsets[0]), target)
  }
  for (const sign of [-1, 1]) {
    assert.equal(rounded(sign * radius, sign, offsets[0]), 0)
    assert.equal(rounded(sign * domain, sign, offsets[0]), spacing)
  }
})

test('the signed errors separated by rounding have disjoint 3% ranges', () => {
  const a = reference(1),
    b = reference(-1)
  assert.ok(Math.abs(a.center + 0.0211068106598312255) < 1e-14)
  assert.ok(Math.abs(b.extent - 0.54813106221471893) < 1e-14)
  assert.equal(a.center, -b.center)
  assert.equal(a.left, -b.right)
  assert.equal(a.right, -b.left)
  assert.ok(b.right * 1.03 < a.right * 0.97)
  assert.ok(Math.abs((a.right - b.right) / (a.right + b.right) - 0.03850686836565936) < 1e-14)
  for (const sign of [-1, 1]) {
    const { center, left, right } = reference(sign)
    for (const distance of [left, right])
      assert.ok(Math.abs(rise(center + distance, sign) - rise(center, sign) - up) < 1e-14)
  }
})

test('the offset does not move the underlying minima', () => {
  const x = reference(1).center
  const [[l, r], [mediumL, mediumR], [zeroL, zeroR]] = offsets.map((o) => probe(x, o))
  assert.equal(l.seen, r.seen)
  assert.ok(mediumL.seen < mediumR.seen)
  assert.ok(zeroL.seen < zeroR.seen)
  assert.equal(l.exact, zeroL.exact)
  assert.ok(Math.abs(zeroL.seen - l.exact) < 0.0001)
})
