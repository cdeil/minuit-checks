// The format and policy order come from fit-cases/publish.py.
export function unpack([status, fcn, grad, residual, attempts, outside = 0, nonfinite = 0]) {
  const valid = Boolean(status & 1)
  const reached = Boolean(status & 2)
  const capped = Boolean(status & 4)
  return {
    valid,
    reached,
    capped,
    infeasible: Boolean(status & 8),
    outside,
    nonfinite,
    pass: valid && reached,
    fcn,
    grad,
    residual,
    attempts,
    calls: fcn + grad,
  }
}

export function paired(data, budget, policy) {
  const offset = data.budgets.indexOf(budget) * data.policies.length
  const method = data.policies.indexOf(policy)
  if (offset < 0 || method < 0 || data.policies[0] !== 'once') throw new Error('Unknown comparison')
  return data.cases.map(([name, npar, nfree, runs]) => {
    const base = unpack(runs[offset])
    const trial = unpack(runs[offset + method])
    const first = name.split('/', 1)[0]
    const suite = ['holdout', 'classic', 'bounded'].includes(first) ? first : 'main'
    const delta = Number(trial.pass) - Number(base.pass)
    return {
      name,
      npar,
      nfree,
      suite,
      base,
      trial,
      delta,
      group: delta > 0 ? 'gain' : delta < 0 ? 'loss' : trial.pass ? 'both' : 'neither',
    }
  })
}

export function select(rows, filters) {
  return rows.filter(
    (r) =>
      (!filters.suite || r.suite === filters.suite) &&
      (!filters.dimension || r.npar === Number(filters.dimension)) &&
      (!filters.search || r.name.toLowerCase().includes(filters.search.toLowerCase())) &&
      (!filters.outcome ||
        (filters.outcome === 'validMiss'
          ? r.trial.valid && !r.trial.reached
          : filters.outcome === 'outside'
            ? r.trial.infeasible
            : filters.outcome === 'probe'
              ? r.trial.outside > 0
              : filters.outcome === 'nonfinite'
                ? r.trial.nonfinite > 0
                : filters.outcome === 'cap'
                  ? r.trial.capped
                  : filters.outcome === 'baselineMiss'
                    ? r.base.valid && !r.base.reached
                    : r.group === filters.outcome)),
  )
}

export function aggregate(rows) {
  const counts = { gain: 0, loss: 0, both: 0, neither: 0 }
  const costs = []
  const summary = { baseline: 0, selected: 0, valid: 0, missed: 0, calls: 0, baseCalls: 0, grad: 0 }
  for (const { group, base, trial } of rows) {
    counts[group]++
    summary.baseline += Number(base.pass)
    summary.selected += Number(trial.pass)
    summary.valid += Number(trial.valid)
    summary.missed += Number(trial.valid && !trial.reached)
    summary.calls += trial.calls
    summary.baseCalls += base.calls
    summary.grad += trial.grad
    if (group === 'both') costs.push(trial.calls / base.calls)
  }
  costs.sort((a, b) => a - b)
  const n = costs.length
  const median = n === 0 ? null : (costs[Math.floor(n / 2)] + costs[Math.floor((n - 1) / 2)]) / 2
  return { ...counts, ...summary, median, size: rows.length }
}

export function verdict(run) {
  if (run.pass) return 'Pass'
  if (run.infeasible) return 'Outside'
  if (run.valid) return 'Valid miss'
  if (run.reached) return 'Target only'
  return run.capped ? 'Stopped' : 'Invalid'
}

export function policyPath(policy) {
  if (policy === 'once') return 'run.py'
  if (/^(plain|guided)/.test(policy)) return '../skills/evaluation/policies/' + policy + '.py'
  const dir = ['direct', 'paired', 'reflect'].includes(policy) ? 'generalization/' : 'experiments/'
  return dir + policy + '.py'
}

export function replay(name, suite, policy, budget) {
  const program = policy === 'once' ? '' : policyPath(policy) + ' '
  const quoted = "'" + name.replaceAll("'", "'\\''") + "'"
  return (
    'uv run --python 3.14 drive.py ' +
    program +
    '--suite ' +
    suite +
    ' --cases ' +
    quoted +
    ' --budgets ' +
    budget +
    ' --output "$out/case.jsonl"'
  )
}
