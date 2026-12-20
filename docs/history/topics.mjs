const $ = (id) => document.getElementById(id)
function render({ asOf, repos, totals, topics }) {
  const count = topics.reduce((sum, t) => sum + t.issues.length, 0)
  $('report-count').textContent = count + ' selected issues · ' + asOf
  $('report-scope').textContent =
    'Selected by topic from ' +
    totals[0] +
    ' iminuit issues and ' +
    totals[1] +
    ' ROOT issues matching “Minuit2”. Requests, questions and reports are mixed. A closed issue can be answered by documentation. Counts measure this selection only.'
  const years = topics.flatMap((t) => t.issues.map((r) => Number(r[0].slice(0, 4))))
  const periods = Array.from(
    { length: Math.max(...years) - Math.min(...years) + 1 },
    (_, i) => Math.min(...years) + i,
  )
  const head = $('years').createTHead().insertRow()
  for (const label of ['Topic', ...periods, 'Total']) {
    const th = document.createElement('th')
    th.textContent = label
    head.append(th)
  }
  const body = $('years').createTBody()
  function show(t) {
    for (const button of body.querySelectorAll('button'))
      button.setAttribute('aria-pressed', button.textContent === t.name)
    $('report-title').textContent = t.name
    $('report-note').textContent = t.note
    const list = $('threads')
    list.replaceChildren()
    for (const [date, repo, n, title] of t.issues.slice().reverse()) {
      const row = list.insertRow()
      row.insertCell().textContent = date
      const a = document.createElement('a')
      a.href = 'https://github.com/' + repos[repo] + '/issues/' + n
      a.textContent = (repo ? 'ROOT' : 'iminuit') + ' #' + n
      row.insertCell().append(a)
      row.insertCell().textContent = title
    }
    $('thread-scroll').scrollTop = 0
  }
  for (const t of topics) {
    const row = body.insertRow()
    const label = document.createElement('th')
    const button = document.createElement('button')
    button.className = 'cell'
    button.textContent = t.name
    button.onclick = () => show(t)
    label.append(button)
    row.append(label)
    for (const year of periods) {
      const n = t.issues.filter(([date]) => date.startsWith(String(year))).length
      const td = row.insertCell()
      if (n) {
        td.textContent = n
        td.style.background = ['', '#ddf1e8', '#a6d9c0', '#6fb596', '#22634e'][Math.min(4, n)]
        if (n >= 4) td.style.color = '#fff'
      }
    }
    row.insertCell().textContent = t.issues.length
  }
  show(topics[0])
}
fetch('reports.json')
  .then((r) => r.json())
  .then(render)
  .catch(() => {
    $('report-count').textContent = 'Could not load reports.json. See the linked data.'
  })
