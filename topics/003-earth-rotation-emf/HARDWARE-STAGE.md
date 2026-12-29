# Hardware stage (open): 003 Voltage from Earth's rotation through its own field

Nothing here has been built or measured by AIPE. The rows are ordered so that the
cheapest decisive experiment comes first. H1 and H2 need one shell and no new part.

**What is predicted.** Standard theory gives no voltage that reverses with the shell
once both contacts are at the same temperature. The band is what the measurement must
reach. Beside it stands the value of the published formula, eq. (25), with its 5 to
95 % range from the published spread of permeability and conductivity. Numbers:
`results/hardware_predictions.csv`. Eq. (25) is applied to the parts of velocity and
field across the axis; field along the axis and end effects are left out.

## Common to all rows

- **Shell.** MnZn ferrite M100 (National Magnetics) or a similar grade: length 30 cm,
  outer diameter 20 mm, bore 12 mm, about 0.7 kΩ end to end. Measure resistance and
  permeability of the piece used; eq. (25) goes roughly with the square of both.
  *Availability and price are not checked.*
- **Contacts.** A copper band clamped round each end, 27.9 cm apart, with a
  thermocouple or Pt1000 **in the band itself**. The published set-up measured
  temperature beside the contact, not in it.
- **Mount.** Wood and acrylic, no iron. Orientation to ±2° against the local field.
  A metal cage or a steel-framed room is to be avoided: the authors expect it to
  suppress the effect.
- **Instruments.** Nanovoltmeter class: 0.1 µV resolution, input 10 MΩ or more, offset
  below 0.3 µV after swapping its leads in every run. Temperature difference of the
  two contacts to 2 mK (1 mK is 0.4 µV): one differential thermocouple pile or a
  matched Pt1000 pair, compared in one block before and after.
- **Surroundings.** Two sensors 30 cm apart vertically, two north-south, two
  east-west, logged in every run.
- **One run.** Turn, wait 8 h, log 6 h. At least five runs per position, in random
  order, on different days. Each run gives one offset at zero contact temperature
  difference; the result is the mean over **runs**, with their spread. Log and keep
  the 10 s readings.
- **Bore.** Every position once open and once plugged with foam.
- **criterion:** confirmed if the value lies in the band widened by the expanded
  uncertainty; refuted if outside; inconclusive if that uncertainty exceeds the band.

## Rows

### H1: level axis, north-south

- **prediction:** with the axis level, no voltage reverses between north and south.
- **quantity:** half the difference of the offsets, positive contact south minus north.
- **operating_point:** axis horizontal, north-south; field 45 µT dipping 57.5°, or the
  local value; contacts within 0.15 K.
- **predicted:** value 0, low −2.0, high 2.0, unit µV, dominated_by contact temperature.
  Eq. (25): 11.5 µV (3.5 to 22.8).
- **build, instrument:** as above.
- **measurement:** voltage against contact temperature difference, offset by line fit.
- **criterion:** confirmed within ±2 µV; refuted outside.
- **why:** a vertical temperature gradient has no part along a level axis.

### H2: axis inclined in the east-west plane

- **prediction:** with one end 15 cm higher but the axis east-west, no voltage reverses.
- **quantity:** half the difference, east end up minus west end up.
- **operating_point:** axis in the east-west vertical plane, inclined 32.5°.
- **predicted:** value 0, low −2.0, high 2.0, unit µV, dominated_by contact temperature.
  Eq. (25): 1.4 µV (0.4 to 2.9).
- **build, instrument, measurement:** as H1.
- **criterion:** confirmed within ±2 µV; refuted outside. A refuted H2 points to a
  temperature error, since the claim also gives almost nothing here.
  For the same reason a value inside ±2 µV does not speak against eq. (25): the decision
  comes from H1 and H2 together.

**H1 and H2 together decide.** Signal in H1 and none in H2: as the claim says. Signal
in H2 and none in H1: a vertical temperature gradient. None in both: the published
signal is not repeated. Both: a mixture; go to H3. For comparison repeat the published
position, north-south inclined 32.5°, where both explanations give about 14 to 17 µV.

### H3: even temperature

- **prediction:** in a stirred bath the reversing voltage of the published position is gone.
- **quantity:** half the difference, 180° minus 0°.
- **operating_point:** shell sealed in a thin plastic sleeve, in a plastic tank with
  stirred insulating oil; contacts equal to 5 mK; published orientation.
- **predicted:** value 0, low −1.0, high 1.0, unit µV, dominated_by contact temperature.
  Eq. (25): 13.6 µV (4.2 to 27.1).
- **build:** tank of about 40 cm, motor and pump at least 2 m away or switched off
  while reading. Then reverse the residual gradient on purpose with a warm water bag.
- **instrument, measurement:** as H1.
- **criterion:** confirmed within ±1 µV; refuted outside.

### H4: thinner wall, in the same bath

- **prediction:** widening the bore to 16 mm brings no reversing voltage.
- **quantity, operating_point, measurement, instrument:** as H3.
- **predicted:** value 0, low −1.0, high 1.0, unit µV, dominated_by contact temperature.
  Eq. (25): 39 µV (12 to 77); with an 18 mm bore 92 µV (29 to 181).
- **build:** drill the same tube in steps, so that the material stays the same. A 2 mm
  wall should survive, a 1 mm wall is fragile (our judgement).
- **criterion:** confirmed within ±1 µV; refuted outside.
- **why:** the authors recommend this test. If the claim is right, the voltage rises
  about threefold, which no thermal error we know of does.

### H5: is the ferrite even?

- **prediction:** the Seebeck coefficient varies along the shell by less than 90 µV/K.
- **quantity:** largest difference of the local Seebeck coefficient between the middle
  and the quarter points.
- **operating_point:** contacts at equal temperature, a heater collar 2 cm wide holding
  1 K above room, moved in steps of 2 cm.
- **predicted:** value 0, low −42, high 42, unit µV/K, dominated_by the assumed
  evenness of the sintered rod (±10 %, our judgement).
- **build:** wire heater on a split plastic ring; two thermocouples beside it.
- **instrument:** as above; 1 K gives 42 µV at the band's edge.
- **criterion:** confirmed within ±42 µV/K. Above about 90 µV/K a warm half and a cold
  half of 0.1 K would give the published voltage. Between the two: inconclusive.

## Practicalities

Order: H1 and H2, about four weeks with one shell at two runs a day; H3 one week; H5
two days; H4 last, since it destroys the published geometry. These are times for people
and overnight waits, roughly estimated. Hazards: ferrite is brittle, drilling dust needs
extraction; oil and mains heaters are to be kept apart.

## Returning results

CSV with the columns `id,value_uV,expanded_uncertainty_uV` for H1 to H4b, then

    python src/hardware_predictions.py measured.csv

prints the verdict of each row and whether the value lies in the range of eq. (25).
Please return the 10 s logs as well, one file per run, with date, position, contact
temperatures and the six room sensors.
