"""Image-only comparison of isolated lettering and same-page text strips."""
from __future__ import annotations

import itertools
import json
import csv
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage, signal

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/v9/diagrams"


def regions(path=OUT / "regions.txt"):
    result = {}
    for line in path.read_text().splitlines():
        fields = line.partition("#")[0].split()
        if not fields:
            continue
        role = fields[0]
        if role.startswith("S"):
            groups = result[role] = []
            continue
        x, y, r, b = map(int, fields[1:])
        if not (0 <= x < r and 0 <= y < b):
            raise ValueError(line)
        box = [x, y, r, b]
        if role == "P":
            groups.append(dict(body=box, labels=[]))
        elif role == "L":
            groups[-1]["labels"].append(box)
        else:
            raise ValueError(line)
    return result


def area(box):
    x, y, r, b = box
    return (r-x)*(b-y)


def overlap(a, b):
    return max(0, min(a[2], b[2])-max(a[0], b[0]))*max(0, min(a[3], b[3])-max(a[1], b[1]))


def balanced(groups):
    bodies = [g["body"] for g in groups]
    w = min(b[2]-b[0] for b in bodies)
    h = min(b[3]-b[1] for b in bodies)
    result = []
    for x, y, r, b in bodies:
        u, v = (x+r-w)//2, (y+b-h)//2
        result.append([u, v, u+w, v+h])
    return result


def ink(crop):
    """Local contrast. Filtering never uses pixels outside its own region."""
    a = np.asarray(crop.convert("L"), dtype=np.float64)
    return ndimage.gaussian_filter(np.maximum(0., ndimage.uniform_filter(a, 23)-a), 1.5)


def box_sums(a, h, w):
    s = np.pad(a.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    return s[h:, w:] - s[:-h, w:] - s[h:, :-w] + s[:-h, :-w]


def best_match(strip, template):
    """Evaluate every integer translation of a fixed-size window."""
    h, w = template.shape
    centered = template-template.mean()
    norm = np.linalg.norm(centered)
    if norm < 1e-9 or h > strip.shape[0] or w > strip.shape[1]:
        raise ValueError("Template lacks contrast or does not fit")
    numerator = signal.fftconvolve(strip, centered[::-1, ::-1], mode="valid")
    energy = box_sums(strip**2, h, w)-box_sums(strip, h, w)**2/template.size
    scores = numerator/(np.sqrt(energy.clip(1e-7))*norm)
    y, x = np.unravel_index(np.argmax(scores), scores.shape)
    return float(scores[y, x]), int(x), int(y)


def audit(sid, groups, old, page):
    # Only compare existing coordinates, never use any inferred text.
    labels = [box for g in groups for box in g["labels"]]
    bodies = [g["body"] for g in groups]
    result = {}
    words = {w["word_id"]: [x, y, x+width, y+height]
             for line in page["lines"] for w in line["words"]
             for x, y, width, height in [w["bbox"]]}
    for candidate in old:
        if candidate["scan_id"] != sid:
            continue
        x, y, w, h = candidate["bbox"]
        roi = x, y, x+w, y+h
        label = max(overlap(roi, b) for b in labels) / area(roi)
        body = max(overlap(roi, b) for b in bodies) / area(roi)
        status = "body" if body >= .8 else "caption" if label >= .8 else "other"
        coverage, wid = max((overlap(roi, b) / area(roi), wid) for wid, b in words.items())
        result[candidate["label_id"]] = dict(status=status, box=roi, best_word=wid,
                                             word_box=words[wid], coverage=coverage)
    return result


def source_overlaps(old, corpus):
    """Compare areas only, with a separate optimum for each containment metric."""
    rows = []
    for candidate in old:
        sid = candidate["scan_id"]
        x, y, w, h = candidate["bbox"]
        box = [x, y, x+w, y+h]
        best_coverage = best_iou = (0., "")
        for line in corpus[sid]["lines"]:
            for word in line["words"]:
                i, j, u, v = word["bbox"]
                intersection = overlap(box, (i, j, i+u, j+v))
                if intersection:
                    best_coverage = max(best_coverage, (intersection/(w*h), word["word_id"]))
                    best_iou = max(best_iou, (intersection/(w*h+u*v-intersection), word["word_id"]))
        rows.append(dict(scan=sid, label=candidate["label_id"], role=candidate["object_role"],
                         coverage=best_coverage[0], covering_word=best_coverage[1],
                         iou=best_iou[0], iou_word=best_iou[1]))
    return rows


def duplicate_panel(rows, old):
    same = [r for r in rows if r["iou"] == 1]
    if not same:
        return
    plate = Image.new("RGB", (806, 230*len(same)), "#f9f6ef")
    draw = ImageDraw.Draw(plate)
    for index, row in enumerate(same):
        x, y, w, h = next(l["bbox"] for l in old if l["label_id"] == row["label"])
        im = Image.open(ROOT / ("data/scans/" + row["scan"] + ".jpg"))
        top = index*230
        draw.text((10, top+8), f'{row["label"]} and {row["iou_word"]}   |   x {x}, y {y}, {w} by {h} pixels',
                  font=ImageFont.load_default(size=17), fill="#103e3c")
        plate.paste(im.crop((x-220, y-82, x+566, y+101)), (10, top+36))
        draw.rectangle((228, top+116, 231+w, top+119+h), outline="#006862", width=2)
    plate.save(OUT / "duplicate_windows.png")


def analyze(sid, groups, old, page, folio):
    im = Image.open(ROOT / f"data/scans/{sid}.jpg")
    boxes = [g["body"] for g in groups] + [b for g in groups for b in g["labels"]]
    if any(overlap(a, b) for a, b in itertools.combinations(boxes, 2)):
        raise ValueError(f"Overlapping inputs {sid}")
    if any(b[2] > im.width or b[3] > im.height for b in boxes):
        raise ValueError(f"Out of bounds {sid}")
    targets = balanced(groups)
    strips = [ink(im.crop(b)) for b in targets]
    captions = []
    for i, group in enumerate(groups):
        for j, box in enumerate(group["labels"]):
            query = ink(im.crop(box))
            row = dict(id=f"{sid}.{i+1}.{j+1}", group=i, box=box, scores=[], reflected=[], windows=[])
            h, w = query.shape
            for target, strip in zip(targets, strips):
                score, dx, dy = best_match(strip, query)
                x, y = target[0]+dx, target[1]+dy
                row["scores"].append(score)
                row["windows"].append([x, y, x+w, y+h])
                row["reflected"].append(best_match(strip, query[:, ::-1])[0])
            captions.append(row)
    return dict(targets=targets, captions=captions, old_tags=audit(sid, groups, old, page), folio=folio)


def matrix(page, key):
    return np.array([np.mean([r[key] for r in page["captions"] if r["group"] == i], axis=0)
                     for i in range(len(page["targets"]))])


def permutation_contrasts(m):
    """Average assigned score minus mean of non-assigned scores."""
    n = len(m)
    return [(n * sum(m[i, j] for i, j in enumerate(perm)) - m.sum())/(n*(n-1))
            for perm in itertools.permutations(range(n))]


def joint_tail(contrasts):
    null = np.array([0.])
    for values in contrasts:
        null = (null[:, None]+np.array(values)).ravel()
    obs = sum(a[0] for a in contrasts)
    p = float(np.mean(null >= obs-1e-12))
    return dict(difference=float(obs/len(contrasts)), arrangements=len(null),
                upper_tail=p, adjusted=min(1., p*2))


def summarize(pages):
    loc, direction, originals, mirrored = [], [], [], []
    for p in pages.values():
        forward, reverse = (matrix(p, key) for key in ("scores", "reflected"))
        originals.append(float(forward.mean()))
        mirrored.append(float(reverse.mean()))
        delta = originals[-1]-mirrored[-1]
        direction.append([delta, -delta])
        loc.append(permutation_contrasts(forward))
        p["direction"] = delta
        p["below"] = float(loc[-1][0])
    tags = [a for p in pages.values() for a in p["old_tags"].values()]
    old_counts = Counter(a["status"] for a in tags)
    reused = Counter(a["status"] for a in tags if a["coverage"] >= .8)
    grouped = []
    for folio in sorted({p["folio"] for p in pages.values()}):
        value = sum(p["direction"] for p in pages.values() if p["folio"] == folio)
        grouped.append([value, -value])
    sensitivity = joint_tail(grouped)
    sensitivity["difference"] *= len(grouped)/len(pages)
    return dict(n_labels=sum(len(p["captions"]) for p in pages.values()),
                n_bands=sum(len(p["targets"]) for p in pages.values()),
                n_searches=sum(len(p["captions"])*len(p["targets"]) for p in pages.values()),
                mean_original=float(np.mean(originals)), mean_reflected=float(np.mean(mirrored)),
                old_counts=dict(old_counts), old_word_overlap=dict(reused),
                direction=joint_tail(direction), folio_direction=sensitivity, below=joint_tail(loc))


def examples(pages):
    """Tabulate the top two unreflected matches per scan with exact coordinates."""
    font = ImageFont.load_default(size=16)
    head = ImageFont.load_default(size=22)
    plate = Image.new("RGB", (1040, 1584), "#f9f6ef")
    draw = ImageDraw.Draw(plate)
    draw.text((22, 12), "Two strongest matches per scan", fill="#103e3c", font=head)
    draw.text((22, 46), "Isolated patch", fill="#47392c", font=font)
    draw.text((346, 46), "Best text window", fill="#47392c", font=font)
    draw.text((688, 46), "Location and correlation", fill="#47392c", font=font)
    y = 76
    for sid, page in sorted(pages.items()):
        im = Image.open(ROOT / f"data/scans/{sid}.jpg")
        for c in sorted(page["captions"], key=lambda r: -max(r["scores"]))[:2]:
            i = int(np.argmax(c["scores"]))
            caption, match = c["box"], c["windows"][i]
            for x, box in [(22, caption), (346, match)]:
                patch = im.crop(box)
                plate.paste(patch.resize((patch.width*2, patch.height*2)), (x, y))
            note = "assigned" if c["group"] == i else "other"
            draw.text((688, y), f'{c["id"]}    {c["scores"][i]:.3f}', font=head, fill="#103e3c")
            draw.text((688, y+34), f'Block {i+1}  ({note})', font=font, fill="#47392c")
            draw.text((688, y+61), f'({caption[0]}, {caption[1]})  to  ({match[0]}, {match[1]})',
                      font=font, fill="#47392c")
            y += 125
            draw.line((22, y-8, 1020, y-8), fill="#d3caba")
    plate.save(OUT / "examples.png")


def run():
    old = json.loads((ROOT / "data/v4/labels_v4.json").read_text())["labels"]
    words = json.loads((ROOT / "data/v4/corpus_v4.json").read_text())["pages"]
    folios = {p["scan_id"]: p["folio_num"] for p in json.loads((ROOT / "data/manifest.json").read_text())["scans"]}
    pages = {sid: analyze(sid, groups, old, words[sid], folios[sid]) for sid, groups in regions().items()}
    summary = summarize(pages)
    rows = source_overlaps(old, words)
    duplicate_panel(rows, old)
    summary["coordinate_audit"] = dict(labels=len(rows), covered_80=sum(r["coverage"] >= .8 for r in rows),
                                       iou_70=sum(r["iou"] >= .7 for r in rows),
                                       identical=sum(r["iou"] == 1 for r in rows))
    with (OUT / "coordinate_audit.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return dict(summary=summary, pages=pages)


if __name__ == "__main__":
    result = run()
    (OUT / "results.json").write_text(json.dumps(result, indent=2)+"\n")
    examples(result["pages"])
    print(result["summary"])
    for s, p in result["pages"].items():
        print(s, len(p["captions"]), p["direction"], p["below"])
