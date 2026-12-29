"""Planning estimates for DESIGN.md. Not results: a four-node thermal network and
closed-form plate losses, standard library plus numpy, about one second.
Transformer: AIPE-Workflows df09ed6, examples/dab-10kw/results-linux/tasks/
magnetics-transformer-design (E 70/33/32, N87, 20:10, P-S-P litz)."""
import numpy as np

MU0 = 4e-7 * np.pi
HGT = 0.0404                                       # winding height, m
BUILD = [(.0016, .00421), (.00441, .00814), (.00834, .01095)]  # P, S, P from the leg, m
P = np.array([19.1, 9.29 * .1263 / .2949, 6.61, 9.29 * .1686 / .2949])  # core, P, S, P in W
A_CORE, A_END = .01585, .00423                     # exposed areas, m2 (published design)
per = lambda d: 2 * .022 + 2 * .032 + 2 * np.pi * d


def plate_loss(h_peak, t, sigma, f):
    """Eddy loss per face area of a plate in a parallel field, equal on both faces, W/m2."""
    delta = (np.pi * f * MU0 * sigma) ** -.5
    x = t / delta
    return h_peak ** 2 / (sigma * delta) * (np.sinh(x) - np.sin(x)) / (np.cosh(x) + np.cos(x))


def network(kp, k_air=.03, k_bob=.3, k_ins=.12, k_side=None, fins=0., h=40., packed=False, plate=0., p=P):
    """Hottest mid-build rise and floor, K, ambient 40 degC. k_side: filling between winding and
    outer legs. packed: turns touching (the AIPE tool's heat path) instead of spread over the window.
    plate: conductance of a 40 degC cold plate on the core, W/K."""
    hp, hs = (.0261008, .0372701) if packed else (HGT, HGT)
    T = np.array([75., 100., 100., 95.])
    for _ in range(80):
        hr = .9 * 5.67e-8 * ((T + 273.15) ** 2 + 313.15 ** 2) * (T + 273.15 + 313.15)
        G = np.zeros((4, 4))

        def link(i, j, g):
            G[i, i] += g; G[j, j] += g; G[i, j] -= g; G[j, i] -= g
        link(0, 1, hp / (.001305 / kp / per(.0016) + .0013 / k_bob / per(.00095) + .0003 / k_air / per(.00015)))
        for i in (0, 1):
            a, c = BUILD[i], BUILD[i + 1]
            link(i + 1, i + 2, min(hp, hs) * per(a[1]) / ((a[1] - a[0]) / 2 / kp + .0002 / k_ins + (c[1] - c[0]) / 2 / kp))
        if k_side:
            link(0, 3, 2 * .032 * hp / (.0013 / kp + .00205 / k_side))
        G[0, 0] += (h + hr[0]) * A_CORE + plate
        G[3, 3] += (h + hr[3]) * (A_END + fins)
        T = 40 + np.linalg.solve(G, p)
    # floor: every surface at one temperature, i.e. no internal resistance at all
    t = 80.
    for _ in range(80):
        hr = .9 * 5.67e-8 * ((t + 273.15) ** 2 + 313.15 ** 2) * (t + 273.15 + 313.15)
        t = 40 + p.sum() / ((A_CORE + A_END + fins) * (h + hr) + plate)
    return T.max() - 40, t - 40


def pack(fill, k_resin, k_cu=385.):
    """Transverse conductivity of parallel round copper strands in a resin (Maxwell/Hashin-Shtrikman), W/mK."""
    b = (k_cu - k_resin) / (k_cu + k_resin)
    return k_resin * (1 + fill * b) / (1 - fill * b)


if __name__ == "__main__":
    print("Transverse pack conductivity, W/mK, closed form; fit of doi 10.3390/en16217295 at resin 0.2 in brackets")
    for u in (.35, .4, .5, .6):
        print(f"  copper fill {u:.2f}: resin 0.2 {pack(u, .2):.2f} ({1.796 - 7.126 * u + 9.468 * u * u:.2f}); "
              f"air only {pack(u, .027):.2f}")
    print("Hottest mid-build rise and floor without internal resistance, K")
    for kp in (.35, pack(.4, .2), .9):
        for name, kw in (("dry", {}), ("potted, 1 W/mK", dict(k_air=1., k_ins=.3, k_side=1.)),
                         ("potted, 3 W/mK incl. bobbin", dict(k_air=3., k_bob=3., k_ins=3., k_side=3.)),
                         ("potted, 1 W/mK, 200 cm2 fins", dict(k_air=1., k_ins=.3, k_side=1., fins=.02))):
            r, f = network(kp, **kw)
            print(f"  pack {kp:4.2f} W/mK  {name:30s} {r:5.1f}  floor {f:5.1f}  gap {r - f:5.1f}")
    hot = np.array([21.152, 9.282 * .1263 / .2949, 6.619, 9.282 * .1686 / .2949])
    print("Against the AIPE tool (62.4 K mid-build): "
          f"spread turns, design losses {network(.8)[0]:.1f}; spread, losses at temperature {network(.8, p=hot)[0]:.1f}; "
          f"packed turns, losses at temperature {network(.8, p=hot, packed=True)[0]:.1f}")
    cp = 2000 * .0705 * .032
    print(f"Cold plate on one yoke face, {cp:.1f} W/K, potted; core taken as isothermal")
    for kp in (.35, pack(.4, .2), .9):
        for kf in (1., 3.):
            r, f = network(kp, k_air=kf, k_bob=.3 if kf < 2 else kf, k_ins=.3 if kf < 2 else kf, k_side=kf, plate=cp)
            print(f"  pack {kp:4.2f} W/mK, filling {kf:.0f}  {r:5.1f}  floor {f:5.1f}  gap {r - f:5.1f}")
    print("What is in play over potting at 3 W/mK, pack as it is, K: 'radial' = ideal filling, heat still crosses the other\n"
          "windings; 'led out' = the faces of every winding section at the floor temperature")
    for kp in (.35, pack(.4, .2), .9):
        for name, pl in (("air", 0.), ("cold plate", cp)):
            ideal = network(kp, k_air=1e4, k_bob=1e4, k_ins=1e4, k_side=1e4, plate=pl)[0]
            best = network(kp, k_air=3., k_bob=3., k_ins=3., k_side=3., plate=pl)[0]
            out = network(kp, plate=pl)[1] + 6.61 * .00373 / (8 * kp * .1474 * HGT)
            print(f"  pack {kp:4.2f} W/mK, {name:10s}  potted {best:5.1f}  radial {ideal:5.1f} (in play {best - ideal:3.1f})"
                  f"  led out {out:5.1f} (in play {best - out:3.1f})")
    print("The same with copper loss for spread turns (5.9 + 6.1 W, design/harmonics.py) and core loss of topic 001's table")
    table = lambda t: float(np.interp(t, (25, 50, 70, 90), (33.92, 24.96, 20.40, 18.2)))
    for name, pl in (("air", 0.), ("cold plate", cp)):
        tc = 70.
        for _ in range(30):
            q = np.array([table(tc), 5.9 * .1263 / .2949, 6.1, 5.9 * .1686 / .2949])
            best, floor = network(pack(.4, .2), k_air=3., k_bob=3., k_ins=3., k_side=3., plate=pl, p=q)
            tc = .5 * tc + .5 * (40 + floor)
        out = floor + 6.1 * .00373 / (8 * pack(.4, .2) * .1474 * HGT)
        print(f"  {name:10s} core about {tc:.0f} degC, {q[0]:.1f} W; potted {best:.1f} K, led out {out:.1f} K, in play {best - out:.1f} K")
    H = 10 * 18.07 / HGT
    area = HGT * (.137 + .158)
    print(f"Peak field at a P/S interface, fundamental: {H:.0f} A/m; two sheets, {area * 1e4:.0f} cm2 together")
    for name, s, k in (("copper, 100 degC", 4.4e7, 380), ("printed AlSi10Mg", 168 / (2.44e-8 * 293), 168)):
        for f in (1e5, 3e5):
            print(f"  {name}, {f / 1e3:.0f} kHz: " + ", ".join(
                f"{t * 1e3:.1f} mm {plate_loss(H, t, s, f) * area:.2f} W (k t {k * t * 1e3:.0f} mW/K)" for t in (1e-4, 2e-4, 4e-4, 8e-4)))
    print(f"Primary turns packed to 26.1 mm: field at the primary {10 * 18.07 / .0261:.0f} A/m, plate loss there x {(HGT / .0261) ** 2:.1f}")
    e0 = 8.854e-12
    for n, er, t in (("0.2 mm film, er 3.5", 3.5, 2e-4), ("0.7 mm alumina, er 9.8", 9.8, 7e-4)):
        print(f"  parallel-plate capacitance of both P/S interfaces, {n}: {e0 * er * area / t * 1e9:.2f} nF")
