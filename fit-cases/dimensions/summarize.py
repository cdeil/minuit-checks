"""Turn the JSON lines of two machines into cases.tsv and results.md."""

import argparse
import json
from pathlib import Path
from statistics import median

HERE = Path(__file__).parent


def read(path):
    rows = {}
    for line in open(path):
        r = json.loads(line)
        rows[r["case"], r["method"]] = r
    return rows


def read_older(path):
    out = {}
    for r in map(json.loads, open(path)):
        out.setdefault(r["variant"], {})[r["group"], r["case"]] = r
    return out


def good(r):
    return r["valid"] and r["correct"]


def calls(r):
    return r["nfcn"] + r["ngrad"]


def outcome(r):
    if r["correct"]:
        return "found" if r["valid"] else "found, not valid"
    if not r["valid"]:
        return "failed"
    return "wrong, valid and accurate" if r["accurate"] else "wrong, valid"


KINDS = [
    "found",
    "found, not valid",
    "wrong, valid and accurate",
    "wrong, valid",
    "failed",
]


def errors_good(r):
    return 0.9 <= r.get("err_min", 0) and r.get("err_max", 9) <= 1.1


def both(a, b):
    return str(a) if a == b else f"{a} / {b}"


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|---" + "|---:" * (len(head) - 1) + "|"]
    return "\n".join(out + ["| " + " | ".join(map(str, r)) + " |" for r in rows]) + "\n"


def suspicious(r):
    """Rise after one reported error differs from one by more than a factor of ten."""
    c = r.get("check")
    return bool(c) and (c[0] < 0.1 or c[1] > 10)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("macos")
    p.add_argument("linux")
    p.add_argument("older_macos")
    p.add_argument("older_linux")
    a = p.parse_args()
    data = [read(a.macos), read(a.linux)]
    mac = data[0]
    methods = list(dict.fromkeys(m for _, m in mac))
    domain = [m for m in methods if m in ("domain-limits", "return-inf")]
    methods = [m for m in methods if m not in domain]
    single = [m for m in methods if not m.startswith("then-")]
    older = [read_older(a.older_macos), read_older(a.older_linux)]
    names = list(dict.fromkeys(c for c, _ in mac))
    real = [c for c in names if mac[c, "default"]["kind"] != "none"]
    dims = sorted({mac[c, "default"]["n"] for c in names})
    text = []

    def pick(d, method, cases):
        return [d[c, method] for c in cases]

    text.append("## Every method on the cases with a minimum\n")
    rows = []
    for m in single:
        cells = [
            both(*(sum(outcome(r) == k for r in pick(d, m, real)) for d in data))
            for k in KINDS
        ]
        ratio = [
            median(
                calls(d[c, m]) / calls(d[c, "default"])
                for c in real
                if good(d[c, m]) and good(d[c, "default"])
            )
            for d in data
        ]
        total = [sum(calls(r) for r in pick(d, m, real)) for d in data]
        rows.append([m, *cells, both(*(f"{v:.2f}" for v in ratio)), both(*total)])
    text.append(table(["Method", *KINDS, "Call ratio", "All calls"], rows))

    text.append("## By dimension\n")
    rows = []
    for n in dims:
        cs = [c for c in real if mac[c, "default"]["n"] == n]
        for m in single:
            cells = [
                both(*(sum(outcome(r) == k for r in pick(d, m, cs)) for d in data))
                for k in KINDS
            ]
            mid = [f"{median(calls(r) for r in pick(d, m, cs)):.0f}" for d in data]
            rows.append([f"{n} ({len(cs)})", m, *cells, both(*mid)])
    text.append(table(["Parameters", "Method", *KINDS, "Median calls"], rows))

    text.append("## Continuing from the default fit\n")
    triggers = {
        "always": lambda r: True,
        "not valid or not accurate": lambda r: not (r["valid"] and r["accurate"]),
        "not valid": lambda r: not r["valid"],
    }
    rows = []
    for m in [m for m in methods if m.startswith("then-")]:
        for label, trigger in triggers.items():
            cells = []
            for d in data:
                gain = loss = kept = fixed = broke = extra = 0
                for c in real:
                    old, new = d[c, "default"], d[c, m]
                    if not trigger(old):
                        continue
                    gain += good(new) and not good(old)
                    loss += good(old) and not good(new)
                    kept += good(old) and not good(new.get("kept", old))
                    if old["kind"] == "regular":
                        a_, b_ = (
                            good(old) and errors_good(old),
                            good(new) and errors_good(new),
                        )
                        fixed += b_ and not a_
                        broke += a_ and not b_
                    extra += calls(new) - calls(old)
                base = sum(calls(d[c, "default"]) for c in real)
                cells.append(
                    [gain, loss, kept, fixed, broke, f"{100 * extra / base:.0f}%"]
                )
            rows.append([m, label, *(both(*v) for v in zip(*cells))])
    text.append(
        table(
            [
                "Follow-up",
                "Used when the first fit is",
                "Fits gained",
                "Lost",
                "Lost if the better of the two is kept",
                "Errors gained",
                "Errors lost",
                "Extra calls",
            ],
            rows,
        )
    )

    text.append("## Reported errors at a correct minimum\n")
    rows = []
    for m in methods:
        cells = []
        for d in data:
            rs = [
                r
                for r in pick(d, m, real)
                if good(r) and r["kind"] == "regular" and "err_min" in r
            ]
            cells.append(
                [
                    len(rs),
                    sum(errors_good(r) for r in rs),
                    sum(not errors_good(r) and r["accurate"] for r in rs),
                    sum(not errors_good(r) and not r["accurate"] for r in rs),
                ]
            )
        rows.append([m, *(both(*v) for v in zip(*cells))])
    text.append(
        table(
            [
                "Method",
                "Regular fits",
                "All errors within 10%",
                "Off, flagged accurate",
                "Off, flagged",
            ],
            rows,
        )
    )

    text.append("## MINOS and contours at a correct minimum\n")
    rows = []
    for m in ("default", "strategy-2", "gradient"):
        cells = []
        for d in data:
            rs = [r for r in pick(d, m, real) if good(r)]
            ends = [
                (abs(q[k]) <= 0.05, q["valid"][j])
                for r in rs
                for q in r.get("minos", [])
                if "valid" in q
                for j, k in enumerate(("lower", "upper"))
            ]
            cs = [r["contour"] for r in rs if "contour" in r]
            fine = [
                c
                for c in cs
                if c.get("points", 0) >= 12
                and 0.9 <= c["rise"][0]
                and c["rise"][1] <= 1.1
                and c["extent"] <= 0.05
            ]
            cells.append(
                [
                    len(ends),
                    sum(o and v for o, v in ends),
                    sum(not o and v for o, v in ends),
                    sum(not v for _, v in ends),
                    len(cs),
                    len(fine),
                    sum(not c.get("points") for c in cs),
                ]
            )
        rows.append([m, *(both(*v) for v in zip(*cells))])
    text.append(
        table(
            [
                "Method",
                "Endpoints",
                "Right",
                "Wrong but valid",
                "Not valid",
                "Contours",
                "Right",
                "Empty",
            ],
            rows,
        )
    )

    text.append("## Rise after one reported error\n")
    rows = []
    for d in data:
        rs = [r for r in pick(d, "default", names) if r["valid"]]
        for label, sel in {
            "Right minimum, errors within 10%": lambda r: good(r) and errors_good(r),
            "Right minimum, vanishing Hessian": lambda r: (
                good(r) and r["kind"] == "singular"
            ),
            "Right minimum, errors off": lambda r: (
                good(r) and r["kind"] == "regular" and not errors_good(r)
            ),
            "Wrong minimum or none": lambda r: not good(r),
        }.items():
            s = [r for r in rs if sel(r)]
            rows.append(
                [
                    "macOS" if d is mac else "Linux",
                    label,
                    len(s),
                    sum(not r["accurate"] for r in s),
                    sum(suspicious(r) for r in s),
                    sum(suspicious(r) or not r["accurate"] for r in s),
                ]
            )
    text.append(
        table(
            [
                "System",
                "Valid default fits",
                "Fits",
                "Not accurate",
                "Rise off by 10",
                "Either",
            ],
            rows,
        )
    )

    text.append("## Objectives that return NaN\n")
    rows = []
    for c in [c for c in names if (c, "return-inf") in mac]:
        for m in ("once", "default", *domain):
            rows.append(
                [
                    c,
                    m,
                    both(*(outcome(d[c, m]) for d in data)),
                    both(*(calls(d[c, m]) for d in data)),
                    both(*(d[c, m]["nonfinite_input"] for d in data)),
                ]
            )
    text.append(table(["Case", "Method", "Outcome", "Calls", "Calls at NaN"], rows))

    text.append("## The checked sequence on the 449 older cases\n")
    rows = []
    for v in older[0]:
        cells = []
        for d in older:
            new, base = d[v], d["default"]
            ok = {k for k in new if new[k]["valid"] and new[k]["reached"]}
            ref = {k for k in base if base[k]["valid"] and base[k]["reached"]}
            shared = median(new[k]["nfcn"] / base[k]["nfcn"] for k in ok & ref)
            wrong = sum(r["valid"] and not r["reached"] for r in new.values())
            total = sum(r["nfcn"] for r in new.values())
            cells.append(
                [len(ok), len(ok - ref), len(ref - ok), wrong, f"{shared:.2f}", total]
            )
        rows.append([v, *(both(*c) for c in zip(*cells))])
    text.append(
        table(
            [
                "Variant",
                "Reached",
                "Gained",
                "Lost",
                "Valid, target missed",
                "Call ratio",
                "All calls",
            ],
            rows,
        )
    )

    text.append("## Outcomes that differ between the machines\n")
    rows = [
        [
            c,
            m,
            outcome(mac[c, m]),
            outcome(data[1][c, m]),
            both(*(calls(d[c, m]) for d in data)),
        ]
        for c in names
        for m in methods
        if outcome(mac[c, m]) != outcome(data[1][c, m])
    ]
    text.append(table(["Case", "Method", "macOS arm64", "Linux x86-64", "Calls"], rows))
    head = """# Results by method and dimension

iminuit 2.34.0 with NumPy 2.5.5 and SciPy 1.18.1. A single number means that macOS arm64 and Linux x86-64 agree. Otherwise the first is macOS and the second Linux. The [README](README.md) defines the columns. This file is written by `summarize.py`.

"""
    (HERE / "results.md").write_text(head + "\n".join(text))

    def cell(v):
        return "" if v is None else f"{v:.3g}" if isinstance(v, float) else str(v)

    cols = "case n method outcome accurate nfcn ngrad excess err_min err_max".split()
    linux = "linux_outcome linux_calls linux_err_min linux_err_max".split()
    with open(HERE / "cases.tsv", "w") as out:
        print(*cols, *linux, sep="\t", file=out)
        for key, r in mac.items():
            r = r | {"outcome": outcome(r)}
            q = data[1][key]
            other = [outcome(q), calls(q), q.get("err_min"), q.get("err_max")]
            same = [r["outcome"], calls(r), r.get("err_min"), r.get("err_max")]
            other = ["" if cell(a) == cell(b) else cell(a) for a, b in zip(other, same)]
            print(*(cell(r.get(k)) for k in cols), *other, sep="\t", file=out)


if __name__ == "__main__":
    main()
