"""Search. Usage: search.py scan | run <variant,...> <evaluations> | freeze <variant,...>
Every run is one JSON line file results/search/<variant>_<sink>_<seed>.json with all evaluations; reruns continue it."""
import json, sys, time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from variants import NAMES, S3_ALL, cost

RES = Path(__file__).resolve().parents[1] / "results"; DIR = RES / "search"; NP = 16


def load(name):
    p = RES / name
    return json.loads(p.read_text()) if p.exists() else None


def context(variant, sink):
    base = load("frozen.json")[f"S20_{sink}"]["u"] if variant == "S2n" else None
    s3 = None
    if variant == "S3":
        c = load("s3_scan.json")[sink]; s3 = (c["free"], c["fixed"])
    return base, s3


def de(f, n, seed, total, known):
    """Differential evolution, best/1/bin with dither; known values are replayed, so a run can be continued."""
    rng = np.random.default_rng(seed); X = (np.argsort(rng.random((n, NP)), axis=1).T + rng.random((NP, n))) / NP
    F, hist = [], []
    def val(x):
        i = len(hist); y = known[i] if i < len(known) else f(x); hist.append((list(map(float, x)), float(y))); return y
    F = np.array([val(x) for x in X])
    while len(hist) < total:
        for i in range(NP):
            if len(hist) >= total: break
            a, b = X[rng.choice(NP, 2, replace=False)]; w = rng.uniform(.5, .9); v = X[np.argmin(F)] + w * (a - b)
            v = np.where(v < 0, X[i] * rng.random(n), np.where(v > 1, 1 - (1 - X[i]) * rng.random(n), v))
            m = rng.random(n) < .8; m[rng.integers(n)] = True; t = np.where(m, v, X[i]); y = val(t)
            if y <= F[i]: X[i], F[i] = t, y
    return hist


def job(a):
    variant, sink, seed, total = a; p = DIR / f"{variant}_{sink}_{seed}.json"; old = json.loads(p.read_text())["f"] if p.exists() else []
    if len(old) >= total: return a, min(old), 0.
    base, s3 = context(variant, sink); n = 8 if variant == "S3" else len(NAMES[variant]); t = time.time()
    h = de(lambda u: cost(variant, u, sink, base, s3), n, seed, total, old)
    p.write_text(json.dumps(dict(variant=variant, sink=sink, seed=seed, u=[[round(q, 6) for q in x] for x, _ in h], f=[y for _, y in h])))
    return a, min(y for _, y in h), time.time() - t


def scan_job(a):
    sink, i, v = a; u = [1., .5, .35, .1, 1., 1., .5, 1., .35, 1., 1., 1., .5]
    if i is not None: u[i] = v
    return sink, i, v, cost("S3", u, sink, None, (S3_ALL, {}))


if __name__ == "__main__":
    DIR.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "scan":
        J = [(s, i, v) for s in "AB" for i in range(13) for v in (0., .25, .5, .75, 1.)]
        with Pool(4) as p: r = p.map(scan_job, J, chunksize=1)
        out = {}
        for s in "AB":
            q = {n: {v: c for ss, i, v, c in r if ss == s and i == k and c < 200} for k, n in enumerate(S3_ALL)}
            rng = {n: max(d.values()) - min(d.values()) for n, d in q.items()}; free = sorted(rng, key=rng.get, reverse=True)[:8]
            free = [n for n in S3_ALL if n in free]
            out[s] = dict(range_K=rng, values=q, free=free, fixed={n: min(d, key=d.get) for n, d in q.items() if n not in free})
            print(s, {k: round(v, 2) for k, v in rng.items()}, "\n  free", free, "fixed", out[s]["fixed"])
        (RES / "s3_scan.json").write_text(json.dumps(out, indent=1))
    elif sys.argv[1] == "run":
        J = [(v, s, k, int(sys.argv[3])) for k in range(1, 11) for v in sys.argv[2].split(",") for s in "AB"]
        with Pool(4) as p:
            for a, best, t in p.imap_unordered(job, J, chunksize=1): print(*a, f"best {best:.3f} time {t:.0f} s", flush=True)
    else:
        fr = load("frozen.json") or {}
        for v in sys.argv[2].split(","):
            for s in "AB":
                R = [json.loads((DIR / f"{v}_{s}_{k}.json").read_text()) for k in range(1, 11)]; b = [min(r["f"]) for r in R]; r = R[int(np.argmin(b))]
                fr[f"{v}_{s}"] = dict(u=r["u"][int(np.argmin(r["f"]))], hot=min(b), median=float(np.median(b)), range=[min(b), max(b)], evaluations=len(r["f"]), seed=r["seed"],
                                      gain_last_100=float(np.median([min(q["f"][:-100]) for q in R]) - np.median(b)))
                print(v, s, {k: q for k, q in fr[f"{v}_{s}"].items() if k != "u"})
        (RES / "frozen.json").write_text(json.dumps(fr, indent=1))
