"""Measure relative line spacing near margin marks in native manuscript scans."""
from collections import defaultdict
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage, signal

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/v9/rows"
LO, HI = 180, 1500


def read_marks():
    marks = {}
    for line in (ROOT / "data/v8/margins.txt").read_text().splitlines():
        fields = line.partition("#")[0].split()
        if len(fields) > 1:
            marks[fields[0]] = np.asarray([tuple(map(int, s.rstrip("+").split(","))) for s in fields[1:]])
    if list(marks) != [f"S{n}" for n in range(184, 207)]:
        raise ValueError("Expected S184–S206 with marks in scan order")
    return marks


def row_peaks(image, x):
    """The only side information is the left edge of the text crop."""
    gray = np.asarray(image.crop((x, 0, x + 300, 2000)).convert("L"), dtype=float)
    ink = ndimage.uniform_filter(gray, size=33) - gray > 24
    trace = ndimage.gaussian_filter1d(ink.mean(axis=1), 2.8)
    peaks = signal.find_peaks(trace, distance=20, height=.048, prominence=.024)[0]
    return peaks[(peaks > 100) & (peaks < 1600)]


def match_rows(peaks, heights, offset=8, reject_large=False):
    """Return peak indices, eligibility and scores. Null matches keep zero weight."""
    if len(peaks) < 3:
        raise ValueError("Insufficient peaks to compare gaps")
    d = np.abs(heights[:, None] + offset - peaks)
    index = d.argmin(axis=1)
    matched = (d.min(axis=1) <= 17) & (index > 0) & (index + 1 < len(peaks))
    gap = np.diff(peaks)
    inside = index.clip(1, len(peaks) - 2)
    before, after = gap[inside-1], gap[inside]
    if reject_large:
        matched &= (before <= 60) & (after <= 60)
    score = np.where(matched, np.minimum(60, before) - np.minimum(60, after), 0)
    return index, matched, score


def page_scores(peaks, targets, offset=8, reject_large=False):
    """Compute all shifted scores using the same bounds and eligibility rule."""
    index, matched, score = match_rows(peaks, np.arange(LO, HI), offset, reject_large)
    shifts = (targets[:, None] - LO + np.arange(HI - LO)) % (HI - LO)
    observations = []
    for y in targets.tolist():
        j = int(index[y-LO])
        row = dict(y=y, peak=int(peaks[j]), valid=bool(matched[y-LO]), score=int(score[y-LO]))
        if row["valid"]:
            row.update(above=int(peaks[j]-peaks[j-1]), below=int(peaks[j+1]-peaks[j]))
        observations.append(row)
    return score[shifts].sum(axis=0), observations


def exact_tail(scores):
    """Integer polynomial coefficients count every joint offset combination."""
    low = 0
    dist = np.array([1], dtype=object)
    observed = 0
    for v in scores:
        observed += int(v[0])
        low += int(v.min())
        dist = np.convolve(dist, np.bincount(v - v.min()).astype(object))
    n = sum(dist)
    return dict(sum_px=observed, expected_sum_px=sum(float(a.mean()) for a in scores),
                p_upper=sum(dist[observed-low:])/n)


def summarize(period, shifts, records):
    valid = []
    leaf_shifts = defaultdict(lambda: np.zeros(HI - LO, dtype=int))
    n = 0
    for sid, v in shifts.items():
        valid.extend(r for r in records[sid] if r["valid"])
        n += len(records[sid])
        leaf_shifts[int(sid[1:]) // 2] += v
    score = sum(int(v[0]) for v in shifts.values())
    report = dict(pages=len(shifts), targets=n, matches=len(valid),
                  pages_positive=sum(int(v[0] > 0) for v in shifts.values()),
                  above_capped_px=sum(min(r["above"], 60) for r in valid)/len(valid),
                  below_capped_px=sum(min(r["below"], 60) for r in valid)/len(valid),
                  above_larger=sum(r["score"] > 0 for r in valid),
                  below_larger=sum(r["score"] < 0 for r in valid),
                  above_minus_below_per_target_px=score/n,
                  sum_px=score, expected_sum_px=sum(float(a.mean()) for a in shifts.values()))
    if period == "check":
        report.update(exact_tail(list(shifts.values())))
        report["paired_leaf_p_upper"] = exact_tail(list(leaf_shifts.values()))["p_upper"]
    return report


def row_control(peaks, records):
    """Exploratory control that rotates marked row identities, not pixel heights."""
    gaps = np.minimum(np.diff(peaks), 60)
    candidates = peaks[1:-1]
    possible = (candidates >= LO+8-17) & (candidates < HI+8+17)
    rows = candidates[possible]
    contrasts = (gaps[:-1] - gaps[1:])[possible]
    selected = [r["peak"] for r in records if r["valid"]]
    matches = np.isin(rows, selected)
    if int(matches.sum()) != len(selected) or not 0 < len(selected) < len(rows):
        raise ValueError("Expected distinct matches and unmatched rows")
    comparisons = contrasts[matches, None] - contrasts[~matches]
    rotations = (np.flatnonzero(matches)[:, None] + np.arange(len(rows))) % len(rows)
    return contrasts[rotations].sum(axis=0), dict(
        candidate_rows=len(rows),
        positive_rows=int((contrasts > 0).sum()),
        matched_positive_rows=int((contrasts[matches] > 0).sum()),
        auc=float(np.mean((comparisons > 0) + .5*(comparisons == 0))))


def followup(pages):
    scores, metrics = [], []
    for page in pages.values():
        if page["period"] != "check":
            continue
        values, control = row_control(np.array(page["peaks"]), page["targets"])
        page["row_control"] = control
        scores.append(values)
        metrics.append(control)
    report = exact_tail(scores)
    for key in ("candidate_rows", "positive_rows", "matched_positive_rows"):
        report[key] = sum(m[key] for m in metrics)
    report["mean_page_auc"] = float(np.mean([m["auc"] for m in metrics]))
    return report


def study():
    marks = read_marks()
    report = {"pages": {}}
    for sid, points in marks.items():
        x = int(points[:, 0].max()) + 38
        with Image.open(ROOT / f"data/scans/{sid}.jpg") as image:
            if image.height != 2000 or x + 360 > image.width:
                raise ValueError(f"Unexpected geometry on {sid}")
            report["pages"][sid] = dict(crop_x=x, peaks=row_peaks(image, x).tolist(),
                                        shifted_peaks=row_peaks(image, x + 60).tolist())
    for period, ids in [("exploration", range(184, 198)), ("check", range(198, 207))]:
        report[period] = {}
        for name, offset in [("primary", 8), ("offset0", 0), ("offset4", 4), ("offset12", 12),
                             ("farther_right", 8), ("reject_large_gaps", 8)]:
            shifts, records = {}, {}
            for i in ids:
                sid = f"S{i}"
                page = report["pages"][sid]
                peaks = np.asarray(page["shifted_peaks" if name == "farther_right" else "peaks"])
                y = marks[sid][1:-1, 1]
                targets = y[(y >= LO) & (y < HI)]
                shifts[sid], records[sid] = page_scores(peaks, targets, offset, name == "reject_large_gaps")
                if name == "primary":
                    page.update(period=period, targets=records[sid], sum_px=int(shifts[sid][0]),
                                expected_sum_px=float(shifts[sid].mean()))
            report[period][name] = summarize(period, shifts, records)
    report["exploratory_row_control"] = followup(report["pages"])
    return report


def viewer_data(pages):
    marks = read_marks()
    data = {}
    for sid, page in pages.items():
        xs = {int(y): int(x) for x, y in marks[sid]}
        data[sid] = dict(left=page["crop_x"], period=page["period"], points=[
            dict(r, x=xs[r["y"]]) for r in page["targets"]])
    return "const rowScans = " + json.dumps(data, separators=(",", ":")) + ";\n"


if __name__ == "__main__":
    result = study()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    (OUT / "rows.js").write_text(viewer_data(result["pages"]))
    for sid, page in result["pages"].items():
        print(sid, len(page["targets"]), page["sum_px"], round(page["expected_sum_px"], 2))
    print(json.dumps(result["exploration"]["primary"], indent=2))
    print(json.dumps(result["check"], indent=2))
    print(json.dumps(result["exploratory_row_control"], indent=2))
