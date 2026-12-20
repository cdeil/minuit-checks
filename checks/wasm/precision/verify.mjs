import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'

const path = process.argv[2] || new URL('../../../docs/wasm/precision.wasm', import.meta.url)
const { instance } = await WebAssembly.instantiate(await readFile(path))
instance.exports._initialize()
const { bits, convert } = instance.exports
assert.deepEqual([0, 1, 2].map(bits), [24, 53, 113])
for (const kind of [0, 1, 2]) {
  const tolerance = kind === 0 ? 5e-7 : 5e-16
  for (let e = 1; e <= 36; e++) {
    const d = Number('1e-' + e)
    for (const method of [2, 4, 6]) assert.ok(Math.abs(convert(kind, method, d) / d - 1) <= tolerance)
  }
}
for (const method of [0, 3]) {
  assert.equal(convert(1, method, 1e-18), 0)
  assert.equal(convert(2, method, 1e-18), 1e-18)
}
assert.ok(Math.abs(convert(1, 5, 1e-18) / 1e-18 - 1) < 1e-8)
assert.ok(convert(1, 5, 1e-32) > 2e-32)
console.log('WebAssembly precision checks passed')
