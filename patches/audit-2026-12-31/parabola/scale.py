"""Evaluate the independent normalized level and position on paired trial streams."""

import argparse
import subprocess
from collections import Counter
from contextlib import ExitStack
from pathlib import Path


def result(row):
    i, power, valid, nfcn, actual, point, error = row.split()
    if nfcn != actual:
        raise ValueError(f"{i} reported {nfcn} calls, observed {actual}")
    x, delta = float.fromhex(point.decode()), float.fromhex(error.decode())
    ok = bool(int(valid))
    return (
        (int(i), power),
        ok,
        ok and x > 0 and abs(delta) < 0.02,
        ok and abs(x - 1) < 0.03,
        int(nfcn),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path, nargs="+")
    parser.add_argument("--count", type=int, default=500000)
    args = parser.parse_args()
    names = [args.baseline, *args.candidate]
    stats = [Counter() for _ in names]
    with ExitStack() as stack:
        jobs = [
            stack.enter_context(
                subprocess.Popen([p.resolve(), str(args.count)], stdout=subprocess.PIPE)
            )
            for p in names
        ]
        for j, rows in enumerate(zip(*(job.stdout for job in jobs), strict=True)):
            key, valid, level, point, n = result(rows[0])
            if key[0] != j:
                raise ValueError(f"Different draw at {j}")
            for name, row, count in zip(names, rows, stats, strict=True):
                count["cases"] += 1
                new_key, success, good, close, calls = result(row)
                if new_key != key:
                    raise ValueError(f"Different draw at {j}")
                count["valid"] += success
                count["changed"] += row != rows[0]
                count["calls"] += calls
                count["extra_calls"] += calls - n
                count["gained"] += success and not valid
                count["lost"] += valid and not success
                count["missing_level"] += level and not good
                count["missing_position"] += point and not close
                count["new_wrong_level"] += success and not valid and not good
                count["new_wrong_position"] += success and not valid and not close
                if (level and not good) or (success and not valid and not good):
                    count["examples"] += 1
                    if count["examples"] <= 4:
                        print(name, j, rows[0].decode().strip(), row.decode().strip())
        for job, name, count in zip(jobs, names, stats, strict=True):
            if job.wait() or count["cases"] != args.count:
                raise RuntimeError(f"Incomplete run for {name}")
            print(name, dict(count))


if __name__ == "__main__":
    main()
