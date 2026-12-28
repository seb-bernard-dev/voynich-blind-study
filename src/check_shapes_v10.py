"""Follow-up diagnostics for the strongest matches, after seeing the main scores."""
import json
import numpy as np
from scipy import ndimage as ndi
if __package__:
    from . import trails_v10 as t
else:
    import trails_v10 as t


def review_heldout(d, label):
    target = (d[:,0]>=184) & (d[:,0]<=206)
    ids = np.flatnonzero(target)
    d, label = d[target], label[target]
    idx = np.flatnonzero(np.isin(label, [0,1,2]))
    secondary = t.crosscheck(d,idx)
    agreement = np.full(len(d),-1,int)
    confusion = np.zeros((3,17),int)
    for i in idx:
        if secondary[i].max()>0:
            rank = secondary[i].argmax()
            confusion[label[i],rank] += 1
            if rank == label[i]:
                agreement[i] = rank
    report = dict(tested=len(idx), secondary_winners=confusion.tolist(), tests=[])
    for k in (2,3):
        pattern = list(range(1,k+1))
        observed = next(r for r in t.pattern_counts(d[:,1],agreement,k) if r['columns']==pattern)
        checked = t.test_pattern(d[:,1], agreement, observed)
        # Local dependence may differ by page. Report the sign of the effect per page.
        pages = []
        for sid in np.unique(d[:,0]):
            sel = d[:,0] == sid
            r = next(r for r in t.pattern_counts(d[sel,1],agreement[sel],k) if r['columns']==pattern)
            pages.append(dict(scan=f'S{sid:03}', count=r['count'], expected=r['expected']))
        checked.update(pages=pages, pages_above=sum(p['count']>p['expected'] for p in pages))
        report['tests'].append(checked)
    report['backwards'] = {}
    for name, tags in [('first',label),('agreement',agreement)]:
        scored = t.pattern_counts(d[:,1],tags,2)
        report['backwards'][name] = next(r for r in scored if r['columns']==[2,1])
    return report, ids[agreement>=0]


def arc_check():
    """What if the area above the first S047 match belongs to it?"""
    gray = t.read('S047')
    z = t.contrast(gray)
    binary, _ = ndi.label(z>22, structure=np.ones((3,3)))
    y,x = np.s_[577:606,612:634]
    local = binary[y,x]
    regions = ndi.find_objects(binary)
    masks = []
    boxes = []
    for component in np.unique(local):
        if component==0:
            continue
        a,b = regions[component-1]
        if b.start<612 or a.start<577 or b.stop>634 or a.stop>606:
            continue
        if np.sum(local==component)<6:
            continue
        masks.append(local==component)
        boxes.append([b.start,a.start,b.stop-b.start,a.stop-a.start])
    tile = np.clip((z[y,x]-10)/50,0,1)*np.logical_or.reduce(masks)
    yy,xx = np.where(tile)
    reduced = tile[yy.min():yy.max()+1,xx.min():xx.max()+1]
    sim = t.scores(t.describe([reduced]),t.reference()[0])[0]
    return dict(boxes=boxes, score17=float(sim[16]), rank17=int((sim>=sim[16]).sum()),
                winner=int(sim.argmax()+1), best=float(sim.max()))


def conditional():
    """Chance of reaching the four-group threshold if 1, 2, 3 must stay together."""
    top = json.loads((t.OUT/'results.json').read_text())['maxima'][2]
    rivals = top['rivals']
    triple = [[1,2,3]]
    # P(A and B) = P(A) + P(B) - P(A or B), allowing either direction.
    a, b = t.exact_probability(rivals), t.exact_probability(triple)
    return (a+b-t.exact_probability(rivals+triple))/b


def other_rings():
    """Inspect only the three remaining concentric bands on the source page."""
    if __package__:
        from . import circles_v10 as circles
    else:
        import circles_v10 as circles
    specs = [dict(id=r,x=t.ring.CX,y=t.ring.CY,scale=1.,scan='S115',radii=[r])
             for r in (590,381,296)]
    ref = circles.reference()[0].mean(0)
    records, segments = circles.extract(ref, specs)
    _, maxima, best = circles.search(records, segments, circles.shuffles(999))
    matches = {}
    for k in maxima:
        selection = best[k]['S115']
        matches[k] = dict(**circles.summarize(maxima[k][:,0]), selection=selection,
                          radius=records[selection['record']]['band'])
    diagnostics = circles.sensitivity(segments,records,circles.shuffles(999))
    choice = matches[8]['selection']
    r, direction = choice['record'], choice['direction']
    refstart, start = choice['reference_start'], choice['target_index']
    sim = next(a for rid,sign,a,_ in segments if rid==r and sign==1)
    idx = (start + direction*np.arange(8)) % len(sim)
    selected = sim[idx]
    requested = (refstart + np.arange(8)) % 17
    details = dict(points=np.asarray(records[r]['points'])[idx].tolist(),
                   requested=(requested+1).tolist(), best=(selected.argmax(1)+1).tolist(),
                   ranks=(selected >= selected[np.arange(8),requested,None]).sum(1).tolist(),
                   scores=selected[np.arange(8),requested].tolist())
    return dict(scores=matches, bands=records, sensitivity=diagnostics, short_run=details)


def rebuild():
    # Re-extract every box. Preserve intervening unknown items and trail
    # lengths from a fresh run rather than inferring those from missing indices.
    d, sim, cal, _ = t.extract()
    label = t.classify(sim,cal['cutoff'],cal['margin'])
    return d,label,sim


def centered(d,sim):
    """Adjust similarity for general tendency of each patch and column to score highly."""
    eligible = (d[:,0]>=4)&(d[:,0]<=208)&(d[:,0]!=115)
    dev = sim - sim.mean(1,keepdims=True)
    adjusted = dev - dev[eligible].mean(0,dtype=float).astype('f')
    rows = t.global_search(d,adjusted,eligible)
    for z in rows:
        starts = t.windows(d[:,1], z['length'])
        starts = starts[eligible[starts]]
        winners = []
        for p in t.cycles(np.arange(17)[None],z['length'])[0]:
            match = sum(adjusted[starts+i,j] for i,j in enumerate(p))/len(p)
            winners.append((float(match.max()), int(starts[match.argmax()]), p))
        _, i, p = max(winners,key=lambda r:r[0])
        z.update(page=int(d[i,0]),box=d[i,2:].tolist(),columns=(p+1).tolist())
    return rows


def export(d, label, sim):
    agreement, indices = review_heldout(d,label)
    out = dict(agreement=agreement, arc=arc_check(), conditional=conditional(), source_bands=other_rings(), centered=centered(d,sim))
    (t.OUT/'agreed.js').write_text('const agreed = new Set('+json.dumps(indices.tolist())+');\n')
    (t.OUT/'followup.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
    return out


if __name__ == '__main__':
    result = export(*rebuild())
    print(result['agreement']['tests'])
