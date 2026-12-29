"""Local pixel search and S138 order diagnostics."""
import json
import unittest

from src import isolated_v10 as iso
from PIL import Image
import numpy as np


class TestIsolated(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = json.loads((iso.OUT / "results.json").read_text())
        if iso.SOURCE.exists():
            _, masks, cls.sources = iso.templates()
            cls.sizes = np.array([a.shape[::-1] for a in masks]).reshape(4,17,2)
        else:
            cls.sources = None
            cls.sizes = None

    def test_isolation_and_distinct_components(self):
        g = np.full((90,90), 215., np.float32)
        g[16:27,17:19] = 55
        g[25:27,17:27] = 55
        self.assertEqual([b for b,_ in iso.components(g)], [(17,16,10,11,6)])
        g[27,31] = 55
        self.assertEqual([b for b,_ in iso.components(g)], [(17,16,10,11,3)])
        g[27,29] = 55
        self.assertFalse(list(iso.components(g)))

    def test_source_detection_and_discrimination(self):
        if self.sources is None:
            self.skipTest('Raw Yale scans (data/scans/) excluded from GitHub export')
        c = iso.calibrate(self.sources, self.sizes)
        self.assertEqual(sum(r["rank"] == 1 for r in c), 54)
        self.assertEqual(sum(r["rank"] <= 3 for r in c), 64)
        a = iso.positive_control(self.sources, self.sizes)
        self.assertEqual(a, self.r["source_detection"])
        self.assertEqual(sum(r["halo"] >= 3 for r in a), 20)
        self.assertEqual(sum(r["halo"] == 6 for r in a), 16)

    def test_overlap_cases(self):
        self.assertEqual(iso.overlap((0,0,5,8),(2,0,5,8)),3/7)
        self.assertEqual(iso.overlap((0,0,5,8),(5,0,5,8)),0)

    def test_circular_order_and_omission(self):
        s = np.zeros((4,7))
        s[np.arange(4),[1,0,6,5]] = 1
        self.assertEqual(iso.sequence_check(s, 200)["best_path"], [2,1,7,6])
        self.assertEqual(iso.sequence_check(s, 200, omit=1)["best_path"], [2,7,6])
        self.assertEqual(iso.sequence_check(s*0, 200)["upper_p"], 1.)

    def test_search_coverage(self):
        all_ids = {p.stem for p in iso.SCAN.glob('S[0-9][0-9][0-9].jpg')} if iso.SCAN.is_dir() else set(self.r['scans']) | {'S115'}
        self.assertEqual(set(self.r["scans"]), all_ids - {"S115"})
        self.assertEqual(self.r["counts"], {"3":14115,"6":1443})
        self.assertTrue(all(v["6"]<=v["3"] for v in self.r["scans"].values()))
        for p in self.r["profiles"]:
            for hits in p["hits"].values():
                self.assertEqual(len({h["scan"] for h in hits["best"]}),10)
                self.assertNotIn("S115",[h["scan"] for h in hits["best"]])

    def test_margin_and_plate_files(self):
        if self.sources is not None:
            result = iso.page_best(iso.SCAN / 'S138.jpg',self.sources,self.sizes)
            self.assertEqual(result[3]["best"][6], self.r["profiles"][6]["hits"]["3"]["best"][0])
            self.assertEqual(result[3]["best"][6]["box"], [130,735,20,33])
            s = iso.s138_report(self.sources, self.sizes)["variants"]["20"]
            self.assertEqual(s["winners"],self.r["S138"]["variants"]["20"]["winners"])
            self.assertEqual(s["order"]["upper_p"],.0511)
            self.assertEqual(s["omit_discovery_hit"]["upper_p"],.267)
        for name in ("contact.png","S138.png"):
            with Image.open(iso.OUT / name) as im:
                self.assertGreater(float(np.std(im.convert("L"))),20.)
