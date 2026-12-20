import copy
import unittest
from scripts import progress


class Progress(unittest.TestCase):
    def setUp(self):
        self.data = progress.load()

    def test_generated_outputs(self):
        for path, body in progress.outputs(progress.validate(*self.data)).items():
            self.assertEqual(path.read_text(encoding="utf-8"), body, path)

    def test_records_only_improve(self):
        for s in progress.validate(*self.data)["series"]:
            best = None
            for p in s["points"]:
                if p["record"]:
                    if best is not None:
                        self.assertTrue(p["value"] < best if s["better"] == "lower" else p["value"] > best, p["id"])
                    best = p["value"]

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
