"""Planning estimates for DESIGN.md, not results. Standard library, instant.
Thermal: rod as a fin in air whose temperature rises linearly along the axis."""
from math import cos, pi, radians, sin, sqrt, tanh

S, L, b = 417e-6, 0.279, 0.010           # V/K, m, m (published)
TILT = sin(radians(32.5))


def follow(ratio, h, k):
    """Share of the air's end-to-end difference that the ferrite takes up."""
    x = sqrt(h * 2 * pi * b / (k * pi * b * b * (1 - ratio**2))) * L / 2
    return 1 - tanh(x) / x


print("height between clips at 0 deg, cm:", round(100 * L * TILT, 1), " K for 17.3 uV:", round(17.3e-6 / S, 4))
print("offset, uV, when the probe reads air only (e = 1, k2 = 1), and e needed for 17.3 uV")
for h, k in ((5, 5.0), (10, 3.5)):
    for g in (0.6, 2.0):
        row = []
        for r in (0.0, 0.61, 0.8, 0.9):
            v = 1e6 * S * g * L * TILT * (1 - follow(r, h, k))
            row.append(f"a/b {r}: {v:.1f} (e {17.3 / v:.2f})")
        print(f"  h {h} W/m2K, k {k} W/mK, {g} K/m |", "; ".join(row))
print("ohmic resistance at 2.07 S/m, ohm:", {r: round(L / 2.07 / (pi * b * b * (1 - r * r))) for r in (0.61, 0.8, 0.9)})
B = 45e-6
wall = 2 * B / (1 - 0.61**2)
need = 17.3e-6 / L / 1.0                  # V/K for a transverse gradient of 1 K/m
print(f"Nernst-type: needed {need*1e6:.0f} uV/K at {wall*1e6:.0f} uT in the wall; scaled to 0.4 T: {need*0.4/wall:.2f} V/K;"
      f" solid cylinder {2*B/wall:.2f} of the shell")
for dT in (0.05, 0.1, 0.3):
    print(f"uneven Seebeck coefficient: halves at +-{dT} K need the middle to differ by {17.3/2/dT:.0f} uV/K")
A, P = pi * b * b * (1 - 0.61**2), 2 * pi * b
print(f"time constants: ferrite to air {3.6e6*A/(10*P)/60:.0f} min, axial {0.299**2/(pi**2*4/3.6e6)/3600:.1f} h")
for g in (0.003, 0.01):
    R = 1 / (4 * 4 * 0.0005)
    print(f"clip contact, one spot of 0.5 mm radius, {g} W/K to air: share of air temperature {R/(R+1/g):.2f}")
