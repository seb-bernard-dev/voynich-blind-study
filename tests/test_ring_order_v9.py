"""Small controls for the ring comparison plus a fresh scan replay."""
import json
import unittest
from itertools import product

import numpy as np

from src import ring_order_v9 as ring


class TestRing(unittest.TestCase):
    def test_polar_axes(self):
        y, x = np.mgrid[0:200, 0:200]
        img = (x+10*y).astype(float)
        band = ring.unwrap(img, radius=40, center=(100, 100))
        np.testing.assert_allclose(band[50, ::ring.N//4], [700, 1140, 1500, 1060])
        self.assertLess(band[49, 0], band[50, 0])

    def test_repetition_is_invariant_to_start_and_reversal(self):
        f = np.tile(np.eye(5), (4, 1))
        for a in (f, f[::-1], np.roll(f, 3, axis=0)):
            scores = ring.lag_scores(a @ a.T)
            self.assertEqual(np.flatnonzero(scores).tolist(), [4, 9])
            out = ring.phase_check(a @ a.T, 3, 5)
            self.assertEqual(out["first"], 20)
            self.assertEqual(out["at_least_as_good"], 1)

    def test_all_equal_shapes_have_no_preferred_alignment(self):
        sim = np.ones((12, 12))
        phase = ring.phase_check(sim, 1, 3)
        self.assertEqual(phase["first"], 0)
        self.assertEqual(phase["at_least_as_good"], 27)
        self.assertEqual(set(ring.max_shuffle(sim, trials=11)["adjusted"].values()), {1.})

    def test_exact_comparison_against_direct_rolls(self):
        x = np.random.default_rng(103).random((16, 20))
        sim = x @ x.T
        perm = np.roll(np.arange(16), -5).reshape(4,4)
        values = []
        for starts in product(range(4), repeat=3):
            rows = [np.roll(r, -k) for r, k in zip(perm, (0,*starts))]
            values.append(np.mean([sim[r,s].mean() for i,r in enumerate(rows) for s in rows[:i]]))
        answer = ring.phase_check(sim, 5, 4)
        self.assertAlmostEqual(answer["aligned"],values[0])
        self.assertEqual(answer["at_least_as_good"],sum(v>=values[0] for v in values))

    def test_scan_and_export(self):
        if not ring.SOURCE.exists():
            self.skipTest('Raw Yale scans (data/scans/) excluded from GitHub export')
        out = ring.run()
        saved = json.loads((ring.OUT/"results.json").read_text())
        display = json.loads((ring.OUT/"viewer.js").read_text().split(" = ",1)[1].strip().rstrip(";"))
        self.assertEqual(out["points"],display["points"])
        self.assertEqual(out["offset"],58)
        self.assertEqual(len(out["points"]),68)
        self.assertEqual([s["lag"] for s in out["scores"][:2]], [34,17])
        self.assertEqual(out["alignment"]["at_least_as_good"],1)
        self.assertEqual(out["alignment"]["first"],38)
        self.assertEqual(out["quarter_turn"]["unambiguous_agreements"],23)
        self.assertEqual(len(out["automatic"]),35)
        self.assertEqual(len(out["measurement_variants"]),8)
        for v in out["measurement_variants"]:
            self.assertEqual({p["lag"] for p in v["top"]},{17,34})
        for data in (display,saved):
            self.assertEqual(out["alignment"]["position_ranks"],data["alignment"]["position_ranks"])
            np.testing.assert_allclose([s["similarity"] for s in out["scores"]],
                                       [s["similarity"] for s in data["scores"]])


if __name__ == "__main__":
    unittest.main()
