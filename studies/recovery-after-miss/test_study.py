import csv
import json
import unittest
import score
import pilot


def blank():
    with (score.ROOT/"pilot.csv").open() as f:
        return list(csv.DictReader(f))


def synthetic():
    rows = blank()
    for r in rows:
        aim = r["policy"] == "reaim"
        r.update(clip="fake-" + r["order"], first="fail", retry="na" if r["policy"]=="reset"
            else "pass" if aim else "fail", elapsed_s="6", observe_s="0.5" if aim else "0",
            assists="0", assist_s="0", incident="0", error_x_mm="3" if aim else "",
            error_z_mm="-4" if aim else "")
    return rows


class Tests(unittest.TestCase):
    def test_archive(self):
        observed = score.audit(score.ROOT / "trials.csv")
        self.assertEqual(observed, json.loads((score.ROOT / "summary.json").read_text()))
        self.assertEqual(observed["common_misses"]["n"], 30)
        self.assertEqual(observed["builtin"]["base"]["5"]["recovered"], 39)
        self.assertEqual(observed["jolt"]["base"]["30"]["done"], 60)

    def test_grid(self):
        design = list(score.cases())
        self.assertEqual(len(set((c["mu"], c["yaw"], c["x"], c["z"]) for c in design)), 84)

    def test_clock(self):
        self.assertEqual(score.account(84,48,36,"5")["seconds"],84*(2.5+3)+36*3)
        self.assertEqual(score.account(84,48,0,"reset")["reset_labor_usd"], 3)
        self.assertEqual(score.account(84,48,12,"repeat")["jobs_h"],300)

    def test_pilot_blank(self):
        self.assertEqual(pilot.report(blank())["run"], 0)

    def test_pilot_filled(self):
        result = pilot.report(synthetic())
        self.assertEqual(result["reaim_vs_reset"]["gained"],24)
        self.assertEqual(result["summary"]["reaim"]["pooled_axis_rmse_mm"],3.54)
        self.assertEqual(result["summary"]["repeat"]["lifts"],0)

    def test_pilot_invalid(self):
        for err in ({"clip":""},{"observe_s":"nan"},{"incident":"1","notes":"stop"},
                    {"assists":"1"},{"elapsed_s":"-1"},{"first":"pass","retry":"pass"}):
            rows = synthetic()
            rows[0].update(err)
            with self.assertRaises(ValueError):
                pilot.report(rows)

    def test_partial_stop(self):
        r = blank()
        r[0] = synthetic()[0]
        r[0].update(incident="1", notes="stop")
        self.assertTrue(pilot.report(r)["status"].startswith("Stopped"))


if __name__ == "__main__":
    unittest.main()
