import csv
import sys
from pathlib import Path


def rows(directory):
    streams = [
        (directory / f"oblique-{name}.tsv").open()
        for name in ("base", "scaled-stop", "double")
    ]
    for a, b, c in zip(
        *(csv.DictReader(s, delimiter=" ") for s in streams), strict=True
    ):
        assert a["id"] == b["id"] == c["id"]
        yield a, b, c


def correct(s, side):
    return (
        s["valid_" + side] == "1"
        and abs(float(s[side]) / float(s["true_" + side]) - 1) <= 0.03
    )


def cohort(a, b, c, side):
    if a["valid_" + side] == "1" or b["valid_" + side] != "1":
        return None
    return ("good" if correct(b, side) else "bad") + (
        "_double" if correct(c, side) else ""
    )


def main(path):
    groups = {}
    targets = []
    for a, b, c in rows(path):
        for side in ("lo", "hi"):
            group = cohort(a, b, c, side)
            if group is None:
                continue
            if group == "bad_double":
                targets.append((int(a["id"]), side))
            _offset, cost, rate, barrier, skew, theta, radius, _x0, _lo, _hi = map(
                float,
                (
                    b[k]
                    for k in (
                        "off",
                        "cost",
                        "rate",
                        "barrier",
                        "skew",
                        "theta",
                        "radius",
                        "x0",
                        "lo",
                        "hi",
                    )
                ),
            )
            branch_curv = (
                4 * barrier * (1 - skew + skew * skew)
                + (cost - rate * float(b[side]) ** 2) / 4
            )
            record = [
                branch_curv,
                barrier,
                theta,
                radius,
                rate - cost,
                abs(float(b[side])),
                float(b["calls"]) - float(a["calls"]),
                float(c["calls"]),
                float(c["x0"]),
                int(b["strat"]),
            ]
            groups.setdefault(group, []).append(record)
    for k, data in groups.items():
        fields = (
            "branch curvature",
            "barrier",
            "theta",
            "radius",
            "tilt crossing",
            "rescued endpoint",
            "extra calls both sides",
            "double calls both sides",
            "double x0",
            "strategy",
        )
        print(k, len(data))
        for field, column in zip(fields, zip(*data), strict=True):
            values = sorted(column)
            print(
                "  ",
                field,
                tuple(
                    round(values[int(q * (len(data) - 1))], 5)
                    for q in (0, 0.1, 0.25, 0.5, 0.75, 0.9, 1)
                ),
                "zero",
                values.count(0),
                "negative",
                sum(x < 0 for x in values),
            )
    print("sample prioritized targets", targets[:20])


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("..") / "scores")
