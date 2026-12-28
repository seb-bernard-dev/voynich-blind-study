import csv
from itertools import product
import json
import unittest

from src import sequence_memory_v9 as sm


class TestMemory(unittest.TestCase):
    def test_counts_stop_at_token_edges(self):
        self.assertEqual(sm.counts([{"text":"abcd"},{"text":"efg"}],3), {"abc":1,"bcd":1,"efg":1})

    def test_pair_scores_and_swap(self):
        x, y = {"x":3}, {"y":4}
        self.assertEqual(sm.advantage(x,x,y,y),1)
        self.assertEqual(sm.advantage(x,y,y,x),-1)
        self.assertEqual(sm.advantage(x,y,y,y),0)
        self.assertEqual(sm.cosine({},y),0)

    def test_folio_sign_flip(self):
        for v in [[1,2,0,-1],[1,1,1],[0,0]]:
            brute = [sum(a*b for a,b in zip(v,u)) for u in product([-1,1], repeat=len(v))]
            self.assertEqual(sm.sign_flip(v), sum(r >= sum(v) for r in brute)/len(brute))

    def test_bbox_boundary(self):
        w = dict(bbox=[1,2,3,4])
        self.assertTrue(sm.intersects(w,dict(x=1,y=2)))
        self.assertFalse(sm.intersects(w,dict(x=4,y=2)))
        self.assertFalse(sm.intersects(w,dict(x=1,y=6)))
        self.assertTrue(sm.intersects(w,dict(x=4,y=2),1))

    def test_geometry_and_order(self):
        rows = [sm.Row(i,20+32*i,20,810,[]) for i in range(4)]
        self.assertEqual(len(list(sm.horizontal(rows))),6)
        self.assertEqual(list(sm.vertical(rows)),[rows])
        rows[1].top = 21
        self.assertEqual(list(sm.vertical(rows)),[])
        self.assertEqual(len(list(sm.horizontal(rows))),5)

    def test_source_replay(self):
        result = sm.study()
        saved = json.loads((sm.OUT/"results.json").read_text())
        self.assertEqual(result["source_sha256"],saved["source_sha256"])
        for task in ("horizontal","vertical"):
            trials = [q for q in result["check_trials"] if q["task"] == task]
            self.assertTrue(all("S184"<=q["scan"]<="S206" for q in trials))
            self.assertEqual(len(trials),saved["v3"]["check"][task]["comparisons"])
            self.assertEqual(sum(q["delta"]>1e-10 for q in trials),saved["v3"]["check"][task]["wins"])
        self.assertEqual(result["v3"]["check"]["horizontal"]["two_test_p"],.0068359375)
        self.assertEqual(result["v3"]["check"]["margin_exclude_32"]["wins"],544)
        starts = result["v4_openers"]
        self.assertEqual(starts["recorded"].total(),1342)
        self.assertEqual(starts["omit_boxes"].total(),1341)
        self.assertEqual(starts["omit_fragments"].total(),1156)
        for k in ("gt","kg","ak"):
            self.assertGreater(starts["recorded"][k],0)
            self.assertEqual(starts["omit_boxes"][k],0)
            self.assertEqual(starts["omit_fragments"][k],0)
        self.assertEqual(starts,saved["v4_openers"])

    def test_flag_list(self):
        with (sm.OUT/"flagged_tokens.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len({r["word_id"] for r in rows}),186)
        self.assertEqual(len({(r["scan"],r["mark"]) for r in rows}),182)
        self.assertTrue(all(r["position_zero_based"]=="0" for r in rows))
        self.assertEqual(sum(r["v4_text"]=="gt" for r in rows),21)
        self.assertEqual(sum(r["v4_text"]=="kg" for r in rows),13)
        for r in rows:
            for coord,size in (("x","width"),("y","height")):
                self.assertTrue(0<=int(r["star_"+coord])-int(r[coord])<int(r[size]))


if __name__ == "__main__":
    unittest.main()
