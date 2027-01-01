# Package 2. Shielded-chamber emissions and filter measurements

Status: plan only. No hardware has been operated. This package requires N Oliver's explicit go before any hardware work.

Sources for the quantities below: `docs/phase1-program-v1.md` Sections 5 and 6; `docs/emissions-budget-v1.md` Sections 2, 3, 4, 7, and 8; `docs/decision-log.md` DEC-007; `docs/night-power-trade-v1.md` Section 6. The program text names this hardware gate as Nick's explicit go (`docs/phase1-program-v1.md` Section 5). This plan states that gate as N Oliver's explicit go.

## Objective and decision link

Measure conducted and radiated emissions, feedthrough and enclosure attenuation, and picket-fence bin occupancy of candidate element electronics, and of the power-electronics articles already named for the same chamber class. Refer each radiated measurement to an antenna temperature and compare it with the adopted allowed temperature.

The package produces evidence for DEC-007 and for [issue #8](https://github.com/PixnBits/lunar-21cm-array/issues/8). It is the 2027 test named for the risk-register row "In-band self-interference" (`docs/phase1-program-v1.md` Section 6). A measured emission that replaces the MIL-STD-461G RE102 reference levels is a re-evaluation trigger on that issue. The same measurements inform the power-electronics emissions item in Package 5 (`docs/emissions-budget-v1.md` Section 8; `docs/night-power-trade-v1.md` Section 6, item 3).

This package does not by itself change any decision. No enclosure shielding effectiveness is assumed (DEC-007). Alternative (d), picket-fence flagging instead of attenuation, receives no decibel credit.

## Quantities and acceptance criteria

The acceptance criterion is defined. A measured emission, referred to the antenna, is at or below the adopted allowed temperature at each study frequency. That temperature is the stricter of the published 15 mK limit and the per-element radiometer for 10 MHz and 1000 h (`docs/phase1-program-v1.md` Section 5; `docs/emissions-budget-v1.md` Section 4, calculated).

The referral uses the method in `docs/emissions-budget-v1.md` Section 3. Two inputs of that referral are not selected:

- Collecting area. The budget carries `dipole_1p64` and the 30 m^2 planning estimate. The program does not name which area is binding.
- Distance from the electronics to the science antenna. The separation is not defined. The 1 m distance is a planning estimate for an element's own electronics, and the 1 m rows are inside the near-field boundary at 5, 17, and 27.315495 MHz (calculated). Those rows are reference couplings, not design values (DEC-007).

Until N Oliver records the binding area and the binding distance in the go reference, the package reports the measured spectra and both referrals at the distances already in the budget. It does not collapse those rows to a single pass or fail. A pass against the adopted temperature is claimed only for a row whose area and distance N Oliver has marked binding, and only when that row is outside the near-field flag.

| Quantity | Unit | Acceptance criterion | Source file and value | Label |
| --- | --- | --- | --- | --- |
| Adopted allowed temperature at 5 MHz | mK | Referred emission at or below this value | `docs/emissions-budget-v1.md` Section 4; `docs/phase1-program-v1.md` Emissions ledger: 15.000. Criterion 1 binds. The 15 mK limit is published (Bassett et al. 2020, as cited there). | calculated |
| Adopted allowed temperature at 17 MHz | mK | Referred emission at or below this value | Same sources: 12.363. Criterion 2 binds. | calculated |
| Adopted allowed temperature at 27.315495 MHz | mK | Referred emission at or below this value | Same sources: 3.778. Criterion 2 binds. | calculated |
| Adopted allowed temperature at 50 MHz | mK | Referred emission at or below this value | Same sources: 0.833. Criterion 2 binds. | calculated |
| Core-spacing adopted attenuation, one emitter, dipole area, far field | dB | Comparison reference. Not the acceptance. The acceptance is the referred temperature. | `docs/emissions-budget-v1.md` Section 7; `docs/phase1-program-v1.md` Section 6: 69.735 to 107.182 at 17 m. | calculated |
| Halo-radius adopted attenuation, one emitter, dipole area, far field | dB | Comparison reference. Not the acceptance. | `docs/phase1-program-v1.md` Emissions ledger: 40.365 to 77.812 at 500 m. | calculated |
| Four incoherent neighbors, added to one emitter | dB | Comparison reference. Not the acceptance. | `docs/emissions-budget-v1.md` Section 7: +6.021. The minimum becomes 75.756. | calculated |
| Unmet attenuation after the largest published 10 MHz feedthrough | dB | Comparison reference. Not spare margin and not an assumed enclosure. | `docs/emissions-budget-v1.md` Section 5 and Section 7: 1.756 remains after 74 dB on the minimum four-neighbor core-spacing dipole row. | calculated; 74 dB is published |
| Feedthrough minimum insertion loss at 10 MHz | dB | Not an acceptance at 5, 17, 27.315495, or 50 MHz. No value is interpolated. The measurement replaces this column at the study frequencies. | `docs/emissions-budget-v1.md` Section 2.4: 21 (10 nF), 34 (47 nF), 40 (100 nF), 52 (470 nF), 60 (1000 nF), 74 (4700 nF). | published |
| Element-enclosure shielding effectiveness at 5–50 MHz | dB | No value is assumed. A measured value is recorded and is not subtracted unless N Oliver adopts it in a later decision. | `docs/emissions-budget-v1.md` Section 2.4 and Section 9: not found in the sources reviewed. | TBD. Measured in this package if an enclosure is present. N Oliver adopts it, if at all, in a later decision. |
| RE102 reference levels from 2 MHz to 100 MHz | dBµV/m | Reference levels, not measurements of project hardware and not the acceptance. | `docs/emissions-budget-v1.md` Section 2.2: 24, 34, and 44. Which curve a space procurement would apply is not established. | published |
| RE102 measurement bandwidth | kHz | Use these bandwidths for the emission measurement unless the go reference names another. Do not apply a bandwidth correction factor to the reported spectrum. | `docs/emissions-budget-v1.md` Section 2.2, citing MIL-STD-461G Table II: 10 at 5, 17, and 27.315495 MHz; 100 at 50 MHz. | published |
| Measurement-antenna distance from the test-setup boundary | m | Chamber geometry for the radiated measurement. This is not the undefined own-electronics separation. | `docs/emissions-budget-v1.md` Section 2.2, citing MIL-STD-461G 5.18.3.3: 1. | published |
| Near-field boundary, λ / (2π) | m | A referral with distance below this boundary is a reference coupling, not a design value. | `docs/emissions-budget-v1.md` Section 5: 9.54269e0 at 5 MHz, 2.80667e0 at 17 MHz, 1.74675e0 at 27.315495 MHz, 9.54269e-1 at 50 MHz. | calculated |
| Picket-fence bin occupancy | bins | Record which bins are occupied. No decibel credit. No harmonic list is adopted. | `docs/emissions-budget-v1.md` Section 8, item 3, and Section 9. | TBD. This package records the occupied bins. No adopted harmonic list exists from which to calculate a loss. |
| Repeat count | count | TBD. The count N Oliver writes in the go reference is the count that will be used. | Not stated in the program. | TBD |

N Oliver can adopt a binding area and a binding distance, and can set a repeat count, from the measured spectra plus the two open referral inputs above. That selection is what turns the delivered referrals into a single pass or fail against the adopted temperatures. The temperatures themselves are already defined.

## Setup and equipment class

Shielded chamber. Spectrum receiver. Measurement antenna. Conducted-emissions coupling fixture. Signal source and receiver, or a vector network analyzer, for insertion loss. The articles named in `docs/emissions-budget-v1.md` Section 8 are candidate digitizer, processor, buffer, power-converter, and link-terminal electronics. DEC-004 and `docs/night-power-trade-v1.md` Section 6, item 3, name candidate chargers, converters, and battery-management electronics for the same class of measurement. Which physical articles are present is written in the go reference.

No part number, vendor, or price is selected here. The published feedthrough insertion-loss column is a comparison table, not a selected part. Chamber shielding effectiveness of the facility used for this package is TBD. It is determined by that facility's own specification or by a measurement recorded in the metadata. The published 100 dB figure for a Chang'e-4 test chamber (`docs/emissions-budget-v1.md` Section 2.3) is a chamber specification in that paper. It is not this facility and it is not subtracted.

The RE102 antenna distance and the Table II bandwidths cited above are the only instrument settings taken from a cited standard. Antenna type, detector mode, and the conducted-fixture class are TBD until the go reference names them.

## Procedure

1. Confirm that the go reference from N Oliver is on file and that it identifies the articles. If it also names the binding collecting area, the binding referral distance, the repeat count, the antenna type, and the conducted-fixture class, copy those fields into the metadata. Absent fields stay TBD. Do not start if the go reference is absent.
2. Pre-test checks, with transmitters off and articles unpowered. Identify every cable, the measurement antenna, the spectrum receiver, and the insertion-loss instrument. Record serial or facility identifiers as marked on the instruments. Confirm the chamber contains no unrelated emitter. Record the as-built spacing from each article to the measurement antenna and, if an enclosure is present, whether the measurement is inside or outside that enclosure.
3. Calibrate the spectrum receiver, the measurement antenna factor, and the insertion-loss instrument against the calibration artifacts named by the facility. Record the calibration identifier and date for each. Set the receiver bandwidth to the Table II values in the quantities table unless the go reference names another bandwidth. Do not apply a bandwidth correction factor to the reported spectrum (published statement of MIL-STD-461G 4.3.10.3.1, as cited in `docs/emissions-budget-v1.md` Section 2.2).
4. Ambient sweep from 5 MHz to 50 MHz (planning estimate, published) with articles unpowered, in the radiated geometry and in the conducted geometry. Store the sweeps.
5. Conducted emissions. Power one article at a time in the configuration named in the go reference. Sweep 5 MHz to 50 MHz. If the conducted-fixture class is still TBD, skip this step, record the skip, and do not substitute an unstated fixture.
6. Radiated emissions. Place the measurement antenna 1 m from the front edge of the test-setup boundary. Power one article at a time. Sweep 5 MHz to 50 MHz. Include the study frequencies 5, 17, 27.315495, and 50 MHz in the stored spectrum. Then measure any combined configuration the go reference names. If no combination is named, leave the combined configuration TBD.
7. Insertion loss of each feedthrough or filter the go reference names, at 5, 17, 27.315495, and 50 MHz. Record the published 10 MHz column beside the measurement when the device is one of the six tabulated capacitance rows. Do not interpolate that column. If no device is named, record insertion loss as TBD.
8. Enclosure attenuation at the same four frequencies, if an enclosure is part of the article. Measure it. Do not enter an assumed shielding effectiveness. If no enclosure is present, record that none was measured.
9. Picket-fence check. Power the article with its own clock. Record the clock frequency as implemented and the spectral bins inside 5–50 MHz (planning estimate, published) that the clock and its harmonics occupy. No project harmonic list exists to check against. Apply no decibel credit.
10. Repeats. Perform steps 4 through 9 once. If the go reference sets a repeat count, perform that count and keep every repeat. If it does not, the repeat count remains TBD and the single pass is the delivered measurement, not a statistical sample.
11. Shutdown. Set sources to zero, unpower every article, and return the chamber to the pre-test state. Copy the files in "Data products and file formats" and write their checksums before leaving the facility.

## Safety and regulatory constraints

The hazard is powered radio-frequency equipment inside a shielded chamber: shock, stored energy in filters and converters, and human exposure to the radiated field. A radiated measurement can also emit out of the chamber if a door or a feedthrough is open.

An RF-exposure limit for personnel during this test: to be confirmed.
Numeric exposure limits are TBD. They are not taken from MIL-STD-461G. That standard, as used in this repository, sets the RE102 reference levels and the measurement method cited above. It is not cited here as a human-exposure limit.

Earth authorization for any radiator that is not closed inside the chamber: to be confirmed.
The applicable license or laboratory rule is TBD. ITU-R RA.479-5, as cited in `docs/halo-link-v1.md` Section 3 and `docs/decision-log.md` DEC-010, is the lunar shielded-zone frame. It does not set the Earth chamber limit.

Controls, all generic: the go reference is present before power is applied; the chamber is closed during radiated sweeps; personnel are outside the radiated volume while an article is powered; interlocks or an equivalent door control are used if the facility provides them; conductors are discharged and lockout is applied before a connection is changed; an abort condition recorded in the go reference removes power. The numeric content of that abort condition is TBD until N Oliver writes it.

CISPR 32 / EN 55032 Class B is the radiated-limit family recorded in `docs/emissions-budget-v1.md` Section 2.3. No number from that family is used.
A numeric radiated limit from that family: to be confirmed.

## Data products and file formats

Files are test products. This plan does not write them into `data/` or `results/`. The directory is the one named in the go reference. If none is named, the directory is TBD and the files are still written to the location the operator records in the metadata.

`package2_radiated.csv`. One row per spectrum sample. Columns: `utc_start`, `article_id`, `configuration`, `frequency_MHz`, `bandwidth_Hz`, `e_field_dBuV_per_m`, `antenna_distance_m`, `polarization`, `ambient` (yes or no), `repeat_index`. If the receiver reports a unit other than dBµV/m, store that unit in `package2_metadata.json` and store the unconverted reading in `e_field_reported` with `e_field_dBuV_per_m` left blank. Do not apply an unstated conversion.

`package2_conducted.csv`. Columns: `utc_start`, `article_id`, `configuration`, `frequency_MHz`, `bandwidth_Hz`, `reading`, `reading_unit`, `fixture_class`, `ambient`, `repeat_index`.

`package2_insertion_loss.csv`. Columns: `utc_start`, `device_id`, `frequency_MHz`, `insertion_loss_dB`, `published_10_MHz_dB` (blank unless the device is one of the six tabulated rows), `repeat_index`.

`package2_enclosure.csv`. Columns: `utc_start`, `article_id`, `frequency_MHz`, `attenuation_dB`, `notes`. Use an empty file with a header, plus a metadata flag `enclosure_present: no`, when no enclosure is measured.

`package2_picket.csv`. Columns: `utc_start`, `article_id`, `clock_Hz`, `bin_center_MHz`, `occupied` (yes or no).

`package2_metadata.json`. Fields: `package`, `go_reference`, `operator`, `date`, `facility`, `instruments` (class, identifier as marked, calibration date, calibration reference), `articles`, `binding_area` (or `TBD`), `binding_distance_m` (or `TBD`), `repeat_count` (or `TBD`), `chamber_shielding_dB` (or `TBD`), `checksums`.

Checksums are SHA-256 of each data file, hex-encoded, stored in the metadata and in `package2_manifest.sha256` with one `hash  filename` line per file.

## Analysis

Compare the referred temperatures with `sim.emissions_budget` (`python3 -m sim.emissions_budget`). The referral is the Section 3 method of `docs/emissions-budget-v1.md`: field to power flux, power flux times the stated area, power divided by k and by the measurement bandwidth. Report both `dipole_1p64` and the 30 m^2 planning estimate. Keep the near-field flag. Do not floor a negative margin. Do not credit picket-fence flagging. Do not subtract an enclosure attenuation that was not measured. Feedthrough insertion loss is subtracted only where a measured value at that frequency exists; the published 10 MHz column is not interpolated onto the study frequencies.

`analysis/package_2_emissions.py` is the stub that would read the CSVs and write the referral table. TBD. Not implemented. This plan does not add it.

The existing module regenerates the calculated ledger. It does not read chamber files. Running it is a comparison against the adopted temperatures, not a reduction of the measurement.

## Go/no-go gate

This package requires N Oliver's explicit go before any hardware work. The gate is owned by N Oliver.

Entry. The go reference is recorded. It names the articles. Computational Package 1 is complete and is not a hardware input to this package. No earlier hardware package exists. Instrument calibration identifiers are recorded before the first powered sweep. Binding area, binding distance, repeat count, antenna type, and conducted-fixture class may be TBD at entry; those TBDs limit what may be called a pass, and they do not replace the go.

Exit. The data products and checksums exist. Ambient sweeps exist. Each powered configuration in the go reference has a radiated spectrum from 5 MHz to 50 MHz (planning estimate, published), or a recorded skip with a reason. Referrals at both areas and at the budget distances are tabulated, with near-field flags. N Oliver records whether any binding row meets the adopted temperatures. That record does not by itself change DEC-007. A trigger on issue #8 reopens the decision. It does not authorize further hardware.

## Cost and schedule

not found / not yet costed (`docs/phase1-program-v1.md` Section 5).

No duration for setup, sweeps, or repeats is stated in the repository. Any such duration is TBD until a schedule is costed. The 10 MHz and 1000 h figures in the radiometer are planning estimates that define Criterion 2 (`docs/emissions-budget-v1.md` Section 2.1). They are not the duration of this test.
