# Phase-1 hardware test plans, Packages 2–6

These files are plans. They authorize no hardware. No transmitter, power rig, heater, optical terminal, or placement mechanism has been operated to produce them. Each of Packages 2-6 requires N Oliver's explicit go before any hardware work.

The program text names that gate as Nick's explicit go (`docs/phase1-program-v1.md` Section 5). These plans state the gate as N Oliver's explicit go. A trigger on an open issue reopens the named decision. It does not authorize hardware (`docs/phase1-program-v1.md` Section 6).

Package 1 is the full-wave electromagnetic simulation of a dipole on regolith. It is computational and complete. It has no plan in this directory.

## Index

Titles and acceptance text are the Section 5 cells in `docs/phase1-program-v1.md`. Hardware class is the class named in that table's Go column.

| Package | Title | Hardware class | Go required | Acceptance status as stated in the program | Plan |
| --- | --- | --- | --- | --- | --- |
| 2 | Shielded-chamber emissions and filter measurements | Powered RF | Yes. N Oliver's explicit go. | A measured emission, referred to the antenna, at or below the adopted allowed temperature in the ledger (calculated). That temperature is the stricter of the published 15 mK limit and the per-element radiometer. No enclosure shielding effectiveness is assumed (DEC-007). | [package-2.md](package-2.md) |
| 3 | Dipole on regolith simulant: impedance and beam | Powered RF | Yes. N Oliver's explicit go. | A physical measurement check of the full-wave or layered-medium sky-side effective area A_eff(f) (Package 3, impedance and beam measurement on regolith simulant) is required before reopening DEC-008 or replacing the 30 m^2 placeholder (planning estimate, published). The numerical tolerance remains undefined. | [package-3.md](package-3.md) |
| 4 | On-sky small-cluster calibration and an optical-link demonstration, 30 to 50 MHz | Powered RF and a powered optical transmitter | Yes. N Oliver's explicit go. | Not yet defined. The 30 to 50 MHz span is the upper part of the 5 to 50 MHz observing band (planning estimate, published) and sits in the receiver-noise-dominated region of the E1 baseline, which begins at 27.315495 MHz (calculated). DEC-006 states that storage capacity and the science duty cycle are not yet assessed. | [package-4.md](package-4.md) |
| 5 | Battery and thermal-cycle test over 354 h | Power rigs and heating | Yes. N Oliver's explicit go. | Not yet defined. DEC-004 states that no pathfinder night-power budget is defined. The 354 h duration is the published equatorial night used for sizing. | [package-5.md](package-5.md) |
| 6 | Rover placement tolerance test | Moving hardware | Yes. N Oliver's explicit go. | Not yet defined. The 0.05 m, 0.20 m, and 1.00 m cases are planning estimates in DEC-009, not a pass/fail statistic (`docs/phase1-program-v1.md` Section 5). DEC-010 states that a hopper cannot guarantee the 0.05 to 0.20 m cases and that no measured rover placement accuracy was found. The placement-tolerance study calculates a sensitivity budget and a re-placement crossing (calculated). Chromatic leakage allowances are in the Calibration smoothing ledger (calculated). The DEC-009 0.05 to 0.20 m band remains the planning-estimate reference, not a pass/fail statistic (`docs/phase1-program-v1.md` Section 5). | [package-6.md](package-6.md) |

## Go gates

Every package in the index requires N Oliver's explicit go before any hardware work. The go is owned by N Oliver. Computational Package 1 does not require it.

N Oliver gave no blanket go on 2027-01-01. Packages 2 and 3 are the highest priority. Each still needs an explicit go reference that closes its open fields (binding area, referral distance, permittivity, repeat counts) and names the articles and abort conditions. Packages 4-6 stay gated until the emissions and element-area measurements exist. No package starts without that reference on file.

A measured result can be the evidence a decision issue names as a trigger. The trigger reopens that decision. It does not authorize the next hardware step. Cost and schedule for every package: not found / not yet costed (`docs/phase1-program-v1.md` Section 5).

## Dependency order

The Section 5 order is the work order: Package 1, then Packages 2, 3, 4, 5, and 6. Package 1 is complete.

Dependencies the repository supports:

- Package 3 precedes any reopening of DEC-008 or any replacement of the 30 m^2 placeholder (planning estimate, published) (`docs/phase1-program-v1.md` Section 5; `docs/dipole-em-fullwave-v1.md` Section 7). The numerical tolerance remains undefined.
- Package 2 is the emissions measurement. Its results inform the Package 5 power-electronics emissions item. `docs/emissions-budget-v1.md` Section 8 points at the DEC-004 call for conducted and radiated emissions of chargers, converters, and battery-management electronics, and `docs/night-power-trade-v1.md` Section 6, item 3, is that measurement. The temperature comparison for those emissions is the Package 2 acceptance.
- Package 4 can host the halo-clock measurement (`docs/phase1-program-v1.md` Section 6). That is a place to make the measurement, not a separate package and not a pass/fail criterion.
- Package 6 produces the placement evidence and the evidence the risk register assigns to unknown-position chromatic leakage. The pass/fail statistic is not yet defined.

Other sequencing is TBD. The repository does not state a technical hold, beyond the Section 5 order, that would block Package 4 on the Package 3 beam, block Package 5's 354 h electrical interval on Package 2, or block Package 6 on Packages 2 through 5. Package 2 files are a comparison input for the Package 5 emissions item. Their absence leaves that item open. It is not a scored failure of the battery interval.

## DEC-011

DEC-011 is accepted by N Oliver on 2026-12-31 as a reversible decision-point baseline with reliance gated (`docs/decision-log.md` DEC-011). Reliance is gated. The DEC-010 placement tolerance is not relaxed until a shared-position multi-band solver is demonstrated and the sky-model sensitivity is re-quantified. DEC-009 and DEC-010 remain accepted. DEC-013 is Proposed (`docs/decision-log.md` DEC-013).

5 MHz does not meet the PR #25 allowance of 1.053e-7 m at 1000 h or at 10000 h (calculated; `docs/decision-log.md` DEC-011; `docs/position-cal-multiband-v1.md`, Results and headline table). N Oliver on 2027-01-01 accepts that shortfall as the gate 3 disposition (`docs/decision-log.md` DEC-011). Gate 3 is met by that acceptance. The numerical allowance is not met.

At 17 MHz, conservative horizon leakage does not meet at 1000 h or at 10000 h (calculated ratios 2.113e1 and 2.703e0). At 27.315495 MHz, leakage does not meet at 1000 h (calculated ratio 2.312e0) and meets at 10000.000000 h (`docs/position-cal-multiband-v1.md`, headline table). That leakage is attributed to thermal noise in the per-band gain refit rather than to position error. Gate 4 of the same note builds the comparison by holding position error at the joint Cramér-Rao bound and fitting degree-1 gains to the same noisy visibilities. The 5 MHz section states that this column matches the thermal leakage and that the thermal leakage is therefore not the position residual alone. Position accuracy alone is not a sufficient leakage criterion. Package 6 states the same limit and does not present the placement tolerance as relaxed.

## TBD and unverified items

Numeric exposure, eye-safety, battery, and machinery limits from standards the repository does not cite are unverified. They are marked "to be confirmed" in the package files. No number was taken from those standards.

Shared across Packages 2–6:

- Cost and schedule: not found / not yet costed. Laboratory durations are TBD.
- Repeat counts are TBD until the go reference sets them.
- The program gate is worded "Nick's explicit go." These plans assign that gate to N Oliver, as specified for this set of plans.

Package 2:

- Binding collecting area (`dipole_1p64` or the 30 m^2 planning estimate) is not selected.
- Own-electronics separation is not defined. The 1 m budget distance is a planning estimate and is inside the near-field boundary at 5, 17, and 27.315495 MHz.
- Element-enclosure shielding effectiveness at 5–50 MHz (planning estimate, published): not found. None is assumed. A measured value, if an enclosure is present, is TBD.
- Which RE102 curve a space procurement would apply is not established.
- Feedthrough insertion loss at the study frequencies is not tabulated. The published column is 10 MHz only.
- Picket-fence harmonic list: not adopted. Bin loss: not calculated.
- Antenna type, detector mode, conducted-fixture class, and facility chamber shielding: TBD.
- RF-exposure limit and any Earth transmit authorization: to be confirmed. Numeric limits TBD.
- CISPR 32 / EN 55032 Class B is the radiated-limit family named in the emissions budget. No number from that family is used.
- A numeric radiated limit from that family: to be confirmed.

Package 3:

- Numerical tolerance on A_eff(f): not yet defined.
- Second permittivity: TBD inside 2.05 to 3.85.
- Bench conversion from a range observable to the model's sky-side area: TBD if the setup cannot make that separation.
- Dielectric method, range method, and simulant product: not named.
- Measured 50 ohm LNA noise temperature: not found. The comparison value is TBD. Receiver-noise acceptance: TBD.
- As-built length, radius, and height are recorded against the comparison geometry. They are not reject limits. Radius 1 mm and height 0.05 m are planning estimates.
- RF-exposure limit, simulant hazard limit, and outdoor authorization: to be confirmed. Numeric limits TBD.

Package 4:

- Acceptance: not yet defined.
- Element count, path length, demonstration duration, and repeat count: TBD.
- Science duty cycle and on-element storage capacity: not assessed. Duties 1.00, 0.10, and 0.01 stay planning estimates.
- Optical-terminal power, mass, wavelength, and supported data rate: not found.
- Eye-safety standard: to be confirmed. Classification and exposure limit TBD. The optical transmitter stays off until the go reference names the controls.
- Earth authorization to transmit in the demonstration band: to be confirmed.
- Numeric limits TBD. The demonstration band is 30 to 50 MHz (planning estimate, published).
- Whether Package 4 waits on the Package 3 beam beyond the Section 5 order: TBD.
- In-band emissions of optical-terminal electronics: not measured. A spectrum taken here is judged, if at all, by the Package 2 temperature criterion.

Package 5:

- Acceptance: not yet defined.
- Pathfinder night-power budget, including heaters: not defined. Halo power: undecided.
- Test load, abort temperature, abort voltage, sample cadence, and thermal profile: TBD until the go reference writes them. The LuSEE-Night window of about −5 °C to 30 °C (published) is not that abort limit.
- Vacuum: TBD. Section 5 does not require it.
- Lunar-day denominator for the recharge ratio: TBD.
- Battery-safety standard: to be confirmed. Numeric limits TBD.
- RFC hardware is out of the run unless the go reference names an accessible article. The published 55.9% stack result is not a criterion.
- Radioisotope hardware is out of this package.

Package 6:

- Acceptance: TBD. The 0.05 m, 0.20 m, and 1.00 m cases are planning estimates, not a pass/fail statistic.
- Measured rover placement accuracy and hopper landing accuracy: not found.
- Article count, nominal coordinates, hardware repeat count, planarity definition, and whether the 500 m ring is on the range: TBD.
- Survey-instrument uncertainty on the day: taken from that instrument's record, or TBD.
- Machinery-safety standard and any speed limit: to be confirmed.
- Numeric limits TBD. The DEC-010 0.05 m/s figure is a planning estimate for lunar traverse duration. It is not a safety limit.
- DEC-010 placement tolerance: not relaxed. Position accuracy alone is not a sufficient leakage criterion.
- 5 MHz does not meet 1.053e-7 m at 1000 h or at 10000 h (calculated).
