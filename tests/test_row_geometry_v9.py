"""Checks for the row spacing analysis."""
from itertools import product
import json
import unittest

import numpy as np
from PIL import Image

from src import row_geometry_v9 as rg


class TestRowGeometry(unittest.TestCase):
    def test_synthetic_gaps_ties_unmatched(self):
        peaks = np.array([100, 140, 170, 240, 270])
        heights = np.array([132, 147, 197, 262])
        index, valid, score = rg.match_rows(peaks, heights)
        self.assertEqual(index.tolist(), [1, 1, 2, 4])
        self.assertEqual(valid.tolist(), [True, True, False, False])
        self.assertEqual(score.tolist(), [10, 10, 0, 0])
        self.assertEqual(rg.match_rows(peaks, np.array([162]))[2][0], -30)
        self.assertFalse(rg.match_rows(peaks, np.array([162]), reject_large=True)[1][0])

    def test_constellation_shifts_as_a_group(self):
        peaks = np.arange(125, 1590, 32)
        peaks[4] += 5
        targets = np.array([180, 233, 1499])
        values, rows = rg.page_scores(peaks, targets)
        self.assertEqual(values[0], sum(r["score"] for r in rows))
        for k in [0, 1, 200, 1319]:
            y = 180+(targets-180+k) % 1320
            self.assertEqual(values[k], rg.match_rows(peaks, y)[2].sum())

    def test_exact_tail_with_negative_values(self):
        a = [np.array([3, -3, 2]), np.array([-1, 1, -1, 2]), np.array([0, 4, -2])]
        totals = [sum(v) for v in product(*a)]
        result = rg.exact_tail(a)
        self.assertAlmostEqual(result["p_upper"], sum(t >= 2 for t in totals)/len(totals))
        self.assertAlmostEqual(result["expected_sum_px"], np.mean(totals))

    def test_crop_isolated_from_margin(self):
        if not (rg.ROOT / "data/scans/S200.jpg").exists():
            self.skipTest("Raw Yale scans excluded from GitHub export (fetch MS 408 from Yale)")
        with Image.open(rg.ROOT / "data/scans/S200.jpg") as im:
            x = int(rg.read_marks()["S200"][:, 0].max()) + 38
            peaks = rg.row_peaks(im, x)
            im.paste((0, 0, 0), (0, 0, x, im.height))
            np.testing.assert_equal(peaks, rg.row_peaks(im, x))

    def test_study_outputs(self):
        report = rg.study() if (rg.ROOT / "data/scans/S184.jpg").exists() else json.loads((rg.OUT / "results.json").read_text())
        primary = report["check"]["primary"]
        self.assertEqual((primary["targets"], primary["matches"]), (96, 95))
        self.assertEqual(primary["sum_px"], 250)
        self.assertEqual(primary["pages_positive"], 9)
        self.assertAlmostEqual(primary["p_upper"], .0007359183)
        self.assertAlmostEqual(primary["paired_leaf_p_upper"], .0020793329)
        self.assertEqual(report["exploratory_row_control"]["positive_rows"], 185)
        self.assertNotIn("p_upper", report["exploration"]["primary"])
        self.assertEqual(report, json.loads((rg.OUT / "results.json").read_text()))
        self.assertEqual(rg.viewer_data(report["pages"]), (rg.OUT / "rows.js").read_text())


if __name__ == "__main__":
    unittest.main()
