"""Visual search calibration and independent overlap checks."""
import csv
import itertools
import json
import unittest

import numpy as np

from src import diagram_links_v9 as study


class TestDiagramLinks(unittest.TestCase):
    def test_shifted_affine_copy(self):
        r = np.random.default_rng(70)
        a = r.normal(size=(31, 58))
        t = r.normal(size=(7, 9))
        a[4:11, 15:24] = t*9+14
        score, x, y = study.best_match(a, t)
        self.assertEqual((x, y), (15, 4))
        self.assertAlmostEqual(score, 1., places=9)
        self.assertLess(study.best_match(a, t[:, ::-1])[0], .9)

    def test_compare_with_naive_search(self):
        r = np.random.default_rng(3)
        a = r.normal(size=(19, 20))
        t = r.normal(size=(4, 7))
        reference = max((np.corrcoef(t.ravel(), a[y:y+4, x:x+7].ravel())[0, 1], x, y)
                        for x in range(14) for y in range(16))
        result = study.best_match(a, t)
        self.assertEqual(reference[1:], result[1:])
        self.assertAlmostEqual(reference[0], result[0])
        with self.assertRaises(ValueError):
            study.best_match(a, t*0)

    def test_permutation_enumeration(self):
        permutations = study.permutation_contrasts(np.eye(3))
        self.assertEqual(sorted(permutations), [-.5, -.5, 0, 0, 0, 1])
        result = study.joint_tail([permutations, permutations])
        self.assertEqual(result['arrangements'], 36)
        self.assertAlmostEqual(result['upper_tail'], 1/36)

    def test_disjoint_search_and_recomputation(self):
        saved = json.loads((study.OUT / 'results.json').read_text())
        for sid, groups in study.regions().items():
            regions = [g['body'] for g in groups] + [l for g in groups for l in g['labels']]
            self.assertFalse(any(study.overlap(a, b) for a, b in itertools.combinations(regions, 2)))
            search = saved['pages'][sid]['targets']
            self.assertEqual(search, study.balanced(groups))
            self.assertEqual(len(set(map(study.area, search))), 1)
            for c in saved['pages'][sid]['captions']:
                for target, window in zip(search, c['windows']):
                    self.assertEqual(study.overlap(target, window), study.area(c['box']))
                    self.assertEqual(study.overlap(c['box'], window), 0)
        recomputed = study.summarize(saved["pages"])
        self.assertEqual(recomputed["n_labels"], 106)
        self.assertEqual(recomputed["n_searches"], 299)
        self.assertEqual(recomputed["below"]["arrangements"], 6912)
        self.assertAlmostEqual(recomputed["below"]["upper_tail"], .2515914351851852)
        self.assertEqual(recomputed["folio_direction"]["upper_tail"], 1/16)

    def test_original_coordinates(self):
        with (study.OUT / 'coordinate_audit.csv').open() as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 1079)
        self.assertEqual(sum(float(r['coverage']) >= .8 for r in rows), 309)
        self.assertEqual(sum(float(r['iou']) >= .7 for r in rows), 175)
        labels = json.loads((study.ROOT / 'data/v4/labels_v4.json').read_text())['labels']
        words = json.loads((study.ROOT / 'data/v4/corpus_v4.json').read_text())['pages']
        exact = {l['label_id'] for l in labels if any(l['bbox']==w['bbox']
                 for line in words[l['scan_id']]['lines'] for w in line['words'])}
        self.assertEqual(exact, {'L0073', 'L1057'})
        self.assertEqual(exact, {r['label'] for r in rows if float(r['iou']) == 1})


if __name__ == '__main__':
    unittest.main()
