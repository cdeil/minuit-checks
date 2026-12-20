// The published circular-orbit reference for the APF instrument (eccentricity = 0).
// The time coordinate is BJD − 2450000 days.
export const period = 4.230755352442322
export const observation = 10135.999679999892
export const velocity = (t) =>
  1.0039420520029108 + 55.79941155867831 * Math.cos((2 * Math.PI * t) / period + 4.93396816894529)
export const spacing = (10827.9707200001 - 9004.121329999994) / 239
export const start = 9004.121329999994 + Math.floor((observation - 9004.121329999994) / spacing) * spacing

export function interpolation(n) {
  // Subdivide exactly one of the original 239 intervals.
  const h = spacing / n
  const t = start + Math.floor((observation - start) / h) * h
  return velocity(t) + ((observation - t) / h) * (velocity(t + h) - velocity(t))
}

export const level = ([x, y]) => x * x + y * y
export const miss = (point) => Math.abs(level(point) - 1)
export function score(points) {
  const worst = points.reduce((a, b) => (miss(a) >= miss(b) ? a : b))
  return { worst, error: miss(worst), outside: points.filter((p) => miss(p) > 0.01).length }
}
