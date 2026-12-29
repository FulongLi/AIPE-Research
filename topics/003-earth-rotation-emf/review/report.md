# Route B: independent check

Only `AGENTS.md` and `review/PROBLEM.md` were read. No other file of this topic
was opened, and its git log was not read. So this report holds no comparison with
the builder's numbers. All numbers are simulation results in 2-D, not measurements.

Reproduce: `python review/check/run_all.py` (all 22 jobs, two at a time). It writes
`review/results/route_b.json`, the source of every number below.

## Result

| Open circuit, 50 µs, both starts | Voltage |
|---|---|
| Device (v_m = v_g = v) | 0 within the numerical floor (−1.1e-14 V; 1.2e-11 V with the deforming mesh) |
| Applied field | 0 within the numerical floor (below 2e-16 V) |
| Streaming (v_m = v, v_g = 0) | −8.596 mV |

The model predicts no lasting voltage or current for the device. It predicts
millivolts only when the material moves relative to the outlines. The solver
resolves a slip of 1e-4 v (−0.86 µV), so the zero is not a lack of sensitivity.

## Method

- Unknowns: A_z, and one axial potential gradient g for each of shell and lead.
  J/σ = −(∂A/∂t at the mesh node + (v_m − w)·∇A) − g + E0. Mesh velocity w = v_g.
- J follows from the solution and is not prescribed. Net currents are I and −I;
  (g_shell − g_lead) L = R_m I. R_m is the total resistance in the loop.
- Fourth-order elements, curved to order 4. Shell 0.6 mm, lead 0.25 mm mesh size.
  28 861 unknowns. Far boundary at 2 m, with A = B∞ y in K.
- Time: two-stage L-stable SDIRK, order 2, to 50 µs in 400 steps. Steps grow in ten
  levels from 1.22 ns to 0.63 µs.
- Rigid mesh: the whole mesh, far boundary included, translates with v_g.
- Deforming mesh (second device route): the region within 40 mm moves rigidly through
  K by 17.7 mm. The far boundary stays fixed in K. The air mesh between deforms. The
  system is assembled again at each stage; 160 steps.

## 1. Controls

| Control | Value | Target | Difference | Verdict |
|---|---|---|---|---|
| a. Mean B_x in wall, static | 143.2805 µT | 143.2841 µT (closed form) | −0.0025 % | pass (0.1 %) |
| b. Streaming, σ_shell/1000, open | −8.59631 mV | −8.59652 mV | −0.0025 % | pass (1 %) |
| c. Solid cylinder, device, open voltage | 5.5e-16 V and 1.8e-15 V (two starts) | 0 | at most 5e-15 V after 25 µs | floor |
| d. v_g = 0.9999 v, open | −0.859631 µV | −0.859652 µV | +2.1e-11 V (−0.0025 %) | agrees |
| d. v_g = 0.999 v, open | −8.59631 µV | −8.59652 µV | +2.1e-10 V (−0.0025 %) | agrees |
| d. v_g = 0.9999 v, deforming mesh | −0.859618 µV | −0.859652 µV | +3.4e-11 V (−0.0039 %) | agrees |

Closed form for b. With b, a the outer and inner radius and
D = (μ_r+1)² b² − (μ_r−1)² a²:

- mean wall field B_w = 2 B∞ μ_r (μ_r+1) b² / D (the dipole part averages to zero);
- lead field B_l = B∞ [1 + (μ_r²−1)(b²−a²) b² / (D d²)] = 56.24 µT, with d = 20 mm
  (a harmonic field averages to its centre value);
- V = −v L (B_w − B_l) = −8.5965 mV.

It neglects the field of the induced currents. For d, only the slip v_m − v_g counts,
so the expected value is (1 − v_g/v_m) times V.

The common −0.0025 % is the far boundary at finite distance: (10 mm / 2 m)² = 0.0025 %.
At 1 m the streaming voltage changes by −0.0075 % more, as this scaling predicts.

Floor of the hollow device, open voltage, largest value from 25 to 50 µs:
3.9e-13 V rigid mesh, 1.2e-12 V half mesh size, 1.2e-11 V deforming mesh. The solid
cylinder gives a lower floor than the shell, so the shell's own floor is the one to
use. The deforming-mesh value is about 1.4e-9 of the streaming voltage. I did not
separate its causes; candidates are the off-centre far boundary and the deformed air
mesh.

## 2. Three cases

Voltage is positive if it drives current through the shell along +z. "e" is the
volume average of J_z/σ over the shell times L. Values at 50 µs; both starts agree
to the digits shown for streaming, and are both at the floor otherwise.

| Case | R_m | Voltage shell–lead | Current | e |
|---|---|---|---|---|
| Streaming | open | −8.59631 mV | 0 (imposed) | 0 (follows from zero net current) |
| | 0 | 0 | −12.5648 µA | −8.58515 mV |
| | 683 Ω | −4.29451 mV | −6.28771 µA | −4.29621 mV |
| Device, rigid mesh | open | −1.1e-14 V | 0 (imposed) | below 1e-15 V |
| | 0 | 0 | −1.6e-17 A | −1.2e-14 V |
| | 683 Ω | −5e-15 V | −7e-18 A | −6e-15 V |
| Device, deforming mesh | open | 1.2e-11 V | 0 (imposed) | below 1e-15 V |
| | 0 | 0 | 1.5e-14 A | 1.1e-11 V |
| | 683 Ω | 5.6e-12 V | 8.2e-15 A | 5.6e-12 V |
| Applied field | open | below 1e-16 V | 0 (imposed) | below 1e-16 V |
| | 0, 683 Ω | below 1e-16 V | below 2e-19 A | below 1e-16 V |

Streaming at full σ and at σ/1000 give the same voltage to 1e-8 of its value. A direct
steady solve, used only as a cross-check, gives the same streaming numbers.

**Terms in the wall**, open circuit, in T/s. The balance is
−∂B/∂t + ∇×(v_m×B) = ∇×(J/σ). ∂B/∂t is taken at a fixed point of K. All three are
in-plane vectors; the table gives rms and maximum of their length.

| Case | Term | 25–50 µs rms | 25–50 µs max | 0–50 µs rms, start uniform / zero |
|---|---|---|---|---|
| Device | −∂B/∂t | 8.401 | 16.61 | 1.4e4 / 2.5e4 |
| | ∇×(v_m×B) | 8.401 | 16.61 | 9.5 / 11.5 |
| | ∇×(J/σ) | 2.4e-11 | 8e-11 | 1.4e4 / 2.5e4 |
| Streaming | −∂B/∂t | 1.4e-12 | 1.4e-11 | 1.4e4 / 2.5e4 |
| | ∇×(v_m×B) | 8.402 | 17.16 | 9.5 / 11.5 |
| | ∇×(J/σ) | 8.402 | 17.16 | 1.4e4 / 2.5e4 |
| Applied | −∂B/∂t | 1.9e-12 | 1.9e-11 | 1.4e4 / 2.5e4 |
| | ∇×(v_m×B) | 0 | 0 | 0 |
| | ∇×(J/σ) | 1.9e-12 | 1.9e-11 | 1.4e4 / 2.5e4 |

In the device the first two terms are each large and cancel. In streaming the motion
term is balanced by diffusion, so current flows. With the deforming mesh the device
gives the same 8.401 and 16.61, and ∇×(J/σ) = 2.4e-8 T/s rms.

The 0–50 µs figures and their maxima (about 2.5e7 T/s for the uniform start, 4.9e7 T/s
for the zero start, both at the first step) belong to the sudden start. They are
**not converged**: the field jumps at t = 0, so they grow as the first step shrinks.
Do not use them.

The balance closes by construction, because J comes from Ohm's law on the same A. The
independent test is Ampere's law: J from ∇×(B/μ) differs from J by 7.5e-4 A/m² rms, and
by 9.4e-5 A/m² at half mesh size. That is 1.7 % and 0.2 % of the streaming current
density. It is the error of pointwise second derivatives, not a real current.

**Axial current density, open circuit, 50 µs**

- Streaming: rms 0.0453 A/m², from −0.106 to +0.105 A/m². The pattern is
  0.0615 cos 2θ on wall average: positive (+z) near θ = 0° and 180°, negative near 90°
  and 270°. The amplitude falls from 0.10 A/m² at the bore to 0.04 A/m² at the outer
  surface. The other harmonics are at least 500 times smaller. The current circulates
  and does not add up to a net current.
- Device: rms 5e-14 A/m² (rigid) and 1.4e-10 A/m² (deforming), no net pattern above
  the floor.
- Applied field: rms 1.3e-15 A/m².
- The JSON holds J at 4 radii and 12 angles for each case.

**Transients.** The start gives a short open-circuit voltage: 8.6 µV (uniform) and
17 µV (zero) at 10 ns in the device. It is below 1e-10 V at 0.1 µs.

## 3. Convergence

| Quantity | Base | Half mesh size | Half time step |
|---|---|---|---|
| Static wall field | 143.280514 µT | change 2e-9 relative | – |
| Streaming voltage, open | −8.59631 mV | 3e-9 relative | below 1e-9 |
| Streaming current, R_m = 0 | −12.5648 µA | 3e-9 relative | below 1e-9 |
| Voltage at v_g = 0.9999 v | −0.859631 µV | 2.4e-8 relative | 4.4e-9 relative |
| Device voltage, open | −1.1e-14 V | −3.4e-14 V | −3.1e-15 V |
| Applied field voltage, open | −7e-17 V | 1e-17 V | −2e-17 V |
| Streaming ∇×(J/σ), late rms / max | 8.402 / 17.16 T/s | 8.402 / 17.17 | 8.402 / 17.16 |

The device value does not shrink with refinement. It is round-off, not a small signal.
The deforming-mesh run and the 0.999 v run were not refined.

## 4. Errors, run times, versions

- Streaming voltages and currents: ±0.01 % for this 2-D model. The far boundary
  dominates; mesh and time step are far smaller.
- Device: zero with a floor of 1.2e-11 V in the least favourable of my routes.
- These are numerical errors only. They do not cover the 2-D idealisation.
- Sum of job times 2878 s, one thread per job, two jobs at a time. Longest job 456 s.
- Python 3.13.18, NGSolve and Netgen 6.2.2608, NumPy 2.6.0, SciPy 1.18.1.
- The JSON was filled in two passes. The slip jobs were added after most others had
  run, and finished jobs were reused. The edit in between did not change the equations
  of the finished jobs. A single clean run from scratch was not repeated.

## 5. Problem statement: wrong or ambiguous

1. The volume average of J/σ is I/(σ × area), so in the open circuit it is zero by
   definition in every case. It cannot tell device from streaming. Use the open-circuit
   voltage. For the same reason "the emf of item 2" in 1c is unclear; I report the
   voltage.
2. Control 1c is weak. With a rigid mesh that follows the body, the device problem has
   an exact zero after the transient for any cross-section. The solid cylinder is not
   special. Control 1d and the deforming mesh are the more useful tests.
3. `∇ × B/μ = J` must be read as ∇ × (B/μ) = J.
4. "Terms over time" depends on the window. The start is a jump, so the maximum over
   all times depends on the time step.
5. R_m "at both ends" may mean one or two resistors. I used the total of the loop.
6. Streaming with v_g = 0 keeps the permeability fixed while the material moves. A real
   solid body with these outlines cannot do that. It is a test case, not a device.
7. The zero of the device needs a B∞ that is uniform and steady in K. That is an
   assumption of the statement, not a result.

## 6. Not checked

- Three-dimensional effects: ends, end connections, finite length.
- Non-uniform or time-varying B∞, rotation instead of translation, other directions
  of v or positions of the lead.
- Hysteresis, remanence, nonlinear or frequency-dependent μ, and effects beyond the
  magnetoquasistatic limit.
- Whether the material data and dimensions are right, or agree with any source.
- The builder's code, numbers, thresholds and claims.

## What would change the conclusion

A device voltage that stays above the floor as mesh and step are refined, or a law for
moving matter other than the one stated. Neither was seen or tested, respectively.
