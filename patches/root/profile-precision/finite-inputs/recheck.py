"""Identify the changed vertices by platform, distribution and original seed."""

import argparse
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "validation-1231"))
import precise
import profile_levels
from sample_grid import shards


def follow(indices, trial):
    with tempfile.TemporaryDirectory(dir=".") as scratch:
        tmp = Path(scratch).resolve()
        src = tmp / "probe.cxx"
        src.write_text(profile_levels.instrument(indices))
        exes = [precise.build(name, src, tmp) for name in ("base", trial)]
        for shard in shards(True):
            a, b = [precise.run(exe, tmp, shard, max(indices) + 1) for exe in exes]
            for i, x, y in zip(
                sorted(indices),
                a.read_bytes().splitlines(),
                b.read_bytes().splitlines(),
                strict=True,
            ):
                if x == y:
                    continue
                params, left = x.split(b"#", 1)
                other, right = y.split(b"#", 1)
                assert params == other
                old, valid = precise.parse(left, i)
                new, ok = precise.parse(right, i)
                if not (valid and ok):
                    continue
                values = params.split()
                kind = int(values[0])
                a1, b1, center = (
                    np.array([float.fromhex(v.decode()) for v in values[1:]])
                    .reshape(-1, 3)
                    .T
                )
                points = new["CONTOUR"].split()[4:]
                if len(points) != 16 or old["CONTOUR"].split()[4:] == points:
                    continue
                xy = np.array([float.fromhex(v.decode()) for v in points]).reshape(8, 2)
                for j, p in enumerate(xy):
                    rise = profile_levels.profile(kind, a1, b1, p - center[:2])
                    if abs(rise - 1) > 0.03:
                        flag = (
                            "new" if int(old["CONTOUR"].split()[3]) < 8 else "revised"
                        )
                        extreme = [
                            label
                            for col, label in enumerate(("x", "y"))
                            if p[col] in (xy[:, col].min(), xy[:, col].max())
                        ]
                        print(
                            *shard[0],
                            shard[1],
                            i,
                            kind,
                            len(center),
                            flag,
                            j,
                            "".join(extreme) or "-",
                            *p,
                            rise,
                        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trial")
    parser.add_argument("log", type=Path, help="Output of profile_levels.py --all")
    args = parser.parse_args()
    indices = set()
    for line in args.log.read_text().splitlines():
        if line.startswith("vertex "):
            indices.add(int(line.split()[1]))
        if line.startswith("revised vertex "):
            indices.add(int(line.split()[2]))
    if indices:
        print(
            "mode precision power strategy fit kind dim result index extremum x y level"
        )
        follow(indices, args.trial)
