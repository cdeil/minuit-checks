// The plots use ideal transformations. The Python example runs separately.
const halfPi = Math.PI / 2
const dist = (u) => (u * u) / (1 + Math.hypot(1, u))
export const cases = [
  {
    limits: '(0, 4)',
    rule: 'x = 2 + 2 sin(u)',
    inverse: 'u = asin(x / 2 − 1)',
    u: (x) => Math.asin(x / 2 - 1),
    span: Math.PI,
    edge: -halfPi,
    range: [0, 4],
    x: (u) => 2 * (1 + Math.sin(u)),
    slope: (u) => (Math.abs(u) === halfPi ? 0 : 2 * Math.cos(u)),
    outside: -2,
    note: 'Both sources have nonnegative flux. A contributes at least 0 and at most the total, 4.',
    why: 'Here u is an angle in radians. Sine runs from −1 to 1, so 2 + 2 sin(u) stays in [0, 4]. Inverse sine (asin) gives the starting angle.',
  },
  {
    limits: '(0, None)',
    rule: 'x = √(1 + u²) − 1',
    inverse: 'u = √(x × (x + 2))',
    u: (x) => Math.sqrt(x * (x + 2)),
    span: Math.sqrt(24),
    edge: 0,
    range: [0, 4],
    x: dist,
    slope: (u) => u / Math.hypot(1, u),
    outside: -2,
    note: 'Drop the known total. A’s flux still has to be nonnegative.',
    why: 'The square root is at least 1. Subtracting 1 gives a distance above zero. Values above 4 are allowed off the plot.',
  },
  {
    limits: '(None, 4)',
    rule: 'x = 4 − (√(1 + u²) − 1)',
    inverse: 'u = √((4 − x) × (6 − x))',
    u: (x) => Math.sqrt((4 - x) * (6 - x)),
    span: Math.sqrt(24),
    edge: 0,
    range: [0, 4],
    x: (u) => 4 - dist(u),
    slope: (u) => -u / Math.hypot(1, u),
    outside: 6,
    note: 'For comparison, keep only the upper bound. This allows unphysical negative flux.',
    why: 'Subtract a nonnegative distance from 4. Either sign of u gives the same x. Negative values of x are possible off the plot.',
  },
  {
    limits: '(None, None)',
    rule: 'x = u',
    inverse: 'u = x',
    u: (x) => x,
    span: 4,
    edge: null,
    range: [-4, 4],
    x: (u) => u,
    slope: () => 1,
    outside: -2,
    note: 'For comparison, drop both physical limits. Now even a negative estimate is allowed.',
    why: 'With no limits MINUIT uses x directly. The two cost curves are identical. The plot shows only part of the range.',
  },
]

export function exampleCode(model, target) {
  return `from iminuit import Minuit

def cost(x):
    return (x ${target < 0 ? '+' : '-'} ${Math.abs(target)})**2

m = Minuit(cost, x=1)
m.limits["x"] = ${model.limits}
m.migrad()
print(m.values["x"])`
}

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
