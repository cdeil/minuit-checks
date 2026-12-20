import { byId as $, fatal } from '../engines.js'

const fmt = (n) => n.toLocaleString('en-US')
const layers = {
  root: 'ROOT C++',
  bindings: 'iminuit · pybind11',
  python: 'iminuit · Python',
  root_tests: 'ROOT C++ tests',
  iminuit_tests: 'iminuit tests',
}
const routes = {
  MIGRAD: [
    [
      'm.migrad()',
      'iminuit/minuit.py#L2937-L2970',
      'Retry invalid minima at strategy 2, optionally with SIMPLEX, unless the call limit was reached.',
    ],
    [
      'MnMigrad',
      'migrad.cpp#L9-L17',
      'Keep the callback alive. The inherited <a data-src="application.cpp#L8-L15">call</a> invokes <a data-src="MnApplication.cxx#L26-L54">MnApplication</a>.',
    ],
    [
      'Minimize',
      'ModularFunctionMinimizer.cxx#L32-L58',
      'Choose analytical or numerical derivatives and build an initial estimate. The <a data-src="MnSeedGenerator.cxx">seed</a> already costs calls.',
    ],
    [
      'VariableMetricBuilder',
      'VariableMetricBuilder.cxx#L229-L341',
      'Search along −H⁻¹g. Update curvature and check the estimated distance to minimum. A final <a data-src="VariableMetricBuilder.cxx#L133-L144">HESSE</a> can run here.',
    ],
  ],
  HESSE: [
    [
      'm.hesse()',
      'iminuit/minuit.py#L1559-L1599',
      'Reuse a minimum or construct a fresh <a data-src="functionminimum_extra.cpp#L20-L49">seed</a>. Reapply precision and calculate the convergence goal.',
    ],
    [
      'update_fmin',
      'hesse.cpp#L11-L29',
      'Start a local function counter at zero. Check the revised distance to minimum and the call limit before attaching the result.',
    ],
    [
      'MnHesse',
      'MnHesse.cxx#L74-L95',
      'Use the analytical Hessian if available with an analytical gradient. Otherwise estimate curvature from <a data-src="MnHesse.cxx#L181-L239">trial steps</a>.',
    ],
    [
      'FunctionMinimum',
      'functionminimum.cpp#L40-L59',
      'Expose covariance quality, forced positive definiteness and convergence as distinct flags. Python <a data-src="iminuit/minuit.py#L1600-L1613">refreshes</a> the covariance.',
    ],
  ],
  MINOS: [
    [
      'm.minos()',
      'iminuit/minuit.py#L1701-L1731',
      'Temporarily scale the target cost rise for the confidence level. Request an interval for each selected parameter.',
    ],
    [
      'MnMinos',
      'minos.cpp#L31-L36',
      'The binding keeps both the objective and the minimum alive. C++ searches the <a data-src="MnMinos.cxx#L75-L92">two sides</a> separately.',
    ],
    [
      'FindCrossValue',
      'MnMinos.cxx#L119-L174',
      'Start one estimated error away, respect parameter limits and shift correlated parameters before fixing the coordinate.',
    ],
    [
      'MnFunctionCross',
      'MnFunctionCross.cxx#L107-L145',
      'Refit the free coordinates with MIGRAD to locate the target. <a data-src="minos.cpp#L11-L27">Per-side flags</a> distinguish a limit, exhausted calls and a new minimum.',
    ],
  ],
  Contours: [
    [
      'm.mncontour()',
      'iminuit/minuit.py#L2249-L2267',
      'Choose two free axes. Scale the cost target for two parameters and call the native contour routine by default.',
    ],
    [
      'MnContours',
      'contours.cpp#L10-L20',
      'Keep the input minimum alive and request a polygon. C++ starts from <a data-src="MnContours.cxx#L62-L80">MINOS intervals</a> on both axes.',
    ],
    [
      'Contour',
      'MnContours.cxx#L304-L341',
      'Fill a wide gap by crossing the target in a perpendicular direction. Each crossing can call MIGRAD repeatedly. Failure can leave a partial curve.',
    ],
    [
      'Return to Python',
      'iminuit/minuit.py#L2261-L2275',
      'Take the points, append the first vertex to close the polygon and optionally interpolate. Check the <a href="../issues/">profiled cost</a> at the original vertices.',
    ],
  ],
}

function render({ groups, pins, children, root_sections }, link) {
  function url(layer, path) {
    const [repo, hash, prefix] = pins[layer.startsWith('root') ? 'root' : 'iminuit']
    return 'https://github.com/' + repo + '/blob/' + hash + '/' + prefix + path
  }
  let metric = 0
  let selected = 'root'
  const sum = (group) => Object.values(group).reduce((total, pair) => total + pair[metric], 0)
  const bar = (n, max, colour) =>
    '<span class="track"><span style="width:' +
    (100 * n) / max +
    '%;background:' +
    colour +
    '"></span></span>'
  const row = (label, n, max, colour) =>
    '<span class="measure"><span>' + label + '</span>' + bar(n, max, colour) + '<b>' + fmt(n) + '</b></span>'
  function inspect(layer) {
    selected = layer
    for (const b of $('slices').children) b.setAttribute('aria-pressed', b.dataset.layer === layer)
    const roles = Object.entries(groups[layer])
    const max = Math.max(...roles.map(([, files]) => sum(files)))
    $('roles').innerHTML = roles
      .map(([label, files]) => {
        const paths = Object.keys(files).sort((a, b) => files[b][metric] - files[a][metric])
        return (
          '<details><summary>' +
          row(label + ' (' + paths.length + ')', sum(files), max, '#497969') +
          '</summary><div class="parts">' +
          paths
            .map(
              (path) =>
                '<span><a href="' +
                url(layer, path) +
                '">' +
                path.split('/').pop() +
                '</a> · ' +
                fmt(files[path][metric]) +
                '</span>',
            )
            .join('') +
          '</div></details>'
        )
      })
      .join('')
  }
  $('slices').innerHTML = Object.entries(layers)
    .map(([k, name]) => '<button data-layer="' + k + '">' + name + '</button>')
    .join('')
  for (const button of $('slices').children) button.onclick = () => inspect(button.dataset.layer)

  function measure() {
    const totals = Object.fromEntries(
      Object.entries(groups).map(([key, group]) => [
        key,
        Object.values(group).reduce((total, files) => total + sum(files), 0),
      ]),
    )
    const sections = root_sections.map((names) => names.reduce((n, name) => n + sum(groups.root[name]), 0))
    const colours = ['#176653', '#5b83a6', '#c36a34']
    $('layers').innerHTML =
      ['root', 'python', 'bindings']
        .map(
          (k) =>
            '<button data-layer="' +
            k +
            '">' +
            row(layers[k], totals[k], totals.root, '#176653') +
            '</button>',
        )
        .join('') +
      '<div class="split">ROOT C++ by role</div><div class="stack">' +
      sections
        .map(
          (n, i) =>
            '<span style="background:' + colours[i] + ';width:' + (100 * n) / totals.root + '%"></span>',
        )
        .join('') +
      '</div>' +
      '<div class="legend">' +
      ['Methods & maths', 'State & interfaces', 'Integration & output']
        .map(
          (name, i) =>
            '<div style="--key:' +
            colours[i] +
            '">' +
            name +
            '<strong>' +
            fmt(sections[i]) +
            ' · ' +
            Math.round((100 * sections[i]) / totals.root) +
            '%</strong></div>',
        )
        .join('') +
      '</div>'
    $('tests').innerHTML = ['root_tests', 'iminuit_tests']
      .map(
        (k) =>
          '<button data-layer="' + k + '">' + row(layers[k], totals[k], totals.root, '#5b83a6') + '</button>',
      )
      .join('')
    for (const button of document.querySelectorAll('#size button[data-layer]'))
      button.onclick = () => {
        inspect(button.dataset.layer)
        $('files').open = true
        $('files').querySelector('[aria-pressed="true"]').focus({ preventScroll: true })
        $('files').scrollIntoView()
      }
    inspect(selected)
  }
  for (const button of $('metric').children)
    button.onclick = () => {
      metric = Number(button.dataset.index)
      for (const b of $('metric').children) b.setAttribute('aria-pressed', b === button)
      measure()
    }
  measure()
  $('members').innerHTML = [
    ['Archive', 'archive'],
    ['ROOT C++ MIGRAD', 'migrad'],
    ['iminuit _core', 'extension'],
    ['Without MnScan', 'no_scan'],
  ]
    .map(([label, key]) =>
      row(label, link[key].length, link.archive.length, key === 'no_scan' ? '#c36a34' : '#176653'),
    )
    .join('')

  const child = (name) => '<a href="' + url('root', 'inc/Minuit2/' + name + '.h') + '">' + name + '</a>'
  $('branches').innerHTML = Object.entries(children)
    .map(
      ([base, names]) =>
        '<tr><th>' +
        child(base) +
        '</th><td>' +
        names.length +
        '</td><td>' +
        names.map(child).join(' · ') +
        '</td></tr>',
    )
    .join('')

  function route(button) {
    for (const b of $('operation').children) b.setAttribute('aria-pressed', b === button)
    $('route').innerHTML = routes[button.textContent]
      .map(
        ([label, path, desc], i) =>
          '<section><small>' +
          (path.includes('.cxx')
            ? 'ROOT C++'
            : path.includes('.cpp')
              ? 'iminuit · pybind11'
              : 'iminuit · Python') +
          '</small><h3><span>' +
          (i + 1) +
          '</span> <a data-src="' +
          path +
          '">' +
          label +
          '</a></h3><p>' +
          desc +
          '</p></section>',
      )
      .join('')
    for (const a of $('route').querySelectorAll('[data-src]')) {
      const path = a.dataset.src
      a.href = url(path.includes('.cxx') ? 'root' : 'iminuit', 'src/' + path)
    }
  }
  for (const button of $('operation').children) button.onclick = () => route(button)
  route($('operation').firstElementChild)
}

Promise.all(
  ['size.json', 'link.json'].map(async (name) => {
    const res = await fetch(name)
    if (!res.ok) throw new Error(name + ' · ' + res.status)
    return res.json()
  }),
)
  .then((args) => render(...args))
  .catch((e) => fatal($('layers'), e))

function revealProposal() {
  const proposal = document.getElementById(location.hash.slice(1))
  if (proposal?.matches('.priorities details')) proposal.open = true
}
window.addEventListener('hashchange', revealProposal)
revealProposal()
