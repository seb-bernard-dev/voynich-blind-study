"""Verify circular search against explicit enumeration and source data."""
import json
import unittest

from src import circles_v10 as c
import numpy as np


class CircleTest(unittest.TestCase):
    def test_rolling_search_agrees_with_enumeration(self):
        rng=np.random.default_rng(342)
        records=[dict(scan=s) for s in ("A","A","B")]
        orders=c.shuffles(3)
        segments=[]
        for i,n in enumerate((22,19,26)):
            x=rng.random((n,17))
            valid=np.ones(n,bool)
            valid[i]=False
            for sign in (1,-1):
                segments.append((i,sign,x[::sign],valid[::sign]))
        scans,scores,choices=c.search(records,segments,orders)
        self.assertEqual(scans,["A","B"])
        for k,score in scores.items():
            d=np.arange(k)
            for column,sid in enumerate(scans):
                for trial,order in enumerate(orders):
                    best=-1
                    for i,sign,x,valid in segments:
                        if records[i]["scan"]!=sid:
                            continue
                        for start in range(len(x)):
                            rows=(start+d)%len(x)
                            if not valid[rows].all():
                                continue
                            for ref in range(17):
                                val=x[rows,order[(ref+d)%17]].mean()
                                if val>best:
                                    best=val
                                    win=dict(record=i, direction=sign,
                                             reference_start=ref,target_index=start if sign==1 else len(x)-1-start)
                    self.assertAlmostEqual(score[trial,column],best)
                    if trial==0:
                        self.assertEqual(choices[k][sid],win)

    def test_all_adjacent_pairs_preserved(self):
        for row in c.shuffles(55,pairs=True):
            np.testing.assert_array_equal(np.sort(row),np.arange(17))
            self.assertEqual(row[16],16)
            np.testing.assert_array_equal(row[1:16:2]-row[:16:2],1)

    def test_paths_from_source(self):
        if not (c.ROOT / "data/scans/S115.jpg").exists():
            self.skipTest("Raw Yale scans (data/scans/) excluded from GitHub export")
        specs=c.geometry()
        self.assertEqual(len(specs),58)
        self.assertEqual(len({s["diagram"] for s in specs}),34)
        self.assertEqual(len({s["scan"] for s in specs}),16)
        rows,points,_=c.reference()
        self.assertEqual(rows.shape[:2],(4,17))
        np.testing.assert_array_equal(np.sort(points.ravel()),c.rings.centers())

    def test_s129_legacy_reproduces_old_score(self):
        if not (c.ROOT / "data/scans/S115.jpg").exists():
            self.skipTest("Raw Yale scans (data/scans/) excluded from GitHub export")
        # No reference rotations here, as in the baseline.
        gray=c.scan("S129")
        folds,_,_=c.reference()
        best=0.
        searched=0
        for spec in c.geometry():
            if spec["scan"]!="S129":
                continue
            band=c.straighten(gray,spec)
            np.testing.assert_allclose(band,c.rings.unwrap(gray,spec["radii"][0],(908,908)))
            for sigma,dist in c.COMPAT:
                pt=c.rings.automatic_centers(band,sigma,dist)
                sim=c.rings.fingerprints(band,pt)@folds.mean(axis=0).T
                for sign in (-1,1):
                    searched+=len(pt)
                    col=np.arange(17)
                    row=(np.arange(len(pt))[:,None]+sign*col)%len(pt)
                    best=max(best,sim[row,col].mean(axis=1).max())
        baseline=json.loads((c.rings.OUT/"transfer.json").read_text())["S129"]
        self.assertEqual(searched,baseline["paths"])
        self.assertAlmostEqual(best,baseline["best"],places=6)

    def test_control_runs(self):
        if not (c.ROOT / "data/scans/S115.jpg").exists():
            self.skipTest("Raw Yale scans (data/scans/) excluded from GitHub export")
        controls=c.positive_control(c.reference()[0],c.shuffles(29))
        for run in controls["17"].values():
            self.assertEqual(run["direction"],1)
            self.assertEqual(run["reference_start"],run["target_index"])
            self.assertEqual(run["p"],1/30)

    def test_published_scores_match_illustrated_windows(self):
        if not (c.ROOT / "data/scans/S115.jpg").exists():
            self.skipTest("Raw Yale scans (data/scans/) excluded from GitHub export")
        data=json.loads((c.OUT/"results.json").read_text())
        reference=c.reference()[0].mean(0)
        for key,study in data["tests"].items():
            for sid in (study["winner"],"S129"):
                page=study["pages"][sid]
                selected=page["selection"]
                record=data["configurations"][selected["record"]]
                spec=data["geometry"][record["band"]-1]
                self.assertEqual(spec["scan"],sid)
                band=c.straighten(c.scan(sid),spec)
                points=np.array(record["points"])
                if record["legacy"]:
                    f=c.rings.fingerprints(band,points)
                else:
                    ratio=np.mean(spec["radii"])*2*np.pi/(spec["scale"]*c.N)
                    f=c.features(band,points,ratio)
                k=np.arange(int(key))
                target=(selected["target_index"]+selected["direction"]*k)%len(f)
                ref=(selected["reference_start"]+k)%c.K
                self.assertAlmostEqual((f[target]*reference[ref]).sum(1).mean(),page["observed"])

    def test_conservative_ties(self):
        self.assertEqual(c.summarize(np.array([.4,.4,.3,.42]))["p"],.75)


if __name__=="__main__":
    unittest.main()
