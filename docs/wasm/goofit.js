// The solver needs no files or environment. Expose a clock for diagnostics.
let instance
async function init() {
  const response = await fetch(new URL('./goofit-core.wasm', import.meta.url))
  if (!response.ok) throw Error('Cannot load ROOT C++ Minuit2')
  let memory
  const unavailable = () => 8 // WASI EBADF
  const wasi = {
    fd_write: unavailable,
    fd_read: unavailable,
    fd_seek: unavailable,
    fd_close: unavailable,
    environ_get: () => 0,
    environ_sizes_get(n, size) {
      const buf = new DataView(memory.buffer)
      buf.setUint32(n, 0, true)
      buf.setUint32(size, 0, true)
      return 0
    },
    clock_time_get(id, precision, address) {
      const ms = id === 0 ? Date.now() : performance.now()
      new DataView(memory.buffer).setBigUint64(address, BigInt(Math.floor(ms * 1e6)), true)
      return 0
    },
  }
  const { instance } = await WebAssembly.instantiate(await response.arrayBuffer(), {
    wasi_snapshot_preview1: wasi,
  })
  memory = instance.exports.memory
  instance.exports._initialize()
  return instance.exports
}
export async function roundTrip(x, a, b) {
  return (await (instance ??= init())).convert(x, a, b)
}
export async function minimize(start, upper, target) {
  const wasm = await (instance ??= init())
  const ptr = wasm.bounded(start, upper, target)
  const [first, x, fval, calls, valid] = new Float64Array(wasm.memory.buffer, ptr, 5)
  return { first, x, fval, calls, valid: Boolean(valid) }
}
export async function fit(method, x, y) {
  const wasm = await (instance ??= init())
  const kind = ['migrad', 'simplex', 'hesse', 'minos'].indexOf(method)
  if (kind < 0) throw Error('Unknown method')
  const ptr = wasm.runFit(kind, x, y)
  const data = new Float64Array(wasm.memory.buffer, ptr)
  const slice = (i, n = 2) => Array.from(data.subarray(i, i + n))
  return {
    valid: Boolean(data[0]),
    values: slice(1),
    fval: data[3],
    errors: slice(4),
    covariance: Number.isFinite(data[6]) ? slice(6, 3) : null,
    minos: kind === 3 ? [slice(9), slice(11)] : null,
    calls: Array.from({ length: data[13] }, (_, i) => slice(14 + 3 * i, 3)),
  }
}
