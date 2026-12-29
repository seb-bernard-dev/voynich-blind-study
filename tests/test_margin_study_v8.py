"""Independent small-case and artifact checks for the margin study."""
from collections import Counter, defaultdict
from itertools import product
import json
import math
import unittest

import numpy as np
from PIL import Image

from src import margin_study_v8 as ms


class TestCombinatorics(unittest.TestCase):
    def test_every_short_binary_string(self):
        for n in range(1, 10):
            totals, ends = defaultdict(Counter), defaultdict(Counter)
            for s in product((0, 1), repeat=n):
                flips = sum(a ^ b for a, b in zip(s, s[1:]))
                red = sum(s)
                totals[red][flips] += 1
                ends[red, s[0], s[-1]][flips] += 1
            for red, hist in totals.items():
                self.assertEqual(ms.change_distribution(red, n-red), hist)
                self.assertEqual(sum(hist.values()), math.comb(n, red))
            for (red, first, last), hist in ends.items():
                self.assertEqual(ms.change_distribution(red, n-red, first, last), hist)
                if n > 1:
                    interior = red-first-last
                    example = [first]+[1]*interior+[0]*(n-2-interior)+[last]
                    self.assertEqual(ms.ceiling(example), max(hist))

    def test_neighbor_rule_and_page_boundaries(self):
        result = ms.sequence_test([[0, 0, 0, 1], [1, 0, 1]])
        self.assertEqual(result["pairs"], 5)
        self.assertEqual(result["totals"]["observed"], 3)
        self.assertEqual(result["masked"], dict(attempted=2, correct=1, abstained=1))
        self.assertEqual(result["endpoints"]["upper_p"], 1.)

    def test_joint_permutation_tail_against_enumeration(self):
        sequences = [[0, 1, 0, 1], [1, 0, 1, 0, 0]]
        a, b = [[s for s in product((0, 1), repeat=len(t)) if sum(s) == sum(t)] for t in sequences]
        scores = [ms.changes(x)+ms.changes(y) for x in a for y in b]
        ans = ms.sequence_test(sequences)["totals"]
        self.assertAlmostEqual(ans["upper_p"], sum(z >= 6 for z in scores)/len(scores))
        self.assertAlmostEqual(ans["expected"], sum(scores)/len(scores))

    def test_exact_sign_flips_including_ties(self):
        for d in [[0, 0, 0], [.2, .5, -.2, 0], [1, -2, 7, -3, 1], [1]*6]:
            values = [sum(x*y for x, y in zip(d, signs)) for signs in product((-1, 1), repeat=len(d))]
            expected = sum(abs(v)+1e-9 >= abs(sum(d)) for v in values)/len(values)
            self.assertAlmostEqual(ms.sign_flip(d)["two_sided_p"], expected)


class TestPixels(unittest.TestCase):
    def test_neutral_and_red_patch(self):
        im = Image.new("RGB", (100, 100), (180, 170, 167))
        self.assertEqual(ms.color_measures(im, 50, 50)["excess"], 0)
        im.paste((146, 94, 88), (42, 42, 59, 59))
        self.assertEqual(ms.color_measures(im, 50, 50), dict(excess=42, outer_fraction=0))

    def test_no_margin_leakage(self):
        if not (ms.DATA / "scans/S199.jpg").exists():
            self.skipTest("Raw Yale scans (data/scans/) excluded from GitHub export")
        with Image.open(ms.DATA / "scans/S199.jpg") as im:
            expected = ms.traces(im)
            changed = im.copy()
            changed.paste((0, 0, 0), (0, 0, int(im.width*.37), im.height))
            changed.paste((0, 0, 0), (int(im.width*.88), 0, im.width, im.height))
            np.testing.assert_array_equal(ms.traces(changed), expected)

    def test_shift_wraps_target_set_and_rejects_ties(self):
        scores = np.array([0, 1, 3, 2, 2, 2, 3, 3, 1, 5, 4])
        expected = []
        for k in range(9):
            positions = [(p+k-1) % 9+1 for p in (1, 5, 9)]
            expected.append(sum(scores[p] > max(scores[p-1], scores[p+1]) for p in positions))
        np.testing.assert_array_equal(ms.shift_wins(scores, [1, 5, 9], 1, 10, 1), expected)


class TestStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = ms.study() if (ms.ROOT / "2002046.pdf").exists() else json.loads((ms.DATA / "v8/results.json").read_text())

    def test_published_counts_and_source_consistency(self):
        report = self.report
        self.assertEqual(len(report["pages"]), 24)
        self.assertEqual(len(report["joins"]), 22)
        self.assertEqual(sum(j["gap"] for j in report["joins"]), 1)
        self.assertEqual(sum(j["change"] for j in report["joins"]), 11)
        self.assertEqual(sum(p.get("changes", 0) for p in report["pages"].values()), 285)
        self.assertEqual(report["order"]["marks"], 324)
        self.assertEqual(report["order"]["at_ceiling"], 23)
        self.assertEqual(report["order"]["perfect"], 16)
        self.assertEqual(report["order"]["masked"], dict(attempted=253, correct=251, abstained=25))
        self.assertEqual(report["without_tiny"]["marks"], 323)
        self.assertEqual(report["optical"]["12"]["agreements"], 313)

    def test_held_out_score(self):
        check = self.report["text"]["check"]
        self.assertEqual(check["targets"], 96)
        self.assertEqual(check["combined"]["observed"], 34)
        self.assertAlmostEqual(check["combined"]["expected"], 33.562879, places=5)
        self.assertAlmostEqual(check["combined"]["upper_p"], .50041136, places=6)
        self.assertNotIn("upper_p", self.report["text"]["exploration"]["combined"])

    def test_gray_audit_includes_misses_and_unmatched_candidates(self):
        self.assertEqual(self.report["gray"], dict(peaks=1967, matches=312, to_review=76, missed_red=0))
        marks = [dict(x=100, y=200), dict(x=120, y=300)]
        peaks = [(100, 216, .2), (106, 252, .13), (400, 490, .2), (410, 190, .32)]
        result = ms.gray_audit(peaks, marks)
        self.assertEqual(result["missed"], [2])
        self.assertEqual(result["review"], [[106, 252, .13], [410, 190, .32]])
        self.assertEqual(ms.gray_audit(peaks, [])["review"], [[410, 190, .32]])

    def test_export_tracks_recomputation(self):
        saved = json.loads((ms.OUT / "results.json").read_text())
        self.assertEqual(saved["order"], self.report["order"])
        self.assertEqual(saved["optical"], self.report["optical"])
        self.assertEqual(ms.viewer_data(self.report), (ms.OUT / "viewer.js").read_text())
        for sid, page in self.report["pages"].items():
            self.assertEqual(saved["pages"][sid]["sha256"], page["sha256"])
            self.assertEqual(saved["pages"][sid]["byte_offset"], page["byte_offset"])
            for m in page["marks"]:
                if "score" in m:
                    self.assertEqual(m["win"], m["score"] > max(m["above"], m["below"]))


if __name__ == "__main__":
    unittest.main()
