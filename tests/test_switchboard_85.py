#!/usr/bin/env python3
"""Unit tests for Phase 6 Item #2: Master Switchboard Foldout 85r-86v (S157 + S158 + S159)."""

from __future__ import annotations

import json
import pathlib
import re
import sys
import unittest

import numpy as np
from PIL import Image

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from switchboard_85_86 import bh_fdr

DATA_DIR = REPO_ROOT / "data"
SWITCHBOARD_JSON = DATA_DIR / "v6" / "switchboard_85_86.json"
REPORT_MD = REPO_ROOT / "docs/phase_notes/MASTER_SWITCHBOARD_85_86.md"
SCRIPT_PY = SRC_DIR / "switchboard_85_86.py"

PLATES = [
    DATA_DIR / "v6" / "plates" / "foldout85_nine_spheres_routing_map.png",
    DATA_DIR / "v6" / "plates" / "foldout85_s158_panel_orientations.png",
    DATA_DIR / "v6" / "plates" / "foldout85_five_act_switchboard_matrix.png",
]

FORBIDDEN_PATTERNS = [
    r"\bchedy\b",
    r"\bshedy\b",
    r"\bqokeedy\b",
    r"\bdaiin\b",
    r"\bchol\b",
    r"\bqokain\b",
    r"\bvoynich\b",
    r"\bwilfrid\b",
    r"\bbacon\b",
    r"\bkelley\b",
    r"\bnewbold\b",
    r"\bbeinecke\b",
]


class TestSwitchboard8586(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        assert SWITCHBOARD_JSON.exists(), f"Missing {SWITCHBOARD_JSON}"
        cls.data = json.loads(SWITCHBOARD_JSON.read_text(encoding="utf-8"))
        cls.corpus_v4 = json.loads((DATA_DIR / "v4" / "corpus_v4.json").read_text(encoding="utf-8"))
        cls.labels_v4 = json.loads((DATA_DIR / "v4" / "labels_v4.json").read_text(encoding="utf-8"))
        cls.story_net = json.loads((DATA_DIR / "v5" / "story_network.json").read_text(encoding="utf-8"))

    def test_01_hundred_percent_token_and_label_assignment(self) -> None:
        """Verify 100% zero-drop, zero-duplicate accounting of all S157, S158, and S159 tokens & labels."""
        ledger = self.data["accounting_ledger"]
        self.assertTrue(ledger["totals"]["hundred_percent_accounted"])
        self.assertEqual(ledger["totals"]["unassigned_items"], 0)
        self.assertEqual(ledger["totals"]["duplicate_items"], 0)

        seen_word_ids: set[str] = set()
        seen_label_word_ids: set[str] = set()
        seen_labels_by_scan: dict[str, set[str]] = {"S157": set(), "S158": set(), "S159": set()}
        words_by_scan: dict[str, int] = {"S157": 0, "S158": 0, "S159": 0}

        for z in self.data["zones"]:
            sid = z["scan_id"]
            for it in z["token_inventory"]:
                self.assertEqual(it["scan_id"], sid)
                if it["kind"] == "corpus_word":
                    self.assertNotIn(it["item_id"], seen_word_ids)
                    seen_word_ids.add(it["item_id"])
                    words_by_scan[sid] += 1
                elif it["kind"] == "label_word":
                    self.assertNotIn(it["item_id"], seen_label_word_ids)
                    seen_label_word_ids.add(it["item_id"])
                    seen_labels_by_scan[sid].add(it["label_id"])

        for sid in ("S157", "S158", "S159"):
            exp_words = sum(len(ln["words"]) for ln in self.corpus_v4["pages"][sid]["lines"])
            exp_labels = [lb["label_id"] for lb in self.labels_v4["labels"] if lb["scan_id"] == sid]
            self.assertEqual(words_by_scan[sid], exp_words, f"Corpus word mismatch on {sid}")
            self.assertEqual(seen_labels_by_scan[sid], set(exp_labels), f"Label set mismatch on {sid}")

        self.assertEqual(len(seen_word_ids), 1065)
        self.assertEqual(sum(len(v) for v in seen_labels_by_scan.values()), 62)
        self.assertEqual(len(seen_label_word_ids), 63)

    def test_02_all_nine_spheres_populated_and_documented(self) -> None:
        """Verify all 9 spheres (R1..R9) on S159 are populated (>0 items) with complete geometry & iconography."""
        spheres = self.data["s159_spheres"]
        self.assertEqual(len(spheres), 9)
        expected_ids = [f"R{i}" for i in range(1, 10)]
        self.assertEqual([s["short_id"] for s in spheres], expected_ids)
        expected_pos = ["NW", "N", "NE", "W", "Center", "E", "SW", "S", "SE"]
        self.assertEqual([s["grid_pos"] for s in spheres], expected_pos)

        for sp in spheres:
            self.assertGreater(sp["total_token_count"], 0, f"Sphere {sp['short_id']} has 0 tokens")
            self.assertTrue(sp.get("primary_motif"))
            self.assertGreaterEqual(len(sp.get("iconography_categories", [])), 1)
            self.assertGreaterEqual(len(sp.get("architectural_details", [])), 3)
            cx, cy = sp["center_norm"]
            self.assertTrue(0.10 <= cx <= 0.92 and 0.10 <= cy <= 0.92)
            self.assertTrue(0.08 <= sp["radius_iso_norm"] <= 0.20)

        # Also check inter-sphere causeways
        c_agg = self.data["s159_causeways"]["aggregate_zone"]
        self.assertGreater(c_agg["total_token_count"], 0)
        self.assertEqual(len(self.data["s159_causeways"]["individual_conduits"]), 11)

    def test_03_s158_five_of_five_act_reach_and_foldout_hub_consistency(self) -> None:
        """Verify S158 reaches 5/5 Acts & 6/6 Divisions (#1 codex betweenness) and foldout reaches >=27 external folios."""
        ch = self.data["codex_hub_reach"]
        self.assertEqual(ch["s158_betweenness_rank"], 1)
        self.assertAlmostEqual(ch["s158_betweenness_bc"], 0.18598, places=4)
        self.assertLess(ch["s158_betweenness_q"], 0.05)
        self.assertEqual(ch["s158_n_acts_reached"], 5)
        self.assertEqual(ch["s158_acts_reached_5of5"], ["Act I", "Act II", "Act III", "Act IV", "Act V"])
        self.assertEqual(
            ch["s158_act6_divisions_reached"],
            ["Act Ia", "Act Ib", "Act II", "Act III", "Act IV", "Act V"],
        )
        self.assertGreaterEqual(ch["foldout_union_core_p005_external_count"], 27)
        self.assertGreaterEqual(ch["foldout_union_core_or_stem_p005_external_count"], 34)

        # Every S158 core_p005 edge must trace back to >= 1 specific S158 sub-panel
        s158_edges = [e for e in ch["core_p005_edges_with_subzone_origins"] if e["foldout_scan"] == "S158"]
        self.assertEqual(len(s158_edges), 19)
        for ed in s158_edges:
            self.assertGreaterEqual(len(ed["originating_subzones"]), 1)

    def test_04_rotational_pinwheel_audit_and_decorative_spire_isolation(self) -> None:
        """Verify counter-rotation recovers Viterbi score & '-qo' clauses on P6/P7/P8 while rejecting D0 spires."""
        panels_aud = {r["panel_audit_id"]: r for r in self.data["rotational_pinwheel_audit"]["panels_audited"]}
        self.assertEqual(panels_aud["S158_P4_North_Control_0deg"]["winning_pil_counter_rotate_deg"], 0)
        self.assertEqual(panels_aud["S158_P6_WestFold_270CCW"]["winning_pil_counter_rotate_deg"], 270)
        self.assertEqual(panels_aud["S158_P7_EastOuter_90CW"]["winning_pil_counter_rotate_deg"], 90)
        self.assertEqual(panels_aud["S158_P8_South_180deg"]["winning_pil_counter_rotate_deg"], 180)

        for pid in ("S158_P6_WestFold_270CCW", "S158_P7_EastOuter_90CW", "S158_P8_South_180deg"):
            rec = panels_aud[pid]
            self.assertTrue(rec["passes_genuine_prose_gate"])
            self.assertGreater(rec["viterbi_gain"], 0.10)
            self.assertGreaterEqual(rec["uprighted_qo_count"], 3)

        for deco_id in ("S158_D0_NW_Spire_Decorative", "S158_D0_SE_Spire_Decorative"):
            rec = panels_aud[deco_id]
            self.assertFalse(rec["passes_genuine_prose_gate"])
            self.assertEqual(rec["winning_pil_counter_rotate_deg"], -1)
            self.assertEqual(rec["uprighted_qo_count"], 0)

    def test_05_benjamini_hochberg_fdr_exactness(self) -> None:
        """Independently recompute BH step-up FDR q-values across all 5 FDR families (max_diff <= 1e-6)."""
        fams = self.data["fdr_families"]
        self.assertGreaterEqual(len(fams), 5)
        for fname, fam in fams.items():
            pvals = np.asarray(fam["p_values"], dtype=np.float64)
            qvals = np.asarray(fam["q_values"], dtype=np.float64)
            self.assertEqual(len(pvals), len(qvals), f"Length mismatch in {fname}")
            self.assertTrue(np.all((pvals >= 0.0) & (pvals <= 1.0)))
            recomputed = bh_fdr(pvals)
            max_diff = float(np.max(np.abs(recomputed - qvals)))
            self.assertLessEqual(max_diff, 1e-6, f"BH FDR mismatch in {fname}: max_diff={max_diff}")

    def test_06_omnibus_permutation_specializations_significant(self) -> None:
        """Verify 5,000-trial omnibus specialization locks achieve BH FDR q < 0.01."""
        pt = self.data["permutation_tests"]
        self.assertEqual(pt["n_permutations"], 5000)
        for key in (
            "omnibus_register_heterogeneity",
            "omnibus_act6_routing_specialization",
            "s158_upright_vs_s159_spheres_register_inversion",
        ):
            self.assertGreater(pt[key]["z_score"], 4.0, f"Weak z-score on {key}")
            self.assertLess(pt[key]["q_fdr"], 0.01, f"Non-significant q_fdr on {key}")

    def test_07_internal_foldout_coupling_nine_of_nine_spheres(self) -> None:
        """Verify internal S159 <-> S158/S157 lexical coupling across all 9 spheres with R5 as #1 anchor."""
        ic = self.data["internal_foldout_coupling"]
        self.assertEqual(ic["s159_spheres_coupled_to_s158_count"], 9)
        self.assertEqual(ic["s159_spheres_coupled_to_s157_count"], 9)
        self.assertEqual(ic["top_internal_anchor_sphere"], "S159_R5")

    def test_08_json_schema_completeness_for_observatory_and_monograph(self) -> None:
        """Verify all top-level and per-zone fields required by studio-v6 Tab 18 and monograph-pub Ch. 5."""
        required_top = {
            "metadata",
            "codicology_overview",
            "accounting_ledger",
            "s159_spheres",
            "s159_causeways",
            "s158_panels",
            "s157_blocks",
            "zones",
            "rotational_pinwheel_audit",
            "internal_foldout_coupling",
            "codex_hub_reach",
            "switchboard_routing_matrix",
            "permutation_tests",
            "fdr_families",
            "plates",
        }
        self.assertTrue(required_top.issubset(set(self.data.keys())))
        self.assertEqual(len(self.data["zones"]), 24)
        self.assertEqual(len(self.data["s158_panels"]), 9)
        self.assertEqual(len(self.data["s157_blocks"]), 5)

        mat = self.data["switchboard_routing_matrix"]
        self.assertEqual(len(mat["z_score_matrix"]), 24)
        for row in mat["z_score_matrix"]:
            self.assertEqual(len(row), 6)

    def test_09_plates_exist_and_meet_publication_dimensions(self) -> None:
        """Verify all 3 PNG plates exist, open cleanly, are >= 1800px wide, and have non-trivial variance."""
        for p in PLATES:
            self.assertTrue(p.exists(), f"Missing plate {p}")
            self.assertGreater(p.stat().st_size, 250_000, f"Plate {p} suspiciously small")
            with Image.open(p) as im:
                w, h = im.size
                self.assertGreaterEqual(w, 1800, f"Plate {p} width {w} < 1800")
                self.assertGreaterEqual(h, 1200, f"Plate {p} height {h} < 1200")
                arr = np.asarray(im.convert("RGB"), dtype=np.float32)
                self.assertGreater(float(np.std(arr)), 25.0, f"Plate {p} appears blank/low-contrast")

    def test_10_strict_zero_reference_firewall_compliance(self) -> None:
        """Ensure zero EVA tokens or modern conspiracy/owner names appear in owned code, JSON, or report."""
        self.assertTrue(REPORT_MD.exists())
        for path in (SCRIPT_PY, REPORT_MD, SWITCHBOARD_JSON):
            txt = path.read_text(encoding="utf-8")
            for pat in FORBIDDEN_PATTERNS:
                match = re.search(pat, txt, flags=re.IGNORECASE)
                self.assertIsNone(match, f"Forbidden pattern {pat!r} found in {path.name}: {match}")


if __name__ == "__main__":
    unittest.main()
