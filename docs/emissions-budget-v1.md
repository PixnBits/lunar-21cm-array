# Element self-interference emissions and shielding budget, v1

- **Date:** 2026-12-29
- **Status:** DEC-007 Accepted (2026-12-29), decision point ([issue #6](https://github.com/PixnBits/lunar-21cm-array/issues/6))
- **Model:** `sim/emissions_budget.py` (`python3 -m sim.emissions_budget`)
- **Layout:** P32, DEC-005. Halo link: DEC-006. Core night power: DEC-004.

Quantitative statements are labeled measured, calculated, planning estimate, or published. "Published" means a cited source states the value. Where a figure is absent from the sources in Section 10, the text says so. No project hardware has been measured. The emitter levels below are published limits used as reference levels. They are not measurements of the digitizer, processor, buffer, power converter, or link terminal.

Regenerate the tables with `python3 -m sim.emissions_budget`. The same blocks are written to `results/emissions_budget_v1.md`. The full grid is `results/emissions_budget_v1.csv`.

## 1. Scope

[issue #6](https://github.com/PixnBits/lunar-21cm-array/issues/6) records that no shielding or filtering requirement exists for the digitizer, processor, buffer, and link-terminal electronics on each element. Those electronics radiate whichever link option is chosen. This study sets the Phase-1 allowed in-band emission at each receiving antenna and the attenuation those electronics must provide against the reference levels in Section 2.

The layout is P32: a 24-element wired core on a 6 by 4 grid at 17 m, plus 8 halo elements on a 500 m ring (planning estimates; DEC-005). The maximum baseline of that layout is 1000.000 m (calculated). The band is 5-50 MHz (planning estimate, published in the pathfinder reference). The study frequencies are 5 MHz, 17 MHz, 27.315495 MHz, and 50 MHz. 27.315495 MHz is the z = 51 evaluation frequency of the pathfinder reference (calculated; `observed_frequency_hz(51)`).

The requirement applies to every element and every link option. DEC-006 selects a free-space optical halo link. That choice does not remove the electronics on the element. DEC-004 records power-system practices for the wired core. Those practices are complementary. This study does not assign them a decibel credit.

The study does not select an enclosure, a filter part, a clock frequency, or a landing site. It does not operate a transmitter.

## 2. Sources and published levels

### 2.1 Allowed emission

Bassett et al. 2020, driven by DAPPER, use a 15 mK limit (published). They report RFI about 10 dB above the galaxy and a galaxy temperature of about 75,000 K at 17 MHz. That case is 77.0 dB, and they adopt −80 dB (published). Section 4 reproduces 77.0 dB from those inputs. The sky-temperature law is not part of that check.

The sky temperature used here is Tsky = 5000 K × (ν / 50 MHz)^(−2.5) (planning estimate, published; Polidan et al. 2024, eq. 2), the same law as `system_temperature_k` in the pathfinder reference. Sky noise only. One polarization. `docs/site-ranking-v2.md` reports 90.2 dB at 5 MHz. That figure adds Bassett's approximate 10 dB to the sky ratio. The sky ratio in this study does not add it. At 5 MHz the sky ratio is 80.229 dB (calculated). Adding 10 dB gives 90.229 dB, which rounds half-up to 90.2 dB at one decimal place (calculated). The two documents use the same inputs and answer different questions.

Bandwidths and integration times are planning estimates taken from the pathfinder reference: 10 MHz and 1000 h; one channel, (50 − 5) MHz / 3750 = 12000 Hz, and 1000 h; the same 12000 Hz channel and a 60 s dump; 1 MHz and 1000 h. The chosen Criterion 2 case is 10 MHz and 1000 h. The other three pairs are sensitivity cases.

### 2.2 MIL-STD-461G RE102

MIL-STD-461G, 11 December 2015, Figure RE102-3, is captioned "RE102 limit for aircraft and space system applications" (published, p. 116). From 2 MHz to 100 MHz the curves are flat at 24 dBµV/m (fixed-wing external, 2 MHz to 18 GHz, and helicopters), 34 dBµV/m (fixed-wing internal, less than 25 m nose to tail), and 44 dBµV/m (fixed-wing internal, 25 m or more nose to tail) (published). Above 100 MHz the curves rise. Below 2 MHz the external curve slopes. This study uses only the flat levels. All three are carried.

The caption covers space systems. The curve labels name aircraft categories. Paragraph 5.18.1.f states that the space applicability is 10 kHz to 18 GHz (published). Paragraph 5.18.2 says the limits are Figures RE102-1 through RE102-4 and does not name a curve (published). Which curve a space procurement would apply is not established here.

The measurement antenna is 1 m from the front edge of the test-setup boundary (published; 5.18.3.3c(2)(b)1). Table II gives the 6 dB receiver bandwidths used for emission testing (published; 4.3.10.3.1): 10 kHz from 150 kHz to 10 MHz, 10 kHz from 10 MHz to 30 MHz, and 100 kHz from 30 MHz to 1 GHz. The same paragraph says larger bandwidths may be used and that no bandwidth correction factors shall be applied to the test data because of that choice (published). At the study frequencies the applicable row is 10 kHz at 5, 17, and 27.315495 MHz, and 100 kHz at 50 MHz. The shared Table II endpoint at 30 MHz is assigned to the 100 kHz row. Exactly 150 kHz is outside the rows used here.

Figure RE102-3 (printed p. 116), Table II, and paragraphs 4.3.10.3.1, 5.18.1, 5.18.2, and 5.18.3.3 were read from the cited MIL-STD-461G file. Both Table II rows from 150 kHz to 30 MHz are 10 kHz. The numbers used here are those rows.

### 2.3 Other published emission context

CISPR 32 / EN 55032 Class B radiated limits apply from 30 MHz upward. A verified numeric limit from a primary source: not found in the sources reviewed. No secondary numeric limit is used.

Zhu et al. 2020 (Chang'e-4 lander) state that EMC tests found the lander EMI very intense, so all target emissions are hidden (published). Ground tests used a semi-anechoic chamber with guaranteed shielding effectiveness of 100 dB from 100 kHz to 18 GHz (published). Adaptive cancellation reduced lander noise by about 20 to 40 dB over 0.1-40 MHz (published). The injected test tones are generator settings, not measured lander field levels. A measured lander field strength in physical units: not found in the sources reviewed. The 100 dB figure is a test-chamber specification. It is not an element-enclosure attenuation, and it is not subtracted in this budget.

Hibbard et al. 2025 (ROLSES-1) state that channels contaminated by electronic noise from the lander and the ROLSES-1 power source were identified and removed, and that only the least noisy monopole's five minutes of waveforms were used for calibration (published). A quantitative lander emission level: not found in the sources reviewed.

LuSEE-Night, as used here: the preliminary design review states that the lander is shut down after commissioning, that the RF front-end amplifiers are shielded, and that all switching circuitry is slaved to a master clock (published; Zenodo record 8173062). The flight spectrometer paper states that subsystems are separated by an EMI shielding enclosure, that harnesses are shielded, and that picket-fence synchronization to a 100 kHz system clock produces narrow lines every 100 kHz, with a spectral resolution of 25 kHz (published; OSTI 2500292). The power-distribution paper states that switching regulation is synchronized to the clock so self-generated EMI is confined to well-defined bins, and that the PCDU hibernates during night measurements (published; OSTI 3028965). A numeric shielding-effectiveness or emission requirement for LuSEE-Night: not found in the sources reviewed.

FARSIDE states that the power and EMI design considers converter switching rates and harmonics in the science band, that converters are synchronized to a common reference, and that raw data are carried on optical fiber with no ingress path there (published; Burns et al. 2019). A numeric element emission limit: not found in the sources reviewed. The night-power trade records two further published statements from the same report: each node uses an AC/DC rectifier and an LT3042 linear regulator, with no switching regulators in the node (Sec. 4), and converters are synchronized to a common reference (Sec. 4.5.1). Neither statement is a numeric limit.

Polidan et al. 2024 (FarView) state that RF shielding of all electronics is of much concern and that methods to eliminate RF interference from observatory electronics will be addressed in the design study (published). A numeric limit: not found in the sources reviewed.

### 2.4 Feedthrough insertion loss

The Spectrum Control panel-mount DC single-line feedthrough datasheet, approved for release February 2025, tabulates minimum insertion loss for the high-current series (published). The heading uses "db". At 10 MHz the values read from that table are 21 dB (10 nF), 34 dB (47 nF), 40 dB (100 nF), 52 dB (470 nF), 60 dB (1000 nF), and 74 dB (4700 nF). The 1 MHz and 100 MHz columns are included in Section 5 and are not used for the margin. 1 MHz is below the science band. 100 MHz is above it. Cells at 0.01, 0.1, and 1000 MHz are omitted. No value is interpolated to 5, 17, 27.315495, or 50 MHz.

The PDF prints "Optimum performance with proper installation" on the Pi-series tables. The DC table header carries an asterisk. That footnote sentence is not printed on the DC page in the copy reviewed. No installation credit is added.

Element-enclosure shielding effectiveness at 5-50 MHz: not found in the sources reviewed. No enclosure attenuation is assumed.

## 3. Method and assumptions

The calculation is `sim/emissions_budget.py`. Sky temperature, wavelength, A_eff, core spacing, channel width, dump time, and the radiometer helper come from `sim/pathfinder_ref.py`. Wavelength uses c = 299792458 m/s. Temperature uses k = 1.380649 × 10^(−23) J/K. Both are the constants in that module.

**Allowed temperature, per receiving element.** Criterion 1 is the fixed 15 mK limit (published). It is also reported as a sky ratio, 10 log10(Tsky / 15 mK) (calculated). That ratio does not add the 10 dB Bassett offset. Criterion 2 is Tsky / sqrt(B t) for one element (calculated). The adopted allowed temperature at each frequency is the smaller of Criterion 1 and the chosen Criterion 2 case, 10 MHz and 1000 h. An optional array radiometer divides by an extra sqrt(N) with N = 32, the P32 element count (calculated). It is tabulated and not adopted. The per-element case is the requirement.

A persistent narrowband tone does not average down. Lengthening the integration lowers the radiometer temperature as 1/sqrt(t) and tightens Criterion 2 relative to that tone. At fixed bandwidth, T(60 s) / T(1000 h) = 2.44949e2 (calculated).

**Reference field.** A limit L in dBµV/m converts as E = 10^((L − 120) / 20) V/m (calculated). The RE102 reference distance is 1 m (published). The distances used here are 1 m (planning estimate for an element's own electronics; the separation is not defined), 17 m (core spacing, planning estimate), 500 m (P32 halo radius, planning estimate), and 1000.000 m (P32 maximum baseline, calculated). The far-field scaling is E(d) = E(1 m) × 1 m / d (calculated). It is reported on every row. A row is flagged when d < λ / (2π). Equality is not flagged. No near-field correction is applied. The flagged value is not a valid far-field prediction.

**Coupling.** Power flux is S = E^2 / η0 with η0 = 376.730313668 ohm, the free-space impedance used for this budget. Received power is P = S × A (calculated). Two collecting areas are carried. The dipole area is A = 1.64 λ^2 / (4π) (calculated). The directivity 1.64 is the value specified for this budget; the area is what the formula returns, under the name `dipole_1p64`. The other area is A_eff = 30 m^2 (planning estimate, published in the pathfinder reference: Smith and Pober 2025; about 30 m^2 at 30 MHz, Polidan et al. 2024). Polarization and direction averaging are ignored.

The coupling role is `upper_bound_style` only for the dipole formula outside the near field, and only under the further assumptions of co-polar incidence at the peak of a directivity-1.64 pattern. It is not a bound if the directivity exceeds 1.64, if a ground reflection adds in phase, or if the equipment exceeds the RE102 level. The 30 m^2 area is a planning estimate. Outside the near field its role is `reference_coupling`. Inside the near field either area is `reference_near_field`, because the 1/d field is retained without a near-field model.

**Equivalent temperature.** T = P / (k B_meas) (calculated). B_meas is the Table II bandwidth at that frequency. The assumption, labeled here, is that the RE102 limit is the field inside that measurement bandwidth. If the emission is a narrowband tone inside the bandwidth, the temperature is the tone referred to B_meas. If the emission is broadband, the bandwidth used to form T matters. Paragraph 4.3.10.3.1 forbids bandwidth correction factors on reported RE102 data. The division by B_meas is this budget's interpretation of the limit, not a correction applied to a measured spectrum. No such spectrum exists for this project.

**Several emitters.** Incoherent temperatures add as N, which is +10 log10(N) (calculated). Coherent addition is +20 log10(N) and is an upper bound, not the adopted sum (calculated). The counts are N = 1 (the element's own electronics), N = 4 (nearest core neighbors on a rectangular grid, planning estimate; not true at every grid position), N = 23 (other core elements, 24 − 1, calculated), and N = 31 (all other P32 elements, 32 − 1, calculated). Every emitter in a sum is placed at the same distance. The sum is not a sum over the P32 coordinates. N = 31 at 17 m is a same-distance reference, not the layout.

**Required attenuation.** A_req = 10 log10(T_emitter / T_allowed) (calculated), for each frequency, emitter level, distance, area, N, sum mode, and allowed-level criterion. A negative value is margin. It is not floored. The adopted A_req uses the adopted temperature, so it equals the larger of the Criterion 1 attenuation and the chosen Criterion 2 attenuation. The enclosure attenuation still required after one feedthrough is max(0, A_req − IL), with IL the published 10 MHz insertion loss (calculated). The floor is zero. For N > 1 the factor is added before the floor. The remainder is not an assumed enclosure. It is the attenuation still unmet after that filter.

Alternative (c), a limit stricter than 15 mK, is the same function with a different Criterion 1 temperature. The committed tables use 15 mK. Alternative (d), flagging picket-fence bins instead of attenuating, is a policy. It is not given a decibel credit, and no contaminated-bin fraction is calculated.

## 4. Allowed emission

Bassett check at 17 MHz (calculated from published inputs). Galaxy about 75,000 K, RFI about 10 dB above the galaxy, limit 15 mK. The ratio rounds half up to 77.0 dB at one decimal place, which is the published figure. This row does not use the sky-temperature law.

| Galaxy (K) | RFI above galaxy (dB) | Limit (mK) | Ratio (dB) | Ratio at 1 decimal (dB) |
| --- | --- | --- | --- | --- |
| 75000 | 10 | 15.000 | 76.990 | 77.0 |

Allowed antenna temperature per element (calculated). Tsky = 5000 K * (nu/50 MHz)^-2.5 (planning estimate, published; Polidan et al. 2024 eq. 2). Sky noise only. One polarization. Criterion 1 is 15 mK (published). Sky ratio is 10 log10(Tsky / 15 mK) and does not add Bassett's 10 dB offset. Criterion 2 is Tsky / sqrt(B t) for one element. B and t are planning estimates from the pathfinder reference. The chosen case is 10 MHz and 1000 h. Array C2 uses N = 32 and is not the adopted level. Adopted is the smaller of Criterion 1 and the chosen Criterion 2 case.

| nu (MHz) | Tsky (K) | Criterion 1 (mK) | Sky ratio (dB) | C2 10 MHz 1000 h (mK) | C2 12 kHz 1000 h (mK) | C2 12 kHz 60 s (mK) | C2 1 MHz 1000 h (mK) | Array C2 chosen (mK) | Adopted (mK) | Binding |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | 1.58114e6 | 15.000 | 80.229 | 263.523 | 7607.258 | 1863389.981 | 833.333 | 46.585 | 15.000 | criterion_1 |
| 17.000000 | 7.41776e4 | 15.000 | 66.942 | 12.363 | 356.887 | 87419.127 | 39.095 | 2.185 | 12.363 | criterion_2 |
| 27.315495 | 2.26659e4 | 15.000 | 61.793 | 3.778 | 109.051 | 26711.979 | 11.946 | 0.668 | 3.778 | criterion_2 |
| 50.000000 | 5.00000e3 | 15.000 | 55.229 | 0.833 | 24.056 | 5892.557 | 2.635 | 0.147 | 0.833 | criterion_2 |

Criterion 2 scales as 1/sqrt(t) at fixed bandwidth (calculated). The identity is sqrt(1000 h / 60 s). The last column is the 12 kHz temperature ratio at the first study frequency. A persistent narrowband tone does not shrink as 1/sqrt(t). Lengthening the integration lowers the radiometer temperature and tightens Criterion 2 relative to that tone.

| t short (s) | t long (s) | sqrt(t long / t short) | T(60 s) / T(1000 h) |
| --- | --- | --- | --- |
| 60 | 3600000 | 2.44949e2 | 2.44949e2 |

The adopted temperatures are 15.000 mK at 5 MHz, where Criterion 1 binds (`criterion_1`), and 12.363 mK, 3.778 mK, and 0.833 mK at 17, 27.315495, and 50 MHz, where the chosen radiometer binds (`criterion_2`) (calculated). Sky temperatures at those frequencies are 1.58114e6 K, 7.41776e4 K, 2.26659e4 K, and 5.00000e3 K (calculated). The 17 MHz sky temperature is the power-law value. It is not the 75,000 K approximation used in the Bassett check.

The sky ratios are 80.229 dB, 66.942 dB, 61.793 dB, and 55.229 dB (calculated). The Bassett check is 76.990 dB. The two are not the same comparison.

Criterion 1 lies 12.447 dB below the chosen Criterion 2 temperature at 5 MHz (calculated; 10 log10 of the ratio of the two temperatures). The chosen radiometer lies 0.840 dB, 5.989 dB, and 12.553 dB below 15 mK at 17, 27.315495, and 50 MHz (calculated). That swing, about 12 dB at the two ends of the band, is the whole difference between alternatives (a) and (b) for the chosen bandwidth and integration. The 12 kHz, 1000 h radiometer is 7607.258 mK, 356.887 mK, 109.051 mK, and 24.056 mK (calculated), all above 15 mK, so Criterion 1 would bind at every study frequency for that pair. A 60 s dump is looser than the 1000 h radiometer by 2.44949e2, or 23.891 dB (calculated). The array column is tighter than the per-element radiometer by 7.526 dB (calculated; 5 log10(32)). It is not the adopted level. At 5 MHz the array value is 46.585 mK, still above 15 mK (calculated).

## 5. Coupling and required attenuation

Near-field flag (calculated). Flagged when d < lambda/(2 pi). The 1/d field is still reported on flagged rows. No near-field correction is applied. 1 m is a planning estimate for an element's own electronics; the separation is not defined. 17 m is the core spacing (planning estimate). 500 m is the P32 halo radius (planning estimate). The maximum baseline is 1000.000 m (calculated).

| nu (MHz) | lambda (m) | lambda at 2 decimals (m) | lambda/(2 pi) (m) | distance (m) | role | near field |
| --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | 5.99585e1 | 59.96 | 9.54269e0 | 1.000 | own_electronics | yes |
| 5.000000 | 5.99585e1 | 59.96 | 9.54269e0 | 17.000 | core_spacing | no |
| 5.000000 | 5.99585e1 | 59.96 | 9.54269e0 | 500.000 | halo_radius | no |
| 5.000000 | 5.99585e1 | 59.96 | 9.54269e0 | 1000.000 | p32_max_baseline | no |
| 17.000000 | 1.76349e1 | 17.63 | 2.80667e0 | 1.000 | own_electronics | yes |
| 17.000000 | 1.76349e1 | 17.63 | 2.80667e0 | 17.000 | core_spacing | no |
| 17.000000 | 1.76349e1 | 17.63 | 2.80667e0 | 500.000 | halo_radius | no |
| 17.000000 | 1.76349e1 | 17.63 | 2.80667e0 | 1000.000 | p32_max_baseline | no |
| 27.315495 | 1.09752e1 | 10.98 | 1.74675e0 | 1.000 | own_electronics | yes |
| 27.315495 | 1.09752e1 | 10.98 | 1.74675e0 | 17.000 | core_spacing | no |
| 27.315495 | 1.09752e1 | 10.98 | 1.74675e0 | 500.000 | halo_radius | no |
| 27.315495 | 1.09752e1 | 10.98 | 1.74675e0 | 1000.000 | p32_max_baseline | no |
| 50.000000 | 5.99585e0 | 6.00 | 9.54269e-1 | 1.000 | own_electronics | no |
| 50.000000 | 5.99585e0 | 6.00 | 9.54269e-1 | 17.000 | core_spacing | no |
| 50.000000 | 5.99585e0 | 6.00 | 9.54269e-1 | 500.000 | halo_radius | no |
| 50.000000 | 5.99585e0 | 6.00 | 9.54269e-1 | 1000.000 | p32_max_baseline | no |

Wavelengths round to 59.96 m, 17.63 m, 10.98 m, and 6.00 m (calculated). The near-field boundaries are 9.54269e0 m, 2.80667e0 m, 1.74675e0 m, and 9.54269e-1 m (calculated). The 1 m row is inside that boundary at 5, 17, and 27.315495 MHz. At 50 MHz, 1.000 m lies 4.57310e-2 m outside the boundary (calculated), which is 0.046 m at three decimal places. The 50 MHz, 1 m far-field number is only marginally applicable. Core spacing, the halo radius, and the maximum baseline are outside the boundary at all four frequencies.

RE102 reference field at 1 m (calculated from the published limits). Figure RE102-3 is flat at these three levels from 2 MHz to 100 MHz. The caption covers aircraft and space systems. The curve labels name aircraft categories. Which curve a space procurement would apply is not established here. These are reference levels, not measurements of project hardware.

| Emitter | Limit (dBµV/m) | E at 1 m (V/m) |
| --- | --- | --- |
| fixed_wing_external_helicopter | 24 | 1.58489e-5 |
| fixed_wing_internal_under_25m | 34 | 5.01187e-5 |
| fixed_wing_internal_25m_or_more | 44 | 1.58489e-4 |

The reference fields at 1 m are 1.58489e-5 V/m, 5.01187e-5 V/m, and 1.58489e-4 V/m for 24, 34, and 44 dBµV/m (calculated).

Dipole collecting areas are 469.176 m^2, 40.586 m^2, 15.720 m^2, and 4.692 m^2 at the four frequencies (calculated). The planning area is 30 m^2 at every frequency. The dipole area is the larger collector at 5 and 17 MHz. The planning area is the larger collector at 27.315495 and 50 MHz. Neither area is uniformly the worse case.

Single-emitter coupling and required attenuation (calculated). N = 1. T = P / (k B_meas), with B_meas the RE102 Table II bandwidth at that frequency (10 kHz below 30 MHz, 100 kHz from 30 MHz through 1 GHz; the 30 MHz endpoint uses 100 kHz). The limit is interpreted as the field inside that measurement bandwidth. For a narrowband tone inside the bandwidth, this temperature is the tone referred to B_meas. For broadband emission, the bandwidth matters. Polarization and direction averaging are ignored. dipole_1p64 outside the near field is an upper-bound-style coupling under co-polar peak-direction assumptions. It is not a bound if directivity exceeds 1.64, if a reflection adds in phase, or if the equipment exceeds the RE102 level. planning_30m2 is a reference coupling: 30 m^2 is a planning estimate, not a demonstrated maximum. Near-field rows are reference couplings; the 1/d law is not valid there. A negative A_req is margin. Adopted A_req uses the stricter allowed temperature. The Criterion 2 columns use that criterion alone.

| nu (MHz) | Limit (dBµV/m) | Distance (m) | Role | Near field | Area | Area (m^2) | Coupling | T emitter (K) | T allowed (K) | A_req adopted (dB) | A_req C1 (dB) | A_req 10 MHz 1000 h (dB) | A_req 12 kHz 1000 h (dB) | A_req 12 kHz 60 s (dB) | A_req 1 MHz 1000 h (dB) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | 24 | 1.000 | own_electronics | yes | dipole_1p64 | 469.176 | reference_near_field | 2.26580e9 | 1.50000e-2 | 111.791 | 111.791 | 99.344 | 84.740 | 60.849 | 94.344 |
| 5.000000 | 24 | 1.000 | own_electronics | yes | planning_30m2 | 30.000 | reference_near_field | 1.44880e8 | 1.50000e-2 | 99.849 | 99.849 | 87.402 | 72.798 | 48.907 | 82.402 |
| 5.000000 | 24 | 17.000 | core_spacing | no | dipole_1p64 | 469.176 | upper_bound_style | 7.84014e6 | 1.50000e-2 | 87.182 | 87.182 | 74.735 | 60.131 | 36.240 | 69.735 |
| 5.000000 | 24 | 17.000 | core_spacing | no | planning_30m2 | 30.000 | reference_coupling | 5.01314e5 | 1.50000e-2 | 75.240 | 75.240 | 62.793 | 48.189 | 24.298 | 57.793 |
| 5.000000 | 24 | 500.000 | halo_radius | no | dipole_1p64 | 469.176 | upper_bound_style | 9.06320e3 | 1.50000e-2 | 57.812 | 57.812 | 45.365 | 30.761 | 6.870 | 40.365 |
| 5.000000 | 24 | 500.000 | halo_radius | no | planning_30m2 | 30.000 | reference_coupling | 5.79519e2 | 1.50000e-2 | 45.870 | 45.870 | 33.422 | 18.818 | -5.072 | 28.422 |
| 5.000000 | 24 | 1000.000 | p32_max_baseline | no | dipole_1p64 | 469.176 | upper_bound_style | 2.26580e3 | 1.50000e-2 | 51.791 | 51.791 | 39.344 | 24.740 | 0.849 | 34.344 |
| 5.000000 | 24 | 1000.000 | p32_max_baseline | no | planning_30m2 | 30.000 | reference_coupling | 1.44880e2 | 1.50000e-2 | 39.849 | 39.849 | 27.402 | 12.798 | -11.093 | 22.402 |
| 5.000000 | 34 | 1.000 | own_electronics | yes | dipole_1p64 | 469.176 | reference_near_field | 2.26580e10 | 1.50000e-2 | 121.791 | 121.791 | 109.344 | 94.740 | 70.849 | 104.344 |
| 5.000000 | 34 | 1.000 | own_electronics | yes | planning_30m2 | 30.000 | reference_near_field | 1.44880e9 | 1.50000e-2 | 109.849 | 109.849 | 97.402 | 82.798 | 58.907 | 92.402 |
| 5.000000 | 34 | 17.000 | core_spacing | no | dipole_1p64 | 469.176 | upper_bound_style | 7.84014e7 | 1.50000e-2 | 97.182 | 97.182 | 84.735 | 70.131 | 46.240 | 79.735 |
| 5.000000 | 34 | 17.000 | core_spacing | no | planning_30m2 | 30.000 | reference_coupling | 5.01314e6 | 1.50000e-2 | 85.240 | 85.240 | 72.793 | 58.189 | 34.298 | 67.793 |
| 5.000000 | 34 | 500.000 | halo_radius | no | dipole_1p64 | 469.176 | upper_bound_style | 9.06320e4 | 1.50000e-2 | 67.812 | 67.812 | 55.365 | 40.761 | 16.870 | 50.365 |
| 5.000000 | 34 | 500.000 | halo_radius | no | planning_30m2 | 30.000 | reference_coupling | 5.79519e3 | 1.50000e-2 | 55.870 | 55.870 | 43.422 | 28.818 | 4.928 | 38.422 |
| 5.000000 | 34 | 1000.000 | p32_max_baseline | no | dipole_1p64 | 469.176 | upper_bound_style | 2.26580e4 | 1.50000e-2 | 61.791 | 61.791 | 49.344 | 34.740 | 10.849 | 44.344 |
| 5.000000 | 34 | 1000.000 | p32_max_baseline | no | planning_30m2 | 30.000 | reference_coupling | 1.44880e3 | 1.50000e-2 | 49.849 | 49.849 | 37.402 | 22.798 | -1.093 | 32.402 |
| 5.000000 | 44 | 1.000 | own_electronics | yes | dipole_1p64 | 469.176 | reference_near_field | 2.26580e11 | 1.50000e-2 | 131.791 | 131.791 | 119.344 | 104.740 | 80.849 | 114.344 |
| 5.000000 | 44 | 1.000 | own_electronics | yes | planning_30m2 | 30.000 | reference_near_field | 1.44880e10 | 1.50000e-2 | 119.849 | 119.849 | 107.402 | 92.798 | 68.907 | 102.402 |
| 5.000000 | 44 | 17.000 | core_spacing | no | dipole_1p64 | 469.176 | upper_bound_style | 7.84014e8 | 1.50000e-2 | 107.182 | 107.182 | 94.735 | 80.131 | 56.240 | 89.735 |
| 5.000000 | 44 | 17.000 | core_spacing | no | planning_30m2 | 30.000 | reference_coupling | 5.01314e7 | 1.50000e-2 | 95.240 | 95.240 | 82.793 | 68.189 | 44.298 | 77.793 |
| 5.000000 | 44 | 500.000 | halo_radius | no | dipole_1p64 | 469.176 | upper_bound_style | 9.06320e5 | 1.50000e-2 | 77.812 | 77.812 | 65.365 | 50.761 | 26.870 | 60.365 |
| 5.000000 | 44 | 500.000 | halo_radius | no | planning_30m2 | 30.000 | reference_coupling | 5.79519e4 | 1.50000e-2 | 65.870 | 65.870 | 53.422 | 38.818 | 14.928 | 48.422 |
| 5.000000 | 44 | 1000.000 | p32_max_baseline | no | dipole_1p64 | 469.176 | upper_bound_style | 2.26580e5 | 1.50000e-2 | 71.791 | 71.791 | 59.344 | 44.740 | 20.849 | 54.344 |
| 5.000000 | 44 | 1000.000 | p32_max_baseline | no | planning_30m2 | 30.000 | reference_coupling | 1.44880e4 | 1.50000e-2 | 59.849 | 59.849 | 47.402 | 32.798 | 8.907 | 42.402 |
| 17.000000 | 24 | 1.000 | own_electronics | yes | dipole_1p64 | 40.586 | reference_near_field | 1.96003e8 | 1.23629e-2 | 102.001 | 101.162 | 102.001 | 87.397 | 63.507 | 97.001 |
| 17.000000 | 24 | 1.000 | own_electronics | yes | planning_30m2 | 30.000 | reference_near_field | 1.44880e8 | 1.23629e-2 | 100.689 | 99.849 | 100.689 | 86.085 | 62.194 | 95.689 |
| 17.000000 | 24 | 17.000 | core_spacing | no | dipole_1p64 | 40.586 | upper_bound_style | 6.78213e5 | 1.23629e-2 | 77.392 | 76.553 | 77.392 | 62.788 | 38.898 | 72.392 |
| 17.000000 | 24 | 17.000 | core_spacing | no | planning_30m2 | 30.000 | reference_coupling | 5.01314e5 | 1.23629e-2 | 76.080 | 75.240 | 76.080 | 61.476 | 37.585 | 71.080 |
| 17.000000 | 24 | 500.000 | halo_radius | no | dipole_1p64 | 40.586 | upper_bound_style | 7.84014e2 | 1.23629e-2 | 48.022 | 47.182 | 48.022 | 33.418 | 9.527 | 43.022 |
| 17.000000 | 24 | 500.000 | halo_radius | no | planning_30m2 | 30.000 | reference_coupling | 5.79519e2 | 1.23629e-2 | 46.709 | 45.870 | 46.709 | 32.105 | 8.215 | 41.709 |
| 17.000000 | 24 | 1000.000 | p32_max_baseline | no | dipole_1p64 | 40.586 | upper_bound_style | 1.96003e2 | 1.23629e-2 | 42.001 | 41.162 | 42.001 | 27.397 | 3.507 | 37.001 |
| 17.000000 | 24 | 1000.000 | p32_max_baseline | no | planning_30m2 | 30.000 | reference_coupling | 1.44880e2 | 1.23629e-2 | 40.689 | 39.849 | 40.689 | 26.085 | 2.194 | 35.689 |
| 17.000000 | 34 | 1.000 | own_electronics | yes | dipole_1p64 | 40.586 | reference_near_field | 1.96003e9 | 1.23629e-2 | 112.001 | 111.162 | 112.001 | 97.397 | 73.507 | 107.001 |
| 17.000000 | 34 | 1.000 | own_electronics | yes | planning_30m2 | 30.000 | reference_near_field | 1.44880e9 | 1.23629e-2 | 110.689 | 109.849 | 110.689 | 96.085 | 72.194 | 105.689 |
| 17.000000 | 34 | 17.000 | core_spacing | no | dipole_1p64 | 40.586 | upper_bound_style | 6.78213e6 | 1.23629e-2 | 87.392 | 86.553 | 87.392 | 72.788 | 48.898 | 82.392 |
| 17.000000 | 34 | 17.000 | core_spacing | no | planning_30m2 | 30.000 | reference_coupling | 5.01314e6 | 1.23629e-2 | 86.080 | 85.240 | 86.080 | 71.476 | 47.585 | 81.080 |
| 17.000000 | 34 | 500.000 | halo_radius | no | dipole_1p64 | 40.586 | upper_bound_style | 7.84014e3 | 1.23629e-2 | 58.022 | 57.182 | 58.022 | 43.418 | 19.527 | 53.022 |
| 17.000000 | 34 | 500.000 | halo_radius | no | planning_30m2 | 30.000 | reference_coupling | 5.79519e3 | 1.23629e-2 | 56.709 | 55.870 | 56.709 | 42.105 | 18.215 | 51.709 |
| 17.000000 | 34 | 1000.000 | p32_max_baseline | no | dipole_1p64 | 40.586 | upper_bound_style | 1.96003e3 | 1.23629e-2 | 52.001 | 51.162 | 52.001 | 37.397 | 13.507 | 47.001 |
| 17.000000 | 34 | 1000.000 | p32_max_baseline | no | planning_30m2 | 30.000 | reference_coupling | 1.44880e3 | 1.23629e-2 | 50.689 | 49.849 | 50.689 | 36.085 | 12.194 | 45.689 |
| 17.000000 | 44 | 1.000 | own_electronics | yes | dipole_1p64 | 40.586 | reference_near_field | 1.96003e10 | 1.23629e-2 | 122.001 | 121.162 | 122.001 | 107.397 | 83.507 | 117.001 |
| 17.000000 | 44 | 1.000 | own_electronics | yes | planning_30m2 | 30.000 | reference_near_field | 1.44880e10 | 1.23629e-2 | 120.689 | 119.849 | 120.689 | 106.085 | 82.194 | 115.689 |
| 17.000000 | 44 | 17.000 | core_spacing | no | dipole_1p64 | 40.586 | upper_bound_style | 6.78213e7 | 1.23629e-2 | 97.392 | 96.553 | 97.392 | 82.788 | 58.898 | 92.392 |
| 17.000000 | 44 | 17.000 | core_spacing | no | planning_30m2 | 30.000 | reference_coupling | 5.01314e7 | 1.23629e-2 | 96.080 | 95.240 | 96.080 | 81.476 | 57.585 | 91.080 |
| 17.000000 | 44 | 500.000 | halo_radius | no | dipole_1p64 | 40.586 | upper_bound_style | 7.84014e4 | 1.23629e-2 | 68.022 | 67.182 | 68.022 | 53.418 | 29.527 | 63.022 |
| 17.000000 | 44 | 500.000 | halo_radius | no | planning_30m2 | 30.000 | reference_coupling | 5.79519e4 | 1.23629e-2 | 66.709 | 65.870 | 66.709 | 52.105 | 28.215 | 61.709 |
| 17.000000 | 44 | 1000.000 | p32_max_baseline | no | dipole_1p64 | 40.586 | upper_bound_style | 1.96003e4 | 1.23629e-2 | 62.001 | 61.162 | 62.001 | 47.397 | 23.507 | 57.001 |
| 17.000000 | 44 | 1000.000 | p32_max_baseline | no | planning_30m2 | 30.000 | reference_coupling | 1.44880e4 | 1.23629e-2 | 60.689 | 59.849 | 60.689 | 46.085 | 22.194 | 55.689 |
| 27.315495 | 24 | 1.000 | own_electronics | yes | dipole_1p64 | 15.720 | reference_near_field | 7.59178e7 | 3.77764e-3 | 103.031 | 97.043 | 103.031 | 88.427 | 64.536 | 98.031 |
| 27.315495 | 24 | 1.000 | own_electronics | yes | planning_30m2 | 30.000 | reference_near_field | 1.44880e8 | 3.77764e-3 | 105.838 | 99.849 | 105.838 | 91.234 | 67.343 | 100.838 |
| 27.315495 | 24 | 17.000 | core_spacing | no | dipole_1p64 | 15.720 | upper_bound_style | 2.62691e5 | 3.77764e-3 | 78.422 | 72.434 | 78.422 | 63.818 | 39.927 | 73.422 |
| 27.315495 | 24 | 17.000 | core_spacing | no | planning_30m2 | 30.000 | reference_coupling | 5.01314e5 | 3.77764e-3 | 81.229 | 75.240 | 81.229 | 66.625 | 42.734 | 76.229 |
| 27.315495 | 24 | 500.000 | halo_radius | no | dipole_1p64 | 15.720 | upper_bound_style | 3.03671e2 | 3.77764e-3 | 49.052 | 43.063 | 49.052 | 34.448 | 10.557 | 44.052 |
| 27.315495 | 24 | 500.000 | halo_radius | no | planning_30m2 | 30.000 | reference_coupling | 5.79519e2 | 3.77764e-3 | 51.858 | 45.870 | 51.858 | 37.254 | 13.364 | 46.858 |
| 27.315495 | 24 | 1000.000 | p32_max_baseline | no | dipole_1p64 | 15.720 | upper_bound_style | 7.59178e1 | 3.77764e-3 | 43.031 | 37.043 | 43.031 | 28.427 | 4.536 | 38.031 |
| 27.315495 | 24 | 1000.000 | p32_max_baseline | no | planning_30m2 | 30.000 | reference_coupling | 1.44880e2 | 3.77764e-3 | 45.838 | 39.849 | 45.838 | 31.234 | 7.343 | 40.838 |
| 27.315495 | 34 | 1.000 | own_electronics | yes | dipole_1p64 | 15.720 | reference_near_field | 7.59178e8 | 3.77764e-3 | 113.031 | 107.043 | 113.031 | 98.427 | 74.536 | 108.031 |
| 27.315495 | 34 | 1.000 | own_electronics | yes | planning_30m2 | 30.000 | reference_near_field | 1.44880e9 | 3.77764e-3 | 115.838 | 109.849 | 115.838 | 101.234 | 77.343 | 110.838 |
| 27.315495 | 34 | 17.000 | core_spacing | no | dipole_1p64 | 15.720 | upper_bound_style | 2.62691e6 | 3.77764e-3 | 88.422 | 82.434 | 88.422 | 73.818 | 49.927 | 83.422 |
| 27.315495 | 34 | 17.000 | core_spacing | no | planning_30m2 | 30.000 | reference_coupling | 5.01314e6 | 3.77764e-3 | 91.229 | 85.240 | 91.229 | 76.625 | 52.734 | 86.229 |
| 27.315495 | 34 | 500.000 | halo_radius | no | dipole_1p64 | 15.720 | upper_bound_style | 3.03671e3 | 3.77764e-3 | 59.052 | 53.063 | 59.052 | 44.448 | 20.557 | 54.052 |
| 27.315495 | 34 | 500.000 | halo_radius | no | planning_30m2 | 30.000 | reference_coupling | 5.79519e3 | 3.77764e-3 | 61.858 | 55.870 | 61.858 | 47.254 | 23.364 | 56.858 |
| 27.315495 | 34 | 1000.000 | p32_max_baseline | no | dipole_1p64 | 15.720 | upper_bound_style | 7.59178e2 | 3.77764e-3 | 53.031 | 47.043 | 53.031 | 38.427 | 14.536 | 48.031 |
| 27.315495 | 34 | 1000.000 | p32_max_baseline | no | planning_30m2 | 30.000 | reference_coupling | 1.44880e3 | 3.77764e-3 | 55.838 | 49.849 | 55.838 | 41.234 | 17.343 | 50.838 |
| 27.315495 | 44 | 1.000 | own_electronics | yes | dipole_1p64 | 15.720 | reference_near_field | 7.59178e9 | 3.77764e-3 | 123.031 | 117.043 | 123.031 | 108.427 | 84.536 | 118.031 |
| 27.315495 | 44 | 1.000 | own_electronics | yes | planning_30m2 | 30.000 | reference_near_field | 1.44880e10 | 3.77764e-3 | 125.838 | 119.849 | 125.838 | 111.234 | 87.343 | 120.838 |
| 27.315495 | 44 | 17.000 | core_spacing | no | dipole_1p64 | 15.720 | upper_bound_style | 2.62691e7 | 3.77764e-3 | 98.422 | 92.434 | 98.422 | 83.818 | 59.927 | 93.422 |
| 27.315495 | 44 | 17.000 | core_spacing | no | planning_30m2 | 30.000 | reference_coupling | 5.01314e7 | 3.77764e-3 | 101.229 | 95.240 | 101.229 | 86.625 | 62.734 | 96.229 |
| 27.315495 | 44 | 500.000 | halo_radius | no | dipole_1p64 | 15.720 | upper_bound_style | 3.03671e4 | 3.77764e-3 | 69.052 | 63.063 | 69.052 | 54.448 | 30.557 | 64.052 |
| 27.315495 | 44 | 500.000 | halo_radius | no | planning_30m2 | 30.000 | reference_coupling | 5.79519e4 | 3.77764e-3 | 71.858 | 65.870 | 71.858 | 57.254 | 33.364 | 66.858 |
| 27.315495 | 44 | 1000.000 | p32_max_baseline | no | dipole_1p64 | 15.720 | upper_bound_style | 7.59178e3 | 3.77764e-3 | 63.031 | 57.043 | 63.031 | 48.427 | 24.536 | 58.031 |
| 27.315495 | 44 | 1000.000 | p32_max_baseline | no | planning_30m2 | 30.000 | reference_coupling | 1.44880e4 | 3.77764e-3 | 65.838 | 59.849 | 65.838 | 51.234 | 27.343 | 60.838 |
| 50.000000 | 24 | 1.000 | own_electronics | no | dipole_1p64 | 4.692 | upper_bound_style | 2.26580e6 | 8.33333e-4 | 94.344 | 81.791 | 94.344 | 79.740 | 55.849 | 89.344 |
| 50.000000 | 24 | 1.000 | own_electronics | no | planning_30m2 | 30.000 | reference_coupling | 1.44880e7 | 8.33333e-4 | 102.402 | 89.849 | 102.402 | 87.798 | 63.907 | 97.402 |
| 50.000000 | 24 | 17.000 | core_spacing | no | dipole_1p64 | 4.692 | upper_bound_style | 7.84014e3 | 8.33333e-4 | 69.735 | 57.182 | 69.735 | 55.131 | 31.240 | 64.735 |
| 50.000000 | 24 | 17.000 | core_spacing | no | planning_30m2 | 30.000 | reference_coupling | 5.01314e4 | 8.33333e-4 | 77.793 | 65.240 | 77.793 | 63.189 | 39.298 | 72.793 |
| 50.000000 | 24 | 500.000 | halo_radius | no | dipole_1p64 | 4.692 | upper_bound_style | 9.06320e0 | 8.33333e-4 | 40.365 | 27.812 | 40.365 | 25.761 | 1.870 | 35.365 |
| 50.000000 | 24 | 500.000 | halo_radius | no | planning_30m2 | 30.000 | reference_coupling | 5.79519e1 | 8.33333e-4 | 48.422 | 35.870 | 48.422 | 33.818 | 9.928 | 43.422 |
| 50.000000 | 24 | 1000.000 | p32_max_baseline | no | dipole_1p64 | 4.692 | upper_bound_style | 2.26580e0 | 8.33333e-4 | 34.344 | 21.791 | 34.344 | 19.740 | -4.151 | 29.344 |
| 50.000000 | 24 | 1000.000 | p32_max_baseline | no | planning_30m2 | 30.000 | reference_coupling | 1.44880e1 | 8.33333e-4 | 42.402 | 29.849 | 42.402 | 27.798 | 3.907 | 37.402 |
| 50.000000 | 34 | 1.000 | own_electronics | no | dipole_1p64 | 4.692 | upper_bound_style | 2.26580e7 | 8.33333e-4 | 104.344 | 91.791 | 104.344 | 89.740 | 65.849 | 99.344 |
| 50.000000 | 34 | 1.000 | own_electronics | no | planning_30m2 | 30.000 | reference_coupling | 1.44880e8 | 8.33333e-4 | 112.402 | 99.849 | 112.402 | 97.798 | 73.907 | 107.402 |
| 50.000000 | 34 | 17.000 | core_spacing | no | dipole_1p64 | 4.692 | upper_bound_style | 7.84014e4 | 8.33333e-4 | 79.735 | 67.182 | 79.735 | 65.131 | 41.240 | 74.735 |
| 50.000000 | 34 | 17.000 | core_spacing | no | planning_30m2 | 30.000 | reference_coupling | 5.01314e5 | 8.33333e-4 | 87.793 | 75.240 | 87.793 | 73.189 | 49.298 | 82.793 |
| 50.000000 | 34 | 500.000 | halo_radius | no | dipole_1p64 | 4.692 | upper_bound_style | 9.06320e1 | 8.33333e-4 | 50.365 | 37.812 | 50.365 | 35.761 | 11.870 | 45.365 |
| 50.000000 | 34 | 500.000 | halo_radius | no | planning_30m2 | 30.000 | reference_coupling | 5.79519e2 | 8.33333e-4 | 58.422 | 45.870 | 58.422 | 43.818 | 19.928 | 53.422 |
| 50.000000 | 34 | 1000.000 | p32_max_baseline | no | dipole_1p64 | 4.692 | upper_bound_style | 2.26580e1 | 8.33333e-4 | 44.344 | 31.791 | 44.344 | 29.740 | 5.849 | 39.344 |
| 50.000000 | 34 | 1000.000 | p32_max_baseline | no | planning_30m2 | 30.000 | reference_coupling | 1.44880e2 | 8.33333e-4 | 52.402 | 39.849 | 52.402 | 37.798 | 13.907 | 47.402 |
| 50.000000 | 44 | 1.000 | own_electronics | no | dipole_1p64 | 4.692 | upper_bound_style | 2.26580e8 | 8.33333e-4 | 114.344 | 101.791 | 114.344 | 99.740 | 75.849 | 109.344 |
| 50.000000 | 44 | 1.000 | own_electronics | no | planning_30m2 | 30.000 | reference_coupling | 1.44880e9 | 8.33333e-4 | 122.402 | 109.849 | 122.402 | 107.798 | 83.907 | 117.402 |
| 50.000000 | 44 | 17.000 | core_spacing | no | dipole_1p64 | 4.692 | upper_bound_style | 7.84014e5 | 8.33333e-4 | 89.735 | 77.182 | 89.735 | 75.131 | 51.240 | 84.735 |
| 50.000000 | 44 | 17.000 | core_spacing | no | planning_30m2 | 30.000 | reference_coupling | 5.01314e6 | 8.33333e-4 | 97.793 | 85.240 | 97.793 | 83.189 | 59.298 | 92.793 |
| 50.000000 | 44 | 500.000 | halo_radius | no | dipole_1p64 | 4.692 | upper_bound_style | 9.06320e2 | 8.33333e-4 | 60.365 | 47.812 | 60.365 | 45.761 | 21.870 | 55.365 |
| 50.000000 | 44 | 500.000 | halo_radius | no | planning_30m2 | 30.000 | reference_coupling | 5.79519e3 | 8.33333e-4 | 68.422 | 55.870 | 68.422 | 53.818 | 29.928 | 63.422 |
| 50.000000 | 44 | 1000.000 | p32_max_baseline | no | dipole_1p64 | 4.692 | upper_bound_style | 2.26580e2 | 8.33333e-4 | 54.344 | 41.791 | 54.344 | 39.740 | 15.849 | 49.344 |
| 50.000000 | 44 | 1000.000 | p32_max_baseline | no | planning_30m2 | 30.000 | reference_coupling | 1.44880e3 | 8.33333e-4 | 62.402 | 49.849 | 62.402 | 47.798 | 23.907 | 57.402 |

For one emitter, adopted A_req on this grid runs from 34.344 dB to 131.791 dB (calculated). The minimum is 50 MHz, 24 dBµV/m, the dipole area, and the 1000 m baseline, which is far-field and `upper_bound_style`. The maximum is 5 MHz, 44 dBµV/m, the dipole area, and 1 m, which is flagged `reference_near_field`. Every N = 1 adopted attenuation on the grid is positive.

At core spacing, where the far-field flag is clear at all four frequencies, the N = 1 range is 69.735 dB to 107.182 dB (calculated). The minimum is again 50 MHz, 24 dBµV/m, and the dipole. The maximum is 5 MHz, 44 dBµV/m, and the dipole. Moving from 1 m to 17 m lowers tabulated A_req by 24.609 dB, from 17 m to 500 m by 29.370 dB, from 17 m to 1000 m by 35.391 dB, and from 500 m to 1000 m by 6.021 dB (calculated; 20 log10 of the distance ratio). The model applies that 1/d scaling on flagged rows as well. The scaling on a flagged row is not a valid near-field prediction.

A 10 dBµV/m step in the reference level raises A_req by 10.000 dB (calculated). The three curves therefore span 20 dB at fixed frequency, distance, and area.

Summation factors (calculated). Incoherent temperatures add as N, +10 log10(N). Coherent addition is +20 log10(N) and is an upper bound, not the adopted sum. At fixed distance, A_req(N) = A_req(1) + that factor. Every emitter in the sum is placed at the same distance. This is not a sum over the P32 coordinates. N = 1 is the element's own electronics. N = 4 is a planning estimate for the nearest core neighbors. N = 23 is the other core elements (calculated). N = 31 is every other P32 element (calculated).

| N | Incoherent (dB) | Coherent upper bound (dB) |
| --- | --- | --- |
| 1 | 0.000 | 0.000 |
| 4 | 6.021 | 12.041 |
| 23 | 13.617 | 27.235 |
| 31 | 14.914 | 29.827 |

Incoherent factors are 0.000 dB, 6.021 dB, 13.617 dB, and 14.914 dB for N = 1, 4, 23, and 31 (calculated). Coherent factors are 0.000 dB, 12.041 dB, 27.235 dB, and 29.827 dB (calculated). For N = 1 the two modes match.

Feedthrough minimum insertion loss (published; Spectrum Control DC single-line feedthrough series, approved for release February 2025). The datasheet heading says db. The margin below uses the 10 MHz column at every study frequency. 1 MHz is below the science band and 100 MHz is above it. No value is interpolated to 5, 17, 27.3, or 50 MHz. The PDF prints 'Optimum performance with proper installation' on the Pi-series tables. The DC table header carries an asterisk; that footnote sentence is not printed on the DC page in the copy reviewed. No installation credit is added.

| Capacitance (nF) | IL at 1 MHz (dB) | IL at 10 MHz (dB) | IL at 100 MHz (dB) |
| --- | --- | --- | --- |
| 10 | 4 | 21 | 41 |
| 47 | 15 | 34 | 53 |
| 100 | 21 | 40 | 60 |
| 470 | 33 | 52 | 75 |
| 1000 | 40 | 60 | 80 |
| 4700 | 54 | 74 | 80 |

Enclosure attenuation still required after one feedthrough (calculated). N = 1. Remainder = max(0, A_req - IL at 10 MHz). For incoherent N at the same distance, use A_req(N) = A_req(1) + 10 log10(N) before the floor. Coherent addition uses 20 log10(N) before the floor. Element-enclosure shielding effectiveness at 5-50 MHz: not found in the sources reviewed. The 100 dB figure in Zhu et al. 2020 is a test-chamber specification, not an element enclosure. No enclosure attenuation is assumed.

| nu (MHz) | Limit (dBµV/m) | Distance (m) | Role | Area | Near field | A_req (dB) | Remain 10 nF (dB) | Remain 47 nF (dB) | Remain 100 nF (dB) | Remain 470 nF (dB) | Remain 1000 nF (dB) | Remain 4700 nF (dB) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | 24 | 1.000 | own_electronics | dipole_1p64 | yes | 111.791 | 90.791 | 77.791 | 71.791 | 59.791 | 51.791 | 37.791 |
| 5.000000 | 24 | 1.000 | own_electronics | planning_30m2 | yes | 99.849 | 78.849 | 65.849 | 59.849 | 47.849 | 39.849 | 25.849 |
| 5.000000 | 24 | 17.000 | core_spacing | dipole_1p64 | no | 87.182 | 66.182 | 53.182 | 47.182 | 35.182 | 27.182 | 13.182 |
| 5.000000 | 24 | 17.000 | core_spacing | planning_30m2 | no | 75.240 | 54.240 | 41.240 | 35.240 | 23.240 | 15.240 | 1.240 |
| 5.000000 | 24 | 500.000 | halo_radius | dipole_1p64 | no | 57.812 | 36.812 | 23.812 | 17.812 | 5.812 | 0.000 | 0.000 |
| 5.000000 | 24 | 500.000 | halo_radius | planning_30m2 | no | 45.870 | 24.870 | 11.870 | 5.870 | 0.000 | 0.000 | 0.000 |
| 5.000000 | 24 | 1000.000 | p32_max_baseline | dipole_1p64 | no | 51.791 | 30.791 | 17.791 | 11.791 | 0.000 | 0.000 | 0.000 |
| 5.000000 | 24 | 1000.000 | p32_max_baseline | planning_30m2 | no | 39.849 | 18.849 | 5.849 | 0.000 | 0.000 | 0.000 | 0.000 |
| 5.000000 | 34 | 1.000 | own_electronics | dipole_1p64 | yes | 121.791 | 100.791 | 87.791 | 81.791 | 69.791 | 61.791 | 47.791 |
| 5.000000 | 34 | 1.000 | own_electronics | planning_30m2 | yes | 109.849 | 88.849 | 75.849 | 69.849 | 57.849 | 49.849 | 35.849 |
| 5.000000 | 34 | 17.000 | core_spacing | dipole_1p64 | no | 97.182 | 76.182 | 63.182 | 57.182 | 45.182 | 37.182 | 23.182 |
| 5.000000 | 34 | 17.000 | core_spacing | planning_30m2 | no | 85.240 | 64.240 | 51.240 | 45.240 | 33.240 | 25.240 | 11.240 |
| 5.000000 | 34 | 500.000 | halo_radius | dipole_1p64 | no | 67.812 | 46.812 | 33.812 | 27.812 | 15.812 | 7.812 | 0.000 |
| 5.000000 | 34 | 500.000 | halo_radius | planning_30m2 | no | 55.870 | 34.870 | 21.870 | 15.870 | 3.870 | 0.000 | 0.000 |
| 5.000000 | 34 | 1000.000 | p32_max_baseline | dipole_1p64 | no | 61.791 | 40.791 | 27.791 | 21.791 | 9.791 | 1.791 | 0.000 |
| 5.000000 | 34 | 1000.000 | p32_max_baseline | planning_30m2 | no | 49.849 | 28.849 | 15.849 | 9.849 | 0.000 | 0.000 | 0.000 |
| 5.000000 | 44 | 1.000 | own_electronics | dipole_1p64 | yes | 131.791 | 110.791 | 97.791 | 91.791 | 79.791 | 71.791 | 57.791 |
| 5.000000 | 44 | 1.000 | own_electronics | planning_30m2 | yes | 119.849 | 98.849 | 85.849 | 79.849 | 67.849 | 59.849 | 45.849 |
| 5.000000 | 44 | 17.000 | core_spacing | dipole_1p64 | no | 107.182 | 86.182 | 73.182 | 67.182 | 55.182 | 47.182 | 33.182 |
| 5.000000 | 44 | 17.000 | core_spacing | planning_30m2 | no | 95.240 | 74.240 | 61.240 | 55.240 | 43.240 | 35.240 | 21.240 |
| 5.000000 | 44 | 500.000 | halo_radius | dipole_1p64 | no | 77.812 | 56.812 | 43.812 | 37.812 | 25.812 | 17.812 | 3.812 |
| 5.000000 | 44 | 500.000 | halo_radius | planning_30m2 | no | 65.870 | 44.870 | 31.870 | 25.870 | 13.870 | 5.870 | 0.000 |
| 5.000000 | 44 | 1000.000 | p32_max_baseline | dipole_1p64 | no | 71.791 | 50.791 | 37.791 | 31.791 | 19.791 | 11.791 | 0.000 |
| 5.000000 | 44 | 1000.000 | p32_max_baseline | planning_30m2 | no | 59.849 | 38.849 | 25.849 | 19.849 | 7.849 | 0.000 | 0.000 |
| 17.000000 | 24 | 1.000 | own_electronics | dipole_1p64 | yes | 102.001 | 81.001 | 68.001 | 62.001 | 50.001 | 42.001 | 28.001 |
| 17.000000 | 24 | 1.000 | own_electronics | planning_30m2 | yes | 100.689 | 79.689 | 66.689 | 60.689 | 48.689 | 40.689 | 26.689 |
| 17.000000 | 24 | 17.000 | core_spacing | dipole_1p64 | no | 77.392 | 56.392 | 43.392 | 37.392 | 25.392 | 17.392 | 3.392 |
| 17.000000 | 24 | 17.000 | core_spacing | planning_30m2 | no | 76.080 | 55.080 | 42.080 | 36.080 | 24.080 | 16.080 | 2.080 |
| 17.000000 | 24 | 500.000 | halo_radius | dipole_1p64 | no | 48.022 | 27.022 | 14.022 | 8.022 | 0.000 | 0.000 | 0.000 |
| 17.000000 | 24 | 500.000 | halo_radius | planning_30m2 | no | 46.709 | 25.709 | 12.709 | 6.709 | 0.000 | 0.000 | 0.000 |
| 17.000000 | 24 | 1000.000 | p32_max_baseline | dipole_1p64 | no | 42.001 | 21.001 | 8.001 | 2.001 | 0.000 | 0.000 | 0.000 |
| 17.000000 | 24 | 1000.000 | p32_max_baseline | planning_30m2 | no | 40.689 | 19.689 | 6.689 | 0.689 | 0.000 | 0.000 | 0.000 |
| 17.000000 | 34 | 1.000 | own_electronics | dipole_1p64 | yes | 112.001 | 91.001 | 78.001 | 72.001 | 60.001 | 52.001 | 38.001 |
| 17.000000 | 34 | 1.000 | own_electronics | planning_30m2 | yes | 110.689 | 89.689 | 76.689 | 70.689 | 58.689 | 50.689 | 36.689 |
| 17.000000 | 34 | 17.000 | core_spacing | dipole_1p64 | no | 87.392 | 66.392 | 53.392 | 47.392 | 35.392 | 27.392 | 13.392 |
| 17.000000 | 34 | 17.000 | core_spacing | planning_30m2 | no | 86.080 | 65.080 | 52.080 | 46.080 | 34.080 | 26.080 | 12.080 |
| 17.000000 | 34 | 500.000 | halo_radius | dipole_1p64 | no | 58.022 | 37.022 | 24.022 | 18.022 | 6.022 | 0.000 | 0.000 |
| 17.000000 | 34 | 500.000 | halo_radius | planning_30m2 | no | 56.709 | 35.709 | 22.709 | 16.709 | 4.709 | 0.000 | 0.000 |
| 17.000000 | 34 | 1000.000 | p32_max_baseline | dipole_1p64 | no | 52.001 | 31.001 | 18.001 | 12.001 | 0.001 | 0.000 | 0.000 |
| 17.000000 | 34 | 1000.000 | p32_max_baseline | planning_30m2 | no | 50.689 | 29.689 | 16.689 | 10.689 | 0.000 | 0.000 | 0.000 |
| 17.000000 | 44 | 1.000 | own_electronics | dipole_1p64 | yes | 122.001 | 101.001 | 88.001 | 82.001 | 70.001 | 62.001 | 48.001 |
| 17.000000 | 44 | 1.000 | own_electronics | planning_30m2 | yes | 120.689 | 99.689 | 86.689 | 80.689 | 68.689 | 60.689 | 46.689 |
| 17.000000 | 44 | 17.000 | core_spacing | dipole_1p64 | no | 97.392 | 76.392 | 63.392 | 57.392 | 45.392 | 37.392 | 23.392 |
| 17.000000 | 44 | 17.000 | core_spacing | planning_30m2 | no | 96.080 | 75.080 | 62.080 | 56.080 | 44.080 | 36.080 | 22.080 |
| 17.000000 | 44 | 500.000 | halo_radius | dipole_1p64 | no | 68.022 | 47.022 | 34.022 | 28.022 | 16.022 | 8.022 | 0.000 |
| 17.000000 | 44 | 500.000 | halo_radius | planning_30m2 | no | 66.709 | 45.709 | 32.709 | 26.709 | 14.709 | 6.709 | 0.000 |
| 17.000000 | 44 | 1000.000 | p32_max_baseline | dipole_1p64 | no | 62.001 | 41.001 | 28.001 | 22.001 | 10.001 | 2.001 | 0.000 |
| 17.000000 | 44 | 1000.000 | p32_max_baseline | planning_30m2 | no | 60.689 | 39.689 | 26.689 | 20.689 | 8.689 | 0.689 | 0.000 |
| 27.315495 | 24 | 1.000 | own_electronics | dipole_1p64 | yes | 103.031 | 82.031 | 69.031 | 63.031 | 51.031 | 43.031 | 29.031 |
| 27.315495 | 24 | 1.000 | own_electronics | planning_30m2 | yes | 105.838 | 84.838 | 71.838 | 65.838 | 53.838 | 45.838 | 31.838 |
| 27.315495 | 24 | 17.000 | core_spacing | dipole_1p64 | no | 78.422 | 57.422 | 44.422 | 38.422 | 26.422 | 18.422 | 4.422 |
| 27.315495 | 24 | 17.000 | core_spacing | planning_30m2 | no | 81.229 | 60.229 | 47.229 | 41.229 | 29.229 | 21.229 | 7.229 |
| 27.315495 | 24 | 500.000 | halo_radius | dipole_1p64 | no | 49.052 | 28.052 | 15.052 | 9.052 | 0.000 | 0.000 | 0.000 |
| 27.315495 | 24 | 500.000 | halo_radius | planning_30m2 | no | 51.858 | 30.858 | 17.858 | 11.858 | 0.000 | 0.000 | 0.000 |
| 27.315495 | 24 | 1000.000 | p32_max_baseline | dipole_1p64 | no | 43.031 | 22.031 | 9.031 | 3.031 | 0.000 | 0.000 | 0.000 |
| 27.315495 | 24 | 1000.000 | p32_max_baseline | planning_30m2 | no | 45.838 | 24.838 | 11.838 | 5.838 | 0.000 | 0.000 | 0.000 |
| 27.315495 | 34 | 1.000 | own_electronics | dipole_1p64 | yes | 113.031 | 92.031 | 79.031 | 73.031 | 61.031 | 53.031 | 39.031 |
| 27.315495 | 34 | 1.000 | own_electronics | planning_30m2 | yes | 115.838 | 94.838 | 81.838 | 75.838 | 63.838 | 55.838 | 41.838 |
| 27.315495 | 34 | 17.000 | core_spacing | dipole_1p64 | no | 88.422 | 67.422 | 54.422 | 48.422 | 36.422 | 28.422 | 14.422 |
| 27.315495 | 34 | 17.000 | core_spacing | planning_30m2 | no | 91.229 | 70.229 | 57.229 | 51.229 | 39.229 | 31.229 | 17.229 |
| 27.315495 | 34 | 500.000 | halo_radius | dipole_1p64 | no | 59.052 | 38.052 | 25.052 | 19.052 | 7.052 | 0.000 | 0.000 |
| 27.315495 | 34 | 500.000 | halo_radius | planning_30m2 | no | 61.858 | 40.858 | 27.858 | 21.858 | 9.858 | 1.858 | 0.000 |
| 27.315495 | 34 | 1000.000 | p32_max_baseline | dipole_1p64 | no | 53.031 | 32.031 | 19.031 | 13.031 | 1.031 | 0.000 | 0.000 |
| 27.315495 | 34 | 1000.000 | p32_max_baseline | planning_30m2 | no | 55.838 | 34.838 | 21.838 | 15.838 | 3.838 | 0.000 | 0.000 |
| 27.315495 | 44 | 1.000 | own_electronics | dipole_1p64 | yes | 123.031 | 102.031 | 89.031 | 83.031 | 71.031 | 63.031 | 49.031 |
| 27.315495 | 44 | 1.000 | own_electronics | planning_30m2 | yes | 125.838 | 104.838 | 91.838 | 85.838 | 73.838 | 65.838 | 51.838 |
| 27.315495 | 44 | 17.000 | core_spacing | dipole_1p64 | no | 98.422 | 77.422 | 64.422 | 58.422 | 46.422 | 38.422 | 24.422 |
| 27.315495 | 44 | 17.000 | core_spacing | planning_30m2 | no | 101.229 | 80.229 | 67.229 | 61.229 | 49.229 | 41.229 | 27.229 |
| 27.315495 | 44 | 500.000 | halo_radius | dipole_1p64 | no | 69.052 | 48.052 | 35.052 | 29.052 | 17.052 | 9.052 | 0.000 |
| 27.315495 | 44 | 500.000 | halo_radius | planning_30m2 | no | 71.858 | 50.858 | 37.858 | 31.858 | 19.858 | 11.858 | 0.000 |
| 27.315495 | 44 | 1000.000 | p32_max_baseline | dipole_1p64 | no | 63.031 | 42.031 | 29.031 | 23.031 | 11.031 | 3.031 | 0.000 |
| 27.315495 | 44 | 1000.000 | p32_max_baseline | planning_30m2 | no | 65.838 | 44.838 | 31.838 | 25.838 | 13.838 | 5.838 | 0.000 |
| 50.000000 | 24 | 1.000 | own_electronics | dipole_1p64 | no | 94.344 | 73.344 | 60.344 | 54.344 | 42.344 | 34.344 | 20.344 |
| 50.000000 | 24 | 1.000 | own_electronics | planning_30m2 | no | 102.402 | 81.402 | 68.402 | 62.402 | 50.402 | 42.402 | 28.402 |
| 50.000000 | 24 | 17.000 | core_spacing | dipole_1p64 | no | 69.735 | 48.735 | 35.735 | 29.735 | 17.735 | 9.735 | 0.000 |
| 50.000000 | 24 | 17.000 | core_spacing | planning_30m2 | no | 77.793 | 56.793 | 43.793 | 37.793 | 25.793 | 17.793 | 3.793 |
| 50.000000 | 24 | 500.000 | halo_radius | dipole_1p64 | no | 40.365 | 19.365 | 6.365 | 0.365 | 0.000 | 0.000 | 0.000 |
| 50.000000 | 24 | 500.000 | halo_radius | planning_30m2 | no | 48.422 | 27.422 | 14.422 | 8.422 | 0.000 | 0.000 | 0.000 |
| 50.000000 | 24 | 1000.000 | p32_max_baseline | dipole_1p64 | no | 34.344 | 13.344 | 0.344 | 0.000 | 0.000 | 0.000 | 0.000 |
| 50.000000 | 24 | 1000.000 | p32_max_baseline | planning_30m2 | no | 42.402 | 21.402 | 8.402 | 2.402 | 0.000 | 0.000 | 0.000 |
| 50.000000 | 34 | 1.000 | own_electronics | dipole_1p64 | no | 104.344 | 83.344 | 70.344 | 64.344 | 52.344 | 44.344 | 30.344 |
| 50.000000 | 34 | 1.000 | own_electronics | planning_30m2 | no | 112.402 | 91.402 | 78.402 | 72.402 | 60.402 | 52.402 | 38.402 |
| 50.000000 | 34 | 17.000 | core_spacing | dipole_1p64 | no | 79.735 | 58.735 | 45.735 | 39.735 | 27.735 | 19.735 | 5.735 |
| 50.000000 | 34 | 17.000 | core_spacing | planning_30m2 | no | 87.793 | 66.793 | 53.793 | 47.793 | 35.793 | 27.793 | 13.793 |
| 50.000000 | 34 | 500.000 | halo_radius | dipole_1p64 | no | 50.365 | 29.365 | 16.365 | 10.365 | 0.000 | 0.000 | 0.000 |
| 50.000000 | 34 | 500.000 | halo_radius | planning_30m2 | no | 58.422 | 37.422 | 24.422 | 18.422 | 6.422 | 0.000 | 0.000 |
| 50.000000 | 34 | 1000.000 | p32_max_baseline | dipole_1p64 | no | 44.344 | 23.344 | 10.344 | 4.344 | 0.000 | 0.000 | 0.000 |
| 50.000000 | 34 | 1000.000 | p32_max_baseline | planning_30m2 | no | 52.402 | 31.402 | 18.402 | 12.402 | 0.402 | 0.000 | 0.000 |
| 50.000000 | 44 | 1.000 | own_electronics | dipole_1p64 | no | 114.344 | 93.344 | 80.344 | 74.344 | 62.344 | 54.344 | 40.344 |
| 50.000000 | 44 | 1.000 | own_electronics | planning_30m2 | no | 122.402 | 101.402 | 88.402 | 82.402 | 70.402 | 62.402 | 48.402 |
| 50.000000 | 44 | 17.000 | core_spacing | dipole_1p64 | no | 89.735 | 68.735 | 55.735 | 49.735 | 37.735 | 29.735 | 15.735 |
| 50.000000 | 44 | 17.000 | core_spacing | planning_30m2 | no | 97.793 | 76.793 | 63.793 | 57.793 | 45.793 | 37.793 | 23.793 |
| 50.000000 | 44 | 500.000 | halo_radius | dipole_1p64 | no | 60.365 | 39.365 | 26.365 | 20.365 | 8.365 | 0.365 | 0.000 |
| 50.000000 | 44 | 500.000 | halo_radius | planning_30m2 | no | 68.422 | 47.422 | 34.422 | 28.422 | 16.422 | 8.422 | 0.000 |
| 50.000000 | 44 | 1000.000 | p32_max_baseline | dipole_1p64 | no | 54.344 | 33.344 | 20.344 | 14.344 | 2.344 | 0.000 | 0.000 |
| 50.000000 | 44 | 1000.000 | p32_max_baseline | planning_30m2 | no | 62.402 | 41.402 | 28.402 | 22.402 | 10.402 | 2.402 | 0.000 |

Of the 24 core-spacing, N = 1 rows, one has zero remainder after the 74 dB (4700 nF) feedthrough: 50 MHz, 24 dBµV/m, `dipole_1p64`, A_req 69.735 dB (calculated). The other 23 rows still need enclosure attenuation. The largest of those remainders is 33.182 dB, on the 5 MHz, 44 dBµV/m, dipole row (calculated; 107.182 − 74). The 10 nF feedthrough, 21 dB, closes none of the 24 rows. Because the applicable space curve is not established, a single closed row on the 24 dBµV/m curve does not remove the enclosure from the budget.

Four incoherent neighbors at the same 17 m add 6.021 dB. The minimum becomes 75.756 dB, and the remainder after 74 dB is 1.756 dB (calculated). All 24 of those neighbor rows still need enclosure attenuation after the largest listed feedthrough. The coherent columns are higher. They are an upper bound, not the adopted sum.

## 6. Sensitivity

A_req moves with distance, N, integration time, frequency, and emitter level. The distance and level slopes are in Section 5: 20 log10 of the distance ratio, and 10.000 dB per 10 dBµV/m. The N slopes are the factors in Section 5. Integration time enters only through Criterion 2. When that criterion binds, A_req rises by 10 log10 of the temperature ratio as t shrinks. From 1000 h to 60 s that rise is 23.891 dB at fixed bandwidth (calculated). When Criterion 1 binds, a longer integration does not change the adopted attenuation. That is the 5 MHz row of the chosen 10 MHz case, and it is every study frequency for the 12 kHz, 1000 h case.

Frequency does not have one slope. The adopted allowed temperature falls from 15.000 mK at 5 MHz to 0.833 mK at 50 MHz (calculated), while the dipole area falls as λ^2 and the measurement bandwidth steps from 10 kHz to 100 kHz at 30 MHz. The coupling table is the frequency dependence. The core-spacing slice below holds distance fixed and varies N.

Adopted A_req versus N at core spacing (calculated). Incoherent columns are the primary sum. Coherent columns are an upper bound. Same-distance placement, not the P32 layout. A_req versus distance, frequency, and emitter level for N = 1 is the coupling table. A_req versus integration time is the Criterion 2 columns of that table: longer t lowers the radiometer temperature as 1/sqrt(t) and raises A_req when Criterion 2 is binding.

| nu (MHz) | Limit (dBµV/m) | Area | Near field | A_req N=1 (dB) | A_req N=4 (dB) | A_req N=23 (dB) | A_req N=31 (dB) | Coherent N=4 (dB) | Coherent N=23 (dB) | Coherent N=31 (dB) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | 24 | dipole_1p64 | no | 87.182 | 93.203 | 100.800 | 102.096 | 99.224 | 114.417 | 117.010 |
| 5.000000 | 24 | planning_30m2 | no | 75.240 | 81.261 | 88.857 | 90.154 | 87.281 | 102.475 | 105.067 |
| 5.000000 | 34 | dipole_1p64 | no | 97.182 | 103.203 | 110.800 | 112.096 | 109.224 | 124.417 | 127.010 |
| 5.000000 | 34 | planning_30m2 | no | 85.240 | 91.261 | 98.857 | 100.154 | 97.281 | 112.475 | 115.067 |
| 5.000000 | 44 | dipole_1p64 | no | 107.182 | 113.203 | 120.800 | 122.096 | 119.224 | 134.417 | 137.010 |
| 5.000000 | 44 | planning_30m2 | no | 95.240 | 101.261 | 108.857 | 110.154 | 107.281 | 122.475 | 125.067 |
| 17.000000 | 24 | dipole_1p64 | no | 77.392 | 83.413 | 91.010 | 92.306 | 89.434 | 104.627 | 107.220 |
| 17.000000 | 24 | planning_30m2 | no | 76.080 | 82.100 | 89.697 | 90.993 | 88.121 | 103.314 | 105.907 |
| 17.000000 | 34 | dipole_1p64 | no | 87.392 | 93.413 | 101.010 | 102.306 | 99.434 | 114.627 | 117.220 |
| 17.000000 | 34 | planning_30m2 | no | 86.080 | 92.100 | 99.697 | 100.993 | 98.121 | 113.314 | 115.907 |
| 17.000000 | 44 | dipole_1p64 | no | 97.392 | 103.413 | 111.010 | 112.306 | 109.434 | 124.627 | 127.220 |
| 17.000000 | 44 | planning_30m2 | no | 96.080 | 102.100 | 109.697 | 110.993 | 108.121 | 123.314 | 125.907 |
| 27.315495 | 24 | dipole_1p64 | no | 78.422 | 84.443 | 92.040 | 93.336 | 90.463 | 105.657 | 108.249 |
| 27.315495 | 24 | planning_30m2 | no | 81.229 | 87.249 | 94.846 | 96.143 | 93.270 | 108.463 | 111.056 |
| 27.315495 | 34 | dipole_1p64 | no | 88.422 | 94.443 | 102.040 | 103.336 | 100.463 | 115.657 | 118.249 |
| 27.315495 | 34 | planning_30m2 | no | 91.229 | 97.249 | 104.846 | 106.143 | 103.270 | 118.463 | 121.056 |
| 27.315495 | 44 | dipole_1p64 | no | 98.422 | 104.443 | 112.040 | 113.336 | 110.463 | 125.657 | 128.249 |
| 27.315495 | 44 | planning_30m2 | no | 101.229 | 107.249 | 114.846 | 116.143 | 113.270 | 128.463 | 131.056 |
| 50.000000 | 24 | dipole_1p64 | no | 69.735 | 75.756 | 83.352 | 84.649 | 81.776 | 96.970 | 99.562 |
| 50.000000 | 24 | planning_30m2 | no | 77.793 | 83.814 | 91.410 | 92.707 | 89.834 | 105.027 | 107.620 |
| 50.000000 | 34 | dipole_1p64 | no | 79.735 | 85.756 | 93.352 | 94.649 | 91.776 | 106.970 | 109.562 |
| 50.000000 | 34 | planning_30m2 | no | 87.793 | 93.814 | 101.410 | 102.707 | 99.834 | 115.027 | 117.620 |
| 50.000000 | 44 | dipole_1p64 | no | 89.735 | 95.756 | 103.352 | 104.649 | 101.776 | 116.970 | 119.562 |
| 50.000000 | 44 | planning_30m2 | no | 97.793 | 103.814 | 111.410 | 112.707 | 109.834 | 125.027 | 127.620 |

Placing the same received power in one 12 kHz channel, and comparing that temperature with 15 mK, is not the adopted comparison. The adopted temperature uses B_meas in the denominator and the stricter of 15 mK and the 10 MHz, 1000 h radiometer. Relative to the 12 kHz, 15 mK comparison, the adopted A_req is higher by 0.792 dB, 1.632 dB, 6.781 dB, and 3.345 dB at the four study frequencies (calculated). The 0.792 dB term is 10 log10(12000 Hz / 10 kHz). At 50 MHz the measurement bandwidth is 100 kHz, which lowers the referred temperature by 9.208 dB relative to 12 kHz (calculated), while the adopted allowed level is 12.553 dB below 15 mK. The net remains positive. A persistent tone still does not average down: a longer integration tightens Criterion 2 against it. The adopted wideband basis is the specified basis. It is stricter than holding 15 mK fixed for these four frequencies except at 5 MHz, where 15 mK already binds and the only difference from a 12 kHz referral is the 0.792 dB bandwidth term.

## 7. Findings and recommendation

The Bassett check is 76.990 dB, which is 77.0 dB at one decimal place (calculated from the published inputs). The adopted temperatures are 15.000 mK at 5 MHz (`criterion_1`), 12.363 mK at 17 MHz (`criterion_2`), 3.778 mK at 27.315495 MHz (`criterion_2`), and 0.833 mK at 50 MHz (`criterion_2`) (calculated). Wavelengths at those frequencies round to 59.96 m, 17.63 m, 10.98 m, and 6.00 m (calculated).

For one emitter, adopted required attenuation runs from 34.344 dB to 131.791 dB across the distance and level grid (calculated). The 131.791 dB end is the 1 m, 5 MHz, 44 dBµV/m dipole row, and that row is inside the near-field boundary. It stays in the table as a reference coupling. It is not a design value. At core spacing the N = 1 range is 69.735 dB to 107.182 dB (calculated), and those rows are outside the near-field boundary. Four incoherent neighbors add 6.021 dB and raise the minimum to 75.756 dB, which still leaves 1.756 dB after the 74 dB feedthrough (calculated).

The adopted basis is the one the tables support. The difference between the 15 mK limit and the chosen radiometer is 12.447 dB at 5 MHz and at most 12.553 dB at 50 MHz (calculated). That is smaller than the 20 dB span of the three RE102 curves, smaller than the 24.609 dB step from 1 m to 17 m, and smaller than the 29.370 dB step from 17 m to 500 m. Changing the criterion does not remove the attenuation. The far-field core-spacing results still need enclosure attenuation after the largest listed feedthrough, once four neighbors are counted, and for 23 of 24 single-emitter rows even before that count. The applicable space curve is not established, so the budget cannot drop the enclosure on the strength of the one 24 dBµV/m row that the 74 dB filter closes. Own-electronics separation is undefined. The 1 m column cannot close that case, because the far-field formula is flagged at three of the four frequencies and is only marginal at 50 MHz.

**Decision.** Adopt as the Phase-1 emissions budget basis the rule recorded in DEC-007. The allowed in-band emission per element at the antenna is the stricter of the 15 mK published limit and the per-element radiometer noise for 10 MHz and 1000 h. The required enclosure-plus-filter attenuation is computed against the three MIL-STD-461G RE102 reference levels at 1 m, 17 m, 500 m, and 1000 m. Clock synchronization and picket-fence spectral placement, the LuSEE-Night and FARSIDE practice, are a complementary mitigation, not a substitute for attenuation. The requirement applies to every element and every link option. The decision is reversible. The 1 m column remains in the tables with its flag. The far-field core-spacing results are the numbers that can be used. No enclosure shielding effectiveness is assumed.

Alternatives that stay computable:

- (a) The fixed 15 mK limit only, independent of integration. It is the Criterion 1 column. It binds at 5 MHz for the chosen case, and it would bind at all four frequencies for a 12 kHz channel integrated for 1000 h.
- (b) The radiometer-based limit only. It relaxes at low frequency and short integration and tightens at high frequency and long integration. It is the Criterion 2 columns. At 5 MHz and 10 MHz over 1000 h it allows 263.523 mK, which is 12.447 dB looser than 15 mK (calculated).
- (c) A stricter limit than 15 mK, if a later science requirement sets one. `evaluate_study` accepts that temperature. The committed tables use 15 mK.
- (d) Reliance on picket-fence clocking and flagging of contaminated bins instead of attenuation, accepting loss of those bins. No decibel credit is applied. The fraction of bins lost is not calculated.

## 8. 2027 tests

Proposed measurements, not results:

1. Conducted and radiated emissions of candidate digitizer, processor, buffer, power-converter, and link-terminal electronics across 5-50 MHz in a shielded chamber.
2. Enclosure and feedthrough-filter attenuation at the same frequencies, so the 10 MHz datasheet column can be replaced by a measured insertion loss.
3. A picket-fence bin-contamination check: which spectral bins a synchronized clock and its harmonics occupy, and which of those bins would be flagged.

DEC-004 already calls for conducted and radiated emissions of candidate chargers, converters, and battery-management electronics. The list above adds the element electronics named in issue #6. Any test using powered hardware or transmitters requires Nick's explicit go. This study operates no transmitter and no powered hardware.

## 9. Open items

- The separation between each element's antenna and its digitizer, processor, buffer, and link terminal is not defined. The 1 m distance is a planning estimate. A near-field coupling model was not applied.
- Which Figure RE102-3 curve a space procurement would apply is not established. All three flat levels are carried.
- CISPR 32 / EN 55032 Class B numeric radiated limit: not found in the sources reviewed.
- Element-enclosure shielding effectiveness at 5-50 MHz: not found in the sources reviewed. The 100 dB Chang'e-4 figure is a chamber specification.
- Measured emissions of this project's electronics: none. The RE102 levels are reference limits.
- Chang'e-4 lander field strength in physical units: not found in the sources reviewed. ROLSES-1 quantitative lander emission: not found in the sources reviewed. LuSEE-Night numeric shielding effectiveness or emission requirement: not found in the sources reviewed. FARSIDE numeric element emission limit: not found in the sources reviewed. FarView numeric limit: not found in the sources reviewed.
- Polarization, the antenna pattern, and ground reflection are omitted. The dipole far-field role is an upper bound only under the assumptions in Section 3.
- The N sum places every emitter at one distance. It is not the P32 geometry. N = 4 is a planning estimate for interior grid neighbors.
- Picket-fence bin loss is not calculated. No clock harmonic list is adopted. Alternative (d) has no decibel value.
- Feedthrough insertion loss is not tabulated at 5, 17, 27.315495, or 50 MHz. The margin uses the published 10 MHz column without interpolation and without an installation credit.
- A science limit stricter than 15 mK is not set.
- The array radiometer for N = 32 is tabulated and is not the adopted allowed level.

## 10. References

- Bassett et al. 2020. https://arxiv.org/abs/2003.03468
- Burns et al. 2019, FARSIDE. https://arxiv.org/abs/1911.08649
- Hibbard et al. 2025, ROLSES-1. https://arxiv.org/abs/2503.09842
- LuSEE-Night preliminary design review. https://zenodo.org/records/8173062
- LuSEE-Night flight spectrometer. OSTI 2500292.
- Kotov, LuSEE-Night power distribution. OSTI 3028965.
- MIL-STD-461G, 11 December 2015. Figure RE102-3, Table II, paragraphs 4.3.10.3.1, 5.18.1, 5.18.2, and 5.18.3.3. https://everyspec.com/MIL-STD/MIL-STD-0300-0499/download.php?spec=MIL-STD-461G.053915.pdf
- Polidan et al. 2024, FarView. https://arxiv.org/abs/2404.03840
- Smith and Pober 2025. https://arxiv.org/abs/2504.08965
- Spectrum Control, panel-mount DC single-line EMI filters, approved for release February 2025. https://www.spectrumcontrol.com/asset/single-line-emi-filters.pdf
- Zhu et al. 2020, Chang'e-4 low-frequency spectrometer ground experiments. https://arxiv.org/abs/2012.04347
- Pathfinder reference, this repository: `docs/pathfinder-reference-v1.md`. Site-ranking shielding discussion: `docs/site-ranking-v2.md`. Night-power EMI notes: `docs/night-power-trade-v1.md`. Halo link: `docs/halo-link-v1.md`.
