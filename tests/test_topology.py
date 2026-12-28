"""Unit tests for topological invariance, MDL decomposition, and polar unwrapping."""

from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

import numpy as np
from scipy import ndimage

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.glyph_topology import (
    decompose_token_crop,
    extract_primitive_features,
    features_to_vector,
)
from src.layout_segmenter import (
    compute_ink_and_paint_masks,
    detect_circular_rings,
    polar_unwrap,
)


def _draw_loop_and_stem(size: int = 44) -> np.ndarray:
    """Create a synthetic glyph: enclosed oval loop with a vertical mast."""
    yy, xx = np.ogrid[:size, :size]
    cy, cx = size * 0.62, size * 0.45
    ring = ((yy - cy) / 9.5) ** 2 + ((xx - cx) / 8.0) ** 2
    loop = (ring >= 0.58) & (ring <= 1.25)
    stem = (xx >= int(size * 0.60)) & (xx <= int(size * 0.60) + 2) & (yy >= 4) & (yy <= int(size * 0.85))
    return (loop | stem).astype(bool)


def _draw_double_loop(size: int = 48) -> np.ndarray:
    """Create a synthetic figure-8 glyph with two enclosed loops (beta_1 = 2)."""
    yy, xx = np.ogrid[:size, :size]
    top = ((yy - 16) / 8.5) ** 2 + ((xx - 24) / 8.5) ** 2
    bot = ((yy - 32) / 8.5) ** 2 + ((xx - 24) / 8.5) ** 2
    return (((top >= 0.55) & (top <= 1.22)) | ((bot >= 0.55) & (bot <= 1.22))).astype(bool)


def _draw_crossbar_ligature() -> np.ndarray:
    """Create two vertical stems bridged by a thin overhead horizontal crossbar."""
    canvas = np.zeros((42, 68), dtype=bool)
    # Left loop/stem
    canvas[12:38, 10:13] = True
    canvas[20:36, 18:21] = True
    canvas[20:23, 10:21] = True
    canvas[34:37, 10:21] = True
    # Right loop/stem
    canvas[12:38, 46:49] = True
    canvas[20:36, 54:57] = True
    canvas[20:23, 46:57] = True
    canvas[34:37, 46:57] = True
    # Overhead crossbar bridge
    canvas[10:12, 10:57] = True
    return canvas


class TestGlyphTopology(unittest.TestCase):
    def test_rotation_invariance_loops_and_features(self):
        base = _draw_loop_and_stem(48)
        f0 = extract_primitive_features(base, line_h=28.0)
        self.assertEqual(f0.beta1, 1, "Single loop glyph should have beta_1 == 1")
        v0 = features_to_vector(f0)
        v0_n = v0 / (np.linalg.norm(v0) + 1e-8)

        for angle in (-5.0, -3.0, 3.0, 5.0):
            rot = ndimage.rotate(base.astype(np.float32), angle, reshape=True, order=1) > 0.45
            fr = extract_primitive_features(rot, line_h=28.0)
            self.assertEqual(fr.beta1, 1, f"Loop count should stay 1 under {angle} deg rotation")
            vr = features_to_vector(fr)
            vr_n = vr / (np.linalg.norm(vr) + 1e-8)
            cos_sim = float(np.dot(v0_n, vr_n))
            self.assertGreater(cos_sim, 0.90, f"Feature vector drifted under {angle} deg rotation: cos={cos_sim:.3f}")

    def test_double_loop_rotation_invariance(self):
        base = _draw_double_loop(52)
        f0 = extract_primitive_features(base, line_h=34.0)
        self.assertEqual(f0.beta1, 2, "Figure-8 glyph should have beta_1 == 2")
        for angle in (-5.0, 5.0):
            rot = ndimage.rotate(base.astype(np.float32), angle, reshape=True, order=1) > 0.45
            fr = extract_primitive_features(rot, line_h=34.0)
            self.assertEqual(fr.beta1, 2, f"Figure-8 beta_1 failed at {angle} deg")

    def test_crossbar_2d_decomposition(self):
        lig = _draw_crossbar_ligature()
        whole = decompose_token_crop(lig, "whole_components", line_h=26.0)
        bridge2d = decompose_token_crop(lig, "loop_bridge_2d_cuts", line_h=26.0)
        self.assertEqual(len(whole), 1)
        self.assertGreaterEqual(len(bridge2d), 2, "2D crossbar decomposition should split bridged stems")
        self.assertTrue(any(item[3] for item in bridge2d), "Split primitives should record had_crossbar_cut=True")

        # Simple closed oval must NOT false-positive as having an overhead crossbar
        yy, xx = np.ogrid[:36, :36]
        oval_ring = ((yy - 18) / 10.0) ** 2 + ((xx - 18) / 9.0) ** 2
        oval = (oval_ring >= 0.58) & (oval_ring <= 1.25)
        f_oval = extract_primitive_features(oval, line_h=26.0)
        self.assertEqual(f_oval.beta1, 1)
        self.assertFalse(f_oval.has_crossbar, "Simple oval dome must not trigger has_crossbar")

    def test_illumination_shift_invariance(self):
        # Create warm synthetic parchment page with dark ink glyphs and uneven lighting
        h, w = 240, 320
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        glyph = _draw_loop_and_stem(42)
        ink_true = np.zeros((h, w), dtype=bool)
        for ox in (50, 120, 190):
            ink_true[90:132, ox:ox + 42] |= glyph

        def _render_page(brightness: float, gradient: float) -> np.ndarray:
            shade = brightness + gradient * (xx / w - 0.5)
            rgb = np.zeros((h, w, 3), dtype=np.float32)
            rgb[:, :, 0] = shade * 1.00
            rgb[:, :, 1] = shade * 0.92
            rgb[:, :, 2] = shade * 0.78
            rgb[ink_true, 0] *= 0.28
            rgb[ink_true, 1] *= 0.25
            rgb[ink_true, 2] *= 0.22
            return np.clip(rgb, 0, 255).astype(np.uint8)

        page_a = _render_page(215.0, 20.0)
        page_b = _render_page(145.0, -35.0)
        _, mask_a, _, _ = compute_ink_and_paint_masks(page_a)
        _, mask_b, _, _ = compute_ink_and_paint_masks(page_b)

        # Restrict comparison to interior where glyphs live
        roi = (slice(80, 145), slice(40, 250))
        inter = float(np.sum(mask_a[roi] & mask_b[roi]))
        union = float(np.sum(mask_a[roi] | mask_b[roi])) + 1e-6
        iou = inter / union
        self.assertGreater(iou, 0.90, f"Ink mask should be invariant to illumination shift (IoU={iou:.3f})")

        # Compare extracted topological invariants from both illuminations
        fa = extract_primitive_features(mask_a[88:135, 48:95], line_h=28.0)
        fb = extract_primitive_features(mask_b[88:135, 48:95], line_h=28.0)
        self.assertEqual(fa.beta1, fb.beta1)
        self.assertEqual(fa.beta0, fb.beta0)


class TestPolarUnwrapping(unittest.TestCase):
    def test_polar_unwrapping_linearizes_circle(self):
        h, w = 520, 520
        cx, cy = 260.0, 260.0
        yy, xx = np.ogrid[:h, :w]
        rr = np.hypot(xx - cx, yy - cy)
        ring_img = ((rr >= 148.0) & (rr <= 152.0)).astype(np.float32)

        # Place 8 radial tick marks every 45 deg inside annulus [130, 170]
        ang = np.degrees(np.arctan2(yy - cy, xx - cx)) % 360.0
        for deg in range(0, 360, 45):
            tick = (rr >= 132.0) & (rr <= 168.0) & (np.minimum((ang - deg) % 360.0, (deg - ang) % 360.0) < 1.0)
            ring_img[tick] = 1.0

        strip = polar_unwrap(ring_img, cx, cy, r_in=125.0, r_out=175.0, theta_start_rad=0.0)
        # Expected width ~ 2 * pi * 150 = 942
        expected_w = int(round(2.0 * math.pi * 150.0))
        self.assertAlmostEqual(strip.shape[1], expected_w, delta=2)
        self.assertEqual(strip.shape[0], 50)

        # The circle at r=150 must become a flat horizontal line at row ~ 25
        row_profile = strip.mean(axis=1)
        peak_row = int(np.argmax(row_profile))
        self.assertLessEqual(abs(peak_row - 25), 2)
        self.assertGreater(row_profile[peak_row], 0.90)

        # The 8 radial ticks must become 8 evenly spaced vertical columns
        col_profile = strip.mean(axis=0)
        active = col_profile > 0.55
        diffs = np.diff(np.concatenate(([0], active.astype(np.int8), [0])))
        starts = np.nonzero(diffs == 1)[0]
        ends = np.nonzero(diffs == -1)[0]
        centers = 0.5 * (starts + ends)
        # Handle wrap-around at theta=0 / 360 if split across edges
        if len(centers) == 9 and centers[0] < 10 and centers[-1] > strip.shape[1] - 10:
            centers = centers[:-1]
        self.assertEqual(len(centers), 8, f"Expected 8 linearized ticks, found {len(centers)}")
        spacings = np.diff(np.sort(centers))
        expected_step = strip.shape[1] / 8.0
        for sp in spacings:
            self.assertAlmostEqual(float(sp), expected_step, delta=4.0)

    def test_detect_circular_rings_synthetic_wheel(self):
        h, w = 640, 640
        cx, cy = 320.0, 320.0
        yy, xx = np.ogrid[:h, :w]
        rr = np.hypot(xx - cx, yy - cy)
        ang = np.degrees(np.arctan2(yy - cy, xx - cx)) % 360.0

        # Draw 3 concentric rings enclosing 2 text-like annuli with pseudo-glyph blocks
        ink = ((rr >= 138) & (rr <= 141)) | ((rr >= 200) & (rr <= 203)) | ((rr >= 262) & (rr <= 265))
        for deg in range(0, 360, 12):
            blk = (rr >= 152) & (rr <= 186) & (np.abs(((ang - deg + 180) % 360) - 180) < 2.2)
            blk2 = (rr >= 214) & (rr <= 248) & (np.abs(((ang - deg + 180) % 360) - 180) < 2.0)
            ink |= blk | blk2

        gray = np.where(ink, 40.0, 215.0).astype(np.float32)
        center, bands = detect_circular_rings(ink, gray, min_rings_for_wheel=1)
        self.assertIsNotNone(center)
        self.assertLess(abs(center[0] - cx), 16.0)
        self.assertLess(abs(center[1] - cy), 16.0)
        self.assertGreaterEqual(len(bands), 2)


if __name__ == "__main__":
    unittest.main()
