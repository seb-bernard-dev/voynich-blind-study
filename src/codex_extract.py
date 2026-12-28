#!/usr/bin/env python3
"""Extract native RGB JPEG scans and build manifest.json from 2002046.pdf.

Pure empirical extraction: reads embedded JPEG streams directly via Poppler
`pdfimages` and page labels via `pdftotext`. Never modifies the source PDF.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from PIL import Image

ROOT = Path("/Users/sebastienbernard/manuscrpipt")
PDF_PATH = ROOT / "2002046.pdf"
SCANS_DIR = ROOT / "data" / "scans"
MANIFEST_PATH = ROOT / "data" / "manifest.json"
PDFIMAGES = "/opt/homebrew/bin/pdfimages"
PDFTOTEXT = "/opt/homebrew/bin/pdftotext"
PDFINFO = "/opt/homebrew/bin/pdfinfo"

EXPECTED_MISSING_FOLIOS = [
    12, 59, 60, 61, 62, 63, 64, 74, 91, 92, 97, 98, 109, 110
]


def get_total_pages(pdf_path: Path) -> int:
    out = subprocess.check_output([PDFINFO, str(pdf_path)], text=True)
    m = re.search(r"^Pages:\s*(\d+)", out, flags=re.MULTILINE)
    if not m:
        raise RuntimeError("Could not determine total PDF pages from pdfinfo")
    return int(m.group(1))


def get_page_labels(pdf_path: Path, total_pages: int) -> dict[int, str]:
    raw = subprocess.check_output([PDFTOTEXT, str(pdf_path), "-"], text=True)
    chunks = raw.split("\f")
    # pdftotext appends a trailing empty chunk after the final form feed
    if chunks and chunks[-1].strip() == "":
        chunks = chunks[:-1]
    if len(chunks) != total_pages:
        raise RuntimeError(
            f"pdftotext chunk count ({len(chunks)}) != total pages ({total_pages})"
        )
    labels: dict[int, str] = {}
    for idx, chunk in enumerate(chunks, start=1):
        lines = [ln.strip() for ln in chunk.splitlines() if ln.strip()]
        label = lines[0] if lines else f"page_{idx}"
        labels[idx] = label
    return labels


def parse_folio_fields(label: str, is_content: bool) -> tuple[str, int | None, str | None]:
    """Parse folio label into (folio_str, primary_folio_num, primary_side)."""
    if not is_content:
        return label, None, None
    # Match first folio reference like "1r", "69v and 70r", "70v (part)", "85v-86r"
    m = re.search(r"\b(\d+)([rv])\b", label)
    if m:
        return label, int(m.group(1)), m.group(2)
    return label, None, None


def extract_jpegs(pdf_path: Path, first_page: int, last_page: int, out_dir: Path) -> dict[int, Path]:
    """Extract embedded JPEG streams for pages [first_page, last_page]."""
    out_dir.mkdir(parents=True, exist_ok=True)
    result: dict[int, Path] = {}
    with tempfile.TemporaryDirectory(prefix="codex_pdfimg_") as tmp:
        tmp_path = Path(tmp)
        prefix = tmp_path / "img"
        subprocess.check_call(
            [PDFIMAGES, "-p", "-j", "-f", str(first_page), "-l", str(last_page), str(pdf_path), str(prefix)]
        )
        # Filenames produced by pdfimages -p: img-002-000.jpg (or .ppm/.pbm if non-JPEG)
        by_page: dict[int, list[Path]] = {}
        for p in sorted(tmp_path.iterdir()):
            m = re.match(r"^img-(\d+)-(\d+)\.(.+)$", p.name)
            if not m:
                continue
            pg = int(m.group(1))
            by_page.setdefault(pg, []).append(p)

        for pg in range(first_page, last_page + 1):
            candidates = by_page.get(pg, [])
            if not candidates:
                raise RuntimeError(f"No image extracted for PDF page {pg}")
            # If somehow multiple streams exist, pick the largest JPEG (by area / file size)
            jpgs = [c for c in candidates if c.suffix.lower() in {".jpg", ".jpeg"}]
            chosen = max(jpgs or candidates, key=lambda p: p.stat().st_size)
            dst = out_dir / f"S{pg:03d}.jpg"
            if chosen.suffix.lower() in {".jpg", ".jpeg"}:
                shutil.copy2(chosen, dst)
            else:
                with Image.open(chosen) as im:
                    im.convert("RGB").save(dst, format="JPEG", quality=95)
            result[pg] = dst
    return result


def compute_missing_folios(scans: list[dict[str, Any]]) -> list[int]:
    seen_nums: set[int] = set()
    for s in scans:
        if not s["is_content"]:
            continue
        for m in re.finditer(r"\b(\d+)[rv]\b", s["folio"]):
            seen_nums.add(int(m.group(1)))
    if not seen_nums:
        return []
    max_folio = max(seen_nums)
    return [n for n in range(1, max_folio + 1) if n not in seen_nums]


def main() -> int:
    total_pages = get_total_pages(PDF_PATH)
    labels = get_page_labels(PDF_PATH, total_pages)
    extracted = extract_jpegs(PDF_PATH, 2, total_pages, SCANS_DIR)

    scans: list[dict[str, Any]] = []
    for pg in range(2, total_pages + 1):
        img_path = extracted[pg]
        with Image.open(img_path) as im:
            w, h = im.size
        is_content = 4 <= pg <= 208
        folio_label, folio_num, side = parse_folio_fields(labels[pg], is_content)
        aspect = round(w / h, 4) if h else 0.0
        # Foldouts are landscape/wide scans or multi-panel/wide leaves among content pages
        is_foldout = bool(is_content and (w >= h or aspect >= 0.90))
        entry: dict[str, Any] = {
            "scan_id": f"S{pg:03d}",
            "pdf_page": pg,
            "folio": folio_label,
            "folio_num": folio_num,
            "side": side,
            "width": w,
            "height": h,
            "aspect_ratio": aspect,
            "is_foldout": is_foldout,
            "is_content": is_content,
            "image_path": str(img_path),
        }
        scans.append(entry)

    missing_folios = compute_missing_folios(scans)
    manifest: dict[str, Any] = {
        "total_pdf_pages": total_pages,
        "missing_folios": missing_folios,
        "scans": scans,
    }

    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp_manifest = MANIFEST_PATH.with_suffix(".json.tmp")
    with tmp_manifest.open("w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    os.replace(tmp_manifest, MANIFEST_PATH)

    n_content = sum(1 for s in scans if s["is_content"])
    n_struct = sum(1 for s in scans if not s["is_content"])
    n_foldout = sum(1 for s in scans if s["is_foldout"])
    print(
        f"Extracted {len(scans)} scans ({n_content} content, {n_struct} structure, "
        f"{n_foldout} foldout). Missing folios ({len(missing_folios)}): {missing_folios}"
    )
    if missing_folios != EXPECTED_MISSING_FOLIOS:
        print(
            f"NOTE: Computed missing_folios differs from hint {EXPECTED_MISSING_FOLIOS}",
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
