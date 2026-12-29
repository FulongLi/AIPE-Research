# Why a steady shell and its meter carry no current: the proof on one page

Shell, leads and meter are fixed to one another and to the Earth. Each step names
what it uses.

1. **Look from the laboratory, at rest with the device.** Everything stands still
   there. In the laboratory the electric field is E' = E + v × B, the force per
   charge on the conductor. *Uses: speeds far below that of light.* This holds for
   rotation as well as for uniform motion.
2. **Nothing changes with time.** After switching on, eddy currents die out; for
   this shell in well under a microsecond per e-fold in the main harmonics (route A).
   The field in the laboratory is then constant. *Uses: a constant field from the
   Earth, and a device that ends up steady. It does not use linearity: a ferrite
   with hysteresis is covered once it has settled.*
3. **Faraday's law:** curl E' = −∂B/∂t = 0. So E' = −∇V, with one potential V
   everywhere, in the ferrite, in the leads and in the meter. *Uses: Faraday's law
   and step 2. The shape, the bore and the permeability do not enter.*
4. **Charge is conserved:** div J = 0, and no current leaves the device.
   *Uses: steady state; closed circuit or open ends.*
5. **Ohm's law:** J = σE' in each conductor, with σ positive. *Uses: no source other
   than the electric field, so no temperature differences, no battery, no contact
   potentials that differ round the loop.*
6. **Add up the heat.** The total Joule heat is ∫ J²/σ = ∫ J·E' = −∫ J·∇V. By
   steps 3 and 4 the last integral is zero. A sum of squares is zero only if J = 0
   everywhere. No current, no voltage at the meter, no power.

**Where is the diffusion?** In the wall, curl(J/σ) is the diffusion term. It equals
minus the rate of change of B *as seen by the material*. In the inertial frame this
is −∂B/∂t + curl(v × B). The second part is not zero, 8.4 T/s in the wall, but the
field pattern travels with the shell and the first part cancels it. Diffusion
relative to the shell exists only while the field still changes for the shell.

**What would break the proof**

- Material moving relative to the magnetic structure (step 2 for the material):
  Faraday's disk with a sliding contact. The same solver gives 8.6 mV for
  a test case of this kind.
- A field that keeps changing in the laboratory (step 2).
- A second driving force, above all a temperature difference (step 5). The ferrite
  makes 417 µV/K, so 0.041 K is the size of the published signal.

The proof says what Maxwell's theory with Ohm's law gives. It cannot say what was
measured, or why.
