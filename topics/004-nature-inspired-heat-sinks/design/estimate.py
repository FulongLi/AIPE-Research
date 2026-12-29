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
PRINT = "wall>=0.8 gap>=1.2"
CASES = [("optimised, k 209, wall>=1.0 gap>=2.0", 209., .001, .002, 1.),
         ("optimised, k 209, wall>=0.5 gap>=1.0", 209., .0005, .001, 1.)]
# printed AlSi10Mg as built, stress relieved, hardened: doi 10.1038/s41598-021-85047-2, table 2
CASES += [(f"optimised, k {k}, {PRINT}", float(k), .0008, .0012, 1.) for k in (124, 168, 183)]
CASES += [(f"optimised, k 168, {PRINT}, quarter air power", 168., .0008, .0012, .25),
          (f"optimised, perfect conductor, {PRINT}", 1e6, .0008, .0012, 1.)]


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
    w.writerow("case,fin_mm,gap_mm,base_mm,R_sink_K_per_W,R_convective,R_base_and_spreading,flow_L_per_s,dp_Pa,air_power_W,Re_Dh,mass_g".split(","))
    for n, x, r in rows:
        w.writerow([n] + [f"{v*1e3:.2f}" for v in x] + [f"{r.r_total:.4f}", f"{r.r_convective:.4f}", f"{r.r_total-r.r_convective:.4f}",
                   f"{r.volumetric_flow*1e3:.2f}", f"{r.pressure_drop_Pa:.1f}", f"{r.volumetric_flow*r.pressure_drop_Pa:.3f}", f"{r.reynolds_dh:.0f}", f"{r.mass_kg*1e3:.0f}"])
