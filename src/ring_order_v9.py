"""Check repeated visual sequences around S115 without token strings or alphabet labels."""
from itertools import product
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage, signal

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/v9/rings"
SOURCE = ROOT / "data/scans/S115.jpg"
N = 3072
CX, CY, R = 916, 772, 486
SEED = 11509


def centers():
    pts = [
        int(v) for line in (OUT/"centers.txt").read_text().splitlines()
        for v in line.partition("#")[0].split()]
    if not pts or pts != sorted(set(pts)) or min(pts) < 0 or max(pts) >= N:
        raise ValueError("Expected unique, increasing locations along the ring")
    return np.array(pts)


def unwrap(gray, radius=R, center=(CX, CY)):
    """Read a thin annular band, zero at the top, clockwise as seen on the scan."""
    t = 2*np.pi*np.arange(N)/N
    r = radius - np.arange(-50, 50)[:, None]
    return ndimage.map_coordinates(gray, [center[1]-r*np.cos(t), center[0]+r*np.sin(t)], order=1)


def fingerprints(band, points, threshold=14, blur=1.3):
    """Local ink profiles, centered on ink mass, at native scale."""
    contrast = ndimage.uniform_filter(band, size=(29, 41), mode="wrap")-band
    ink = np.clip((contrast[24:72]-threshold)/42, 0, 1)
    # Suppress long horizontal rules in the unrolled band.
    ink = np.maximum(ink-ndimage.grey_opening(ink, size=(1, 19)), 0.)
    gaps = np.diff(points, append=points[0]+N)
    y, x = np.mgrid[-26:26, -30:30]
    features = []
    for center, left, right in zip(points, np.roll(gaps, 1), gaps):
        # Midpoints with one sample excluded at each edge.
        pixel = (center+np.arange(-left//2+1, (right+1)//2-1)) % N
        tile = ndimage.gaussian_filter(ink[:, pixel], .7)
        if tile.sum() == 0:
            raise ValueError(f"No ink at {center}")
        cy, cx = ndimage.center_of_mass(tile)
        centered = ndimage.map_coordinates(tile, [cy+y, cx+x], order=1)
        f = ndimage.gaussian_filter(centered, blur).ravel()
        features.append(f/np.linalg.norm(f))
    return np.asarray(features)


def lag_scores(sim):
    n = len(sim)
    i = np.arange(n)
    return np.array([sim[i, (i+k) % n].mean() for k in range(1, n//2+1)])


def ranked_lags(sim):
    scores = lag_scores(sim)
    return [dict(lag=int(i+1), similarity=float(scores[i])) for i in np.argsort(-scores)]


def max_shuffle(sim, trials=9999, block=1):
    """In each permutation search every separation, including the half turn."""
    n = len(sim)
    if n % block:
        raise ValueError("Equal blocks required")
    rng = np.random.default_rng(SEED)
    best = np.zeros(trials)
    base = np.arange(n).reshape(-1, block)
    for start in range(0, trials, 200):
        size = min(200, trials-start)
        p = base[rng.random((size, n//block)).argsort(axis=1)].reshape(size, n)
        scores = [sim[p, np.roll(p, -k, axis=1)].mean(axis=1) for k in range(1, n//2+1)]
        best[start:start+size] = np.max(scores, axis=0)
    return dict(block=block, trials=trials, max_q95=float(np.quantile(best, .95)),
                adjusted={str(s["lag"]): (1+int(np.sum(best >= s["similarity"])))/(1+trials)
                          for s in ranked_lags(sim)[:2]})


def phase_check(sim, offset, width):
    """Compare common order with every relative circular start of four rows."""
    if len(sim) != 4*width:
        raise ValueError("Four equal runs required")
    rows = (np.arange(len(sim))+offset).reshape(4, width) % len(sim)
    phase = np.array([(0, *p) for p in product(range(width), repeat=3)])
    scores = np.zeros(len(phase))
    peaks = []
    for i in range(4):
        for j in range(i+1, 4):
            corr = np.array([sim[rows[i], np.roll(rows[j], -k)].mean() for k in range(width)])
            peaks.append(dict(rows=[i+1, j+1], offset=int(corr.argmax()), aligned=float(corr[0]),
                              best_alternative=float(corr[1:].max())))
            scores += corr[(phase[:, j]-phase[:, i]) % width]/6
    ranks = []
    for i in range(4):
        # For each hidden row, use the remaining three to predict its column.
        links = sim[rows[i]][:, np.delete(rows, i, axis=0)].mean(1)
        ranks.append((links >= np.diag(links)[:, None]).sum(1).tolist())
    return dict(total=len(scores), at_least_as_good=int(np.sum(scores >= scores[0])),
                aligned=float(scores[0]), next_best=float(scores[1:].max()), pairs=peaks,
                position_ranks=ranks, first=int(np.sum(np.array(ranks)==1)),
                top3=int(np.sum(np.array(ranks)<=3)))


def automatic_centers(band, sigma, distance):
    """Independent of manual centers. Local maxima separated by valleys, no target count."""
    z = ndimage.uniform_filter(band, size=(29, 41), mode="wrap")-band
    ink = np.clip((z[32:69]-16)/42, 0, 1)
    xs = ndimage.gaussian_filter1d(ink.sum(0), sigma, mode="wrap")
    peaks = signal.find_peaks(np.tile(xs, 3), distance=distance, prominence=.5)[0]
    peaks = peaks[(peaks >= N) & (peaks < 2*N)]-N
    cuts = np.array([l+np.argmin(np.tile(xs, 2)[l:r])
                     for l, r in zip(peaks, np.r_[peaks[1:],peaks[0]+N])])
    return np.sort(((cuts+np.r_[cuts[1:], cuts[0]+N])//2) % N)


def longest_gap(band, count):
    delta = ndimage.uniform_filter(band, size=(31, 41), mode="wrap")-band
    blank = (delta[34:66] > 22).sum(0) < count
    start = np.flatnonzero(blank & ~np.roll(blank, 1))
    end = np.flatnonzero(blank & ~np.roll(blank, -1))
    length, at = max((int(min((end-s) % N)+1), int(s)) for s in start)
    return dict(width=length, degrees=((at+(length-1)/2) % N)*360/N)


def run():
    with Image.open(SOURCE) as im:
        gray = np.asarray(im, float).mean(2)
    points = centers()
    band = unwrap(gray)
    f = fingerprints(band, points)
    sim = f @ f.T
    gaps = np.diff(points, append=points[0]+N)
    offset = int((gaps.argmax()+1) % len(points))
    width = len(points)//4
    degrees = ((np.roll(points, -width)-points) % N) * 360/N
    target = (points+N//4) % N
    distance = abs((target[:, None]-points+N//2) % N-N//2)
    nearest = distance.argmin(axis=1)
    ties = (distance == distance.min(axis=1, keepdims=True)).sum(axis=1)>1
    ordinal = (np.arange(len(points))+width) % len(points)
    info = dict(center=[CX, CY], radius=R, angular_samples=N, points=points.tolist(),
                offset=offset, max_gap=int(gaps.max()), median_gap=float(np.median(gaps)),
                shift_deg=[float(degrees.min()), float(degrees.max())],
                mean_deviation_deg=float(np.mean(np.abs(degrees-90))),
                quarter_turn=dict(similarity=float(sim[np.arange(len(points)), nearest].mean()),
                                  ties=int(ties.sum()),
                                  unambiguous_agreements=int(((nearest==ordinal)&~ties).sum())),
                scores=ranked_lags(sim), shuffles=[max_shuffle(sim, block=b) for b in (1, 4)],
                alignment=phase_check(sim, offset, width))
    info["band_gaps"] = {str(r): [longest_gap(unwrap(gray,r), c) for c in (2,3,4)]
                         for r in (590,486,381,296)}
    info["measurement_variants"] = []
    for dx, dy, dr, cutoff, blur in [(3,0,0,14,1.3), (-3,0,0,14,1.3),
                                     (0,3,0,14,1.3), (0,-3,0,14,1.3),
                                     (0,0,-3,14,1.3), (0,0,3,14,1.3),
                                     (0,0,0,10,1.), (0,0,0,18,1.6)]:
        variant = fingerprints(unwrap(gray,R+dr,(CX+dx,CY+dy)),points,cutoff,blur)
        info["measurement_variants"].append(dict(dx=dx,dy=dy,dr=dr,cutoff=cutoff,blur=blur,
                                                 top=ranked_lags(variant @ variant.T)[:2]))
    info["automatic"] = []
    for sigma, distance in product(range(2,7), range(20,33,2)):
        pt = automatic_centers(band, sigma, distance)
        af = fingerprints(band, pt)
        scores = ranked_lags(af @ af.T)
        info["automatic"].append(dict(sigma=sigma, distance=distance, count=len(pt),
                                      points=pt.tolist(), top=scores[:3]))
    return info


def export(info):
    (OUT/"results.json").write_text(json.dumps(info, indent=2, allow_nan=False)+"\n")
    # The viewer uses scan coordinates directly, independent of any server.
    subset = {k:info[k] for k in ("center","radius","angular_samples","points","offset",
                                  "scores","alignment")}
    (OUT/"viewer.js").write_text("const ringStudy = "+json.dumps(subset, separators=(",",":"))+";\n")


if __name__ == "__main__":
    result = run()
    export(result)
    print(json.dumps({k:v for k,v in result.items() if k not in ("points","scores","automatic",
                                                                  "measurement_variants")},indent=2))
    print(result["scores"][:4])
    print("automatic counts", sorted(a["count"] for a in result["automatic"]))
    print("automatic top lags", sorted(a["top"][0]["lag"] for a in result["automatic"]))
