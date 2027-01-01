# Package 6. Rover placement tolerance test

Status: plan only. No hardware has been operated. This package requires N Oliver's explicit go before any hardware work.

Sources for the quantities below: `docs/phase1-program-v1.md` Sections 5 and 6; `docs/placement-tolerance-v1.md`; `docs/decision-log.md` DEC-009, DEC-010, and DEC-011; `docs/position-cal-multiband-v1.md`; `docs/beamformer-cal-v1.md` Section 11. The program text names this hardware gate as Nick's explicit go (`docs/phase1-program-v1.md` Section 5). This plan states that gate as N Oliver's explicit go.

## Objective and decision link

Measure where a rover or other placement mechanism puts articles relative to a surveyed nominal layout, and record orientation and planarity of that layout. The measurement is evidence for placement and for unknown-position chromatic leakage.

The package produces evidence for the risk-register rows "Placement" and "Unknown-position chromatic leakage" (`docs/phase1-program-v1.md` Section 6). Those rows point at Package 6 and state that the pass/fail statistic is not yet defined. Placement evidence also bears on DEC-009, [issue #11](https://github.com/PixnBits/lunar-21cm-array/issues/11), DEC-010, and [issue #13](https://github.com/PixnBits/lunar-21cm-array/issues/13). `docs/beamformer-cal-v1.md` Section 11 names a measured placement of a 6 by 4 grid at the 0.05 m to 0.20 m level as a ground test that would support or reopen DEC-009. That level is a planning-estimate reference, not a pass/fail statistic (`docs/phase1-program-v1.md` Section 5).

DEC-011 is accepted by N Oliver on 2026-12-31 as a reversible decision-point baseline with reliance gated (`docs/decision-log.md` DEC-011). Reliance is gated. The DEC-010 placement tolerance is not relaxed. `docs/position-cal-multiband-v1.md` still opens with the statement that DEC-011 stays proposed. This plan uses the decision-log status. The leakage numbers below are the calculated results in that note.

This package does not by itself change any decision. It must not be read as a relaxation of the DEC-010 placement tolerance. Position accuracy alone is not a sufficient leakage criterion.

## Quantities and acceptance criteria

`docs/phase1-program-v1.md` Section 5 states the acceptance as not yet defined. The 0.05 m, 0.20 m, and 1.00 m cases are planning estimates in DEC-009, not a pass/fail statistic (`docs/phase1-program-v1.md` Section 5). DEC-010 states that a hopper cannot guarantee the 0.05 m to 0.20 m cases and that no measured rover placement accuracy was found. The rows below are comparison references.

| Quantity | Unit | Acceptance criterion | Source file and value | Label |
| --- | --- | --- | --- | --- |
| Package acceptance | — | Not yet defined. | `docs/phase1-program-v1.md` Section 5. | TBD. N Oliver defines the placement statistic from the measured distribution. |
| DEC-009 placement cases | m | Comparison references only. Not pass/fail. | `docs/decision-log.md` DEC-009; `docs/phase1-program-v1.md` Section 5: 0.05, 0.20, and 1.00. | planning estimate |
| Core phase RMS at 50 MHz at those cases | deg | Comparison references. Not pass/fail. | `docs/placement-tolerance-v1.md` Unknown-offset calibration: 0.702684 at 0.05 m, 2.009451 at 0.20 m, 8.552867 at 1.00 m. | calculated |
| Sensitivity budget at 50 MHz, SNR loss of 10 percent | m | Comparison reference. The 10 percent loss is a planning estimate. The sigma is calculated. Not a pass/fail statistic. | `docs/placement-tolerance-v1.md` Allowable unknown sigma: 1.636429 (0.272927 wavelengths). | calculated |
| Sensitivity budgets at 5, 17, and 27.315495 MHz | m | Comparison references on the same 10 percent rule. Not pass/fail. | `docs/placement-tolerance-v1.md`: 24.223489, 5.204855, and 2.891363. | calculated |
| Re-placement spacing | m | Comparison reference. Re-place, in that study, when the mean minimum nearest-neighbour spacing falls below this value. | `docs/placement-tolerance-v1.md` Re-placement: 15.300000, which is 0.90 of the 17 m core spacing. | planning estimate |
| Sigma where that spacing is crossed | m | Comparison reference. Linear interpolation between the 0.500000 m and 1.000000 m grid points. | `docs/placement-tolerance-v1.md`: 0.576400. | calculated |
| Dipole orientation | 1 | Comparison reference. The study tolerates the orientation while this holds, and marks a larger cross-polar fraction as must-correct. Not this package's pass/fail. | `docs/placement-tolerance-v1.md` Dipole orientation: sin(alpha) <= 0.05. | planning estimate |
| Planarity re-level figure | m | Comparison reference. The study says re-level when a planarity survey exceeds this published figure. Not this package's pass/fail. | `docs/placement-tolerance-v1.md` Summary: published DEX 0.19. | published |
| Halo radial comparison | m | Comparison reference. Compare a ring-radius error with this published figure when that figure is the requirement being applied. | `docs/placement-tolerance-v1.md` Summary: published DEX 0.30. | published |
| HERA position levels | m | Published levels from Orosz et al. 2019 Table 1. Not a rover accuracy and not pass/fail. | `docs/placement-tolerance-v1.md` Allowable unknown sigma: 0.004, 0.02, and 0.1. | published |
| Measured rover placement accuracy and hopper landing accuracy | m | No criterion can be taken from a measurement that was not found. | `docs/decision-log.md` DEC-010; `docs/phase1-program-v1.md` Section 9: not found. | TBD. A measured rover placement accuracy or hopper landing accuracy would resolve this cell. |
| Nominal core spacing and halo radius | m | Reference geometry. The Earth range need not reproduce the halo radius. Do not scale a tolerance to a shorter range by an unstated factor. | DEC-005: core spacing 17; halo radius 500. Both are planning estimates. The core is a 6 by 4 grid. The halo has 8 elements. | planning estimate |
| PR #25 degree-1 conservative horizon allowance at 5 MHz | m | 5 MHz does not meet this allowance at 1000 h or at 10000 h. Not a placement pass/fail, and not a reason to relax DEC-010. | `docs/decision-log.md` DEC-011; `docs/position-cal-multiband-v1.md` Results: 1.053e-7. | calculated |
| Horizon leakage at 17 MHz | 1 | Does not meet at 1000 h or at 10000 h. Comparison, not a placement pass/fail. | `docs/position-cal-multiband-v1.md` Headline table: 2.113e1 at 1000 h and 2.703e0 at 10000.000000 h. A meet would be a ratio at or below 1. | calculated |
| Horizon leakage at 27.315495 MHz | 1 | Does not meet at 1000 h. Meets at 10000 h. Comparison, not a placement pass/fail. | `docs/position-cal-multiband-v1.md` Headline table: 2.312e0 at 1000 h and 2.054e-1 at 10000.000000 h. | calculated |
| Shared-position Monte Carlo RMS on that sky | m | The same residual at every clock. Position at 17 MHz can meet the PR #25 length while leakage does not. | `docs/position-cal-multiband-v1.md` Headline table: 1.313e-6 at 1000 h and 4.577e-7 at 10000.000000 h, at epsilon = 0 and sigma = 0.050000 m, 4 draws. | calculated; the draw count is a planning estimate |
| Simulation realization count | count | Not the hardware repeat count. | `docs/placement-tolerance-v1.md` Definitions: 16. | planning estimate |
| Hardware repeat count, article count, and whether the 500 m ring is on the range | count, m | TBD. | Not stated as a test configuration. | TBD |

The leakage that does not meet at 17 MHz, at either integration, and at 27.315495 MHz at 1000 h, is attributed to thermal noise in the per-band gain refit rather than to position error. `docs/position-cal-multiband-v1.md` Gate 4 defines the comparison column by holding the position error at the joint Cramér-Rao bound and fitting degree-1 gains to the same noisy visibilities. The 5 MHz section of that note states that this column matches the thermal leakage and that the thermal leakage is therefore not the position residual alone. The Gate 4 ratios of Monte Carlo horizon leakage to that column are 1.047e0 and 1.147e0 at 17 MHz and 1.068e0 at 27.315495 MHz and 1000 h (calculated). Position accuracy alone is not a sufficient leakage criterion.

N Oliver can define the placement statistic from a measured distribution of placement error, in metres, in a stated frame, with the survey uncertainty reported separately, together with measured orientation and planarity. Defining a leakage criterion also needs a leakage statistic. A placement error inside 0.05 m to 0.20 m does not supply that statistic. The DEC-010 tolerance stays where it is until a shared-position multi-band solver is demonstrated and the sky-model sensitivity is re-quantified (DEC-011). The multiband note is a calculated demonstration on one synthetic sky. It is not a hardware result, and it does not relax the tolerance.

## Setup and equipment class

Survey instrument. Rover or other placement mechanism. Articles standing in for dipoles or for their mounting points. The reference geometry is the P32 core, a 6 by 4 grid at 17 m, and eight halo positions on a 500 m ring (planning estimates, DEC-005). How many of those positions the Earth test actually places, and whether the halo radius is the full 500 m, are TBD in the go reference.

No rover model, survey-instrument model, part number, vendor, or price is selected. No measured rover accuracy is available to use as a specification. The survey uncertainty of the instrument used on the day is measured or taken from that instrument's own calibration record and is written in the metadata. It is not assumed.

The lunar traverse figures in DEC-010 are a deployment budget. The 0.05 m/s speed is a planning estimate. The 5073.063379 m round trip is calculated. Neither is the speed or the path length of this test.

## Procedure

1. Confirm the go reference authorizes moving hardware and names the mechanism, the article count, the nominal coordinates, and whether halo positions are included. If the article count or the coordinates are absent, do not move the mechanism. Safety controls in the next section are part of the same go reference.
2. Pre-test checks, mechanism stopped and locked out. Walk the path with the mechanism unpowered. Mark the nominal positions from the go reference. Record the frame: origin, axes, and the distance unit. Measure the survey instrument against its calibration record and write down the survey uncertainty. If that uncertainty is unknown, record it as TBD and continue only if the go reference allows a relative survey. Do not insert the HERA or DEX numbers as the instrument accuracy.
3. Calibrate the survey instrument at the start of the day and again at the end. Record both calibrations. If the end calibration disagrees with the start by more than the stated uncertainty, keep the data and flag the disagreement. Do not delete the run.
4. Place each article with the mechanism. After each placement, stop and lock out the mechanism before anyone approaches the article. Survey the as-placed position and the dipole orientation angle alpha. Survey the heights used for planarity. Record the time, the operator, and any manual intervention. A manual nudge is data: record it, and do not describe the result as an untouched rover placement.
5. Compute, without applying a pass/fail limit, the offset from each nominal coordinate, the minimum nearest-neighbour spacing, the mean of those minima if more than one neighbour pair exists, sin(alpha) for each article, and a planarity figure defined in the go reference. If the go reference does not define the planarity figure, report the raw heights and mark the planarity statistic TBD. Compare the numbers with the table above only as references. The 0.05 m, 0.20 m, and 1.00 m cases are not pass/fail. The 15.300000 m spacing, sin(alpha) <= 0.05, the DEX 0.19 m planarity figure, and the DEX 0.30 m location figure are not pass/fail for this package.
6. Halo positions, if included. Record radial and azimuthal offsets from the nominal ring. If the range is shorter than 500 m (planning estimate), record the range that was used and do not rescale the 0.30 m comparison figure (published).
7. Repeats. The placement study uses 16 realizations (planning estimate). That number is not the hardware repeat count. The hardware count is the one in the go reference. If it is absent, perform one placement of the authorized set, label the repeat count TBD, and do not treat one placement as a standard deviation.
8. The position files are an input a later leakage assessment can use. They do not show that the leakage allowance is met. State in the metadata, in words, that position accuracy alone is not a sufficient leakage criterion and that the DEC-010 tolerance is not relaxed. At 5 MHz the allowance of 1.053e-7 m is not met at 1000 h or at 10000 h (calculated; `docs/decision-log.md` DEC-011).
9. Shutdown. Stop the mechanism, apply lockout, and secure the survey instrument. Copy the data products and write checksums before the articles are moved again. A move after the survey invalidates the file unless a new survey is written.

## Safety and regulatory constraints

The hazard is moving machinery: crush, pinch, tip-over, and collision with personnel, plus electrical hazard on the mechanism and on any powered article. A machinery-safety standard for the mechanism actually used: to be confirmed.
Numeric limits, including a speed limit, are TBD. The 0.05 m/s figure in DEC-010 is a planning estimate for a lunar traverse duration. It is not a safety limit for this test.

Controls: an exclusion zone while the mechanism moves; a tested emergency stop; lockout before anyone enters the placement path or touches an article; a banksman or an equivalent single person in charge of motion, as the facility defines; no personnel on the path during motion; the mechanism is unpowered during survey. Outdoor radio transmission is not part of this package unless the go reference adds it, in which case the Package 2 and Package 4 transmission constraints apply and a separate authorization is required.

## Data products and file formats

Files are test products. This plan does not write them into `data/` or `results/`. The directory is the one named in the go reference, or TBD if unnamed.

`package6_nominal.csv`. Columns: `article_id`, `x_m`, `y_m`, `z_m`, `role` (`core` or `halo`).

`package6_placed.csv`. Columns: `utc`, `article_id`, `repeat_index`, `x_m`, `y_m`, `z_m`, `alpha_deg`, `manual_intervention` (yes or no), `survey_uncertainty_m`.

`package6_summary.csv`. Columns: `repeat_index`, `mean_min_nn_m`, `worst_min_nn_m`, `planarity_m` (blank if TBD), `max_abs_sin_alpha`, `max_radial_error_m` (blank if no halo). These columns are descriptive. They do not contain a pass/fail flag.

`package6_metadata.json`. Fields: `package`, `go_reference`, `operator`, `date`, `site`, `frame`, `mechanism_class`, `survey_instrument_class`, `survey_uncertainty_m` (or `TBD`), `article_count`, `halo_radius_commanded_m` (or `not_included`), `repeat_count` (or `TBD`), `dec010_tolerance_relaxed` with the fixed value `no`, `position_accuracy_sufficient_for_leakage` with the fixed value `no`, `checksums`.

Checksums are SHA-256, hex-encoded, in the metadata and in `package6_manifest.sha256`.

## Analysis

Compare the measured offsets with `sim.placement_tolerance` (`python3 -m sim.placement_tolerance`). The comparison reads the sensitivity budget, the spacing crossing, the orientation threshold, and the DEX figures as the study defines them. It does not turn them into a pass/fail for this package. Phase RMS at 50 MHz for a stated sigma remains the calculated reference from that module and from `sim.beamformer_cal`.

Leakage context is `sim.position_cal_multiband` (`python3 -m sim.position_cal_multiband`), `sim.position_cal`, and `sim.cal_smoothing`. Those modules are calculations on synthetic skies. They do not ingest a rover file. Report the measured placement distribution beside the PR #25 allowances and beside the headline leakage flags. Do not state that a measured sigma inside the DEC-009 band meets the 5 MHz allowance of 1.053e-7 m (calculated, DEC-011). The calculated record says that allowance is not met at 1000 h or at 10000 h.

`analysis/package_6_placement.py` would read the placement CSVs and write the offset table and the reference comparison. TBD. Not implemented. This plan does not add it.

## Go/no-go gate

This package requires N Oliver's explicit go before any hardware work. The gate is owned by N Oliver.

Entry. The go reference authorizes the named mechanism and names the articles, the nominal coordinates, and the safety controls. The operator records, before motion, that the DEC-010 placement tolerance is not relaxed and that the 0.05 m to 0.20 m band is not a pass/fail statistic. The Section 5 work order places this package last. A technical hold for Packages 2 through 5 is not stated beyond that order and is TBD. Survey calibration is recorded before the first placement.

Exit. Nominal and as-placed coordinates exist for every authorized article, with survey uncertainty and any manual intervention. Summary statistics are present and are labelled as references. The metadata flags `dec010_tolerance_relaxed` and `position_accuracy_sufficient_for_leakage` are both `no`. N Oliver records whether the measured distribution is enough to define a pass/fail statistic. That record does not change DEC-009, DEC-010, or DEC-011, and it does not relax the placement tolerance.

## Cost and schedule

not found / not yet costed (`docs/phase1-program-v1.md` Section 5).

No test duration is stated in the repository. It is TBD until a schedule is costed. The 16 realizations in `docs/placement-tolerance-v1.md` are a planning estimate inside the simulation. They are not a hardware schedule. The lunar traverse time in DEC-010 is a deployment budget. It is not the duration of this test.
