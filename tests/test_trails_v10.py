"""Small independent enumerations plus scan and browser data checks."""
from itertools import permutations
import csv
import json
import unittest
import numpy as np

from src import trails_v10 as t
from src import check_shapes_v10 as extra


class TestTrails(unittest.TestCase):
    def test_linkage_disjoint_and_left_to_right(self):
        boxes = np.array([[0,1,8,9],[12,0,8,10],[22,2,9,9],[23,60,9,8],[55,60,8,9]])
        self.assertEqual(t.chains(boxes),[[0,1,2],[3,4]])
        ids = np.array([0,0,0,1,1])
        self.assertEqual(t.windows(ids,2).tolist(), [0,1,3])
        self.assertEqual(t.windows(ids,3).tolist(), [0])
        self.assertFalse(len(t.windows(ids,8)))
        self.assertEqual(t.chains(np.empty((0,4))),[])

    def test_circular_order_no_reflection(self):
        orders = t.cycles(np.arange(17)[None],4)[0]
        np.testing.assert_array_equal(orders[16],[16,0,1,2])
        np.testing.assert_array_equal(orders[17],[0,16,15,14])
        self.assertEqual(len(np.unique(orders,axis=0)),34)

    def test_abstain_low_or_tied(self):
        s = np.array([[.8,.78,.2],[.5,.1,.2],[.5,.7,.95]])
        np.testing.assert_array_equal(t.classify(s,.7,.04), [-1,-1,2])

    def test_expectation_vs_exact_reorderings(self):
        labels = [0,1,0,2,-1]
        for k in [2,3]:
            rows = t.pattern_counts(np.zeros(len(labels),int),np.array(labels),k)
            chosen = next(r for r in rows if r['columns']==list(range(1,k+1)))
            direct = [sum(p[i:i+k]==tuple(range(k)) for i in range(len(p)-k+1))
                      for p in permutations(labels)]
            self.assertAlmostEqual(chosen['expected'],np.mean(direct))
            self.assertEqual(chosen['count'],direct[0])

    def test_pruned_maxima_vs_all(self):
        rng = np.random.default_rng(108)
        for sim in [rng.random((75,17),dtype='f'),-rng.random((75,17),dtype='f')]:
            starts = np.arange(72)
            orders = t.cycles(rng.random((3,17)).argsort(axis=1),4)
            ref = [[max(sim[s+np.arange(4),p].mean() for s in starts) for p in order]
                   for order in orders]
            np.testing.assert_allclose(t.max_search(sim,starts,orders,chunk=5),ref,atol=1e-6)

    def test_competitive_orders_vs_direct(self):
        sim = np.random.default_rng(17).random((8,17))
        d = np.zeros((8,6),int)
        d[4:,1] = 1
        ok = np.ones(8,bool)
        ok[:4] = False
        rivals = t.rival_orders(d,sim,ok,3,.75)
        direct = [tuple(x+1 for x in p) for p in permutations(range(17),3)
                  if max(sim[i+np.arange(3),p].mean() for i in (4,5))>=.75-1e-6]
        self.assertEqual(rivals,direct)

    def test_cycle_union_probability_vs_permutations(self):
        for orders in [[(1,2),(1,3)], [(2,3,4),(1,2,3),(4,5,1)], [(1,2,3),(1,2,3,4)]]:
            hits = []
            for p in permutations(range(1,6)):
                cyc = p+p
                hits.append(any(cyc[i:i+len(w)] in (w,w[::-1]) for i in range(5) for w in orders))
            self.assertAlmostEqual(t.exact_probability(orders,n=5),np.mean(hits))

    def test_saved_search_replays_on_s047(self):
        if not (t.ROOT / "data/scans/S115.jpg").exists():
            self.skipTest("Raw Yale scans (data/scans/) excluded from GitHub export")
        refs, boxes = t.reference()
        saved = json.loads((t.OUT/'results.json').read_text())
        self.assertEqual(boxes,saved['reference_boxes'])
        self.assertEqual(t.calibrate(refs)['correct'],46)
        candidates,feat = t.components(t.read("S047"))
        match = saved['query']['17 1 2 3']['best']
        idx = [np.flatnonzero((candidates==box).all(axis=1))[0] for box in match['boxes']]
        self.assertTrue(any(idx==row[j:j+4] for row in t.chains(candidates) for j in range(len(row)-3)))
        sim = t.scores(feat[idx],refs)
        np.testing.assert_array_equal(sim.argmax(1)+1,[17,1,2,3])
        np.testing.assert_allclose(sim.max(1),match['scores'],atol=1e-5)
        self.assertEqual(extra.arc_check()['rank17'],6)
        self.assertAlmostEqual(extra.conditional(), 7/26)

    def test_coverage_and_browser_index(self):
        with (t.OUT/'coverage.csv').open() as f:
            rows = list(csv.DictReader(f))
        inv = t.inventory() if (t.ROOT / 'data/scans').is_dir() else json.loads((t.ROOT / 'data/manifest.json').read_text())['scans']
        self.assertEqual([r['scan'] for r in rows],[m['scan_id'] for m in inv])
        self.assertEqual(sum(int(r['in_main_test']) for r in rows),204)
        viewer = json.loads((t.OUT/'viewer.js').read_text().split(' = ')[1].strip().rstrip(';'))
        retained = np.array(viewer['retained'])
        self.assertEqual(len(retained),65382)
        self.assertFalse(np.any(retained[:,1]==115))
        self.assertEqual(len(np.unique(retained[:,0])),len(retained))
        agreed = json.loads((t.OUT/'agreed.js').read_text().split('Set(')[1].split(')')[0])
        ok = np.isin(retained[:,0],agreed)
        pair = ((np.diff(retained[:,0])==1) & (np.diff(retained[:,2])==0)
                & (retained[:-1,7]==1) & (retained[1:,7]==2))
        self.assertEqual(pair.sum(),1238)
        self.assertEqual((pair & ok[:-1] & ok[1:]).sum(),140)


if __name__ == '__main__':
    unittest.main()
