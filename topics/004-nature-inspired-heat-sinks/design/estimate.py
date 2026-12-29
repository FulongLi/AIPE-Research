"""Planning estimate only (no result): plate fins at equal air power, from the
correlations of AIPE-Thermal-Design. Usage: estimate.py <path to that repo> ; about 40 s on 4 cores."""
import csv, sys
from multiprocessing import Pool
sys.path.insert(0, sys.argv[1] + "/src")
from aipe_thermal.heatsink import model as m
from scipy.optimize import brentq, differential_evolution

P = 4 * 17.446227058701883  # W, examples/dab-10kw/stage-a-forced-secondary.json
SRC = [m.HeatSource(area=3.2e-4, power=P / 4, name=str(i)) for i in range(4)]


def ev(t, b, tb, k, air_power=None, q=None):
    s = m.PlateFinHeatSink(.1, .1, .046 - tb, t, b, tb, m.Material("x", k, 2700.))
    f = lambda v: m.evaluate(s, m.OperatingPoint(40., "forced", heat_W=P, volumetric_flow=v, sources=SRC))
    if q is None:
        def g(v):
            r = f(v)
            return r.volumetric_flow * r.pressure_drop_Pa - air_power
        q = brentq(g, 1e-3, 6e-2, xtol=1e-6)
    return f(q)


REF = ev(.0015, .003, .006, 209., q=.0128179)
PF = REF.volumetric_flow * REF.pressure_drop_Pa
PRINT = "wall>=1.0 gap>=1.2"
CASES = [("extruded, k 209, wall>=1.0 gap>=2.0", 209., .001, .002, 1.),
         ("fine fins (bonded or skived), k 209, wall>=0.5 gap>=1.0", 209., .0005, .001, 1.)]
# printed AlSi10Mg as built, stress relieved, hardened: doi 10.1038/s41598-021-85047-2, table 2
CASES += [(f"printed, k {k}, {PRINT}", float(k), .001, .0012, 1.) for k in (124, 168, 183)]
CASES += [("printed, k 168, wall>=0.8 gap>=1.2", 168., .0008, .0012, 1.)]
CASES += [(f"printed, k 168, {PRINT}, air power x {f:.2f}", 168., .001, .0012, f) for f in (1 / 3, 3.)]
CASES += [(f"perfect conductor, {PRINT}", 1e6, .001, .0012, 1.)]


def run(c):
    name, k, tmin, bmin, fp = c

    def cost(x):
        try:
            return ev(*x, k, PF * fp).r_total
        except ValueError:
            return 9.
    o = differential_evolution(cost, [(tmin, .004), (bmin, .006), (.002, .012)], seed=1, maxiter=25, popsize=8, polish=False)
    return name, o.x, ev(*o.x, k, PF * fp)


if __name__ == "__main__":
    rows = [("AIPE reference sink, k 209", (.0015, .003, .006), REF)] + Pool(4).map(run, CASES)
    w = csv.writer(sys.stdout)
    w.writerow("case,fin_mm,gap_mm,base_mm,R_sink_K_per_W,R_convective,R_base_and_spreading,flow_L_per_s,dp_Pa,air_power_W,Re_Dh,mass_g,air_heating_K_per_W".split(","))
    for n, x, r in rows:
        w.writerow([n] + [f"{v*1e3:.2f}" for v in x] + [f"{r.r_total:.4f}", f"{r.r_convective:.4f}", f"{r.r_total-r.r_convective:.4f}",
                   f"{r.volumetric_flow*1e3:.2f}", f"{r.pressure_drop_Pa:.1f}", f"{r.volumetric_flow*r.pressure_drop_Pa:.3f}", f"{r.reynolds_dh:.0f}", f"{r.mass_kg*1e3:.0f}", f"{1/(1.10*1007*r.volumetric_flow):.4f}"])
    # gap lost to printing, per wall: the printed optimum as drawn, and a new optimum that knows the loss.
    # The lost gap is filled with matter that blocks air but carries no heat; mass is that of the drawn fins.
    def lossy(x, loss):
        r = ev(x[0] + 2 * loss, x[1] - 2 * loss, x[2], 168. * x[0] / (x[0] + 2 * loss), PF)
        full = ev(*x, 168., PF)
        return r, r.r_convective + full.r_total - full.r_convective
    x0 = next(x for n, x, r in rows if n == f"printed, k 168, {PRINT}")
    for loss in (.05e-3, .30e-3, .35e-3):
        def cost(x):
            try:
                return lossy(x, loss)[1]
            except ValueError:
                return 9.
        o = differential_evolution(cost, [(.001, .003), (.0012, .006), (.002, .012)], seed=1, maxiter=20, popsize=8, polish=False)
        for name, x in (("as drawn before", x0), ("optimised again", o.x)):
            r, R = lossy(x, loss)
            w.writerow([f"printed, k 168, {loss*1e3:.2f} mm lost per wall, {name}"] + [f"{v*1e3:.2f}" for v in x] + [
                f"{R:.4f}", f"{r.r_convective:.4f}", f"{R-r.r_convective:.4f}", f"{r.volumetric_flow*1e3:.2f}", f"{r.pressure_drop_Pa:.1f}",
                f"{r.volumetric_flow*r.pressure_drop_Pa:.3f}", f"{r.reynolds_dh:.0f}", "", f"{1/(1.10*1007*r.volumetric_flow):.4f}"])
