// The ideal, unguarded transforms. The one-sided examples use a rationalized
// distance. The display spans x in [0,4], even when only one end is bounded.
const halfPi = Math.PI / 2
const dist = (u) => (u * u) / (1 + Math.hypot(1, u))
export const cases = [
  {
    label: 'Two limits',
    bounds: '0 ≤ x ≤ 4',
    rule: 'x = 2(1 + sin u)',
    span: Math.PI,
    edge: -halfPi,
    range: [0, 4],
    x: (u) => 2 * (1 + Math.sin(u)),
    slope: (u) => (Math.abs(u) === halfPi ? 0 : 2 * Math.cos(u)),
    outside: -2,
    note: 'Sine stays between −1 and 1, so x stays between 0 and 4. Past either turn the curve doubles back.',
  },
  {
    label: 'Lower only',
    bounds: 'x ≥ 0',
    rule: 'x = √(1 + u²) − 1',
    span: Math.sqrt(24),
    edge: 0,
    range: [0, 4],
    x: dist,
    slope: (u) => u / Math.hypot(1, u),
    outside: -2,
    note: 'The square root is at least 1. Either sign of u gives the same nonnegative x. There is no upper limit.',
  },
  {
    label: 'Upper only',
    bounds: 'x ≤ 4',
    rule: 'x = 4 − (√(1 + u²) − 1)',
    span: Math.sqrt(24),
    edge: 0,
    range: [0, 4],
    x: (u) => 4 - dist(u),
    slope: (u) => -u / Math.hypot(1, u),
    outside: 6,
    note: 'Subtract the same distance from 4. Either sign of u moves x below 4. There is no lower limit.',
  },
  {
    label: 'Free',
    bounds: 'any x',
    rule: 'x = u',
    span: 4,
    edge: null,
    range: [-4, 4],
    x: (u) => u,
    slope: () => 1,
    outside: -2,
    note: 'No limits. The two coordinates and the two slopes agree everywhere. The ends of this plot are just the visible range.',
  },
]

export function sample(model, u, target) {
  const x = model.x(u)
  const dx = model.slope(u)
  const physical = 2 * (x - target)
  return { x, dx, physical, internal: physical * dx, cost: (x - target) ** 2 }
}

export function lossExample(exponent) {
  const u = 10 ** exponent
  return { u, squared: u * u, naive: Math.sqrt(1 + u * u) - 1, stable: dist(u) }
}
