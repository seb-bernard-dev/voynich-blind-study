#!/usr/bin/env python3
"""Open-science repository export integrity test suite.

Verifies the clean 5-root-file + 6-folder layout, all 5 publication PDFs in
`reports/`, documentation and checksum integrity in `docs/`, `0` broken
relative links in `README.md`, calm academic metadata in `CITATION.cff` and
`.zenodo.json`, and all 80 frozen Chamber-1 blind test suites (638 tests).
"""

from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

EXPECTED_ROOT_FILES = {
    "README.md",
    "LICENSE",
    "CITATION.cff",
    ".zenodo.json",
    ".gitignore",
}
EXPECTED_ROOT_DIRS = {
    "reports",
    "docs",
    "src",
    "data",
    "web",
    "tests",
}
EXPECTED_REPORTS = (
    "Voynich_MS408_Study_EN.pdf",
    "Voynich_MS408_Summary_EN.pdf",
    "Voynich_MS408_Etude_FR_CA.pdf",
    "Voynich_MS408_Synthese_FR_CA.pdf",
    "Voynich_MS408_Technical_Paper.pdf",
)
EXPECTED_DOCS = (
    "scholarship_concordance.md",
    "folio_case_studies.md",
    "study_en.md",
    "summary_en.md",
    "etude_fr_ca.md",
    "synthese_fr_ca.md",
    "technical_paper_v18.md",
    "phase_notes/FINDINGS.md",
    "monograph/MANUSCRIPT_MONOGRAPH.html",
    "checksums/RELEASE_SHA256_V18.txt",
    "checksums/EXPORT_SHA256.txt",
)
MAX_FILE_BYTES = 35 * 1024 * 1024
PDF_MAX_BYTES = 24 * 1024 * 1024


class TestExportIntegrity(unittest.TestCase):
    def test_01_exact_five_root_files_and_six_root_dirs(self) -> None:
        root_files = {p.name for p in REPO_ROOT.iterdir() if p.is_file()}
        root_dirs = {p.name for p in REPO_ROOT.iterdir() if p.is_dir() and p.name != ".git"}
        self.assertEqual(root_files, EXPECTED_ROOT_FILES)
        self.assertEqual(root_dirs, EXPECTED_ROOT_DIRS)

    def test_02_reports_pdfs_valid_and_under_24_mib(self) -> None:
        reports_dir = REPO_ROOT / "reports"
        actual = sorted(p.name for p in reports_dir.iterdir() if p.is_file())
        self.assertEqual(actual, sorted(EXPECTED_REPORTS))
        for name in EXPECTED_REPORTS:
            fp = reports_dir / name
            self.assertLess(fp.stat().st_size, PDF_MAX_BYTES)
            with fp.open("rb") as fh:
                self.assertTrue(fh.read(5).startswith(b"%PDF-"), f"Invalid PDF header: {name}")

    def test_03_docs_and_export_checksums_ok(self) -> None:
        for rel in EXPECTED_DOCS:
            self.assertTrue((REPO_ROOT / "docs" / rel).is_file(), f"Missing docs/{rel}")
        chk = subprocess.run(
            ["shasum", "-a", "256", "-c", "docs/checksums/EXPORT_SHA256.txt"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        self.assertEqual(chk.returncode, 0, f"EXPORT_SHA256.txt failed:\n{chk.stdout}\n{chk.stderr}")

    def test_04_readme_zero_broken_relative_links(self) -> None:
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        links = re.findall(r"\]\(([^)\s]+)\)", readme)
        checked = 0
        for raw in links:
            if raw.startswith(("http://", "https://", "mailto:", "#")):
                continue
            clean = raw.split("#", 1)[0].split("?", 1)[0]
            if not clean:
                continue
            checked += 1
            target = (REPO_ROOT / clean).resolve()
            self.assertTrue(
                target.exists() and str(target).startswith(str(REPO_ROOT.resolve())),
                f"Broken README.md relative link: {raw}",
            )
        self.assertGreaterEqual(checked, 10)

    def test_05_zero_forbidden_files_and_size_cap(self) -> None:
        for root, dirs, files in os.walk(REPO_ROOT):
            if ".git" in dirs:
                dirs.remove(".git")
            for d in dirs:
                self.assertNotIn(d, {"__pycache__", "publish_kit", "MANUSCRIPT_FINAL_RELEASE_V18"})
                rel_d = (Path(root) / d).relative_to(REPO_ROOT).as_posix()
                self.assertNotEqual(rel_d, "data/scans")
            for fn in files:
                fp = Path(root) / fn
                self.assertNotIn(fn, {"2002046.pdf", "MANUSCRIPT_MONOGRAPH.pdf", ".DS_Store"})
                self.assertFalse(fn.endswith(".zip"))
                self.assertLess(fp.stat().st_size, MAX_FILE_BYTES)

    def test_06_calm_metadata_and_638_frozen_blind_tests_present(self) -> None:
        z = json.loads((REPO_ROOT / ".zenodo.json").read_text(encoding="utf-8"))
        cff = (REPO_ROOT / "CITATION.cff").read_text(encoding="utf-8")
        self.assertEqual(z["version"], "1.1.0")
        self.assertIn("Beinecke MS 408", z["title"])
        self.assertNotIn("Unmasking", z["title"])
        self.assertIn('version: "1.1.0"', cff)
        self.assertNotIn("Unmasking", cff)

        blind_files = [
            fp for fp in sorted((REPO_ROOT / "tests").glob("test_*.py"))
            if fp.name != "test_export_integrity.py"
        ]
        self.assertEqual(len(blind_files), 80)
        blind_count = 0
        for fp in blind_files:
            tree = ast.parse(fp.read_text(encoding="utf-8"))
            blind_count += sum(
                1 for node in ast.walk(tree)
                if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")
            )
        self.assertEqual(blind_count, 638)


if __name__ == "__main__":
    unittest.main()
