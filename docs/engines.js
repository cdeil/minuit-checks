export const engines = {
  goofit: { name: 'ROOT C++', version: '6.42.00', load: () => import('./wasm/goofit.js') },
  rust: { name: 'minuit2-rs', version: '0.7.1', load: () => import('./wasm/rust.js') },
  fortran: { name: 'Fortran MINUIT', version: '96.03', load: () => import('./wasm/fortran.js') },
  iminuit: { name: 'iminuit', version: '2.33.0', load: () => import('./wasm/iminuit.js') },
}
export const methods = ['migrad', 'simplex', 'hesse', 'minos']
export const number = (x, n = 6) =>
  Number.isFinite(x) ? Number(x.toPrecision(n)).toString().replace(/^-/, '−') : '—'
export const byId = (id) => document.getElementById(id)
export function fatal(element, err) {
  element.textContent = 'Unavailable. ' + err.message
  element.classList.add('bad')
}
