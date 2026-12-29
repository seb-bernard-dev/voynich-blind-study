#!/usr/bin/env python3
"""Verification suite for the offline Codex Observatory (atlas/index.html) and FINDINGS.md."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
ATLAS_HTML = REPO_ROOT / "web" / "atlas" / "index.html"
ATLAS_DIR = REPO_ROOT / "web" / "atlas"
FINDINGS_MD = REPO_ROOT / "docs/phase_notes/FINDINGS.md"
BUILD_SCRIPT = REPO_ROOT / "src" / "build_atlas.py"


def _forbidden_patterns() -> list[tuple[str, re.Pattern[str]]]:
    """Assemble forbidden external-reference terms dynamically to avoid self-hits."""
    raw_terms = [
        ("ext_name_1", "".join(["voy", "nich"])),
        ("ext_name_2", "".join(["curr", "ier"])),
        ("ext_name_3", "".join(["beine", "cke"])),
        ("ext_name_4", "".join(["ms", r"\s*408"])),
        ("ext_name_5", "".join(["zand", "bergen"])),
        ("ext_name_6", "".join(["taka", "hashi"])),
        ("ext_name_7", "".join(["eva", r"\b"])),
        ("ext_name_8", "".join(["voyni", "chese"])),
        ("ext_name_9", "".join(["mar", "ci"])),
        ("ext_name_10", "".join(["kir", "cher"])),
        ("ext_name_11", "".join(["rudol", "ph"])),
        ("ext_name_12", "".join(["wilf", "rid"])),
        ("ext_name_13", "".join(["man", "ti", "s"])),
        ("ext_name_14", "".join(["bal", "neo", "lo", "gy"])),
        ("ext_name_15", "".join(["zod", "iac"])),
        ("ext_name_16", "".join(["naib", "be"])),
        ("ext_name_17", "".join(["latin"])),
        ("ext_name_18", "".join(["hebr", "ew"])),
        ("ext_name_19", "".join(["arab", "ic"])),
        ("ext_name_20", "".join(["italian"])),
        ("ext_name_21", "".join(["occ", "itan"])),
        ("ext_name_22", "".join(["stego", "graphia"])),
        ("ext_name_23", "".join(["trith", "emius"])),
        ("ext_name_24", "".join(["card", "an"])),
        ("ext_name_25", "".join(["rugg", "iero"])),
        ("ext_name_26", "".join(["bold", "o"])),
        ("ext_name_27", "".join(["yale"])),
        ("ext_name_28", "".join(["prague"])),
    ]
    out: list[tuple[str, re.Pattern[str]]] = []
    for label, expr in raw_terms:
        pat = re.compile(r"\b" + expr + ("" if expr.endswith(r"\b") else r"\b"), re.IGNORECASE)
        out.append((label, pat))
    return out


class TestAtlasBuild(unittest.TestCase):
    def test_required_outputs_exist(self) -> None:
        self.assertTrue(ATLAS_HTML.exists(), f"Missing {ATLAS_HTML}")
        self.assertGreater(ATLAS_HTML.stat().st_size, 10_000, "atlas/index.html is unexpectedly small")
        self.assertTrue(FINDINGS_MD.exists(), f"Missing {FINDINGS_MD}")
        self.assertGreater(FINDINGS_MD.stat().st_size, 1_500, "FINDINGS.md is unexpectedly small")

    def test_zero_external_urls_and_cdns(self) -> None:
        html_text = ATLAS_HTML.read_text(encoding="utf-8")
        # Reject any http://, https://, or protocol-relative CDN URLs in attributes or CSS/JS
        url_hits = re.findall(r"(?:https?://[^\s\"'<>)]+|//(?:cdn|fonts|unpkg|jsdelivr|cdnjs)[^\s\"'<>)]+)", html_text, re.IGNORECASE)
        # Allow standard XML/SVG namespace URI required by createElementNS()
        disallowed = [u for u in url_hits if u.lower() != "http://www.w3.org/2000/svg"]
        self.assertEqual(disallowed, [], f"Found external URLs in atlas/index.html: {disallowed[:5]}")
        self.assertNotIn("fetch(", html_text, "atlas/index.html must not rely on fetch() for file:// compatibility")

    def test_embedded_json_valid_and_complete(self) -> None:
        html_text = ATLAS_HTML.read_text(encoding="utf-8")
        m = re.search(r'<script\s+id="atlas-data"\s+type="application/json">(.*?)</script>', html_text, re.DOTALL)
        self.assertIsNotNone(m, "Embedded atlas-data JSON script block not found")
        raw_json = m.group(1).replace(r"<\/", "</").replace(r"<\!--", "<!--")
        payload = json.loads(raw_json)
        self.assertIsInstance(payload, dict)

        for key in ("manifest", "codicology", "chronometry", "topology", "grammar", "rosetta", "lang", "v3", "v4", "v5", "v6", "v7", "plates"):
            self.assertIn(key, payload, f"Missing top-level payload key: {key}")

        # Phase 2 Observatory v2 studio data verification
        lang = payload["lang"]
        self.assertGreaterEqual(lang["alphabet"]["num_graphemes"], 18)
        self.assertLessEqual(lang["alphabet"]["num_graphemes"], 25)
        self.assertEqual(len(lang["semantics"]["dictionary"]), 340)
        self.assertEqual(len(lang["passages"]), 15)
        self.assertEqual(len(lang["live_corpus"]["p"]), 205)
        for tab_id in ("tab-alphabet", "tab-lexicon", "tab-decoder", "tab-v6-chart", "tab-v6-switchboard", "tab-v7-taxonomy-ghosts", "tab-v7-recipes-archive"):
            self.assertIn(tab_id, html_text, f"Missing Observatory studio panel: {tab_id}")

        scans = payload["manifest"]["scans"]
        content_scans = [s for s in scans if s.get("is_content")]
        self.assertEqual(len(content_scans), 205, f"Expected 205 content scans, got {len(content_scans)}")
        expected_missing = [12, 59, 60, 61, 62, 63, 64, 74, 91, 92, 97, 98, 109, 110]
        self.assertEqual(sorted(payload["manifest"]["missing_folios"]), expected_missing)

    def test_all_relative_assets_resolve(self) -> None:
        html_text = ATLAS_HTML.read_text(encoding="utf-8")
        m = re.search(r'<script\s+id="atlas-data"\s+type="application/json">(.*?)</script>', html_text, re.DOTALL)
        self.assertIsNotNone(m)
        payload = json.loads(m.group(1).replace(r"<\/", "</").replace(r"<\!--", "<!--"))

        # Check all HTML src/href attributes pointing to assets/
        attr_refs = set(re.findall(r'(?:src|href)=["\'](assets/[^"\']+)["\']', html_text))

        # Check all JSON-referenced relative paths
        json_refs: set[str] = set()
        for s in payload["manifest"]["scans"]:
            if s.get("thumb"):
                json_refs.add(s["thumb"])
        for rad in payload["topology"]["codebook"].get("radicals", []):
            if rad.get("crop_rel"):
                json_refs.add(rad["crop_rel"])
        if payload["topology"]["codebook"].get("sprite_sheet_rel"):
            json_refs.add(payload["topology"]["codebook"]["sprite_sheet_rel"])
        for domain_plates in payload["plates"].values():
            for p in domain_plates:
                if p.get("path"):
                    json_refs.add(p["path"])

        all_refs = attr_refs | json_refs
        self.assertGreater(len(all_refs), 200, f"Expected >200 asset references, got {len(all_refs)}")
        missing = sorted(r for r in all_refs if not (ATLAS_DIR / r).exists())
        self.assertEqual(missing, [], f"Missing relative asset files ({len(missing)}): {missing[:10]}")

        # Every content scan must have a thumbnail
        missing_thumbs = [
            s["scan_id"] for s in payload["manifest"]["scans"]
            if s.get("is_content") and not s.get("thumb")
        ]
        self.assertEqual(missing_thumbs, [], f"Missing thumbnails for content scans: {missing_thumbs[:10]}")

    def test_no_external_knowledge_leakage(self) -> None:
        patterns = _forbidden_patterns()
        targets = [ATLAS_HTML, FINDINGS_MD, BUILD_SCRIPT]
        violations: list[str] = []
        for path in targets:
            text = path.read_text(encoding="utf-8")
            # For atlas/index.html skip base64 blobs if any exist (we use relative assets)
            for label, pat in patterns:
                hit = pat.search(text)
                if hit:
                    violations.append(f"{path.name}: {label} matched '{hit.group(0)}'")
        self.assertEqual(violations, [], f"Tabula rasa leakage detected: {violations}")


if __name__ == "__main__":
    unittest.main()
