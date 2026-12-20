import { byId as $, fatal } from '../engines.js'
const fmt = (n) => n.toLocaleString('en-US')
function show({ rows, parity }) {
  const max = Math.max(...rows.map((r) => r.source.lines))
  const meter = (n, type = '') =>
    '<span class="meter ' + type + '" style="--length:' + (100 * n) / max + '%">' + fmt(n) + '</span>'
  for (const r of rows) {
    const tr = $('counts').insertRow()
    const row = $('counts').insertRow()
    row.id = r.id + '-detail'
    row.className = 'breakdown'
    row.hidden = true
    tr.innerHTML =
      '<th><button class="cell" aria-expanded="false" aria-controls="' +
      row.id +
      '">' +
      r.name +
      '</button></th><td>' +
      r.source.files +
      '</td><td>' +
      meter(r.source.lines) +
      '</td><td>' +
      r.tests.files +
      '</td><td>' +
      meter(r.tests.lines, 'test') +
      '</td><td><a class="pin" href="https://github.com/' +
      r.repo +
      '/tree/' +
      r.commit +
      '">' +
      r.commit.slice(0, 7) +
      '</a></td>'
    row.innerHTML =
      '<td colspan="6">' +
      r.scope +
      '<div class="parts">' +
      r.parts
        .map(
          (part) =>
            '<span><a href="' + part.url + '">' + part.label + '</a> · ' + fmt(part.lines) + ' lines</span>',
        )
        .join('') +
      '</div></td>'
    const b = tr.querySelector('button')
    b.onclick = () => {
      row.hidden = !row.hidden
      b.setAttribute('aria-expanded', !row.hidden)
    }
  }
  const prefixes = ['2006/src/packlib/minuit/code/', 'math/minuit2/src/', 'src/', 'src/']
  const files = [
    ['MIGRAD', 'mnmigr.F', 'VariableMetricBuilder.cxx', 'iminuit/minuit.py#L815', 'migrad/builder.rs'],
    ['SIMPLEX', 'mnsimp.F', 'SimplexBuilder.cxx', 'iminuit/minuit.py#L888', 'simplex/builder.rs'],
    ['HESSE', 'mnhess.F', 'MnHesse.cxx', 'iminuit/minuit.py#L1494', 'hesse/mod.rs'],
    ['MINOS', 'mnmnos.F', 'MnMinos.cxx', 'iminuit/minuit.py#L1615', 'minos/mod.rs'],
    [
      'Two bounds',
      'mnpint.F#L19',
      'MnParameterTransformation.cxx#L38',
      'usertransformation.cpp#L62',
      'transform/sin.rs#L34',
    ],
  ]
  for (const [name, ...paths] of files) {
    $('algorithm-links').insertRow().innerHTML =
      '<th>' +
      name +
      '</th>' +
      paths
        .map((path, i) => {
          const r = rows[i]
          const url = 'https://github.com/' + r.repo + '/blob/' + r.commit + '/' + prefixes[i] + path
          return '<td><a href="' + url + '">' + path.replace('iminuit/', '') + '</a></td>'
        })
        .join('')
  }
  for (const p of parity) {
    const label = (url) => url.split('/')[4].replace('minuit2-rs', 'Rust').replace('root', 'ROOT')
    const different = label(p.url) !== label(p.also)
    const pair = different
      ? [label(p.url), label(p.also)]
      : p.url.includes('call_trace_parity')
        ? ['Rosenbrock', 'Limits']
        : ['Study', 'Details']
    $('shared').insertRow().innerHTML =
      '<th>' +
      p.label +
      '</th><td>' +
      p.text +
      '</td><td><a href="' +
      p.url +
      '">' +
      pair[0] +
      '</a> · <a href="' +
      p.also +
      '">' +
      pair[1] +
      '</a></td>'
  }
}
fetch('../inventory.json')
  .then((r) => r.json())
  .then(show)
  .catch((e) => fatal($('counts').parentNode.parentNode, e))
