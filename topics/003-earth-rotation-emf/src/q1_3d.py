"""Illustration, no verdict: finite shell, cross arms and return lead as one closed loop at rest in a
uniform field E' = v x B (steady state, laboratory frame). Current conduction by finite elements.
Control: the same field acting in the shell only, as a Seebeck voltage would. Needs NGSolve."""
import json
from pathlib import Path

from netgen.occ import Axes, Box, Cylinder, Glue, OCCGeometry, Pnt, X, Z
from ngsolve import (CF, H1, BilinearForm, GridFunction, InnerProduct, Integrate, LinearForm, Mesh, SetNumThreads, TaskManager, dx, grad)

SetNumThreads(2)
a, b, L, d, r = .0061, .010, .30, .020, .001
shell = Cylinder(Pnt(0, 0, 0), Z, b, L) - Cylinder(Pnt(0, 0, 0), Z, a, L)
lead = Cylinder(Pnt(-d, 0, .005), Z, r, L - .01)
arms = [Cylinder(Pnt(-d, 0, z), X, r, d - .008) for z in (.0105, L - .0105)]
wire = (lead + arms[0] + arms[1]) - shell
shell.mat("shell"); wire.mat("wire")
wire.maxh = .0015
geo = OCCGeometry(Glue([shell, wire]))
E0 = 354 * 45e-6
out = {"field_V_per_m": E0, "cases": []}
for h, p in ((.006, 2), (.004, 2)):
    m = Mesh(geo.GenerateMesh(maxh=h)); m.Curve(2)
    s = m.MaterialCF({"shell": 2.07, "wire": 1e5})
    V = H1(m, order=p); u, w = V.TnT()
    A = BilinearForm(s * grad(u) * grad(w) * dx + 1e-9 * u * w * dx)
    with TaskManager():
        A.Assemble(); inv = A.mat.Inverse(V.FreeDofs(), inverse="sparsecholesky")
        for name, E in (("uniform, along the axis", CF((0, 0, E0))), ("uniform, oblique", CF((E0 / 2, E0 / 2, E0 / 2 ** .5))),
                        ("control: in the shell only", m.MaterialCF({"shell": CF((0, 0, E0)), "wire": CF((0, 0, 0))}))):
            f = LinearForm(s * InnerProduct(E, grad(w)) * dx).Assemble()
            g = GridFunction(V); g.vec.data = inv * f.vec
            J = s * (E - grad(g))
            I = Integrate(J[2] * dx("shell"), m) / L
            q = Integrate(InnerProduct(J, J) / s * dx, m)
            out["cases"].append({"mesh_mm": h * 1e3, "unknowns": V.ndof, "case": name, "mean_shell_current_A": I, "joule_heat_W": q})
for c in out["cases"]:
    print(c)
(Path(__file__).resolve().parents[1] / "results" / "q1_3d.json").write_text(json.dumps(out, indent=1) + "\n")
