"""Measure validation changes in five stages, with hexadecimal floating-point records."""

import argparse
import concurrent.futures
import runpy
import subprocess as sp
import tempfile
from collections import Counter
from pathlib import Path

from sample_grid import shards, validate

PROBE = (
    Path(__file__).resolve().parents[2]
    / "audit-2026-12-31/independent/precise-followups.py"
)
STAGES = ("MIGRAD", "MINOS", "CONTOUR", "HESSE", "POST")


def source():
    probe = runpy.run_path(str(PROBE))
    text = probe["instrument"](probe["PROBE"].read_text())
    # Also test the FunctionMinimum overload on the unmodified MIGRAD result.
    # Run after printing all quantities which use references into its shared state.
    marker = '      std::fprintf(stderr, "\\n");'
    if text.count(marker) != 1 or not text.endswith("   }\n}\n"):
        raise ValueError("Check probe insertion points")
    text = text.replace(marker, "")
    return (
        text[:-7]
        + r"""
      if (follow && min.IsValid()) {
         const auto before = fcn.calls;
         MnHesse{}(fcn, min);
         std::fprintf(stderr, "|POST %ld %d %d %d ", fcn.calls - before, min.IsValid(),
                      min.IsAboveMaxEdm(), min.HasReachedCallLimit());
         PrintState(min.UserState());
      }
      std::fprintf(stderr, "\n");
   }
}
"""
    )


def build(name, cpp, out):
    validate(name)
    root = Path("bin") / name
    exe = out / (name + ".exe")
    sp.run(
        [
            "c++",
            "-std=c++17",
            "-O2",
            "-DMATHCORE_STANDALONE",
            "-DROOT_Math_VecTypes",
            "-I" + str(root / "inc"),
            "-Ibase/math/mathcore/inc",
            "-Ibase/core/foundation/inc",
            cpp,
            root / "lib/libMinuit2.a",
            root / "lib/libMinuit2Math.a",
            "-pthread",
            "-o",
            exe,
        ],
        check=True,
    )
    return exe


def run(exe, directory, shard, fits):
    (mode, precision, power), strategy = shard
    path = directory / f"{exe.stem}-{mode}-{precision}-{power}-{strategy}.txt"
    with path.open("wb") as stream:
        sp.run(
            [exe, precision, str(fits), str(power), mode, str(strategy), "follow"],
            stderr=stream,
            stdout=sp.DEVNULL,
            check=True,
        )
    return path


def parse(record, index):
    idx, *columns = record.rstrip().split(b"|")
    if idx != str(index).encode():
        raise ValueError(f"Bad row {index}: {idx!r}")
    keys = [field.partition(b" ")[0].decode() for field in columns]
    valid = columns[0].split()[2] == b"1"
    if tuple(keys) != (STAGES if valid else STAGES[:1]):
        raise ValueError(f"Unexpected stages on row {index}: {keys!r}")
    stages = dict(zip(keys, columns, strict=True))
    if valid:
        minos(stages)
        fields = stages["CONTOUR"].split()
        if len(fields) != 4 + 2 * int(fields[3]):
            raise ValueError(f"Malformed contour at {index}")
    return stages, valid


def minos(stages):
    # PrintError follows the actual count with eight flags, NFcn, Min, Lower, Upper,
    # and two full nuisance-fit states. Keep counters separate from coordinates.
    record = stages["MINOS"].split()
    if record[0] != b"MINOS" or len(record) < 15 or b"/" not in record[14:]:
        raise ValueError("Malformed MINOS record")
    return {
        "minos_calls": record[1],
        "error_flags": record[2:10],
        "minos_reported": record[10],
        "error_values": record[11:14],
        "error_states": record[14:],
    }


def compare(before, after, fits):
    counts = Counter()
    seen = 0
    with before.open("rb") as left, after.open("rb") as right:
        for index, (old, new) in enumerate(zip(left, right, strict=True)):
            seen += 1
            if old == new:
                # The reference file is validated once, before making comparisons.
                continue
            x, valid = parse(old, index)
            y, ok = parse(new, index)
            counts["changed"] += 1
            counts["lost"] += valid and not ok
            counts["added"] += ok and not valid
            if valid:
                counts["valid_migrad_changed"] += x["MIGRAD"] != y["MIGRAD"]
            if valid and ok:
                for stage in STAGES[1:]:
                    counts[stage] += x[stage] != y[stage]
                a, b = minos(x), minos(y)
                for key in a:
                    counts[key] += a[key] != b[key]
                c, d = x["CONTOUR"].split(), y["CONTOUR"].split()
                counts["contour_reported"] += c[1] != d[1]
                counts["contour_calls"] += c[2] != d[2]
                counts["coordinates"] += c[3:] != d[3:]
                counts["post_valid_lost"] += (
                    x["POST"].split()[2] == b"1" and y["POST"].split()[2] != b"1"
                )
                counts["post_valid_added"] += (
                    x["POST"].split()[2] != b"1" and y["POST"].split()[2] == b"1"
                )
    if seen != fits:
        raise ValueError(f"Expected {fits} rows, observed {seen}")
    return counts


def baseline(path, fits):
    valid = seen = 0
    with path.open("rb") as stream:
        for index, record in enumerate(stream):
            _, ok = parse(record, index)
            valid += ok
            seen += 1
    if seen != fits:
        raise ValueError(f"Expected {fits} reference rows, observed {seen}")
    return valid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="+")
    parser.add_argument("--fits", type=int, default=12000)
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--base", default="base")
    args = parser.parse_args()
    samples = list(shards(True))
    if (
        args.fits <= 0
        or args.jobs <= 0
        or args.base in args.names
        or len(set(args.names)) != len(args.names)
    ):
        parser.error("Use a positive sample size and different variant names")
    with (
        tempfile.TemporaryDirectory(dir=".", prefix="profiles-") as tmp,
        concurrent.futures.ThreadPoolExecutor(args.jobs) as pool,
    ):
        out = Path(tmp)
        cpp = out / "probe.cxx"
        cpp.write_text(source())
        ref = build(args.base, cpp, out)
        refs = dict(
            zip(samples, pool.map(lambda s: run(ref, out, s, args.fits), samples))
        )
        valid = sum(baseline(path, args.fits) for path in refs.values())
        print(args.base, len(samples) * args.fits, valid, flush=True)
        for name in args.names:
            exe = build(name, cpp, out)

            def paired(shard, exe=exe):
                path = run(exe, out, shard, args.fits)
                counts = compare(refs[shard], path, args.fits)
                path.unlink()
                return counts

            counts = Counter()
            for item in pool.map(paired, samples):
                counts.update(item)
            print(name, dict(counts), flush=True)


if __name__ == "__main__":
    main()
