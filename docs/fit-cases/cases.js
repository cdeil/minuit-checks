import { aggregate, paired, policyPath, replay, select, unpack, verdict } from './compare.mjs'

const byId = (id) => document.getElementById(id)
const integer = (n) => n.toLocaleString('en-US')
const methods = {
  once: ['One MIGRAD pass', 'One numerical MIGRAD pass, without SIMPLEX or retries.'],
  retry: ['Default retries', 'Use the standard iminuit MIGRAD sequence, including its fallback.'],
  derivative: ['Use gradients', 'Supply a verified analytical gradient when available. Run one MIGRAD pass.'],
  strict: [
    'Tighter tolerance',
    'Supply available gradients. Tighten the tolerance unless an explicit precision is set.',
  ],
  first: ['Keep first fit', 'Run one ordinary MIGRAD pass before trying greater precision with the remaining budget.'],
  direct: [
    'Prefer gradient',
    'Use a gradient from the original point if available. Otherwise try a residual warm start when there is budget for a Minuit check.',
  ],
  paired: [
    'Compare starts',
    'Fit directly and, if enough calls remain, fit again from a least-squares solution. Keep the lowest valid result.',
  ],
  reflect: [
    'Reflect start',
    'Try a direct fit, then reflect the start across the middle of each finite interval. Keep the lowest valid result.',
  ],
  structured: [
    'Residual warm start',
    'Try least squares first when a residual vector and enough calls are available. Reserve calls for a Minuit fit. Otherwise use gradients and selective tightening.',
  ],
}
const samples = {
  edge: { policy: 'structured', suite: 'bounded', search: 'polarimetry/3/field-stop-far', budget: '300' },
  trig: { policy: 'structured', suite: 'classic', search: 'trigonometric/3/10x', budget: '1500' },
  oscillation: { policy: 'structured', suite: 'holdout', search: 'oscillation/32/zero', budget: '300' },
  nist: { policy: 'structured', suite: 'main', search: 'nist/' },
  gradient: { policy: 'derivative', dimension: '100' },
  flat: { policy: 'strict', suite: 'holdout', search: 'resolution/' },
}
const groups = { both: 'Both pass', gain: 'Gained', loss: 'Lost', neither: 'Neither' }
const defaults = { suite: '', policy: 'structured', outcome: '', dimension: '', search: '', budget: '10000' }
const root = 'https://github.com/cdeil/minuit-checks/blob/main/'
const ids = Object.keys(defaults)

function cell(row, value, css = '', tag = 'td') {
  const x = document.createElement(tag)
  x.className = css
  x.textContent = value
  if (tag === 'th') x.scope = 'row'
  row.append(x)
  return x
}

function choice(parent, label, action, active) {
  const button = document.createElement('button')
  button.textContent = label
  if (active) button.setAttribute('aria-current', 'true')
  button.addEventListener('click', action)
  parent.append(button)
  return button
}

function result(row, run) {
  const status = verdict(run)
  const td = cell(row, status + (run.capped ? '*' : ''), run.pass ? 'win' : run.valid ? 'miss' : '')
  td.title = integer(run.fcn) + ' FCN + ' + integer(run.grad) + ' gradient calls'
}

function drawStats(rows) {
  const stats = aggregate(rows)
  byId('score').textContent = stats.selected + ' / ' + stats.size + ' passed'
  byId('relative').textContent = 'One MIGRAD pass reached ' + stats.baseline
  byId('ratio').textContent = stats.median === null ? '—' : stats.median.toFixed(2) + '× calls'
  byId('common').textContent = 'Median on ' + stats.both + ' shared passes'
  byId('misses').textContent = stats.missed + ' / ' + stats.valid
  byId('ribbon').replaceChildren()
  byId('legend').replaceChildren()
  for (const [group, label] of Object.entries(groups)) {
    if (stats[group]) {
      const bar = document.createElement('span')
      bar.className = group
      bar.style.width = (100 * stats[group]) / stats.size + '%'
      byId('ribbon').append(bar)
    }
    const selected = byId('outcome').value === group
    const button = choice(
      byId('legend'),
      label + ' ' + stats[group],
      () => {
        byId('outcome').value = selected ? '' : group
        render({ focusGroup: group })
      },
      selected,
    )
    button.className = group + (selected ? ' active' : '')
  }
}

function details(selected, policy, budget) {
  byId('detail').hidden = !selected
  if (!selected) return
  const { name, suite, npar, nfree, trial, base } = selected
  byId('name').textContent = name
  byId('context').textContent =
    { main: 'Original', holdout: 'Holdout', classic: 'Classic', bounded: 'Bounded' }[suite] +
    ' · ' +
    nfree +
    ' free of ' +
    npar +
    ' · ' +
    integer(budget) +
    ' calls available'
  const comments = {
    'bounded/polarimetry/3/field-stop-far':
      'A returned phase of 0.20000000000000007 exceeds the upper limit 0.2 by two floating-point steps. A strict model can reject that input.',
    'classic/trigonometric/3/10x':
      'A residual warm start stops at 0.00257, above the 0.0001 target tolerance. MIGRAD from the original start succeeds.',
    'classic/trigonometric/100/standard':
      'At 10,000 calls the direct gradient fit runs out of budget. Numerical MIGRAD reaches the reference in 7,076 calls.',
    'holdout/oscillation/32/zero':
      'From zero amplitude, a least-squares warm start moves to frequency 0.231. Direct MIGRAD reaches the correct basin near 0.307.',
    well: 'The third coordinate is fixed. The supplied start is near a local minimum. Different feasible starts are informative.',
    blocked_well: 'The competing minimum of the unbounded problem is outside the allowed domain.',
    rounded: 'A range of coordinates produces the same rounded value. This target also checks the position.',
    redundant: 'Only the sum is identified. A small objective alone cannot establish individual uncertainties.',
  }
  let finding = comments[name] || ''
  if (!finding && name.startsWith('nist/'))
    finding =
      'The score uses the published residual sum of squares. A local fit can be valid and still miss this strict target.'
  const selectedCost =
    'The selected policy used ' +
    integer(trial.calls) +
    ' calls, compared with ' +
    integer(base.calls) +
    ' for one MIGRAD pass.'
  byId('finding').textContent = [
    finding,
    selectedCost,
    trial.infeasible
      ? 'The selected result is outside the domain. Its Minuit status was ' + (trial.valid ? 'valid.' : 'invalid.')
      : '',
    trial.outside ? integer(trial.outside) + ' calls used coordinates outside the domain.' : '',
    trial.nonfinite ? integer(trial.nonfinite) + ' calls returned nonfinite values.' : '',
    trial.residual ? integer(trial.residual) + ' of its FCN calls evaluated residual vectors.' : '',
  ]
    .filter(Boolean)
    .join(' ')
  byId('comparison').replaceChildren()
  const records = data.cases.find((c) => c[0] === name)[3]
  const start = data.budgets.indexOf(budget) * data.policies.length
  data.policies.forEach((m, i) => {
    const row = byId('comparison').insertRow()
    if (m === policy) row.className = 'current'
    const run = unpack(records[start + i])
    choice(
      cell(row, '', '', 'th'),
      methods[m][0],
      () => {
        byId('policy').value = m
        byId('outcome').value = ''
        render({ name, focusPolicy: m })
      },
      m === policy,
    ).dataset.policy = m
    result(row, run)
    for (const n of [run.fcn, run.grad, run.attempts]) cell(row, integer(n))
  })
  const setup = 'out=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/fit-policy\nmkdir -p "$out"\n'
  byId('command').textContent = setup + replay(name, suite, policy, budget)
  byId('source').href =
    root +
    'fit-cases/' +
    (suite !== 'main' ? suite + '/fixtures.py' : name.startsWith('nist/') ? 'nist.py' : 'cases.py')
  byId('script').href = new URL(policyPath(policy), root + 'fit-cases/').href
}

let data
let current
function render({ name, focusGroup, focusPolicy, focusCase } = {}) {
  const state = Object.fromEntries(ids.map((id) => [id, byId(id).value]))
  const { policy, budget, outcome } = state
  const sampled = select(paired(data, +budget, policy), { ...state, outcome: '' })
  const subset = select(sampled, { outcome })
  drawStats(sampled)
  const rank = { loss: 0, gain: 1, neither: 2, both: 3 }
  subset.sort((a, b) => rank[a.group] - rank[b.group] || a.name.localeCompare(b.name, 'en'))
  byId('method').textContent = methods[policy][1]
  byId('amount').textContent = subset.length + ' ' + (subset.length === 1 ? 'case' : 'cases')
  byId('empty').hidden = Boolean(subset.length)
  const selected = subset.find((r) => r.name === name) || subset[0]
  current = selected?.name
  const list = byId('cases')
  list.replaceChildren()
  for (const entry of subset) {
    const row = list.insertRow()
    const active = entry === selected
    row.className = entry.group + (active ? ' current' : '')
    const button = choice(
      cell(row, '', '', 'th'),
      entry.name.replace(/^(holdout|classic|bounded)\//, ''),
      () => {
        render({ name: entry.name, focusCase: true })
        if (window.innerWidth <= 930) byId('detail').scrollIntoView({ block: 'start' })
      },
      active,
    )
    button.title = entry.name
    cell(row, entry.npar)
    result(row, entry.base)
    result(row, entry.trial)
    const calls = cell(row, integer(entry.trial.calls))
    calls.title = 'MIGRAD used ' + integer(entry.base.calls) + ' calls'
  }
  const stats = aggregate(subset)
  byId('totals').textContent =
    'Shown rows · ' +
    integer(stats.baseCalls) +
    ' MIGRAD calls · ' +
    integer(stats.calls) +
    ' policy calls including ' +
    integer(stats.grad) +
    ' gradients'
  details(selected, policy, +budget)
  const params = new URLSearchParams()
  for (const id of ids) if (state[id] !== defaults[id]) params.set(id, state[id])
  if (current && current !== subset[0].name) params.set('case', current)
  history.replaceState(null, '', location.pathname + (params.size ? '?' + params : '') + location.hash)
  if (focusCase || name) {
    const active = list.querySelector('.current button')
    if (active) {
      if (focusCase) active.focus({ preventScroll: true })
      const box = byId('cases').closest('.case-list')
      const a = active.getBoundingClientRect(),
        b = box.getBoundingClientRect()
      if (a.top < b.top + 32 || a.bottom > b.bottom) box.scrollTop += a.top - b.top - 60
    }
  } else list.closest('.case-list').scrollTop = 0
  if (focusGroup)
    byId('legend')
      .querySelector('.' + focusGroup)
      .focus({ preventScroll: true })
  if (focusPolicy) byId('comparison').querySelector('.current button').focus({ preventScroll: true })
}

function apply(values) {
  for (const key of ids) {
    const control = byId(key)
    control.value = values[key] ?? defaults[key]
    if (control.selectedIndex === -1) control.value = defaults[key]
  }
  render({ name: values.case })
}

async function start() {
  const response = await fetch('scores.json')
  if (!response.ok) throw new Error('Missing results')
  data = await response.json()
  for (const m of data.policies) {
    if (!methods[m]) {
      const guided = m.startsWith('guided')
      methods[m] = [
        (guided ? 'Guided ' : 'Plain ') + m.slice(-1),
        'A frozen policy written ' +
          (guided ? 'with' : 'without') +
          ' the fitting skill. The author had no access to the cases.',
      ]
    }
    byId('policy').add(new Option(methods[m][0], m))
  }
  for (const n of data.budgets) byId('budget').add(new Option(integer(n), n))
  for (const n of [...new Set(data.cases.map((c) => c[1]))].sort((a, b) => a - b))
    byId('dimension').add(new Option(n, n))
  for (const key of ids)
    byId(key).addEventListener(key === 'search' ? 'input' : 'change', () =>
      render({ name: ['budget', 'policy'].includes(key) ? current : undefined }),
    )
  byId('reset').addEventListener('click', () => apply(defaults))
  for (const el of document.querySelectorAll('[data-example]'))
    el.addEventListener('click', () => apply(samples[el.dataset.example]))
  byId('explorer').hidden = false
  apply(Object.fromEntries(new URLSearchParams(location.search)))
  byId('loading').hidden = true
}
start().catch((e) => {
  byId('explorer').hidden = true
  byId('loading').textContent = 'Could not load the fit records. Reload or open the linked results tables.'
  console.error(e)
})
