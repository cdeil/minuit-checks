"""Compare paired native Minuit2 results with independently solved signed widths."""

import csv
import math
import sys
from collections import defaultdict
from pathlib import Path

SIDES = ("lower", "upper")


def signed_error(row, side):
    return abs(row[f"{side}_dx"] / row[f"true_{side}_dx"] - 1)


def good(row, side):
    return row[side] == 1 and signed_error(row, side) <= 0.03


def percent(value):
    return f"{100 * value:.3f}%"


def panels():
    rows = defaultdict(lambda: ([], []))
    with Path(sys.argv[1]).open() as source:
        for record in csv.DictReader(source):
            name = record.pop("case")
            precision = int(record.pop("float"))
            trial = int(record.pop("paired"))
            rows[name, precision][trial].append(record)
    return rows


def summary(rows):
    assert len(rows) == 18
    for (name, precision), (old, new) in rows.items():
        assert (
            len(old)
            == len(new)
            == (144 if name in {"quadratic", "logit", "skew", "blind-panel"} else 1)
        )
        if not precision:
            assert old == new, name
    print(
        "Default-precision records matching in all fields",
        sum(len(old) for (_, precision), (old, _) in rows.items() if not precision),
    )

    for name in ("quadratic", "logit", "skew", "blind-panel"):
        old, new = (
            [{key: float(value) for key, value in row.items()} for row in panel]
            for panel in rows[name, 1]
        )
        assert len(old) == len(new) and all(
            a["seed"] == b["seed"] for a, b in zip(old, new, strict=True)
        )
        print(name)
        for label, panel in (("original", old), ("midpoint", new)):
            sides = [(row, side) for row in panel for side in SIDES if row[side] == 1]
            assert all(
                row["calls"] - row["parent_calls"] == row["profile_reported"]
                for row in panel
            )
            assert all(
                row["parent_calls"] - row["initial_calls"] - row["probe_calls"]
                == row["restart_reported"]
                for row in panel
            )
            print(
                label,
                f"valid={sum(int(r['valid']) for r in panel)}",
                f"complete={sum(r['lower'] == r['upper'] == 1 for r in panel)}",
                f"valid sides={len(sides)}",
                f"signed errors above 3%={sum(not good(r, s) for r, s in sides)}",
                f"worst signed={percent(max(signed_error(r, s) for r, s in sides))}",
                f"worst level={percent(max(r[f'{s}_level_error'] for r, s in sides))}",
                f"covariances above 3%={sum(abs(r['cov'] / r['local_cov'] - 1) > 0.03 for r in panel if r['valid'])}",
                f"FCN calls={sum(int(r['calls']) for r in panel)}",
            )
        compared = [
            (a, b, side) for a, b in zip(old, new, strict=True) for side in SIDES
        ]
        bracketed = [r for r in new if math.isfinite(r["plateau_lower"])]
        assert all(
            r["plateau_lower"] <= r["true_x"] <= r["plateau_upper"] for r in bracketed
        )
        print(
            f"accepted={sum(int(r['accepted']) for r in new)}",
            f"valid gained={sum(a[s] < b[s] for a, b, s in compared)}",
            f"valid lost={sum(a[s] > b[s] for a, b, s in compared)}",
            f"good gained={sum(not good(a, s) and good(b, s) for a, b, s in compared)}",
            f"good lost={sum(good(a, s) and not good(b, s) for a, b, s in compared)}",
            f"paired valid sides made worse={sum(a[s] and b[s] and signed_error(b, s) > signed_error(a, s) + 1e-12 for a, b, s in compared)}",
            f"true centers bracketed={len(bracketed)}",
        )

    left = {key: float(value) for key, value in rows["blind-left", 1][0][0].items()}
    right = {key: float(value) for key, value in rows["blind-right", 1][0][0].items()}
    for key in ("x", "lower_dx", "upper_dx", "cov", "calls"):
        assert left[key] == right[key], key
    widths = sorted((abs(left["true_lower_dx"]), abs(right["true_lower_dx"])))
    assert widths[0] * 1.03 < widths[1] * 0.97
    print(
        "Unavoidable minimax relative signed width error",
        percent((widths[1] - widths[0]) / sum(widths)),
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    summary(panels())
