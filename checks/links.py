"""Check the links inside the repository: relative ones, and ones to its own main branch and website.

    python3 checks/links.py
"""

import re
import subprocess
import sys
from pathlib import Path

top = Path(__file__).resolve().parent.parent
files = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=top, capture_output=True, text=True, check=True)
tracked = [top / f for f in files.stdout.split("\n") if f and (top / f).is_file()]
own = re.compile(r"https://github\.com/cdeil/minuit-checks/(?:blob|tree)/main/?([^\s\"'`)>\]]*)")
site = re.compile(r"https://christophdeil\.com/minuit-checks/([^\s\"'`)>\]]*)")


def anchors(path):
    text = path.read_text()
    found = set(re.findall(r'\bid="([^"]+)"', text))
    if path.suffix == ".md":
        text = re.sub(r"```.*?```", "", text, flags=re.S | re.M)
        for title in re.findall(r"^#+ (.*)$", text, re.M):
            title = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", title).lower()
            found.add(re.sub(r"[^\w\- ]", "", title.replace("`", "")).strip().replace(" ", "-"))
    return found


bad = 0
for path in tracked:
    if path.suffix not in {".md", ".html", ".json"} or "licenses" in path.parts:
        continue
    text = path.read_text()
    links = [(top, m) for m in own.findall(text)] + [(top / "docs", m) for m in site.findall(text)]
    if path.suffix == ".md":
        text = re.sub(r"^```.*?^```|`[^`\n]*`", "", text, flags=re.S | re.M)
        links += [(path.parent, m) for m in re.findall(r"\]\(<?([^)\s>]+)>?\)", text)]
    if path.suffix == ".html":
        links += [(path.parent, m) for m in re.findall(r'(?:href|src)="([^"]*)"', text)]
    for base, link in links:
        if re.match(r"(https?|mailto|data):", link):
            continue
        link, _, anchor = link.rstrip(".,;").partition("#")
        target = (base / link.partition("?")[0]).resolve() if link else (path if base == path.parent else base)
        if target.is_dir():
            page = next((target / n for n in ("index.html", "README.md") if (target / n).is_file()), None)
            target = page or target
        if not target.exists():
            problem = "missing"
        elif anchor and target.suffix in {".md", ".html"} and anchor not in anchors(target):
            problem = f"no anchor #{anchor}"
        else:
            continue
        print(f"{path.relative_to(top)}: {link or path.name} {problem}")
        bad += 1
sys.exit(f"{bad} broken links" if bad else 0)
