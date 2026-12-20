import copy
import unittest
import xml.etree.ElementTree as ET
from scripts import progress


class Progress(unittest.TestCase):
    def setUp(self):
        self.data = progress.load()

    def test_generated_outputs(self):
        for path, body in progress.outputs(progress.validate(*self.data)).items():
            self.assertEqual(path.read_text(encoding="utf-8"), body, path)

    def test_svgs_are_well_formed(self):
        # GitHub renders README images as XML, so a single duplicate attribute blanks the chart.
        for path, body in progress.outputs(progress.validate(*self.data)).items():
            if path.suffix == ".svg":
                ET.fromstring(body)
        for spec in progress.MEET:
            ET.fromstring(progress.panel_svg(progress.validate(*self.data), spec))

    def test_records_only_improve(self):
        for s in progress.validate(*self.data)["series"]:
            best, sign = None, 1 if s["better"] == "lower" else -1
            for p in s["points"]:
                if p["record"]:
                    # An exact bound improves on the same value with an o(1) slack.
                    key = (sign * p["value"], int(p["slack"]))
                    if best is not None:
                        self.assertLess(key, best, p["id"])
                    best = key

    def test_conditional_never_a_record(self):
        for s in progress.validate(*self.data)["series"]:
            for p in s["points"]:
                if p["conditional"]:
                    self.assertFalse(p["record"], p["id"])

    def test_exact_bound_beats_slack_tie(self):
        pts = {p["id"]: p for p in progress.series(progress.validate(*self.data), "r4t-lower")}
        self.assertTrue(pts["chen-log"]["record"])
        self.assertFalse(pts["lin-zhang"]["record"])
        self.assertTrue(pts["shangguan"]["record"])
        self.assertFalse(pts["chen"]["record"])

    def test_meeting(self):
        data = progress.validate(*self.data)
        status = {s["id"]: progress.meet_status(data, s) for s in progress.MEET}
        self.assertFalse(status["diagonal"]["met"])
        self.assertFalse(status["r3t"]["met"])
        self.assertTrue(status["r4t"]["met"])
        self.assertEqual(status["r4t"]["met_at"]["id"], "shangguan")

    def test_labels_never_overstate(self):
        for p in self.data[0]["series"][0]["points"]:
            self.assertGreaterEqual(float(progress.up4(p["value"])), p["value"])

    def test_unknown_result(self):
        data = copy.deepcopy(self.data)
        data[0]["series"][0]["points"][0]["ref"] = "missing"
        with self.assertRaises(ValueError):
            progress.validate(*data)

    def test_first_after_cited_version(self):
        data = copy.deepcopy(self.data)
        p = next(p for p in data[0]["series"][0]["points"] if p["ref"] == "lu-wang")
        p["first"] = "2026-09-14"
        with self.assertRaises(ValueError):
            progress.validate(*data)

    def test_wrong_series(self):
        data = copy.deepcopy(self.data)
        data[0]["series"][0]["points"].append(dict(data[0]["series"][1]["points"][0], first="2026-12-20"))
        with self.assertRaises(ValueError):
            progress.validate(*data)

    def test_out_of_order(self):
        data = copy.deepcopy(self.data)
        pts = data[0]["series"][0]["points"]
        pts[1], pts[2] = pts[2], pts[1]
        with self.assertRaises(ValueError):
            progress.validate(*data)


if __name__ == "__main__":
    unittest.main()
