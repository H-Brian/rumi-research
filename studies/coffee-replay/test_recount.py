"""Checks for the offline Coffee data and scoring contract."""

import csv
import tempfile
import unittest
from pathlib import Path
from recount import load_table, totals, changes, score, lid_call, METHODS


class Recount(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = load_table()

    def test_table(self):
        expected = {
            "lid": (16, 0, 0, 64, 8, 8),
            "0.50 s": (10, 6, 0, 20, 40, 20),
            "1.20 s": (16, 0, 0, 16, 16, 48),
            "2.00 s": (16, 0, 0, 0, 16, 64),
        }
        self.assertEqual(
            {k: totals(self.rows, v) for k, v in METHODS.items()}, expected
        )

    def test_paired_changes(self):
        self.assertEqual(changes(self.rows), {("late", "approve", "review"): 16})
        for r in self.rows:
            if r["case"] == "late":
                self.assertEqual(r["success"], "0")

    def test_only_camera_fields(self):
        for r in self.rows:
            fields = {
                k: v for k, v in r.items() if k == "tilt_deg" or k.startswith("view_")
            }
            for v in METHODS.values():
                self.assertEqual(score(r, v), score(fields, v))

    def test_ambiguity(self):
        for angle in ("", "14.5", "15", "15.5"):
            self.assertEqual(lid_call(angle), "review")
        self.assertEqual(score({"tilt_deg": "5", "view_40": "U"}, "view_40"), "review")
        self.assertEqual(score({"tilt_deg": "25", "view_40": "U"}, "view_40"), "reject")
        self.assertEqual(score({"tilt_deg": "", "view_40": "H"}, "view_40"), "reject")

    def test_reject_inconsistent_records(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rows.csv"
            for field, bad in [
                ("success", "0"),
                ("actions", "0" * 64),
                ("view_10", "?"),
                ("lid", "open"),
                ("case", "late"),
                ("tilt_deg", "nan"),
            ]:
                rows = [dict(r) for r in self.rows]
                rows[0][field] = bad
                with path.open("w", newline="") as f:
                    w = csv.DictWriter(f, fieldnames=list(rows[0]))
                    w.writeheader()
                    w.writerows(rows)
                with self.subTest(field=field), self.assertRaises(ValueError):
                    load_table(path)


if __name__ == "__main__":
    unittest.main()
