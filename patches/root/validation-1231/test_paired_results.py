import io
import unittest

from paired_results import parse, table


class PairedTests(unittest.TestCase):
    def test_equal_records(self):
        (row,) = parse(["base 6 4", "count-only {}"])
        self.assertEqual(row["MINOS"], 0)
        self.assertEqual(row["runs"], 6)
        self.assertEqual(row["valid"], 4)

    def test_changed_validity(self):
        (row,) = parse(["base 6 4", "a {'changed': 3, 'lost': 1, 'added': 2}"])
        self.assertEqual(row["lost"], 1)
        self.assertEqual(row["added"], 2)
        entries = [{"platform": platform, **row} for platform in ("macos", "linux")]
        result = io.StringIO()
        table(entries, result)
        self.assertEqual(len(result.getvalue().splitlines()), 3)
        with self.assertRaises(ValueError):
            table(2 * entries, result)

    def test_bad_rows(self):
        for text in [
            "base 6 4",
            "base 6 4\na {}\na {}",
            "base 6 4\na {'MINOS': 2}",
            "base 6 4\na {'changed': 9}",
            "base 6 4\na {'changed': 5, 'added': 4}",
            "base 6 4\na {'other': 2}",
            "base 6 4\na {'post_valid_lost': 1, 'changed': 2}",
            "base 6 4\na {'changed': 6, 'lost': 4, 'HESSE': 1}",
        ]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                list(parse(text.splitlines()))
