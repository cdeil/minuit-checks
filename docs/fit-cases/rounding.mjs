// The value is evaluated in double and rounded once, as in the native witness.
export const spacing = 2 ** -10
export const radius = Math.sqrt(spacing / 2)
export const up = 0.3
export const offsets = [8192.5, 64.5, 0]
export const domain = 0.0225

export function rise(x, sign) {
  if (Math.abs(x) >= radius) return x * x
  const z = x / radius
  const d = 0.94 + sign * 0.02 * z - 0.999 * z * z
  const t = d / 0.01
  const h = d <= 0 ? 0 : d >= 0.01 ? d - 0.005 : 0.01 * t ** 3 * (1 - t / 2)
  return (spacing / 2) * (z * z + h)
}

export function rounded(x, sign, offset) {
  return Math.fround(offset + rise(x, sign)) - offset
}

export function reference(sign) {
  let lo = -1,
    hi = 1
  for (let i = 0; i < 64; i++) {
    const z = (lo + hi) / 2
    const t = Math.max(0, Math.min(1, (0.94 + sign * 0.02 * z - 0.999 * z ** 2) / 0.01))
    const slope = 2 * z + (sign * 0.02 - 1.998 * z) * t ** 2 * (3 - 2 * t)
    if (slope < 0) lo = z
    else hi = z
  }
  const center = (radius * (lo + hi)) / 2
  const extent = Math.sqrt(up + rise(center, sign))
  return { center, left: -extent - center, right: extent - center, extent }
}

export function probe(x, offset) {
  return [1, -1].map((sign) => ({
    exact: 1e6 * rise(x, sign),
    seen: 1e6 * rounded(x, sign, offset),
  }))
}
