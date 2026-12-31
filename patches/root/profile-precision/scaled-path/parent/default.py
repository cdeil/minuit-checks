"""Require identical results on every double-precision call, including diagnostics."""

import json
import sys
from pathlib import Path


def main():
    source = Path(sys.argv[1]) / "scores/likelihood-base.jsonl"
    count = 0
    with source.open() as stream:
        expected = (row for row in map(json.loads, stream) if not row[2])
        for before, after in zip(expected, map(json.loads, sys.stdin), strict=True):
            # Comparing the serialization preserves signed zero and permits NaN == NaN.
            assert json.dumps(before) == json.dumps(after[:-1]), before[:3]
            assert after[-1][1] == "ineligible", after[:3]
            count += 1
    assert count == 6000, count
    print(count, "identical default-precision rows")


if __name__ == "__main__":
    main()
