#!/usr/bin/env python3
"""
Unit & Integration Tests for Phase 3 Diagram, Jar, Root & Wheel Label Miner.
"""

from __future__ import annotations

import collections
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path("/Users/sebastienbernard/manuscrpipt")
sys.path.insert(0, str(ROOT / "src"))

import diagram_label_miner as dlm

LABELS_JSON = ROOT / "data" / "v3" / "labels_v3.json"
PLATES_DIR = ROOT / "data" / "v3" / "plates"

FORBIDDEN_LEAKAGE_TOKENS = [
    r"\beva\b",
    r"\bcurrier\b",
    r"\bvoynich\b",
    r"\bherbal\b",
    r"\bzodiac\b",
    r"\bbalneolog\w*",
    r"\balchem\w*",
    r"\blatin\b",
    r"\bitalian\b",
    r"\bhebrew\b",
    r"\bcipher\b",
    r"\baquarius\b",
    r"\bpisces\b",
    r"\baries\b",
    r"\btaurus\b",
    r"\bgemini\b",
    r"\bcancer\b",
    r"\bleo\b",
    r"\bvirgo\b",
    r"\blibra\b",
    r"\bscorpio\b",
    r"\bsagittarius\b",
    r"\bcapricorn\b",
]

VALID_ROLES = {
    "jar_vessel",
    "mini_root_bulb",
    "mini_leaf_flower",
    "wheel_star",
    "wheel_tub_figure",
    "wheel_free_figure",
    "wheel_center_emblem",
    "conduit_figure",
    "botanical_tag",
}


class TestLabelMinerUnits(unittest.TestCase):
    def test_zero_external_leakage_in_source(self) -> None:
        src = (ROOT / "src" / "diagram_label_miner.py").read_text(encoding="utf-8")
        # Strip comments/docstrings check? Even stricter: check entire source lowercase!
        low = src.lower()
        for pat in FORBIDDEN_LEAKAGE_TOKENS:
            self.assertIsNone(
                re.search(pat, low),
                f"Forbidden external-knowledge token matched /{pat}/ in src/diagram_label_miner.py",
            )

    def test_atomic_write_json(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "sub" / "test.json"
            payload = {"ok": True, "n": 42}
            dlm.atomic_write_json(p, payload)
            self.assertTrue(p.exists())
            self.assertFalse(p.with_suffix(".json.tmp").exists())
            self.assertEqual(json.loads(p.read_text(encoding="utf-8")), payload)

    def test_scan_mode_corrects_misclassified_pages(self) -> None:
        self.assertEqual(dlm.scan_mode("S163", "miniature_grid_catalog"), "catalog")
        self.assertEqual(dlm.scan_mode("S182", "botanical_single"), "catalog")
        self.assertEqual(dlm.scan_mode("S128", "dense_text_starred"), "wheel")
        self.assertEqual(dlm.scan_mode("S132", "radial_wheel"), "wheel")
        self.assertEqual(dlm.scan_mode("S145", "conduit_figures"), "conduit")
        self.assertEqual(dlm.scan_mode("S005", "botanical_single"), "botanical")

    def test_pca_deskew_recovers_horizontal_word(self) -> None:
        # Synthetic elongated slanted stroke bar (rotated ~35 deg)
        canvas = np.zeros((100, 100), dtype=bool)
        for t in range(-22, 23):
            x = int(round(50 + t * np.cos(np.radians(35))))
            y = int(round(50 + t * np.sin(np.radians(35))))
            canvas[y - 2 : y + 3, x - 1 : x + 2] = True
        deskew, ang = dlm.crop_context_pca_deskew(canvas, canvas.astype(np.float32) * 40.0, (0, 0, 100, 100))
        self.assertTrue(deskew.shape[1] > deskew.shape[0] * 2.0)
        self.assertAlmostEqual(abs(ang), 35.0, delta=6.0)

    def test_score_word_crop_rejects_flat_line_and_single_curve(self) -> None:
        # Synthetic flat horizontal rule line (must be REJECTED!)
        h, w = 80, 120
        rgb = np.full((h, w, 3), 220, dtype=np.uint8)
        rgb[40:43, 20:80] = 60
        layers = dlm.extract_ink_layers(rgb)
        crop = np.zeros((12, 60), dtype=bool)
        crop[5:7, :] = True
        ink_model = {"warm_med": 0.0, "warm_mad": 6.0, "ch_p90": 20.0, "dark_p25": 25.0, "dark_med": 45.0, "from_para": 1.0}
        ok, _, _ = dlm.score_word_crop(crop, layers, ink_model, (20, 35, 60, 12), x_height=10.0, mode="catalog")
        self.assertFalse(ok, "Flat horizontal border line must be rejected!")


@unittest.skipUnless(LABELS_JSON.exists(), "data/v3/labels_v3.json not yet generated")
class TestLabelMinerOutput(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = json.loads(LABELS_JSON.read_text(encoding="utf-8"))
        cls.labels = cls.data["labels"]
        cls.meta = cls.data["metadata"]

    def test_zero_external_leakage_in_output(self) -> None:
        txt = json.dumps(self.meta).lower()
        for pat in FORBIDDEN_LEAKAGE_TOKENS:
            self.assertIsNone(re.search(pat, txt), f"Forbidden token /{pat}/ in labels_v3.json metadata")

    def test_harvest_targets_and_role_coverage(self) -> None:
        total = len(self.labels)
        self.assertGreaterEqual(total, 900, f"Expected >= 900 labels, got {total}")

        counts = collections.Counter(l["object_role"] for l in self.labels)
        for r in counts:
            self.assertIn(r, VALID_ROLES)

        s163_n = sum(1 for l in self.labels if l["scan_id"] == "S163")
        self.assertGreaterEqual(s163_n, 40, f"Expected >= 40 labels on S163, got {s163_n}")

        self.assertGreaterEqual(counts["jar_vessel"], 45, f"Expected >= 45 jar_vessel labels, got {counts['jar_vessel']}")

        wheel_n = sum(
            counts[k]
            for k in ("wheel_star", "wheel_tub_figure", "wheel_free_figure", "wheel_center_emblem")
        )
        self.assertGreaterEqual(wheel_n, 400, f"Expected >= 400 wheel labels, got {wheel_n}")

    def test_schema_and_transcriptions(self) -> None:
        required_keys = {
            "label_id", "scan_id", "folio", "bbox", "text", "words", "gids",
            "object_role", "obj_traits", "radial_norm_r", "angle_deg", "sector_idx",
            "ink_confidence", "mean_viterbi_score",
        }
        seen_ids = set()
        non_empty = 0
        for lab in self.labels:
            self.assertTrue(required_keys.issubset(lab.keys()), f"Missing keys in {lab.get('label_id')}")
            self.assertNotIn(lab["label_id"], seen_ids)
            seen_ids.add(lab["label_id"])
            x, y, bw, bh = lab["bbox"]
            self.assertTrue(x >= 0 and y >= 0 and bw > 0 and bh > 0)
            self.assertTrue(0.0 <= lab["ink_confidence"] <= 1.0)
            if lab["object_role"].startswith("wheel_"):
                self.assertIsNotNone(lab["radial_norm_r"])
                self.assertIsNotNone(lab["angle_deg"])
                self.assertIsNotNone(lab["sector_idx"])
                self.assertTrue(0 <= lab["sector_idx"] < 12)
            if lab["text"]:
                non_empty += 1
        self.assertGreaterEqual(
            non_empty / max(1, len(self.labels)),
            0.85,
            f"Expected >= 85% non-empty v3 transcriptions, got {non_empty}/{len(self.labels)}",
        )

    def test_audit_plates_exist(self) -> None:
        for sid in dlm.AUDIT_SCANS:
            p = PLATES_DIR / f"labels_audit_{sid}.png"
            self.assertTrue(p.exists() and p.stat().st_size > 20_000, f"Missing/tiny audit plate {p}")
        gal = PLATES_DIR / "labels_gallery_100.png"
        self.assertTrue(gal.exists() and gal.stat().st_size > 50_000, f"Missing/tiny gallery plate {gal}")

    def test_symbol_map_matches_frozen_catalog(self) -> None:
        cat_path = ROOT / "data" / "v3" / "glyph_catalog.json"
        if not cat_path.exists():
            self.skipTest("glyph_catalog.json not present")
        cat = json.loads(cat_path.read_text(encoding="utf-8"))
        gid_to_sym = {g["gid"]: g["symbol"] for g in cat["graphemes"]}
        self.assertEqual(self.meta.get("catalog_k_graphemes"), len(gid_to_sym))
        self.assertEqual(self.meta.get("gid_to_symbol"), gid_to_sym)
        for lab in self.labels:
            rebuilt = "".join(gid_to_sym[g] for g in lab["gids"])
            self.assertEqual(rebuilt, lab["text"].replace(" ", ""), f"Symbol mismatch on {lab['label_id']}")


if __name__ == "__main__":
    unittest.main()
