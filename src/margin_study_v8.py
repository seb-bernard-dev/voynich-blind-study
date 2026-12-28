"""Study margin order and text geometry from the local image streams.

Run with python3 src/margin_study_v8.py. No transcription, inferred grammar,
historical assumptions, or Phase 7 labels enter the pixel or sequence tests.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = DATA / "v8"
LO, HI, STEP = 180, 1500, 32
FEATURES = ("combined", "vertical", "right", "central")


def read_marks(path=OUT / "margins.txt"):
    pages = {}
    for line in path.read_text().splitlines():
        fields = line.partition("#")[0].split()
        if not fields:
            continue
        sid, *points = fields
        if sid in pages:
            raise ValueError(f"Repeated scan {sid}")
        marks = []
        for point in points:
            x, y = map(int, point.removesuffix("+").split(","))
            if marks and y <= marks[-1]["y"]:
                raise ValueError(f"Unordered marks on {sid}")
            marks.append(dict(x=x, y=y, red=point.endswith("+")))
        pages[sid] = marks
    if list(pages) != [f"S{n}" for n in range(184, 208)]:
        raise ValueError("Expected one line per scan in order, including S207")
    return pages


def color_measures(image, x, y):
    """Center and outer red excess, evaluated without a color label."""
    tile = np.asarray(image.crop((x-25, y-25, x+26, y+26)), dtype=np.int16)
    rg = tile[:, :, 0] - tile[:, :, 1]
    delta = rg - np.median(rg)
    radius = np.hypot(*np.mgrid[-25:26, -25:26])
    ring = delta[(radius >= 12) & (radius < 24)]
    return dict(excess=round(float(np.percentile(delta[17:34, 17:34], 90)), 3),
                outer_fraction=float(np.mean(ring >= 15)))


def gray_peaks(image):
    """Propose compact ink clusters in a fixed strip without any point labels."""
    gray = np.asarray(image.crop((0, 0, 560, 1800)).convert("L"), np.float32)
    ink = np.clip((ndimage.uniform_filter(gray, size=39)-gray)/48, 0, 1)

    def band(outer, inner):
        whole = ndimage.uniform_filter(ink, size=outer)
        center = ndimage.uniform_filter(ink, size=inner)
        return (whole*outer**2-center*inner**2)/(outer**2-inner**2)

    score = band(37, 13) - 2.5*band(77, 51) + .3*band(25, 11)
    y, x = np.where((score == ndimage.maximum_filter(score, size=41)) & (score >= .12))
    return [(int(u), int(v), float(score[v, u])) for u, v in zip(x, y)
            if 45 <= u < 500 and 70 <= v < 1750]


def gray_audit(peaks, marks):
    """Prioritize unmatched peaks near the margin or unusually strong anywhere."""
    xs, ys = [m["x"] for m in marks], [m["y"] for m in marks]
    hits = set()
    review = []
    for x, y, strength in peaks:
        near = [i for i, (u, v) in enumerate(zip(xs, ys)) if (x-u)**2+(y-v)**2 <= 16**2]
        if near:
            hits.update(near)
        elif strength >= .30 or (marks and abs(np.interp(y, ys, xs)-x) <= 60):
            review.append([x, y, round(strength, 5)])
    return dict(peaks=len(peaks), matches=len(hits), review=review,
                missed=[i+1 for i in range(len(marks)) if i not in hits])


def traces(image):
    """Three smoothed traces. The left margin is outside the crop at every stage."""
    w = image.width
    left, mid, right = (int(f*w) for f in (.37, .70, .88))
    gray = np.asarray(image.crop((left, 0, right, image.height)).convert("L"), np.float32)
    mask = gray < ndimage.uniform_filter(gray, size=49) - 25
    center = mask[:, :mid-left]
    outer = mask[:, mid-left:]
    wide = ndimage.maximum_filter1d(center, size=4, axis=1).astype(np.float32)
    vertical = ndimage.uniform_filter1d(wide, size=23, axis=0) > .9
    raw = np.array([a.mean(axis=1) for a in (vertical, outer, center)])
    smoothed = ndimage.gaussian_filter1d(raw, sigma=5, axis=1)
    region = smoothed[:, 150:1550]
    return (smoothed-region.mean(1, keepdims=True))/region.std(1, keepdims=True).clip(.0001)


def text_scores(trace):
    """Index scores by y, with undefined values at the edges of the image."""
    vertical, right, center = trace
    y = np.arange(24, trace.shape[1]-24)
    parts = np.array([vertical[y+16]-vertical[y-20],
                      right[y+24]-right[y-24],
                      center[y+24]-center[y-12]])
    scores = np.full((4, trace.shape[1]), np.nan)
    scores[0, y] = parts.sum(axis=0)
    scores[1:, y] = parts
    return scores


def convolve_counts(distributions):
    """Exact count of combinations by sum, with unbounded Python integers."""
    total = Counter({0: 1})
    for dist in distributions:
        new = Counter()
        for a, ways_a in total.items():
            for b, ways_b in dist.items():
                new[a+b] += ways_a*ways_b
        total = new
    return total


def tail(dist, observed):
    count = sum(dist.values())
    return dict(observed=observed, expected=sum(i*n for i, n in dist.items())/count,
                upper_p=sum(n for i, n in dist.items() if i >= observed)/count)


@lru_cache(None)
def change_distribution(red, pale, first=None, last=None):
    """Count all distinct strings with fixed totals and optional fixed endpoints."""
    size = red + pale
    states = {(0, None, 0): 1}
    for i in range(size):
        new = defaultdict(int)
        for (used, prev, changes), ways in states.items():
            for bit in (0, 1):
                if used+bit > red or i+1-used-bit > pale:
                    continue
                if i == 0 and first is not None and bit != first:
                    continue
                if i == size-1 and last is not None and bit != last:
                    continue
                new[used+bit, bit, changes+int(prev is not None and bit != prev)] += ways
        states = new
    hist = Counter()
    for (_, _, k), n in states.items():
        hist[k] += n
    return hist


def changes(seq):
    return sum(a != b for a, b in zip(seq, seq[1:]))


def ceiling(seq):
    """Each transition uses one incident edge of each color."""
    if len(seq) < 2:
        return 0
    red_edges = 2*sum(seq) - seq[0] - seq[-1]
    return min(red_edges, 2*(len(seq)-1)-red_edges)


def sequence_test(sequences):
    nonempty = [s for s in sequences if s]
    observed = sum(map(changes, nonempty))
    result = dict(pairs=sum(len(s)-1 for s in nonempty),
                  perfect=sum(changes(s) == len(s)-1 for s in nonempty),
                  at_ceiling=sum(changes(s) == ceiling(s) for s in nonempty),
                  ceiling=sum(map(ceiling, nonempty)),
                  red=sum(map(sum, nonempty)), marks=sum(map(len, nonempty)))
    # Descriptive reconstruction, not an independent out-of-sample test.
    triples = [(a, b, c) for s in nonempty for a, b, c in zip(s, s[1:], s[2:])]
    votes = [a != b for a, b, c in triples if a == c]
    result["masked"] = dict(correct=sum(votes), attempted=len(votes),
                            abstained=len(triples)-len(votes))
    for fixed, name in [(False, "totals"), (True, "endpoints")]:
        dists = [change_distribution(sum(s), len(s)-sum(s),
                                     s[0] if fixed else None, s[-1] if fixed else None)
                 for s in nonempty]
        result[name] = tail(convolve_counts(dists), observed)
    return result


def shift_wins(scores, targets, lo=LO, hi=HI, step=STEP):
    """All circular displacements of one page. The score never wraps at an edge."""
    y = np.arange(lo, hi)
    win = (scores[y] > scores[y-step]) & (scores[y] > scores[y+step])
    shifted = (np.array(targets, dtype=int)[:, None]-lo + np.arange(hi-lo)) % (hi-lo)
    return win[shifted].sum(axis=0)


def evaluate_text(all_shifts):
    report = {}
    for phase, ids in [("exploration", range(184, 198)), ("check", range(198, 207))]:
        pages = [all_shifts[f"S{n}"] for n in ids]
        report[phase] = {}
        for i, feature in enumerate(FEATURES):
            counts = [page[i] for page in pages]
            hist = convolve_counts(Counter(map(int, v)) for v in counts)
            result = tail(hist, sum(int(v[0]) for v in counts))
            if phase == "exploration":
                del result["upper_p"]  # score selected here
            report[phase][feature] = result
        # Move both sides of the same leaf together as a dependence check.
        by_leaf = defaultdict(list)
        for n, page in zip(ids, pages):
            by_leaf[n//2].append(page[0])
        hist = convolve_counts(Counter(map(int, sum(v))) for v in by_leaf.values())
        if phase == "check":
            primary = report[phase]["combined"]
            primary["paired_p"] = tail(hist, primary["observed"])["upper_p"]
    return report


def sign_flip(deltas):
    """Two-sided exact page sign test on a mean difference, via meet in the middle."""
    def sums(values):
        v = np.array([0.])
        for d in values:
            v = np.concatenate((v+d, v-d))
        return v
    split = len(deltas)//2
    a = sums(deltas[:split])
    b = np.sort(sums(deltas[split:]))
    limit = abs(sum(deltas))-1e-10
    # Symmetric distribution, so double the right tail unless both tails overlap.
    p = 1. if limit <= 0 else 2*int((len(b)-np.searchsorted(b, limit-a)).sum())/(len(a)*len(b))
    return dict(pages=len(deltas), mean_red_minus_other=float(np.mean(deltas)),
                two_sided_p=p, adjusted_p=min(1., 2*p))


def compare_colors(pages, key):
    diffs = []
    for marks in pages.values():
        a, b = [[m[key] for m in marks if m["red"] == color and key in m]
                for color in (True, False)]
        if a and b:
            diffs.append(float(np.mean(a)-np.mean(b)))
    return sign_flip(diffs)


def previous_audit():
    """Summarize the old series separately, without treating it as ground truth."""
    recipes = json.loads((DATA / "v7/star_recipe_canon.json").read_text())["recipes"]
    cycle = ["Act Ia", "Act II", "Act IV", "85-86 Switchboard"]
    plates = {}
    for path in sorted((DATA / "v7/plates").glob("canon_*.png")):
        with Image.open(path) as im:
            plates[path.name] = all(lo == hi == 255 for lo, hi in im.convert("RGB").getextrema())
    return dict(entries=len(recipes), star_flags=sum(r["has_star"] for r in recipes),
                red_flags=sum(r["pigment_class"] == "red_painted" for r in recipes),
                cycle_matches=sum(r["provenance"] == cycle[i % 4] for i, r in enumerate(recipes)),
                all_white=plates)


def study():
    pages = read_marks()
    manifest = {p["scan_id"]: p for p in json.loads((DATA / "manifest.json").read_text())["scans"]}
    original = (ROOT / "2002046.pdf").read_bytes()
    report = dict(pdf_sha256=sha256(original).hexdigest(), pages={})
    offset = 0
    shifts = {}
    for sid, marks in pages.items():
        path = DATA / "scans" / f"{sid}.jpg"
        stream = path.read_bytes()
        start = original.index(stream, offset)
        offset = start + len(stream)
        page = report["pages"][sid] = dict(folio=manifest[sid]["folio"], marks=marks,
                                           sha256=sha256(stream).hexdigest(), byte_offset=start)
        with Image.open(path) as im:
            if im.size != (manifest[sid]["width"], 2000):
                raise ValueError(f"Unexpected image geometry on {sid}")
            page["gray"] = gray_audit(gray_peaks(im), marks)
            if not marks:
                continue
            scores = text_scores(traces(im))
            targets = []
            for i, m in enumerate(marks):
                x, y = m["x"], m["y"]
                if not (25 <= x < int(.37*im.width)-35 and 25 <= y < im.height-25):
                    raise ValueError(f"Check margin coordinates on {sid}")
                m.update(color_measures(im, x, y))
                if i+1 < len(marks):
                    m["gap"] = marks[i+1]["y"] - y
                if 0 < i < len(marks)-1 and LO <= y < HI:
                    targets.append(y)
                    before, at, after = (float(scores[0, y+d]) for d in (-STEP, 0, STEP))
                    m.update(score=at, above=before, below=after, win=at > max(before, after))
            shifts[sid] = [shift_wins(s, targets) for s in scores]
            colors = [m["red"] for m in marks]
            page["changes"] = changes(colors)
            page["ceiling"] = ceiling(colors)
            page["red_outer_mean"] = float(np.mean([m["outer_fraction"] for m in marks if m["red"]]))
            page.update(targets=len(targets), wins=int(shifts[sid][0][0]),
                        expected=float(shifts[sid][0].mean()))
    audit = [p["gray"] for p in report["pages"].values()]
    report["gray"] = dict(peaks=sum(a["peaks"] for a in audit),
                          matches=sum(a["matches"] for a in audit),
                          to_review=sum(len(a["review"]) for a in audit),
                          missed_red=sum(p["marks"][i-1]["red"] for p in report["pages"].values()
                                         for i in p["gray"]["missed"]))
    seq = {s: [m["red"] for m in ms] for s, ms in pages.items() if ms}
    report["order"] = sequence_test(seq.values())
    report["without_tiny"] = sequence_test(
        [m["red"] for m in ms if not (sid == "S190" and m["y"] == 329)]
        for sid, ms in pages.items())
    report["optical"] = {}
    for cutoff in (10, 12, 15):
        bits = [[m["excess"] >= cutoff for m in ms] for ms in pages.values()]
        item = sequence_test(bits)
        item["agreements"] = sum(a == m["red"] for s, ms in zip(bits, pages.values())
                                 for a, m in zip(s, ms))
        report["optical"][str(cutoff)] = item
    ids = list(seq)
    joins = [dict(left=a, right=b, change=seq[a][-1] != seq[b][0],
                  gap=manifest[b]["folio_num"] - manifest[a]["folio_num"] > 1)
             for a, b in zip(ids, ids[1:])]
    report["joins"] = joins
    report["first_red"] = sum(s[0] for s in seq.values())
    report["last_red"] = sum(s[-1] for s in seq.values())
    report["text"] = evaluate_text(shifts)
    for phase, lo, hi in [("exploration", 184, 198), ("check", 198, 207)]:
        report["text"][phase]["targets"] = sum(report["pages"][f"S{i}"]["targets"] for i in range(lo, hi))
    report["color_contrasts"] = {k: compare_colors(pages, k) for k in ["gap", "score"]}
    report["previous"] = previous_audit()
    return report


def viewer_data(report):
    # Small file:// companion, no web server or network request for JSON needed.
    pages = {sid: dict(folio=p["folio"], review=p["gray"]["review"], missed=p["gray"]["missed"], marks=[
        [m["x"], m["y"], int(m["red"]), m["excess"], round(100*m["outer_fraction"], 2)]
        for m in p["marks"]]) for sid, p in report["pages"].items()}
    return "const marginPages = " + json.dumps(pages, separators=(",", ":")) + ";\n"


if __name__ == "__main__":
    results = study()
    (OUT / "results.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")
    (OUT / "viewer.js").write_text(viewer_data(results))
    print(json.dumps({k: v for k, v in results.items() if k not in ("pages", "joins")}, indent=2))
    for sid, p in results["pages"].items():
        if p["marks"]:
            print(sid, p["wins"], "/", p["targets"], "expected", round(p["expected"], 2))
