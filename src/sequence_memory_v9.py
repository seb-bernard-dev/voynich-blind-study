"""Can symbol counts place a fragment on its recorded row?

Run python3 -B src/sequence_memory_v9.py from the project root. Uses the
recorded strings as noisy labels. No external corpus or known vocabulary.
"""
from __future__ import annotations

from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
from hashlib import sha256
from itertools import combinations
import json
import math
from pathlib import Path
from statistics import median

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = DATA / "v9/memory"
FILES = {"v3": DATA/"v3/corpus_v3.json", "v4": DATA/"v4/corpus_v4.json",
         "early": DATA/"lang/corpus.json"}
HOLDOUT = "S184"


@dataclass
class Row:
    index: int
    top: float
    left: int
    right: int
    words: list


def fragments(page):
    accepted = []
    for line in page["lines"]:
        words = sorted(line["words"], key=lambda w: w["bbox"][0])
        if len(words) < 6 or line["context"] != "paragraph":
            continue
        boxes = [w["bbox"] for w in words]
        if any(not -10 <= b[0]-a[0]-a[2] <= 155 for a,b in zip(boxes, boxes[1:])):
            continue
        ys = [y+h/2 for _,y,_,h in boxes]
        if max(ys)-min(ys) > 32:
            continue
        accepted.append(Row(line["line_idx"], median(ys), boxes[0][0],
                            boxes[-1][0]+boxes[-1][2], words))
    return sorted(accepted, key=lambda row: row.top)


def horizontal(rows):
    for a,b in combinations(rows,2):
        if (22 <= b.top-a.top <= 180 and abs(a.left-b.left) < 210
                and abs(a.right-b.right) < 210):
            yield a,b


def vertical(rows):
    for i in range(len(rows)-3):
        q = rows[i:i+4]
        if (all(22 <= b.top-a.top <= 90 for a,b in zip(q,q[1:])) and
            max(r.left for r in q)-min(r.left for r in q) <= 180 and
            max(r.right for r in q)-min(r.right for r in q) <= 200):
            yield q


def counts(words, n=1):
    return Counter(t[i:i+n] for w in words for t in [w["text"]] for i in range(len(t)-n+1))


def cosine(a,b):
    dot = sum(v*b.get(k,0) for k,v in a.items())
    scale = math.sqrt(sum(v*v for v in a.values()) * sum(v*v for v in b.values()))
    return dot / scale if scale else 0.


def advantage(a,b,c,d):
    return (cosine(a,b) + cosine(c,d) - cosine(a,d) - cosine(c,b))/2


def geometry(row):
    """Summaries of the left and right triplets, independent of symbol identities."""
    words = row.words[:6]
    boxes = np.asarray([w["bbox"] for w in words])
    return np.array([[group[0,0],group[-1,0]+group[-1,2],
                      group[:,2].mean(),group[:,3].mean(),
                      sum(len(w["text"]) for w in words[j:j+3])]
                     for j,group in [(0,boxes[:3]),(3,boxes[3:])]])


def traits(word, index):
    """Nuisance regression uses only a token's location, size, count and slot."""
    x,y,w,h = word["bbox"]
    vec = [x/1000,y/1000,w/75,h/24,len(word["text"])/4]
    return [1., *vec, *(v*v for v in vec), *(float(index==i) for i in range(5))]


def fit_geometry(pages):
    training = [(w,i) for s,rows in pages.items() if s < HOLDOUT
                for r in rows for i,w in enumerate(r.words[:6])]
    keys = sorted(set("".join(w["text"] for w,i in training)))
    X = np.asarray([traits(w,i) for w,i in training])
    Y = np.asarray([[w["text"].count(k) for k in keys] for w,i in training])
    coef = np.linalg.lstsq(X,Y,rcond=None)[0]
    return keys,coef


def residual_halves(row, model):
    keys, coef = model
    expected = np.asarray([traits(w,i) for i,w in enumerate(row.words[:6])]) @ coef
    vectors = []
    for j in (0,3):
        observed = counts(row.words[j:j+3])
        predicted = expected[j:j+3].sum(axis=0)
        observed.subtract(dict(zip(keys,predicted.tolist())))
        vectors.append(observed)
    return vectors


def compare(a,b,model):
    def groups(row):
        return [counts(row.words[j:j+3]) for j in (0,3)]
    v = advantage(*groups(a),*groups(b))
    out = {"horizontal":v}
    diff = np.abs(geometry(a)-geometry(b)).max(axis=0)
    if max(diff[:2]) <= 150 and diff[2] <= 30 and diff[3] <= 5 and diff[4] <= 5:
        out["matched_geometry"] = v
    if len(a.words)>=7 and len(b.words)>=7:
        out["skip_first"] = advantage(*(counts(r.words[j:j+3]) for r in (a,b) for j in (1,4)))
    if b.top-a.top <= 60:
        out["closer_rows"] = v
    out["residuals"] = advantage(*residual_halves(a,model),*residual_halves(b,model))
    for name,col in [("width",2),("height",3),("symbol_total",4)]:
        # a,b: each row's right-half value is matched to its own left or swapped.
        l,r = geometry(a)[:,col]
        u,v2 = geometry(b)[:,col]
        out[name] = float((l-u)*(r-v2))
    return out


def intersects(word, mark, pad=0):
    """Bounding boxes use exclusive right and bottom coordinates."""
    x,y,w,h = word["bbox"]
    return x-pad <= mark["x"] < x+w+pad and y-pad <= mark["y"] < y+h+pad


def margin_audit(corpus, margins):
    """Flag overlaps without presuming the entire box is a star."""
    rows = []
    for sid, pg in margins.items():
        words = [w for row in corpus[sid]["lines"] for w in row["words"]]
        for i,m in enumerate(pg["marks"],1):
            hits = [dict(id=w["word_id"], box=w["bbox"], text=w["text"])
                    for w in words if intersects(w,m)]
            rows.append(dict(scan=sid, folio=pg["folio"], mark=i, red=m["red"], x=m["x"], y=m["y"], hits=hits))
    summary = dict(marks=len(rows), inside=sum(bool(r["hits"]) for r in rows),
                   distinct_boxes=len({w["id"] for r in rows for w in r["hits"]}),
                   red_inside=sum(bool(r["hits"]) and r["red"] for r in rows),
                   other_inside=sum(bool(r["hits"]) and not r["red"] for r in rows))
    ids = {w["id"] for r in rows for w in r["hits"]}
    words = [w for s,pg in margins.items() if pg["marks"]
             for row in corpus[s]["lines"] for w in row["words"]]
    left = {w["word_id"] for w in words if w["pos_in_line"] == 0}
    labels = Counter(w["text"] for w in words if w["word_id"] in ids)
    summary.update(tokens=len(words), first_positions=len(left),
                   first_positions_inside=len(ids & left),
                   frequent_overlaps={label:dict(hits=n, occurrences=[
                       dict(id=w["word_id"], box=w["bbox"], overlap=w["word_id"] in ids)
                       for w in words if w["text"] == label])
                       for label,n in labels.most_common() if n >= 5})
    return summary,rows


def sign_flip(net):
    """Upper tail over all signs by physical leaf, including ties at the observed sum."""
    hist = Counter({0:1})
    for value in net:
        nxt = Counter()
        for s,n in hist.items():
            nxt[s+value] += n
            nxt[s-value] += n
        hist = nxt
    return sum(n for s,n in hist.items() if s >= sum(net)) / sum(hist.values())


def summarize(results, validate):
    by_leaf = Counter()
    n = wins = ties = 0
    for leaf, delta in results:
        direction = int(delta>1e-10)-int(delta< -1e-10)
        by_leaf[leaf] += direction
        wins += int(direction>0)
        ties += int(direction==0)
        n += 1
    report = dict(comparisons=n, wins=wins,ties=ties, losses=n-wins-ties,
                  accuracy=(wins+.5*ties)/n, leaves=len(by_leaf),
                  positive_leaves=sum(v>0 for v in by_leaf.values()),
                  negative_leaves=sum(v<0 for v in by_leaf.values()))
    if validate:
        report["net_by_leaf"] = dict(sorted(by_leaf.items()))
        report["sign_flip_p"] = sign_flip(list(by_leaf.values()))
        report["leave_one_leaf_out_range"] = [fn((sum(by_leaf.values())-v)/(n-sum(l==k for l,d in results))*.5+.5
                                                    for k,v in by_leaf.items()) for fn in (min,max)]
    return report


def run_corpus(path,manifest,primary=False):
    corpus = json.loads(path.read_text())["pages"]
    margins = json.loads((DATA/"v8/results.json").read_text())["pages"]
    pages = {s:fragments(pg) for s,pg in corpus.items()
             if "S004"<=s<="S206" and not manifest[s]["is_foldout"]}
    model = fit_geometry(pages)
    grouped = {name:defaultdict(list) for name in ("explore","check")}
    trials = []
    for sid,rows in pages.items():
        leaf = manifest[sid]["folio_num"]
        phase = "explore" if sid < HOLDOUT else "check"
        results = grouped[phase]
        dirty = {}
        if phase == "check":
            for pad in [0,16,32]:
                dirty[pad] = {r.index for r in rows if any(
                    intersects(w,m,pad) for w in r.words[:6] for m in margins[sid]["marks"])}
        def record(kind, q, scores):
            for key,d in scores.items():
                results[key].append((leaf,d))
            if primary and phase=="check":
                trials.append(dict(scan=sid, folio=leaf, task=kind,
                                   rows=[r.index for r in q], delta=scores[kind]))
        for a,b in horizontal(rows):
            scores = compare(a,b,model)
            for pad,indices in dirty.items():
                if a.index not in indices and b.index not in indices:
                    scores[f"margin_exclude_{pad}"] = scores["horizontal"]
                    if pad == 32:
                        scores["margin_exclude_32_residuals"] = scores["residuals"]
                        if "matched_geometry" in scores:
                            scores["margin_exclude_32_matched"] = scores["horizontal"]
            record("horizontal",[a,b],scores)
        for q in vertical(rows):
            a,b,c,d = [counts(r.words,3) for r in q]
            # Crossed terms AC and BD, genuine AB and CD.
            record("vertical",q,{"vertical":advantage(a,b,d,c)})
    report = {phase:{key:summarize(values,phase=="check") for key,values in outcomes.items()}
              for phase,outcomes in grouped.items()}
    report["overlap"], audit = margin_audit(corpus,margins)
    if primary:
        report["margin_audit"] = audit
        for key in ["horizontal","vertical"]:
            test = report["check"][key]
            test["two_test_p"] = min(1., 2*test["sign_flip_p"])
    return report,trials


def opener_sensitivity(audit):
    """Compare recorded starts with two ways to handle boxes containing stars."""
    ids = {h["id"] for mark in audit for h in mark["hits"]}
    pages = json.loads(FILES["v4"].read_text())["pages"]
    lines = [line["words"] for sid, pg in pages.items() if "S184" <= sid <= "S206"
             for line in pg["lines"] if line["words"]]
    kept = [[w for w in line if w["word_id"] not in ids] for line in lines]
    untouched = [line for line, rest in zip(lines, kept) if len(line) == len(rest)]
    def starts(groups):
        return Counter(line[0]["v4_text"] for line in groups if line)
    return {"recorded": starts(lines), "omit_boxes": starts(kept),
            "omit_fragments": starts(untouched)}


def study():
    manifest = {x["scan_id"]:x for x in json.loads((DATA/"manifest.json").read_text())["scans"]}
    output = dict(source_sha256={name:sha256(path.read_bytes()).hexdigest() for name,path in FILES.items()})
    for name,path in FILES.items():
        report,trials = run_corpus(path,manifest,name=="v3")
        output[name] = report
        if name=="v3":
            output["check_trials"] = trials
    output["v4_openers"] = opener_sensitivity(output["v3"]["margin_audit"])
    return output


def export_flags(out, path):
    revised = json.loads(FILES["v4"].read_text())["pages"]
    by_id = {w["word_id"]:w for pg in revised.values() for line in pg["lines"] for w in line["words"]}
    headers = ["scan","folio","mark","star_x","star_y","visual_red","word_id",
               "x","y","width","height","v3_text","v4_text","position_zero_based"]
    with path.open("w",newline="") as f:
        writer = csv.writer(f,lineterminator="\n")
        writer.writerow(headers)
        for r in out["v3"]["margin_audit"]:
            for hit in r["hits"]:
                w = by_id[hit["id"]]
                if w["bbox"] != hit["box"]:
                    raise ValueError("Revised box differs from v3")
                writer.writerow([r["scan"],r["folio"],r["mark"],r["x"],r["y"],int(r["red"]),
                                 hit["id"],*hit["box"],hit["text"],w["text"],w["pos_in_line"]])


if __name__ == "__main__":
    out = study()
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/"results.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
    export_flags(out, OUT/"flagged_tokens.csv")
    for name in FILES:
        for phase in ["explore","check"]:
            for metric,obj in out[name][phase].items():
                print(name,phase,metric,obj["comparisons"],obj["wins"],obj["ties"],
                      round(obj["accuracy"],4),obj.get("sign_flip_p"),obj["positive_leaves"])
