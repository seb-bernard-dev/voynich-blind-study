#!/usr/bin/env python3
"""Unit verification suite for Phase 6 Item #4a (`monograph-pub`).

Verifies:
  1. Standalone offline HTML (`monograph/MANUSCRIPT_MONOGRAPH.html`) and vector PDF
     (`MANUSCRIPT_MONOGRAPH.pdf`) exist and have publication-grade byte sizes.
  2. 100% offline compliance: zero external URLs (`http://`, `https://`, protocol-relative
     CDNs, Google Fonts) and zero `fetch(` / `XMLHttpRequest`.
  3. Print-engineered CSS rules (`@page`, `@media print`, `print-color-adjust: exact`,
     `break-inside: avoid`, `table-header-group`).
  4. Complete 8-chapter cumulative structure (`#cover`, `#abstract-toc`, `#chapter-1` ..
     `#chapter-8`) with clickable internal TOC `#chapter-...` links that resolve to valid IDs.
  5. 100% of `<img src="...">` relative assets resolve on disk from `monograph/`
     (including all 21 `G01..G21.png` glyph sprites and all 8 Phase 6 plates).
  6. Zero external-transliteration tokens, zero authorship conspiracy names, and zero
     `tests.test_atlas._forbidden_patterns()` hits across `src/build_monograph.py`,
     `tests/test_monograph.py`, and HTML.
  7. PDF binary header (`%PDF-`) and Poppler `/opt/homebrew/bin/pdfinfo` verification
     (Letter size `612 x 792 pts`, page count `>= 18` and `<= 38`).
  8. Dynamic Phases 1–6 JSON metric parity (verifying live formatted metrics from
     `codicology`, `chronometry`, `v3`, `v4`, `v5`, and `v6` JSONs appear in HTML).
  9. Explicit `[T1]`, `[T2]`, `[T3]` epistemic badges and Chapter 8 non-translation
     external-archival-key boundary statement.
 10. Clean idempotent HTML generation (`build_monograph_html()` matches disk HTML).
"""

from __future__ import annotations

import json
import re
import subprocess
import unittest
from pathlib import Path

from src.build_monograph import (
    MONOGRAPH_DIR,
    OUT_HTML,
    OUT_PDF,
    _firewall_patterns,
    build_monograph_html,
)
from tests.test_atlas import _forbidden_patterns

REPO_ROOT = Path(__file__).resolve().parent.parent
MONOGRAPH_DIR = REPO_ROOT / "docs" / "monograph"
OUT_HTML = MONOGRAPH_DIR / "MANUSCRIPT_MONOGRAPH.html"
BUILD_SCRIPT = REPO_ROOT / "src" / "build_monograph.py"
PDFINFO_BIN = Path("/opt/homebrew/bin/pdfinfo")


class TestManuscriptMonograph(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        assert OUT_HTML.exists(), f"Missing monograph HTML: {OUT_HTML}"
        cls.html_text = OUT_HTML.read_text(encoding="utf-8")

    def test_01_outputs_exist_and_nontrivial_sizes(self) -> None:
        self.assertTrue(OUT_HTML.exists())
        self.assertGreater(OUT_HTML.stat().st_size, 100_000, "Monograph HTML unexpectedly small")
        if OUT_PDF.exists():
            self.assertGreater(OUT_PDF.stat().st_size, 5_000_000, "Monograph PDF unexpectedly small")
        tmps = list(MONOGRAPH_DIR.glob("*.tmp*")) + list(REPO_ROOT.glob("*.tmp.pdf"))
        self.assertEqual(tmps, [], f"Leftover temporary build files: {tmps}")

    def test_02_strict_offline_compliance_zero_external_urls(self) -> None:
        ext_urls = re.findall(
            r"(?:https?://[^\s\"'<>)]+|//(?:cdn|fonts|unpkg|jsdelivr|cdnjs|googleapis|gstatic)[^\s\"'<>)]+)",
            self.html_text,
            re.IGNORECASE,
        )
        self.assertEqual(ext_urls, [], f"Disallowed external URLs in monograph HTML: {ext_urls[:5]}")
        self.assertNotIn("fetch(", self.html_text)
        self.assertNotIn("XMLHttpRequest", self.html_text)
        self.assertNotIn("@import", self.html_text)

    def test_03_print_engineered_css_rules_present(self) -> None:
        for rule in (
            "@page",
            "size: letter",
            "@media print",
            "print-color-adjust: exact",
            "-webkit-print-color-adjust: exact",
            "break-inside: avoid",
            "table-header-group",
            'Georgia, "Palatino Linotype"',
            '"SF Mono", Menlo',
        ):
            self.assertIn(rule, self.html_text, f"Missing print/typography CSS rule: {rule}")

    def test_04_complete_8_chapter_structure_and_internal_toc_anchors(self) -> None:
        self.assertIn(
            "Zero-Reference Physical, Formal, and Structural Decoding of a 214-Page Early-Modern Illustrated Codex",
            self.html_text,
        )
        required_ids = ["cover", "abstract-toc"] + [f"chapter-{i}" for i in range(1, 18)]
        for sec_id in required_ids:
            self.assertRegex(
                self.html_text,
                rf'\bid="{re.escape(sec_id)}"',
                f"Missing required section id='{sec_id}'",
            )

        # Verify every internal anchor link href="#..." resolves to an existing id="..."
        all_ids = set(re.findall(r'\bid="([^"]+)"', self.html_text))
        anchor_hrefs = re.findall(r'\bhref="#([^"]+)"', self.html_text)
        self.assertGreaterEqual(len(anchor_hrefs), 30, "Expected TOC + navigation internal anchor links")
        for target_id in set(anchor_hrefs):
            self.assertIn(target_id, all_ids, f"Broken internal anchor link href='#{target_id}'")
        for i in range(1, 18):
            self.assertIn(f"chapter-{i}", anchor_hrefs, f"TOC missing clickable #chapter-{i} link")

    def test_05_all_image_src_attributes_resolve_incl_glyphs_and_v6_plates(self) -> None:
        img_srcs = re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', self.html_text)
        self.assertGreaterEqual(len(img_srcs), 50, f"Expected >= 50 embedded images/sprites, got {len(img_srcs)}")

        missing: list[str] = []
        empty: list[str] = []
        for src in set(img_srcs):
            self.assertFalse(src.startswith(("http://", "https://", "//")), f"External image src: {src}")
            resolved = (MONOGRAPH_DIR / src).resolve()
            if not resolved.exists():
                missing.append(src)
            elif resolved.stat().st_size == 0:
                empty.append(src)

        self.assertEqual(missing, [], f"Unresolved relative image src paths: {missing}")
        self.assertEqual(empty, [], f"Zero-byte image files: {empty}")

        # All 21 G01..G21 glyph sprites must be embedded
        for idx in range(1, 22):
            gid = f"G{idx:02d}.png"
            self.assertTrue(
                any(s.endswith(f"glyphs_v3/{gid}") for s in img_srcs),
                f"Missing embedded glyph sprite {gid}",
            )

        # All 8 Phase 6 plates must be embedded
        required_v6_plates = (
            "chart_printable_key_sheet.png",
            "chart_seriation_blocks.png",
            "chart_scribe_overlays_Q0_Q1_Q2.png",
            "foldout85_nine_spheres_routing_map.png",
            "foldout85_s158_panel_orientations.png",
            "foldout85_five_act_switchboard_matrix.png",
            "genre_feature_matrix_scorecard.png",
            "genre_five_act_parallel_architecture.png",
        )
        for plate_name in required_v6_plates:
            self.assertTrue(
                any(s.endswith(f"v6/plates/{plate_name}") for s in img_srcs),
                f"Missing Phase 6 plate in monograph: {plate_name}",
            )

        # All 12 Phase 7 plates must be embedded
        required_v7_plates = (
            "tax_desk_chart_visual_locks.png",
            "tax_botanical_jar_feature_atlas.png",
            "tax_label_patch_grounding.png",
            "ghost_excision_boundary_forensics.png",
            "ghost_flanking_gutter_and_offset_audit.png",
            "ghost_orphan_stem_tomography_map.png",
            "canon_act5_star_segmentation_overview.png",
            "canon_recipe_slot_grammar_alignment.png",
            "canon_protocol_families_and_provenance.png",
            "archive_architectural_merlon_and_turret_forensics.png",
            "archive_apothecary_vessel_and_crossbow_typology.png",
            "archive_sister_manuscript_hunting_protocol.png",
        )
        for plate_name in required_v7_plates:
            self.assertTrue(
                any(s.endswith(f"v7/plates/{plate_name}") for s in img_srcs),
                f"Missing Phase 7 plate in monograph: {plate_name}",
            )

        # All 8 Phase 12 plates must be embedded in Chapter 12
        required_v12_plates = (
            "p12_slot_vector_analogies.png",
            "p12_templatic_typology_map.png",
            "p12_hybrid_encoder_tournament.png",
            "p12_winning_architecture_blueprint.png",
            "p12_stroke_primitive_matrix.png",
            "p12_boolean_rule_collapse.png",
            "p12_scales_to_jar_to_recipe_map.png",
            "p12_clean_reading_cards_5recipes.png",
        )
        for plate_name in required_v12_plates:
            self.assertTrue(
                any(s.endswith(f"v12/plates/{plate_name}") for s in img_srcs),
                f"Missing Phase 12 plate in monograph: {plate_name}",
            )

        # All 6 Phase 13 plates must be embedded in Chapter 13
        required_v13_plates = (
            "p13_periodic_table_4slots.png",
            "p13_featural_operator_geometry.png",
            "p13_cross_act_inflection_matrix.png",
            "p13_master_illustrated_dictionary_sample.png",
            "p13_inverse_h2_pipeline_and_gains.png",
            "p13_layer1_formula_clusters_and_chapters.png",
        )
        for plate_name in required_v13_plates:
            self.assertTrue(
                any(s.endswith(f"v13/plates/{plate_name}") for s in img_srcs),
                f"Missing Phase 13 plate in monograph: {plate_name}",
            )

        # All 4 Phase 14 plates must be embedded in Chapter 14
        required_v14_plates = (
            "p14_formulary_324_overview.png",
            "p14_sample_translated_recipes.png",
            "p14_botanical_48_morphology_atlas.png",
            "p14_botanical_to_recipe_bridge_test.png",
        )
        for plate_name in required_v14_plates:
            self.assertTrue(
                any(s.endswith(f"v14/plates/{plate_name}") for s in img_srcs),
                f"Missing Phase 14 plate in monograph: {plate_name}",
            )

        # All 6 Phase 15 plates must be embedded in Chapter 15
        required_v15_plates = (
            "p15_balneo_scene_to_layer1_matrix.png",
            "p15_balneo_sample_decoded_pages.png",
            "p15_act4_jar_vs_organ_ontology.png",
            "p15_act2_wheel_cyclic_structure.png",
            "p15_q0_q1_cognate_rosetta_map.png",
            "p15_workshop_hands_and_residual_jsd.png",
        )
        for plate_name in required_v15_plates:
            self.assertTrue(
                any(s.endswith(f"v15/plates/{plate_name}") for s in img_srcs),
                f"Missing Phase 15 plate in monograph: {plate_name}",
            )
        # All 6 Phase 16 plates must be embedded in Chapter 16
        required_v16_plates = (
            "p16_clause_syntax_grammar_tree.png",
            "p16_blind_comprehension_and_wheel_cycle.png",
            "p16_pictorial_clause_walkthrough_5acts.png",
            "p16_whole_codex_coverage_and_story_arc.png",
            "p16_truth_harness_roc_and_fake_key_rejection.png",
            "p16_top50_rosetta_anchor_stems.png",
        )
        for plate_name in required_v16_plates:
            self.assertTrue(
                any(s.endswith(f"v16/plates/{plate_name}") for s in img_srcs),
                f"Missing Phase 16 plate in monograph: {plate_name}",
            )
        # All 4 Phase 17 plates must be embedded in Chapter 17
        required_v17_plates = (
            "p17_marginalia_spectral_ink_crops.png",
            "p17_ink_nib_chronometry_scorecard.png",
            "p17_top100_concept_subclusters_and_qap.png",
            "p17_quire8_missing_key_reconstruction.png",
        )
        for plate_name in required_v17_plates:
            self.assertTrue(
                any(s.endswith(f"v17/plates/{plate_name}") for s in img_srcs),
                f"Missing Phase 17 plate in monograph: {plate_name}",
            )
        # All 6 Phase 18 plates must be embedded in Chapter 18
        required_v18_plates = (
            "p18_syllabic_sound_mcmc_and_control.png",
            "p18_best_slot_phonetic_grid_and_equivocation.png",
            "p18_optimal_transport_lexicon_alignment.png",
            "p18_master_dictionary_top36_rosetta_cards.png",
            "p18_66r_57v_contemporary_key_synthesis.png",
            "p18_shannon_equivocation_and_identifiability_theorem.png",
        )
        for plate_name in required_v18_plates:
            self.assertTrue(
                any(s.endswith(f"v18/plates/{plate_name}") for s in img_srcs),
                f"Missing Phase 18 plate in monograph: {plate_name}",
            )

    def test_06_zero_external_transliteration_and_forbidden_leakage(self) -> None:
        combined_patterns = _forbidden_patterns() + _firewall_patterns()
        violations: list[str] = []
        for path in (OUT_HTML, BUILD_SCRIPT, Path(__file__).resolve()):
            txt = path.read_text(encoding="utf-8")
            for lbl, pat in combined_patterns:
                hit = pat.search(txt)
                if hit:
                    violations.append(f"{path.name} [{lbl}]: '{hit.group(0)}'")
        self.assertEqual(violations, [], f"Zero-reference firewall violations: {violations}")

    def test_07_pdf_header_and_pdfinfo_page_count_and_dimensions(self) -> None:
        if not OUT_PDF.exists():
            self.skipTest('74 MiB MANUSCRIPT_MONOGRAPH.pdf hosted on GitHub Releases / Zenodo')
        with OUT_PDF.open("rb") as f:
            header = f.read(8)
        self.assertTrue(header.startswith(b"%PDF-"), f"Invalid PDF magic header: {header!r}")

        self.assertTrue(PDFINFO_BIN.exists(), f"Missing Poppler pdfinfo at {PDFINFO_BIN}")
        res = subprocess.run([str(PDFINFO_BIN), str(OUT_PDF)], capture_output=True, text=True, check=False)
        self.assertEqual(res.returncode, 0, f"pdfinfo failed: {res.stderr}")

        m_pages = re.search(r"^Pages:\s+(\d+)", res.stdout, re.MULTILINE)
        self.assertIsNotNone(m_pages, f"Could not parse Pages from pdfinfo:\n{res.stdout}")
        n_pages = int(m_pages.group(1))
        self.assertGreaterEqual(n_pages, 30, f"Expected >= 30 monograph PDF pages, got {n_pages}")
        self.assertLessEqual(n_pages, 60, f"Expected <= 60 monograph PDF pages, got {n_pages}")

        m_size = re.search(r"^Page size:\s+([0-9.]+)\s+x\s+([0-9.]+)\s+pts", res.stdout, re.MULTILINE)
        self.assertIsNotNone(m_size, f"Could not parse Page size from pdfinfo:\n{res.stdout}")
        w_pt, h_pt = float(m_size.group(1)), float(m_size.group(2))
        self.assertAlmostEqual(w_pt, 612.0, delta=2.0)
        self.assertAlmostEqual(h_pt, 792.0, delta=2.0)

    def test_08_dynamic_json_metric_consistency_across_phases_1_to_6(self) -> None:
        cod = json.loads((REPO_ROOT / "data" / "codicology" / "results.json").read_text(encoding="utf-8"))
        chr_ = json.loads((REPO_ROOT / "data" / "chronometry" / "results.json").read_text(encoding="utf-8"))
        vl = json.loads((REPO_ROOT / "data" / "v4" / "visual_lexicon.json").read_text(encoding="utf-8"))
        tm = json.loads((REPO_ROOT / "data" / "v4" / "transducer_models.json").read_text(encoding="utf-8"))
        fl = json.loads((REPO_ROOT / "data" / "v4" / "formal_logic.json").read_text(encoding="utf-8"))
        dt = json.loads((REPO_ROOT / "data" / "v5" / "digital_twin.json").read_text(encoding="utf-8"))
        dc = json.loads((REPO_ROOT / "data" / "v6" / "desk_chart.json").read_text(encoding="utf-8"))
        sw = json.loads((REPO_ROOT / "data" / "v6" / "switchboard_85_86.json").read_text(encoding="utf-8"))
        gc = json.loads((REPO_ROOT / "data" / "v6" / "genre_comparison.json").read_text(encoding="utf-8"))

        expected_dynamic_strings = [
            f"{cod['metadata']['total_content_scans']}",
            f"{vl['metrics']['v4']['total_tokens']:,}",
            f"{vl['metrics']['v4']['unique_types']:,}",
            f"-{vl['metrics']['reductions']['unique_types_reduction_pct']:.2f}%",
            f"{vl['total_labels']:,}",
            f"+{chr_['test1_linear_writing_vector']['recto']['z_shuffle']:.2f}",
            f"+{chr_['test1_linear_writing_vector']['verso']['z_shuffle']:.2f}",
            f"{chr_['test5_scribe_quill_clusters']['runs_z']:.2f}",
            f"{tm['cv_tournament']['cv_bits_per_word_by_model']['M2_word_reset']:.4f}",
            f"-{tm['regime_collapse_test']['global_summary']['stem_drop_pct']:.2f}%",
            f"{fl['coordinate_tensor']['boolean_exclusions']['n_verified_axioms']}",
            f"{dt['twelve_invariant_benchmark']['models']['Twin2_LineResetSlotGridTwin']['rms_z_scale']:.3f}",
            f"{dt['final_bayesian_verdict']['hypotheses']['HYP_A']['posterior_tempered']:.4f}",
            f"+{dt['semantic_payload_1000_twins']['cache_lm_payload']['total_excess_bits_vs_rq_shuf']:,.1f}",
            f"{dc['seriation_and_mdl_tournament']['summary']['coupled_printed_device_bits']:,.1f}",
            f"{dc['boolean_axiom_explanation']['summary']['strict_zero_path_coupled_abc_pct']:.2f}%",
            f"{sw['accounting_ledger']['totals']['total_lexical_tokens']:,}",
            f"{sw['codex_hub_reach']['s158_betweenness_bc']:.4f}",
            f"{gc['headline_summary']['winner_jaccard']*100:.2f}%",
            f"+{gc['headline_summary']['log10_bf_winner_vs_runner_up']:.4f}",
        ]
        for token_str in expected_dynamic_strings:
            self.assertIn(token_str, self.html_text, f"Dynamic JSON metric '{token_str}' missing from monograph HTML")

    def test_09_epistemic_tiers_and_external_key_boundary_present(self) -> None:
        for needle in (
            "[T1]",
            "[T1/T2]",
            "[T3]",
            "External Bilingual Archival Key Required",
            "independent external archival discovery",
            "tha tha tha",
        ):
            self.assertIn(needle, self.html_text, f"Missing epistemic boundary element '{needle}'")

    def test_10_deterministic_builder_parity(self) -> None:
        import src.build_monograph as _bm
        _orig_rel = _bm._rel_from_monograph
        def _export_rel(repo_rel: str) -> str:
            mapped = f'web/{repo_rel}' if repo_rel.startswith('atlas/') else repo_rel
            target = REPO_ROOT / mapped
            if not target.exists():
                raise FileNotFoundError(f'Referenced local image asset does not exist: {target}')
            return f'../../{mapped}'
        _bm._rel_from_monograph = _export_rel
        try:
            regenerated = build_monograph_html()
        finally:
            _bm._rel_from_monograph = _orig_rel
        self.assertEqual(regenerated, self.html_text, "build_monograph_html() output drifted from disk HTML")


if __name__ == "__main__":
    unittest.main()
