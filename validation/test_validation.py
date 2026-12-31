"""Small regressions in the reporting harness can hide or invent solver changes."""

import tempfile
import unittest
from contextlib import chdir
from pathlib import Path

import after
import deltas
import full
import precise
from sample_grid import sample, shards

ROW = (
    "0|MIGRAD 5 1 0 0 1 0 0 5 3|MINOS 6 1 1 0 0 0 0 0 0 6 0 -0x1p0 0x1p0 1 0 1 3 3 / 1 0 1 3 3"
    "|CONTOUR 4 4 1 0x1p0 0x0p0|HESSE 2 1 0 0 2 3|POST 2 1 0 0 1 0 0 7 3\n"
)


class Reporting(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(chdir(tmp.name))
        Path("before").write_text(ROW)

    def changes(self, before, after):
        self.assertIn(before, ROW)
        Path("after").write_text(ROW.replace(before, after, 1))
        return {
            key
            for key, n in precise.compare(Path("before"), Path("after"), 1).items()
            if n
        }

    def test_upper_error_only(self):
        self.assertEqual(
            self.changes(" 0x1p0 1", " 0x1p1 1"), {"changed", "MINOS", "error_values"}
        )

    def test_reported_calls_only(self):
        self.assertEqual(
            self.changes(" 6 0 -", " 7 0 -"), {"changed", "MINOS", "minos_reported"}
        )

    def test_coordinate_only(self):
        self.assertEqual(
            self.changes("0x0p0|", "0x1p0|"), {"changed", "CONTOUR", "coordinates"}
        )

    def test_missing_coordinates(self):
        with self.assertRaises(ValueError):
            self.changes("CONTOUR 4 4 1", "CONTOUR 4 4 2")

    def test_no_partial_grid(self):
        self.assertEqual(len(list(shards(False))), 18)
        self.assertEqual(len(list(shards(True))), 21)
        with self.assertRaises(FileNotFoundError):
            deltas.delta("base", "other", 1)
        with self.assertRaises(FileNotFoundError):
            after.summary("other", "base", None, False)

    def test_decimal_precision_in_file_names(self):
        names = {sample("base", s, True).with_suffix(".states") for s in shards(True)}
        self.assertEqual(len(names), 21)
        self.assertIn(Path("measure/base-exact-8.88e-16-8-0-follow.states"), names)

    def test_matched_truncation(self):
        with self.assertRaises(ValueError):
            precise.compare(Path("before"), Path("before"), 2)

    def test_sample(self):
        self.assertEqual(
            sample("base", next(shards(False)), False).name,
            "base-float-1e-7-4-0-only.tsv",
        )
        with self.assertRaises(ValueError):
            sample("../base", next(shards(True)), True)

    def test_integrated_archive_restore(self):
        for folder in ("src", "full-reference", "patches"):
            Path(folder).mkdir()
        for d in ("src", "full-reference"):
            (Path(d) / "old.h").write_text("baseline\n")
        Path("patches/update.patch").write_text(
            "--- a/old.h\n+++ b/old.h\n@@ -1 +1 @@\n-baseline\n+variant\n"
            "diff --git a/new.h b/new.h\nnew file mode 100644\n--- /dev/null\n+++ b/new.h\n@@ -0,0 +1 @@\n+added\n"
        )
        full.sync("update")
        self.assertEqual(Path("src/old.h").read_text(), "variant\n")
        self.assertEqual(Path("src/new.h").read_text(), "added\n")
        full.sync("base")
        self.assertEqual(Path("src/old.h").read_text(), "baseline\n")
        self.assertFalse(Path("src/new.h").exists())
        full.sync("update")
        Path("src/new.h").write_text("edited\n")
        with self.assertRaises(ValueError):
            full.sync("base")
        self.assertEqual(Path("src/new.h").read_text(), "edited\n")

    def test_swapped_tests(self):
        Path("base.xml").write_text(
            '<testsuite><testcase name="a"/><testcase name="b"><failure/></testcase></testsuite>'
        )
        Path("other.xml").write_text(
            '<testsuite><testcase name="a"><failure/></testcase><testcase name="b"/></testsuite>'
        )
        self.assertNotEqual(full.outcomes("base.xml"), full.outcomes("other.xml"))


if __name__ == "__main__":
    unittest.main()
