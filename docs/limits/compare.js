import { byId as $, number, fatal } from '../engines.js'
import { minimize as migrad } from '../wasm/goofit.js'
import { minimize as rust } from '../wasm/rust.js'
import { minimize as fortran } from '../wasm/fortran.js'
import { minimize as basin } from '../wasm/basin.js'
import { minimize as iminuit } from '../wasm/iminuit.js'
import { compare } from '../wasm/scipy.js'

const samples = [
  [
    1.5,
    1e9,
    1.5,
    'The starting point is already optimal. Compare the first evaluation with 1.5. The MINUIT guard forces a search back from inside the interval.',
  ],
  [0, 10, 2, 'The slope at zero is −4. A step to the right helps.'],
  [
    0,
    10,
    -2,
    'The slope at zero is +4. The constrained minimum is at zero with F = 4. Every feasible move increases F.',
  ],
]
const buttons = Array.from($('examples').children)
let sample = 0,
  request = 0,
  python = false,
  scipy = false
function run() {
  const id = ++request
  const [start, upper, target, lesson] = samples[sample]
  const exact = Math.max(0, Math.min(upper, target))
  buttons.forEach((b, i) => b.setAttribute('aria-pressed', i === sample))
  $('problem').textContent =
    'Start ' +
    start +
    '  ·  [0, ' +
    (upper === 1e9 ? '10⁹' : upper) +
    ']  ·  t = ' +
    number(target) +
    '  ·  exact x* = ' +
    exact
  $('lesson').textContent = lesson
  $('fits').replaceChildren()
  async function row(name, result, trf = false) {
    const tr = $('fits').insertRow()
    tr.innerHTML = '<th>' + name + '</th><td colspan="6">Running…</td>'
    try {
      const { first, x, calls, fval, valid, status } = await result
      if (request !== id) return
      const miss = Math.abs(x - exact)
      const stop = valid
        ? trf
          ? { 1: 'gtol', 2: 'ftol', 3: 'xtol', 4: 'ftol + xtol' }[status]
          : 'success'
        : 'failed'
      tr.deleteCell(1)
      for (const value of [number(first, 9), number(x, 9), number(miss, 4), number(fval, 6), calls, stop])
        tr.insertCell().textContent = value
      if (Math.abs(first - start) > 1e-6) tr.cells[1].className = 'hot'
      if (miss > 0.01) tr.cells[3].className = 'bad'
      if (!valid) tr.cells[6].className = 'bad'
      if (trf && sample === 1 && status === 2 && miss > 1)
        $('lesson').textContent =
          lesson +
          ' SciPy TRF stopped near zero after ' +
          calls +
          ' calls on its cost-change test (ftol). Compare the next row with only that test disabled.'
    } catch (error) {
      if (request === id) fatal(tr.cells[1], error)
    }
  }
  const args = [start, upper, target]
  row('ROOT C++ · MIGRAD', migrad(...args))
  row('minuit2-rs · MIGRAD', rust(...args))
  row('Fortran MINUIT · MIGRAD', fortran(...args))
  if (python) row('iminuit · MIGRAD', iminuit(...args))
  row('Basin · L-BFGS-B', basin(...args))
  if (scipy) {
    const results = compare(...args)
    for (const [key, name] of [
      ['L-BFGS-B', 'L-BFGS-B'],
      ['trf', 'TRF'],
      ['trf-no-ftol', 'TRF, ftol off'],
      ['Nelder-Mead', 'Nelder–Mead'],
    ]) {
      row(
        'SciPy · ' + name,
        results.then((data) => data[key]),
        key.startsWith('trf'),
      )
    }
    const finish = () => {
      $('scipy').hidden = true
    }
    results.then(finish, finish)
  }
}
buttons.forEach(
  (button, i) =>
    (button.onclick = () => {
      sample = i
      run()
    }),
)
export function enablePython() {
  python = true
  if (!scipy) $('scipy').textContent = 'Load SciPy'
  run()
}
$('scipy').onclick = () => {
  scipy = true
  $('scipy').disabled = true
  $('scipy').textContent = 'Loading SciPy…'
  if (python) run()
  else $('py').click()
}
run()
