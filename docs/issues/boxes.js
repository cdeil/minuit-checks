const $ = (id) => document.getElementById(id)
const buttons = [...$('boxes').children]
function show(data, i) {
  const { bound: b, raw, cubic, stats } = data[i]
  buttons.forEach((button, j) => button.setAttribute('aria-pressed', i === j))
  const scale = 126 / Math.max(1.09, b * 1.04)
  const X = (x) => 215 + scale * x,
    Y = (y) => 157 - scale * y
  const p = (points) => points.map(([x, y]) => X(x) + ',' + Y(y)).join(' ')
  const box =
    '<rect x="' + X(-b) + '" y="' + Y(b) + '" width="' + 2 * scale * b + '" height="' + 2 * scale * b + '"/>'
  const dot = ([x, y], fill, r) =>
    '<circle cx="' + X(x) + '" cy="' + Y(y) + '" fill="' + fill + '" r="' + r + '"/>'
  const outside = cubic.filter(([x, y]) => Math.max(Math.abs(x), Math.abs(y)) > b + 1e-9)
  $('box-plot').innerHTML =
    '<clipPath id="legal">' +
    box +
    '</clipPath><g fill="none" stroke="#90a59c">' +
    box +
    '</g>' +
    '<circle cx="215" cy="157" r="' +
    scale +
    '" fill="#dbeee2" clip-path="url(#legal)"/>' +
    '<circle cx="215" cy="157" r="' +
    scale +
    '" fill="none" stroke="#547469" stroke-dasharray="4 4"/>' +
    '<polyline points="' +
    p(raw) +
    '" fill="none" stroke="#12584a" stroke-width="2.5"/>' +
    '<polyline points="' +
    p(cubic) +
    '" fill="none" stroke="#4d78a3" stroke-width="2"/>' +
    outside.map((pt) => dot(pt, '#b64412', 2.4)).join('') +
    raw.map((pt) => dot(pt, '#12584a', 3.3)).join('') +
    '<text text-anchor="middle" x="215" y="16">x, y within ±' +
    b +
    '</text>' +
    '<text text-anchor="middle" x="215" y="312">x² + y² = 1</text>'
  $('box-body').replaceChildren()
  for (const [key, label] of [
    ['raw', 'Raw'],
    ['cubic', 'Cubic'],
    ['linear', 'Linear trial'],
  ]) {
    const tr = $('box-body').insertRow(),
      s = stats[key]
    tr.innerHTML =
      '<th>' +
      label +
      '</th><td>' +
      (key === 'raw' ? raw.length - 1 : cubic.length) +
      '</td><td class="' +
      (s.outside ? 'bad' : 'pass') +
      '">' +
      s.outside +
      '</td><td>' +
      Number(s.peak.toFixed(5)) +
      '</td>'
  }
  $('box-note').textContent = [
    'Even the corners cost only 0.125. No point reaches 1. The four returned vertices miss the corners of the allowed square. Smoothing cannot recover them.',
    'Every raw vertex is legal. The periodic cubic bows out past ±0.75. Here straight segments stay in bounds and follow the edges more closely.',
    'The entire circle fits. The cubic stays inside and follows the circle more closely than straight segments.',
  ][i]
}
fetch('./boxes.json')
  .then((r) => r.json())
  .then((data) => {
    buttons.forEach((button, i) => (button.onclick = () => show(data, i)))
    show(data, 1)
  })
  .catch(() => {
    $('box-note').textContent =
      'Could not load boxes.json. Open the recorded values to inspect the measurements.'
  })
