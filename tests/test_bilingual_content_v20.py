#!/usr/bin/env python3
"""Unit tests for Phase 20 Track #1 (`french-edition-v20`) Bilingual Content Deliverables.

Verifies:
  1. All Track #1 deliverables exist and zero stray .tmp files remain
  2. Complete bilingual JSON schema (`en` & `fr_ca`) across UI, quick_story, 8 chapters,
     all 18 passages, 10 concordance pillars, 18 timeline phases, 14 museum plates, and tables
  3. Natural Canadian French (`fr-CA`) accents (`é, è, ê, à, ç, ô, î, û, œ`), French guillemets
     `« … »`, zero straight double quotes in FR prose, and zero untranslated English boilerplate leaks
  4. Exact numeric parity against Phase 19 verified JSONs (`scholarship_concordance_v19.json`,
     `human_translations_18.json`, `data/v17/marginalia_ink_forensics.json`)
  5. Zero cryptic internal code leaks & zero invented botanical species names (EN & FR)
  6. 5-Minute Quick Stories (EN & FR-CA) structure, analogies, CR238 & CR014 recipes, honest mystery
  7. Complete Canadian French Flagship Report (`VOYNICH_RAPPORT_FINAL_FR_CA.md`) sections, 18 passages,
     10 pillars, 18 phases, 14 museum plates, and well-formed Markdown tables
  8. Official Yale Beinecke MS 408 attribution (`2002046` + URL) and Sébastien Bernard direction credit
  9. All referenced image paths in `bilingual_content_v20.json` & Markdown exist and are non-empty
 10. Chamber-1 Frozen Blind Proof Vault (`RELEASE_SHA256_V18.txt` 23/23 OK) AND Phase 19 English
     Flagship Report (`VOYNICH_FINAL_HUMAN_REPORT.md/.html/.pdf`) strictly untouched
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import unittest
from pathlib import Path
from typing import Any

from src.build_bilingual_content_v20 import (
    BEINECKE_URL,
    DIRECTION_CREDIT_EN,
    DIRECTION_CREDIT_FR,
    FORBIDDEN_EN_LEAKS_IN_FR,
    FORBIDDEN_PROSE_PATTERNS,
    FORBIDDEN_SPECIES_NAMES,
    FORBIDDEN_SPECIES_NAMES_FR,
    YALE_REPO_FR,
    YALE_REPO_FR_DE,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
PUB_DIR = REPO_ROOT / "public_edition"

BILINGUAL_JSON = PUB_DIR / "data" / "bilingual_content_v20.json"
QUICK_EN_MD = REPO_ROOT / "VOYNICH_QUICK_STORY_EN.md"
QUICK_FR_MD = REPO_ROOT / "VOYNICH_HISTOIRE_RAPIDE_FR_CA.md"
REPORT_FR_MD = REPO_ROOT / "VOYNICH_RAPPORT_FINAL_FR_CA.md"

CONCORDANCE_JSON = PUB_DIR / "data" / "scholarship_concordance_v19.json"
TRANSLATIONS_JSON = PUB_DIR / "data" / "human_translations_18.json"
INK_JSON = REPO_ROOT / "data" / "v17" / "marginalia_ink_forensics.json"
V18_SHA256 = REPO_ROOT / "RELEASE_SHA256_V18.txt"
V19_SHA256 = REPO_ROOT / "PUBLIC_RELEASE_SHA256_V19.txt"


def _collect_strings(obj: Any, skip_keys: set[str]) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []

    def _walk(node: Any, path: str) -> None:
        if isinstance(node, str):
            out.append((path, node))
        elif isinstance(node, list):
            for i, item in enumerate(node):
                _walk(item, f"{path}[{i}]")
        elif isinstance(node, dict):
            for k, v in node.items():
                if k in skip_keys:
                    continue
                _walk(v, f"{path}.{k}")

    _walk(obj, "root")
    return out


class TestBilingualContentV20(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = json.loads(BILINGUAL_JSON.read_text(encoding="utf-8"))
        cls.conc = json.loads(CONCORDANCE_JSON.read_text(encoding="utf-8"))
        cls.trans = json.loads(TRANSLATIONS_JSON.read_text(encoding="utf-8"))
        cls.ink = json.loads(INK_JSON.read_text(encoding="utf-8"))
        cls.quick_en = QUICK_EN_MD.read_text(encoding="utf-8")
        cls.quick_fr = QUICK_FR_MD.read_text(encoding="utf-8")
        cls.report_fr = REPORT_FR_MD.read_text(encoding="utf-8")

    def test_01_all_owned_deliverables_exist_and_no_tmp_files(self) -> None:
        for path, min_bytes in (
            (BILINGUAL_JSON, 250_000),
            (QUICK_EN_MD, 10_000),
            (QUICK_FR_MD, 11_000),
            (REPORT_FR_MD, 55_000),
        ):
            self.assertTrue(path.is_file(), f"Missing deliverable: {path}")
            self.assertGreater(path.stat().st_size, min_bytes, f"Unexpectedly small deliverable: {path}")

        tmp_pub = list(PUB_DIR.rglob("*.tmp*"))
        tmp_root = [p for p in REPO_ROOT.iterdir() if p.is_file() and ".tmp" in p.name]
        self.assertEqual(tmp_pub, [], f"Stray .tmp files in public_edition/: {tmp_pub}")
        self.assertEqual(tmp_root, [], f"Stray .tmp files in repo root: {tmp_root}")

    def test_02_bilingual_json_schema_completeness_en_and_fr_ca(self) -> None:
        d = self.data
        for key in (
            "metadata",
            "ui",
            "quick_story",
            "chapters",
            "passages_18",
            "concordance_10",
            "timeline_18",
            "plates_14",
            "tables",
        ):
            self.assertIn(key, d, f"Missing top-level key '{key}' in bilingual_content_v20.json")

        self.assertEqual(d["metadata"]["languages"], ["en", "fr_ca"])

        # UI keys complete in BOTH en & fr_ca
        for lang in ("en", "fr_ca"):
            ui = d["ui"][lang]
            for req in (
                "html_lang",
                "page_title",
                "nav",
                "hero",
                "cta_buttons",
                "kpi_cards",
                "sections",
                "filters",
                "search_placeholder",
                "passage_card_labels",
                "table_headers",
                "lightbox",
                "footer",
            ):
                self.assertIn(req, ui, f"Missing ui.{lang}.{req}")
            self.assertEqual(len(ui["kpi_cards"]), 6)
            self.assertGreaterEqual(len(ui["cta_buttons"]), 8)

            # Quick story complete in BOTH en & fr_ca
            qs = d["quick_story"][lang]
            self.assertEqual(len(qs["discoveries"]), 5)
            self.assertEqual(len(qs["recipes"]), 2)
            self.assertEqual([r["recipe_id"] for r in qs["recipes"]], ["CR238", "CR014"])
            self.assertTrue(qs["still_secret"]["body_paragraphs"])

            # All 8 chapters (Prologue + Chapters 1–7)
            chs = d["chapters"][lang]
            self.assertEqual(len(chs), 8)
            self.assertEqual(
                [c["id"] for c in chs],
                ["ch-prologue", "ch-1", "ch-2", "ch-3", "ch-4", "ch-5", "ch-6", "ch-7"],
            )

        # All 18 passages, 10 concordance pillars, 18 timeline phases, 14 museum plates
        self.assertEqual(len(d["passages_18"]), 18)
        self.assertEqual([p["passage_id"] for p in d["passages_18"]], [f"P{i:02d}" for i in range(1, 19)])
        for p in d["passages_18"]:
            for lang in ("en", "fr_ca"):
                blk = p[lang]
                for field in (
                    "title",
                    "section_title",
                    "visual_description",
                    "t1_tag",
                    "t1_headline",
                    "t1_narrative",
                    "t1_steps",
                    "t1_highlights",
                    "t3_tag",
                    "t3_reading",
                    "t3_terms",
                    "t3_boundary",
                ):
                    self.assertTrue(blk[field], f"Empty {p['passage_id']}.{lang}.{field}")
            self.assertEqual(len(p["en"]["t1_steps"]), len(p["fr_ca"]["t1_steps"]))
            self.assertEqual(len(p["en"]["t3_terms"]), len(p["fr_ca"]["t3_terms"]))

        self.assertEqual(len(d["concordance_10"]), 10)
        for pil in d["concordance_10"]:
            for lang in ("en", "fr_ca"):
                for f in ("title", "verdict_badge", "classical_scholarship", "blind_discovery", "convergence_vs_advance"):
                    self.assertTrue(pil[lang][f], f"Empty concordance {pil['pillar_id']}.{lang}.{f}")

        self.assertEqual(len(d["timeline_18"]), 18)
        for ph in d["timeline_18"]:
            for lang in ("en", "fr_ca"):
                for f in ("epoch", "title", "goal", "breakthrough", "honest_falsification"):
                    self.assertTrue(ph[lang][f], f"Empty timeline P{ph['phase']:02d}.{lang}.{f}")

        self.assertEqual(len(d["plates_14"]), 14)
        for pl in d["plates_14"]:
            for lang in ("en", "fr_ca"):
                self.assertTrue(pl[lang]["title"])
                self.assertTrue(pl[lang]["caption"])

        self.assertEqual(len(d["tables"]["ink_forensics"]), 7)
        self.assertEqual(len(d["tables"]["five_act_workflow"]), 6)
        self.assertEqual(len(d["tables"]["equivocation_stages"]), 6)

    def test_03_canadian_french_accents_guillemets_and_zero_en_boilerplate_leaks(self) -> None:
        # Verify genuine Canadian French accents & guillemets in all French docs
        for name, txt in (
            ("VOYNICH_HISTOIRE_RAPIDE_FR_CA.md", self.quick_fr),
            ("VOYNICH_RAPPORT_FINAL_FR_CA.md", self.report_fr),
        ):
            for ch in ("é", "è", "ê", "à", "ç", "«", "»"):
                self.assertIn(ch, txt, f"Missing French character '{ch}' in {name}")
            self.assertNotIn('"', txt, f"Straight double quote found in French doc {name}")
            self.assertNotIn("`0` verbes", txt, f"French singular/plural defect '`0` verbes' in {name}")
            self.assertNotIn("`1` verbes", txt, f"French singular/plural defect '`1` verbes' in {name}")
            for leak in FORBIDDEN_EN_LEAKS_IN_FR:
                self.assertNotIn(leak, txt, f"English boilerplate leak '{leak}' in {name}")

        # Verify ALL fr_ca trees inside JSON have accents and zero English boilerplate leaks
        skip = {
            "href", "url", "image", "hero_image", "image_repo", "src", "pub_rel", "repo_rel",
            "thumb_rel", "mini_rel", "id", "recipe_id", "scan_id", "folio", "section_id",
            "verdict_key", "epoch_key", "badge_tone", "fig_num", "html_lang",
            "verify_cmd_tests", "verify_cmd_sha", "facsimile_id", "title_html",
        }
        fr_blocks = [
            ("ui.fr_ca", self.data["ui"]["fr_ca"]),
            ("quick_story.fr_ca", self.data["quick_story"]["fr_ca"]),
            ("chapters.fr_ca", self.data["chapters"]["fr_ca"]),
            ("passages_18.fr_ca", [p["fr_ca"] for p in self.data["passages_18"]]),
            ("concordance_10.fr_ca", [c["fr_ca"] for c in self.data["concordance_10"]]),
            ("timeline_18.fr_ca", [t["fr_ca"] for t in self.data["timeline_18"]]),
            ("plates_14.fr_ca", [pl["fr_ca"] for pl in self.data["plates_14"]]),
            ("tables.fr_ca", {k: [r["fr_ca"] for r in v] for k, v in self.data["tables"].items()}),
        ]
        for label, block in fr_blocks:
            joined = " ".join(s for _, s in _collect_strings(block, skip))
            for ch in ("é", "è", "à"):
                self.assertIn(ch, joined, f"Missing French accent '{ch}' in {label}")
            for path, s in _collect_strings(block, skip):
                self.assertNotIn('"', s, f"Straight double quote in {label}:{path}")
                for leak in FORBIDDEN_EN_LEAKS_IN_FR:
                    self.assertNotIn(leak, s, f"English leak '{leak}' in {label}:{path}")

    def test_04_exact_metric_parity_against_phase19_jsons(self) -> None:
        # Per-passage numeric parity against human_translations_18.json
        src_by_id = {p["passage_id"]: p for p in self.trans["passages_18"]}
        for p in self.data["passages_18"]:
            src = src_by_id[p["passage_id"]]
            self.assertEqual(p["folio"], src["folio"])
            self.assertEqual(p["scan_id"], src["scan_id"])
            self.assertEqual(p["t1_metrics"], src["layer_b_proven_operational_english"]["exact_verified_metrics"])
            self.assertEqual(p["t3_uncertainty"], src["layer_c_guild_candidate_reading"]["uncertainty_metrics"])

        # Top-level verified metrics parity
        self.assertEqual(self.data["metadata"]["verified_metrics"], self.conc["verified_metrics"])

        # Ink forensics parity
        ink_sites = self.ink["primary_sites"]
        for row in self.data["tables"]["ink_forensics"]:
            src_ink = ink_sites[row["site_key"]]
            self.assertAlmostEqual(row["dm_joint"], round(float(src_ink["dm_joint"]), 2), places=2)
            self.assertAlmostEqual(row["dm_ink"], round(float(src_ink["dm_ink"]), 2), places=2)
            self.assertAlmostEqual(row["dm_nib"], round(float(src_ink["dm_nib"]), 2), places=2)

        # Headline numbers verified in English Quick Story
        for needle in (
            "205", "324", "35,816", "638", "0.4742", "8.81", "2.75", "10.82",
            "4.64", "6.58", "4.53", "-81.6%", "12.705", "2.341", "6.92×", "7.14",
            "0.999", "0 out of 14", "89.5%", "18", "168", "68.54%",
        ):
            self.assertIn(needle, self.quick_en, f"Missing metric '{needle}' in VOYNICH_QUICK_STORY_EN.md")

        # Headline numbers verified in Canadian French Quick Story & Flagship Report
        for doc_name, txt in (
            ("VOYNICH_HISTOIRE_RAPIDE_FR_CA.md", self.quick_fr),
            ("VOYNICH_RAPPORT_FINAL_FR_CA.md", self.report_fr),
        ):
            for needle in (
                "205", "324", "35 816", "638", "0,4742", "8,81", "2,75", "10,82",
                "4,64", "6,58", "4,53", "-81,6 %", "12,705", "2,341", "6,92×", "7,14",
                "0,999", "89,5 %", "18", "168", "68,54 %",
            ):
                self.assertIn(needle, txt, f"Missing metric '{needle}' in {doc_name}")

    def test_05_zero_cryptic_code_leaks_and_zero_invented_botanical_species(self) -> None:
        corpus = [
            ("bilingual_content_v20.json", BILINGUAL_JSON.read_text(encoding="utf-8")),
            ("VOYNICH_QUICK_STORY_EN.md", self.quick_en),
            ("VOYNICH_HISTOIRE_RAPIDE_FR_CA.md", self.quick_fr),
            ("VOYNICH_RAPPORT_FINAL_FR_CA.md", self.report_fr),
        ]
        for name, txt in corpus:
            for pat in FORBIDDEN_PROSE_PATTERNS:
                self.assertNotIn(pat, txt, f"Cryptic code leak '{pat}' in {name}")
            low = txt.lower()
            for sp in FORBIDDEN_SPECIES_NAMES:
                self.assertIsNone(
                    re.search(rf"\b{re.escape(sp)}\b", low),
                    f"Hallucinated EN botanical species '{sp}' in {name}",
                )
            for sp_fr in FORBIDDEN_SPECIES_NAMES_FR:
                self.assertIsNone(
                    re.search(rf"\b{re.escape(sp_fr)}\b", low),
                    f"Hallucinated FR botanical species '{sp_fr}' in {name}",
                )

    def test_06_quick_stories_structure_analogies_recipes_and_honest_mystery(self) -> None:
        # EN Quick Story
        for needle in (
            "blindfolded like detectives",
            "1-page workshop cheat sheet",
            "illustrated IKEA recipe book",
            "chemical fingerprints in the ink",
            "CR238",
            "113r",
            "CR014",
            "103r",
            "thaqo thaqo",
            "50r",
            "88v–89r",
            "59–64",
        ):
            self.assertIn(needle, self.quick_en, f"Missing quick-story element '{needle}' in EN")

        # FR-CA Quick Story
        for needle in (
            "les yeux bandés",
            "aide-mémoire d'atelier d'une seule page",
            "livre de recettes illustré à la IKEA",
            "empreintes chimiques de l'encre",
            "CR238",
            "113r",
            "CR014",
            "103r",
            "thaqo thaqo",
            "50r",
            "88v–89r",
            "59–64",
        ):
            self.assertIn(needle, self.quick_fr, f"Missing quick-story element '{needle}' in FR-CA")

    def test_07_french_flagship_report_complete_sections_plates_and_valid_tables(self) -> None:
        txt = self.report_fr
        for heading in (
            "## Prologue et verdict exécutif",
            "## Chapitre 1 —",
            "## Chapitre 2 —",
            "## Chapitre 3 —",
            "## Chapitre 4 —",
            "## Chapitre 5 —",
            "## Chapitre 6 —",
            "## Chapitre 7 —",
            "### Liste de vérification archivistique en 60 secondes",
            "### Remerciements institutionnels et vérification ouverte",
        ):
            self.assertIn(heading, txt, f"Missing section heading '{heading}' in VOYNICH_RAPPORT_FINAL_FR_CA.md")

        # All 18 passages present
        for i in range(1, 19):
            self.assertIn(f"#### P{i:02d} ·", txt, f"Missing passage P{i:02d} in VOYNICH_RAPPORT_FINAL_FR_CA.md")

        # All 18 timeline rows present
        for i in range(1, 19):
            self.assertIn(f"| **P{i:02d}** |", txt, f"Missing timeline row P{i:02d} in VOYNICH_RAPPORT_FINAL_FR_CA.md")

        # All 14 museum figures embedded
        imgs = re.findall(r"!\[Figure (\d+)[^\]]*\]\(([^)]+)\)", txt)
        self.assertEqual([n for n, _ in imgs], [str(i) for i in range(1, 15)])
        for _, rel in imgs:
            p = REPO_ROOT / rel
            self.assertTrue(p.is_file() and p.stat().st_size > 10_000, f"Missing report figure: {rel}")

        # Verify every Markdown table row has matching column count (no unescaped pipe breaks)
        lines = txt.splitlines()
        cur_cols: int | None = None
        for idx, ln in enumerate(lines, 1):
            if ln.startswith("|") and ln.endswith("|"):
                # Split on unescaped '|'
                cells = re.split(r"(?<!\\)\|", ln.strip("|"))
                if cur_cols is None:
                    cur_cols = len(cells)
                else:
                    self.assertEqual(
                        len(cells),
                        cur_cols,
                        f"Broken Markdown table column count at line {idx}: expected {cur_cols}, got {len(cells)}",
                    )
            else:
                cur_cols = None

    def test_08_official_yale_beinecke_attribution_and_sebastien_bernard_credits(self) -> None:
        # English Quick Story
        for needle in (
            DIRECTION_CREDIT_EN,
            "Beinecke MS 408",
            "Beinecke Rare Book and Manuscript Library, Yale University",
            "2002046",
            BEINECKE_URL,
        ):
            self.assertIn(needle, self.quick_en)

        # Canadian French documents
        for name, txt in (
            ("VOYNICH_HISTOIRE_RAPIDE_FR_CA.md", self.quick_fr),
            ("VOYNICH_RAPPORT_FINAL_FR_CA.md", self.report_fr),
        ):
            for needle in (
                DIRECTION_CREDIT_FR,
                "Beinecke MS 408",
                YALE_REPO_FR,
                YALE_REPO_FR_DE,
                "2002046",
                BEINECKE_URL,
            ):
                self.assertIn(needle, txt, f"Missing attribution '{needle}' in {name}")

    def test_09_all_referenced_images_exist_on_disk(self) -> None:
        paths_to_check: set[Path] = set()
        for pl in self.data["plates_14"]:
            paths_to_check.add(REPO_ROOT / pl["repo_rel"])
            paths_to_check.add((PUB_DIR / pl["pub_rel"]).resolve())
        for p in self.data["passages_18"]:
            paths_to_check.add(REPO_ROOT / p["thumb_path"])
            paths_to_check.add((PUB_DIR / p["thumb_rel"]).resolve())
            for ing in p["ingredients"]:
                paths_to_check.add(REPO_ROOT / ing["mini_crop_path"])
                paths_to_check.add((PUB_DIR / ing["mini_rel"]).resolve())
        for lang in ("en", "fr_ca"):
            qs = self.data["quick_story"][lang]
            paths_to_check.add((PUB_DIR / qs["intro"]["hero_image"]).resolve())
            for d in qs["discoveries"]:
                paths_to_check.add((PUB_DIR / d["image"]).resolve())
            for r in qs["recipes"]:
                paths_to_check.add((PUB_DIR / r["image"]).resolve())
                for c in r["inline_crops"]:
                    paths_to_check.add((PUB_DIR / c["src"]).resolve())
        for p in paths_to_check:
            self.assertTrue(p.is_file() and p.stat().st_size > 500, f"Broken or empty image reference: {p}")

    def test_10_chamber1_and_v19_english_report_strictly_untouched(self) -> None:
        # 1. Verify Chamber-1 frozen vault (23/23 OK)
        chk = subprocess.run(
            ["shasum", "-a", "256", "-c", str(V18_SHA256)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        self.assertEqual(chk.returncode, 0, f"Chamber-1 RELEASE_SHA256_V18.txt check failed!\n{chk.stdout}\n{chk.stderr}")
        ok_lines = [ln for ln in chk.stdout.splitlines() if ln.strip().endswith(": OK")]
        self.assertEqual(len(ok_lines), 23, f"Expected 23/23 OK in RELEASE_SHA256_V18.txt, got {len(ok_lines)}")

        # 2. Verify Phase 19 English Flagship Report (.md / .html / .pdf) untouched
        v19_hashes: dict[str, str] = {}
        for ln in V19_SHA256.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                digest, rel = ln.split(None, 1)
                v19_hashes[rel.strip()] = digest.strip()
        for rel in (
            "VOYNICH_FINAL_HUMAN_REPORT.pdf",
            "VOYNICH_FINAL_HUMAN_REPORT.md",
            "public_edition/VOYNICH_FINAL_HUMAN_REPORT.html",
        ):
            actual = hashlib.sha256((REPO_ROOT / rel).read_bytes()).hexdigest()
            self.assertEqual(actual, v19_hashes[rel], f"Forbidden modification detected in {rel}!")


if __name__ == "__main__":
    unittest.main()
