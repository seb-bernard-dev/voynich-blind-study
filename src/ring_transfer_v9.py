"""Does the ordered row of S115 recur in either of two text bands on S129?"""
from itertools import product
import json

import numpy as np
from PIL import Image

if __package__:
    from . import ring_order_v9 as rings
else:
    import ring_order_v9 as rings


def paths(sim, length=17):
    """One matrix per candidate start and direction, with columns in reference order."""
    i = np.arange(len(sim))[:,None]
    k = np.arange(length)[None,:]
    return np.concatenate([sim[(i+sign*k) % len(sim)] for sign in (1,-1)])


def score_search(matrices, permutations):
    """Recompute the maximum over the full candidate pool for each reference order."""
    # A flattened one-hot permutation matrix computes the sums of selected entries.
    n = matrices.shape[-1]
    probes = np.eye(n, dtype=np.float32)[permutations].reshape(len(permutations), -1)
    features = matrices.reshape(len(matrices), -1).astype(np.float32)
    maxima = []
    winner = None
    for first in range(0,len(probes),250):
        scores = (probes[first:first+250] @ features.T)/n
        if first == 0:
            winner = int(scores[0].argmax())
        maxima.extend(scores.max(axis=1))
    return winner, np.array(maxima)


def search(bands, reference, permutations):
    segments, descriptors = [], []
    for (radius, band), sigma, distance in product(bands, (2,4), (10,16,24,28)):
        pt = rings.automatic_centers(band,sigma,distance)
        sim = rings.fingerprints(band,pt) @ reference.T
        segments.append(paths(sim))
        descriptors.extend((radius,sigma,distance,sign,i,pt) for sign in (1,-1) for i in range(len(pt)))
    winner, best = score_search(np.concatenate(segments), permutations)
    radius,sigma,distance,sign,i,pt = descriptors[winner]
    return dict(paths=len(descriptors),best=float(best[0]),null_median=float(np.median(best[1:])),
                null_q95=float(np.quantile(best[1:],.95)),trials=len(best)-1,
                upper_p=(1+int((best[1:]>=best[0]).sum()))/len(best),
                selected=dict(radius=radius, sigma=sigma, distance=distance, direction=sign,
                              band_groups=len(pt), indices=pt[(i+sign*np.arange(17))%len(pt)].tolist()))


def run():
    with Image.open(rings.SOURCE) as image:
        src = rings.unwrap(np.asarray(image,float).mean(2))
    with Image.open(rings.ROOT/"data/scans/S129.jpg") as image:
        target = np.asarray(image,float).mean(2)
    pt = rings.centers()
    offset = int((np.diff(pt, append=pt[0]+rings.N).argmax()+1)%len(pt))
    f = rings.fingerprints(src,pt)
    reference = np.roll(f, -offset, axis=0).reshape(4,17,-1).mean(0)
    rng = np.random.default_rng(12909)
    permutations = np.vstack([np.arange(17),rng.random((4999,17)).argsort(axis=1)])
    return dict(S129=search([(r,rings.unwrap(target,r,(908,908))) for r in (610,365)],
                            reference,permutations),
                source_control=search([(rings.R,src)],reference,permutations))


if __name__=="__main__":
    result = run()
    text = json.dumps(result, indent=2, allow_nan=False)
    print(text)
    (rings.OUT/"transfer.json").write_text(text+"\n")
