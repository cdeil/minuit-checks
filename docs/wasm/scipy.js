import { runtime } from './iminuit.js'
let ready
async function init() {
  const py = await runtime()
  await py.loadPackage('scipy')
  const script = await fetch(new URL('./bounds.py', import.meta.url))
  if (!script.ok) throw Error('Cannot load the SciPy driver')
  py.runPython(await script.text())
  return py.globals.get('compare')
}
export async function compare(start, upper, target) {
  return JSON.parse((await (ready ??= init()))(start, upper, target))
}
