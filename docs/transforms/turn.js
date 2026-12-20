const get = (id) => document.getElementById(id)
const raw = await fetch('./turn.json').then((r) => r.json())
const runs = [raw[0][0], raw[0][1], raw[1][1]]
const buttons = [...get('cases').children]
const frame = get('frame')
let choice = 1
let timer

function graph(internal, points) {
  const offset = choice ? 800 : 0
  const getX = (row) => row[internal ? 0 : 1]
  const lo = internal ? -1.1 : -3
  const hi = internal ? 3.8 : 3
  const X = (t) => 55 + (382 * (t - lo)) / (hi - lo)
  const Y = (f) => 184 - (f + offset) * 0.156
  const curve = (t) => 50 * ((internal ? 3 * Math.sin(t) : t) - 1.5) ** 2 - offset
  const base = -offset
  const text = (x, y, label, align = 'middle', colour = '#38554d') =>
    `<text x="${x}" y="${y}" text-anchor="${align}" style="fill:${colour}">${label}</text>`
  let svg = text(20, 19, 'F') + text(455, 194, internal ? 'u' : 'x')
  for (const tick of [0, 250, 500, 750, 1000]) {
    const y = Y(tick + base)
    svg += `<path class="grid" d="M55 ${y}H437"/>` + text(49, y + 4, tick + base, 'end')
  }
  for (const tick of internal ? [-1, 0, Math.PI / 2, Math.PI, 3.8] : [-3, -1.5, 0, 1.5, 3]) {
    const label = tick === Math.PI / 2 ? 'π/2' : tick === Math.PI ? 'π' : tick
    svg += `<path class="grid" d="M${X(tick)} 22V189"/>` + text(X(tick), 206, label)
  }
  const line = Array.from({ length: 450 }, (_, i) => {
    const t = lo + ((hi - lo) * i) / 449
    return X(t).toFixed(2) + ',' + Y(curve(t)).toFixed(2)
  })
  svg += `<polyline points="${line.join(' ')}" fill="none" stroke="#12584a" stroke-width="2.6"/>`
  for (const t of internal ? [Math.PI / 6, (5 * Math.PI) / 6] : [1.5]) {
    const x = X(t)
    svg += `<path d="M${x} 131V184" stroke="#12584a" stroke-dasharray="3,3"/><circle cx="${x}" cy="184" r="4" fill="white" stroke="#12584a" stroke-width="2"/>`
    svg += text(x, 125, internal ? 'min' : 'min at 1.5', 'middle', '#12584a')
  }
  const peak = X(internal ? Math.PI / 2 : 3)
  svg += `<path d="M${peak} 104V166" stroke="#a33f14" stroke-dasharray="4,3"/>`
  svg += text(peak, 97, internal ? 'turn at x = 3' : 'x = 3', internal ? 'middle' : 'end', '#a33f14')
  for (const row of points.slice(0, -1)) {
    svg += `<circle cx="${X(getX(row))}" cy="${Y(row[2])}" r="3" fill="#627b73" opacity=".45"/>`
  }
  const current = points.at(-1)
  svg += `<circle cx="${X(getX(current))}" cy="${Y(current[2])}" r="6.5" fill="#c95316" stroke="white" stroke-width="2"/>`
  get(internal ? 'internal' : 'physical').innerHTML = svg
}
function explain(n) {
  if (choice === 0) return 'No offset. The search approaches 1.5 without reaching the turn.'
  if (n < 17) return 'The first calls measure the slope and try progressively longer steps.'
  if (n === 17) return 'A large trial crosses the turn. MIGRAD tries a shorter step next.'
  if (n <= 22) return 'The angle lands close to π/2. Moving u either way lowers the cost.'
  if (choice === 1) return 'The fit stops near x = 3. The next probes estimate the error there.'
  if (n <= 25) return 'The extra trial at x = 2.994 finds a lower cost. The search continues.'
  return 'Past the turn, increasing u moves x left towards 1.5.'
}
function show() {
  const n = Number(frame.value)
  const run = runs[choice]
  const points = run.points.slice(0, n)
  const [u, x, f] = points.at(-1)
  get('call').textContent = 'Call ' + n + ' / ' + run.points.length
  get('values').textContent = `u=${u.toFixed(5)} · x=${x.toFixed(5)} · F=${f.toFixed(4)}`
  get('why').textContent = explain(n)
  graph(false, points)
  graph(true, points)
}
function stop() {
  clearInterval(timer)
  timer = undefined
  get('play').textContent = 'Replay'
}
function select(i, n) {
  stop()
  choice = i
  buttons.forEach((b, j) => b.setAttribute('aria-pressed', j === i))
  const run = runs[i]
  frame.max = run.points.length
  frame.value = n
  get('answer').textContent = 'Fit ' + run.x.toFixed(5) + ' ± ' + run.error.toFixed(5)
  get('answer').className = 'last ' + (i === 1 ? 'bad' : 'pass')
  show()
}
buttons.forEach((b, i) => (b.onclick = () => select(i, [22, 18, 23][i])))
get('jump').onclick = () => select(2, 23)
frame.oninput = () => {
  stop()
  show()
}
get('play').onclick = () => {
  if (timer) return stop()
  frame.value = 1
  show()
  get('play').textContent = 'Pause'
  timer = setInterval(() => {
    frame.stepUp()
    show()
    if (frame.value === frame.max) stop()
  }, 215)
}
select(1, 18)
