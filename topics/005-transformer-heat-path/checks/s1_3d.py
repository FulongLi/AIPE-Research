"""Method check, not a result: harmonic 3-D field (GetDP, one eighth) of a generic slit metal
bobbin at the inner field null. Usage: s1_3d.py <workdir> [mesh factor] [sheet thickness mm] [start d mm]"""
import json
import subprocess
import sys
import time
from pathlib import Path

import gmsh
import numpy as np

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
fac = float(sys.argv[2]) if len(sys.argv) > 2 else 1.
ts = float(sys.argv[3]) * 1e-3 if len(sys.argv) > 3 else .5e-3
d0 = float(sys.argv[4]) * 1e-3 if len(sys.argv) > 4 else .5e-3
HX, HY = .011, .016                                   # half leg width and half core depth
ZW, ZY = .0219, .0332                                 # half window height, half core height
OL = .024                                             # inner face of the outer leg
HS = .0190                                            # half height of the sheet
SLIT = .0005                                          # half slit width at x = 0
WIND = [(.0016, .00421, 1), (.00441, .00814, -2), (.00834, .01095, 1)]
HWIND, NI = .0202, 180.7                              # half winding height, ampere-turns peak
SIG, F = 4.4e7, 1e5


def main():
    t0 = time.time()
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0)
    g = gmsh.model.occ
    R = .055

    def quarter(d):
        """First-quadrant area within distance d of the leg rectangle."""
        if d <= 0:
            return g.addRectangle(0, 0, 0, HX, HY)
        p = [g.addPoint(*q, 0) for q in ((0, 0), (HX + d, 0), (HX + d, HY), (HX, HY + d), (0, HY + d))]
        c = g.addPoint(HX, HY, 0)
        l = [g.addLine(p[0], p[1]), g.addLine(p[1], p[2]), g.addCircleArc(p[2], c, p[3]), g.addLine(p[3], p[4]), g.addLine(p[4], p[0])]
        return g.addPlaneSurface([g.addCurveLoop(l)])

    nl = max(2, round(4 / fac))
    radii = [0.] + list(d0 + ts * np.linspace(0, 1, nl + 1)) + [.0044, .0083, .0112, .0125]
    radii = sorted(set(np.round(radii, 9)))
    tools = [(2, quarter(d)) for d in radii]
    tools += [(2, g.addRectangle(OL, 0, 0, .03525 - OL, HY)), (2, g.addRectangle(0, HY, 0, SLIT, .0125)),
              (2, g.addRectangle(HX, 0, 0, .03525 - HX, HY)), (2, g.addRectangle(0, HY, 0, HX, .0125))]
    box = [(2, g.addRectangle(0, 0, 0, R, R))]
    g.fragment(box, tools); g.synchronize()
    fine = []
    for dim, tag in gmsh.model.getEntities(1):
        x, y, _ = gmsh.model.occ.getCenterOfMass(1, tag)
        lo = gmsh.model.getBoundingBox(1, tag)
        d = np.hypot(max(x - HX, 0), max(y - HY, 0))
        if x > HX - 1e-6 or y > HY - 1e-6:
            if d0 - 2e-4 < d < d0 + ts + 2e-4 and max(lo[3] - lo[0], lo[4] - lo[1]) > ts:
                fine.append(tag)
    f = gmsh.model.mesh.field
    a = f.add("Distance"); f.setNumbers(a, "CurvesList", fine); f.setNumber(a, "Sampling", 200)
    b = f.add("Threshold"); f.setNumber(b, "InField", a)
    for k, v in (("SizeMin", .8e-3 * fac), ("SizeMax", 6e-3 * fac), ("DistMin", .5e-3), ("DistMax", 2e-2)):
        f.setNumber(b, k, v)
    f.setAsBackgroundMesh(b)
    gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0)
    # bands around the leg: structured quadrilaterals, since first-order edge elements on long thin
    # triangles put false currents across the sheet
    dd = lambda x, y: np.hypot(max(x - HX, 0), max(y - HY, 0)) if (x > HX - 1e-7 or y > HY - 1e-7) else -1.
    for _, srf in gmsh.model.getEntities(2):
        cur = gmsh.model.getBoundary([(2, srf)], oriented=False)
        pts = {t for c in cur for _, t in gmsh.model.getBoundary([c], oriented=False)}
        q = [gmsh.model.getValue(0, t, []) for t in pts]
        ds = [dd(x, y) for x, y, _ in q]
        if len(pts) != 4 or min(ds) < -.5 or max(ds) > .01251:
            continue
        for _, c in cur:
            e = [dd(*gmsh.model.getValue(0, t, [])[:2]) for _, t in gmsh.model.getBoundary([(1, c)], oriented=False)]
            if abs(e[0] - e[1]) > 1e-7:
                w = abs(e[0] - e[1]); k = 1 if d0 - 1e-7 < min(e) and max(e) < d0 + ts + 1e-7 else max(1, round(w / .6e-3 / fac))
            else:
                k = max(1, round(gmsh.model.occ.getMass(1, c) / 1.6e-3 / fac))
                if gmsh.model.getType(1, c) == "Circle": k = max(k, 6)
            gmsh.model.mesh.setTransfiniteCurve(c, k + 1)
        gmsh.model.mesh.setTransfiniteSurface(srf); gmsh.model.mesh.setRecombine(2, srf)
    zs = [(0, .012, 4), (.012, .018, 5), (.018, HS, 5), (HS, .0202, 3), (.0202, ZW, 2), (ZW, ZY, 3), (ZY, .055, 4)]
    n = [max(1, round(k / fac)) for *_, k in zs]
    base = gmsh.model.getEntities(2)
    # triangles of the base are extruded by hand below, so that every region is assigned by position
    gmsh.model.mesh.generate(2)
    tags, xyz, _ = gmsh.model.mesh.getNodes()
    idx = {t: i for i, t in enumerate(tags)}; P = xyz.reshape(-1, 3)[:, :2]
    get = lambda ty, k: np.array([idx[t] for _, s in base for t in gmsh.model.mesh.getElementsByType(ty, s)[1]], int).reshape(-1, k)
    faces = [get(2, 3), get(3, 4)]
    used = np.unique(np.concatenate([q.ravel() for q in faces])); new = -np.ones(len(P), int); new[used] = np.arange(len(used))
    P = P[used]; faces = [new[q] for q in faces]
    gmsh.finalize()
    z = np.unique(np.concatenate([np.linspace(lo, hi, k + 1) for (lo, hi, _), k in zip(zs, n)]).round(9))
    N, L = len(P), len(z)
    el, bt, sides = [], [], []
    for tri, ty, tb in ((faces[0], 6, 2), (faces[1], 5, 3)):
        c = P[tri].mean(1)
        # distance from the nodes, not the centroid: on a coarse arc the centroid falls into the next layer
        dn = np.hypot(np.maximum(P[tri][:, :, 0] - HX, 0), np.maximum(P[tri][:, :, 1] - HY, 0)).mean(1)
        d = np.where((c[:, 0] < HX) & (c[:, 1] < HY), -1., dn)
        leg = d < 0; outer = (c[:, 0] > OL) & (c[:, 0] < .03525) & (c[:, 1] < HY); yoke = (c[:, 0] < .03525) & (c[:, 1] < HY)
        sheet = (d > d0) & (d < d0 + ts) & (c[:, 0] > SLIT)
        assert ty == 5 or not sheet.any(), "sheet must be hexahedra"
        for k in range(L - 1):
            zm = (z[k] + z[k + 1]) / 2
            reg = np.full(len(tri), 1)
            if zm < ZW: reg[leg | outer] = 2
            elif zm < ZY: reg[yoke] = 2
            if zm < HS:
                part = np.where(c[:, 1] < HY, 3, np.where(c[:, 0] < HX, 5, 4)); reg[sheet] = part[sheet]
            el += [(ty, r, *(t + k * N + 1), *(t + (k + 1) * N + 1)) for r, t in zip(reg, tri)]
        bt += [(tb, 10, *(t + (L - 1) * N + 1)) for t in tri]
        m = tri.shape[1]; sides += [tri[:, [q, (q + 1) % m]] for q in range(m)]
    # Dirichlet faces: x = 0, y = 0 and the outer box
    be = []
    edges = np.sort(np.vstack(sides), 1)
    u, cnt = np.unique(edges, axis=0, return_counts=True)
    for i, j in u[cnt == 1]:
        be += [(3, 10, i + k * N + 1, j + k * N + 1, j + (k + 1) * N + 1, i + (k + 1) * N + 1) for k in range(L - 1)]
    with open(out / "m.msh", "w") as h:
        h.write(f"$MeshFormat\n2.2 0 8\n$EndMeshFormat\n$Nodes\n{N * L}\n")
        for k in range(L):
            for i in range(N): h.write(f"{k * N + i + 1} {P[i, 0]:.10g} {P[i, 1]:.10g} {z[k]:.10g}\n")
        h.write(f"$EndNodes\n$Elements\n{len(el) + len(be) + len(bt)}\n"); q = 0
        for lst in (el, be, bt):
            for ty, r, *v in lst:
                q += 1; h.write(f"{q} {ty} 2 {r} {r} {' '.join(map(str, v))}\n")
        h.write("$EndElements\n")
    dist = f"Hypot[(X[]>{HX})?X[]-{HX}:0,(Y[]>{HY})?Y[]-{HY}:0]"
    T = "+".join(f"({s * NI / (2 * HWIND)})*(($1<{a})?1:(($1<{b})?({b}-$1)/({b - a}):0))" for a, b, s in WIND)
    pro = f"""
Group {{ Air=Region[1]; Core=Region[2]; ShA=Region[3]; ShB=Region[4]; ShC=Region[5]; Sh=Region[{{ShA,ShB,ShC}}];
 Dom=Region[{{Air,Core,Sh}}]; Sur=Region[10]; }}
Function {{ mu0=4e-7*Pi; nu[Region[{{Air,Sh}}]]=1/mu0; nu[Core]=1/(2000*mu0); sigma[Sh]={SIG}; sigma[Region[{{Air,Core}}]]=20;
 dist[]={dist}; tz[]={T}; Ts[]=Vector[0,0,(Z[]<{HWIND})?tz[dist[]]:0]; }}
Constraint {{ {{ Name a0; Case {{ {{ Region Sur; Value 0; }} }} }} }}
FunctionSpace {{ {{ Name Ha; Type Form1; BasisFunction {{ {{ Name se; NameOfCoef ae; Function BF_Edge; Support Region[{{Dom,Sur}}]; Entity EdgesOf[All]; }} }}
 Constraint {{ {{ NameOfCoef ae; EntityType EdgesOf; NameOfConstraint a0; }} }} }} }}
Jacobian {{ {{ Name V; Case {{ {{ Region Sur; Jacobian Sur; }} {{ Region All; Jacobian Vol; }} }} }} }}
Integration {{ {{ Name I; Case {{ {{ Type Gauss; Case {{ {{ GeoElement Prism; NumberOfPoints 21; }} {{ GeoElement Hexahedron; NumberOfPoints 34; }} }} }} }} }} }}
Formulation {{ {{ Name Mag; Type FemEquation; Quantity {{ {{ Name a; Type Local; NameOfSpace Ha; }} }}
 Equation {{ Galerkin {{ [nu[]*Dof{{d a}},{{d a}}]; In Dom; Jacobian V; Integration I; }}
  Galerkin {{ DtDof[sigma[]*Dof{{a}},{{a}}]; In Dom; Jacobian V; Integration I; }}
  Galerkin {{ [-Ts[],{{d a}}]; In Dom; Jacobian V; Integration I; }} }} }} }}
Resolution {{ {{ Name R; System {{ {{ Name S; NameOfFormulation Mag; Type ComplexValue; Frequency {F}; }} }} Operation {{ Generate[S]; Solve[S]; SaveSolution[S]; }} }} }}
PostProcessing {{ {{ Name P; NameOfFormulation Mag; Quantity {{
 {{ Name loss; Value {{ Integral {{ [4*sigma[]*SquNorm[2*Pi*{F}*{{a}}]]; In Dom; Jacobian V; Integration I; }} }} }}
 {{ Name en; Value {{ Integral {{ [4*nu[]*SquNorm[{{d a}}]/2]; In Dom; Jacobian V; Integration I; }} }} }} }} }} }}
PostOperation {{ {{ Name O; NameOfPostProcessing P; Operation {{
 Print[loss[ShA],OnGlobal,Format Table,File "a.txt"]; Print[loss[ShB],OnGlobal,Format Table,File "b.txt"]; Print[loss[ShC],OnGlobal,Format Table,File "c.txt"];
 Print[loss[Air],OnGlobal,Format Table,File "air.txt"]; Print[en[Dom],OnGlobal,Format Table,File "en.txt"]; }} }} }}
"""
    (out / "m.pro").write_text(pro)
    t1 = time.time()
    r = subprocess.run(["getdp", "m.pro", "-msh", "m.msh", "-solve", "R", "-pos", "O", "-cpu"], cwd=out, capture_output=True, text=True)
    (out / "log.txt").write_text(r.stdout + r.stderr)
    # eighth to whole: factor 8; peak phasors: factor 1/2 -> 4. "en" is the mean energy, L = 4 en / I_peak^2
    v = {k: float((out / f"{k}.txt").read_text().split()[1]) for k in ("a", "b", "c", "air", "en")}
    res = dict(cells=len(el), layers_through_sheet=nl, thickness_mm=ts * 1e3, d_mm=d0 * 1e3, loss_straight_W=v["a"], loss_corner_W=v["b"], loss_end_W=v["c"],
               loss_sheet_W=v["a"] + v["b"] + v["c"], loss_regularisation_W=v["air"],
               leakage_primary_uH=4 * v["en"] / 18.07 ** 2 * 1e6, sheet_cells=sum(e[1] in (3, 4, 5) for e in el), mesh_s=round(t1 - t0, 1), solve_s=round(time.time() - t1, 1))
    print(json.dumps(res)); (out / "res.json").write_text(json.dumps(res))


main()
