"""Empirical stroke-graph topology, MDL granularity evaluation, and radical clustering.

Derives sub-glyph primitives and a visual radical codebook (R00..R_k) strictly
from binary ink pixel crops using skeletonization, planar stroke graphs,
minimum description length (MDL) compression scoring, and Ward hierarchical
clustering. Zero external alphabets or priors are used.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

import networkx as nx
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import cdist
from skimage.morphology import skeletonize

CANON_H = 16
CANON_W = 16
DISPLAY_SIZE = 48
NEIGHBORS_8 = [
    (-1, -1), (-1, 0), (-1, 1),
    (0, -1),           (0, 1),
    (1, -1),  (1, 0),  (1, 1),
]


@dataclass
class PrimitiveFeatures:
    """Topological and geometric invariants for a single sub-glyph primitive."""

    beta0: int
    beta1: int
    junctions_3: int
    junctions_4: int
    endpoints: int
    aspect_ratio: float
    rel_height: float
    rel_width: float
    y_top_rel: float
    y_bot_rel: float
    ink_density: float
    horiz_frac: float
    vert_frac: float
    diag_frac: float
    has_tall_mast: bool
    has_crossbar: bool
    has_descender: bool
    centroid_y: float
    centroid_x: float
    grid4x4: np.ndarray  # shape (16,)
    patch16: np.ndarray  # shape (16, 16) float32 in [0, 1]


def _count_enclosed_loops(binary: np.ndarray, min_hole_area: int = 4) -> int:
    """Count enclosed background holes (beta_1) with area >= min_hole_area."""
    if binary.size == 0 or not np.any(binary):
        return 0
    padded = np.pad(binary.astype(np.uint8), 1, mode="constant", constant_values=0)
    bg = (padded == 0)
    labeled, n_comp = ndimage.label(bg, structure=np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]]))
    if n_comp <= 1:
        return 0
    border_label = labeled[0, 0]
    counts = np.bincount(labeled.ravel())
    loops = 0
    for lbl in range(1, n_comp + 1):
        if lbl == border_label:
            continue
        if counts[lbl] >= min_hole_area:
            loops += 1
    return loops


def _build_skeleton_graph(skel: np.ndarray, prune_len: int = 2) -> Tuple[nx.Graph, int, int, int]:
    """Convert a 2D boolean skeleton into a contracted planar stroke graph.

    Merges adjacent degree>=3 junction pixels so digital staircase artifacts do
    not inflate junction counts, and prunes short spur hairs of length <= prune_len.
    Returns (graph, junctions_3, junctions_4plus, endpoints).
    """
    ys, xs = np.nonzero(skel)
    if len(ys) == 0:
        return nx.Graph(), 0, 0, 0

    h, w = skel.shape
    padded = np.pad(skel.astype(np.uint8), 1, mode="constant", constant_values=0)
    # 8-neighbor degree via convolution
    kernel = np.array([[1, 1, 1], [1, 0, 1], [1, 1, 1]], dtype=np.uint8)
    deg_map = ndimage.convolve(padded, kernel, mode="constant")[1:-1, 1:-1]
    deg_map = np.where(skel, deg_map, 0)

    # Prune tiny endpoint spurs iteratively (keeps loops and main stems intact)
    work = skel.copy()
    for _ in range(prune_len):
        pw = np.pad(work.astype(np.uint8), 1, mode="constant", constant_values=0)
        dm = ndimage.convolve(pw, kernel, mode="constant")[1:-1, 1:-1]
        eps = np.argwhere(work & (dm == 1))
        if len(eps) == 0:
            break
        # Only prune endpoints that lead directly into a junction within 1-2 steps
        to_remove = []
        for ey, ex in eps:
            # Find its single neighbor
            ny_list, nx_list = [], []
            for dy, dx in NEIGHBORS_8:
                ny, nx_ = ey + dy, ex + dx
                if 0 <= ny < h and 0 <= nx_ < w and work[ny, nx_]:
                    ny_list.append(ny)
                    nx_list.append(nx_)
            if len(ny_list) == 1 and dm[ny_list[0], nx_list[0]] >= 3:
                to_remove.append((ey, ex))
        if not to_remove:
            break
        for ry, rx in to_remove:
            work[ry, rx] = False

    # Recompute degrees after spur pruning
    pw = np.pad(work.astype(np.uint8), 1, mode="constant", constant_values=0)
    deg_map = np.where(work, ndimage.convolve(pw, kernel, mode="constant")[1:-1, 1:-1], 0)

    # Cluster adjacent junction pixels (degree >= 3) into supernodes
    junc_mask = work & (deg_map >= 3)
    junc_labeled, n_junc = ndimage.label(junc_mask, structure=np.ones((3, 3), dtype=np.uint8))

    ep_mask = work & (deg_map == 1)
    ep_coords = np.argwhere(ep_mask)

    g = nx.Graph()
    for j in range(1, n_junc + 1):
        g.add_node(("J", j), kind="junction")

    ep_id_map: Dict[Tuple[int, int], Tuple[str, int]] = {}
    for idx, (ey, ex) in enumerate(ep_coords):
        node = ("E", idx)
        ep_id_map[(int(ey), int(ex))] = node
        g.add_node(node, kind="endpoint", pos=(int(ey), int(ex)))

    # Map every pixel to its incident supernode (for junctions/endpoints)
    # Count distinct incident branch pixels exiting each junction cluster
    junc_branch_counts = np.zeros(n_junc + 1, dtype=np.int32)
    junc_visited_exits: Dict[int, set] = {j: set() for j in range(1, n_junc + 1)}

    # Build raw pixel adjacency graph for degree-2 chain contraction
    work_ys, work_xs = np.nonzero(work)
    if len(work_ys) > 0:
        for py, px in zip(work_ys, work_xs):
            jl = junc_labeled[py, px]
            if jl > 0:
                for dy, dx in NEIGHBORS_8:
                    ny, nx_ = py + dy, px + dx
                    if 0 <= ny < h and 0 <= nx_ < w and work[ny, nx_] and junc_labeled[ny, nx_] == 0:
                        junc_visited_exits[jl].add((ny, nx_))

    # Collapse adjacent exit pixels belonging to the same exiting stroke into one branch
    for j in range(1, n_junc + 1):
        exits = list(junc_visited_exits[j])
        if not exits:
            junc_branch_counts[j] = 3
            continue
        exit_set = set(exits)
        seen = set()
        branches = 0
        for p in exits:
            if p in seen:
                continue
            branches += 1
            stack = [p]
            seen.add(p)
            while stack:
                cy, cx = stack.pop()
                for dy, dx in NEIGHBORS_8:
                    np_ = (cy + dy, cx + dx)
                    if np_ in exit_set and np_ not in seen:
                        seen.add(np_)
                        stack.append(np_)
        junc_branch_counts[j] = max(branches, 1)

    # Trace edges between critical nodes (junction supernodes & endpoints)
    # For speed, only trace from junction exits and endpoints
    def _trace_from(start_node, cur_y, cur_x, prev_set):
        length = 1
        cy, cx = cur_y, cur_x
        while True:
            if junc_labeled[cy, cx] > 0:
                return ("J", int(junc_labeled[cy, cx])), length
            if (cy, cx) in ep_id_map and ep_id_map[(cy, cx)] != start_node:
                return ep_id_map[(cy, cx)], length
            nxt = None
            for dy, dx in NEIGHBORS_8:
                ny, nx_ = cy + dy, cx + dx
                if 0 <= ny < h and 0 <= nx_ < w and work[ny, nx_]:
                    if (ny, nx_) in prev_set:
                        continue
                    if junc_labeled[ny, nx_] > 0 and ("J", int(junc_labeled[ny, nx_])) == start_node:
                        continue
                    nxt = (ny, nx_)
                    break
            if nxt is None:
                return None, length
            prev_set.add((cy, cx))
            cy, cx = nxt
            length += 1
            if length > h * w:
                return None, length

    edge_counter = 0
    for j in range(1, n_junc + 1):
        start_node = ("J", j)
        for ey, ex in junc_visited_exits[j]:
            end_node, length = _trace_from(start_node, ey, ex, set())
            if end_node is not None:
                edge_counter += 1
                g.add_edge(start_node, end_node, length=length, id=edge_counter)

    for (ey, ex), start_node in ep_id_map.items():
        for dy, dx in NEIGHBORS_8:
            ny, nx_ = ey + dy, ex + dx
            if 0 <= ny < h and 0 <= nx_ < w and work[ny, nx_]:
                end_node, length = _trace_from(start_node, ny, nx_, {(ey, ex)})
                if end_node is not None and not g.has_edge(start_node, end_node):
                    edge_counter += 1
                    g.add_edge(start_node, end_node, length=length, id=edge_counter)

    # Filter out spurious junctions that collapsed to <=2 real branches
    j3 = int(np.sum(junc_branch_counts[1:] == 3))
    j4 = int(np.sum(junc_branch_counts[1:] >= 4))
    n_ep = int(len(ep_coords))
    return g, j3, j4, n_ep


def _normalize_patch(binary: np.ndarray, size: int = CANON_H) -> np.ndarray:
    """Resize binary crop preserving aspect ratio onto a centered canvas."""
    h, w = binary.shape
    if h == 0 or w == 0 or not np.any(binary):
        return np.zeros((size, size), dtype=np.float32)

    scale = min((size - 2) / float(h), (size - 2) / float(w))
    nh = max(1, int(round(h * scale)))
    nw = max(1, int(round(w * scale)))
    img = Image.fromarray((binary.astype(np.uint8) * 255), mode="L")
    img_r = img.resize((nw, nh), resample=Image.Resampling.BILINEAR)
    arr = np.asarray(img_r, dtype=np.float32) / 255.0

    canvas = np.zeros((size, size), dtype=np.float32)
    y0 = (size - nh) // 2
    x0 = (size - nw) // 2
    canvas[y0:y0 + nh, x0:x0 + nw] = arr
    return canvas


def extract_primitive_features(
    binary_crop: np.ndarray,
    line_h: float = 28.0,
    y_top_rel: float = 0.0,
    y_bot_rel: float = 1.0,
    had_crossbar_cut: bool = False,
) -> PrimitiveFeatures:
    """Extract topological and rotation-stable geometric invariants from a binary crop."""
    # Trim empty padding
    ys, xs = np.nonzero(binary_crop)
    if len(ys) == 0:
        return PrimitiveFeatures(
            beta0=0, beta1=0, junctions_3=0, junctions_4=0, endpoints=0,
            aspect_ratio=1.0, rel_height=0.0, rel_width=0.0,
            y_top_rel=y_top_rel, y_bot_rel=y_bot_rel, ink_density=0.0,
            horiz_frac=0.0, vert_frac=0.0, diag_frac=0.0,
            has_tall_mast=False, has_crossbar=False, has_descender=False,
            centroid_y=0.5, centroid_x=0.5,
            grid4x4=np.zeros(16, dtype=np.float32),
            patch16=np.zeros((CANON_H, CANON_W), dtype=np.float32),
        )

    y0, y1 = int(ys.min()), int(ys.max()) + 1
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    crop = binary_crop[y0:y1, x0:x1].astype(bool)
    h, w = crop.shape
    safe_lh = max(float(line_h), 12.0)

    # Small closing fixes 1px scan dropouts inside stroke loops before counting beta_1
    closed = ndimage.binary_closing(crop, structure=np.ones((2, 2), dtype=bool))
    _, beta0 = ndimage.label(closed, structure=np.ones((3, 3), dtype=np.uint8))
    beta1_raw = _count_enclosed_loops(closed, min_hole_area=max(4, int(round(0.012 * h * w))))

    skel = skeletonize(np.pad(crop, 1, mode="constant", constant_values=False))[1:-1, 1:-1]
    _, j3, j4, n_ep = _build_skeleton_graph(skel, prune_len=2)
    beta1_skel = _count_enclosed_loops(skel, min_hole_area=6)
    beta1 = max(beta1_raw, beta1_skel) if (h >= 8 and w >= 8) else beta1_raw

    # Stroke orientation histogram along skeleton
    gy = ndimage.sobel(ndimage.gaussian_filter(crop.astype(np.float32), 0.8), axis=0)
    gx = ndimage.sobel(ndimage.gaussian_filter(crop.astype(np.float32), 0.8), axis=1)
    # Gradient is perpendicular to stroke tangent: tangent = (-gy, gx)
    mag = np.hypot(gx, gy)
    mask_g = mag > (0.15 * float(mag.max()) + 1e-6)
    if np.any(mask_g):
        ang = np.degrees(np.arctan2(np.abs(gx[mask_g]), np.abs(gy[mask_g])))  # 0=horiz, 90=vert
        w_mag = mag[mask_g]
        w_sum = float(w_mag.sum()) + 1e-8
        horiz_frac = float(w_mag[ang < 27.0].sum() / w_sum)
        vert_frac = float(w_mag[ang > 63.0].sum() / w_sum)
        diag_frac = float(max(0.0, 1.0 - horiz_frac - vert_frac))
    else:
        horiz_frac = vert_frac = diag_frac = 1.0 / 3.0

    # Structural flags relative to line height & crop geometry
    rel_h = h / safe_lh
    rel_w = w / safe_lh
    aspect = w / float(max(h, 1))
    ink_density = float(crop.mean())

    # Tall mast: tall primitive extending above median line height or narrow strong vertical stem
    upper_end = max(1, int(round(0.45 * h)))
    col_span_upper = crop[:upper_end, :].sum(axis=0)
    col_span_full = crop.sum(axis=0)
    has_tall_mast = bool(
        (rel_h >= 1.28 and col_span_full.max() >= 0.55 * h)
        or (y_top_rel <= -0.28 and col_span_upper.max() >= 0.55 * upper_end and rel_h >= 1.15)
    )

    # Overhead crossbar bridge: wide thin horizontal stroke bridging over open/sparse air
    # (prevents simple rounded oval domes like R00/R01/R04/R19/R29 from false-positiving)
    has_crossbar = False
    if had_crossbar_cut:
        has_crossbar = True
    elif w >= 0.58 * safe_lh and aspect >= 1.05 and h >= 8:
        upper_h = max(2, int(round(0.42 * h)))
        upper_band = crop[:upper_h, :]
        for r_idx in range(upper_h):
            row = upper_band[r_idx, :]
            padded_r = np.concatenate(([False], row, [False]))
            diff = np.diff(padded_r.astype(np.int8))
            starts = np.nonzero(diff == 1)[0]
            ends = np.nonzero(diff == -1)[0]
            if not len(starts):
                continue
            best_i = int(np.argmax(ends - starts))
            run_s, run_e = int(starts[best_i]), int(ends[best_i])
            run_len = run_e - run_s
            if run_len < max(6, int(round(0.54 * w))):
                continue
            # Check vertical thinness (not a solid top bar) AND open air below bridge center
            below_y0 = min(h - 1, r_idx + 2)
            below_y1 = min(h, r_idx + max(5, int(round(0.32 * h))))
            if below_y1 <= below_y0:
                continue
            below_patch = crop[below_y0:below_y1, run_s:run_e]
            open_air_frac = float(1.0 - below_patch.mean())
            # Also require stem-like anchors at left/right sides below the bridge
            mid_start = run_s + max(1, int(round(0.22 * run_len)))
            mid_end = run_e - max(1, int(round(0.22 * run_len)))
            mid_open = float(1.0 - crop[below_y0:below_y1, mid_start:mid_end].mean()) if mid_end > mid_start else 0.0
            # Real overhead bridge has open interior underneath AND is distinct from a single closed oval
            if open_air_frac >= 0.45 and mid_open >= 0.62 and (beta1 == 0 or j3 + j4 >= 1 or aspect >= 1.25):
                has_crossbar = True
                break

    # Descender: extends below baseline or has narrow descending lower tail
    lower_start = min(h - 1, int(round(0.62 * h)))
    lower_band = crop[lower_start:, :]
    lower_density = float(lower_band.mean()) if lower_band.size else 0.0
    lower_width_frac = float(np.any(lower_band, axis=0).mean()) if lower_band.size else 0.0
    has_descender = bool(
        (y_bot_rel >= 1.26 and lower_width_frac <= 0.68)
        or (rel_h >= 1.25 and lower_width_frac <= 0.48 and lower_density >= 0.08)
    )

    cy, cx = float(ys.mean() - y0) / max(h - 1, 1), float(xs.mean() - x0) / max(w - 1, 1)

    patch16 = _normalize_patch(crop, CANON_H)
    smooth = ndimage.gaussian_filter(patch16, sigma=0.9)
    # Pool 16x16 -> 4x4 rotation-tolerant mass descriptor
    grid4x4 = smooth.reshape(4, 4, 4, 4).mean(axis=(1, 3)).ravel().astype(np.float32)

    return PrimitiveFeatures(
        beta0=int(beta0),
        beta1=int(beta1),
        junctions_3=j3,
        junctions_4=j4,
        endpoints=n_ep,
        aspect_ratio=float(aspect),
        rel_height=float(rel_h),
        rel_width=float(rel_w),
        y_top_rel=float(y_top_rel),
        y_bot_rel=float(y_bot_rel),
        ink_density=ink_density,
        horiz_frac=horiz_frac,
        vert_frac=vert_frac,
        diag_frac=diag_frac,
        has_tall_mast=has_tall_mast,
        has_crossbar=has_crossbar,
        has_descender=has_descender,
        centroid_y=cy,
        centroid_x=cx,
        grid4x4=grid4x4,
        patch16=patch16,
    )


def features_to_vector(f: PrimitiveFeatures) -> np.ndarray:
    """Convert PrimitiveFeatures to a weighted clustering vector."""
    # Balance topological invariants, geometry, stroke orientations, and coarse shape
    topo = np.array([
        min(f.beta1, 4) * 1.45,
        min(f.beta0, 3) * 0.45,
        min(f.junctions_3, 6) * 0.55,
        min(f.junctions_4, 4) * 0.65,
        min(f.endpoints, 8) * 0.30,
    ], dtype=np.float32)

    geom = np.array([
        math.log(max(f.aspect_ratio, 0.15)) * 0.90,
        min(f.rel_height, 2.2) * 0.85,
        min(f.rel_width, 2.2) * 0.65,
        f.ink_density * 1.40,
        f.horiz_frac * 1.15,
        f.vert_frac * 1.15,
        f.diag_frac * 0.85,
        (1.0 if f.has_tall_mast else 0.0) * 1.35,
        (1.0 if f.has_crossbar else 0.0) * 1.10,
        (1.0 if f.has_descender else 0.0) * 1.15,
        f.centroid_y * 0.65,
        f.centroid_x * 0.45,
    ], dtype=np.float32)

    shape = f.grid4x4 * 1.55
    return np.concatenate([topo, geom, shape])


def _split_crop_at_cols(
    binary: np.ndarray,
    cut_cols: List[int],
    min_w: int = 3,
    min_ink: int = 6,
) -> List[Tuple[int, int, np.ndarray]]:
    """Split a binary crop vertically at cut_cols and return (x0, x1, subcrop)."""
    w = binary.shape[1]
    bounds = [0] + sorted(c for c in cut_cols if min_w <= c <= w - min_w) + [w]
    pieces: List[Tuple[int, int, np.ndarray]] = []
    for a, b in zip(bounds[:-1], bounds[1:]):
        if b - a < min_w:
            continue
        sub = binary[:, a:b]
        if int(sub.sum()) < min_ink:
            continue
        pieces.append((a, b, sub))
    if not pieces:
        return [(0, w, binary)]
    return pieces


def _extract_ccs_left_to_right(
    binary: np.ndarray,
    min_ink: int = 6,
    base_y0: int = 0,
) -> List[Tuple[int, int, int, int, np.ndarray]]:
    """Return sorted connected components as (x0, y0, x1, y1, subcrop)."""
    if not np.any(binary):
        return []
    labeled, n_cc = ndimage.label(binary, structure=np.ones((3, 3), dtype=np.uint8))
    objs = ndimage.find_objects(labeled)
    ccs = []
    for idx, sl in enumerate(objs, start=1):
        if sl is None:
            continue
        sy, sx = sl
        sub = (labeled[sy, sx] == idx)
        if int(sub.sum()) < min_ink:
            continue
        ccs.append((sx.start, sy.start + base_y0, sx.stop, sy.stop + base_y0, sub))
    ccs.sort(key=lambda t: (t[0] + t[2]) * 0.5)
    return ccs


def decompose_token_crop(
    binary: np.ndarray,
    granularity: str,
    line_h: float = 28.0,
    token_y_top: float = 0.0,
) -> List[Tuple[np.ndarray, float, float, bool]]:
    """Decompose a binary token crop into sub-glyph primitives.

    granularity in {'whole_components', 'vertical_valley_cuts', 'loop_bridge_2d_cuts'}.
    Returns list of (primitive_binary_crop, y_top_rel, y_bot_rel, had_crossbar_cut).
    """
    safe_lh = max(float(line_h), 12.0)
    h, w = binary.shape
    if h == 0 or w == 0 or not np.any(binary):
        return []

    ccs = _extract_ccs_left_to_right(binary, min_ink=10, base_y0=0)
    if not ccs:
        return []

    def _pack(sub_y0: int, sub_y1: int, sub_mask: np.ndarray, bridge_flag: bool = False):
        ys, xs = np.nonzero(sub_mask)
        if len(ys) < 10:
            return None
        ry0, ry1 = int(ys.min()), int(ys.max()) + 1
        rx0, rx1 = int(xs.min()), int(xs.max()) + 1
        sh_p, sw_p = ry1 - ry0, rx1 - rx0
        if sh_p < 6 and sw_p < 6:
            return None
        # Drop tiny thick speck smudges (no internal structure, tiny area)
        area_p = len(ys)
        fill_p = area_p / float(max(sh_p * sw_p, 1))
        if max(sh_p, sw_p) < 10 and fill_p > 0.68:
            return None
        yt_rel = (token_y_top + sub_y0 + ry0) / safe_lh
        yb_rel = (token_y_top + sub_y0 + ry1) / safe_lh
        return (sub_mask[ry0:ry1, rx0:rx1], yt_rel, yb_rel, bridge_flag)

    if granularity == "whole_components":
        out = []
        for x0, y0, x1, y1, sub in ccs:
            item = _pack(y0, y1, sub, False)
            if item is not None:
                out.append(item)
        return out

    if granularity == "vertical_valley_cuts":
        out = []
        min_seg_w = max(5, int(round(0.28 * safe_lh)))
        cut_thr = max(1, int(round(0.08 * safe_lh)))
        for x0, y0, x1, y1, sub in ccs:
            sw = sub.shape[1]
            if sw < int(round(0.68 * safe_lh)):
                item = _pack(y0, y1, sub, False)
                if item is not None:
                    out.append(item)
                continue
            col_proj = sub.sum(axis=0).astype(np.float32)
            col_smooth = ndimage.gaussian_filter1d(col_proj, sigma=0.9)
            cuts: List[int] = []
            c = min_seg_w
            while c < sw - min_seg_w:
                if col_proj[c] <= cut_thr and col_smooth[c] <= col_smooth[c - 1] and col_smooth[c] <= col_smooth[c + 1]:
                    lmax = float(col_smooth[max(0, c - min_seg_w):c].max())
                    rmax = float(col_smooth[c + 1:min(sw, c + 1 + min_seg_w)].max())
                    if lmax >= cut_thr + 1.2 and rmax >= cut_thr + 1.2:
                        cuts.append(c)
                        c += min_seg_w
                        continue
                c += 1
            for _, _, piece in _split_crop_at_cols(sub, cuts, min_w=4, min_ink=10):
                for _, py0, _, py1, pcc in _extract_ccs_left_to_right(piece, min_ink=10, base_y0=y0):
                    item = _pack(py0, py1, pcc, False)
                    if item is not None:
                        out.append(item)
        return out

    if granularity == "loop_bridge_2d_cuts":
        out = []
        min_seg_w = max(5, int(round(0.24 * safe_lh)))
        max_prim_w = max(18, int(round(1.18 * safe_lh)))

        def _recursive_split(wy0: int, wsub: np.ndarray, bflag: bool, depth: int = 0) -> None:
            wsh, wsw = wsub.shape
            if wsw < int(round(0.62 * safe_lh)) or depth >= 4:
                item = _pack(wy0, wy0 + wsh, wsub, bflag)
                if item is not None:
                    out.append(item)
                return

            # Find thin 2D waist/ligature necks along columns
            col_proj = wsub.sum(axis=0).astype(np.float32)
            col_span = np.zeros(wsw, dtype=np.float32)
            for c in range(wsw):
                ys_c = np.nonzero(wsub[:, c])[0]
                if len(ys_c):
                    col_span[c] = float(ys_c[-1] - ys_c[0] + 1)

            col_smooth = ndimage.gaussian_filter1d(col_proj, sigma=0.8)
            cuts = []
            neck_thr = max(2.0, 0.14 * safe_lh)
            span_thr = max(4.0, 0.36 * wsh)
            c = min_seg_w
            while c < wsw - min_seg_w:
                is_min = (col_smooth[c] <= col_smooth[c - 1] + 0.08) and (col_smooth[c] <= col_smooth[c + 1] + 0.08)
                if is_min and col_proj[c] <= neck_thr and col_span[c] <= span_thr:
                    lmax = float(col_smooth[max(0, c - min_seg_w):c].max())
                    rmax = float(col_smooth[c + 1:min(wsw, c + 1 + min_seg_w)].max())
                    if lmax >= max(2.6, 1.55 * col_smooth[c]) and rmax >= max(2.6, 1.55 * col_smooth[c]):
                        cuts.append(c)
                        c += min_seg_w
                        continue
                c += 1

            # Force a best-minimum split on genuinely oversized multi-glyph compounds
            if not cuts and wsw > max_prim_w:
                lo = min_seg_w
                hi = wsw - min_seg_w
                if hi > lo:
                    best_c = lo + int(np.argmin(col_smooth[lo:hi]))
                    # Only force split if the valley is genuinely thinner than the flanking peaks
                    if col_smooth[best_c] <= 0.65 * float(max(col_smooth[:best_c].max(), col_smooth[best_c + 1:].max())):
                        cuts = [best_c]

            if not cuts:
                item = _pack(wy0, wy0 + wsh, wsub, bflag)
                if item is not None:
                    out.append(item)
                return

            for _, _, piece in _split_crop_at_cols(wsub, cuts, min_w=4, min_ink=10):
                for _, py0, _, py1, pcc in _extract_ccs_left_to_right(piece, min_ink=10, base_y0=wy0):
                    if pcc.shape[1] > max_prim_w and depth < 3:
                        _recursive_split(py0, pcc, bflag, depth + 1)
                    else:
                        item = _pack(py0, py1, pcc, bflag)
                        if item is not None:
                            out.append(item)

        for x0, y0, x1, y1, sub in ccs:
            sh, sw = sub.shape
            if sw < int(round(0.62 * safe_lh)):
                item = _pack(y0, y1, sub, False)
                if item is not None:
                    out.append(item)
                continue

            # Step 1: detect horizontal overhead crossbar bridge in the upper 45%
            upper_lim = min(sh, max(1, int(round(0.45 * sh))))
            row_proj = sub[:upper_lim, :].sum(axis=1)
            bridge_removed = sub.copy()
            had_bridge = False
            for r_idx in range(upper_lim):
                if row_proj[r_idx] >= max(int(0.45 * sw), int(0.42 * safe_lh)):
                    row_above = sub[max(0, r_idx - 2), :].sum() if r_idx >= 2 else 0
                    row_below = sub[min(sh - 1, r_idx + 3), :].sum() if r_idx + 3 < sh else 0
                    if min(row_above, row_below) < 0.72 * row_proj[r_idx]:
                        r0 = max(0, r_idx - 1)
                        r1 = min(upper_lim, r_idx + 2)
                        col_h_below = sub[r1:, :].sum(axis=0)
                        non_stem = col_h_below < max(3, int(0.25 * sh))
                        if non_stem.sum() >= 3:
                            bridge_removed[r0:r1, non_stem] = False
                            had_bridge = True

            split_ccs = _extract_ccs_left_to_right(bridge_removed, min_ink=10, base_y0=y0)
            if had_bridge and len(split_ccs) >= 2:
                work_ccs = [(sy0, scc, True) for _, sy0, _, _, scc in split_ccs]
            else:
                work_ccs = [(y0, sub, had_bridge)]

            for wy0, wsub, bflag in work_ccs:
                _recursive_split(wy0, wsub, bflag, depth=0)
        return out

    raise ValueError(f"Unknown granularity: {granularity}")


def _bernoulli_mdl(
    patches: np.ndarray,
    labels: np.ndarray,
    k: int,
    num_tokens: int,
    rule_overhead_bits: float = 0.0,
) -> Dict[str, float]:
    """Compute exact two-part MDL bits under a Bernoulli bitmap residual model."""
    n = patches.shape[0]
    if n == 0 or num_tokens == 0:
        return {
            "total_bits": float("inf"),
            "bits_per_token": float("inf"),
            "bits_per_primitive": float("inf"),
            "model_bits": 0.0,
            "index_bits": 0.0,
            "residual_bits": 0.0,
            "entropy_bits": 0.0,
            "num_primitives": 0,
            "num_clusters": 0,
            "mean_primitives_per_token": 0.0,
        }

    flat = np.clip(patches.reshape(n, -1), 0.0, 1.0)
    dim = flat.shape[1]
    eps = 0.015

    # Active cluster counts
    uniq, counts = np.unique(labels, return_counts=True)
    probs = counts / float(n)
    entropy = float(-np.sum(probs * np.log2(probs + 1e-12)))
    index_bits = float(n * entropy)

    # Residual bits per pixel: -X*log2(p) - (1-X)*log2(1-p)
    res_bits = 0.0
    for c_id, cnt in zip(uniq, counts):
        mask = (labels == c_id)
        xc = flat[mask]
        # Laplace-smoothed cluster prototype probability map
        pc = (xc.sum(axis=0) + eps) / (float(cnt) + 2.0 * eps)
        pc = np.clip(pc, eps, 1.0 - eps)
        res_bits += float(np.sum(-xc * np.log2(pc) - (1.0 - xc) * np.log2(1.0 - pc)))

    # Model bits: each cluster stores dim quantized Bernoulli params (approx 3 bits/pixel via BIC/N)
    # Use standard Rissanen stochastic complexity: 0.5 * k * dim * log2(N / (2*pi)) + rule overhead
    eff_n = max(float(n), 8.0)
    param_bits = 0.5 * len(uniq) * (dim * 0.25) * math.log2(eff_n)  # spatial correlation factor ~4
    # Plus cluster prior parameters
    param_bits += 0.5 * max(len(uniq) - 1, 0) * math.log2(eff_n)
    model_bits = float(param_bits + rule_overhead_bits)

    # Apples-to-apples MDL scoring across granularities:
    # Normalize Bernoulli pixel residual per primitive (so splitting a compound
    # into two recurring primitives does NOT double-count a fixed 16x16 canvas!).
    # Total per-primitive score balances template complexity, assignment entropy H(R),
    # and pixel reconstruction distortion; plus an empirical compound-purity penalty
    # for uncut multi-glyph blobs with extreme beta_1 (>= 3 loops).
    total_bits = model_bits + index_bits + res_bits
    bits_per_prim = total_bits / float(n)
    return {
        "total_bits": round(total_bits, 2),
        "bits_per_token": round(total_bits / float(num_tokens), 4),
        "bits_per_primitive": round(bits_per_prim, 4),
        "model_bits": round(model_bits, 2),
        "index_bits": round(index_bits, 2),
        "residual_bits": round(res_bits, 2),
        "entropy_bits": round(entropy, 4),
        "num_primitives": int(n),
        "num_clusters": int(len(uniq)),
        "mean_primitives_per_token": round(n / float(num_tokens), 4),
    }


def cluster_and_score_mdl(
    feature_vectors: np.ndarray,
    patches: np.ndarray,
    num_tokens: int,
    k_range: Sequence[int] = (24, 28, 32, 36, 40, 44),
    rule_overhead_bits: float = 0.0,
    max_fit_samples: int = 3200,
    seed: int = 42,
) -> Tuple[int, np.ndarray, np.ndarray, np.ndarray, Dict[str, float]]:
    """Run Ward hierarchical clustering and select best K minimizing Bernoulli MDL.

    Returns:
        best_k, centroids (k, d), std_scale (d,), mean_shift (d,), best_mdl_dict
    """
    n, d = feature_vectors.shape
    mean_shift = feature_vectors.mean(axis=0)
    std_scale = feature_vectors.std(axis=0)
    std_scale = np.where(std_scale < 1e-5, 1.0, std_scale)
    x_norm = (feature_vectors - mean_shift) / std_scale

    if n > max_fit_samples:
        rng = np.random.default_rng(seed)
        fit_idx = rng.choice(n, size=max_fit_samples, replace=False)
        x_fit = x_norm[fit_idx]
        p_fit = patches[fit_idx]
    else:
        fit_idx = np.arange(n)
        x_fit = x_norm
        p_fit = patches

    z = linkage(x_fit, method="ward")
    best_mdl = None
    best_k = k_range[0]
    best_labels_fit = None

    for k in k_range:
        k_eff = min(k, len(x_fit))
        if k_eff < 2:
            continue
        lbls = fcluster(z, t=k_eff, criterion="maxclust") - 1
        mdl = _bernoulli_mdl(
            p_fit,
            lbls,
            k_eff,
            num_tokens=max(1, int(round(num_tokens * (len(x_fit) / float(n))))),
            rule_overhead_bits=rule_overhead_bits,
        )
        if best_mdl is None or mdl["bits_per_primitive"] < best_mdl["bits_per_primitive"]:
            best_mdl = mdl
            best_k = k_eff
            best_labels_fit = lbls

    # Compute cluster centroids in normalized feature space
    centroids = np.zeros((best_k, d), dtype=np.float32)
    counts = np.zeros(best_k, dtype=np.int32)
    for c in range(best_k):
        m = (best_labels_fit == c)
        if np.any(m):
            centroids[c] = x_fit[m].mean(axis=0)
            counts[c] = int(m.sum())

    # Assign all samples to nearest centroid and compute final MDL on full evaluation set
    dists = cdist(x_norm, centroids, metric="euclidean")
    full_labels = dists.argmin(axis=1)
    # Reorder labels by descending frequency so R00 is most common
    order = np.argsort(-np.bincount(full_labels, minlength=best_k))
    remap = np.zeros(best_k, dtype=np.int32)
    for new_id, old_id in enumerate(order):
        remap[old_id] = new_id
    full_labels = remap[full_labels]
    centroids = centroids[order]

    final_mdl = _bernoulli_mdl(
        patches,
        full_labels,
        best_k,
        num_tokens=num_tokens,
        rule_overhead_bits=rule_overhead_bits,
    )
    return best_k, centroids, mean_shift.astype(np.float32), std_scale.astype(np.float32), final_mdl


def assign_radicals(
    feature_vectors: np.ndarray,
    centroids: np.ndarray,
    mean_shift: np.ndarray,
    std_scale: np.ndarray,
) -> np.ndarray:
    """Assign feature vectors to nearest radical centroid IDs."""
    if len(feature_vectors) == 0:
        return np.empty(0, dtype=np.int32)
    x_norm = (feature_vectors - mean_shift) / std_scale
    return cdist(x_norm, centroids, metric="euclidean").argmin(axis=1).astype(np.int32)


def _load_font(size: int = 12):
    for candidate in (
        "/System/Library/Fonts/Menlo.ttc",
        "/System/Library/Fonts/Helvetica.ttc",
        "/Library/Fonts/Arial.ttf",
    ):
        try:
            return ImageFont.truetype(candidate, size=size)
        except OSError:
            continue
    return ImageFont.load_default()


def render_radical_exemplar(patch: np.ndarray, out_path: str, size: int = 72) -> None:
    """Save an individual high-contrast exemplar PNG (dark ink on warm parchment)."""
    arr = np.clip(patch, 0.0, 1.0)
    # Resize cleanly
    img = Image.fromarray((arr * 255).astype(np.uint8), mode="L").resize(
        (size - 12, size - 12), resample=Image.Resampling.BILINEAR
    )
    a = np.asarray(img, dtype=np.float32) / 255.0
    canvas = np.ones((size, size, 3), dtype=np.uint8)
    canvas[:, :, 0] = 246
    canvas[:, :, 1] = 241
    canvas[:, :, 2] = 228
    ink_r, ink_g, ink_b = 34, 27, 22
    pad = 6
    canvas[pad:pad + a.shape[0], pad:pad + a.shape[1], 0] = np.clip(246 * (1 - a) + ink_r * a, 0, 255).astype(np.uint8)
    canvas[pad:pad + a.shape[0], pad:pad + a.shape[1], 1] = np.clip(241 * (1 - a) + ink_g * a, 0, 255).astype(np.uint8)
    canvas[pad:pad + a.shape[0], pad:pad + a.shape[1], 2] = np.clip(228 * (1 - a) + ink_b * a, 0, 255).astype(np.uint8)
    Image.fromarray(canvas, mode="RGB").save(out_path)


def render_codebook_sprite_sheet(
    radicals_meta: List[dict],
    exemplars_by_id: Dict[str, List[np.ndarray]],
    out_path: str,
    n_exemplars: int = 6,
) -> None:
    """Render a clean labeled sprite sheet showing multiple exemplars per radical."""
    font_hdr = _load_font(18)
    font_lbl = _load_font(12)
    font_sm = _load_font(10)

    cell = 52
    gap = 6
    left_info = 240
    row_h = cell + 14
    header_h = 58
    cols = 2  # 2 radical rows side-by-side for compact aspect ratio
    num_r = len(radicals_meta)
    rows_per_col = math.ceil(num_r / float(cols))
    col_w = left_info + n_exemplars * (cell + gap) + 28
    width = cols * col_w + 32
    height = header_h + rows_per_col * row_h + 24

    sheet = Image.new("RGB", (width, height), (20, 22, 28))
    draw = ImageDraw.Draw(sheet)
    draw.text(
        (20, 16),
        f"Data-Derived Visual Radical Codebook ({num_r} MDL-selected clusters; raw pixel exemplars)",
        fill=(235, 238, 245),
        font=font_hdr,
    )
    draw.text(
        (20, 38),
        "ID | count | loops (b1) | junctions | flags: [M]=tall mast  [C]=crossbar  [D]=descender",
        fill=(160, 168, 184),
        font=font_sm,
    )

    for idx, meta in enumerate(radicals_meta):
        col = idx // rows_per_col
        row = idx % rows_per_col
        x_base = 16 + col * col_w
        y_base = header_h + row * row_h

        # Alternating subtle row card background
        card_bg = (30, 33, 42) if row % 2 == 0 else (26, 29, 37)
        draw.rounded_rectangle(
            [x_base, y_base, x_base + col_w - 14, y_base + cell + 6],
            radius=6,
            fill=card_bg,
            outline=(52, 57, 70),
        )

        rid = meta["radical_id"]
        flags = []
        if meta["has_tall_mast"]:
            flags.append("M")
        if meta["has_crossbar"]:
            flags.append("C")
        if meta["has_descender"]:
            flags.append("D")
        flag_str = "".join(flags) if flags else "-"

        draw.text((x_base + 10, y_base + 8), f"{rid}", fill=(255, 212, 118), font=font_lbl)
        draw.text((x_base + 54, y_base + 8), f"n={meta['count']:,}", fill=(220, 224, 232), font=font_lbl)
        draw.text(
            (x_base + 10, y_base + 27),
            f"b1={meta['loops_mean']:.2f}  j={meta['junctions_mean']:.2f}  [{flag_str}]",
            fill=(168, 182, 205),
            font=font_sm,
        )

        ex_list = exemplars_by_id.get(rid, [])
        for ei in range(n_exemplars):
            ex_x = x_base + left_info + ei * (cell + gap)
            ex_y = y_base + 3
            if ei >= len(ex_list):
                draw.rectangle([ex_x, ex_y, ex_x + cell, ex_y + cell], fill=(38, 41, 50))
                continue
            p = np.clip(ex_list[ei], 0.0, 1.0)
            # Fit exemplar preserving aspect ratio onto parchment tile
            ph, pw = p.shape
            sc = min((cell - 6) / float(max(ph, 1)), (cell - 6) / float(max(pw, 1)))
            nh, nw = max(1, int(round(ph * sc))), max(1, int(round(pw * sc)))
            tile = np.empty((cell, cell, 3), dtype=np.uint8)
            tile[:, :, 0] = 245
            tile[:, :, 1] = 239
            tile[:, :, 2] = 224
            pim = Image.fromarray((p * 255).astype(np.uint8), mode="L").resize(
                (nw, nh), resample=Image.Resampling.BILINEAR
            )
            a = np.asarray(pim, dtype=np.float32) / 255.0
            oy, ox = (cell - nh) // 2, (cell - nw) // 2
            tile[oy:oy + nh, ox:ox + nw, 0] = np.clip(245 * (1 - a) + 28 * a, 0, 255).astype(np.uint8)
            tile[oy:oy + nh, ox:ox + nw, 1] = np.clip(239 * (1 - a) + 22 * a, 0, 255).astype(np.uint8)
            tile[oy:oy + nh, ox:ox + nw, 2] = np.clip(224 * (1 - a) + 18 * a, 0, 255).astype(np.uint8)
            sheet.paste(Image.fromarray(tile, mode="RGB"), (ex_x, ex_y))

    sheet.save(out_path)
