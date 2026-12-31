"""Rebuild each patch from the same ROOT archive. Compare CTest cases by name."""

import argparse
import filecmp
import shutil
import subprocess as sp
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from sample_grid import validate


def outcomes(path):
    tests = {}
    for case in ET.parse(path).iter("testcase"):
        name = case.attrib["name"]
        if name in tests:
            raise ValueError(f"Duplicate test {name} in {path}")
        tests[name] = next(
            (
                tag
                for tag in ("failure", "error", "skipped")
                if case.find(tag) is not None
            ),
            case.get("status", "run"),
        )
    if not tests:
        raise ValueError(f"Empty test report {path}")
    return tests


def compare(name):
    old = outcomes("base.xml")
    new = outcomes(name + ".xml")
    changes = {
        k: (old.get(k), new.get(k))
        for k in sorted(old.keys() | new.keys())
        if old.get(k) != new.get(k)
    }
    print(
        name,
        len(new),
        "changed",
        changes,
        "failures",
        [k for k, v in new.items() if v in ("failure", "error")],
        flush=True,
    )

    return changes


def sync(name):
    """Update an untracked archive. Include previously changed files in the reset."""
    source = Path("src")
    pristine = Path("full-reference")
    if (source / ".git").exists() or source.is_symlink() or not pristine.is_dir():
        raise ValueError("Expected private ROOT archive and pristine file set")
    with TemporaryDirectory(dir=".", prefix="restore-") as tmp:
        stage = Path(tmp) / "candidate"
        shutil.copytree(pristine, stage)
        if name != "base":
            patch = Path("full-patches") / (name + ".patch")
            if not patch.exists():
                patch = Path("patches") / (name + ".patch")
            sp.run(
                ["git", "apply", "--whitespace=error", "-"],
                input=patch.read_bytes(),
                cwd=stage,
                check=True,
            )

        def files(root):
            return {f.relative_to(root) for f in root.rglob("*") if f.is_file()}

        original, candidate = files(pristine), files(stage)
        if not original or not original.issubset(candidate):
            raise ValueError("Patches may not remove or rename files")
        # Save the contents of files created by the last patch. Only remove them
        # while restoring that scratch archive, and only if nobody has edited them.
        owned = Path("full-generated")
        previous = files(owned)
        added = candidate - original
        if original & previous:
            raise ValueError("A generated file overlaps the original archive")
        for path in sorted(candidate | previous):
            dest = source / path
            if (
                not dest.resolve().is_relative_to(source.resolve())
                or dest.is_symlink()
                or (stage / path).is_symlink()
                or not dest.parent.is_dir()
            ):
                raise ValueError(dest)
            if path in previous:
                if not dest.is_file() or not filecmp.cmp(
                    dest, owned / path, shallow=False
                ):
                    raise ValueError(
                        f"Refusing to overwrite an edited generated file: {path}"
                    )
            elif (path in added and dest.exists()) or (
                path in original and not dest.is_file()
            ):
                raise ValueError(f"Unexpected archive contents: {path}")
        for path in sorted(previous - added):
            (source / path).unlink()
            (owned / path).unlink()
        for path in sorted(candidate):
            file, dest = stage / path, source / path
            if not dest.exists() or not filecmp.cmp(file, dest, shallow=False):
                shutil.copyfile(file, dest)
            if path in added:
                (owned / path).parent.mkdir(exist_ok=True, parents=True)
                shutil.copyfile(file, owned / path)


def build(name, jobs):
    with open(name + ".build", "w") as log:
        sp.run(
            ["cmake", "--build", "build", "--parallel", str(jobs)],
            stdout=log,
            stderr=sp.STDOUT,
            check=True,
        )
    path = Path(name + ".xml").resolve()
    path.unlink(missing_ok=True)
    with open(name + ".ctest", "w") as log:
        result = sp.run(
            [
                "ctest",
                "--test-dir",
                "build",
                "-j",
                str(jobs),
                "--output-junit",
                str(path),
            ],
            stdout=log,
            stderr=sp.STDOUT,
            check=False,
        )
    if result.returncode not in (0, 8):
        result.check_returncode()
    if result.returncode == 8 and not any(
        v in {"failure", "error"} for v in outcomes(path).values()
    ):
        raise RuntimeError(f"Unexpected CTest failure for {name}. See {name}.ctest")
    return compare(name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=6)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--report", action="store_true")
    modes.add_argument("--baseline", action="store_true")
    parser.add_argument("names", nargs="*")
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("Use a positive job count")
    if not args.report and not Path(".minuit2-full").is_file():
        parser.error("Run prepare-full.sh in a private scratch directory first")
    if args.baseline:
        if args.names or Path("base.xml").exists():
            parser.error("Use --baseline once on a fresh build")
        sync("base")
        build("base", args.jobs)
    else:
        if not args.names or "base" in args.names:
            parser.error("Supply candidate names")
        outcomes("base.xml")
        different = False
        for name in args.names:
            validate(name)
            if args.report:
                changes = compare(name)
            else:
                print("building", name, flush=True)
                sync(name)
                changes = build(name, args.jobs)
            different |= bool(changes)
        if different:
            raise SystemExit(1)
