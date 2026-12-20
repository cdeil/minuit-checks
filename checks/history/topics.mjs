// Run from the repository root with Node 24 and gh. The selection is editorial.
// Only store public numbers, creation dates and titles, never bodies or authors.
import { execFileSync } from 'node:child_process'
import { writeFileSync } from 'node:fs'
import assert from 'node:assert/strict'

const sets = [
  [
    'Limits',
    [94, 96, 112, 358, 366, 449, 483, 517, 528, 1088, 1106, 1142],
    'Early questions concern how to specify limits. Later reports distinguish a displaced start, a parameter at its bound and uncertainty near a bound. Test all three.',
  ],
  [
    'Derivatives',
    [125, 140, 175, 242, 252, 644, 809, 8716, 1077, 1094, 20665, 20913, 20954, 22692, 1243, 1250],
    'The questions shift from accepting a gradient to using second derivatives correctly. Exercise partial derivative inputs, a fixed parameter and points away from the minimum.',
  ],
  [
    'Contours & profiles',
    [30, 31, 36, 69, 74, 198, 364, 370, 669, 745, 947, 13729],
    'Confidence levels, argument order and plotting can all change what people read from a contour. Refit nuisance parameters and check each vertex against its target.',
  ],
  [
    'MINOS',
    [188, 318, 357, 379, 458, 479, 571, 643, 1072],
    'Repeated calls and fixed parameters recur. Test each side independently, including a new minimum and an interval stopped by a bound.',
  ],
  [
    'HESSE & state',
    [111, 264, 424, 544, 713, 746, 756, 762, 13852],
    'A successful search and a usable covariance answer different questions. Check both after HESSE, including when all parameters are fixed.',
  ],
  [
    'Calls & convergence',
    [73, 75, 119, 142, 195, 227, 353, 451, 637, 994, 1008],
    'Users need to distinguish a call budget, work already done and the reason a fit stopped. Show per-operation changes next to cumulative counters.',
  ],
  [
    'Output & logging',
    [7, 55, 99, 116, 165, 295, 6421, 898],
    'Progress, suppressing messages and notebook output are separate requests. Scoped verbosity would make it easier to follow a single fit.',
  ],
  [
    'Integration',
    [722, 770, 1002, 12940, 14157, 18816, 18974, 20586],
    'Check saved fits across versions, threaded use and a standalone build. ROOT applications and Python wheels exercise different integration paths.',
  ],
]
const asOf = '2026-12-20'
const repos = ['scikit-hep/iminuit', 'root-project/root']
const queries = ['repo:' + repos[0], 'repo:' + repos[1] + ' Minuit2']
const lookup = new Map()
const totals = []
for (const [i, prefix] of queries.entries()) {
  const data = execFileSync(
    'gh',
    [
      'api',
      '--method',
      'GET',
      'search/issues',
      '-f',
      'q=' + prefix + ' is:issue created:<=' + asOf,
      '-f',
      'sort=created',
      '-f',
      'order=asc',
      '-F',
      'per_page=100',
      '--paginate',
      '--jq',
      '{total_count,incomplete_results,issues:[.items[] | [.number,.created_at[:10],.title]]}',
    ],
    { encoding: 'utf8' },
  )
  const pages = data
    .trim()
    .split('\n')
    .map((s) => JSON.parse(s))
  const rows = pages.flatMap((p) => p.issues)
  assert.ok(pages.every((p) => !p.incomplete_results && p.total_count === rows.length))
  totals.push(rows.length)
  for (const [n, date, title] of rows) {
    assert.ok(!lookup.has(n))
    lookup.set(n, [date, i, n, title.trim()])
  }
}
const selected = new Set()
const topics = sets.map(([name, ids, note]) => {
  const issues = ids
    .map((n) => {
      assert.ok(lookup.has(n) && !selected.has(n), 'Check issue ' + n)
      selected.add(n)
      return lookup.get(n)
    })
    .sort((a, b) => a[0].localeCompare(b[0]))
  return { name, note, issues }
})
console.log(totals, selected.size)
writeFileSync('docs/history/reports.json', JSON.stringify({ asOf, repos, totals, topics }, null, 1) + '\n')
