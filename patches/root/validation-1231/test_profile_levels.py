"""Independent checks for the profile-level scorer."""

import unittest
from collections import Counter

import numpy as np
from profile_levels import compare, instrument, profile
from test_validation import ROW


class Profiles(unittest.TestCase):
    def test_quadratic(self):
        # 2 x² + 3 y² + 0.25 xy, with y = -x/24.
        for x in (-1.0, 0.0, 3.0):
            value = profile(0, [2, 3], [0.25, 0], [x])
            self.assertAlmostEqual(value, (2 - 0.25**2 / 12) * x**2, places=12)

    def test_quartic_float_literal(self):
        a = float(np.float32(0.7))
        value = profile(1, [a, 1], [0, 0], [2, 0])
        self.assertAlmostEqual(value, a * (4 + 16 * float(np.float32(0.1))), places=14)

    def test_curved_valley(self):
        # 2 x² + 3 y² + 5 (y - x²)², with y = 5 x² / 8.
        for x in (-2.0, 0.0, 1.0):
            value = profile(2, [2, 3], [0.5, 0], [x])
            self.assertAlmostEqual(value, 2 * x**2 + 15 * x**4 / 8, places=12)

    def test_uncertified(self):
        with self.assertRaisesRegex(ValueError, "Inconclusive"):
            profile(0, [2, 0.05], [0.2, 0], [1])
        with self.assertRaisesRegex(ValueError, "nonnegative"):
            profile(2, [1, 2], [-0.5, 0], [0.0])

    def test_instrument(self):
        self.assertIn("active = {1,4,8}", instrument([4, 1, 8]))
        self.assertNotIn("binary_search", instrument(None))

    def test_upper_recovery(self):
        prefix = b"0 1 0 0 1 0 0#"
        current = prefix + ROW.encode()
        before = current.replace(b"MINOS 6 1 1", b"MINOS 6 1 0")
        counts, worst = Counter(), Counter()
        compare(before, current, 0, counts, worst)
        self.assertEqual(counts["new side"], 1)
        self.assertEqual(counts["wrong side or missed bracket"], 0)
        self.assertEqual(worst["side"], 0)
        compare(current, before, 0, counts, worst)
        self.assertEqual(counts["lost side"], 1)
        self.assertEqual(counts["changed valid side"], 0)

    def test_changed_lower_only(self):
        current = b"0 1 0 0 1 0 0#" + ROW.encode()
        before = current.replace(b"-0x1p0", b"-0x1.0000000000001p0")
        counts, worst = Counter(), Counter()
        compare(before, current, 0, counts, worst)
        self.assertEqual(counts["changed valid side"], 1)
        self.assertEqual(counts["new side"], 0)


if __name__ == "__main__":
    unittest.main()
