import csv
import json
import unittest

import numpy as np

from src import reference_audit_v10 as audit


class TestReferenceAudit(unittest.TestCase):
    def test_reference_polar_coordinates(self):
        points = audit.reference()
        self.assertEqual(len(points),68)
        self.assertEqual(points[0],2638)
        np.testing.assert_allclose(audit.project([0,768,1536,2304]),
                                   [[916,286],[1402,772],[916,1258],[430,772]])
        self.assertEqual([audit.tag(k) for k in (0,16,17,67)],["A1","A17","B1","D17"])

    def test_bounds_and_overlapping_boxes(self):
        records = [("one",[916,286,1,1],"h","top"),
                   ("exclusive",[915,285,1,1],"bad","top"),
                   ("merged",[916,286,600,600],"x","top")]
        summary, rows, links = audit.coverage(records,[0,768,1536,2304])
        self.assertEqual(summary["positions_hit"],2)
        self.assertEqual(rows[1]["covered"],[])
        self.assertEqual(len(links[0]),2)
        self.assertEqual(summary["multi_center_boxes"],1)
        self.assertEqual(summary["one_to_one"],0)

    def test_midpoint_windows_partition_circle(self):
        array = np.arange(audit.N)[None,:]
        data = np.concatenate(list(audit.bounded_tiles(array,audit.reference())),axis=1)[0]
        np.testing.assert_array_equal(np.sort(data),np.arange(audit.N))

    def test_excludes_held_out_row(self):
        same = np.tile(np.eye(17),(4,4))
        for i in range(4):
            same[17*i:17*i+17,17*i:17*i+17] = 10*np.roll(np.eye(17),1,axis=1)
        self.assertEqual(audit.classify(same)["first"],68)
        self.assertEqual(audit.classify(np.eye(68))["first"],0)
        self.assertEqual(audit.classify(np.eye(68))["top3"],0)

    def test_direction_descriptor(self):
        with self.assertRaises(ValueError):
            audit.directions(np.zeros((40,40)))
        p = np.zeros((45,45))
        p[10:30,14:16]=1
        a=audit.directions(p)
        self.assertAlmostEqual(float(np.linalg.norm(a)),1,places=7)
        self.assertLess(float(a@audit.directions(p.T)),.8)

    def test_published_results(self):
        saved = json.loads((audit.OUTPUT/"results.json").read_text())
        result = audit.study() if audit.SOURCE.exists() else saved
        self.assertEqual(result["labels"],saved["labels"])
        self.assertEqual(result["shape"]["first"],54)
        self.assertEqual(result["shape"]["top3"],65)
        self.assertEqual(result["shape"]["confusion"],saved["shape"]["confusion"])
        self.assertEqual(result["agreement"]["pixel_first"],38)
        self.assertEqual(result["agreement"]["agree_correct"],34)
        self.assertEqual(result["labels"]["v4"]["summary"]["positions_hit"],24)
        self.assertEqual(result["labels"]["radicals"]["summary"]["comparable_pairs"],16)
        with (audit.OUTPUT/"groups.csv").open() as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),68)
        self.assertEqual([r["v4_labels"] for r in rows[13::17]],["ahkkn","bbbkhk","akrall","kk"])


if __name__ == "__main__":
    unittest.main()
