import unittest

from report import pairs
from trial import assignments


def dummy():
    return [
        {
            "session": s,
            "split": x,
            "policy": a,
            "case": c,
            "counts": {"model": 1},
            "charged": 1,
            "budget": 3,
            "stages": {"reproduce_fit": {"model": 1}},
            "success": True,
        }
        for s, x, a, c in assignments()
    ]


class TrialTests(unittest.TestCase):
    def test_paired(self):
        rows = dummy()
        result = list(pairs(reversed(rows)))
        self.assertEqual(len(result), 12)
        self.assertEqual(sum(r[0] == "open" for r in result), 6)
        self.assertTrue(all(row[2:] == (1, 1, 1, True) for row in result))
        rows[0]["success"] = False
        self.assertEqual(sum(row[-1] for row in pairs(rows)), 11)

    def test_integrity(self):
        rows = dummy()
        for bad in (
            rows[1:],
            rows + [rows[-1]],
            [dict(rows[0], policy="guided")] + rows[1:],
        ):
            with self.assertRaises(ValueError):
                list(pairs(bad))

    def test_accounting(self):
        rows = dummy()
        for bad in (
            dict(rows[0], budget=0),
            dict(rows[0], charged=2),
            dict(rows[0], stages={}),
        ):
            with self.assertRaises(ValueError):
                list(pairs([bad, *rows[1:]]))
