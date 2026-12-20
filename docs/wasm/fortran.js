// SPDX-License-Identifier: GPL-2.0-or-later
// CERNLIB MINUIT 96.03. See licenses/fortran/NOTICE.txt and checks/wasm/fortran.
let compiled

async function load() {
  const response = await fetch(new URL('./fortran.wasm', import.meta.url))
  if (!response.ok) throw Error(`Cannot load Fortran MINUIT (HTTP ${response.status})`)
  return WebAssembly.compile(await response.arrayBuffer())
}

// Per-run memory isolates the Fortran COMMON blocks, local state and objective trace.
async function run(method, x, y, upper = 0) {
  const module = await (compiled ??= load())
  const calls = []
  const env = { visit: (x, y, f) => calls.push([x, y, f]) }
  const { exports: wasm } = await WebAssembly.instantiate(module, { env })
  wasm._initialize()
  const ptr = wasm.run(method, x, y, upper)
  const data = Array.from(new Float64Array(wasm.memory.buffer, ptr, 15))
  return { calls: calls.slice(data[14]), data }
}

export async function roundTrip(x, a, b) {
  const { data } = await run(0, x, a, b)
  return data[0]
}

export async function minimize(start, upper, target) {
  const { calls, data } = await run(5, start, target, upper)
  return { first: calls[0][0], x: data[0], fval: data[2], calls: calls.length, valid: data[3] === 1 }
}

export async function fit(method, x = -2.7, y = 1.6) {
  const index = ['migrad', 'simplex', 'hesse', 'minos'].indexOf(method)
  if (index < 0) throw RangeError(`Unknown MINUIT method ${method}`)
  if (![x, y].every(Number.isFinite)) throw RangeError('Expected finite coordinates')
  const { calls, data } = await run(index + 1, x, y)
  const hasMinos = data[10] < 0 && data[11] > 0 && data[12] < 0 && data[13] > 0
  return {
    calls,
    values: data.slice(0, 2),
    fval: data[2],
    valid: data[3] === 1 && (method !== 'minos' || hasMinos) && (method !== 'hesse' || data[6] > 0),
    errors: data.slice(4, 6),
    covariance: data[6] > 0 ? data.slice(7, 10) : null,
    minos: hasMinos ? [data.slice(10, 12), data.slice(12, 14)] : null,
  }
}
