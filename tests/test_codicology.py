#!/usr/bin/env python3
"""Unit & empirical artifact tests for codex extraction and codicology analysis."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path("/Users/sebastienbernard/manuscrpipt")
sys.path.insert(0, str(ROOT / "src"))

import codicology  # noqa: E402


class TestCodexManifest(unittest.TestCase):
    def test_manifest_structure_and_files(self) -> None:
        manifest_path = ROOT / "data" / "manifest.json"
        self.assertTrue(manifest_path.exists(), "data/manifest.json missing")
        with manifest_path.open("r", encoding="utf-8") as f:
            m = json.load(f)

        self.assertEqual(m["total_pdf_pages"], 214)
        self.assertEqual(
            m["missing_folios"],
            [12, 59, 60, 61, 62, 63, 64, 74, 91, 92, 97, 98, 109, 110],
        )
        scans = m["scans"]
        self.assertEqual(len(scans), 213)
        content = [s for s in scans if s["is_content"]]
        self.assertEqual(len(content), 205)
        self.assertEqual(content[0]["scan_id"], "S004")
        self.assertEqual(content[-1]["scan_id"], "S208")
        self.assertEqual(sum(1 for s in content if s["is_foldout"]), 17)

        # Spot-check dimensions match actual JPEG headers
        for idx in (0, 2, 100, 120, 206, 212):
            s = scans[idx]
            p = Path(s["image_path"])
            self.assertTrue(p.exists(), f"Missing scan {p}")
            with Image.open(p) as im:
                self.assertEqual(im.size, (s["width"], s["height"]))


class TestCodicologySyntheticAlgorithms(unittest.TestCase):
    def test_unmix_layers_mutual_exclusivity_and_recovery(self) -> None:
        # Synthetic vellum leaf (warm tan) on black studio frame with 5 distinct pigment/ink blocks
        img = np.zeros((320, 320, 3), dtype=np.float32)
        img[20:300, 20:300] = [0.76, 0.70, 0.56]  # vellum
        img[50:90, 50:90] = [0.20, 0.17, 0.14]    # dark ink
        img[50:90, 120:160] = [0.28, 0.58, 0.42]  # green
        img[50:90, 190:230] = [0.64, 0.24, 0.18]  # rust-red
        img[130:170, 50:90] = [0.24, 0.45, 0.68]  # blue
        img[130:170, 120:160] = [0.78, 0.62, 0.26]  # ochre wash

        res = codicology.unmix_layers(img, bg_size=121)
        fracs = res["fractions"]
        self.assertAlmostEqual(sum(fracs.values()), 1.0, places=5)
        for lname in ("dark_ink", "green", "rust_red", "blue", "ochre_wash"):
            self.assertGreater(fracs[lname], 0.015, f"Failed to detect synthetic {lname}: {fracs}")
        self.assertGreater(fracs["vellum"], 0.70)

        # Mutual exclusivity check on boolean masks
        total_mask = np.zeros(img.shape[:2], dtype=np.int32)
        for m in res["masks"].values():
            total_mask += m.astype(np.int32)
        self.assertEqual(int(total_mask.max()), 1)

    def test_crossing_unbiased_ink_over_paint_vs_paint_over_ink(self) -> None:
        from skimage.morphology import dilation, disk, white_tophat

        vellum = np.array([0.78, 0.72, 0.58], dtype=np.float32)
        ink = np.array([0.22, 0.19, 0.15], dtype=np.float32)
        green_paint = np.array([0.30, 0.62, 0.44], dtype=np.float32)

        def _run_case(mode: str) -> float:
            img = np.broadcast_to(vellum, (240, 240, 3)).copy()
            # Paint patch in right half
            img[50:190, 100:210] = green_paint
            # Bare ink strokes in left half (3 px wide vertical lines)
            for x in (30, 48, 66):
                img[60:180, x : x + 3] = ink
            # Crossing strokes inside paint patch (3 px wide vertical lines)
            for x in (120, 145, 170):
                if mode == "ink_over_paint":
                    # Opaque dark ink drawn on top -> retains bare ink RGB (chroma lost!)
                    img[60:180, x : x + 3] = ink
                else:
                    # Translucent green wash drawn over ink -> ink RGB alpha-blended with green
                    img[60:180, x : x + 3] = 0.45 * ink + 0.55 * green_paint

            unmix = codicology.unmix_layers(img, bg_size=121)
            lab = unmix["lab"]
            L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
            L_u8 = np.clip(L * 2.55, 0, 255).astype(np.uint8)
            bh = white_tophat(255 - L_u8, disk(5)).astype(np.float32) / 2.55
            thin_ink = unmix["fg"] & (bh > 10.5) & (unmix["dL"] < -9.0)
            paint_union = (
                unmix["masks"]["green"]
                | unmix["masks"]["rust_red"]
                | unmix["masks"]["blue"]
                | unmix["masks"]["ochre_wash"]
            )
            bare_ink = thin_ink & (~dilation(paint_union, disk(7)))
            h_stats, _, _ = codicology.compute_crossing_stats_from_arrays(
                a=a, b=b, abg=unmix["abg"], bbg=unmix["bbg"], dL=unmix["dL"],
                masks=unmix["masks"], bh=bh, thin_ink=thin_ink, bare_ink=bare_ink,
            )
            self.assertIn("green", h_stats, f"Missing green crossing stats in {mode}")
            return float(h_stats["green"]["tint_projection_median"])

        proj_iop = _run_case("ink_over_paint")
        proj_poi = _run_case("paint_over_ink")
        self.assertLess(abs(proj_iop), 0.12, f"Expected opaque ink_over_paint near 0, got {proj_iop}")
        self.assertGreater(proj_poi, 0.35, f"Expected translucent paint_over_ink >> 0, got {proj_poi}")

    def test_fft_max_ncc_exact_shift_recovery(self) -> None:
        rng = np.random.default_rng(7)
        src = np.zeros((160, 120), dtype=np.float32)
        src[40:75, 25:60] = 1.0
        src[95:125, 65:95] = 0.8
        # Mirror horizontally (as a physical recto-verso or facing leaf) then shift by (+5, -4)
        flipped = np.fliplr(src)
        bleed = np.roll(np.roll(flipped, 5, axis=0), -4, axis=1) + 0.05 * rng.standard_normal(src.shape).astype(np.float32)
        ncc, dy, dx = codicology.fft_max_ncc(bleed, flipped, max_shift_y=15, max_shift_x=15)
        self.assertGreater(ncc, 0.85)
        self.assertEqual((dy, dx), (5, -4))

        noise = rng.standard_normal(src.shape).astype(np.float32)
        ncc_null, _, _ = codicology.fft_max_ncc(noise, flipped, max_shift_y=15, max_shift_x=15)
        self.assertLess(ncc_null, 0.25)


class TestCodicologyOutputs(unittest.TestCase):
    def test_results_json_and_plates(self) -> None:
        res_path = ROOT / "data" / "codicology" / "results.json"
        self.assertTrue(res_path.exists(), "data/codicology/results.json missing")
        with res_path.open("r", encoding="utf-8") as f:
            r = json.load(f)

        self.assertEqual(r["metadata"]["total_content_scans"], 205)
        self.assertEqual(len(r["per_scan"]), 205)
        self.assertEqual(sum(r["layout_summary"]["counts"].values()), 205)
        for scan_rec in r["per_scan"]:
            self.assertAlmostEqual(sum(scan_rec["layer_fractions"].values()), 1.0, places=3)
            self.assertIn(scan_rec["layout_class"], codicology.LAYOUT_CLASSES)

        # Bleed & offset statistics populated
        bo = r["bleed_and_offset"]
        self.assertGreater(bo["recto_verso_bleed"]["n"], 50)
        self.assertGreater(bo["intact_wet_offset"]["n"], 50)
        self.assertGreater(bo["missing_gap_offset"]["n"], 0)
        self.assertIsNotNone(bo["recto_verso_bleed"]["mannwhitney_p"])

        # 3D binding forensics populated
        bf = r["binding_3d_forensics"]
        self.assertGreater(bf["head_S210"]["estimated_major_quires_mean_profile"], 5)
        self.assertGreater(bf["tail_S211"]["estimated_major_quires_mean_profile"], 5)
        self.assertGreaterEqual(bf["spine_S213"]["detected_horizontal_stations"], 2)

        # Plates exist and are valid images
        self.assertGreaterEqual(len(r["plates"]), 5)
        for name, p_str in r["plates"].items():
            p = Path(p_str)
            self.assertTrue(p.exists(), f"Missing plate {name}: {p}")
            with Image.open(p) as im:
                self.assertGreater(im.width, 400)
                self.assertGreater(im.height, 300)


if __name__ == "__main__":
    unittest.main()
