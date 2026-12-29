"""Variants of the pre-registration: unit parameters to designs, constraints, evaluation."""
from dataclasses import asdict, replace

import numpy as np

from field import added_loss
from model import DMAX, HWIND, HX, HY, TIF, ZW, Design, Heat, Phys, capacitance, layers, leakage

ROOM = ZW - HWIND - TIF
NOM = Phys()
C0, L0 = capacitance(Design(potted=False), NOM), leakage(Design(potted=False), NOM)


def opt(u, lo, hi, off=.2):
    """Thickness that may vanish: zero below `off`."""
    return 0. if u < off else lo + (u - off) / (1 - off) * (hi - lo)


lin = lambda u, lo, hi: lo + u * (hi - lo)
NAMES = {
    "B1": ("comp",),
    "Bstar": ("comp", "plate", "t_sheet", "place", "bend", "t_cer", "over_cer", "cov_end"),
    "S1": ("comp", "plate", "t_in", "t_out", "over_in", "over_out", "flange", "cov_metal"),
    "S20": ("comp", "plate", "t_cer", "over_cer", "cov_side", "cov_end", "foot"),
    "S2n": ("comp", "over_cer", "cov_side", "cov_end", "levels", "branches", "width", "length"),
}
S3_ALL = ("comp", "plate", "t_in", "t_out", "over_in", "over_out", "flange", "cov_metal", "t_cer", "over_cer", "cov_side", "cov_end", "foot")


def make(variant, u, base=None, s3=None):
    """Design of a unit vector. base: frozen S2-0 parameters for S2-n; s3: (free names, fixed values) for S3."""
    if variant == "S3":
        p = dict(s3[1]); p.update(zip(s3[0], u))
    else: p = dict(zip(NAMES[variant], u))
    kc = lin(p["comp"], .5, 3.); plate = opt(p.get("plate", 0.), .5e-3, 5e-3)
    if variant == "B1": return Design(k_comp=kc)
    if variant == "Bstar":
        t = opt(p["t_sheet"], .05e-3, 2e-3); nul = p["place"] < .5; b = p["bend"]; up = min(1., b / .3) * ROOM
        fl = nul and b > .3 and 0 < t <= ROOM
        return fit(Design(k_comp=kc, core_plate=plate, metal="sheet", t_in=t if nul else 0., t_out=t if nul else 0., t_gap=0. if nul else t,
                      over_in=up, over_out=up, over_gap=up, flange=t if fl else 0., flange_len=(b - .3) / .7 if fl else 0., cov_metal=p["cov_end"],
                      t_cer=opt(p["t_cer"], .5e-3, 2e-3), over_cer=p["over_cer"] * ROOM, cer_print=False, cov_corner=0., cov_end=p["cov_end"], al_block=True))
    if variant == "S2n":
        d0 = replace(make("S20", base), bob=1.3e-3); n = 1 + min(2, int(p["levels"] * 3)); br = lin(p["branches"], 2., 3.); w = lin(p["width"], .4, 1.); g = lin(p["length"], .5, 1.5)
        ln = g ** np.arange(n + 1); ln = ln / ln.sum(); f = (br * w) ** np.arange(n + 1); f = .95 * f / f.max()
        d = replace(d0, k_comp=kc, over_cer=p["over_cer"] * ROOM, cov_side=p["cov_side"], cov_corner=p["cov_end"], cov_end=p["cov_end"])
        m0 = slab_mass(d0) / _wet(d); full = HWIND * float((f * ln).sum()) + d.over_cer * f[0]
        tr = (m0 - .5e-3 * (HWIND + max(d.over_cer, d.foot))) / full
        if tr <= 1e-5: return None
        return fit(replace(d, t_cer=.5e-3, t_rib=float(tr), ribs=tuple(f), rib_len=tuple(ln)))
    d = Design(k_comp=kc, core_plate=plate, metal="print", al_block=True)
    if variant in ("S1", "S3"):
        d = replace(d, t_in=opt(p["t_in"], .5e-3, 2.5e-3), t_out=opt(p["t_out"], .5e-3, 2.5e-3), over_in=p["over_in"] * ROOM, over_out=p["over_out"] * ROOM,
                    flange=opt(p["flange"], .5e-3, 1.5e-3), flange_len=1., cov_metal=p["cov_metal"])
    if variant in ("S20", "S3"):
        d = replace(d, t_cer=opt(p["t_cer"], .5e-3, 2e-3), over_cer=p["over_cer"] * ROOM, cov_side=p["cov_side"], cov_corner=p["cov_end"], cov_end=p["cov_end"],
                    foot=opt(p["foot"], .5e-3, 1.5e-3))
        if d.t_cer == 0: d = replace(d, foot=0.)
    return fit(d)


def fit(d):
    """Shrink the optional parts by one common factor towards their smallest thickness until the build fits."""
    over = layers(d, NOM)[1] - DMAX
    if over <= 0: return d
    if d.t_in == 0:                                       # the plastic bobbin gives way first, down to 0.5 mm
        cut = min(over + 1e-9, d.bob - .5e-3); d = replace(d, bob=d.bob - cut); over -= cut
        if over <= 0: return d
    lo_m, lo_c = (.05e-3 if d.metal == "sheet" else .5e-3), .5e-3; g = lambda t, lo: max(0., t - lo)
    slack = g(d.t_in, lo_m) + g(d.t_out, lo_m) + 2 * g(d.t_gap, lo_m) + (0. if d.t_gap > 0 or d.ribs else 2 * g(d.t_cer, lo_c))
    if slack < over: return d
    k = 1 - (over + 1e-9) / slack; h = lambda t, lo: lo + k * (t - lo) if t > lo else t
    e = replace(d, t_in=h(d.t_in, lo_m), t_out=h(d.t_out, lo_m), t_gap=h(d.t_gap, lo_m), t_cer=h(d.t_cer, lo_c) if d.t_gap == 0 else d.t_cer)
    return replace(e, flange=max(e.t_in, e.t_out)) if d.metal == "sheet" and d.flange > 0 else e


def _wet(d): return d.cov_side * HY + d.cov_end * (HX + np.pi / 2 * 6e-3)
def slab_mass(d): return d.t_cer * (HWIND + max(d.over_cer, d.foot)) * _wet(d)      # foot reaches over the winding: same in S2-n


def with_sink(d, sink, variant): return replace(d, al_block=sink == "B" and variant not in ("B0", "B1"))


def violation(d):
    """Constraint excess, dimensionless; the build is checked first because the model needs it."""
    v = max(0., (layers(d, NOM)[1] - DMAX) / 1e-3)
    return v, max(0., capacitance(d, NOM) / C0 - 1) + max(0., abs(leakage(d, NOM) - L0) / 1.75e-6 - 1)


def evaluate(d, sink, ph=NOM, scale=1., fscale=1.5, loss=None, **kw):
    if loss is None: loss = added_loss(d, ph, scale=fscale)
    r = Heat(d, ph, sink, added=loss, scale=scale, **kw).solve(); r["loss"] = loss
    return r


def cost(variant, u, sink, base=None, s3=None):
    """Search objective: nominal hot spot in degC plus penalties; always finite."""
    d = make(variant, u, base, s3)
    if d is None: return 500.
    a, b = violation(d)
    if a > 0: return 300. + 50 * a
    r = evaluate(with_sink(d, sink, variant), sink)
    return r["hot"] + 100 * b + 2 * max(0., r["core_max"] - 110)
