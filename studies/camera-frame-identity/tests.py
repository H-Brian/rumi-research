"""Offline numerical checks and consistency tests for the aggregate files."""

import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from learn import combine, examples, fit, stats
from retrieve import closest


def result(name):
    return json.loads(Path("results", name + ".json").read_text())


class Regression(unittest.TestCase):
    def test_identity_regression(self):
        from identity_guard import mismatch

        left = dict(target_times=[1, 2], used=[428, 428])
        right = dict(target_times=[1, 2], used=[429, 429])
        self.assertEqual(mismatch(left, right), [0, 1])
        self.assertEqual(mismatch(left, left), [])
        with self.assertRaises(ValueError):
            mismatch(left, dict(target_times=[1, 2], used=[None, 429]))
        with self.assertRaises(ValueError):
            mismatch(left, dict(target_times=[1, 3], used=[428, 428]))

    def test_multiple_segments_do_not_leak(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = np.zeros((70, 54))
            a[:, 0] = np.arange(70)
            x = np.zeros((70, 192), dtype="uint8")
            np.savez(
                Path(tmp) / "data.npz",
                sizes=[30, 40],
                state=a,
                action=2 * a,
                raw=x,
                video=x,
            )
            d = examples(Path(tmp))
            assert len(d["state"]) == 58
            np.testing.assert_array_equal(d["state"][:, 0], np.r_[0:24, 30:64])
            np.testing.assert_array_equal(d["target"][:, 0], d["state"][:, 0] + 12)

    def test_ridge_sums_equal_direct_fit(self):
        rng = np.random.default_rng(251225)
        x = rng.normal(size=(120, 20))
        y = rng.normal(size=(120, 54))
        b, c = fit(combine([stats(x[:45], y[:45]), stats(x[45:], y[45:])]))
        mat = np.vstack([x - x.mean(0), np.eye(20)])
        dep = np.vstack([y - y.mean(0), np.zeros((20, 54))])
        truth = np.linalg.lstsq(mat, dep, rcond=None)[0]
        np.testing.assert_allclose(b, truth, atol=1e-12)
        np.testing.assert_allclose(c, y.mean(0) - x.mean(0) @ truth, atol=1e-12)

    def test_exact_search(self):
        rng = np.random.default_rng(251226)
        keys = rng.integers(0, 256, size=(43, 192))
        keys[41] = keys[1]
        q = rng.integers(0, 256, size=(9, 192))
        q[0] = keys[41]
        expected = np.argmin(
            np.sum((q[:, None, :] - keys[None, :, :]) ** 2, axis=2), axis=1
        )
        np.testing.assert_array_equal(closest(q, keys), expected)
        self.assertEqual(expected[0], 1)

    def test_order(self):
        d = result("order")
        self.assertEqual(
            (
                d["unique_headers"],
                d["ordinal_agreement"],
                d["nearest_receipt_agreement"],
            ),
            (498, 498, 498),
        )
        self.assertEqual(d["receipt_nearest_on_tie"], [428, 429])
        self.assertGreater(min(d["swapped_gaps_ms"]), max(d["same_order_gaps_ms"]))

    def test_two_routes_and_alternative(self):
        e = result("export")
        for r, ids in [
            ("saved", [428, 428]),
            ("stream", [429, 429]),
            ("scoped", [428, 429]),
        ]:
            v = e["routes"][r]
            self.assertEqual(v["rows"], 501)
            self.assertTrue(v["verifier_passed"])
            self.assertEqual(v["decoded_reencode_discrepancies"], 0)
            self.assertEqual(
                v["tied_pair_source_positions"],
                dict(zip(["431", "432"], ids, strict=True)),
            )
            self.assertEqual(v["distinct_wrist_sources"], 498 if r == "scoped" else 497)
        for r, d in e["comparisons"].items():
            self.assertTrue(
                d["all_states_and_actions_equal"] and d["all_grid_times_equal"]
            )
            self.assertEqual(
                d["decoded"]["external"]["count"]
                + d["decoded"]["wrist_right"]["count"],
                0,
            )
            self.assertGreater(d["decoded"]["wrist"]["count"], 0)
        self.assertEqual(e["comparisons"]["saved_stream"]["changed_audit_times"], [])

    def test_holdouts(self):
        d = result("learning")
        self.assertEqual((d["heldout_episodes"], d["case_pairs"]), (19, 495))
        for r in d["measurements"].values():
            self.assertEqual(len(r["folds"]), 19)
            self.assertNotIn("episode_007", r["folds"])
            self.assertEqual(
                sum(x["examples"] for x in r["folds"].values()), d["heldout_pairs"]
            )
            for key, value in r["error_rad"].items():
                self.assertAlmostEqual(
                    np.mean([x[key] for x in r["folds"].values()]), value, places=13
                )
            for key, v in r["comparisons"].items():
                self.assertEqual(v["worse"] + v["improved"] + v["tied"], 19)
                self.assertEqual(
                    v["threshold"],
                    v["error_reduction_percent"] >= 1 and v["improved"] >= 15,
                )
        for k, r in result("retrieval").items():
            self.assertEqual(r["summary"]["n"], d["heldout_pairs"])
            for path in ["stream", "saved"]:
                self.assertLessEqual(
                    r["summary"][path + "_neighbor_changes"],
                    r["summary"][path + "_chosen_either"],
                )


if __name__ == "__main__":
    unittest.main()
