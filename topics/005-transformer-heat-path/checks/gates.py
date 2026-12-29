"""Gates G2 to G4. Usage: gates.py ; writes results/gates.json"""
import json, sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from variants import *

S3FULL = (S3_ALL, {})
MID = {"Bstar": (1., .5, .4, .2, .6, .5, 1., 1.), "S3": (1., .5, .4, .4, 1., 1., .5, 1., 0., 1., 1., 1., .5),
       "S3 with ceramic": (1., .5, .4, 0., 1., 1., .5, 1., .5, 1., 1., 1., .5)}

def timed(a):
    v, sink, seed = a; rng = np.random.default_rng(seed); t = time.time(); n = 0; out = []
    base = (1., .5, .35, 1., 1., 1., .5)
    while n < 6:
        u = rng.random(len(S3_ALL) if v == "S3" else len(NAMES[v])); out.append(cost(v, u, sink, base, S3FULL)); n += 1
    return v, sink, (time.time() - t) / n, out

if __name__ == "__main__":
    out = {"G2": {}, "G3": {}, "G4": {}}
    for v, u in MID.items():
        for sink in "AB":
            d = with_sink(make(v.split()[0], u, s3=S3FULL), sink, v); print(v, sink, "violation", violation(d))
            a = evaluate(d, sink); b = evaluate(d, sink, scale=.5, fscale=.75)
            la, lb = sum(a["loss"].values()), sum(b["loss"].values())
            ok = abs(a["hot"] - b["hot"]) < .3 and (abs(la - lb) < .05 or abs(la / lb - 1) < .03)
            out["G2"][f"{v}_{sink}"] = dict(hot=[a["hot"], b["hot"]], loss=[la, lb], passed=bool(ok)); print("G2", v, sink, out["G2"][f"{v}_{sink}"], "balance", round(a["balance"], 3), flush=True)
    for sink in "AB":
        b1 = evaluate(Design(k_comp=3.), sink, loss={}); g = evaluate(Design(k_comp=3.), sink, loss={}, ideal=True)
        out["G4"][sink] = dict(B1_hot=b1["hot"], limit=g["hot"], G=b1["hot"] - g["hot"], passed=bool(b1["hot"] - g["hot"] >= 3)); print("G4", sink, out["G4"][sink], flush=True)
    jobs = [(v, s, k) for k in (1, 2) for s in "AB" for v in ("B1", "Bstar", "S1", "S20", "S2n", "S3")]
    with Pool(4) as p: res = p.map(timed, jobs, chunksize=1)
    tot = 0.
    for v in ("B1", "Bstar", "S1", "S20", "S2n", "S3"):
        for s in "AB":
            t = float(np.mean([r[2] for r in res if r[:2] == (v, s)])); out["G3"][f"{v}_{s}"] = t; tot += t * 3000 * (2 if v in ("Bstar", "S3") else 1) / 3600 / 4
    out["G3"]["hours_at_300_evaluations"] = tot; out["G3"]["passed"] = tot < 15; print("G3", out["G3"])
    print({r[:2]: np.round(r[3], 1).tolist() for r in res[:12]})
    json.dump(out, open(Path(__file__).resolve().parents[1] / "results" / "gates.json", "w"), indent=1)
