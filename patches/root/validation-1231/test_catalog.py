"""Check the patch index against a minimal independent Git history."""

import hashlib
import subprocess as sp
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import catalog


class SourceTrees(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.repo = self.root / "source"
        self.repo.mkdir()
        self.git("init", "--quiet")
        example = self.repo / "example.txt"
        example.write_text("before\n")
        self.git("add", "example.txt")
        self.base = self.git("write-tree")
        example.write_text("after\n")
        self.raw = self.git("diff", "--no-color").encode() + b"\n"
        self.git("add", "example.txt")
        self.target = self.git("write-tree")
        (self.root / "trial.patch").write_bytes(self.raw)
        self.row = {
            "variant": "trial",
            "file": "trial.patch",
            "sha256": hashlib.sha256(self.raw).hexdigest(),
            "tree": self.target,
        }
        self.enterContext(patch.object(catalog, "PROJECT", self.root))
        self.enterContext(patch.object(catalog, "BASE", self.base))

    def git(self, *args):
        return sp.check_output(["git", "-C", self.repo, *args], text=True).rstrip("\n")

    def test_isolated(self):
        existing = self.repo / ".git/index"
        before = existing.read_bytes()
        catalog.verify(self.repo, {"trial": self.row}, self.root)
        self.assertEqual(existing.read_bytes(), before)
        self.assertEqual((self.repo / "example.txt").read_text(), "after\n")

    def test_changed_bytes(self):
        row = dict(self.row, sha256="0" * 64)
        with self.assertRaisesRegex(ValueError, "changed patch bytes"):
            catalog.verify(self.repo, {"trial": row}, self.root)

    def test_changed_tree(self):
        row = dict(self.row, tree=self.base)
        with self.assertRaisesRegex(ValueError, "produced tree"):
            catalog.verify(self.repo, {"trial": row}, self.root)

    def test_index(self):
        path = self.root / "table.tsv"
        heading = "\t".join(self.row) + "\n"
        line = "\t".join(self.row.values()) + "\n"
        path.write_text(heading + line)
        self.assertEqual(catalog.entries(path), {"trial": self.row})
        path.write_text(heading + 2 * line)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            catalog.entries(path)
        path.write_text(heading + line.replace("trial.patch", "../wrong.patch"))
        with self.assertRaisesRegex(ValueError, "path"):
            catalog.entries(path)


if __name__ == "__main__":
    unittest.main()
