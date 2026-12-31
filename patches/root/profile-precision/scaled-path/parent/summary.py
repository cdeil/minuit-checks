"""Print paired tables and flag any miss of the likelihood targets."""

import argparse
import json
from pathlib import Path


def summarize(root):
    folder = root / "parent"
    summaries = json.loads((folder / "independent.json").read_text())
    covariance = json.loads((folder / "covariance.json").read_text())["metrics"]

    def total(key):
        return sum(m.get(key, 0) for m in summaries.values())

    def cov(key):
        return sum(m.get(key, 0) for m in covariance.values())

    assert set(summaries) == set(covariance) == {"gauss", "expdecay", "poisson"}
    assert all(m["fits"] == 2000 for m in summaries.values())
    assert total("complete") == total("fits") - total("invalid parents")
    assert 8 * total("complete") == total("vertices")
    assert 2 * total("trial intervals") == total("sides") == total("trial sides")
    for key in (
        "missing double side",
        "missing side",
        "at limit",
        "invalid winding",
        "lost complete",
        "no radial bracket",
        "incomplete",
    ):
        assert not total(key), (key, total(key))
    print("baseline -> trial")
    for key in (
        "intervals",
        "sides",
        "contours",
        "calls",
        "MINOS count difference",
        "nonfinite MINOS inputs",
    ):
        print(key, total("original " + key), total("trial " + key))
    print("nonfinite contour inputs", total("nonfinite contour input vectors"))
    for key in ("signed vs double", "signed", "endpoint", "level", "contour"):
        maximum = max(m[key + " max"] for m in summaries.values())
        print(key, f"{maximum:.5%}")
        assert maximum <= 0.03 and total(key + " >3%") == 0
    for key in (
        "adopted",
        "true EDM improved",
        "covariance relative eigen error improved",
        "new covariance relative eigen error > 3%",
    ):
        print(key, cov(key))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    work = parser.parse_args().work
    if not __debug__:
        raise RuntimeError("Enable assertions to check the targets")
    for root in (work, work / "holdout"):
        print(root.name)
        summarize(root)
    print(
        "variant intervals signed>3% vs-double vs-independent contours extra-parent-calls total-calls"
    )
    for path in sorted((work / "parent").glob("*-levels.json")):
        rows = json.loads(path.read_text())["metrics"].values()
        keys = (
            "valid intervals",
            "all signed >3%",
            "all signed >3% vs exact",
            "complete contours",
            "extra polishing calls",
        )
        print(
            path.name.removesuffix("-levels.json"),
            *[sum(row.get(k, 0) for row in rows) for k in keys],
            sum(
                row[stage + " calls"]
                for row in rows
                for stage in ("parent", "MINOS", "contour")
            ),
        )


if __name__ == "__main__":
    main()
