"""Isolated ink shapes compared with S115, without transcription or text boxes."""
import os
for key in ("OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key] = "1"

import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

if __package__:
    from .ring_order_v9 import SOURCE, N, centers, unwrap
else:
    from ring_order_v9 import SOURCE, N, centers, unwrap

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/v10/isolated"
SCAN = ROOT / "data/scans"
CONN = np.ones((3, 3), dtype=np.uint8)
SIDE = 36
ANGLES = (-9, 0, 9)
HALOS = (3, 6)


def reference_windows():
    """Return unwrapped source rectangles with midpoint boundaries and hand-set vertical limits."""
    with Image.open(SOURCE) as im:
        gray = np.asarray(im.convert("L"), dtype=np.float32)
    band = unwrap(gray)
    points = centers()
    offset = (np.diff(points, append=points[0]+N).argmax()+1) % len(points)
    if len(points) != 68:
        raise ValueError("Expected four runs of seventeen marked groups")
    x = np.roll(points, -offset)
    edges = (x - np.ceil((x-np.roll(x, 1)) % N / 2).astype(int)) % N
    slices, origins = [], []
    for k, (a, b) in enumerate(zip(edges, np.roll(edges, -1))):
        # Column 14 reaches beyond the normal upper rule in the source.
        lo = 5 if k % 17 == 13 else 22
        hi = 71
        tile = band[lo:hi, (np.arange((b-a) % N)+a) % N]
        slices.append(tile)
        origins.append((int(a), lo))
    return slices, origins, band


def reference_mask(tile):
    contrast = ndimage.uniform_filter(tile, size=21) - tile
    raw = contrast > 13
    lab, _ = ndimage.label(raw, CONN)
    areas = np.bincount(lab.ravel())
    areas[0] = 0
    kept = areas >= max(10, .14*areas.max())
    for j, (y, x) in enumerate(ndimage.find_objects(lab), 1):
        if (x.stop <= 4 or x.start >= tile.shape[1]-4
            or y.stop <= 3 or y.start >= tile.shape[0]-3) and areas[j] < .4*areas.max():
            kept[j] = False
    return kept[lab]


def tight(mask):
    y, x = np.nonzero(mask)
    if not len(x):
        raise ValueError("Empty shape")
    return mask[y.min():y.max()+1, x.min():x.max()+1]


def descriptor(mask):
    """Preserve aspect ratio, center by bounding box, blur and normalize."""
    h, w = mask.shape
    pad = max(2, int(np.ceil(max(w, h)*0.12)))
    side = max(w, h) + pad*2
    plane = np.zeros((side, side), np.uint8)
    x, y = (side-w)//2, (side-h)//2
    plane[y:y+h, x:x+w] = mask*255
    img = Image.fromarray(plane).resize((SIDE, SIDE), Image.Resampling.BILINEAR)
    feat = ndimage.gaussian_filter(np.asarray(img, np.float32), 1.25)
    feat -= .72*ndimage.gaussian_filter(feat, 4.)
    return feat.ravel() / np.linalg.norm(feat)


def templates():
    tiles, _, _ = reference_windows()
    masks = [tight(reference_mask(t)) for t in tiles]
    def versions(m):
        expanded = np.pad(m, 12).astype(np.float32)
        return [descriptor(tight(ndimage.rotate(expanded, a, reshape=False, order=1) >= .45))
                for a in ANGLES]
    sources = np.array([versions(m) for m in masks]).reshape(4, 17, len(ANGLES), -1)
    return tiles, masks, sources


def similarities(features, sizes, sources, source_sizes):
    """Average the best allowed angle of each exemplar with an absolute size penalty."""
    matrix = features @ sources.reshape(-1, SIDE**2).T
    angular = matrix.reshape(len(features), *sources.shape[:3]).max(axis=-1)
    r = np.log(sizes[:, None, None, :] / source_sizes)
    return (angular * np.exp(-.5*np.square(r).sum(axis=-1))).mean(axis=1)


def calibrate(sources, source_sizes):
    """Hide one whole run and let the other three determine its column."""
    output = []
    for run in range(4):
        sim = similarities(sources[run, :, 1], source_sizes[run],
                           np.delete(sources, run, axis=0), np.delete(source_sizes, run, axis=0))
        for i, row in enumerate(sim):
            output.append(dict(run=run+1, column=i+1, score=float(row[i]),
                               rank=int(np.sum(row >= row[i])), predicted=int(row.argmax()+1),
                               best_other=float(np.delete(row, i).max())))
    return output


def components(gray):
    """Threshold the full scan. Keep only components surrounded by a clear rectangle."""
    contrast = ndimage.uniform_filter(gray, 31) - gray
    lab, _ = ndimage.label(contrast > 20, CONN)
    counts = np.bincount(lab.ravel())
    for i, (ys, xs) in enumerate(ndimage.find_objects(lab), 1):
        h, w = ys.stop-ys.start, xs.stop-xs.start
        if not (5 <= w <= 65 and 6 <= h <= 60 and counts[i] >= 22):
            continue
        if counts[i] > .83*w*h:
            continue
        halo = 0
        for pad in HALOS:
            if (min(xs.start, ys.start) < pad or ys.stop+pad > lab.shape[0]
                    or xs.stop+pad > lab.shape[1]):
                break
            box = lab[ys.start-pad:ys.stop+pad, xs.start-pad:xs.stop+pad]
            if np.count_nonzero(box) != counts[i]:
                break
            halo = pad
        if halo:
            yield (xs.start, ys.start, w, h, halo), (lab[ys, xs] == i)


def overlap(a, b):
    """Bounding box intersection over union in x, y, width, height format."""
    x, y, w, h = a
    u, v, p, q = b
    intersection = max(0, min(x+w, u+p)-max(x, u))*max(0, min(y+h, v+q)-max(y, v))
    return intersection / (w*h+p*q-intersection)


def positive_control(sources, source_sizes):
    """Test whether isolated-component extraction can recover unwrapped source shapes."""
    tiles, origins, band = reference_windows()
    # Additional pixels stop the circular seam acting like a crop boundary.
    detected = list(components(np.pad(band, ((0, 0), (100, 100)), mode="wrap")))
    output = []
    for k, (tile, (x0, y0)) in enumerate(zip(tiles, origins)):
        ys, xs = np.nonzero(reference_mask(tile))
        ref = [x0+100+int(xs.min()), y0+int(ys.min()), int(np.ptp(xs)+1), int(np.ptp(ys)+1)]
        iou, j = max((overlap(ref, box[:4]), j) for j, (box, _) in enumerate(detected))
        box, mask = detected[j]
        run, col = divmod(k, 17)
        row = dict(run=run+1, column=col+1, iou=round(iou, 4), halo=0)
        if iou >= .5:
            scores = similarities(np.array([descriptor(mask)]), np.array([box[2:4]]),
                                  np.delete(sources, run, axis=0), np.delete(source_sizes, run, axis=0))[0]
            row.update(halo=box[-1], rank=int(np.count_nonzero(scores >= scores[col])))
        output.append(row)
    return output


def page_best(path, sources, source_sizes):
    with Image.open(path) as im:
        gray = np.asarray(im.convert("L"), np.float32)
    boxes, rows = [], []
    for box, mask in components(gray):
        boxes.append(box)
        rows.append(descriptor(mask))
    if rows:
        scores = similarities(np.stack(rows), np.asarray(boxes)[:, 2:4], sources, source_sizes)
    page = {}
    for pad in HALOS:
        idx = np.array([j for j, box in enumerate(boxes) if box[-1] >= pad], dtype=int)
        winners = []
        if len(idx):
            for col, j in enumerate(idx[scores[idx].argmax(axis=0)]):
                s = scores[j]
                winners.append(dict(scan=path.stem, box=list(map(int, boxes[j][:4])),
                                    score=round(float(s[col]), 6),
                                    rank=int(np.count_nonzero(s >= s[col])),
                                    next_margin=round(float(s[col]-np.delete(s, col).max()), 6)))
        page[pad] = dict(count=len(idx), best=winners)
    return page


# Coordinates selected after reviewing the page containing the top column 7 hit.
MARGIN = [(132,255),(138,318),(135,384),(129,470),(129,556),
          (133,646),(140,752),(141,832),(143,962)]


def local_mask(tile, threshold):
    """Keep the largest centrally weighted component within a manually located window."""
    ink = ndimage.uniform_filter(tile, 21) - tile > threshold
    lab, _ = ndimage.label(ink, CONN)
    weights = np.bincount(lab.ravel()).astype(float)
    weights[0] = 0
    for i, (y, x) in enumerate(ndimage.find_objects(lab), 1):
        sq = (y.start+y.stop-tile.shape[0])**2+(x.start+x.stop-tile.shape[1])**2
        weights[i] *= np.exp(-.5*sq/400)
    if weights.max() == 0:
        raise ValueError("No connected component")
    return tight(lab == weights.argmax())


def sequence_check(scores, trials=9999, omit=None):
    """Exploratory check of every starting column and both directions."""
    k, n = scores.shape
    paths = (np.arange(n)[None, :, None]+np.array([1,-1])[:, None, None]*np.arange(k)) % n
    paths = paths.reshape(-1, k)
    cols = np.arange(k)
    if omit is not None:
        cols = cols[cols != omit]
        paths = paths[:, cols]
    real = scores[cols, paths].mean(axis=-1)
    rng = np.random.default_rng(138115)
    null = np.empty(trials)
    for first in range(0, trials, 512):
        order = rng.random((min(trials-first, 512), n)).argsort(axis=1)
        null[first:first+512] = scores[cols, order[:, paths]].mean(axis=-1).max(axis=-1)
    return dict(trials=trials, max_mean=float(real.max()), best_path=(paths[real.argmax()]+1).tolist(),
                null_median=float(np.median(null)), upper_p=float((1+np.sum(null >= real.max()))/(1+trials)))


def s138_report(sources, source_sizes):
    with Image.open(SCAN / "S138.jpg") as im:
        gray = np.asarray(im.convert("L"), np.float32)
    patches = [gray[y-25:y+25, x-20:x+20] for x,y in MARGIN]
    tests = {}
    for cutoff in (13,20,26):
        masks = [local_mask(t, cutoff) for t in patches]
        sizes = np.array([m.shape[::-1] for m in masks])
        sim = similarities(np.array([descriptor(m) for m in masks]), sizes, sources, source_sizes)
        tests[str(cutoff)] = dict(scores=sim.tolist(), winners=(sim.argmax(axis=1)+1).tolist(),
                                  order=sequence_check(sim), omit_discovery_hit=sequence_check(sim, omit=6))
    return dict(points=MARGIN, variants=tests)


def font(size):
    path = Path("/System/Library/Fonts/Menlo.ttc")
    if path.exists():
        return ImageFont.truetype(str(path), size)
    return ImageFont.load_default(size=size)


INK = "#213936"
RED = "#8c3423"
TEAL = "#135650"
PAPER = "#f7f4eb"


def paste_reference(sheet, tile, x, y):
    """Show the unthresholded reference in natural proportions."""
    im = Image.fromarray(np.clip(tile, 0, 255).astype(np.uint8)).convert("RGB")
    im.thumbnail((64, 68))
    sheet.paste(im, (x+(64-im.width)//2, y+(68-im.height)//2))


def contact_sheet(report):
    tiles = reference_windows()[0]
    sheet = Image.new("RGB", (1210, 1660), PAPER)
    d = ImageDraw.Draw(sheet)
    d.text((22,14), "Isolated ink groups across 212 scans", font=font(25), fill=INK)
    d.text((22,54), "S115 references at left. Search hits show the scan, top-left pixel (x,y) and similarity score.", font=font(15), fill=INK)
    d.text((22,91), "ID   Four ring examples", font=font(16), fill=TEAL)
    d.text((361,91), "3 px clear border   /   top two scans", font=font(15), fill=TEAL)
    d.text((785,91), "6 px clear border   /   top two scans", font=font(15), fill=TEAL)
    for i, p in enumerate(report["profiles"]):
        y = 118+i*90
        d.line((16,y,1194,y), fill="#c7c3b9")
        d.text((22,y+31), f"{i+1:02}", font=font(18), fill=INK)
        for j in range(4):
            paste_reference(sheet, tiles[17*j+i], 64+j*69, y+11)
        for pos, halo in enumerate(("3", "6")):
            for k, item in enumerate(p["hits"][halo]["best"][:2]):
                x = 360+424*pos+205*k
                a,b,w,h = item["box"]
                cx,cy = a+w//2,b+h//2
                with Image.open(SCAN / (item['scan']+".jpg")) as im:
                    sheet.paste(im.crop((cx-99,cy-33,cx+99,cy+33)), (x,y+3))
                left,top=x+99-w//2,y+3+33-h//2
                d.rectangle((left-2,top-2,left+w+1,top+h+1), outline=TEAL)
                label = f'{item["scan"]} ({a},{b}) {item["score"]:.3f}'
                d.text((x,y+71), label, font=font(12), fill=INK)
    sheet.save(OUT / "contact.png")


def margin_sheet(report):
    tiles = reference_windows()[0]
    tests = report["S138"]["variants"]
    scores = np.array(tests["20"]["scores"])
    sheet = Image.new("RGB", (912, 1004), PAPER)
    d = ImageDraw.Draw(sheet)
    d.text((22,14), "S138   /   nine left-margin marks", font=font(23), fill=INK)
    d.text((22,52), "Post-search inspection. A nearest match is listed even for ambiguous or poor fits.", font=font(14), fill=INK)
    d.text((22,87), "S138 detail at each mark", font=font(14), fill=TEAL)
    d.text((282,87), "Center (x,y)", font=font(14), fill=TEAL)
    d.text((423,87), "S115 column and four examples", font=font(14), fill=TEAL)
    d.text((786,87), "Next best", font=font(14), fill=TEAL)
    with Image.open(SCAN/"S138.jpg") as im:
        for i, ((x,y), row) in enumerate(zip(MARGIN,scores)):
            top=112+i*94
            j,k=np.argsort(-row)[:2]
            sheet.paste(im.crop((76,y-43,310,y+43)), (22,top+4))
            d.line((269,top,895,top),fill="#c7c3b9")
            d.rectangle((x-76+22-20,top+22,x-76+22+19,top+71),outline=TEAL)
            d.text((282,top+33),f"{x}, {y}",font=font(16),fill=INK)
            for a,col in [(432,j),(793,k)]:
                d.text((a,top+17),f"#{col+1:02}",font=font(18),fill=RED if col == j else INK)
                d.text((a,top+48),f"{row[col]:.3f}",font=font(14),fill=INK)
            for n in range(4):
                paste_reference(sheet,tiles[17*n+j],492+68*n,top+11)
        d.text((22,975), "Green boxes are manual inspection windows. Ranking uses the center-weighted component at cutoff 20.",font=font(13),fill=TEAL)
    sheet.save(OUT / "S138.png")


def run():
    _, masks, sources = templates()
    source_sizes = np.array([m.shape[::-1] for m in masks]).reshape(4, 17, 2)
    control = calibrate(sources, source_sizes)
    extraction = positive_control(sources, source_sizes)
    print("Control", sum(r["rank"] == 1 for r in control), "of 68", flush=True)
    profiles = []
    for i in range(17):
        col = [r for r in control if r["column"] == i+1]
        profiles.append(dict(column=i+1,
                             exact=sum(r["rank"] == 1 for r in col),
                             source_median=round(float(np.median([r["score"] for r in col])), 6),
                             sizes=[[m.shape[1], m.shape[0]] for m in masks[i::17]]))
    by_scan = {}
    pool = defaultdict(lambda: defaultdict(list))
    for path in sorted(SCAN.glob("S[0-9][0-9][0-9].jpg")):
        if path.stem == "S115":
            continue
        hits = page_best(path, sources, source_sizes)
        by_scan[path.stem] = {}
        for pad, result in hits.items():
            by_scan[path.stem][str(pad)] = result["count"]
            for i, item in enumerate(result["best"]):
                pool[pad][i].append(item)
        if len(by_scan) % 25 == 0:
            print(len(by_scan), "scans", flush=True)
    for i, p in enumerate(profiles):
        p["hits"] = {}
        for pad in HALOS:
            ordered = sorted(pool[pad][i], key=lambda a: -a["score"])
            p["hits"][str(pad)] = dict(best=ordered[:10],
                                       scans_at_source_median=sum(a["score"] >= p["source_median"] for a in ordered))
    report = dict(S138=s138_report(sources, source_sizes), scans=by_scan, calibration=control, source_detection=extraction, profiles=profiles,
                  counts={str(p):sum(c[str(p)] for c in by_scan.values()) for p in HALOS})
    return report


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    report = run()
    (OUT / "results.json").write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
    contact_sheet(report)
    margin_sheet(report)
    print(report["counts"])
