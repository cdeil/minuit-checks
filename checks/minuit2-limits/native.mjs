// Run from replay.sh in its temporary build directory.
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

const upper = [1e6, 1e9, 1e12]
const rows = {}
for (const name of ['acwh', 'cernlib', 'atan8', 'stock', 'narrow', 'rust']) {
  const lines = readFileSync(name + '.out', 'utf8')
    .trim()
    .split('\n')
  const points = lines
    .map((line) => line.trim().split(/\s+/))
    .filter(([tag]) => ['ACWH', 'CERNLIB', 'ROOT', 'Rust'].includes(tag))
  assert.deepEqual(
    points.map((p) => Number(p[1])),
    upper,
    name,
  )
  rows[name] = points.map((p) => Number(p[2]))
  assert.ok(rows[name].every(Number.isFinite), name)
}
console.log(JSON.stringify({ x: 1.5, lower: 0, upper, rows }, null, 2))
