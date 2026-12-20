"""Rebuild docs/history/activity.json with Python 3.10+ and Git."""

import argparse
import io
import json
import os
import re
import subprocess
import tarfile
import tempfile
from pathlib import Path

OUTPUT = Path(__file__).resolve().parents[2] / "docs/history/activity.json"
DATA = Path(os.environ.get("MINUIT_CHECKS_DATA", Path.home() / "data/minuit-checks"))
CERNLIB = "ef83476ab09eed4972aff95685fcb27c24e6a18c"
FORTRAN = "2006/src/packlib/minuit/code"
PINS = {
    "root-project/root": "b20684f4eb9675ce53cd568907f5441e289fed15",
    "scikit-hep/iminuit": "382dc9c54cd93ac9aa3e250bfe1020241637b0a4",
    "machine-made/minuit2-rs": "bf6f3680fa36c62ff5e6a6198c731d9e69324828",
}
ENGINE = [
    "Transforms",
    "MIGRAD & search",
    "Gradients",
    "HESSE & covariance",
    "MINOS & contours",
    "SIMPLEX & scan",
    "Other engine",
]
WRAPPER = ["Python API", "Cost functions", "C++ & Cython", "Bundled dependencies"]
SUPPORT = ["Tests & examples", "Docs", "Build & other"]


def component(repo, path):
    if repo == "root":
        path = path.removeprefix("math/minuit2/").removeprefix("minuit2/")
    if path.startswith(("Minuit/", "extern/")) and repo == "iminuit":
        return WRAPPER[3]
    path = path.lower()
    parts = path.split("/")
    if any(
        p in {"test", "tests", "examples", "fuzz", "verification", "reports"}
        for p in parts
    ):
        return SUPPORT[0]
    if parts[0] in {"doc", "docs"} or path.endswith((".md", ".rst", ".ipynb")):
        return SUPPORT[1]
    if parts[0] not in {"src", "inc", "iminuit"}:
        return SUPPORT[2]
    if repo == "iminuit":
        if path.endswith((".cpp", ".h", ".hpp", ".pyx", ".pxd", ".pxi")):
            return WRAPPER[2]
        return WRAPPER[1] if parts[-1] == "cost.py" else WRAPPER[0]
    for index, terms in enumerate(
        (
            ("transform",),
            ("migrad", "variablemetric", "linesearch", "davidon", "parabola"),
            ("gradient", "numericalderivator"),
            (
                "hesse",
                "hessian",
                "covariance",
                "posdef",
                "globalcorrelation",
                "global_cc",
            ),
            ("minos", "contour", "cross"),
            ("simplex", "scan"),
        )
    ):
        if any(term in path for term in terms):
            return ENGINE[index]
    return ENGINE[-1]


def fortran(cache):
    cwd = cache / "cernlib"
    cwd.mkdir()

    def git(*args):
        return subprocess.check_output(["git", "-C", str(cwd), *args])

    git("init", "--quiet", "--bare")
    url = "https://github.com/apc-llc/cernlib"
    git("remote", "add", "origin", url + ".git")
    git(
        "fetch",
        "--quiet",
        "--depth=1",
        "--no-tags",
        "--filter=blob:none",
        "origin",
        CERNLIB,
    )
    data = git("archive", "--format=tar", CERNLIB, FORTRAN + "/*.F")
    files = {}
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        for member in archive:
            if not member.isfile():
                continue
            log = []
            for line, text in enumerate(
                archive.extractfile(member).read().decode("latin1").splitlines(), 1
            ):
                match = re.match(r"^\* Revision (\S+) +([\d/]+) +[\d:]+ +(\S+)", text)
                if match:
                    version, date, name = match.groups()
                    log.append([date.replace("/", "-"), name, version, line])
            files[Path(member.name).stem] = sorted(log)
    assert len(files) == 63
    assert all(
        entries[0][:3] == ["1996-03-07", "mclareni", "1.1.1.1"]
        for entries in files.values()
    )
    print(
        "CERNLIB",
        len(files),
        "files,",
        sum(len(v) - 1 for v in files.values()),
        "post-import revisions",
    )
    return {"url": f"{url}/blob/{CERNLIB}/{FORTRAN}/", "files": files}


def extract(cache, slug, sha):
    repo = slug.split("/")[1]
    cwd = cache / repo

    def git(*args):
        return subprocess.check_output(["git", "-C", str(cwd), *args], text=True)

    cwd.mkdir()
    git("init", "--quiet", "--bare")
    git(
        "fetch",
        "--quiet",
        "--no-tags",
        "--filter=blob:none",
        f"https://github.com/{slug}.git",
        sha,
    )
    paths = ["minuit2/", "math/minuit2/"] if repo == "root" else []
    history = git(
        "log",
        "--full-history",
        "--no-merges",
        "--no-renames",
        "--name-only",
        "--format=%x1e%H%x09%cs%x09%an",
        sha,
        "--",
        *paths,
    )
    groups = (WRAPPER if repo == "iminuit" else ENGINE) + SUPPORT
    authors = []
    rows = []
    for entry in history.split("\x1e")[1:]:
        header, *files = entry.strip().split("\n")
        oid, date, name = header.split("\t")
        if name not in authors:
            authors.append(name)
        mask = 0
        for path in filter(None, files):
            mask |= 1 << groups.index(component(repo, path))
        rows.append([int(date.replace("-", "")), authors.index(name), mask, oid[:12]])
    rows.sort()
    assert len({row[3] for row in rows}) == len(rows)
    print(
        slug,
        rows[0][0],
        rows[-1][0],
        len(rows),
        "commits,",
        len(authors),
        "author names",
    )
    return {
        "slug": slug,
        "sha": sha,
        "date": git("show", "-s", "--format=%cs", sha).strip(),
        "groups": groups,
        "authors": authors,
        "commits": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="compare without overwriting"
    )
    args = parser.parse_args()
    scratch = DATA / "tasks/history"
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as tmp:
        records = {
            "fortran": fortran(Path(tmp)),
            "projects": [extract(Path(tmp), slug, sha) for slug, sha in PINS.items()],
        }
    data = json.dumps(records, ensure_ascii=False, separators=(",", ":")) + "\n"
    if args.check:
        if OUTPUT.read_text() != data:
            raise SystemExit(f"Regenerate {OUTPUT}")
    else:
        OUTPUT.write_text(data)


if __name__ == "__main__":
    main()
