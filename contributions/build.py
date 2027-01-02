"""Write the contribution log and the tables of the website from their data files.

    python3 contributions/build.py            write the pages
    python3 contributions/build.py --check    fail if a page is out of date
    python3 contributions/build.py --github   compare the states with GitHub (needs gh)

contributions/log.json                -> contributions/README.md, docs/issues/index.html
docs/implementations/codes.json       -> docs/implementations/index.html
"""

import json
import subprocess
import sys
from html import escape
from pathlib import Path

top = Path(__file__).resolve().parent.parent
log = json.loads((top / "contributions/log.json").read_text())
blob = "https://github.com/cdeil/minuit-checks/blob/main/"
names = {
    "root-project/root": "ROOT",
    "scikit-hep/iminuit": "iminuit",
    "machine-made/minuit2-rs": "minuit2-rs",
    "gammapy/gammapy": "Gammapy",
    "scipy/scipy": "SciPy",
    "fitbenchmarking/fitbenchmarking": "FitBenchmarking",
}
states = [
    ("decision", "Waiting for a decision", "A person has to decide before this can go on."),
    ("open", "Open pull requests", "Filed upstream, waiting for review."),
    ("prepared", "Prepared", "Tested here and not filed yet."),
    ("merged", "Fixed and merged", "Newest first in each project."),
    ("declined", "Not pursued, replaced or on hold", "Dropped or waiting, for the reason given."),
]
# The website starts with what is fixed or in review.
site_order = ["open", "merged", "prepared", "decision", "declined"]


def entries(state, kind=None):
    rows = [e for e in log["entries"] if e["state"] == state and kind in (None, e["kind"])]
    order = list(names)
    return sorted(
        rows,
        key=lambda e: (e["rank"], order.index(e["repo"]), -int(e["id"][1:]) if state in ("merged", "open") else 0),
    )


def upstream(e):
    number = e.get("pr") or e.get("issue")
    if number:
        kind = "pull" if "pr" in e else "issues"
        return f"#{number}", f"https://github.com/{e['repo']}/{kind}/{number}"
    return None


def cell(s):
    return s.replace("|", "\\|")


def markdown():
    out = [
        "# Contribution log",
        "",
        "<!-- Written by build.py from log.json. Do not edit. -->",
        "",
        "Every change to ROOT Minuit2, iminuit and related projects that came out of this work, with one row each. "
        "The [Issues page](https://christophdeil.com/minuit-checks/issues/) shows the same list.",
        "",
        "The ID never changes. **R** is ROOT, **I** iminuit, **S** minuit2-rs, **G** Gammapy, **P** SciPy. "
        "Once a pull request is filed, it holds the patch, and the row here links to it.",
        "",
        "| State | " + " | ".join(names.values()) + " |",
        "|---|" + "---:|" * len(names),
    ]
    for state, title, _ in states:
        counts = [sum(e["repo"] == r for e in entries(state)) or "" for r in names]
        out.append(f"| [{title}](#{title.lower().replace(',', '').replace(' ', '-')}) | " + " | ".join(map(str, counts)) + " |")
    out += [
        "",
        "Details of the prepared changes: [ROOT](root-queue.md), [iminuit](iminuit-prepared.md). "
        "To change a row, edit [log.json](log.json) and run `python3 contributions/build.py`.",
    ]
    for state, title, about in states:
        out += ["", f"## {title}", "", about]
        for kind, heading in (("fix", None), ("maintenance", "Maintenance: tests, documentation, types and tools")):
            rows = entries(state, kind)
            if not rows:
                continue
            if heading and state == "merged":
                out += ["", f"<details><summary>{heading} ({len(rows)})</summary>"]
            out += ["", "| ID | Project | What goes wrong for a user, or what changes | Link |", "|---|---|---|---|"]
            for e in rows:
                links = []
                if up := upstream(e):
                    links.append(f"[{up[0]}]({up[1]})")
                elif "branch" in e:
                    links.append(f"`{e['branch']}`")
                for ev in e.get("evidence", []):
                    to = ev["to"]
                    if not to.startswith("http"):
                        to = to.removeprefix("contributions/") if to.startswith("contributions/") else "../" + to
                    links.append(f"[{ev['text']}]({to})")
                what = e["what"] + (f" **{e['need']}**" if "need" in e else "")
                out.append(f"| {e['id']} | {names[e['repo']]} | {cell(what)} | {' · '.join(links)} |")
            if heading and state == "merged":
                out += ["", "</details>"]
    return "\n".join(out) + "\n"


def site_link(to):
    if to.startswith("http"):
        return to
    if to.startswith("docs/"):
        return "../" + to.removeprefix("docs/").replace("index.html", "")
    return blob + to


def issues():
    title = {s: (t, a) for s, t, a in states}
    out = []
    for state in site_order:
        name, about = title[state]
        rows, minor = entries(state, "fix"), entries(state, "maintenance")
        out += [
            f'<div class="heading" id="{state}">',
            f'  <h2><a class="permalink" href="#{state}">{name}</a></h2>',
            f"  <span>{len(rows) + len(minor)} · {about}</span>",
            "</div>",
        ]
        for group, summary, first in (
            ([e for e in rows if e["rank"] < 3 and (state != "merged" or e["rank"] == 1)], None, True),
            ([e for e in rows if not (e["rank"] < 3 and (state != "merged" or e["rank"] == 1))], "Smaller ones", False),
            (minor, "Tests, documentation, types and tools", False),
        ):
            if not group:
                continue
            if summary:
                out.append(f"<details><summary>{summary} · {len(group)}</summary>")
            out.append('<ul class="log">')
            for e in group:
                links = []
                if up := upstream(e):
                    links.append(f'<a href="{up[1]}">{names[e["repo"]]} {up[0]}</a>')
                links += [f'<a href="{site_link(v["to"])}">{escape(v["text"])}</a>' for v in e.get("evidence", [])]
                need = f' <em>{escape(e["need"])}</em>' if "need" in e else ""
                project = "" if up else f'<b>{names[e["repo"]]}</b> · '
                out.append(
                    f'  <li id="{e["id"]}"><p>{escape(e["what"])}{need}</p>'
                    f'<span>{project}{" · ".join(links)} <small>{e["id"]}</small></span></li>'
                )
            out.append("</ul>")
            if summary:
                out.append("</details>")
    return out


words = {"yes": "yes", "partial": "partly", "via": "via", "no": "–", "unchecked": "not checked"}


def matrix(features, codes, more=""):
    out = [f'<div class="scroll matrix{more}">', "<table>", "<thead><tr><th>Part</th>"]
    out += [f'<th><a href="#{c["id"]}">{escape(c["name"])}</a><small>{escape(c["language"])}</small></th>' for c in codes]
    out += ["</tr></thead>", "<tbody>"]
    for f in features:
        out.append(f'<tr><th>{escape(f["label"])}</th>')
        for c in codes:
            v = c["cells"][f["id"]]
            text = v.get("word") or words[v["v"]]
            if v.get("src"):
                text = f'<a href="{c["repo_blob"]}{escape(v["src"])}">{text}</a>'
            note = f'<small>{escape(v["note"])}</small>' if v["note"] else ""
            hint = f' title="{escape(v["note"])}"' if v["note"] else ""
            out.append(f'<td class="{v["v"]}"{hint}>{text}{note}</td>')
        out.append("</tr>")
    return out + ["</tbody>", "</table>", "</div>"]


def implementations():
    data = json.loads((top / "docs/implementations/codes.json").read_text())
    codes = data["codes"]
    out = ['<label class="switch"><input type="checkbox" id="notes" /> Show the notes in each cell</label>']
    out += matrix(data["features"], codes)
    out += ["<details>", "<summary>What do the rows mean?</summary>", '<dl class="terms">']
    out += [f'<dt>{escape(f["label"])}</dt><dd>{escape(f["about"])}</dd>' for f in data["features"]]
    out += ["</dl>", "</details>"]
    kinds = {
        "original": "The original",
        "rewrite": "Rewrite",
        "port": "Independent port",
        "wrapper": "Wrapper",
        "related": "Fitting package",
    }

    def card(c):
        links = " · ".join(f'<a href="{site_link(v["path"])}">{escape(v["text"])}</a>' for v in c["links"])
        return [
            f'<section class="code" id="{c["id"]}">',
            f'  <h3><a href="{c["url"]}">{escape(c["name"])}</a></h3>',
            f'  <p class="note">{kinds[c["kind"]]} · {escape(c["language"])} · {escape(c["licence"])} · read at {escape(c["read_at"])}</p>',
            f'  <p>{escape(c["what"])} {escape(c["complete"])}</p>',
            f'  <p><b>Worth learning from.</b> {escape(c["good"])}</p>',
            f'  <p><b>Checked here.</b> {escape(c["checked"])} {links}</p>',
            "</section>",
        ]

    others = ['<div class="scroll">', "<table>", "<tbody>"]
    others += [
        f'<tr><th><a href="{escape(o["url"])}">{escape(o["name"])}</a></th><td>{escape(o["language"])}</td><td>{escape(o["what"])}</td></tr>'
        for o in data["others"]
    ]
    others += ["</tbody>", "</table>", "</div>"]
    extra = []
    for t in data["tables"]:
        extra += [
            f'<div class="heading" id="{t["id"]}">',
            f'  <h2>{escape(t["title"])}</h2>',
            f'  <span>{escape(t["about"])}</span>',
            f'  <a class="last" href="{site_link(t["link"]["path"])}">{escape(t["link"]["text"])} ↗</a>',
            "</div>",
            '<div class="scroll">',
            '<table class="wide compare">',
            "<thead><tr>" + "".join(f"<th>{escape(c)}</th>" for c in t["columns"]) + "</tr></thead>",
            "<tbody>",
        ]
        extra += [f"<tr><th>{escape(r[0])}</th>" + "".join(f"<td>{escape(c)}</td>" for c in r[1:]) + "</tr>" for r in t["rows"]]
        extra += ["</tbody>", "</table>", "</div>"]
    return {"table": out, "tables": extra, "codes": sum(map(card, codes), []), "related": matrix(data["features"], data["related"], " open") + sum(map(card, data["related"]), []), "others": others}


def insert(page, parts):
    html = (top / page).read_text()
    for name, lines in parts.items():
        begin, end = f"<!-- begin {name} -->", f"<!-- end {name} -->"
        head, rest = html.split(begin)
        html = head + begin + "\n" + "\n".join(lines) + "\n" + end + rest.split(end)[1]
    return html


def github():
    wrong = 0
    for repo in names:
        got = subprocess.run(
            ["gh", "pr", "list", "--repo", repo, "--state", "all", "--author", "cdeil", "--limit", "300", "--json", "number,state"],
            check=True, capture_output=True, text=True,
        )  # fmt: skip
        real = {p["number"]: p["state"].lower().replace("closed", "declined") for p in json.loads(got.stdout)}
        for e in log["entries"]:
            if e["repo"] == repo and e.get("pr") in real and real[e["pr"]] != e["state"]:
                print(f"{e['id']} {repo}#{e['pr']}: {e['state']} here, {real[e['pr']]} on GitHub")
                wrong += 1
    return wrong


if "--github" in sys.argv:
    sys.exit(bool(github()))
pages = {
    "contributions/README.md": markdown(),
    "docs/issues/index.html": insert("docs/issues/index.html", {"log": issues()}),
    "docs/implementations/index.html": insert("docs/implementations/index.html", implementations()),
}
assert len({e["id"] for e in log["entries"]}) == len(log["entries"])
stale = [p for p, text in pages.items() if (top / p).read_text() != text] if "--check" in sys.argv else []
if stale:
    sys.exit(f"Out of date: {', '.join(stale)}")
if "--check" not in sys.argv:
    for p, text in pages.items():
        (top / p).write_text(text)
