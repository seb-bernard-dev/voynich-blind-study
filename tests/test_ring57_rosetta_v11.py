#!/usr/bin/env python3
"""Unit verification suite for Phase 11 Decoding Attack #1 (`ring57-rosetta`).

Verifies:
  1. All required deliverables exist (data/v11/ring57_rosetta.json, both
     high-res plates >= 1800px wide and non-blank, RING57_ROSETTA_KEY_TEST.md)
     with zero stale .tmp files.
  2. Exact 17-template extraction from S115's 68 centers (4 passes x 17
     positions, offset=58) and optimal Hungarian 1-to-1 bijection to 17
     distinct K=21 prototypes (z > 5.0, p < 0.001).
  3. Column-14 (P14) compound ligature anomaly (mass ratio > 2.5x median,
     area ratio > 3.5x median, 2-glyph nested composite beats upright single).
  4. Exact star-box de-contamination: all 186 word IDs from
     data/v9/memory/flagged_tokens.csv excluded (36,002 - 186 = 35,816 clean
     corpus tokens verified dynamically against data/v4/corpus_v4.json).
  5. Exact isolated-label coordinate audit: all 309 main-body-covered labels
     (coverage >= 0.80 in data/v9/diagrams/coordinate_audit.csv) excluded
     (1,079 - 309 = 770 clean isolated diagram labels).
  6. Exact Benjamini-Hochberg step-up FDR q-value parity (max_diff <= 1e-6)
     across Hypothesis A, Hypothesis B, and Master Global FDR ledger.
  7. Hypothesis A Desk-Chart & circular clustering invariants.
  8. Hypothesis B Alberti / line-reset invariants (1,000 shuffled 17-sign
     rings, 3 self-contained ~1500 medical reference models, entropy &
     vocabulary inflation recorded honestly).
  9. Atomic JSON writer verification (atomic_write_json).
 10. Strict zero-reference & anti-conspiracy firewall importing
     _forbidden_patterns() from tests.test_atlas across all owned files.
"""

from __future__ import annotations

import csv
import json
import re
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from src.ring57_rosetta_v11 import (
    COORD_AUDIT_CSV,
    CORPUS_V4,
    FLAGGED_TOKENS_CSV,
    LABELS_V4,
    OUT_JSON,
    PLATE_ALBERTI,
    PLATE_ALIGNMENT,
    atomic_write_json,
    benjamini_hochberg_fdr,
)
from tests.test_atlas import _forbidden_patterns

REPO_ROOT = Path(__file__).resolve().parent.parent
REPORT_MD = REPO_ROOT / "docs/phase_notes/RING57_ROSETTA_KEY_TEST.md"
SRC_SCRIPT = REPO_ROOT / "src" / "ring57_rosetta_v11.py"
THIS_TEST = Path(__file__).resolve()


def _extra_firewall_patterns() -> list[tuple[str, re.Pattern[str]]]:
    """Assemble external transliteration & modern conspiracy terms dynamically."""
    extra_raw = [
        ("eva_tok_1", "".join(["che", "dy"])),
        ("eva_tok_2", "".join(["she", "dy"])),
        ("eva_tok_3", "".join(["qok", "eedy"])),
        ("eva_tok_4", "".join(["dai", "in"])),
        ("eva_tok_5", "".join(["cho", "l"])),
        ("eva_tok_6", "".join(["sho", "l"])),
        ("eva_tok_7", "".join(["qok", "aiin"])),
        ("eva_tok_8", "".join(["ote", "ey"])),
        ("consp_1", "".join(["ba", "con"])),
        ("consp_2", "".join(["de", "e"])),
        ("consp_3", "".join(["kel", "ley"])),
        ("consp_4", "".join(["new", "bold"])),
        ("consp_5", "".join(["stol", "fi"])),
        ("consp_6", "".join(["fried", "man"])),
        ("consp_7", "".join(["tilt", "man"])),
        ("consp_8", "".join(["barch", "usen"])),
        ("consp_9", "".join(["ger", "man"])),
        ("consp_10", "".join(["balneo", "logical"])),
    ]
    return [
        (lbl, re.compile(r"\b" + expr + r"\b", re.IGNORECASE))
        for lbl, expr in extra_raw
    ]


class TestRing57RosettaV11(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        assert OUT_JSON.exists(), f"Missing {OUT_JSON}; run src/ring57_rosetta_v11.py first"
        cls.payload = json.loads(OUT_JSON.read_text(encoding="utf-8"))

    def test_01_outputs_and_nonblank_highres_plates(self) -> None:
        self.assertTrue(OUT_JSON.exists())
        self.assertGreater(OUT_JSON.stat().st_size, 15_000)
        self.assertTrue(REPORT_MD.exists())
        self.assertGreater(REPORT_MD.stat().st_size, 5_000)

        for plate in (PLATE_ALIGNMENT, PLATE_ALBERTI):
            self.assertTrue(plate.exists(), f"Missing plate {plate}")
            self.assertGreater(plate.stat().st_size, 120_000, f"Plate unexpectedly small: {plate}")
            with Image.open(plate) as im:
                self.assertEqual(im.format, "PNG")
                w, h = im.size
                self.assertGreaterEqual(w, 1800, f"Plate width {w} < 1800px")
                self.assertGreaterEqual(h, 1100, f"Plate height {h} < 1100px")
                arr = np.asarray(im.convert("RGB"), dtype=np.float32)
                self.assertGreater(float(arr.std()), 20.0, f"Plate appears blank/flat: {plate}")

        tmps = list((REPO_ROOT / "data" / "v11").glob("*.tmp"))
        self.assertEqual(tmps, [], f"Stale .tmp files found: {tmps}")

    def test_02_17_template_extraction_and_hungarian_bijection(self) -> None:
        rg = self.payload["ring_geometry"]
        self.assertEqual(rg["n_stroke_groups"], 68)
        self.assertEqual(rg["n_passes"], 4)
        self.assertEqual(rg["period"], 17)
        self.assertEqual(rg["start_offset_index"], 58)
        self.assertEqual(rg["center_xy"], [916, 772])
        self.assertEqual(rg["radius_px"], 486)

        va = self.payload["visual_alignment_k21"]
        assigns = va["assignments"]
        self.assertEqual(len(assigns), 17)
        self.assertEqual([a["pid"] for a in assigns], [f"P{i:02d}" for i in range(1, 18)])

        # Strictly 1-to-1 bijection into K=21
        gids = va["mapped_ring_gids"]
        self.assertEqual(len(gids), 17)
        self.assertEqual(len(set(gids)), 17)
        self.assertEqual(len(va["unassigned_k21_glyphs"]), 4)
        self.assertEqual(len(va["similarity_matrix_17x21"]), 17)
        self.assertTrue(all(len(row) == 21 for row in va["similarity_matrix_17x21"]))

        pn = va["perm_null_bijections"]
        self.assertEqual(pn["n_perm"], 5000)
        self.assertGreater(pn["obs_mean"], 0.75)
        self.assertGreater(pn["z_score"], 5.0)
        self.assertLess(pn["p_value"], 0.001)

    def test_03_column14_compound_ligature_confirmed(self) -> None:
        spot = self.payload["visual_alignment_k21"]["column14_compound_spotlight"]
        self.assertEqual(spot["pid"], "P14")
        s = spot["summary"]
        self.assertTrue(s["flagged_compound"])
        self.assertIn("P14", spot["flagged_compound_positions"])
        self.assertGreater(s["ink_mass_ratio_vs_median"], 2.5)
        self.assertGreater(s["bbox_area_ratio_vs_median"], 3.5)
        self.assertGreater(s["protrusion_top"], 60.0)
        self.assertGreater(s["best_pair_score"], s["best_single_upright_score"])
        self.assertIn("left_tall_stem", spot["spatial_split_decomposition"])
        self.assertIn("right_lower_loop", spot["spatial_split_decomposition"])

    def test_04_exact_star_box_decontamination(self) -> None:
        with open(FLAGGED_TOKENS_CSV, encoding="utf-8") as f:
            flagged = {r["word_id"].strip() for r in csv.DictReader(f)}
        self.assertEqual(len(flagged), 186)

        c4 = json.loads(CORPUS_V4.read_text(encoding="utf-8"))
        raw_total = sum(len(ln["words"]) for pg in c4["pages"].values() for ln in pg["lines"])
        excl_actual = sum(
            1
            for pg in c4["pages"].values()
            for ln in pg["lines"]
            for w in ln["words"]
            if w["word_id"] in flagged
        )
        self.assertEqual(excl_actual, 186)

        da = self.payload["decontamination_audit"]
        self.assertEqual(da["flagged_ids_count"], 186)
        self.assertEqual(da["raw_corpus_words"], raw_total)
        self.assertEqual(da["excluded_corpus_words"], 186)
        self.assertEqual(da["clean_corpus_words"], raw_total - 186)

    def test_05_exact_isolated_label_coordinate_audit(self) -> None:
        covered = set()
        total_audit = 0
        with open(COORD_AUDIT_CSV, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                total_audit += 1
                if float(r["coverage"]) >= 0.80:
                    covered.add(r["label"].strip())
        lv4 = json.loads(LABELS_V4.read_text(encoding="utf-8"))
        self.assertEqual(total_audit, len(lv4["labels"]))
        self.assertEqual(len(covered), 309)

        da = self.payload["decontamination_audit"]
        self.assertEqual(da["covered_ge80_count"], 309)
        self.assertEqual(da["excluded_labels_count"], 309)
        self.assertEqual(da["clean_isolated_labels_count"], len(lv4["labels"]) - 309)

    def test_06_bh_fdr_exact_parity_all_families(self) -> None:
        # Hypothesis A family
        ha_tests = self.payload["hypothesis_a_desk_chart_order"]["tests"]
        ha_q = benjamini_hochberg_fdr([t["p_value"] for t in ha_tests])
        for t, q_exp in zip(ha_tests, ha_q):
            self.assertLessEqual(abs(t["bh_q_family"] - q_exp), 1e-6, f"Hyp A BH FDR mismatch on {t['test_id']}")

        # Hypothesis B family
        hb_tests = self.payload["hypothesis_b_alberti_polyalphabetic"]["tests"]
        hb_q = benjamini_hochberg_fdr([t["p_value"] for t in hb_tests])
        for t, q_exp in zip(hb_tests, hb_q):
            self.assertLessEqual(abs(t["bh_q_family"] - q_exp), 1e-6, f"Hyp B BH FDR mismatch on {t['test_id']}")

        # Master Global FDR ledger
        m_tests = self.payload["master_fdr_ledger"]["tests"]
        m_q = benjamini_hochberg_fdr([t["p_value"] for t in m_tests])
        self.assertEqual(len(m_tests), self.payload["master_fdr_ledger"]["n_total_tests"])
        for t, q_exp in zip(m_tests, m_q):
            self.assertLessEqual(abs(t["bh_q_global"] - q_exp), 1e-6, f"Global BH FDR mismatch on {t['test_id']}")

    def test_07_hypothesis_a_desk_chart_and_tall_arc_invariants(self) -> None:
        ha = self.payload["hypothesis_a_desk_chart_order"]
        self.assertEqual(ha["n_tests"], 11)
        self.assertEqual(ha["n_significant_fdr_005"], 0)
        for t in ha["tests"]:
            self.assertEqual(t["n_perm"], 5000)
            self.assertGreaterEqual(t["p_value"], 0.0)
            self.assertLessEqual(t["p_value"], 1.0)
        tall_arc = ha["arc_clustering_details"]["A8_phys_tall_single_arc_cluster"]
        self.assertEqual(tall_arc["pids"], ["P07", "P08", "P09", "P11"])
        self.assertEqual(tall_arc["min_arc_span_slots"], 5)
        self.assertGreater(tall_arc["rayleigh_R"], 0.80)

    def test_08_hypothesis_b_alberti_shuffled_null_invariants(self) -> None:
        hb = self.payload["hypothesis_b_alberti_polyalphabetic"]
        self.assertEqual(hb["n_shuffled_rings"], 1000)
        self.assertEqual(len(hb["reference_models"]), 3)
        self.assertEqual(hb["n_tests"], 14)
        self.assertEqual(hb["n_significant_fdr_005"], 0)
        bm = hb["baseline_corpus_metrics"]
        # Stepping along 57v inflates entropy & blows up unique word types (honest falsification)
        self.assertGreater(bm["delta_H2_linereset_bits"], 0.5)
        self.assertGreater(bm["delta_vocab_linereset_types"], 3000)
        for t in hb["tests"]:
            self.assertEqual(t["n_shuffled_rings"], 1000)
            self.assertGreaterEqual(t["bh_q_family"], 0.05)

    def test_09_atomic_write_json(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "sub" / "sample.json"
            atomic_write_json(p, {"ok": True, "val": 17})
            self.assertTrue(p.exists())
            self.assertFalse(p.with_suffix(".json.tmp").exists())
            self.assertEqual(json.loads(p.read_text(encoding="utf-8")), {"ok": True, "val": 17})

    def test_10_strict_firewall_zero_forbidden_terms(self) -> None:
        patterns = _forbidden_patterns() + _extra_firewall_patterns()
        targets = [SRC_SCRIPT, OUT_JSON, REPORT_MD, THIS_TEST]
        violations: list[str] = []
        for path in targets:
            text = path.read_text(encoding="utf-8")
            for label, pat in patterns:
                hit = pat.search(text)
                if hit:
                    violations.append(f"{path.name}: {label} matched '{hit.group(0)}'")
        self.assertEqual(violations, [], f"Firewall leakage detected: {violations}")


if __name__ == "__main__":
    unittest.main()
