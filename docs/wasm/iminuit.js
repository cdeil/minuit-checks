// Load the published CPython wheel only on request.
const cdn = 'https://cdn.jsdelivr.net/pyodide/v314.0.8/full/'
const wheel =
  'https://files.pythonhosted.org/packages/e7/6a/367bab5f364f63dbfb6d8d36ce30bf17bcc0ab6849a9aa68ee3ed88e16dc/iminuit-2.33.0-cp314-cp314-pyemscripten_2026_0_wasm32.whl'
let ready
async function init() {
  const { loadPyodide } = await import(cdn + 'pyodide.mjs')
  const py = await loadPyodide({ indexURL: cdn })
  await py.loadPackage('numpy')
  await py.loadPackage(wheel)
  const script = await fetch(new URL('./fit.py', import.meta.url))
  if (!script.ok) throw Error('Cannot load the iminuit driver')
  py.runPython(await script.text())
  return {
    py,
    fit: py.globals.get('fit'),
    convert: py.globals.get('convert'),
    minimize: py.globals.get('minimize'),
  }
}

export async function runtime() {
  return (await (ready ??= init())).py
}
export async function minimize(start, upper, target) {
  return JSON.parse((await (ready ??= init())).minimize(start, upper, target))
}

export async function fit(method, x, y) {
  return JSON.parse((await (ready ??= init())).fit(method, x, y))
}
export async function roundTrip(x, a, b) {
  return (await (ready ??= init())).convert(x, a, b)
}
