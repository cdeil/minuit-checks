"""Score fresh oblique wells, larger barriers and wells with flatter local asymmetry.

Run in the standalone validation scratch directory with base and a trial build.
Use separate seeds for all three families. Each has the same exact profile.
"""

import argparse
import csv
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

from check_wells import score

SEEDS = (751, 11383, 94693, 222233, 477617)


def model(family):
    text = (HERE / "oblique-wells.cxx").read_text()
    if family == "taller":
        old = "-2.6 + 4.2 * draw()"
        new = "1.6 + 2. * draw()"
    elif family == "symmetric":
        # At u = ±1 the factor (1 - d/2 + d²/4) cancels the cubic
        # coefficient of d². The factor is positive for every real d.
        # The weight on the lower envelope still adds a small cubic.
        old = "T(barrier) * d * d * (1 + q + q * q)"
        new = "T(barrier) * d * d * (1 - d / T(2) + d*d / T(4))"
    else:
        return text
    if text.count(old) != 1:
        raise ValueError(f"Unexpected definition in {family} family")
    return text.replace(old, new)


def example(paths, seed):
    """Report one added endpoint that fails the analytic check, if any."""
    with paths[0].open() as a, paths[1].open() as b, paths[2].open() as c:
        streams = [csv.DictReader(f, delimiter=" ") for f in (a, b, c)]
        for old, new, ref in zip(*streams, strict=True):
            for side in ("lo", "hi"):
                ok = "valid_" + side
                if old[ok] == "1" or new[ok] != "1":
                    continue
                truth = float(new["true_" + side])
                x = float(new[side])
                if abs(x / truth - 1) > 0.03:
                    print(
                        "example",
                        seed,
                        new["id"],
                        side,
                        "barrier",
                        new["barrier"],
                        "trial",
                        x,
                        "double",
                        ref[side] if ref[ok] == "1" else "invalid",
                        "true",
                        truth,
                        flush=True,
                    )
                    return


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trial")
    parser.add_argument("--count", type=int, default=40000)
    args = parser.parse_args()
    if args.count < 1:
        parser.error("--count must be positive")
    with tempfile.TemporaryDirectory(dir=".") as scratch:
        tmp = Path(scratch)
        probe = HERE.parent / "validation-1231/probe.sh"
        for index, family in enumerate(("same", "taller", "symmetric")):
            src = tmp / f"{family}.cxx"
            src.write_text(model(family))
            for variant in ("base", args.trial):
                subprocess.run(["bash", probe, variant, src, tmp / variant], check=True)
            counts = Counter()
            for raw in SEEDS:
                seed = raw + 1000000 * index
                paths = []
                for i, (variant, single) in enumerate(
                    [("base", "1"), (args.trial, "1"), ("base", "0")]
                ):
                    paths.append(tmp / f"rows-{i}")
                    with paths[-1].open("wb") as stream:
                        subprocess.run(
                            [tmp / variant, single, str(args.count), str(seed)],
                            stdout=stream,
                            check=True,
                        )
                block = score(*paths, args.count)
                if block["global"] and not counts["global"]:
                    example(paths, seed)
                counts.update(block)
            print(family, dict(counts), flush=True)


if __name__ == "__main__":
    main()
