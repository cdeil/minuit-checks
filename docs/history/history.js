const byId = (id) => document.getElementById(id);
const buttons = [...document.querySelectorAll('.projects button')];
const slider = byId('time');
const interval = byId('interval');
const author = byId('author');
const group = byId('group');
const months = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');
const colours = ['#12705d', '#a7491f', '#3c659b', '#81609a', '#8e7620', '#0a7f96', '#66746d'];
const ranges = ['#f3f6f3', '#d2e7db', '#97cbb3', '#539d82', '#246e59', '#12483c'];
const pretty = (n) => n.toLocaleString('en-US');
const date = (n) => String(n).replace(/(....)(..)(..)/, '$1-$2-$3');
const year = (row) => Math.floor(row[0] / 10000);
const touches = (row, i) => i < 0 || (row[2] & (1 << i)) !== 0;
const periodLabel = (index) =>
  interval.value === 'months' ? months[index] + ' ' + focusYear : String(firstYear + index);
const plural = (n, name) => pretty(n) + ' ' + name + (n === 1 ? '' : 's');
let projects, repo, firstYear, focusYear, bins, clock;

function node(tag, label, parent) {
  const el = document.createElement(tag);
  el.textContent = label;
  parent.append(el);
  return el;
}

function fortranProject({ url, files }) {
  // The initial 63 files all arrived on one day. Replay only the later revisions.
  const groups = Object.keys(files).filter((file) => files[file].length > 1);
  const authors = [];
  const commits = groups.flatMap((file, i) =>
    files[file].slice(1).map(([day, name, revision, line]) => {
      if (!authors.includes(name)) authors.push(name);
      return [Number(day.replaceAll('-', '')), authors.indexOf(name), 1 << i, revision, line];
    }),
  );
  commits.sort((a, b) => a[0] - b[0]);
  return { url, authors, commits, groups, date: date(commits.at(-1)[0]), cvs: true };
}

const unit = () => (repo.cvs ? 'revision' : 'commit');

function fortranLog({ url, files }) {
  const table = byId('fortran-log');
  const columns = [
    ...new Set(
      Object.values(files)
        .flat()
        .map(([day, name]) => day + ' ' + name),
    ),
  ].sort();
  const header = table.createTHead().insertRow();
  node('th', 'File', header);
  for (const [i, column] of columns.entries()) {
    const [day, name] = column.split(' ');
    const cell = node('th', day, header);
    node('br', '', cell);
    node('small', i === 0 ? name + ' · import' : name, cell);
  }
  const body = table.createTBody();
  for (const [file, log] of Object.entries(files)) {
    const row = body.insertRow();
    const label = node('th', file + '.F', row);
    label.scope = 'row';
    if (log.length === 1) label.className = 'import-only';
    for (const column of columns) {
      const cell = row.insertCell();
      for (const [day, name, revision, line] of log) {
        if (column !== day + ' ' + name) continue;
        const link = node('a', revision, cell);
        link.href = url + file + '.F#L' + line;
        link.title = file + '.F · ' + column + ' · ' + revision;
        link.setAttribute('aria-label', link.title);
      }
    }
  }
  const toggle = byId('unchanged');
  toggle.onchange = () => table.classList.toggle('all', toggle.checked);
  toggle.onchange();
}

function selected() {
  return bins[+slider.value];
}

function list() {
  const results = selected().filter(
    (row) => (author.value === '' || row[1] === +author.value) && touches(row, +group.value),
  );
  byId('matches').textContent = plural(results.length, unit());
  const body = byId('commits');
  body.replaceChildren();
  for (const [day, id, mask, sha, line] of results.reverse()) {
    const row = body.insertRow();
    const link = node('a', date(day).slice(5), row.insertCell());
    const file = repo.cvs ? repo.groups[Math.log2(mask)] + '.F' : '';
    link.href = repo.cvs
      ? repo.url + file + '#L' + line
      : 'https://github.com/' + repo.slug + '/commit/' + sha;
    link.title = [date(day), file, sha].filter(Boolean).join(' · ');
    link.setAttribute('aria-label', link.title);
    row.insertCell().textContent = repo.authors[id];
    row.insertCell().textContent = file
      ? file + ' · ' + sha
      : repo.groups.filter((_, i) => mask & (1 << i)).join(' · ') || 'No file changes';
  }
  if (!results.length) {
    const cell = body.insertRow().insertCell();
    cell.colSpan = 3;
    cell.textContent = 'No changes match this selection.';
  }
  body.closest('.ledger').scrollTop = 0;
}

function drawFlow(ranked) {
  const svg = byId('flow');
  svg.replaceChildren();
  function draw(tag, attrs, value) {
    const el = document.createElementNS(svg.namespaceURI, tag);
    for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
    if (value) el.textContent = value;
    svg.append(el);
    return el;
  }
  const people = ranked.slice(0, 7);
  if (ranked.length > 7)
    people[6] = ['+' + (ranked.length - 6) + ' other names', ranked.slice(6).flatMap((p) => p[1])];
  const targets = repo.groups.map((name, i) => [name, selected().filter((r) => touches(r, i)).length]);
  if (!people.length) {
    draw('text', { x: 320, y: 142, 'text-anchor': 'middle' }, 'No changes in this period');
    return;
  }
  const y = (i, n) => 142 + (i - (n - 1) / 2) * Math.min(42, 256 / n);
  for (const [i, [name, rows]] of people.entries()) {
    const start = y(i, people.length);
    const color = colours[i];
    for (const [j, [target]] of targets.entries()) {
      const n = rows.filter((r) => touches(r, j)).length;
      if (!n) continue;
      const end = y(j, targets.length);
      const d = 'M 236 ' + start + ' C 310 ' + start + ' 322 ' + end + ' 396 ' + end;
      const line = draw('path', {
        d,
        stroke: color,
        'stroke-width': Math.min(11, 1.6 * Math.sqrt(n)),
        fill: 'none',
        opacity: 0.66,
      });
      const hint = document.createElementNS(svg.namespaceURI, 'title');
      hint.textContent = name + ' → ' + target + ' · ' + plural(n, unit());
      line.append(hint);
      if (clock) draw('path', { d, stroke: color, class: 'pulse', pathLength: 100, fill: 'none' });
    }
    const label = draw('text', { x: 14, y: start + 5 }, name);
    if (label.getComputedTextLength() > 175) label.textContent = name.slice(0, 20) + '…';
    draw('text', { x: 218, y: start + 5, 'text-anchor': 'end', class: 'number' }, String(rows.length));
    draw('circle', { cx: 236, cy: start, r: 5, fill: color });
  }
  for (const [j, [name, n]] of targets.entries()) {
    const end = y(j, targets.length);
    draw('circle', { cx: 396, cy: end, r: n ? 4.5 : 2, fill: n ? '#1f4f43' : '#cbd6d0' });
    draw('text', { x: 411, y: end + 5, class: n ? '' : 'quiet' }, name);
    draw('text', { x: 626, y: end + 5, 'text-anchor': 'end', class: n ? 'number' : 'quiet' }, String(n));
  }
}

function showPeriod(index, filter = -1) {
  slider.value = index;
  const label = periodLabel(index);
  byId('period').textContent = label;
  slider.setAttribute('aria-valuetext', label);
  const names = new Map();
  for (const row of selected()) {
    const name = repo.authors[row[1]];
    if (!names.has(name)) names.set(name, []);
    names.get(name).push(row);
  }
  const ranked = [...names].sort((a, b) => b[1].length - a[1].length);
  byId('who').textContent = label + ' · ' + plural(names.size, 'author name');
  byId('howmany').textContent = plural(selected().length, unit());
  drawFlow(ranked);
  author.replaceChildren(new Option('All authors', ''));
  for (const [name, rows] of ranked) author.add(new Option(name + ' (' + rows.length + ')', rows[0][1]));
  group.value = filter;
  list();
  const heat = byId('heat');
  for (const row of heat.rows) {
    for (const cell of row.cells) cell.classList.toggle('now', cell.cellIndex === index + 1);
  }
  const column = heat.rows[0].cells[index + 1];
  const wrap = heat.parentElement;
  const left = column.offsetLeft - wrap.scrollLeft;
  if (left < heat.rows[0].cells[0].offsetWidth || left + column.offsetWidth > wrap.clientWidth)
    wrap.scrollLeft = column.offsetLeft - wrap.clientWidth / 2;
}

function buildMatrix() {
  const heat = byId('heat');
  heat.replaceChildren();
  const header = heat.createTHead().insertRow();
  node('th', interval.value === 'months' ? focusYear : 'Year', header);
  bins.forEach((_, i) => node('th', interval.value === 'months' ? months[i] : firstYear + i, header));
  node('th', 'Total', header);
  const body = heat.createTBody();
  for (const [j, name] of ['All ' + unit() + 's', ...repo.groups].entries()) {
    const row = body.insertRow();
    node('th', name, row).scope = 'row';
    let total = 0;
    for (const [i, rows] of bins.entries()) {
      const cell = row.insertCell();
      if (i < +slider.min) {
        cell.className = 'before';
        cell.title = 'Before the first ' + unit();
        continue;
      }
      const n = rows.filter((r) => touches(r, j - 1)).length;
      total += n;
      const shade = [0, 1, 3, 8, 20, 50].filter((v) => n >= v).length - 1;
      cell.style.backgroundColor = ranges[shade];
      if (!n) continue;
      const button = node('button', n, cell);
      button.style.color = shade >= 4 ? 'white' : 'var(--ink)';
      button.title = periodLabel(i) + ' · ' + name + ' · ' + plural(n, unit());
      button.setAttribute('aria-label', button.title);
      button.onclick = () => {
        pause();
        showPeriod(i, j - 1);
      };
    }
    node('th', pretty(total), row);
  }
}

function arrange(index) {
  pause();
  const monthly = interval.value === 'months';
  const start = repo.commits[0][0];
  const stop = Number(repo.date.slice(0, 4));
  slider.min = monthly && focusYear === firstYear ? (Math.floor(start / 100) % 100) - 1 : 0;
  slider.max = monthly ? (focusYear === stop ? +repo.date.slice(5, 7) - 1 : 11) : stop - firstYear;
  byId('play').disabled = slider.disabled = slider.min === slider.max;
  const included = repo.commits.filter((r) => byId('bots').checked || !repo.authors[r[1]].endsWith('[bot]'));
  const scope = byId('scope');
  scope.textContent =
    date(start) +
    ' – ' +
    repo.date +
    ' · ' +
    (included.length === repo.commits.length ? '' : pretty(included.length) + ' of ') +
    pretty(repo.commits.length) +
    ' ' +
    unit() +
    's · ';
  if (repo.cvs) node('a', 'CVS after import', scope).href = '#cvs';
  else node('a', repo.sha.slice(0, 7), scope).href = 'https://github.com/' + repo.slug + '/tree/' + repo.sha;
  bins = Array.from({ length: +slider.max + 1 }, () => []);
  for (const row of included) {
    if (monthly && year(row) !== focusYear) continue;
    bins[monthly ? (Math.floor(row[0] / 100) % 100) - 1 : year(row) - firstYear].push(row);
  }
  buildMatrix();
  showPeriod(Math.max(+slider.min, Math.min(+slider.max, index ?? +slider.max)));
}

function selectRepo(i) {
  repo = projects[i];
  byId('bots').disabled = Boolean(repo.cvs);
  buttons.forEach((b, j) => b.setAttribute('aria-pressed', j === i));
  firstYear = year(repo.commits[0]);
  focusYear = Number(repo.date.slice(0, 4));
  interval.value = firstYear === focusYear ? 'months' : 'years';

  group.replaceChildren(new Option('All files', -1));
  repo.groups.forEach((g, j) => group.add(new Option(g, j)));
  arrange();
}

function pause() {
  clearInterval(clock);
  clock = null;
  byId('play').textContent = 'Play';
  byId('flow')
    .querySelectorAll('.pulse')
    .forEach((el) => el.remove());
}

byId('play').onclick = () => {
  if (clock) return pause();
  const step = () => {
    const i = +slider.value;
    showPeriod(i === +slider.max ? +slider.min : i + 1);
    if (+slider.value === +slider.max) pause();
  };
  clock = setInterval(step, 1550);
  byId('play').textContent = 'Pause';
  step();
};
slider.oninput = () => {
  pause();
  showPeriod(+slider.value);
};
interval.onchange = () => {
  if (interval.value === 'months') {
    focusYear = firstYear + Number(slider.value);
    arrange();
  } else arrange(focusYear - firstYear);
};
byId('bots').onchange = () => arrange(+slider.value);
author.onchange = group.onchange = () => {
  pause();
  list();
};
buttons.forEach((b, i) => (b.onclick = () => selectRepo(i)));
byId('limits').onchange = (e) => {
  for (const row of document.querySelectorAll('#events tbody tr:not(.limit)')) row.hidden = e.target.checked;
};
for (const [i, label] of ['0', '1–2', '3–7', '8–19', '20–49', '50+'].entries()) {
  const chip = node('span', label, byId('legend'));
  chip.style.backgroundColor = ranges[i];
  chip.style.color = i >= 4 ? 'white' : 'var(--ink)';
}

try {
  const response = await fetch('activity.json');
  if (!response.ok) throw new Error(response.statusText);
  const data = await response.json();
  projects = [...data.projects, fortranProject(data.fortran)];
  fortranLog(data.fortran);
  byId('replay').hidden = false;
  selectRepo(0);
  byId('status').hidden = true;
} catch (error) {
  byId('replay').hidden = true;
  byId('status').textContent = 'Could not load the Git history. Check the connection and reload.';
  console.error(error);
}
