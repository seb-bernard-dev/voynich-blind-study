#!/usr/bin/env python3
"""Verification tests for Phase 2 Reference Grammar, 15-Passage Decoder, and Interlinear Plates."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from tests.test_atlas import _forbidden_patterns

REPO_ROOT = Path(__file__).resolve().parent.parent
GRAMMAR_MD = REPO_ROOT / "docs/phase_notes/GRAMMAR_AND_LEXICON.md"
READINGS_MD = REPO_ROOT / "docs/phase_notes/DECODED_READINGS.md"
FINDINGS_MD = REPO_ROOT / "docs/phase_notes/FINDINGS.md"
DECODER_SCRIPT = REPO_ROOT / "src" / "interlinear_decoder.py"
PLATES_DIR = REPO_ROOT / "data" / "lang" / "plates"

EXPECTED_PLATES = [
    "interlinear_botanical.png",
    "interlinear_catalog_jars.png",
    "interlinear_wheel.png",
    "interlinear_conduit.png",
    "interlinear_starred_recipes.png",
]


class TestInterlinearDecoder(unittest.TestCase):
    def test_required_outputs_and_plates_exist(self) -> None:
        self.assertTrue(GRAMMAR_MD.exists(), "Missing GRAMMAR_AND_LEXICON.md")
        self.assertGreater(GRAMMAR_MD.stat().st_size, 30_000)
        self.assertTrue(READINGS_MD.exists(), "Missing DECODED_READINGS.md")
        self.assertGreater(READINGS_MD.stat().st_size, 50_000)
        for name in EXPECTED_PLATES:
            p = PLATES_DIR / name
            self.assertTrue(p.exists(), f"Missing plate {p}")
            self.assertGreater(p.stat().st_size, 50_000, f"Plate too small: {p}")

    def test_grammar_and_lexicon_completeness(self) -> None:
        txt = GRAMMAR_MD.read_text(encoding="utf-8")
        for heading in (
            "## 1. Canonical Alphabet",
            "## 2. Morphological Grammar",
            "## 3. Clause & Discourse Syntax",
            "## 4. Confidence-Graded Morpheme & Top-300 Productive Root Lexicon",
            "### 4.5 Top-300 Productive Root Lexicon",
        ):
            self.assertIn(heading, txt, f"Missing required section: {heading}")
        # Verify exact 300 productive root rows
        idx = txt.index("### 4.5 Top-300 Productive Root Lexicon")
        rows = [line for line in txt[idx:].splitlines() if line.startswith("| **`")]
        self.assertEqual(len(rows), 300, f"Expected 300 root rows, found {len(rows)}")
        # Verify honest Tier counts match semantics.json
        sem = json.loads((REPO_ROOT / "data" / "lang" / "semantics.json").read_text(encoding="utf-8"))
        tc = sem["semantic_dictionary"]["tier_counts"]
        self.assertIn(f"Tier 1 = {tc['Tier 1']}", txt)
        self.assertIn(f"Tier 2 = {tc['Tier 2']}", txt)
        self.assertIn(f"Tier 3 = {tc['Tier 3']}", txt)
        # Ensure cluster_level null wasn't dropped
        self.assertNotIn("vs null `0.00%` (`z = +0.00`)", txt)

    def test_15_passages_with_5_aligned_tiers(self) -> None:
        txt = READINGS_MD.read_text(encoding="utf-8")
        matches = re.findall(r"^## (P\d{2}): (S\d{3})", txt, re.M)
        self.assertEqual(len(matches), 15, f"Expected 15 passages, found {len(matches)}: {matches}")
        sids = {sid for _, sid in matches}
        # Confirm every genre represented + S207 internal forensic parse
        for required_sid in ("S015", "S019", "S080", "S163", "S182", "S115", "S128", "S129", "S143", "S145", "S158", "S205", "S206", "S207"):
            self.assertIn(required_sid, sids, f"Missing required passage {required_sid}")
        # Every passage must have all 5 tier labels and honest Tier-1/2 vs Tier-3 summaries
        for marker in ("#### (1)", "**(2) Text**", "**(3) Morph**", "**(4) POS/Role**", "**(5) Gloss**"):
            count = txt.count(marker)
            self.assertGreaterEqual(count, 15, f"Marker {marker} appeared only {count} times")
        self.assertEqual(txt.count("Proven Structural Facts (Tier 1–2):"), 15)
        self.assertEqual(txt.count("Working Operational Reading (Tier 3 — Exploratory):"), 15)
        # Ensure S207 forensic table included
        self.assertIn("Internal `+`-Segmented Hybrid Block Forensics (`S207` / `116v`)", txt)

    def test_zero_external_knowledge_leakage(self) -> None:
        patterns = _forbidden_patterns()
        violations: list[str] = []
        for path in (GRAMMAR_MD, READINGS_MD, FINDINGS_MD, DECODER_SCRIPT):
            text = path.read_text(encoding="utf-8")
            for label, pat in patterns:
                hit = pat.search(text)
                if hit:
                    violations.append(f"{path.name}: {label} matched '{hit.group(0)}'")
        self.assertEqual(violations, [], f"Tabula rasa leakage detected: {violations}")


if __name__ == "__main__":
    unittest.main()
