"""Extract portable timing statistics from pytest-benchmark JSON."""

import argparse
import csv
import json
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result", type=Path)
    args = parser.parse_args()
    data = json.loads(args.result.read_text())
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        ("benchmark", "rounds", "iterations_per_round", "q25_ms", "median_ms", "q75_ms")
    )
    for benchmark in data["benchmarks"]:
        stats = benchmark["stats"]
        writer.writerow(
            (
                benchmark["name"],
                stats["rounds"],
                stats["iterations"],
                *(stats[key] * 1000 for key in ("q1", "median", "q3")),
            )
        )


if __name__ == "__main__":
    main()
