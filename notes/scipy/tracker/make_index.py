"""Makes the tables of this folder. Usage: python make_index.py DATA_FOLDER > index.md

DATA_FOLDER has meta.json (number, title, is_pr, created, updated, labels, comments, draft, area), prstate.json (CI, conflicts)
and verdicts/*.jsonl (one line per item, written by hand after reading and running)."""
import collections, glob, json, pathlib, sys
from areas import area

D = pathlib.Path(sys.argv[1]); HERE = pathlib.Path(__file__).parent; URL = 'https://github.com/scipy/scipy'
meta = {x['number']: x for x in json.load(open(D / 'meta.json'))}; state = json.load(open(D / 'prstate.json'))
load = lambda pr: {r['n']: r for f in sorted(glob.glob(str(D / 'verdicts/*.jsonl'))) if f.endswith('-pr.jsonl') == pr for r in map(json.loads, filter(str.strip, open(f)))}
I, P = load(False), {n: r for n, r in load(True).items() if n in meta}
link = lambda n: f"[{n}]({URL}/{'pull' if meta.get(n, {}).get('is_pr', True) else 'issues'}/{n})"
esc = lambda s: str(s or '').replace('|', '\\|').replace('\n', ' ').strip()
many = lambda ns: ', '.join(map(link, ns))
age = lambda x: 2027 - int(x['created'][:4]) if x['created'] < '2026' else 0

def table(head, rows): return '\n'.join(['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)] + ['| ' + ' | '.join(map(esc, r)) + ' |' for r in rows]) + '\n'

areas = sorted({area(x) for x in meta.values()})
by = collections.defaultdict(lambda: [0, 0, 0, 0])
for x in meta.values():
    b = by[area(x)]; b[x['is_pr']] += 1; b[2] += 'defect' in x['labels'] and not x['is_pr']; b[3] += x['created'] < '2022' and not x['is_pr']
classes = collections.Counter(r['class'] for r in I.values())
years = collections.Counter((x['created'][:4], x['is_pr']) for x in meta.values())

summary = table(['Area', 'Issues', 'with label defect', 'older than 5 years', 'Pull requests'], [[a, by[a][0], by[a][2], by[a][3], by[a][1]] for a in areas] + [['**all**'] + [sum(b[i] for b in by.values()) for i in (0, 2, 3, 1)]])
summary += '\n' + table(['Opened in', 'Issues', 'Pull requests'], [[y, years[y, False], years[y, True]] for y in sorted({k[0] for k in years})])
cls = table(['Class', 'Issues', 'with label defect'], [[c, k, sum(r['class'] == c and 'defect' in meta[n]['labels'] for n, r in I.items())] for c, k in classes.most_common()])
index = ''.join(f'\n### {a}\n\n' + table(['Number', 'Kind', 'Opened', 'Last activity', 'Comments', 'Labels', 'About', 'Class'],
    [[link(n), 'pull request' if x['is_pr'] else 'issue', x['created'], x['updated'], x['comments'], ', '.join(l for l in x['labels'] if l != 'scipy.optimize'),
      (P if x['is_pr'] else I)[n]['about'], '' if x['is_pr'] else I[n]['class']] for n, x in sorted(meta.items(), reverse=True) if area(x) == a]) for a in areas)
issues = ''.join(f'\n### {a}\n\n' + table(['Issue', 'Class', 'Run on', 'Result today', 'Cause or fix', 'Open pull request', 'Note'],
    [[link(n), r['class'], r['ran'], r['result'], ' '.join(filter(None, (r['cause'], r['fix'] and 'Fixed by: ' + r['fix']))), many(r['prs']), r['note']]
     for n, r in sorted(I.items(), reverse=True) if area(meta[n]) == a]) for a in areas if any(area(meta[n]) == a for n in I))
prs = ''.join(f'\n### {a}\n\n' + table(['Pull request', 'About', 'State', 'CI', 'Conflicts', 'Last activity', 'Review by a member', 'Fixes', 'AI use stated', 'Checked', 'Note'],
    [[link(n), r['about'], 'draft' if meta[n]['draft'] else 'ready', state[str(n)]['ci'], state[str(n)]['conflicts'], meta[n]['updated'],
      r['maintainer_review'], many(r['fixes']), r['ai'], r['checked'], ' '.join(filter(None, (r['superseded'] and 'Superseded by: ' + r['superseded'] + '.', r['note'])))]
     for n, r in sorted(P.items(), reverse=True) if area(meta[n]) == a]) for a in areas if any(area(meta[n]) == a for n in P))
(HERE / 'index.md').write_text('# Index of all open items\n' + index)
(HERE / 'issues.md').write_text('# Triage of the open issues\n' + issues)
(HERE / 'pull-requests.md').write_text('# Open pull requests\n' + prs)
local = [a for a in areas if a not in ('global', 'linprog/milp', 'root finding', 'isotonic_regression', 'package-wide')]
(HERE / 'known.md').write_text('# Known open items: minimize and least squares\n\nOne line per item. Class in brackets. See `issues.md` and `pull-requests.md` for details.\n' + ''.join(
    f'\n## {a}\n\n' + '\n'.join(f"- {link(n)} ({'pull request' if x['is_pr'] else I[n]['class']}): {(P if x['is_pr'] else I)[n]['about']}" for n, x in sorted(meta.items(), reverse=True) if area(x) == a) + '\n' for a in local))
print(summary + '\n' + cls)
