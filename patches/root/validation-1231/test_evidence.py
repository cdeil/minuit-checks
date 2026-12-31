"""Reject ambiguous, malformed and incomplete test reports."""

import tempfile
import unittest
from pathlib import Path

from evidence import collect, ctests, leaks, unit


def passed(n=3):
    return f"[==========] {n} tests from 1 test suite ran. (8 ms total)\n[  PASSED  ] {n} tests.\n"


class TestEvidence(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.log = self.root / "logs" / "fix"
        self.log.mkdir(parents=True)
        for cfg in ("Release", "Debug"):
            (self.log / (cfg + ".test")).write_text(passed())
        (self.log / "ctest").write_text("100% tests passed out of 14\n")

    def test_incomplete(self):
        for bad in (
            passed(0),
            passed() + passed(),
            "unrecognized output",
            passed().replace("PASSED", "FAILED"),
            passed().replace("3 tests.", "2 tests."),
            passed() + "ERROR: AddressSanitizer",
        ):
            with self.assertRaises(ValueError):
                unit(bad)
        with self.assertRaises(ValueError):
            ctests("90% tests passed, 1 test failed out of 10")
        self.assertEqual(ctests("100% tests passed, 0 tests failed out of 14"), 14)
        self.assertEqual(
            leaks(
                "SUMMARY: AddressSanitizer: 1424 byte(s) leaked in 100 allocation(s)."
            ),
            [1424, 100],
        )
        self.assertEqual(leaks(passed()), [0, 0])

    def test_missing_is_unknown(self):
        result = collect(self.root, "fix")
        self.assertIsNone(result["before"])
        self.assertIsNone(result["full"])
        self.assertIsNone(result["leaks"])
        self.assertEqual(result["release"], 3)
        (self.log / "Debug.test").write_text(passed(2))
        with self.assertRaises(ValueError):
            collect(self.root, "fix")
        with self.assertRaises(ValueError):
            collect(self.root, "../other")

    def test_negative_control(self):
        (self.log / "link-before").write_text("error: member 'New' absent")
        self.assertEqual(collect(self.root, "fix")["before"], "build failure")
        (self.log / "before").write_text("[  FAILED  ] Minuit2.One (0 ms)\n")
        self.assertEqual(collect(self.root, "fix")["before"], ["Minuit2.One"])
        (self.log / "before").write_text(passed())
        self.assertEqual(collect(self.root, "fix")["before"], "passes")

    def test_changed_tests_with_equal_totals(self):
        for name, fail in (("fix", "a"), ("base", "b")):
            xml = (
                "<testsuite>"
                + "".join(
                    f'<testcase name="{k}">'
                    + ("<failure/>" if k == fail else "")
                    + "</testcase>"
                    for k in ("a", "b")
                )
                + "</testsuite>"
            )
            (self.root / (name + ".xml")).write_text(xml)
        result = collect(self.root, "fix")["full"]
        self.assertEqual(result["counts"], {"run": 1, "failure": 1})
        self.assertEqual(
            result["changes"], {"a": ["run", "failure"], "b": ["failure", "run"]}
        )
