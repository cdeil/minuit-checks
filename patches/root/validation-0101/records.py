"""Classify the changed HESSE and evaluation-count records of the follow-up grid.

Run in the standalone scratch directory, with the scripts of validation-1231 in
PYTHONPATH. HESSE is compared with the covariance at the known minimum of the
generated objective, a reported count with the number of FCN calls.
"""

import argparse
import tempfile
from collections import Counter
from pathlib import Path

import numpy as np
import precise
import profile_levels
from sample_grid import shards


def covariance(kind, a, b):
    """Covariance for Up = 1. Quartic terms and the bend of the valley vanish at the minimum."""
    h = np.diag(2 * np.asarray(a, dtype=float))
    for i, link in enumerate(b[:-1]):
        if kind == 2:
            h[i + 1, i + 1] += 20 * link
        else:
            h[i, i + 1] += link
            h[i + 1, i] += link
    return 2 * np.linalg.inv(h)


def errors(record, n):
    """Validity, covariance status and errors of a PrintState record."""
    state = record.split()
    return (
        state[0] == b"1",
        int(state[4]),
        np.array([float.fromhex(state[6 + 2 * i].decode()) for i in range(n)]),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="+")
    parser.add_argument("--fits", type=int, default=12000)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=".", prefix="records-") as tmp:
        out = Path(tmp)
        cpp = out / "probe.cxx"
        cpp.write_text(profile_levels.instrument(None))
        exes = {n: precise.build(n, cpp, out) for n in ("base", *args.names)}
        totals = {name: Counter() for name in args.names}
        for shard in shards(True):
            ref = precise.run(exes["base"], out, shard, args.fits)
            for name in args.names:
                counts = totals[name]
                path = precise.run(exes[name], out, shard, args.fits)
                with ref.open("rb") as f, path.open("rb") as g:
                    for i, (x, y) in enumerate(zip(f, g, strict=True)):
                        if x == y:
                            continue
                        params, x = x.split(b"#", 1)
                        y = y.split(b"#", 1)[1]
                        fields = params.split()
                        a, b, _ = (
                            np.array([float.fromhex(v.decode()) for v in fields[1:]])
                            .reshape(-1, 3)
                            .T
                        )
                        old, ok = precise.parse(x, i)
                        new, valid = precise.parse(y, i)
                        counts["changed"] += 1
                        if not (ok and valid):
                            counts["no paired minimum"] += 1
                            continue
                        for stage in ("MINOS", "CONTOUR"):
                            pairs = []
                            for r in (old, new):
                                f_ = r[stage].split()
                                pair = (f_[10], f_[1]) if stage == "MINOS" else f_[1:3]
                                pairs.append(tuple(map(int, pair)))
                            if pairs[0] != pairs[1]:
                                right = [p[0] == p[1] for p in pairs]
                                counts[
                                    f"{stage} count correct {right[0]} -> {right[1]}"
                                ] += 1
                        true = np.sqrt(np.diag(covariance(int(fields[0]), a, b)))
                        for stage, skip in (("HESSE", 2), ("POST", 5)):
                            if old[stage] == new[stage]:
                                continue
                            counts[stage + " changed"] += 1
                            for label, r in (("before", old), ("after", new)):
                                state = b" ".join(r[stage].split()[skip:])
                                fine, status, err = errors(state, len(a))
                                print(
                                    name,
                                    shard,
                                    i,
                                    stage,
                                    label,
                                    "calls",
                                    int(r[stage].split()[1]),
                                    "valid",
                                    fine,
                                    "covariance",
                                    status,
                                    "error/true",
                                    np.round(err / true, 4).tolist(),
                                )
                path.unlink()
            ref.unlink()
        for name, counts in totals.items():
            print(name, dict(counts))


if __name__ == "__main__":
    main()
