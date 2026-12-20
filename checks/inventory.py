"""Rebuild docs/inventory.json with python3 checks/inventory.py.

Requires Python 3.10+ and Git with clone --revision for missing repositories.
Uses commits in ~/code/oss when available. Otherwise it fetches a temporary
partial clone and reads only the selected directories. No project build runs.
"""

import io
import json
import os
import subprocess
import tarfile
import tempfile
from pathlib import Path

PINS = {
    "fortran": (
        "apc-llc/cernlib",
        "ef83476ab09eed4972aff95685fcb27c24e6a18c",
        "2006/src/packlib/minuit/",
    ),
    "root": (
        "root-project/root",
        "13fa4754e611b6dafe036acd253b5e841ea5b4d2",
        "math/minuit2/",
    ),
    "iminuit": ("scikit-hep/iminuit", "382dc9c54cd93ac9aa3e250bfe1020241637b0a4", ""),
    "rust": ("machine-made/minuit2-rs", "bf6f3680fa36c62ff5e6a6198c731d9e69324828", ""),
}


def url(key, path, mode="blob"):
    repo, commit, prefix = PINS[key]
    return f"https://github.com/{repo}/{mode}/{commit}/{prefix}{path}"


def snapshot(key, folders):
    repo, commit, prefix = PINS[key]
    checkout = Path.home() / "code/oss" / repo.split("/")[1]
    scratch = (
        Path(os.getenv("MINUIT_CHECKS_DATA", Path.home() / "data/minuit-checks"))
        / "tasks/inventory"
    )
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as tmp:
        if (
            not checkout.exists()
            or subprocess.run(
                ["git", "-C", checkout, "cat-file", "-e", commit],
                stderr=subprocess.DEVNULL,
                check=False,
            ).returncode
        ):
            checkout = Path(tmp)
            subprocess.run(
                [
                    "git",
                    "clone",
                    "--quiet",
                    "--no-checkout",
                    "--filter=blob:none",
                    "--depth=1",
                    f"--revision={commit}",
                    f"https://github.com/{repo}.git",
                    checkout,
                ],
                check=True,
            )
        archive = subprocess.check_output(
            [
                "git",
                "-C",
                checkout,
                "archive",
                f"{commit}:{prefix.rstrip('/')}",
                *folders,
            ]
        )
        with tarfile.open(fileobj=io.BytesIO(archive)) as files:
            return {
                f.name: files.extractfile(f).read().splitlines()
                for f in files
                if f.isfile()
            }


def split_rust(files):
    # At this revision each inline test module is the last top-level item.
    modules = {}
    for path, lines in files.items():
        if b"#[cfg(test)]" in lines:
            start = lines.index(b"#[cfg(test)]")
            if (
                lines[start + 1] != b"mod tests {"
                or lines.index(b"}", start) != len(lines) - 1
            ):
                raise ValueError(f"Check the test boundary in {path}")
            modules[path] = lines[start:]
            files[path] = lines[:start]
    return modules


def row(key, name, scope, source, tests):
    repo, commit, _ = PINS[key]
    result = {
        "id": key,
        "name": name,
        "repo": repo,
        "commit": commit,
        "scope": scope,
        "parts": [],
    }
    for kind, groups in [("source", source), ("tests", tests)]:
        total = {"files": 0, "lines": 0}
        for label, path, files in groups:
            count = {"files": len(files), "lines": sum(map(len, files.values()))}
            link = url(key, path, "blob" if path in files else "tree")
            result["parts"].append({"label": label, "kind": kind, "url": link, **count})
            for metric, value in count.items():
                total[metric] += value
        result[kind] = total
    return result


def select(files, folder, *extensions):
    return {
        p: lines
        for p, lines in files.items()
        if p.startswith(folder + "/") and p.endswith(extensions)
    }


def inventory():
    f = snapshot("fortran", ["code", "minuit", "examples"])
    c = snapshot("root", ["src", "inc", "test"])
    py = snapshot("iminuit", ["src", "tests"])
    rs = snapshot("rust", ["src", "tests", "python/minuit2", "python/tests"])
    core = select(rs, "src", ".rs")
    bindings = {"src/python.rs": core.pop("src/python.rs")}
    del core["src/bin/ref_compare_runner.rs"]
    modules = split_rust(core)
    return [
        row(
            "fortran",
            "Fortran MINUIT",
            "Fortran MINUIT 96.03 in CERNLIB has one example program. Two Fortran files define the fit to simulated kaon decays.",
            [
                ("Fortran routines", "code", select(f, "code", ".F")),
                ("Include files", "minuit", select(f, "minuit", ".inc", ".h")),
            ],
            [("K⁰ example", "examples", select(f, "examples", ".F"))],
        ),
        row(
            "root",
            "ROOT C++",
            "C++ files in math/minuit2. The test directory includes simulation helpers and the tutorials registered as tests in CMake.",
            [
                ("Implementation", "src", select(c, "src", ".cxx", ".h")),
                ("Headers", "inc", select(c, "inc", ".h")),
            ],
            [("Test programs and helpers", "test", select(c, "test", ".cxx", ".h"))],
        ),
        row(
            "iminuit",
            "iminuit",
            "The Python package and C++ bindings exclude the Minuit2 submodule. The Python test count includes helpers and excludes saved output.",
            [
                ("Python", "src/iminuit", select(py, "src/iminuit", ".py", ".pyi")),
                ("C++ bindings", "src", select(py, "src", ".cpp", ".hpp")),
            ],
            [("Python tests", "tests", select(py, "tests", ".py"))],
        ),
        row(
            "rust",
            "minuit2-rs",
            f"The {len(modules)} Rust files with inline unit tests count in both columns. Each line counts once. The totals include Python bindings and exclude comparison tools and browser checks.",
            [
                ("Rust library", "src", core),
                ("PyO3 bindings", "src/python.rs", bindings),
                (
                    "Python package",
                    "python/minuit2",
                    select(rs, "python/minuit2", ".py"),
                ),
            ],
            [
                ("Inline unit tests", "src", modules),
                ("Integration tests", "tests", select(rs, "tests", ".rs")),
                ("Python tests", "python/tests", select(rs, "python/tests", ".py")),
            ],
        ),
    ]


def main():
    report = {
        "rows": inventory(),
        "method": "Physical lines include comments and blank lines. Test files include helper code. Counts describe code size and say little about coverage, speed or accuracy.",
        "parity": [
            {
                "label": "A minimum on the boundary",
                "text": "iminuit and minuit2-rs minimize (x − 2)² on [0, 1] from zero. Both check x = 1 with three derivative choices. minuit2-rs also checks the estimated distance to the minimum.",
                "url": url("iminuit", "tests/test_analytical_derivatives.py#L5-L35"),
                "also": url("rust", "tests/bounded_analytic_curvature.rs#L23-L91"),
            },
            {
                "label": "A fixed parameter",
                "text": "ROOT C++ and minuit2-rs fix x in the same three-variable quadratic and check that HESSE uses the free y and z coordinates for the covariance.",
                "url": url("root", "test/testMinuit2.cxx#L34-L140"),
                "also": url("rust", "tests/root_reference_minuit2.rs#L5-L54"),
            },
            {
                "label": "Every objective call",
                "text": "minuit2-rs checks all 140 Rosenbrock evaluations against a stored ROOT C++ trace. A second test compares the path for a quadratic with upper limits.",
                "url": url("rust", "tests/call_trace_parity.rs"),
                "also": url("rust", "tests/limited_call_trace_parity.rs"),
            },
            {
                "label": "Matched accuracy",
                "text": "A separate 90-row study compares minuit2-rs with iminuit 2.33.0. Its reference versions differ from the snapshots counted here.",
                "url": url("rust", "reports/compare/matched_accuracy.md"),
                "also": url("rust", "verification/compare/README.md"),
            },
        ],
    }
    output = Path(__file__).resolve().parents[1] / "docs/inventory.json"
    output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
