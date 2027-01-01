# Package 3. Dipole on regolith simulant: impedance and beam

Status: plan only. No hardware has been operated. This package requires N Oliver's explicit go before any hardware work.

Sources for the quantities below: `docs/phase1-program-v1.md` Sections 4, 5, and 6; `docs/dipole-em-fullwave-v1.md` Sections 2, 4, 5, 6, and 7; `docs/decision-log.md` DEC-008; `docs/dipole-regolith-v1.md` as cited by DEC-008. The program text names this hardware gate as Nick's explicit go (`docs/phase1-program-v1.md` Section 5). This plan states that gate as N Oliver's explicit go.

## Objective and decision link

Measure the impedance and the beam of a dipole on regolith simulant, and from the beam obtain a sky-side effective area A_eff(f). Carry that area and the P32 point-source rms into a comparison with the full-wave baseline and with analytic E1, at eps_r = 3 and at a second permittivity inside 2.05 to 3.85.

The package produces the physical measurement that `docs/phase1-program-v1.md` Section 5 and `docs/dipole-em-fullwave-v1.md` Section 7 require before DEC-008 is reopened or the 30 m^2 placeholder (planning estimate, published) is replaced. It is evidence for [issue #10](https://github.com/PixnBits/lunar-21cm-array/issues/10) and for the risk-register rows "Element area versus the placeholder" and "Receiver noise above the crossover" (`docs/phase1-program-v1.md` Section 6). Package 1 is the calculation. It is complete. It is not this measurement.

This package does not by itself change any decision. It does not replace the DEC-005 30 m^2 placeholder (planning estimate, published). It does not reopen DEC-008. The numerical tolerance remains undefined.

## Quantities and acceptance criteria

The program acceptance is a physical measurement check of the full-wave or layered-medium sky-side effective area A_eff(f). The numerical tolerance on that check remains undefined (`docs/phase1-program-v1.md` Section 5). The values below are comparison references. They are not adopted pass/fail limits.

Do not compare a measured input impedance with one mesh near the antiresonance. At 27.315495 MHz the calculated Z_in moves by hundreds of ohms from N = 15 to N = 35 and is not converged (`docs/dipole-em-fullwave-v1.md` Section 4). Sky-side area and the P32 rms are the quantities to carry into the comparison (`docs/dipole-em-fullwave-v1.md` Section 7).

The second permittivity is any value inside 2.05 to 3.85. Those endpoints are the full-wave cases `half_eps2.05` and `half_eps3.85` (`docs/dipole-em-fullwave-v1.md` Section 6). The value used in the test is TBD until the go reference names one value inside that interval. Baseline eps_r = 3.00 is the published FARSIDE nominal (DEC-008).

| Quantity | Unit | Acceptance criterion | Source file and value | Label |
| --- | --- | --- | --- | --- |
| Sky-side effective area A_eff(f) | m^2 | Measure it. Numerical tolerance: not yet defined. | `docs/phase1-program-v1.md` Section 5; `docs/dipole-em-fullwave-v1.md` Section 7. | TBD. N Oliver defines the numerical tolerance after this measurement. |
| Full-wave sky-side area at 30 MHz, baseline | m^2 | Comparison reference. Not a pass/fail limit. | `docs/dipole-em-fullwave-v1.md` Section 5, N = 25, eps_r = 3: 9.3988. | calculated |
| Analytic E1 sky-side area at 30 MHz | m^2 | Comparison reference. Not a pass/fail limit. | `docs/dipole-em-fullwave-v1.md` Section 5: 2.8556. | calculated |
| DEC-005 placeholder area | m^2 | Remains the P32 reference input. This package does not replace it. | `docs/dipole-em-fullwave-v1.md` Section 5: 30. | planning estimate, published |
| Full-wave P32 high-Z rms at 27.315495 MHz, N = 25 | mJy | Comparison reference. Not a pass/fail limit. | `docs/dipole-em-fullwave-v1.md` Section 5: 33.2323. | calculated |
| Full-wave P32 high-Z rms at 27.315495 MHz, N = 35 | mJy | Comparison reference. Mesh check, not a tolerance. | `docs/dipole-em-fullwave-v1.md` Section 4: 33.6329. | calculated |
| Analytic E1 P32 rms at 27.315495 MHz | mJy | Comparison reference. Not a pass/fail limit. | `docs/dipole-em-fullwave-v1.md` Section 1: 64.7924 mJy. | calculated |
| Placeholder P32 rms at 27.315495 MHz | mJy | Comparison reference. The placeholder stays. | `docs/dipole-em-fullwave-v1.md` Section 1: 11.040 at three decimal places. Section 5 prints 11.0397. | calculated |
| Sky-side area at 30 MHz, eps_r = 2.05 and 3.85 | m^2 | Comparison references for the ends of the allowed second-permittivity interval. | `docs/dipole-em-fullwave-v1.md` Section 6: 12.8980 at `half_eps2.05`; 7.2569 at `half_eps3.85`. | calculated |
| P32 rms at 27.315495 MHz, eps_r = 2.05 and 3.85 | mJy | Comparison references for those same cases. | `docs/dipole-em-fullwave-v1.md` Section 6: 27.7625 and 37.8308. | calculated |
| Z_in at 27.315495 MHz, three meshes | ohm | Do not use as a pass band. Report the measurement beside this non-converged set. | `docs/dipole-em-fullwave-v1.md` Section 4 and Section 1: N = 15, 2949.2487 + j1331.2898 ohm; N = 25, 3512.8945 + j12.4786 ohm; N = 35, 3383.9752 − j634.2028 ohm. | calculated |
| Model length, radius, and height | m | Record the as-built article. These are the comparison geometry, not reject limits. | `docs/dipole-em-fullwave-v1.md` Section 1: L = 10 m tip-to-tip (DEC-008 baseline; FarView 10 m tip-to-tip is published in `docs/dipole-regolith-v1.md`). Radius 1.0 mm. Height 0.05 m. | radius and height: planning estimate |
| Baseline loss tangent | 1 | Comparison value for the simulant measurement. The simulant is measured, not assumed equal to this. | DEC-008: tan δ = 0.005/3 = 0.001667, from the published 3 + 0.005j. | calculated from a published value |
| Receiver-noise crossover | MHz | Acceptance for receiver noise: not yet defined. The E1 and full-wave baselines are receiver-noise dominated from this frequency upward. | `docs/phase1-program-v1.md` Section 6; `docs/dipole-em-fullwave-v1.md` Section 1: 27.315495. | calculated |
| E1 ratio T_A / T_rx,ref | 1 | Comparison reference. Not a pass/fail limit. | `docs/decision-log.md` DEC-008: 4.247e0, 1.055e1, and 2.455e0 at 5, 10, and 17 MHz (sky-noise dominated); 1.995e-1, 3.185e-1, 2.434e-2, and 3.648e-2 at 27.315495, 30, 40, and 50 MHz (receiver-noise dominated). | calculated |
| Measured 50 ohm LNA noise temperature | K | Not a criterion. No value was found to compare against. | `docs/decision-log.md` DEC-008: not found in the sources reviewed. | TBD. A measured 50 ohm LNA noise temperature would supply the comparison. |
| High-Z front-end parameters used in the model | MΩ, pF, nV/√Hz | Comparison inputs, not a selected front end. | `docs/dipole-em-fullwave-v1.md` Section 2.5: R_out = 1 MΩ, C_B = 35 pF, v_n = 3 nV/√Hz. | published assumptions |
| Second permittivity | 1 | Must lie inside 2.05 to 3.85. The value is TBD until named in the go reference. | `docs/dipole-em-fullwave-v1.md` Section 7. | TBD inside a calculated interval |
| Repeat count | count | TBD. The count N Oliver writes in the go reference is the count that will be used. | Not stated in the program. | TBD |

N Oliver can define the numerical tolerance after this package reports A_eff(f), with an uncertainty, at eps_r = 3 and at the named second permittivity, and after sky-side area and the P32 rms have been carried into the comparison. A measured front-end noise temperature and input impedance are the further measurement that would let N Oliver define the receiver-noise criterion (issue #10; `docs/phase1-program-v1.md` Section 6).

The full-wave frequency grid that accompanies the headline rows is `docs/dipole-em-fullwave-v1.md` Section 5. Sky-side areas there, in m^2, are 140.3892, 39.9049, 17.3515, 10.7309, 9.3988, 1.3672, and 0.0130 at 5, 10, 17, 27.315495, 30, 40, and 50 MHz (calculated). The corresponding full-wave P32 rms values, in mJy, are 28.4134, 17.0055, 9.3458, 33.2323, 46.3000, 58.5190, and 28252.7762 (calculated). The 50 MHz area and rms are properties of a 10 m wire in that model (`docs/dipole-em-fullwave-v1.md` Section 5). They are comparison references, not a fault threshold.

## Setup and equipment class

Regolith simulant, in a volume large enough for the dipole under test. The simulant product is not named in the repository. Do not substitute a product name here. A dielectric measurement method, class unnamed until the go reference selects one, measures the simulant permittivity and loss tangent. A vector network analyzer measures impedance at the feed. An antenna range, or an equivalent calibrated gain measurement, measures the beam and the zenith effective area. A noise receiver measures front-end noise if a front end is part of the article.

The comparison dipole is the DEC-008 baseline: surface-laid, 10 m tip-to-tip, high-impedance front end, over eps_r = 3. The as-built length, conductor cross-section, and height above the simulant are measured and written down. They are not required to equal the planning radius or the planning height before the data are kept.

No part number, vendor, or price is selected. No transmitter power, range length, or standard-gain antenna gain is stated in the repository. Those settings are TBD and are recorded as used.

## Procedure

1. Confirm the go reference. It identifies the dipole article and states whether a front end is included. Copy any named second permittivity, dielectric method, range method, and repeat count into the metadata. If the second permittivity is absent, the eps_r = 3 case may still be measured and the second case stays TBD. Do not start if the go reference is absent.
2. Pre-test checks, stimulus off. Measure and record tip-to-tip length, conductor radius or strip width, and height of the conductor above the simulant surface. Photograph or sketch the feed. Record the simulant thickness and the lateral extent of the simulant volume. Confirm no other radiator is on.
3. Calibrate the dielectric instrument and the vector network analyzer at the dipole feed plane. Record the calibration kit identifier, the reference plane, and the date. Calibrate the antenna-range gain chain, including any standard-gain antenna the go reference names. If the range method is still TBD, do not invent one: measure impedance, record the beam step as blocked, and say so in the metadata.
4. Measure the simulant real permittivity and loss tangent across 5 MHz to 50 MHz (planning estimate, published), or at the study frequencies if the go reference limits the dielectric sweep. The study frequencies used in the comparison are 5, 10, 17, 27.315495, 30, 40, and 50 MHz (the band is a planning estimate, published; 27.315495 MHz is calculated). Prepare the baseline case at the measured permittivity closest to 3.00 that the go reference accepts, and the second case at the named permittivity inside 2.05 to 3.85. Record how the simulant was brought to that permittivity. If it cannot be brought there, record the achieved value and do not relabel it.
5. On each permittivity case, measure complex Z_in from 5 MHz to 50 MHz (planning estimate, published) with the calibrated network analyzer. Include 27.315495 MHz and 30 MHz (calculated) as stored points. Store the unwrapped phase or the real and imaginary parts, and the instrument's stated uncertainty.
6. On each permittivity case, measure the beam and the zenith response across 5 MHz to 50 MHz if step 3 left a range method in place. Record polarization, zenith angle, and the conversion from the range observable to effective area. The model quantity to compare is A_eff,sky as defined in `docs/dipole-em-fullwave-v1.md` Section 2.4: λ^2 times zenith gain over 4π, not multiplied again by the sky power fraction. If the bench setup cannot separate sky-side area from ground absorption the way that definition does, record the measured pattern and mark the sky-side conversion TBD. Do not apply an unstated factor.
7. If a front end is part of the article, measure its input impedance and its noise across the same band. Record the topology as built. The model high-Z values in the quantities table are comparison inputs. A 50 ohm noise temperature has no in-repo measured source to serve as a limit.
8. Repeats. One pass of steps 4 through 7 is the minimum delivery. Further repeats are the count in the go reference. If that count is absent, it stays TBD and the single pass is not treated as a statistical sample.
9. Shutdown. Remove the network-analyzer stimulus, unpower the range source and the front end, and leave the simulant in the state the facility requires. Copy the data products and write checksums before releasing the setup.

## Safety and regulatory constraints

The hazard is powered radio-frequency stimulus from the network analyzer and from the antenna range, plus ordinary electrical hazard at the feed. Personnel exposure limits for that stimulus: to be confirmed. Numeric limits are TBD. No exposure number is taken from a standard the repository does not cite.

The simulant may be a dust. A respiratory or skin-exposure limit for the simulant actually used: to be confirmed, from that material's own hazard information. Numeric limits are TBD. The repository does not name the simulant.

Controls: stimulus off except during a calibrated sweep; the range is clear of personnel while radiating; the feed is discharged before it is touched; dust is handled under the facility rule named in the go reference. ITU-R RA.479-5 is the lunar shielded-zone frame already cited in the repository. It does not set the Earth range limit.
Outdoor radiation, if the range is outdoors, needs an authorization: to be confirmed.
That authorization is TBD.

## Data products and file formats

Files are test products. This plan does not write them into `data/` or `results/`. The directory is the one named in the go reference, or TBD if unnamed, with the path recorded in the metadata.

`package3_simulant.csv`. Columns: `utc_start`, `case_id`, `frequency_MHz`, `eps_r`, `tan_delta`, `method`, `repeat_index`.

`package3_impedance.csv`. Columns: `utc_start`, `case_id`, `frequency_MHz`, `r_ohm`, `x_ohm`, `uncertainty_r_ohm`, `uncertainty_x_ohm`, `vna_calibration_id`, `repeat_index`.

`package3_beam.csv`. Columns: `utc_start`, `case_id`, `frequency_MHz`, `zenith_angle_deg`, `azimuth_deg`, `polarization`, `gain_linear`, `a_eff_m2`, `a_eff_is_sky_side` (yes, no, or TBD), `conversion_notes`, `repeat_index`.

`package3_frontend.csv`. Columns: `utc_start`, `frequency_MHz`, `z_in_real_ohm`, `z_in_imag_ohm`, `noise_temperature_K`, `noise_voltage_V_per_sqrt_Hz`, `repeat_index`. Use an empty file with a header if no front end is present, and set `frontend_present: no` in the metadata.

`package3_geometry.csv`. Columns: `length_m`, `radius_or_width_m`, `cross_section`, `height_m`, `simulant_thickness_m`, `simulant_extent_m`.

`package3_metadata.json`. Fields: `package`, `go_reference`, `operator`, `date`, `facility`, `instruments`, `second_permittivity` (or `TBD`), `range_method` (or `TBD`), `repeat_count` (or `TBD`), `checksums`.

Checksums are SHA-256, hex-encoded, in the metadata and in `package3_manifest.sha256`.

## Analysis

Compare sky-side area and the P32 rms with `sim.dipole_em_fullwave` (`python3 -m sim.dipole_em_fullwave`) and with the E1 rows from `sim.dipole_regolith` (`python3 -m sim.dipole_regolith`). The rms formula is the one in `docs/dipole-em-fullwave-v1.md` Section 2.5, with N = 32, B = 10 MHz, and t = 1000 h. Those bandwidth and integration values are the pathfinder planning estimates used inside the formula. They are not an observing time of this package. Do not substitute the measured area into the DEC-005 sensitivity.

Form the comparison at the baseline eps_r = 3 case and at the second permittivity. Place the measured Z_in beside the three-mesh set at 27.315495 MHz and do not score it against one mesh. If the sky-side flag is TBD, report the area comparison as incomplete and still report the measured pattern.

`analysis/package_3_dipole.py` would read these CSVs and write the comparison table. TBD. Not implemented. This plan does not add it.

## Go/no-go gate

This package requires N Oliver's explicit go before any hardware work. The gate is owned by N Oliver.

Entry. The go reference is recorded. Package 1 has been calculated (`docs/dipole-em-fullwave-v1.md`). The Section 5 work order places Package 2 before this package. A technical hold for Package 2 data is not stated in the repository and is TBD. The second permittivity may be TBD at entry; the second-permittivity comparison is then incomplete at exit. Instrument calibrations are recorded before the first stimulus.

Exit. Geometry, simulant permittivity, and Z_in are on file for every case that was authorized. Where a range method was named, A_eff(f) and the sky-side flag are on file, and sky-side area and the P32 rms are tabulated against the Section 5 and Section 6 references. The numerical tolerance is still undefined, so exit is delivery of that comparison, not a pass or fail on area. N Oliver records whether the measurement is sufficient to reopen issue #10. Reopening DEC-008 is a separate decision. This package does not make it. The 30 m^2 placeholder (planning estimate, published) stays until that decision replaces it.

## Cost and schedule

not found / not yet costed (`docs/phase1-program-v1.md` Section 5).

No laboratory duration is stated in the repository. Setup, cure or conditioning of the simulant, and range time are TBD until a schedule is costed. The 1000 h term inside the P32 rms formula is a planning estimate of the pathfinder integration (`docs/dipole-em-fullwave-v1.md` Section 2.5). It is not the duration of this test.
