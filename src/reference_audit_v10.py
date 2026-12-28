"""Check local S115 coordinate coverage and cross-run shape retrieval."""
from __future__ import annotations

from itertools import combinations
import csv
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

if __package__:
    from . import ring_order_v9 as prior
else:
    import ring_order_v9 as prior

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/"data"
OUTPUT = DATA/"v10/audit"
COLS = 17
ROWS = 4
N = 3072
CX, CY, R = 916, 772, 486
SOURCE = DATA/"scans/S115.jpg"


def reference():
    values = [int(x) for line in (DATA/"v9/rings/centers.txt").read_text().splitlines()
              for x in line.split("#")[0].split()]
    if len(values) != ROWS*COLS or values != sorted(set(values)) or values[0]<0 or values[-1]>=N:
        raise ValueError("Check Phase 9 reference")
    gap = np.diff(values, append=values[0]+N)
    return np.roll(values, -int(gap.argmax())-1)


def tag(i):
    return "ABCD"[i//COLS] + str(i%COLS+1)


def project(points, radius=R):
    angle = 2*np.pi*np.asarray(points)/N
    return np.c_[CX+radius*np.sin(angle), CY-radius*np.cos(angle)]


def load_records():
    entries = {}
    for name,src in [("early","lang/corpus.json"),("v3","v3/corpus_v3.json"),("v4","v4/corpus_v4.json")]:
        page = json.loads((DATA/src).read_text())["pages"]["S115"]
        entries[name] = [(w["word_id"],w["bbox"],w["text"],str(line["line_idx"]))
                         for line in page["lines"] for w in line["words"]]
    tokens = json.loads((DATA/"topology/tokens.json").read_text())["tokens_by_scan"]["S115"]
    entries["radicals"] = [(w["token_id"],w["bbox"],w["token_str"],str(w["ring_idx"]))
                           for w in tokens]
    return entries


def coverage(records, points, radius=R):
    xy = project(points,radius)
    links = [[] for _ in points]
    rows = []
    for key,(x,y,w,h),token,band in records:
        ix = np.where((x<=xy[:,0]) & (xy[:,0]<x+w) & (y<=xy[:,1]) & (xy[:,1]<y+h))[0]
        distance = math.hypot(x+w/2-CX,y+h/2-CY)
        record = dict(id=key,band=band,text=token,bbox=[x,y,w,h],mid_radius=round(distance,2),
                      covered=[tag(i) for i in ix])
        rows.append(record)
        for i in ix:
            links[i].append(record)
    unique = [z[0]["text"] if len(z)==1 and len(z[0]["covered"])==1 else None for z in links]
    exact = []
    pair_count = equal = 0
    for col in range(COLS):
        labels = [x for x in unique[col::COLS] if x is not None]
        if len(labels)==ROWS and len(set(labels))==1:
            exact.append(col+1)
        for a,b in combinations(labels,2):
            pair_count += 1
            equal += int(a==b)
    hit = [r for r in rows if r["covered"]]
    summary = dict(positions_hit=sum(bool(z) for z in links), boxes_hit=len(hit),
                   multi_center_boxes=sum(len(r["covered"])>1 for r in hit),
                   off_band_midpoint_boxes=sum(abs(r["mid_radius"]-R)>25 for r in hit),
                   one_to_one=sum(x is not None for x in unique),
                   covered_in_all_four=[i+1 for i in range(COLS) if all(links[i::COLS])],
                   unique_in_all_four=[i+1 for i in range(COLS) if all(unique[i::COLS])],
                   identical_in_all_four=exact, comparable_pairs=pair_count, equal_pairs=equal)
    return summary,rows,links


def band_ink(gray, radius, threshold):
    theta = np.arange(N)*(2*np.pi/N)
    radial = radius-np.arange(-35,36)[:,None]
    img = ndimage.map_coordinates(gray,[CY-radial*np.cos(theta),CX+radial*np.sin(theta)],order=1)
    background = ndimage.uniform_filter(img,size=(27,37),mode=("nearest","wrap"))
    ink = np.maximum(background-img,0)
    ink -= ndimage.grey_opening(ink,size=(1,21),mode="wrap")
    return np.clip((ink[13:58]-threshold)/42,0,1)


def bounded_tiles(ink, points, fixed=None):
    gaps = np.diff(points, append=points[0])%N
    for p,left,right in zip(points,np.roll(gaps,1),gaps):
        edges = (-(left//2), (right+1)//2) if fixed is None else (-fixed,fixed+1)
        yield ink[:,(p+np.arange(*edges))%N]


def centered(tile):
    """Robust center and size with a weak scale prior, preserving aspect ratio."""
    im = ndimage.gaussian_filter(tile,.8)
    blobs,_ = ndimage.label(im>.10,structure=np.ones((3,3)))
    area = np.bincount(blobs.ravel(),weights=im.ravel())
    im[(blobs==0)|(area[blobs]<2.5)] = 0.
    if im.sum()==0:
        raise ValueError("No usable foreground")
    yy,xx = np.indices(im.shape)
    cy,cx = ndimage.center_of_mass(im)
    distance = np.hypot(yy-cy,xx-cx)
    sigma = np.sqrt(np.average(distance**2,weights=im))
    scale = np.clip(sigma/8,.62,1.5)
    dy,dx = np.mgrid[-24:24,-24:24]
    return ndimage.map_coordinates(im,[cy+dy*scale,cx+dx*scale],order=1)


def directions(tile):
    """Six by six spatial cells and eight unsigned gradient directions."""
    im = centered(tile)
    gy,gx = np.gradient(ndimage.gaussian_filter(im,.9))
    amplitude = np.hypot(gx,gy)
    angles = (np.arctan2(gy,gx)%np.pi)*(8/np.pi)
    layers = []
    for j in range(8):
        diff = np.abs((angles-j+4)%8-4)
        vote = amplitude*np.maximum(1-diff,0)
        soft = ndimage.gaussian_filter(vote,2.)
        layers.append(soft.reshape(6,8,6,8).sum(axis=(1,3)))
    cells = np.stack(layers,-1)
    return np.sqrt(cells.ravel()/max(cells.sum(),1e-12))


def classify(sim):
    """Infer one position at a time, using three other runs as labeled examples."""
    rows = []
    matrix = np.zeros((COLS,COLS),int)
    for i,row in enumerate(sim):
        true = i%COLS
        scores = np.delete(row.reshape(ROWS,COLS),i//COLS,axis=0).mean(0)
        order = np.argsort(-scores,kind="stable")
        rank = int((scores>=scores[true]-1e-10).sum())
        best = np.flatnonzero(scores>=scores.max()-1e-10)
        guess = int(best[0]+1) if len(best)==1 else None
        if guess is not None:
            matrix[true,guess-1] += 1
        rival = next(int(j) for j in order if j!=true)
        rows.append(dict(group=tag(i),rank=rank,guess=guess,best_other=rival+1,
                         margin=round(float(scores[true]-scores[rival]),5)))
    return dict(first=sum(r["rank"]==1 for r in rows), top3=sum(r["rank"]<=3 for r in rows),
                exact_per_column=np.diag(matrix).tolist(),confusion=matrix.tolist(),ranks=rows)


def shape_test(gray, points, radius=R, threshold=13, fixed=None):
    ink = band_ink(gray,radius,threshold)
    desc = np.array([directions(t) for t in bounded_tiles(ink,points,fixed)])
    return classify(desc@desc.T)


def agreement(shape, points):
    """Post-hoc abstention rule on the same image with two forms of measurement."""
    with Image.open(SOURCE) as image:
        gray = np.asarray(image,float).mean(2)
    raw = prior.centers()
    v9 = prior.fingerprints(prior.unwrap(gray),raw)[np.searchsorted(raw,points)]
    pixel = classify(v9@v9.T)
    same = []
    wrong = []
    improved, lost = [], []
    for a,b in zip(shape["ranks"],pixel["ranks"]):
        if b["guess"] is not None and b["guess"] == a["guess"]:
            same.append(a["group"])
            if a["rank"] > 1:
                wrong.append(a["group"])
        if a["rank"] == 1 and b["rank"] > 1:
            improved.append(a["group"])
        if a["rank"] > 1 and b["rank"] == 1:
            lost.append(a["group"])
    return dict(pixel_first=pixel["first"],pixel_top3=pixel["top3"], pixel_ranks=pixel["ranks"],
                changed_to_correct=improved,changed_to_incorrect=lost,agree=same,
                agree_wrong=wrong,agree_correct=len(same)-len(wrong))


def study():
    points = reference()
    xy = project(points)
    groups = [dict(group=tag(i),index=int(p),x=round(x,2),y=round(y,2))
              for i,(p,(x,y)) in enumerate(zip(points,xy))]
    scores = {}
    for name,records in load_records().items():
        summary,rows,links = coverage(records,points)
        variants = {str(dr):coverage(records,points,R+dr)[0] for dr in (-5,5)}
        scores[name] = dict(summary=summary,boxes=rows,variants=variants)
        for group,linked in zip(groups,links):
            group[name+"_ids"] = "|".join(r["id"] for r in linked)
            group[name+"_labels"] = "|".join(r["text"] for r in linked)
    with Image.open(SOURCE) as image:
        gray = np.asarray(image.convert("L"),float)
    shape = shape_test(gray,points)
    variants = {name:shape_test(gray,points,**kwargs) for name,kwargs in [
        ("fixed41",dict(fixed=20)), ("threshold9",dict(threshold=9)),
        ("threshold17",dict(threshold=17)), ("radius481",dict(radius=481)),
        ("radius491",dict(radius=491))]}
    gaps = np.diff(points, append=points[0])%N
    width = (gaps+np.roll(gaps,1))/2
    width_only = classify(-np.abs(width[:,None]-width[None,:]))
    return dict(groups=groups,labels=scores,shape=shape,variants=variants,width_only=width_only,
                agreement=agreement(shape,points))


def main():
    info = study()
    OUTPUT.mkdir(parents=True,exist_ok=True)
    (OUTPUT/"results.json").write_text(json.dumps(info,indent=2,allow_nan=False)+"\n")
    with (OUTPUT/"groups.csv").open("w",newline="") as f:
        rows = [dict(g,pixel_rank=p["rank"],pixel_guess=p["guess"],**{k:v for k,v in r.items() if k!="group"})
                for g,r,p in zip(info["groups"],info["shape"]["ranks"],info["agreement"]["pixel_ranks"])]
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for name,value in info["labels"].items():
        print(name,value["summary"])
    for name,d in {"primary":info["shape"],"width":info["width_only"],**info["variants"]}.items():
        print(name,d["first"],d["top3"],d["exact_per_column"])


if __name__ == "__main__":
    main()
