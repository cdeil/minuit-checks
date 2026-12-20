export const e = 2 * Math.sqrt(4 * Number.EPSILON)
export const fraction = e / (2 * (1 + Math.sqrt(1 - e)))
export const offset = Math.PI / 2 - 8 * Math.sqrt(e)

// Compare the two algorithms at default precision in binary64.
export function roundTrip(x, a, b, narrow) {
  const width = b - a
  const y = (2 * (x - a)) / width - 1
  let u
  if (y * y <= 1 - e) u = Math.asin(y)
  else if (!narrow || x <= a || x >= b) u = Math.sign(y) * offset
  else {
    const d = Math.min(x - a, b - x) / width
    u = Math.sign(y) * (Math.PI / 2 - 2 * Math.asin(Math.sqrt(d)))
  }
  const s = Math.sin(u)
  if (narrow && s * s > 1 - e) {
    const distance = ((width / 2) * Math.cos(u) ** 2) / (1 + Math.abs(s))
    return s < 0 ? a + distance : b - distance
  }
  return a + (width / 2) * (s + 1)
}

export const maps = [
  {
    label: 'Sine',
    formula: 'x = a + (b − a)(1 + sin u)/2',
    bounds:
      'a = 0, b = 1. The solid line is the principal branch. The dotted extensions show how the map folds back.',
    note: 'At ±π/2 the curve flattens. Equal steps in u give smaller changes in x near the ends than near the middle.',
    span: Math.PI,
    edge: -Math.PI / 2,
    ymin: 0,
    ymax: 1,
    x: (u) => (1 + Math.sin(u)) / 2,
    slope: (u) => Math.cos(u) / 2,
  },
  {
    label: 'Lower bound',
    formula: 'x = a + √(1 + u²) − 1',
    bounds: 'a = 0. Both signs of u give the same distance above the lower bound.',
    note: 'Near zero, the distance above the bound is about u²/2. Halving u divides this distance by about four.',
    span: 3,
    edge: 0,
    ymin: 0,
    ymax: 2.2,
    x: (u) => (u * u) / (Math.hypot(1, u) + 1),
    slope: (u) => u / Math.hypot(1, u),
  },
  {
    label: 'Upper bound',
    formula: 'x = b − (√(1 + u²) − 1)',
    bounds: 'b = 1. Both signs of u give the same distance below the upper bound.',
    note: 'This is the lower-bound curve turned upside down. The slope changes sign and still vanishes at u = 0.',
    span: 3,
    edge: 0,
    ymin: -1.2,
    ymax: 1,
    x: (u) => 1 - (u * u) / (Math.hypot(1, u) + 1),
    slope: (u) => -u / Math.hypot(1, u),
  },
  {
    label: 'No bounds',
    formula: 'x = u',
    bounds: 'There is no turning point. The two scales coincide.',
    note: 'A unit step in u changes x by one everywhere. The transformation has no effect on the gradient.',
    span: 3,
    edge: null,
    ymin: -3,
    ymax: 3,
    x: (u) => u,
    slope: () => 1,
  },
]
