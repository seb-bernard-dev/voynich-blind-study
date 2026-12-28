#!/usr/bin/env python3
"""Unit tests for Phase 3 Operational Clause Parser, 25 Cards & Practitioner's Guide."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from src import operational_translator as ot
from tests.test_atlas import _forbidden_patterns

REPO_ROOT = Path(__file__).resolve().parent.parent


def _synthetic_semantics() -> dict:
    return {
        "dictionary": {
            "prefixes": {
                "qo": {
                    "form": "qo",
                    "tier": "Tier 1",
                    "functional_role": "action operator prefix",
                    "gloss": "apply/process",
                    "evidence": {"family": "rosetta", "metric": "para_vs_label", "obs": 0.24, "null_mean": 0.04, "p": 0.0002, "q": 0.0008, "n": 1200},
                },
                "ok": {
                    "form": "ok",
                    "tier": "Tier 2",
                    "functional_role": "relational container prefix",
                    "gloss": "in/from-vessel",
                },
            },
            "suffixes": {
                "dy": {
                    "form": "dy",
                    "tier": "Tier 1",
                    "functional_role": "cadence closer line-final",
                    "gloss": "done/state",
                    "evidence": {"family": "position", "metric": "line_final", "obs": 0.42, "null_mean": 0.14, "p": 0.0002, "q": 0.001, "n": 900},
                }
            },
            "particles": {
                "si": {
                    "form": "si",
                    "tier": "Tier 2",
                    "functional_role": "connector particle",
                    "gloss": "and/next",
                }
            },
            "stems": {
                "kela": {
                    "form": "kela",
                    "tier": "Tier 3",
                    "functional_role": "citation nominal stem",
                    "gloss": "stem(kela)",
                    "object_class": "jar_vessel",
                }
            },
        }
    }


class TestOperationalTranslatorUnit(unittest.TestCase):
    def test_clean_gloss_no_midword_truncation(self) -> None:
        raw = "Structurally locked line-initial opener prefix; applies action across target stem without trailing ellipses..."
        out = ot.clean_gloss(raw, max_len=60)
        self.assertNotIn("...", out)
        self.assertNotIn("lockedd", out)
        self.assertNotIn("leaningd", out)
        self.assertLessEqual(len(out), 60)
        # Ensure cut happened at a clean boundary (next char in raw is delimiter or end)
        if len(out) < len(raw.rstrip(".")):
            self.assertIn(raw[len(out)], " ;,·/")

    def test_strict_tier_normalization_no_promotion(self) -> None:
        self.assertEqual(ot.normalize_tier("Tier 1"), "T1")
        self.assertEqual(ot.normalize_tier("Tier 2"), "T2")
        self.assertEqual(ot.normalize_tier("Tier 3"), "T3")
        self.assertEqual(ot.normalize_tier("exploratory"), "T3")
        self.assertEqual(ot.normalize_tier(None), "T3")
        self.assertEqual(ot.format_tier_badge("Tier 3"), "[T3]")

    def test_phrase_chunk_parsing_and_multiplicity(self) -> None:
        lex = ot.build_lexicon_index(_synthetic_semantics())
        line = ot.parse_line_into_chunks(
            ["okkela", "si", "qokela", "qokela", "kelady"],
            lex,
            line_idx=0,
            is_para_start=True,
        )
        self.assertEqual(line["n_words"], 5)
        self.assertEqual(line["multiplicity_max"], 2)
        self.assertEqual(line["stem_multiplicity_max"], 4)
        self.assertEqual(line["repeated_stems"].get("kela"), 4)
        chunk_types = [c["chunk_type"] for c in line["chunks"]]
        for ct in chunk_types:
            self.assertIn(ct, ot.VALID_CHUNK_TYPES)
        self.assertIn(ot.CHUNK_ACTION, chunk_types)
        self.assertIn(ot.CHUNK_CONNECTOR, chunk_types)
        self.assertIn(ot.CHUNK_CLOSER, chunk_types)
        self.assertTrue(any(c["multiplicity"] >= 2 for c in line["chunks"]))

    def test_entity_state_chain_extraction(self) -> None:
        lex = ot.build_lexicon_index(_synthetic_semantics())
        l0 = ot.parse_line_into_chunks(["okkela", "si", "qokela"], lex, line_idx=0, is_para_start=True)
        l1 = ot.parse_line_into_chunks(["qokela", "kelady"], lex, line_idx=1, is_para_start=False)
        chains = ot.extract_entity_state_chains([l0, l1], known_entity_stems={"kela"})
        self.assertTrue(any(c["stem"] == "kela" for c in chains))
        kela_chain = next(c for c in chains if c["stem"] == "kela")
        self.assertGreaterEqual(kela_chain["mentions"], 3)
        self.assertTrue(kela_chain["has_action"])
        self.assertTrue(kela_chain["has_terminal"])
        self.assertIn("->", kela_chain["chain_text"])

    def test_source_zero_external_leakage(self) -> None:
        src = (REPO_ROOT / "src" / "operational_translator.py").read_text(encoding="utf-8")
        violations = []
        for label, pat in _forbidden_patterns():
            hit = pat.search(src)
            if hit:
                violations.append(f"{label}: {hit.group(0)}")
        self.assertEqual(violations, [], f"Leakage in operational_translator.py: {violations}")


class TestOperationalTranslatorOutputs(unittest.TestCase):
    """End-to-end checks executed once Phase 3 outputs exist on disk."""

    def setUp(self) -> None:
        self.ready = (
            ot.OUTPUT_JSON_PATH.exists()
            and ot.OUTPUT_GUIDE_PATH.exists()
            and ot.SEMANTICS_V3_PATH.exists()
        )
        if not self.ready:
            self.skipTest("Phase 3 operational outputs not yet generated (waiting for codex-linker).")

    def test_25_cards_and_205_pages_schema(self) -> None:
        data = json.loads(ot.OUTPUT_JSON_PATH.read_text(encoding="utf-8"))
        cards = data["cards"]
        self.assertEqual(len(cards), 25)
        sids = {c["scan_id"] for c in cards}
        for pinned in ("S015", "S045", "S080", "S163", "S164", "S182", "S115", "S128", "S129", "S132", "S143", "S145", "S158", "S199", "S205", "S206", "S207"):
            self.assertIn(pinned, sids, f"Missing pinned card scan {pinned}")
        gcounts = data["summary"]["genre_counts"]
        for g in ot.GENRE_LABELS:
            self.assertEqual(gcounts.get(g), 5, f"Genre {g} count != 5: {gcounts}")
        self.assertEqual(len(data["pages_clauses"]), 205)

        for card in cards:
            for key in ("apparatus_profile", "cross_references", "interlinear_rows", "synthesis"):
                self.assertIn(key, card)
            for row in card["interlinear_rows"]:
                for bad in ("lockedd", "leaningd", "insufficient(", "Exploratory ungrounded"):
                    self.assertNotIn(bad, row["grounded_reading"])
                self.assertFalse(row["grounded_reading"].rstrip().endswith("+"))

    def test_tier_honesty_matches_semantics_v3(self) -> None:
        sem = json.loads(ot.SEMANTICS_V3_PATH.read_text(encoding="utf-8"))
        data = json.loads(ot.OUTPUT_JSON_PATH.read_text(encoding="utf-8"))
        lex = ot.build_lexicon_index(sem)
        self.assertEqual(data["summary"]["dictionary_tier_counts"], lex["tier_counts"])
        # If semantics has 0 Tier 1 entries, NO card row may claim [T1]!
        if lex["tier_counts"]["T1"] == 0:
            for card in data["cards"]:
                for row in card["interlinear_rows"]:
                    self.assertNotEqual(row["tier_badge"], "[T1]")

    def test_guide_and_plates_and_zero_leakage(self) -> None:
        guide = ot.OUTPUT_GUIDE_PATH.read_text(encoding="utf-8")
        self.assertGreater(len(guide), 15_000)
        for heading in (
            "## Part 1:",
            "## Part 2:",
            "## Part 3:",
            "## Part 4:",
            "## Part 5:",
        ):
            self.assertIn(heading, guide)
        self.assertEqual(len(re.findall(r"^### C\d{2}:", guide, re.M)), 25)

        for pname in ot.PLATE_NAMES:
            p = ot.PLATES_DIR / pname
            self.assertTrue(p.exists(), f"Missing plate {p}")
            self.assertGreater(p.stat().st_size, 40_000, f"Plate too small: {p}")

        violations = []
        for label, pat in _forbidden_patterns():
            hit = pat.search(guide)
            if hit:
                violations.append(f"guide:{label}:{hit.group(0)}")
        self.assertEqual(violations, [], f"Leakage in USABLE_DECIPHERMENT_GUIDE.md: {violations}")


if __name__ == "__main__":
    unittest.main()
