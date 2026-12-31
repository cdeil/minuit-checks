"""Verify the source tree of each Minuit2 experiment without changing a checkout."""

import argparse
import csv
import hashlib
import os
import re
import subprocess as sp
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
BASE = "5a24534344ecfc010308504c07caa97495aa58d6"


def entries(path=HERE / "catalog.tsv"):
    with path.open(newline="") as stream:
        variants = {}
        for row in csv.DictReader(stream, delimiter="\t"):
            key = row["variant"]
            if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", key) or key in variants:
                raise ValueError(f"Bad or duplicate variant {key!r}")
            src = (PROJECT / row["file"]).resolve()
            if not src.is_relative_to(PROJECT) or src.suffix != ".patch":
                raise ValueError(f"Bad path {src}")
            if not re.fullmatch(r"[0-9a-f]{40}", row["tree"]):
                raise ValueError(f"Bad source tree for {key}")
            variants[key] = row
    if not variants:
        raise ValueError("Empty catalog")
    return variants


def verify(root, chosen, directory):
    # The temporary index and all newly constructed objects live under directory.
    repo = ["git", "-C", root]
    objects = sp.check_output(
        repo + ["rev-parse", "--path-format=absolute", "--git-path", "objects"],
        text=True,
    ).strip()
    out = directory / "objects"
    out.mkdir()
    env = dict(
        os.environ,
        GIT_INDEX_FILE=str(directory / "index"),
        GIT_OBJECT_DIRECTORY=str(out),
        GIT_ALTERNATE_OBJECT_DIRECTORIES=objects,
    )
    for name, row in chosen.items():
        raw = (PROJECT / row["file"]).read_bytes()
        if hashlib.sha256(raw).hexdigest() != row["sha256"]:
            raise ValueError(f"{name} changed patch bytes")
        sp.run(repo + ["read-tree", BASE], env=env, check=True)
        sp.run(
            repo + ["apply", "--cached", "--whitespace=error", "-"],
            input=raw,
            env=env,
            check=True,
        )
        result = sp.check_output(repo + ["write-tree"], env=env, text=True).strip()
        if result != row["tree"]:
            raise ValueError(f"{name} produced tree {result}, expected {row['tree']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "root",
        type=Path,
        help="Local ROOT Git repository containing the reference commit",
    )
    parser.add_argument("names", nargs="*", help="Selected experiments. Default is all")
    parser.add_argument(
        "--copy-to", type=Path, help="Prepared validation scratch directory"
    )
    args = parser.parse_args()
    variants = entries()
    chosen = {k: variants[k] for k in args.names} if args.names else variants
    scratch = (
        Path(os.environ.get("MINUIT_CHECKS_DATA", Path.home() / "data/minuit-checks"))
        / "tasks"
    )
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch, prefix="minuit-verify-") as directory:
        verify(args.root, chosen, Path(directory).resolve())
    print(f"Verified the patch bytes and source trees for {len(chosen)} variants")
    if args.copy_to is not None:
        if not (args.copy_to / ".minuit2-validation").is_file():
            parser.error("Use a scratch directory prepared with prepare.sh")
        for key, row in chosen.items():
            src = PROJECT / row["file"]
            dest = args.copy_to / "patches" / (key + ".patch")
            if dest.exists():
                if dest.read_bytes() != src.read_bytes():
                    raise ValueError(f"Existing patch differs at {dest}")
            else:
                with dest.open("xb") as target:
                    target.write(src.read_bytes())


if __name__ == "__main__":
    main()
