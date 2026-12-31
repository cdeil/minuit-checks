"""Reproduce the 24-patch Python batch from a pinned, unmodified iminuit clone.

All Git writes go into a temporary bare repository alongside the output.
The archive leaves the Minuit2 submodule empty. See README.md for the build.
"""

import argparse
import os
import subprocess as sp
import tempfile
from pathlib import Path

BASE = "27c13b6c2b423f9a4d95aea8b5807d4b6173a768"
TREE = "43e7a3f526adbb13bddcc2fabb9fea6c1de467b6"
PATCHES = Path(__file__).parent
ORDER = [
    "contour-rounding",
    "contour-incomplete",
    "contour-sigma",
    "unbinned-log-warning",
    "copy-minuit",
    "string-annotations",
    "minos-float32-test",
    "citation-doi",
    "binned-empty-mask",
    "binned-mask-gradient",
    "binned-parameterless-gradient",
    "unbinned-pdf-gradient",
    "soft-l1-gradient-scale",
    "constraint-scale",
    "constraint-dense-scale",
    "template-input-shape",
    "poisson-deviance-scale",
    "multinomial-deviance-scale",
    "cost-mixed-dtypes",
    "asy-poisson-limit",
    "template-weight-scale",
    "template-zero-expectation",
    "empty-cost-sum",
    "mask-input-copy",
]
PARENT = {
    "contour-incomplete": "contour-rounding",
    "constraint-dense-scale": "constraint-scale",
    "multinomial-deviance-scale": "poisson-deviance-scale",
    "cost-mixed-dtypes": "multinomial-deviance-scale",
}


def build(repo, output):
    obj = sp.check_output(
        [
            "git",
            "-C",
            repo,
            "rev-parse",
            "--path-format=absolute",
            "--git-path",
            "objects",
        ],
        text=True,
    ).strip()
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        env = os.environ.copy()
        for key in (
            "GIT_DIR",
            "GIT_WORK_TREE",
            "GIT_INDEX_FILE",
            "GIT_OBJECT_DIRECTORY",
            "GIT_COMMON_DIR",
        ):
            env.pop(key, None)
        sp.run(["git", "init", "--bare", "-q", tmp], env=env, check=True)
        env["GIT_ALTERNATE_OBJECT_DIRECTORIES"] = obj
        for role in ("AUTHOR", "COMMITTER"):
            env[f"GIT_{role}_NAME"] = "Validation"
            env[f"GIT_{role}_EMAIL"] = "test@example.invalid"

        def git(*args, data=None):
            return (
                sp.check_output(["git", "-C", tmp, *args], env=env, input=data)
                .decode()
                .strip()
            )

        batch = BASE
        topics = {}
        for branch in ORDER:
            parent = topics[PARENT[branch]] if branch in PARENT else BASE
            git("read-tree", parent)
            git(
                "apply",
                "--cached",
                "--whitespace=error",
                "-",
                data=(PATCHES / f"{branch}.patch").read_bytes(),
            )
            topics[branch] = git(
                "commit-tree", git("write-tree"), "-p", parent, "-m", branch
            )
            merged = git("merge-tree", "--write-tree", batch, topics[branch])
            batch = git(
                "commit-tree",
                merged,
                "-p",
                batch,
                "-p",
                topics[branch],
                "-m",
                "Combined test",
            )
        if merged != TREE:
            raise RuntimeError(f"Unexpected result tree {merged}")
        print(f"Verified {len(topics)} patches, tree {merged}")
        git("archive", "--format=tar", f"--output={output.absolute()}", merged)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output archive")
    build(args.repo, args.output)
