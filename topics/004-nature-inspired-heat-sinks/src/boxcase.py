"""Conjugate OpenFOAM cases for shapes made of boxes: rectilinear grid, one air and one metal region.

The grid is given by its node positions; a cell map says 0 empty, 1 air, 2 metal. Both region meshes are written directly,
coupled by mapped patches. Conjugate steady solver chtMultiRegionSimpleFoam, constant properties, laminar or k-omega SST.
"""
import json, os, re, subprocess, time
import numpy as np

ENV = dict(os.environ, WM_PROJECT_DIR="/usr/share/openfoam", OMPI_ALLOW_RUN_AS_ROOT="1", OMPI_ALLOW_RUN_AS_ROOT_CONFIRM="1")
AIR = dict(rho=1.10, mu=1.95e-5, cp=1007., pr=0.706)


def spaced(a, b, first, last, big, ratio=1.3):
    """Nodes from a to b: cells grow from `first` and from `last` (None: free end) by `ratio` up to `big`."""
    L = b - a
    left, right = [], []
    dl = first if first else big
    dr = last if last else big
    while sum(left) + sum(right) < L:
        if dl <= dr:
            left.append(dl); dl = min(dl * ratio, big)
        else:
            right.append(dr); dr = min(dr * ratio, big)
    w = np.array(left + right[::-1])
    return a + np.r_[0, np.cumsum(w)] * L / w.sum()


def join(*parts):
    out = list(parts[0])
    for p in parts[1:]:
        out += list(p[1:])
    return np.array(out)


def wr(path, cls, body, obj=None, loc=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write("FoamFile { version 2.0; format ascii; class %s; %s object %s; }\n" % (cls, f'location "{loc}";' if loc else "", obj or os.path.basename(path)))
        fh.write(body)


def region_mesh(case, name, other, x, y, z, cell, kind, outer):
    """Write polyMesh of the cells with cell == kind. outer(axis, side, neighbour kind or None) -> patch name."""
    n = np.array(cell.shape)
    ids = -np.ones(cell.shape, int); sel = cell == kind; ids[sel] = np.arange(sel.sum())
    # cells are numbered with x running slowest, which keeps slices along the flow together
    X, Y, Z = np.meshgrid(np.arange(n[0] + 1), np.arange(n[1] + 1), np.arange(n[2] + 1), indexing="ij")
    pid = np.arange(X.size).reshape(X.shape)
    ow, ne, fc, bnd = [], [], [], {}
    offs = {0: [(0, 0, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1)], 1: [(0, 0, 0), (0, 0, 1), (1, 0, 1), (1, 0, 0)], 2: [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)]}
    for ax in range(3):
        pad = [(0, 0)] * 3; pad[ax] = (1, 1)
        c = np.pad(cell, pad, constant_values=-1); i = np.pad(ids, pad, constant_values=-1)
        lo = [slice(None)] * 3; hi = [slice(None)] * 3; lo[ax] = slice(0, -1); hi[ax] = slice(1, None)
        cl, ch, il, ih = c[tuple(lo)], c[tuple(hi)], i[tuple(lo)], i[tuple(hi)]
        def quad(m):
            q = np.argwhere(m)
            return np.stack([pid[q[:, 0] + o[0], q[:, 1] + o[1], q[:, 2] + o[2]] for o in offs[ax]], 1)
        m = (cl == kind) & (ch == kind)
        ow.append(il[m]); ne.append(ih[m]); fc.append(quad(m))
        for side, a, b, ia in ((1, cl, ch, il), (0, ch, cl, ih)):
            m0 = (a == kind) & (b != kind)
            for nb in np.unique(b[m0]):
                m = m0 & (b == nb)
                pat = f"{name}_to_{other}" if nb == (3 - kind) else outer(ax, side, None if nb == -1 else 0)
                q = quad(m); q = q if side else q[:, ::-1]; own = ia[m]
                if isinstance(pat, tuple):  # (name where true, name where false, test on face centre x, y)
                    g = np.argwhere(m); on = pat[2]((x[g[:, 0]] + x[g[:, 0] + 1]) / 2, (y[g[:, 1]] + y[g[:, 1] + 1]) / 2)
                    for nm, w in ((pat[0], on), (pat[1], ~on)):
                        if w.any():
                            bnd.setdefault(nm, []).append((own[w], q[w]))
                else:
                    bnd.setdefault(pat, []).append((own, q))
    ow, ne, fc = np.concatenate(ow), np.concatenate(ne), np.concatenate(fc)
    o = np.lexsort((ne, ow)); ow, ne, fc = ow[o], ne[o], fc[o]
    names = sorted(bnd); start = len(ow); table = []
    for p in names:
        a = np.concatenate([q[0] for q in bnd[p]]); f = np.concatenate([q[1] for q in bnd[p]])
        k = np.argsort(a, kind="stable"); ow = np.r_[ow, a[k]]; fc = np.r_[fc, f[k]]
        table.append((p, len(a), start)); start += len(a)
    used, inv = np.unique(fc, return_inverse=True); fc = inv.reshape(-1, 4)
    pts = np.stack([x[X.ravel()[used]], y[Y.ravel()[used]], z[Z.ravel()[used]]], 1)
    d = f"{case}/constant/{name}/polyMesh/"; loc = f"constant/{name}/polyMesh"
    wr(d + "points", "vectorField", f"{len(pts)}\n(\n" + "\n".join("(%.9g %.9g %.9g)" % tuple(p) for p in pts) + "\n)\n", loc=loc)
    wr(d + "faces", "faceList", f"{len(fc)}\n(\n" + "\n".join("4(%d %d %d %d)" % tuple(f) for f in fc) + "\n)\n", loc=loc)
    wr(d + "owner", "labelList", f"{len(ow)}\n(\n" + "\n".join(map(str, ow)) + "\n)\n", loc=loc)
    wr(d + "neighbour", "labelList", f"{len(ne)}\n(\n" + "\n".join(map(str, ne)) + "\n)\n", loc=loc)
    body = f"{len(names)}\n(\n"
    for p, nf, st in table:
        t = "wall"
        extra = ""
        if p.startswith("sym"):
            t = "symmetryPlane"
        elif p in ("inlet", "outlet"):
            t = "patch"
        elif p == f"{name}_to_{other}":
            t = "mappedWall"; extra = f"sampleMode nearestPatchFace; sampleRegion {other}; samplePatch {other}_to_{name}; offsetMode uniform; offset (0 0 0);"
        body += f"{p} {{ type {t}; nFaces {nf}; startFace {st}; {extra} }}\n"
    wr(d + "boundary", "polyBoundaryMesh", body + ")\n", loc=loc)
    P = pts[fc[len(ne):]]
    S = np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1]) / 2
    np.savez(f"{case}/geometry_{name}.npz", first=len(ne), area=np.linalg.norm(S, axis=1), centre=P.mean(1), owner=ow[len(ne):], cells=np.argwhere(sel), names=np.array(names),
             start=np.array([q[2] for q in table]), size=np.array([q[1] for q in table]))
    return names, int(sel.sum())


def write_case(case, x, y, z, cell, outer, U, Tin, air, k_metal, heat_flux, turb=None, iters=1500, procs=4, init=None):
    """heat_flux in W/m2 on metal patch 'heated'. turb: None or (k, omega) at the inlet. init: {(region, field): text}."""
    pa, na = region_mesh(case, "air", "metal", x, y, z, cell, 1, outer)
    pm, nm = region_mesh(case, "metal", "air", x, y, z, cell, 2, outer)
    hd = "dictionary"
    wr(case + "/system/controlDict", hd, f"application chtMultiRegionSimpleFoam; startFrom latestTime; startTime 0; stopAt endTime; endTime {iters}; deltaT 1; writeControl timeStep; writeInterval 100; purgeWrite 0; writeFormat binary; writePrecision 10; runTimeModifiable true;")
    lap = "laplacianSchemes { default Gauss linear corrected; } interpolationSchemes { default linear; } snGradSchemes { default corrected; }"
    sch = "ddtSchemes { default steadyState; } gradSchemes { default Gauss linear; } divSchemes { default none; %s } " + lap + " wallDist { method meshWave; }"
    div = "div(phi,U) bounded Gauss linearUpwind grad(U); div(phi,h) bounded Gauss linearUpwind grad(h); div(phi,K) bounded Gauss linear; div(phi,k) bounded Gauss upwind; div(phi,omega) bounded Gauss upwind; div(((rho*nuEff)*dev2(T(grad(U))))) Gauss linear;"
    wr(case + "/system/fvSchemes", hd, sch % ""); wr(case + "/system/air/fvSchemes", hd, sch % div); wr(case + "/system/metal/fvSchemes", hd, sch % "")
    wr(case + "/system/fvSolution", hd, "PIMPLE { nOuterCorrectors 1; }")
    wr(case + "/system/air/fvSolution", hd, 'solvers { p_rgh { solver GAMG; smoother DICGaussSeidel; tolerance 1e-8; relTol 0.02; maxIter 40; } "(U|h|k|omega)" { solver PBiCGStab; preconditioner DILU; tolerance 1e-11; relTol 0.05; } } SIMPLE { momentumPredictor yes; nNonOrthogonalCorrectors 0; frozenFlow false; pRefCell 0; pRefValue 101325; } relaxationFactors { fields { p_rgh 0.3; rho 1; } equations { U 0.7; h 0.97; k 0.6; omega 0.6; } }')
    wr(case + "/system/metal/fvSolution", hd, "solvers { h { solver PCG; preconditioner DIC; tolerance 1e-11; relTol 0.01; maxIter 400; } } SIMPLE { nNonOrthogonalCorrectors 0; } relaxationFactors { equations { h 1; } }")
    dec = f"numberOfSubdomains {procs}; method simple; simpleCoeffs {{ n ({procs} 1 1); delta 0.001; }}"
    for r in ("", "air/", "metal/"):
        wr(case + f"/system/{r}decomposeParDict", hd, dec)
    wr(case + "/constant/regionProperties", hd, "regions ( fluid (air) solid (metal) );")
    wr(case + "/constant/g", "uniformDimensionedVectorField", "dimensions [0 1 -2 0 0 0 0]; value (0 0 0);")
    wr(case + "/constant/air/thermophysicalProperties", hd, f"thermoType {{ type heRhoThermo; mixture pureMixture; transport const; thermo hConst; equationOfState rhoConst; specie specie; energy sensibleEnthalpy; }} mixture {{ specie {{ molWeight 28.9; }} equationOfState {{ rho {air['rho']}; }} thermodynamics {{ Cp {air['cp']}; Hf 0; }} transport {{ mu {air['mu']}; Pr {air['pr']}; }} }}")
    wr(case + "/constant/metal/thermophysicalProperties", hd, f"thermoType {{ type heSolidThermo; mixture pureMixture; transport constIso; thermo hConst; equationOfState rhoConst; specie specie; energy sensibleEnthalpy; }} mixture {{ specie {{ molWeight 27; }} equationOfState {{ rho 2700; }} thermodynamics {{ Cp 900; Hf 0; }} transport {{ kappa {k_metal}; }} }}")
    for r in ("air", "metal"):
        wr(case + f"/constant/{r}/radiationProperties", hd, "radiation off; radiationModel none;")
    wr(case + "/constant/air/turbulenceProperties", hd, "simulationType laminar;" if not turb else "simulationType RAS; RAS { RASModel kOmegaSST; turbulence on; printCoeffs off; }")

    def field(region, f, cls, dim, ini, rule, patches):
        b = "".join(f"{p} {{ {'type symmetryPlane;' if p.startswith('sym') else rule(p)} }}\n" for p in patches)
        wr(f"{case}/0/{region}/{f}", cls, f"dimensions {dim}; internalField uniform {ini}; boundaryField {{\n{b}}}")
    zg = "type zeroGradient;"
    fv = lambda v: f"type fixedValue; value uniform {v};"
    cpl = lambda m: f"type compressible::turbulentTemperatureCoupledBaffleMixed; Tnbr T; kappaMethod {m}; value uniform {Tin};"
    vs, vv = "volScalarField", "volVectorField"
    field("air", "U", vv, "[0 1 -1 0 0 0 0]", f"({U} 0 0)", lambda p: fv(f"({U} 0 0)") if p == "inlet" else f"type inletOutlet; inletValue uniform (0 0 0); value uniform ({U} 0 0);" if p == "outlet" else "type noSlip;", pa)
    field("air", "p", vs, "[1 -1 -2 0 0 0 0]", 101325, lambda p: "type calculated; value uniform 101325;", pa)
    field("air", "p_rgh", vs, "[1 -1 -2 0 0 0 0]", 101325, lambda p: fv(101325) if p == "outlet" else "type fixedFluxPressure; value uniform 101325;", pa)
    field("air", "T", vs, "[0 0 0 1 0 0 0]", Tin, lambda p: fv(Tin) if p == "inlet" else f"type inletOutlet; inletValue uniform {Tin}; value uniform {Tin};" if p == "outlet" else cpl("fluidThermo") if "_to_" in p else zg, pa)
    if turb:
        field("air", "k", vs, "[0 2 -2 0 0 0 0]", turb[0], lambda p: fv(turb[0]) if p == "inlet" else zg if p == "outlet" else fv(1e-12), pa)
        field("air", "omega", vs, "[0 0 -1 0 0 0 0]", turb[1], lambda p: fv(turb[1]) if p == "inlet" else zg if p == "outlet" else f"type omegaWallFunction; value uniform {turb[1]};", pa)
        field("air", "nut", vs, "[0 2 -1 0 0 0 0]", 0, lambda p: "type calculated; value uniform 0;" if p in ("inlet", "outlet") else "type nutLowReWallFunction; value uniform 0;", pa)
        field("air", "alphat", vs, "[1 -1 -1 0 0 0 0]", 0, lambda p: "type calculated; value uniform 0;", pa)
    area = lambda p: p == "heated"
    field("metal", "T", vs, "[0 0 0 1 0 0 0]", Tin + 25, lambda p: f"type externalWallHeatFluxTemperature; mode flux; q uniform {heat_flux}; kappaMethod solidThermo; value uniform {Tin+25};" if area(p) else cpl("solidThermo") if "_to_" in p else zg, pm)
    field("metal", "p", vs, "[1 -1 -2 0 0 0 0]", 101325, lambda p: "type calculated; value uniform 101325;", pm)
    return {"air_cells": na, "metal_cells": nm}


def run(case, procs=4, limit=None):
    """Decompose if needed and run; a stopped case goes on from its last stored step."""
    if not os.path.isdir(case + "/processor0"):
        with open(case + "/log.decompose", "w") as fh:
            subprocess.run(["decomposePar", "-allRegions"], cwd=case, env=ENV, stdout=fh, stderr=subprocess.STDOUT, check=True)
    with open(case + "/log.run", "a") as fh:
        t0 = time.time()
        p = subprocess.run(["mpirun", "--bind-to", "none", "-np", str(procs), "chtMultiRegionSimpleFoam", "-parallel"], cwd=case, env=ENV, stdout=fh, stderr=subprocess.STDOUT, timeout=limit)
    return p.returncode, time.time() - t0


def _list(buf, at, dtype, comp=1):
    """Values of the binary list whose "N(" starts at or after `at`."""
    m = re.compile(rb"(\d+)\s*\(").search(buf, at)
    n = int(m[1])
    a = np.frombuffer(buf, dtype, n * comp, m.end())
    return a.reshape(n, comp) if comp > 1 else a


def patch_values(case, step, region, field, patch, comp=1):
    """Values on all faces of a global patch, put together from the processor directories."""
    g = np.load(f"{case}/geometry_{region}.npz")
    k = list(g["names"]).index(patch)
    out = np.full((g["size"][k], comp) if comp > 1 else g["size"][k], np.nan)
    for d in sorted(q for q in os.listdir(case) if q.startswith("processor")):
        bt = open(f"{case}/{d}/constant/{region}/polyMesh/boundary").read()
        m = re.search(r"\b%s\s*\{(.*?)\}" % re.escape(patch), bt, re.S)
        if not m:
            continue
        n = int(re.search(r"nFaces\s+(\d+)", m[1])[1]); st = int(re.search(r"startFace\s+(\d+)", m[1])[1])
        if n == 0:
            continue
        b = open(f"{case}/{d}/constant/{region}/polyMesh/faceProcAddressing", "rb").read()
        glob = abs(_list(b, b.index(b"faceProcAddressing;"), "<i4")[st:st + n]) - 1 - g["start"][k]
        b = open(f"{case}/{d}/{step}/{region}/{field}", "rb").read()
        at = re.compile(rb"\n\s*%s\s*\n?\s*\{" % re.escape(patch).encode()).search(b, b.index(b"boundaryField")).end()
        v = re.compile(rb"\bvalue\s+(nonuniform|uniform)").search(b, at)
        if b"\n    }" in b[at:v.start()]:
            raise ValueError(f"{field} has no value on {patch}")
        if v[1] == b"uniform":
            out[glob] = np.array(re.compile(rb"[-+\d.eE]+").findall(b[v.end():b.index(b";", v.end())]), float)
        else:
            out[glob] = _list(b, v.end(), "<f8", comp)
    return out, g["area"][g["start"][k] - g["first"]:][:g["size"][k]], g["centre"][g["start"][k] - g["first"]:][:g["size"][k]]


def cell_values(case, step, region, field, comp=1):
    """Cell values in global order (the order of geometry_<region>.npz 'cells')."""
    n = len(np.load(f"{case}/geometry_{region}.npz")["cells"])
    out = np.full((n, comp) if comp > 1 else n, np.nan)
    for d in sorted(q for q in os.listdir(case) if q.startswith("processor")):
        b = open(f"{case}/{d}/constant/{region}/polyMesh/cellProcAddressing", "rb").read()
        glob = _list(b, b.index(b"cellProcAddressing;"), "<i4")
        b = open(f"{case}/{d}/{step}/{region}/{field}", "rb").read()
        if len(glob):
            out[glob] = _list(b, b.index(b"internalField"), "<f8", comp)
    return out


def steps(case):
    return sorted((int(t) for t in os.listdir(case + "/processor0") if t.isdigit() and int(t) > 0))


def history(case, rows=None):
    """Iteration, mean temperature of the heated face, inlet static pressure above outlet, bulk outlet temperature."""
    out = []
    for t in steps(case):
        T, a, _ = patch_values(case, t, "metal", "T", "heated"); Tb = (T * a).sum() / a.sum()
        p, a, _ = patch_values(case, t, "air", "p_rgh", "inlet"); dp = (p * a).sum() / a.sum() - 101325
        T, a, _ = patch_values(case, t, "air", "T", "outlet"); u, _, _ = patch_values(case, t, "air", "U", "outlet", 3)
        out.append([t, Tb, dp, (T * a * u[:, 0]).sum() / (a * u[:, 0]).sum()])
    return np.array(out)
