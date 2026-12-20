// Convert the native runner's stdout into the compact table used by the website.
import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'

const lines = readFileSync(process.argv[2], 'utf8').trim().split('\n')
const probes = {}
const fits = {}
assert.match(lines.shift(), /^width variant /)
while (lines.length && !lines[0].startsWith('group ')) {
  const [width, variant, u, spacing, centre, first, second, sigma] = lines.shift().split(/\s+/)
  const values = [u, spacing, centre, first, second, sigma].map(Number)
  assert.ok(values.every(Number.isFinite))
  const atWidth = (probes[Number(width)] ??= {})
  atWidth[variant] = values
}
assert.equal(Object.keys(probes).length, 7)
for (const pair of Object.values(probes)) assert.deepEqual(Object.keys(pair), ['root', 'scaled'])
assert.match(lines.shift(), /^group variant /)
for (const label of ['near2', 'opposite2']) {
  fits[label] = {}
  for (const line of lines) {
    const [group, variant, count, pass, , lost, missed, , , calls] = line.split(/\s+/)
    if (group !== label || !['root-none', 'scaled-none', 'scaled-restart', 'scaled-all'].includes(variant))
      continue
    assert.equal(count, '5000')
    const values = [pass, lost, missed, calls].map(Number)
    assert.ok(values.every(Number.isFinite))
    fits[label][variant] = values
  }
  assert.equal(Object.keys(fits[label]).length, 4)
}
console.log(JSON.stringify({ probes, fits }, null, 2))
