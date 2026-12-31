"""Replay all 24 reviewed single-case modules with the frozen harness."""

import argparse
import csv
import hashlib
import io
import json
import random
from pathlib import Path

from benchmark import emit

HERE = Path(__file__).resolve().parent
SAVED = HERE / "responses"


def assignments():
    rng = random.Random(310057)
    number = 0
    for split, cases in (
        ("open", [17, 28, 31, 46, 54, 62]),
        ("holdout", [13, 24, 37, 59, 71, 92]),
    ):
        rng.shuffle(cases)
        arms = ["plain", "guided"] * 3
        rng.shuffle(arms)
        for block in (0, 1):
            for case, first in zip(cases, arms, strict=True):
                second = "guided" if first == "plain" else "plain"
                number += 1
                yield [f"s{number:02d}", split, (first, second)[block], f"fit_{case}"]


def run():
    with (SAVED / "plan.tsv").open() as stream:
        plan = list(csv.reader(stream, delimiter="\t"))
    if plan != list(assignments()):
        raise ValueError("Unexpected trial assignments")
    hashes = {}
    for entry in (SAVED / "sha256.txt").read_text().splitlines():
        digest, filename = entry.split()
        hashes[HERE / filename] = digest
    if set(hashes) != {SAVED / f"{session}.py" for session, *_ in plan}:
        raise ValueError("Missing or extra response digest")
    for path, digest in hashes.items():
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Changed response {path.name}")
    for session, split, arm, case in plan:
        module = SAVED / f"{session}.py"
        stream = io.StringIO()
        emit(f"{arm}={module}", split, [case], None, stream)
        row = json.loads(stream.getvalue())
        if (row["split"], row["policy"], row["case"]) != (split, arm, case):
            raise ValueError(f"Wrong assignment in {session}")
        yield dict(session=session, **row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = list(run())
    with args.output.open("w") as stream:
        for row in rows:
            print(json.dumps(row, sort_keys=True, allow_nan=False), file=stream)


if __name__ == "__main__":
    main()
