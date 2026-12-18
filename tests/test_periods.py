"""Calendar arithmetic in the source snapshot, independent of licensed data."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from nexus_app import pct_change, previous_period


class PeriodTests(unittest.TestCase):
    def test_week_across_leap_day(self):
        dates = {"start": "2024-03-01", "end": "2024-03-07"}
        self.assertEqual(previous_period(dates), ("2024-02-23", "2024-02-29"))

    def test_single_day_across_new_year(self):
        dates = {"start": "2026-01-01", "end": "2026-01-01"}
        self.assertEqual(previous_period(dates), ("2025-12-31", "2025-12-31"))

    def test_incomplete_window(self):
        self.assertIsNone(previous_period({"start": "2026-01-01"}))

    def test_undefined_change(self):
        self.assertIsNone(pct_change(8, 0))
        self.assertEqual(pct_change(0, 8), -100.0)
        self.assertEqual(pct_change(4, 3), 33.3)


if __name__ == "__main__":
    unittest.main()
