"""Planning estimate: flow through a gyroid at the reference air power, and the air heating that follows.
Pressure drops: timing_case.sh 24 0.5 and 24 1.0 (stair-step mesh, 24 cells per 8 mm period, 32 mm long, solid
fraction 0.29, steady solver, end losses included). Rough by construction; not a result."""
from scipy.optimize import brentq
DP = {0.5: 14.58, 1.0: 50.39}  # Pa at approach speed m/s
g = {u: p / .032 for u, p in DP.items()}
b = (g[1.0] - 2 * g[0.5]) / 0.5
a = g[1.0] - b
A, L, PF = .1 * .039, .1, .358
print("period_mm,approach_m_per_s,flow_L_per_s,air_heating_alone_K_per_W")
for s in (1., 1.5, 2., 2.5):  # same shape scaled up: viscous term ~ 1/s^2, inertial ~ 1/s
    u = brentq(lambda u: (a / s**2 * u + b / s * u * u) * L * u * A - PF, .01, 20)
    print(f"{8*s:.0f},{u:.2f},{u*A*1e3:.2f},{1/(1.10*1007*u*A):.3f}")
