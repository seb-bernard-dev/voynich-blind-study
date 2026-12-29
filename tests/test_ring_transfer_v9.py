"""Verify circular searches against direct indexing and the two saved scans."""
import json
import unittest

import numpy as np

from src import ring_transfer_v9 as transfer


class TestRingTransfer(unittest.TestCase):
    def test_search_checks_both_directions_and_wraps(self):
        sim = np.eye(5)
        windows = transfer.paths(sim, length=5)
        self.assertEqual(windows.shape, (10, 5, 5))
        np.testing.assert_array_equal(windows[0], sim)
        np.testing.assert_array_equal(windows[5], sim[[0, 4, 3, 2, 1]])
        orders = np.array([[0, 1, 2, 3, 4], [0, 4, 3, 2, 1], [0, 2, 1, 3, 4]])
        winner, scores = transfer.score_search(windows, orders)
        direct = [max(np.mean(w[np.arange(5), p]) for w in windows) for p in orders]
        self.assertEqual(winner, 0)
        np.testing.assert_allclose(scores, direct)

    def test_scan_replay(self):
        if not transfer.rings.SOURCE.exists():
            self.skipTest('Raw Yale scans (data/scans/) excluded from GitHub export')
        saved = json.loads((transfer.rings.OUT / "transfer.json").read_text())
        current = transfer.run()
        self.assertEqual(current["S129"]["paths"], 2824)
        self.assertGreater(current["S129"]["upper_p"], 0.5)
        self.assertLess(current["source_control"]["upper_p"], 0.001)
        for target, result in current.items():
            self.assertEqual(len(set(result["selected"]["indices"])), 17)
            self.assertEqual(result["selected"], saved[target]["selected"])
            for key in ("best", "null_median", "null_q95", "upper_p"):
                self.assertAlmostEqual(result[key], saved[target][key], places=5)


if __name__ == "__main__":
    unittest.main()
