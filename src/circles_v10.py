"""Order search on circular picture bands. Rebuild with python3 -B src/circles_v10.py."""
import os

for key in ("OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key] = "1"

import json
from itertools import product
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
from scipy.interpolate import CubicSpline

if __package__:
    from . import ring_order_v9 as rings
else:
    import ring_order_v9 as rings

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/v10/circles"
N = rings.N
K = 17
LENGTHS = (17, 8)
SEED = 1011501
TRIALS = 999
MODES = [(2, 10), (4, 20), (4, 28)]
COMPAT = list(product((2, 4), (10, 16, 24, 28)))


def geometry():
    result = []
    for row in (OUT/"bands.txt").read_text().splitlines():
        if not row.strip() or row.startswith("#"):
            continue
        key, x, y, scale, *rr = row.split()
        if len(rr) not in (1, 8):
            raise ValueError(row)
        result.append(dict(id=len(result)+1, scan="S"+key[:3], diagram=key, x=int(x), y=int(y),
                           scale=float(scale), radii=list(map(int,rr))))
    return result


def scan(sid):
    with Image.open(ROOT / f"data/scans/{sid}.jpg") as im:
        return np.asarray(im, float).mean(2)


def reference():
    points = rings.centers()
    off = int((np.diff(points,append=points[0]+N).argmax()+1)%len(points))
    order = np.roll(np.arange(len(points)), -off)
    band = rings.unwrap(scan("S115"))
    return rings.fingerprints(band, points)[order].reshape(4,K,-1), points[order].reshape(4,K), band


def radii(spec):
    rr = spec["radii"]
    if len(rr)==1:
        return np.full(N, float(rr[0]))
    return CubicSpline(np.arange(9), rr+[rr[0]], bc_type="periodic")(np.arange(N)*8/N)


def straighten(gray, spec):
    theta = 2*np.pi*np.arange(N)/N
    r = radii(spec)[None,:] - spec["scale"]*np.arange(-50,50)[:,None]
    return ndi.map_coordinates(gray, [spec["y"]-r*np.cos(theta),spec["x"]+r*np.sin(theta)], order=1)


def features(band, points, stretch):
    """As in the S115 study, compensate angular scale and limit radial contamination."""
    ink = np.clip(((ndi.uniform_filter(band, (29,41), mode="wrap")-band)[30:70]-14)/42, 0, 1)
    ink = np.maximum(ink - ndi.grey_opening(ink, size=(1,max(7,round(19/stretch)))), 0)
    gaps = np.diff(points, append=points[0]+N)
    y, x = np.mgrid[-26:26,-30:30]
    output = []
    for c, a, b in zip(points, np.roll(gaps,1), gaps):
        idx = (c + np.arange(-a//2+1, (b+1)//2-1)) % N
        tile = ndi.gaussian_filter(ink[:,idx], .7)
        if tile.size == 0 or tile.sum() < 1e-5:
            output.append(np.zeros(y.size))
            continue
        cy, cx = ndi.center_of_mass(tile)
        view = ndi.map_coordinates(tile, [cy+y, cx+x/stretch], order=1)
        f = ndi.gaussian_filter(view, 1.3).ravel()
        output.append(f/max(np.linalg.norm(f), 1e-7))
    return np.array(output)


def extract(ref, specs=None):
    records = []
    segments = []
    prior = None
    for spec in (geometry() if specs is None else specs):
        sid = spec["scan"]
        if sid != prior:
            gray = scan(sid)
            prior = sid
        band = straighten(gray,spec)
        stretch = np.mean(spec["radii"])*2*np.pi/(spec["scale"]*N)
        choices = [(False,a,b) for a,b in MODES]
        if sid=="S129":
            choices += [(True,a,b) for a,b in COMPAT]
        for compat, sigma, dist in choices:
            ratio = 1 if compat else stretch
            points = rings.automatic_centers(band,sigma/ratio,round(dist/ratio))
            record = dict(band=spec["id"],scan=sid,sigma=sigma,distance=dist,legacy=compat,
                          points=points.tolist(), status="kept")
            records.append(record)
            if len(points) < K:
                record["status"]="few"
                continue
            f = rings.fingerprints(band,points) if compat else features(band,points,ratio)
            valid = np.linalg.norm(f,axis=1)>.99
            record["blank_tiles"] = np.flatnonzero(~valid).tolist()
            sim = f @ ref.T
            for direction in (1,-1):
                segments.append((len(records)-1,direction,sim[::direction],valid[::direction]))
    return records, segments


def strips():
    specs = geometry()
    prior = None
    for half in range(2):
        selected = specs[half*29:(half+1)*29]
        out = Image.new("RGB",(1392,52*len(selected)+43), "#faf7f0")
        draw = ImageDraw.Draw(out)
        font=ImageFont.load_default(size=14)
        draw.text((8,8),"Band    Diagram      Top of scan at left, clockwise across the page. Contrast enhanced for inspection.",font=font,fill="#16454a")
        for i,spec in enumerate(selected):
            if spec["scan"]!=prior:
                prior=spec["scan"]
                gray=scan(prior)
            band = straighten(gray,spec)
            z = np.clip(250-4*(ndi.uniform_filter(band,(29,41),mode="wrap")-band)[28:72],0,255)
            tile = Image.fromarray(z.astype(np.uint8)).resize((1260,44))
            y=i*52+35
            out.paste(tile,(120,y))
            draw.text((12,y+13),f'{spec["id"]:02d}    S{spec["diagram"]}',fill="#16454a",font=font)
        out.save(OUT/f"bands_{half+1}.jpg",quality=90)


def shuffles(trials, pairs=False):
    rng=np.random.default_rng(SEED+int(pairs))
    if pairs:
        # Preserve eight adjacent pairs, placing the singleton at the end.
        pairs_idx = np.arange(16).reshape(8,2)[rng.random((trials,8)).argsort(axis=1)]
        orders = np.c_[pairs_idx.reshape(trials,16),np.full(trials,16)]
    else:
        orders = rng.random((trials,K)).argsort(axis=1)
    return np.vstack([np.arange(K),orders])


def summarize(values):
    return dict(observed=float(values[0]), trials=len(values)-1, median=float(np.median(values[1:])),
                q95=float(np.quantile(values[1:],.95)), p=float(np.count_nonzero(values>=values[0]-1e-10)/len(values)))


def search(records, segments, orders, lengths=LENGTHS):
    """All cyclic shifts via rolling sums on 17 parallel diagonals.

    At row i and phase j the column is order[(i+j) mod 17]. Sixteen rows
    repeated from the beginning isolate every directed path from its neighbors.
    """
    arrays, owners = [], []
    starts = []
    labels = []
    invalid = {k:[] for k in lengths}
    offset = 0
    for rid, direction, sim, valid in segments:
        label = records[rid]["scan"]
        if not labels or labels[-1]!=label:
            if label in labels:
                raise ValueError("Segments must be grouped by scan")
            starts.append(offset)
            labels.append(label)
        n = len(sim)
        if n<K or not all(0<k<=K for k in lengths):
            raise ValueError("Target must have 17 or more samples")
        arrays.append(np.vstack([sim,sim[:K-1]]))
        owners.append((offset,rid,direction,n))
        bad = np.r_[~valid,~valid[:K-1]]
        for k in lengths:
            blocked = np.convolve(bad.astype(int), np.ones(k,int), mode="valid")[:n]>0
            invalid[k].append(np.r_[blocked,np.ones(K-1,bool)])
        offset += n+K-1
    data=np.vstack(arrays)
    invalid={k:np.concatenate(v) for k,v in invalid.items()}
    # Pad just to a multiple of K so a tiled take operation suffices.
    extra=(-len(data))%K
    raw=np.pad(data,((0,extra),(0,0))).reshape(-1,K*K)
    cycle=(np.arange(K)[:,None]+np.arange(K)[None,:])%K
    rows=K*np.arange(K)[:,None]
    accum=np.zeros((len(data)+1,K))
    maxima={k:np.empty((len(orders),len(labels))) for k in lengths}
    observed={}
    for iteration, order in enumerate(orders):
        diagonal=np.take(raw,(rows+order[cycle]).ravel(),axis=1).reshape(-1,K)[:len(data)]
        np.cumsum(diagonal, axis=0, out=accum[1:])
        for k in lengths:
            scores=accum[k:]-accum[:-k]
            scores[invalid[k][:len(scores)]]=-np.inf
            maxima[k][iteration]=np.maximum.reduceat(np.max(scores,axis=1),starts)/k
            if iteration==0:
                observed[k]={}
                for label,lo,hi in zip(labels,starts,starts[1:]+[len(scores)]):
                    y,phase=np.unravel_index(np.argmax(scores[lo:hi]),scores[lo:hi].shape)
                    y=int(y+lo)
                    base,rid,direction,n=next(a for a in reversed(owners) if a[0]<=y)
                    first=y-base if direction==1 else n-1-(y-base)
                    observed[k][label]=dict(record=rid, direction=direction,
                                            target_index=first, reference_start=int((y+phase)%K))
    return labels, maxima, observed


def positive_control(folds, orders):
    # Hide each row in turn and compare against an independently averaged template.
    records=[dict(scan=f"row{i+1}") for i in range(4)]
    segments=[]
    for i in range(4):
        ref=np.delete(folds,i,axis=0).mean(axis=0)
        sim=folds[i] @ ref.T
        for direction in (1,-1):
            segments.append((i,direction,sim[::direction],np.ones(K,bool)))
    labels,maxima,observed=search(records,segments,orders)
    return {str(k): {s:dict(**summarize(maxima[k][:,i]),**observed[k][s]) for i,s in enumerate(labels)}
            for k in LENGTHS}


def auto_control(folds,manual,band,orders):
    """Allow automatic split errors on S115, using manual marks only for row assignment."""
    records=[]
    segments=[]
    splits=[]
    stretch=rings.R*2*np.pi/N
    for sigma,dist in MODES:
        p=rings.automatic_centers(band,sigma/stretch,round(dist/stretch))
        delta=(p[None,:]-manual.ravel()[:,None]+N//2)%N-N//2
        row=np.abs(delta).argmin(0)//K
        splits.append((sigma,dist,row,features(band,p,stretch)))
    for i in range(len(folds)):
        ref=np.delete(folds,i,axis=0).mean(axis=0)
        for sigma,dist,row,profile in splits:
            f=profile[row==i]
            records.append(dict(scan=f"row{i+1}",sigma=sigma,distance=dist,tiles=len(f)))
            if len(f)<K:
                continue
            sim=f@ref.T
            for direction in (1,-1):
                segments.append((len(records)-1,direction,sim[::direction],np.ones(len(f),bool)))
    labels,maxima,observed=search(records,segments,orders)
    results={str(k): {s:dict(**summarize(maxima[k][:,i]),**observed[k][s]) for i,s in enumerate(labels)}
             for k in LENGTHS}
    return dict(configurations=records,tests=results)


def sensitivity(segments,records,orders):
    """Exploratory checks after seeing concentration of winning 8-patch phases."""
    # Average all valid patches within each segmentation, then average segmentations.
    # This removes ALL order information from the target.
    mean=np.mean([sim[ok].mean(0) for _,sign,sim,ok in segments if sign==1],axis=0)
    generic=np.array([np.roll(mean,-i)[:8].mean() for i in range(K)])
    out={"unordered_targets":{"by_position":mean.tolist(),"by_eight_start":generic.tolist(),
                              "best_starts_one_based":(1+np.argsort(-generic)).tolist()}}
    for name in ["keep_pairs","centered"]:
        paths=segments
        shuffle=orders
        if name=="keep_pairs":
            shuffle=shuffles(len(orders)-1, pairs=True)
        else:
            paths=[]
            for rid,sign,sim,valid in segments:
                dev=sim-sim.mean(1,keepdims=True)
                dev=dev-dev[valid].mean(0)
                paths.append((rid,sign,dev,valid))
        labels,maxima,observed=search(records,paths,shuffle)
        out[name]={}
        for k in LENGTHS:
            sid=labels[int(maxima[k][0].argmax())]
            out[name][str(k)]=dict(**summarize(maxima[k].max(1)),winner=sid,**observed[k][sid])
    return out


def plate(result):
    """Show original grayscale crops of the segmentation selected in each comparison."""
    _,refpoints,refband=reference()
    refpoints=refpoints.ravel()
    out=Image.new("RGB",(1475,4*358+62),"#f7f4ef")
    draw=ImageDraw.Draw(out)
    ink="#114244"
    font=ImageFont.load_default(size=16)
    small=ImageFont.load_default(size=14)
    title=ImageFont.load_default(size=19)
    draw.text((16,14),"Circular search   /   S115 rows 1 to 4 above each target. Numbers are S115 positions (1 to 17). Tile widths vary with segmentation.",font=title,fill=ink)

    def paste(band,points,i,x,y,legacy=True):
        i=i%len(points)
        p=points[i]
        a=(p-points[i-1])%N
        b=(points[(i+1)%len(points)]-p)%N
        idx=(p+np.arange(-a//2+1,(b+1)//2-1))%N
        z=band[24:72,idx] if legacy else band[30:70,idx]
        tile=Image.fromarray(z.astype(np.uint8))
        tile.thumbnail((76,48))
        out.paste(tile,(x+(76-tile.width)//2,y+(48-tile.height)//2))

    examples=[(k,sid) for k,test in result["tests"].items() for sid in (test["winner"],"S129")]
    for row,(key,sid) in enumerate(examples):
        study=result["tests"][key]
        page=study["pages"][sid]
        choice=page["selection"]
        record=result["configurations"][choice["record"]]
        band=record["band"]
        target=straighten(scan(sid),result["geometry"][band-1])
        p=np.array(record["points"])
        direction=choice["direction"]
        t0=choice["target_index"]
        phase=choice["reference_start"]
        y=56+358*row
        draw.text((16,y),f"{sid}    /    {key} positions     Band {band}, start {p[t0]} of 3072, {'clockwise' if direction==1 else 'counterclockwise'}    /    score {page['observed']:.3f}, whole search p {page['whole_search_p']:.3f} before two lengths",font=font,fill=ink)
        for r in range(5):
            draw.text((16,y+65+52*r),f"S115 · {r+1}" if r<4 else sid,font=font,fill=ink)
        for j in range(int(key)):
            x=94+j*80
            at=(phase+j)%K
            draw.text((x+30,y+27),str(at+1),font=small,fill=ink)
            for r in range(4):
                paste(refband,refpoints,r*K+at,x,y+48+r*52)
            paste(target,p,t0+direction*j,x,y+48+4*52,record["legacy"])
        # Preserve the targeting context and physical order on the short examples.
        if int(key)==8:
            left=(t0 if direction==1 else t0-7)%len(p)
            extent=int((p[(left+7)%len(p)]-p[left])%N)
            idx=(int(p[left])+np.arange(-50,extent+51))%N
            context=Image.fromarray(target[:,idx].astype(np.uint8))
            ratio=min(1.9,665/context.width)
            context=context.resize((int(ratio*context.width),int(ratio*context.height)))
            out.paste(context,(776,y+83))
            draw.text((776,y+49),"Continuous target arc in clockwise scan order, plus margins",font=small,fill=ink)
        draw.line((16,y+327,1458,y+327),fill="#bfd0ce")
    out.save(OUT/"matches.png")


def run(trials=TRIALS):
    folds,manual,band=reference()
    records,segments=extract(folds.mean(axis=0))
    orders=shuffles(trials)
    labels,maxima,observed=search(records,segments,orders)
    results={}
    for k in LENGTHS:
        values=maxima[k]
        overall=values.max(1)
        stat=summarize(overall)
        stat["p_two_lengths"]=min(1.,2*stat["p"])
        stat["winner"]=labels[int(values[0].argmax())]
        stat["comparisons"]=int(K*sum(sum(all(np.roll(valid,-s)[:k]) for s in range(len(valid)))
                                      for _,_,_,valid in segments))
        page={}
        for i,sid in enumerate(labels):
            result = summarize(values[:,i])
            result["whole_search_p"]=float(np.mean(overall>=result["observed"]-1e-10))
            result["selection"]=observed[k][sid]
            page[sid]=result
        stat["pages"]=page
        results[str(k)]=stat
    return dict(geometry=geometry(), configurations=records, tests=results, controls=positive_control(folds,orders),
                auto_control=auto_control(folds,manual,band,orders),
                sensitivity=sensitivity(segments,records,orders))


if __name__=="__main__":
    strips()
    result=run()
    (OUT/"results.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    plate(result)
    for k, study in result["tests"].items():
        print(k,{a:b for a,b in study.items() if a!="pages"})
        for sid,p in sorted(study["pages"].items(),key=lambda p:-p[1]["observed"]):
            print(sid,round(p["observed"],4),p["p"],p["whole_search_p"],p["selection"])
    print("Control", result["controls"])
