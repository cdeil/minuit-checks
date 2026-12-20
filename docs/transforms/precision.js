const get = (id) => document.getElementById(id)
const choices = [...get('range').querySelectorAll('button')]
const controls = [get('type'), get('power')]
const superscript = (n) =>
  String(n)
    .split('')
    .map((c) => (c === '-' ? '⁻' : '⁰¹²³⁴⁵⁶⁷⁸⁹'[Number(c)]))
    .join('')
let two = true
function update(wasm) {
  const e = Number(get('power').value)
  const d = Number('1e' + e)
  const kind = get('type').selectedIndex
  const p = wasm.bits(kind)
  const x = '10' + superscript(e)
  get('input').textContent = 'x = ' + x
  const rows = two
    ? [
        ['Plain sine', 0],
        ['Stable sine', 1],
        ['Local angle', 2],
        ['ROOT #24707', 5],
      ]
    : [
        ['Plain root', 3],
        ['Stable root', 4],
        ['ROOT #24613¹', 6],
      ]
  const values = rows.map(([, method]) => wasm.convert(kind, method, d))
  // For d in this slider range the critical sum loses d below the midpoint
  // between adjacent numbers at 1 (the spacing differs above and below 1).
  const lost = two ? 2 * d <= 2 ** (-p - 1) : d <= 2 ** -p
  get('rounding').textContent = two
    ? lost
      ? '2x − 1 rounds to −1. The inverse sine gets the same input as for x = 0.'
      : '2x − 1 is distinguishable from −1. Subtraction may still lose digits.'
    : lost
      ? '1 + x rounds to 1. Subtract 1 from its square and the step vanishes.'
      : '1 + x is distinguishable from 1. Subtraction may still lose digits.'
  get('results').innerHTML = rows
    .map(([name], i) => {
      const value = values[i]
      const err = Math.abs(value - d) / d
      const digits = Math.max(0, Math.min(15, Math.floor(-Math.log10(err))))
      return (
        '<tr><td>' +
        name +
        '</td><td>' +
        (value === 0 ? '0' : Number(value.toPrecision(10))) +
        '</td><td><span class="kept" style="--pct:' +
        (100 * digits) / 15 +
        '%">' +
        (digits === 15 ? '15+' : digits) +
        '</span></td></tr>'
      )
    })
    .join('')
  get('finding').textContent = two
    ? 'Only the first three rows use the selected precision. ROOT stores u near −π/2. The local angle starts at zero.'
    : 'Only the first two rows use the selected precision. ¹The draft includes the earlier one-sided fix.'
  get('formula-title').textContent = two ? 'Two limits' : 'Lower limit only'
  get('formulas').innerHTML = two
    ? '<p><b>Plain sine</b> &nbsp; u = asin(2x − 1) &nbsp; → &nbsp; x = (1 + sin u)/2</p><p><b>Stable sine</b> &nbsp; u = 2 asin(√x) − π/2 &nbsp; → &nbsp; x = cos²u / [2(1 − sin u)]</p><p><b>Local angle</b> &nbsp; v = asin(√x) &nbsp; → &nbsp; x = sin²v</p>'
    : '<p><b>Plain root</b> &nbsp; u = √[(x + 1)² − 1] &nbsp; → &nbsp; x = √(1 + u²) − 1</p><p><b>Stable root</b> &nbsp; u = √[x(x + 2)] &nbsp; → &nbsp; x = u² / [√(1 + u²) + 1]</p>'
  get('analogy').innerHTML = two
    ? 'Near the pole, <a href="https://github.com/cds-astro/cds-healpix-rust/blob/bf52607387fe4687c055cae090f78a00e584f359/src/lib.rs#L1323-L1338">Rust HEALPix</a> needs √[3(1 − sin φ)]. It computes √6 cos(φ/2 + π/4) in the north. The same half-angle trick preserves a small distance here.'
    : 'Multiply the difference by the matching sum. The two large terms cancel on paper, before rounding. This works even when √(1 + u²) itself rounds to 1.'
}
async function load() {
  const r = await fetch(new URL('../wasm/precision.wasm', import.meta.url))
  if (!r.ok) throw Error('Could not load WebAssembly')
  const { instance } = await WebAssembly.instantiate(await r.arrayBuffer())
  const wasm = instance.exports
  wasm._initialize()
  for (const [i, cell] of [...get('wasm').cells].slice(1).entries()) cell.textContent = wasm.bits(i)
  for (const control of controls) control.addEventListener('input', () => update(wasm))
  choices.forEach((button, i) =>
    button.addEventListener('click', () => {
      two = i === 0
      choices.forEach((b) => b.setAttribute('aria-pressed', String(b === button)))
      update(wasm)
    }),
  )
  update(wasm)
}
load().catch((error) => {
  get('rounding').textContent = 'Could not load the C++ experiment. Reload to try again.'
  console.error(error)
})
