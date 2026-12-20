// Inputs are the two Python summaries and the three native output directories.
import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'
import { join } from 'node:path'

const [mac, linux, clang, gcc, wasm] = process.argv.slice(2)
function read(path) {
  return readFileSync(path, 'utf8')
    .trim()
    .split('\n')
    .map((line) => line.trim().split(/\s+/))
}
function methods(file) {
  const cases = {}
  for (const [name, analytic, group, n, ok, bad, caught, alarm, inside, sigma] of read(file)) {
    if (group !== 'near' && group !== 'far') continue
    const code = name + (analytic === '1' ? 'A' : 'N') + group
    assert.equal(+n, group === 'near' ? 544 : 128)
    assert.equal(+inside, group === 'near' ? 198 : 56)
    assert.equal(+alarm, 0)
    assert.ok(+ok + +bad <= +n && +caught <= +bad && +sigma <= +ok)
    assert.ok(!(code in cases))
    cases[code] = [+ok, +bad, +caught, +sigma]
  }
  assert.equal(Object.keys(cases).length, 50)
  return cases
}
function precision(dir) {
  const data = {}
  for (const rev of ['base', 'draft', 'narrow', 'percent']) {
    for (const flags of ['native', 'double']) {
      const k = rev + '-' + flags
      const rows = read(join(dir, k + '.txt')).filter((row) => row[0] === 'result')
      assert.equal(rows.length, 4)
      data[k] = rows.map(([_, analytic, far, n, ok, bad, inside, sigma, outside], i) => {
        assert.equal(i, 2 * (1 - Number(analytic)) + Number(far))
        assert.equal(+n, i % 2 ? 128 : 544)
        assert.equal(+inside, i % 2 ? 56 : 198)
        assert.equal(+outside, 0)
        return [+ok, +bad, +sigma]
      })
    }
  }
  return data
}
console.log(
  JSON.stringify({
    methods: [methods(mac), methods(linux)],
    precision: [precision(clang), precision(gcc), precision(wasm)],
  }),
)
