"""Retain every MINOS side and compare all contour coordinates on paired runs."""

import argparse
import json
import os
import subprocess
from collections import Counter
from pathlib import Path


def generate(count, precision, output):
    import warnings

    import numpy as np

    from likelihoods import fit

    dtype, declared = (
        (np.float32, 1.0e-7) if precision == "float" else (np.float64, None)
    )
    with output.open("w") as stream, warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=RuntimeWarning)
        for kind in ("gauss", "expdecay", "poisson"):
            for seed in range(count):
                m = fit(kind, seed, dtype, declared)
                parent = [
                    m.valid,
                    m.fval,
                    m.fmin.edm,
                    list(m.values),
                    list(m.errors),
                    None if m.covariance is None else m.covariance.tolist(),
                ]
                sides = {}
                points = []
                if m.valid:
                    for name, result in m.merrors.items():
                        for side in ("lower", "upper"):
                            if getattr(result, side + "_valid"):
                                sides[f"{name}.{side}"] = getattr(result, side)
                    points = m.mncontour(0, 1, cl=0.68, size=8).tolist()
                print(
                    json.dumps(
                        [kind, seed, parent, sides, points, m.nfcn], allow_nan=False
                    ),
                    file=stream,
                )


def complete(points):
    if len(points) != 9:
        return False
    if points[0] != points[-1] or len({tuple(p) for p in points[:-1]}) != 8:
        raise ValueError("Malformed closed contour")
    return True


def compare(before, after, count):
    stats = Counter()
    seen = set()
    with before.open() as a, after.open() as b:
        for x, y in zip(a, b, strict=True):
            group, i, start, old, points, calls = json.loads(x)
            other, j, parent, new, vertices, used = json.loads(y)
            key = group, i
            if (other, j) != key or key in seen:
                raise ValueError(f"Unpaired run {key}")
            seen.add(key)
            stats["parents_changed"] += parent != start
            stats["records_changed"] += x != y
            stats["shared_sides"] += len(old.keys() & new.keys())
            stats["lost_sides"] += len(old.keys() - new.keys())
            stats["changed_sides"] += sum(
                old[k] != new[k] for k in old.keys() & new.keys()
            )
            stats["added_sides"] += len(new.keys() - old.keys())
            p, q = complete(points), complete(vertices)
            stats["shared_contours"] += p and q
            stats["lost_contours"] += p and not q
            stats["changed_contours"] += p and q and points != vertices
            stats["added_contours"] += q and not p
            stats["extra_calls"] += used - calls
    if seen != {(k, i) for k in ("gauss", "expdecay", "poisson") for i in range(count)}:
        raise ValueError(f"Incomplete sample {len(seen)}")
    return dict(stats)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("names", nargs="+")
    parser.add_argument("--count", type=int, default=2000)
    parser.add_argument("--precision", choices=("float", "double"), default="float")
    parser.add_argument("--output", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--report", action="store_true")
    args = parser.parse_args()
    if args.count < 1:
        parser.error("Specify a positive number of seeds")
    if args.output:
        import iminuit

        if (
            Path(iminuit.__file__).resolve().parents[1]
            != (args.directory / args.names[0]).resolve()
        ):
            raise ValueError("Unexpected binding")
        generate(args.count, args.precision, args.output)
    else:
        directory = args.directory.resolve()
        py = directory / "env/bin/python"
        files = {}
        for name in dict.fromkeys(["base", *args.names]):
            if not name or Path(name).name != name or name == "..":
                parser.error("Specify the build names")
            files[name] = (
                directory / f"traces-{args.precision}-{args.count}-{name}.jsonl"
            )
            if not args.report:
                env = dict(
                    os.environ,
                    PYTHONPATH=str(directory / name),
                    OPENBLAS_NUM_THREADS="1",
                    OMP_NUM_THREADS="1",
                    VECLIB_MAXIMUM_THREADS="1",
                )
                with files[name].with_suffix(".log").open("w") as stream:
                    subprocess.run(
                        [
                            py,
                            "-B",
                            Path(__file__).resolve(),
                            directory,
                            name,
                            "--precision",
                            args.precision,
                            "--count",
                            str(args.count),
                            "--output",
                            files[name],
                        ],
                        env=env,
                        stdout=stream,
                        stderr=subprocess.STDOUT,
                        check=True,
                    )
            print(
                name,
                args.precision,
                compare(files["base"], files[name], args.count),
                flush=True,
            )
