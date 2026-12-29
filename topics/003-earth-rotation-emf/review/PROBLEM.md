# Problem statement for the checker (route B)

Read only this file and `/AGENTS.md`. Please do not open any other file of topic
003 until your numbers are delivered; the point of this check is independence.

Write your own code (NGSolve 6.2.2608, Python 3.13) in `review/check/`. Report the
numbers you get, whatever they are. Nothing below says what to expect, except where
a control has a known answer.

## Physics

Magnetoquasistatic Maxwell equations with Ohm's law for moving matter, in an
inertial frame K: J = σ(E + v_m × B), ∇ × B/μ = J, ∇ × E = −∂B/∂t, B = ∇ × A.
Cross-section (x, y); currents, A and the electric potential gradient along z.
Far away B = B∞ x̂ (A_z = B∞ y) and is steady in K.

- **Shell:** inner radius 6.1 mm, outer 10 mm, μ_r 9500, σ 2.07 S/m, length 0.279 m.
- **Return lead:** round, radius 1 mm, centre at x = −20 mm, y = 0 relative to the
  shell's centre, μ_r 1, σ 1e5 S/m, same length.
- B∞ = 45 µT, speed v = 354 m/s along +y, μ0 = 1.257e-6.
- **Circuit:** shell and lead are joined at both ends through a resistance R_m:
  open, 0, and 683 Ω. The net currents of shell and lead are equal and opposite.

**Two velocities.** v_m is the velocity of the conducting material (shell and lead),
v_g that of the geometry (the outlines and the permeability).

- *Device:* v_m = v_g = v. Everything moves together through K.
- *Streaming:* v_m = v, v_g = 0. Material flows through outlines fixed in K.
- *Applied field:* v_m = v_g = 0, and a uniform electric field v × B∞ applied along z
  to shell and lead alike.

## Rules

- J is an unknown; do not set it, and do not assume a steady state.
- Two starts: A_z = B∞ y everywhere, and A_z = 0 inside the conductors.
- Run to at least 50 µs.
- Averages are over the meshed areas.

## To deliver, in `review/results/route_b.json`, and in words in `review/report.md`

1. **Controls first.**
   a. Static field, no currents: mean B_x in the wall (closed form 143.3 µT, 0.1 %).
   b. Streaming with σ of the shell divided by 1000, open circuit: voltage. Derive
      the closed form yourself from the static field; agreement within 1 %.
   c. Numerical floor: *solid* cylinder (no bore), device case: the emf of item 2.
   d. (Added while the check was running.) Small signal: shell with full σ, v_m = v,
      v_g = 0.9999 v, open circuit: voltage between shell and lead; second value at
      v_g = 0.999 v. Derive the expected value from the streaming closed form of 1b
      and report the difference.
2. **Device, streaming at full σ, applied field**, each with both starts:
   - volume average of J_z/σ over the shell times the length, for each R_m;
   - open-circuit voltage between shell and lead; current for 0 and 683 Ω;
   - over time in the wall, root mean square and maximum of the z- or in-plane terms
     −∂B/∂t, ∇ × (v_m × B), and the diffusion term ∇ × (J/σ), separately;
   - map or summary of the axial current density in the open circuit at the end.
3. **Convergence:** half mesh size and half time step; report the change.
4. Your own error estimate, run times, versions, and anything in this statement you
   find wrong or ambiguous.

State signs: voltage positive if it drives current through the shell along +z.
Split long runs so that each finishes in a few minutes; 2 of the 4 cores are yours.
