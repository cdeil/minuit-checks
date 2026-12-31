"""Compare the standalone parabola and independently scored profile probes."""

import sys
from collections import Counter, defaultdict
from pathlib import Path
from subprocess import PIPE, Popen, check_output


def rows(executable, *args):
    return [
        line.split()
        for line in check_output([executable, *args], text=True).splitlines()
    ]


def interpolation(executable):
    samples = rows(executable, "interpolate")
    exact = sum(float(r[5]) == 16.0 and float(r[8]) == 0.1875 for r in samples)
    range_samples = rows(executable, "ordinate-range")
    finite = sum(
        float(r[1]) == float(r[2]) == 1.0 and float(r[3]) == 0.0 for r in range_samples
    )
    print("Exact curvature and vertex", exact, "/", len(samples))
    print("Exact signed ordinate range", finite, "/", len(range_samples))


def line_search(baseline, candidate):
    old_rows = rows(baseline, "line")
    new_rows = rows(candidate, "line")
    changes = defaultdict(Counter)
    for old, new in zip(old_rows, new_rows, strict=True):
        if old[:7] != new[:7]:
            raise ValueError(f"Different line search cases {old[:7]} and {new[:7]}")
        if old[2] != "0":
            # Other power-of-two units repeat this grid.
            continue
        change = float(new[9]) - float(old[9])
        count = changes[old[1]]
        count["worse"] += change > 1e-6
        count["better"] += change < -1e-6
        count["cases"] += 1
    print("Line search loss improvement/regression (more than 1e-6)")
    for offset, count in changes.items():
        print(offset, count["better"], count["worse"], "/", count["cases"])


def fitted_surfaces(baseline, candidate):
    old = {r[0]: r for r in rows(baseline, "fit") if r[6] == "1"}
    new = {r[0]: r for r in rows(candidate, "fit") if r[6] == "1"}
    if tuple(old) != tuple(new):
        raise ValueError("Different fitted surface cases")
    for label, good in (
        ("MIGRAD valid", lambda row: row[7] == "1"),
        (
            "Both MINOS sides valid from analytic minimum",
            lambda row: row[10] == row[11] == "1",
        ),
        ("Complete contour from analytic minimum", lambda row: row[15] == "20"),
    ):
        before = [good(r) for r in old.values()]
        after = [good(r) for r in new.values()]
        print(
            label,
            sum(before),
            "to",
            sum(after),
            "(lost/gained",
            sum(a and not b for a, b in zip(before, after, strict=True)),
            sum(b and not a for a, b in zip(before, after, strict=True)),
            ")",
        )
    jointly_complete = [
        (a, b)
        for a, b in zip(old.values(), new.values(), strict=True)
        if a[1] != "0" and a[15] == b[15] == "20"
    ]
    print(
        "Complete shifted contours with lower/higher worst level error (more than 1e-8)",
        sum(float(a[17]) - float(b[17]) > 1e-8 for a, b in jointly_complete),
        sum(float(b[17]) - float(a[17]) > 1e-8 for a, b in jointly_complete),
        "/",
        len(jointly_complete),
    )


def contours(baseline, candidate):
    old = rows(baseline)
    new = rows(candidate)
    if old[0] != new[0]:
        raise ValueError("Different contour columns")
    columns = old[0]
    changes = Counter()
    for a, b in zip(old[1:], new[1:], strict=True):
        x = dict(zip(columns, a))
        y = dict(zip(columns, b))
        if x["id"] != y["id"]:
            raise ValueError("Different contour cases")
        old_good = x["size"] == x["request"] and x["bad"] == x["outside"] == "0"
        new_good = y["size"] == y["request"] and y["bad"] == y["outside"] == "0"
        changes["old_fit"] += x["fit"] == "1"
        changes["new_fit"] += y["fit"] == "1"
        changes["old_complete"] += x["size"] == x["request"]
        changes["new_complete"] += y["size"] == y["request"]
        changes["old_good"] += old_good
        changes["new_good"] += new_good
        changes["lost_good"] += old_good and not new_good
        changes["gained_good"] += new_good and not old_good
        changes["calls_changed"] += x["actual"] != y["actual"]
        changes["calls_difference"] += int(y["actual"]) - int(x["actual"])
    print(
        "Bounded and unbounded contour grid",
        dict(changes),
        "identical rows",
        old == new,
    )


def huber(baseline, candidate):
    # Compare streams because each build emits almost 800,000 rows.
    changes = defaultdict(Counter)
    with (
        Popen([baseline, "huber"], text=True, stdout=PIPE) as old,
        Popen([candidate, "huber"], text=True, stdout=PIPE) as new,
    ):
        for a, b in zip(old.stdout, new.stdout, strict=True):
            x = a.split()
            y = b.split()
            if x[:6] != y[:6]:
                raise ValueError(f"Different Huber crossing cases {x[:6]} and {y[:6]}")
            before = x[6] == "1"
            after = y[6] == "1"
            before_good = before and float(x[8]) > 0.0 and abs(float(x[9])) < 0.02
            after_good = after and float(y[8]) > 0.0 and abs(float(y[9])) < 0.02
            count = changes[x[1]]
            count["cases"] += 1
            count["base_valid"] += before
            count["new_valid"] += after
            count["lost_valid"] += before and not after
            count["gained_valid"] += after and not before
            count["base_good"] += before_good
            count["new_good"] += after_good
            count["lost_good"] += before_good and not after_good
            count["gained_good"] += after_good and not before_good
            count["new_wrong"] += after and not before and not after_good
        if old.wait() != 0 or new.wait() != 0:
            raise RuntimeError("The Huber crossing probe failed")
    if len(changes) != 8 or any(n["cases"] != 98304 for n in changes.values()):
        raise RuntimeError("Incomplete Huber crossing grid")
    print("Huber crossing validity and independent positive-side 2% level check")
    for offset, count in changes.items():
        print(offset, dict(count))


def main(scratch):
    for name in ("divided", "stable", "linear", "hit", "bracket"):
        print(f"\n{name}")
        candidate = scratch / f"probe-{name}"
        baseline = scratch / "probe-base"
        interpolation(candidate)
        line_search(baseline, candidate)
        fitted_surfaces(baseline, candidate)
        contours(scratch / "contours-base", scratch / f"contours-{name}")
        huber(baseline, candidate)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
