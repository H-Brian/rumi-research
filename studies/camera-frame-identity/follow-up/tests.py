"""Offline checks on the published results. Use Python 3.12 from follow-up/."""

import hashlib
import json
import unittest
from collections import Counter
from pathlib import Path

from fetch import refs


def results(name):
    return json.loads(Path("results", name + ".json").read_text())


class Summary(unittest.TestCase):
    def test_selection(self):
        for row in Path("selection.sha256").read_text().splitlines():
            digest, name = row.split()
            self.assertEqual(
                hashlib.sha256(Path(name).read_bytes()).hexdigest(), digest
            )
        files = refs["files"]
        self.assertEqual(len(files), 13)
        self.assertEqual(len({r["sha256"] for r in files}), 13)
        self.assertEqual(sum(r["size"] for r in files), 3680015203)
        self.assertEqual(len({r["repo"] for r in files}), 8)
        for r in files[:5]:
            pool = [m["recording"] for m in refs["metadata"] if m["repo"] == r["repo"]]
            self.assertEqual(min(pool, key=lambda x: (x["size"], x["path"])), r)
            self.assertLessEqual(r["size"], 850000000)
        self.assertTrue(all(x["size"] < 600000000 for x in files[5:]))

    def test_counts(self):
        rows = results("recordings")
        self.assertEqual(len(rows), 13)
        total = Counter()
        for i, row in enumerate(rows):
            self.assertEqual(row["source_index"], i)
            self.assertEqual(row["repo"], refs["files"][i]["repo"])
            c = row["counts"]
            self.assertGreater(c["streams"], 0)
            self.assertEqual(c["usable_headers"], c["images"])
            self.assertEqual(c["pairs"], c["images"] - c["streams"])
            for k in (
                "same_log_groups",
                "same_header_groups",
                "adjacent_same_payload",
                "ties_with_different_pictures",
                "reversed_headers",
            ):
                self.assertEqual(c[k], 0)
            total.update(c)
        self.assertEqual(
            (total["images"], total["pairs"], total["streams"]), (20942, 20900, 42)
        )
        self.assertEqual(sum(r["counts"]["images"] for r in rows[5:]), 10295)

    def test_metadata_scope(self):
        m = results("control")["metadata"]
        self.assertEqual(len(m), 5)
        self.assertEqual(len(refs["metadata"]), 80)
        for repo, counts in m.items():
            self.assertEqual(
                counts["eligible_files"],
                sum(x["repo"] == repo for x in refs["metadata"]),
            )
            self.assertEqual(counts["duplicate_camera_warnings"], 0)
        self.assertEqual(sum(s["distinct_start_times"] for s in m.values()), 50)

    def test_positive_control(self):
        c = results("control")["known_case"]
        self.assertEqual(c["same_header_groups"], 1)
        self.assertEqual(c["images_in_header_groups"], 2)
        self.assertEqual(c["ties_with_different_pictures"], 1)
        pos = results("paths")["positive"]
        self.assertEqual((pos["rows"], pos["image_requests"]), (501, 1503))
        self.assertEqual(pos["different"], [[431, "wrist"], [432, "wrist"]])

    def test_path_coverage(self):
        new = results("paths")["new_recordings"]
        self.assertEqual([r["source_index"] for r in new], list(range(5)))
        for r in new:
            self.assertTrue(
                refs["files"][r["source_index"]]["repo"].startswith("Onol/")
            )
            self.assertEqual(r["segments"], 1)
            self.assertGreaterEqual(r["rows"], 30)
            self.assertEqual(r["image_requests"], 3 * r["rows"])
            self.assertEqual(r["different"], [])
        self.assertEqual(sum(r["rows"] for r in new), 3577)


if __name__ == "__main__":
    unittest.main()
