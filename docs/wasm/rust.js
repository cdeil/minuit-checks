// SPDX-License-Identifier: LGPL-2.1-or-later
// minuit2-rs 0.7.1. See licenses/rust/NOTICE.txt and checks/wasm/rust.
let modulePromise

async function load() {
  const response = await fetch(new URL('./rust.wasm', import.meta.url))
  if (!response.ok) throw new Error(`Could not load minuit2-rs (HTTP ${response.status})`)
  const { instance } = await WebAssembly.instantiate(await response.arrayBuffer())
  return instance.exports
}

export async function roundTrip(x, a, b) {
  const wasm = await (modulePromise ??= load())
  return wasm.round_trip(x, a, b)
}

export async function minimize(start, upper, target) {
  const wasm = await (modulePromise ??= load())
  const ptr = wasm.minimize(start, upper, target)
  const [first, x, fval, calls, valid] = new Float64Array(wasm.memory.buffer, ptr, 5)
  return { first, x, fval, calls, valid: Boolean(valid) }
}

export async function fit(method, x = -2.7, y = 1.6, sx = 0.1, sy = 0.1) {
  const index = ['migrad', 'simplex', 'hesse', 'minos'].indexOf(method)
  if (index < 0) throw new RangeError(`Unknown minuit2-rs method ${method}`)
  if (![x, y, sx, sy].every(Number.isFinite) || sx <= 0 || sy <= 0) {
    throw new RangeError('Expected finite coordinates and positive step sizes')
  }

  const wasm = await (modulePromise ??= load())
  const ptr = wasm.run(index, x, y, sx, sy)
  // Copy before the next request can replace the result in WASM memory.
  const data = Array.from(new Float64Array(wasm.memory.buffer, ptr, wasm.result_len()))
  const calls = []
  for (let i = 13; i < data.length; i += 3) calls.push(data.slice(i, i + 3))
  return {
    calls,
    valid: data[0] === 1,
    values: data.slice(1, 3),
    fval: data[3],
    errors: data.slice(4, 6),
    covariance: Number.isNaN(data[6]) ? null : data.slice(6, 9),
    minos: Number.isNaN(data[9]) ? null : [data.slice(9, 11), data.slice(11, 13)],
  }
}
