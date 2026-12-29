"""Anchor: laminar flow between parallel plates, OpenFOAM against closed forms.

Half channel, gap 2 mm, 300 mm long, Re_Dh = 400, constant air properties. Compared at the outlet end:
friction (Fanning) f*Re_Dh = 24; Nusselt number on Dh = 2*gap: 8.235 (140/17) at uniform flux and 7.541 at uniform
wall temperature. Two meshes. Same solver, schemes and property model as the sinks.
Usage: anchor_plates.py <work dir> <output json>
"""
import json, os, re, subprocess, sys
from multiprocessing import Pool
import numpy as np

RHO, MU, CP, PR = 1.10, 1.95e-5, 1007., 0.706
K = MU * CP / PR
GAP, L, RE, TIN = 2e-3, 0.3, 400., 313.15
DH = 2 * GAP
U = RE * MU / (RHO * DH)
EXACT = {"f_Re": 24.0, "Nu_flux": 140 / 17, "Nu_temperature": 7.5407}


def head(cls, obj):
    return "FoamFile { version 2.0; format ascii; class %s; object %s; }\n" % (cls, obj)


def write(path, text, cls="dictionary"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write(head(cls, os.path.basename(path)) + text)


def numbers(path, patch=None):
    s = open(path).read()
    if patch:
        s = s[s.index("boundaryField"):]
        s = s[re.search(r"\n\s*%s\s" % patch, s).start():]
        s = s[:s.index("}")]
        m = re.search(r"\bvalue\s+(?:nonuniform List<\w+>\s*\d+\s*\(([^;]*)\)|uniform\s+([^;]+));", s, re.S)
    else:
        m = re.search(r"internalField\s+(?:nonuniform List<\w+>\s*\d+\s*\((.*?)\)\s*;|uniform\s+([^;]+);)", s, re.S)
    v = re.findall(r"[-+\d.eE]+", m.group(1) or m.group(2))
    return np.array(v, float)


def case(d, nx, ny, heating):
    os.makedirs(d, exist_ok=True)
    q = 200.0  # W/m2
    write(d + "/system/controlDict", "application chtMultiRegionSimpleFoam; startFrom startTime; startTime 0; stopAt endTime; endTime 500; deltaT 1; writeControl timeStep; writeInterval 500; writeFormat ascii; writePrecision 12; runTimeModifiable false;")
    top = "ddtSchemes { default steadyState; } gradSchemes { default Gauss linear; } divSchemes { default none; } laplacianSchemes { default Gauss linear corrected; } interpolationSchemes { default linear; } snGradSchemes { default corrected; }"
    write(d + "/system/fvSchemes", top)
    write(d + "/system/fvSolution", "PIMPLE { nOuterCorrectors 1; }")
    div = "divSchemes { default none; div(phi,U) bounded Gauss linearUpwind grad(U); div(phi,h) bounded Gauss linearUpwind grad(h); div(phi,K) bounded Gauss linear; div(((rho*nuEff)*dev2(T(grad(U))))) Gauss linear; }"
    write(d + "/system/air/fvSchemes", top.replace("divSchemes { default none; }", div))
    write(d + "/system/air/fvSolution", 'solvers { p_rgh { solver GAMG; smoother GaussSeidel; tolerance 1e-7; relTol 0.01; maxIter 50; } "(U|h)" { solver PBiCGStab; preconditioner DILU; tolerance 1e-13; relTol 0.01; } } SIMPLE { momentumPredictor yes; nNonOrthogonalCorrectors 0; frozenFlow false; } relaxationFactors { fields { p_rgh 0.3; rho 1; } equations { U 0.7; h 0.95; } }')
    w = 1e-3
    write(d + "/constant/air/polyMesh/blockMeshDict", f"""convertToMeters 1;
vertices ( (0 0 0) ({L} 0 0) ({L} {GAP/2} 0) (0 {GAP/2} 0) (0 0 {w}) ({L} 0 {w}) ({L} {GAP/2} {w}) (0 {GAP/2} {w}) );
blocks ( hex (0 1 2 3 4 5 6 7) ({nx} {ny} 1) simpleGrading (1 1 1) ); edges ( );
boundary ( inlet {{ type patch; faces ( (0 4 7 3) ); }} outlet {{ type patch; faces ( (1 2 6 5) ); }}
 wall {{ type wall; faces ( (0 1 5 4) ); }} mid {{ type symmetryPlane; faces ( (3 7 6 2) ); }} sides {{ type empty; faces ( (0 3 2 1) (4 5 6 7) ); }} );""")
    write(d + "/constant/regionProperties", "regions ( fluid (air) solid () );")
    write(d + "/constant/g", "dimensions [0 1 -2 0 0 0 0]; value (0 0 0);", "uniformDimensionedVectorField")
    write(d + "/constant/air/thermophysicalProperties", f"thermoType {{ type heRhoThermo; mixture pureMixture; transport const; thermo hConst; equationOfState rhoConst; specie specie; energy sensibleEnthalpy; }} mixture {{ specie {{ molWeight 28.9; }} equationOfState {{ rho {RHO}; }} thermodynamics {{ Cp {CP}; Hf 0; }} transport {{ mu {MU}; Pr {PR}; }} }}")
    write(d + "/constant/air/radiationProperties", "radiation off; radiationModel none;")
    write(d + "/constant/air/turbulenceProperties", "simulationType laminar;")
    tail = " mid { type symmetryPlane; } sides { type empty; } }"
    wall = f"type fixedGradient; gradient uniform {q/K};" if heating == "flux" else f"type fixedValue; value uniform {TIN+20};"
    write(d + "/0/air/U", f"dimensions [0 1 -1 0 0 0 0]; internalField uniform ({U} 0 0); boundaryField {{ inlet {{ type fixedValue; value uniform ({U} 0 0); }} outlet {{ type zeroGradient; }} wall {{ type noSlip; }}" + tail, "volVectorField")
    write(d + "/0/air/p", "dimensions [1 -1 -2 0 0 0 0]; internalField uniform 101325; boundaryField { inlet { type calculated; value uniform 101325; } outlet { type calculated; value uniform 101325; } wall { type calculated; value uniform 101325; }" + tail, "volScalarField")
    write(d + "/0/air/p_rgh", "dimensions [1 -1 -2 0 0 0 0]; internalField uniform 101325; boundaryField { inlet { type fixedFluxPressure; value uniform 101325; } outlet { type fixedValue; value uniform 101325; } wall { type fixedFluxPressure; value uniform 101325; }" + tail, "volScalarField")
    write(d + "/0/air/T", f"dimensions [0 0 0 1 0 0 0]; internalField uniform {TIN}; boundaryField {{ inlet {{ type fixedValue; value uniform {TIN}; }} outlet {{ type zeroGradient; }} wall {{ {wall} }}" + tail, "volScalarField")
    env = dict(os.environ, WM_PROJECT_DIR="/usr/share/openfoam")
    for i, cmd in enumerate((["blockMesh", "-region", "air", "-dict", "constant/air/polyMesh/blockMeshDict"], ["chtMultiRegionSimpleFoam"])):
        with open(f"{d}/log.{i}", "w") as fh:
            subprocess.run(cmd, cwd=d, env=env, stdout=fh, stderr=subprocess.STDOUT, check=True)
    t = d + "/500/air/"
    u = numbers(t + "U").reshape(-1, 3)[:, 0].reshape(ny, nx)
    p = numbers(t + "p_rgh").reshape(ny, nx).mean(0)
    T = numbers(t + "T").reshape(ny, nx)
    x = (np.arange(nx) + .5) * L / nx
    s = (x > .7 * L) & (x < .9 * L)
    f = -np.polyfit(x[s], p[s], 1)[0] * DH / (2 * RHO * U * U)
    Tb = (u * T).sum(0) / u.sum(0)
    dy = GAP / 2 / ny
    if heating == "flux":
        flux, Tw = np.full(nx, q), T[0] + q / K * dy / 2
    else:
        # flux from the bulk energy balance, so it does not rest on a wall gradient formula
        flux, Tw = np.gradient(Tb, x) * RHO * U * CP * GAP / 2, np.full(nx, TIN + 20.)
    nu = np.median((flux * DH / (K * (Tw - Tb)))[s])
    res = re.findall(r"Solving for (\w+), Initial residual = ([\d.e+-]+)", open(d + "/log.1").read())
    return {"f_Re": f * RE, "Nu_" + heating: nu, "last_initial_residuals": {a: float(b) for a, b in res[-5:]}}


if __name__ == "__main__":
    out = {"exact": EXACT, "Re_Dh": RE, "tolerance_percent": 2.0, "runs": []}
    jobs = [(f"{sys.argv[1]}/{h}_{ny}", nx, ny, h) for nx, ny in ((150, 10), (300, 20)) for h in ("flux", "temperature")]
    for (d, nx, ny, h), r in zip(jobs, Pool(4).starmap(case, jobs)):
        r["cells_over_half_gap"], r["cells_along"] = ny, nx
        r["error_percent"] = {k: 100 * (r[k] / EXACT[k] - 1) for k in EXACT if k in r}
        out["runs"].append(r)
    with open(sys.argv[2], "w") as fh:
        json.dump(out, fh, indent=1)
    for r in out["runs"]:
        print(r["cells_over_half_gap"], {k: round(v, 3) for k, v in r["error_percent"].items()}, r["last_initial_residuals"])
