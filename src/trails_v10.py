"""Search the scan inventory for nearby ink shapes resembling the four S115 runs."""
import json
import csv
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from PIL import Image

if __package__:
    from . import ring_order_v9 as ring
else:
    import ring_order_v9 as ring

ROOT = ring.ROOT
OUT = ROOT / "data/v10/trails"
N = 17
SEED = 115101
LENGTHS = (2, 3, 4, 5, 6, 17)


def read(sid):
    with Image.open(ROOT / f"data/scans/{sid}.jpg") as im:
        return np.asarray(im.convert('L'), dtype=np.float32)


def contrast(gray):
    return ndi.uniform_filter(gray, size=25, mode='reflect') - gray


def describe(tiles):
    """Preserve aspect ratio and fit the longer side to 20 of 26 samples."""
    out = np.empty((len(tiles), 26, 26), np.float32)
    grid = np.arange(26, dtype='f') - 12.5
    for i, tile in enumerate(tiles):
        h, w = tile.shape
        d = grid * (max(w, h) / 20.)
        # Sample soft ink with zero padding outside the bounding box.
        y = d + (h - 1) / 2
        x = d + (w - 1) / 2
        coords = np.array(np.broadcast_arrays(y[:, None], x[None, :]))
        out[i] = ndi.map_coordinates(tile, coords, order=1, mode='grid-constant')
    out = ndi.gaussian_filter(out, (0, 1.15, 1.15)).reshape(len(tiles), 676)
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-8)


def reference():
    band = ring.unwrap(read("S115"))
    points = ring.centers()
    gaps = np.diff(points, append=points[0] + ring.N)
    offset = (gaps.argmax() + 1) % len(points)
    z = contrast(band)[26:69]
    z = z - np.maximum(0, ndi.grey_opening(z, size=(1, 21)))
    tiles, boxes = [], []
    for i in (np.arange(68) + offset) % 68:
        x = points[i] - gaps[i-1]//2 + 1
        stop = points[i] + (gaps[i]+1)//2 - 1
        cut = z[:, np.arange(x, stop) % ring.N]
        # Keep disconnected pieces of a marked reference, remove tiny specks.
        labels, _ = ndi.label(cut > 14, structure=np.ones((3, 3)))
        size = np.bincount(labels.ravel())
        # Reject isolated scraps on the sides of the window.
        core = np.unique(labels[:, np.abs(np.arange(x, stop)-points[i]) <= 15])
        keep = (size[labels] >= 6) & (labels > 0) & np.isin(labels, core)
        yy, xx = np.where(keep)
        a, b, w, h = xx.min(), yy.min(), np.ptp(xx)+1, np.ptp(yy)+1
        tile = np.clip((cut-10)/50, 0, 1) * keep
        tiles.append(tile[b:b+h, a:a+w])
        boxes.append([int(t) for t in (x+a, 26+b, w, h)])
    return describe(tiles).reshape(4, N, -1), boxes


def scores(feat, refs):
    means = refs.mean(0)
    return feat @ (means/np.linalg.norm(means, axis=1, keepdims=True)).T


def calibrate(refs):
    sim = np.concatenate([scores(refs[i], np.delete(refs, i, axis=0)) for i in range(4)])
    true = np.tile(np.arange(N), 4)
    hits = sim.argmax(1) == true
    good = sim[np.arange(len(true)), true][hits]
    cutoff = float(np.quantile(good, .25))
    margin = .04
    return dict(cutoff=cutoff, margin=margin, correct=int(hits.sum()),
                retained_correct=int((classify(sim, cutoff, margin) == true).sum()),
                retained=int((classify(sim, cutoff, margin) >= 0).sum()),
                per_column=hits.reshape(4,N).sum(0).tolist())


def classify(sim, cutoff, margin):
    best = sim.argmax(1)
    runner, top = np.partition(sim, -2, axis=1)[:, -2:].T
    return np.where((top >= cutoff) & (top-runner >= margin), best, -1)


def components(gray, source=False, threshold=22):
    z = contrast(gray)
    binary = z > threshold
    if source:
        y, x = np.ogrid[:gray.shape[0], :gray.shape[1]]
        binary[np.abs(np.sqrt((x-ring.CX)**2+(y-ring.CY)**2)-ring.R) <= 60] = False
    labels, _ = ndi.label(binary, structure=np.ones((3,3)))
    areas = np.bincount(labels.ravel())
    boxes, tiles = [], []
    for k, region in enumerate(ndi.find_objects(labels), 1):
        if not (19 <= areas[k] <= 850):
            continue
        y, x = region
        w, h = x.stop-x.start, y.stop-y.start
        if not (5 <= w <= 65 and 6 <= h <= 65 and .22 <= w/h <= 3.2):
            continue
        if not (.07 <= areas[k]/(w*h) <= .78):
            continue
        tile = np.clip((z[region]-10)/50, 0, 1) * (labels[region] == k)
        boxes.append((x.start, y.start, w, h))
        tiles.append(tile)
    return np.array(boxes, dtype=int).reshape(-1, 4), describe(tiles)


def chains(boxes):
    """Greedy one-to-one horizontal links between plausible adjacent components."""
    x, y, w, h = boxes.T
    cx, cy = x+.5*w, y+.68*h
    i, j = cKDTree(np.c_[cx, cy]).query_pairs(74, output_type='ndarray').T
    a, b = np.where(cx[i] < cx[j], i, j), np.where(cx[i] < cx[j], j, i)
    gap = x[b] - x[a] - w[a]
    delta = abs(cy[a] - cy[b])
    allow = (gap >= -3) & (gap <= 34) & (delta <= np.minimum(14, 5+.36*np.maximum(h[a], h[b])))
    cost = np.maximum(gap, 0) + 1.85*delta + .15*abs(h[a]-h[b])
    valid = np.flatnonzero(allow)
    after, before = {}, set()
    for k in valid[np.argsort(cost[valid], kind="stable")]:
        if a[k] not in after and b[k] not in before:
            after[a[k]] = b[k]
            before.add(b[k])
    trails = []
    for i in range(len(boxes)):
        if i not in before:
            trail = [i]
            while i in after:
                i = after[i]
                trail.append(i)
            trails.append(trail)
    return trails


def inventory():
    manifest = json.loads((ROOT / 'data/manifest.json').read_text())['scans']
    ids = [s['scan_id'] for s in manifest]
    if sorted(ids) != sorted(f.stem for f in (ROOT/'data/scans').glob('*.jpg')):
        raise ValueError('Scans disagree with the inventory')
    return manifest


def extract():
    refs, refboxes = reference()
    cal = calibrate(refs)
    details, matches = [], []
    tid = 0
    for m in inventory():
        sid = m['scan_id']
        gray = read(sid)
        assert gray.shape == (m['height'],m['width'])
        boxes, feat = components(gray, sid == 'S115')
        trails = chains(boxes)
        order = np.asarray([k for t in trails for k in t], dtype=int)
        lengths = np.array([len(t) for t in trails], int)
        ids = np.repeat(np.arange(len(trails))+tid, lengths)
        tid += len(trails)
        details.append(np.c_[np.full(len(order), int(sid[1:])), ids, boxes[order]])
        matches.append(scores(feat[order], refs))
        if int(sid[1:]) % 20 == 0:
            print(sid, 'regions', sum(map(len, details)), flush=True)
    return np.vstack(details), np.vstack(matches), cal, refboxes


def windows(ids, k):
    """Starts of k adjacent observations in concatenated nonrepeating trails."""
    return np.flatnonzero(ids[:len(ids)-k+1] == ids[k-1:]) if len(ids) >= k else np.array([], int)


def cycles(perms, k):
    cols = np.arange(N)[:, None]
    steps = np.arange(k)[None, :]
    return perms[:, np.concatenate([(cols + s*steps) % N for s in (1, -1)])]


def partition(ids):
    cuts = np.flatnonzero(np.r_[True, ids[1:] != ids[:-1], True])
    return cuts[:-1], np.diff(cuts)


def pattern_counts(ids, labels, k):
    """For distinct columns, E[count] per trail = product(counts) / (n)_(k-1)."""
    patterns = cycles(np.arange(N)[None, :], k)[0]
    starts, sizes = partition(ids)
    counts = np.add.reduceat((labels[:,None] == np.arange(N)).astype(int), starts, axis=0)
    first = windows(ids, k)
    w = labels[first[:,None] + np.arange(k)]
    den = np.prod(sizes[:,None] - np.arange(k-1), axis=1)
    results = []
    for p in patterns:
        hits = first[(w == p).all(axis=1)]
        possible = (counts[:,p] > 0).all(1)
        null = float((counts[possible][:,p].prod(1) / den[possible]).sum())
        z = (len(hits)-null)/np.sqrt(1+null)
        results.append(dict(columns=(p+1).tolist(), count=len(hits), expected=null,
                            selection_score=float(z), eligible_trails=int(possible.sum())))
    return sorted(results, key=lambda r:-r['selection_score'])


def test_pattern(ids, labels, selected, trials=9999):
    """Shuffle only trails containing every requested label. Other trails always score zero."""
    p = np.array(selected['columns'])-1
    starts, sizes = partition(ids)
    contains = np.logical_or.reduceat(labels[:,None] == p, starts, axis=0).all(1)
    starts, sizes = starts[contains], sizes[contains]
    rng = np.random.default_rng(SEED + len(p))
    null = np.zeros(trials, int)
    for n in np.unique(sizes):
        x = labels[starts[sizes==n,None] + np.arange(n)]
        for j in range(0,trials,100):
            m = min(100, trials-j)
            idx = rng.random((m,*x.shape)).argsort(axis=2)
            shuffled = np.take_along_axis(x[None], idx, axis=2)
            check = np.lib.stride_tricks.sliding_window_view(shuffled, len(p), axis=2)
            null[j:j+m] += (check == p).all(3).sum((1,2))
    upper = (1+int((null >= selected['count']).sum())) / (1+trials)
    return dict(**selected, trials=trials, median=float(np.median(null)), upper_p=upper,
                adjusted_p=min(1.,2*upper), null_mean=float(null.mean()))


def recurrence(d, label):
    page = d[:,0]
    dev = (page>=4) & (page<184) & (page!=115)
    test = (page>=184) & (page<=206)
    chosen = [pattern_counts(d[dev,1],label[dev],k) for k in (2,3)]
    result = []
    for group in chosen:
        p = group[0]['columns']
        target = next(r for r in pattern_counts(d[test,1],label[test],len(p)) if r['columns']==p)
        result.append(dict(discovery=group, check=test_pattern(d[test,1],label[test],target)))
    return result


def max_search(sim, starts, patterns, chunk=1024):
    """Maximum mean fit per pattern. Prune with the mean of individual maxima."""
    k = patterns.shape[-1]
    terms, inverse = np.unique(patterns.reshape(-1,k), axis=0, return_inverse=True)
    probes = np.eye(N, dtype='f')[terms].reshape(len(terms),-1)
    upper = np.lib.stride_tricks.sliding_window_view(sim.max(1),k)[starts].mean(1)
    order = np.argsort(-upper)
    best = np.full(len(terms), -np.inf, 'f')
    for i in range(0,len(order),chunk):
        if upper[order[i]]+1e-5 < best.min():
            break
        batch = starts[order[i:i+chunk]]
        raw = sim[batch[:,None]+np.arange(k)].reshape(len(batch), -1)
        best = np.maximum(best, (raw @ probes.T).max(0)/k)
    return best[inverse].reshape(patterns.shape[:-1])


def global_search(d, sim, eligible, trials=499):
    rng = np.random.default_rng(SEED)
    perms = np.vstack((np.arange(N),rng.random((trials,N)).argsort(1)))
    results = []
    for k in LENGTHS:
        starts = windows(d[:,1], k)
        starts = starts[eligible[starts]]
        patterns = cycles(perms,k)
        maxima = max_search(sim, starts, patterns).max(1)
        # Count near ties conservatively across BLAS implementations.
        upper = (1+int((maxima[1:] >= maxima[0]-1e-6).sum())) / (1+trials)
        row = dict(length=k, windows=len(starts), best=float(maxima[0]), trials=trials,
                   median=float(np.median(maxima[1:])), q95=float(np.quantile(maxima[1:],.95)),
                   upper_p=upper, adjusted_p=min(1.,len(LENGTHS)*upper))
        print(row, flush=True)
        results.append(row)
    return results


def rival_orders(d, sim, eligible, k, threshold):
    """Enumerate every ordered tuple of distinct columns that can meet a score."""
    starts = windows(d[:,1], k)
    starts = starts[eligible[starts]]
    upper = np.lib.stride_tricks.sliding_window_view(sim.max(1),k)[starts].mean(1)
    rivals = set()
    for s in starts[upper >= threshold-1e-6]:
        a = sim[s:s+k].astype(float)
        bound = np.r_[np.cumsum(a.max(1)[::-1])[::-1], 0.]
        def visit(order, total):
            i = len(order)
            if total + bound[i] < (threshold-1e-6)*k:
                return
            if i == k:
                rivals.add(tuple(x+1 for x in order))
                return
            for j in range(N):
                if j not in order:
                    visit(order+[j], total + a[i,j])
        visit([],0.)
    return sorted(rivals)


def find_matches(d, sim, labels, eligible, k):
    """Top candidates per consecutive query, plus all fully retained matches."""
    starts = windows(d[:,1], k)
    starts = starts[eligible[starts]]
    groups = []
    for p in cycles(np.arange(N)[None], k)[0][:N if k==1 else 2*N]:
        values = sum(sim[starts+i,j] for i,j in enumerate(p))/k
        passed = np.ones(len(starts),bool)
        for i,j in enumerate(p):
            passed &= labels[starts+i] == j
        exact = starts[passed]
        top = []
        seen = set()
        for ix in np.argsort(-values):
            s = int(starts[ix])
            sid = int(d[s,0])
            if sid in seen:
                continue
            seen.add(sid)
            top.append(s)
            if len(top)==6:
                break
        groups.append((p, exact, top))
    return groups


def match_record(d, sim, labels, s, p):
    idx = s + np.arange(len(p))
    return dict(page=int(d[s,0]), boxes=d[idx,2:].tolist(), scores=sim[idx,p].round(5).astype(float).round(5).tolist(),
                labels=(labels[idx]+1).tolist(), mean=round(float(sim[idx,p].mean()),6))


def crosscheck(d, selections):
    """Independent orientation representation on chosen examples. No new search."""
    if __package__:
        from . import reference_audit_v10 as aud
    else:
        import reference_audit_v10 as aud
    source = read('S115').astype(float)
    templates = aud.bounded_tiles(aud.band_ink(source, aud.R, 13), aud.reference())
    refs = np.array([aud.directions(t) for t in templates]).reshape(4,N,-1).mean(0)
    out = {}
    for sid in np.unique(d[selections,0]):
        gray = read(f'S{sid:03}').astype(float)
        ink = np.maximum(ndi.uniform_filter(gray,size=(27,37))-gray,0)
        ink -= ndi.grey_opening(ink,size=(1,21))
        ink = np.clip((ink-13)/42,0,1)
        for i in selections[d[selections,0]==sid]:
            x,y,w,h = d[i,2:]
            crop = np.pad(ink[y:y+h,x:x+w],2)
            try:
                out[i] = refs @ aud.directions(crop)
            except ValueError:
                out[i] = np.zeros(N)
    return out


def sensitivity(d, sim, labels, examples):
    """Change the target threshold and rediscover the local trails from scratch."""
    rows = []
    refs = reference()[0]
    cal = calibrate(refs)
    selected = np.unique(np.concatenate([s+np.arange(len(p)) for s,p in examples]))
    other = crosscheck(d, selected)
    for s,p in examples:
        orig = match_record(d,sim,labels,s,p)
        idx = s+np.arange(len(p))
        orient = np.stack([other[i] for i in idx])
        orig['columns'] = (p+1).tolist()
        orig['gradient_best'] = np.where(orient.max(1)>0,orient.argmax(1)+1,0).tolist()
        orig['gradient_ranks'] = (orient >= orient[np.arange(len(p)),p,None]).sum(1).tolist()
        orig['thresholds'] = {}
        for cutoff in (18, 26, 30):
            boxes, f = components(read(f"S{orig['page']:03}"), threshold=cutoff)
            a = scores(f,refs)
            pred = classify(a,cal['cutoff'],cal['margin'])
            center = boxes[:,:2]+boxes[:,2:]*.5
            target = d[idx,2:4]+d[idx,4:]*.5
            winners = []
            for trail in chains(boxes):
                for j in range(len(trail)+1-len(p)):
                    pos = np.array(trail[j:j+len(p)])
                    dist = np.linalg.norm(center[pos]-target,axis=1)
                    if dist.max() <= 6:
                        winners.append((float(dist.sum()),pos))
            result = None
            if winners:
                _, pos = min(winners,key=lambda a:a[0])
                result = dict(labels=(pred[pos]+1).tolist(), mean=float(a[pos,p].mean()))
            orig['thresholds'][cutoff] = result
        rows.append(orig)
    return rows


def exact_probability(orders, n=N):
    """Union over ordered words and reversals in a uniformly random n-cycle."""
    from itertools import combinations
    from math import factorial
    words = sorted({tuple(p[::s]) for p in orders for s in (1,-1)})
    if len(words)>16:
        raise ValueError('Use only for small collections of competitive patterns')
    count = 0
    for q in range(1,len(words)+1):
        for subset in combinations(words,q):
            arcs = {e for word in subset for e in zip(word,word[1:])}
            nxt = dict(arcs)
            if len(nxt)!=len(arcs) or len(set(nxt.values()))!=len(arcs):
                continue
            # Every open path contracts to one object in the cycle. A shorter
            # closed cycle can never be part of the full permutation.
            left = set(nxt)
            for v in set(nxt) - set(nxt.values()):
                while v in left:
                    left.remove(v)
                    v = nxt[v]
            if left:
                if len(left)!=n:
                    continue
                v = next(iter(left))
                while v in left:
                    left.remove(v)
                    v = nxt[v]
                if left:
                    continue
                ways = 1
            else:
                ways = factorial(n-len(arcs)-1)
            count += (1 if q%2 else -1)*ways
    return count/factorial(n-1)


def export(d, sim, cal, refboxes, maxima=None):
    manifest = inventory()
    pages = d[:,0]
    content = [m['pdf_page'] for m in manifest if m['is_content']]
    eligible = np.isin(pages, content) & (pages!=115)
    labels = classify(sim, cal['cutoff'], cal['margin'])
    representatives = []
    payload = {}
    totals = {}
    specific = {}
    checks = recurrence(d,labels)
    gaps = d[1:,2]-d[:-1,2]-d[:-1,4]
    for k in (1,*LENGTHS):
        counts = []
        for p, exact, top in find_matches(d,sim,labels,eligible,k):
            key = ' '.join(str(c+1) for c in p)
            hits = [match_record(d,sim,labels,i,p) for i in top]
            payload[key] = hits
            info = dict(count=len(exact), scans=len(np.unique(pages[exact])), best=hits[0])
            if k>1 and len(exact):
                g = gaps[exact[:,None]+np.arange(k-1)]
                info['gap_median'] = np.median(g,axis=0).tolist()
                if k==3:
                    info['first_gap_larger'] = int((g[:,0]>g[:,1]).sum())
            if k==4:
                representatives.extend((s,p) for s in exact)
            counts.append(len(exact))
            specific[key] = info
        totals[k] = sum(counts)
    if maxima is None:
        maxima = global_search(d,sim,eligible)
    for row in maxima:
        if row['length']<=4:
            rivals = rival_orders(d,sim,eligible,row['length'],row['best'])
            row['rivals'] = rivals
            row['exact_p'] = exact_probability(rivals)
            row['exact_adjusted'] = min(1.,len(LENGTHS)*row['exact_p'])
    alts = sensitivity(d,sim,labels,representatives)
    summary = dict(calibration=cal, reference_boxes=refboxes, scans=len(manifest),
                   content_scans=len(content), regions=len(d), searched=int(eligible.sum()),
                   trails=len(np.unique(d[eligible,1])), totals=totals, checks=checks,
                   maxima=maxima, sensitivity=alts, query=specific)
    (OUT/'results.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
    def pack(x):
        return json.dumps(x,separators=(',',':'),allow_nan=False)
    metadata = {}
    with (OUT/'coverage.csv').open('w',newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['scan','folio','in_main_test','regions','trails','retained']+
                        [f'col_{j+1}' for j in range(N)])
        for m in manifest:
            page = m['pdf_page']
            at = pages==page
            metadata[page] = m['folio']
            writer.writerow([m['scan_id'],m['folio'],int(page in content and page!=115),
                             at.sum(),len(np.unique(d[at,1])),int((labels[at]>=0).sum()),
                             *np.bincount(labels[at]+1,minlength=N+1)[1:]])
    retained = []
    with (OUT/'regions.csv').open('w',newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['index','scan','trail','x','y','width','height','column','cosine','margin','in_main_test'])
        for i in np.flatnonzero(labels>=0):
            page, tid, x, y, w, h = d[i].tolist()
            score = sim[i,labels[i]]
            writer.writerow([i,f'S{page:03}',tid,x,y,w,h,labels[i]+1,f'{score:.6f}',
                             f'{score-np.partition(sim[i],-2)[-2]:.6f}',int(eligible[i])])
            if eligible[i]:
                retained.append([int(i),page,tid,x,y,w,h,int(labels[i]+1),round(float(score)*100000)])
    # Index gaps represent omitted regions, including weak matches. Never bridge them.
    viewer = dict(top=payload, pages=metadata, retained=retained, calibration=cal)
    (OUT/'viewer.js').write_text('const searchData = '+pack(viewer)+';\n')
    print('Counts',totals,'retained in viewer',len(retained))
    return summary


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True,parents=True)
    export(*extract())
