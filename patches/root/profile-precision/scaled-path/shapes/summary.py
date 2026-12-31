"""Condense the independent likelihood replays, retaining every paired loss."""

import json
import sys
from collections import Counter
from pathlib import Path


def summarize(directory):
    for name in ("results", "ablation-results", "retry-results"):
        data = json.loads((directory / f"{name}.json").read_text())
        print(name)
        for split, rows in data["metrics"].items():
            for method in next(iter(rows.values())):
                c = Counter()
                for row in rows.values():
                    c.update(row[method])
                if method == "paired":
                    print(split, method, dict(c))
                    continue
                groups = ("MIGRAD/polish", "MINOS", "contour")
                print(
                    split,
                    method,
                    c["valid parents"],
                    c["complete intervals"],
                    c["valid sides"],
                    c["signed displacement >3%"],
                    c["complete contours"],
                    *(c[k + " calls"] for k in groups),
                    sum(c[k + " nonfinite inputs"] for k in groups),
                    c["parent polishing calls"],
                )
                assert all(c[k + " count deltas"] == 0 for k in groups)
                for key in (
                    "coordinate >3%",
                    "level >3%",
                    "contours failing winding check",
                    "contour vertices >3%",
                    "truth inclusion disagreements",
                ):
                    assert not c[key], (method, key, c[key])

    data = json.loads((directory / "centered.json").read_text())
    for split in ("grid", "holdout"):
        for method in ("original", "centered", "paired"):
            counts = Counter()
            for row in data[split].values():
                counts.update(row[method])
            if method == "paired":
                print(split, method, dict(counts))
                continue
            calls = sum(
                counts[k + " calls"] for k in ("MIGRAD/polish", "MINOS", "contour")
            )
            metrics = (
                "valid parents",
                "complete intervals",
                "valid sides",
                "signed displacement >3%",
                "complete contours",
                "level >3%",
                "contour vertices >3%",
                "truth inclusion disagreements",
            )
            print(split, method, *(counts[k] for k in metrics), calls)
    print("15 trials", data["witness"])


if __name__ == "__main__":
    summarize(Path(sys.argv[1]))
