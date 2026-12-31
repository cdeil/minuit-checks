import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { aggregate, paired, verdict, select, replay, unpack } from '../docs/fit-cases/compare.mjs'
const data = JSON.parse(readFileSync(new URL('../docs/fit-cases/scores.json', import.meta.url)))

test('complete paired comparison with recorded budget counters', () => {
  assert.equal(new Set(data.cases.map((c) => c[0])).size, 239)
  assert.equal(data.policies.length, 12)
  for (const [, n, free, records] of data.cases) {
    assert.ok(free > 0 && free <= n && n <= 100)
    assert.equal(records.length, 36)
    records.forEach((v, i) => {
      assert.ok(v.every(Number.isSafeInteger) && v.every((x) => x >= 0))
      const r = unpack(v)
      assert.ok(v[0] < 8 && r.attempts >= 1 && r.residual <= r.fcn)
      assert.ok(r.calls > 0 && r.calls <= data.budgets[Math.floor(i / 12)])
    })
  }
})
test('paired gains and losses and summed calls agree with independent Python summaries', () => {
  for (const [suite, n, base, gain, loss, calls, grad] of [
    ['main', 450, 237, 122, 0, 223834, 3059],
    ['holdout', 267, 185, 28, 3, 58942, 1418],
  ]) {
    const rows = data.budgets.flatMap((b) => select(paired(data, b, 'structured'), { suite }))
    const agg = aggregate(rows)
    assert.deepEqual(
      [agg.size, agg.baseline, agg.gain, agg.loss, agg.calls, agg.grad],
      [n, base, gain, loss, calls, grad],
    )
    assert.equal(agg.selected, base + gain - loss)
    if (loss)
      assert.deepEqual(
        [...new Set(select(rows, { outcome: 'loss' }).map((r) => r.name))],
        ['holdout/oscillation/32/zero'],
      )
  }
})
test('match independent cases and flag valid misses', () => {
  const rows = paired(data, 300, 'structured')
  const [osc] = select(rows, { suite: 'holdout', dimension: 4, search: 'OSCILLATION/32/zero', outcome: 'validMiss' })
  assert.equal(osc.base.pass, true)
  assert.equal(verdict(osc.trial), 'Valid miss')
  assert.deepEqual([osc.trial.calls, osc.trial.residual, osc.trial.grad], [256, 194, 1])
  assert.equal(select(rows, { search: 'nist/' }).length, 54)
  assert.equal(aggregate([]).median, null)
  assert.throws(() => paired(data, 0, 'once'))
  assert.match(replay(osc.name, osc.suite, 'plain1', 300), /policies\/plain1.py --suite holdout/)
  assert.match(replay(osc.name, osc.suite, 'structured', 300), /experiments\/structured.py --suite holdout/)
})
test('Interrupted attempts need not discard previous successes', () => {
  assert.equal(verdict(unpack([7, 100, 5, 0, 2])), 'Pass')
  assert.equal(verdict(unpack([2, 100, 5, 0, 1])), 'Target only')
  assert.equal(verdict(unpack([4, 100, 5, 0, 1])), 'Stopped')
})
