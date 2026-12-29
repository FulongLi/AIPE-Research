# Problem statement for the checker

Draft. The claims, the frozen geometry and the material table are added when the designs are frozen. The checker works from this file,
`PREREGISTRATION.md` and those three only, and does not open `src/`, `checks/`, `design/` or `results/` before its own numbers are
delivered.

## Known hazards

- **Mesh of thin conducting sheets in 3-D.** Lowest-order edge elements on prisms or tetrahedra that are thin across the sheet and
  long along it represent the eddy current poorly. The loss can pass close to a closed form on one mesh and move away from it on the
  next. Use elements suited to the sheet, and accept a loss only after three meshes show that it settles. Agreement with a closed form
  on one mesh proves nothing.
- **Cells on curved sheets.** On a coarse arc the centroid of a cell can lie in the neighbouring layer. Assign materials by layer, not by the
  centroid's distance, and check the volume of each part.
- **Slit.** Net current through any section of a slit part is zero. Verify it.
- **Peak and effective values.** Spectra are given as peak amplitudes. State which you use.
