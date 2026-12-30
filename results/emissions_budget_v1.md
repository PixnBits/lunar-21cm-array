# Element emissions and shielding budget (v1)

Calculated quantities use `sim.emissions_budget`. The decision record is `docs/emissions-budget-v1.md`.

## Assumptions

Frequencies are 5 MHz, 17 MHz, the z = 51 pathfinder frequency, and 50 MHz. Tsky = 5000 K * (nu/50 MHz)^-2.5 (planning estimate, published; Polidan et al. 2024 eq. 2, via `system_temperature_k`). Sky noise only. One polarization.

Criterion 1 is 15 mK at the antenna (published; Bassett et al. 2020, driven by DAPPER). The sky ratio is 10 log10(Tsky / 15 mK). Bassett's own 77.0 dB check adds the published approximate 10 dB by which RFI lies above a 75,000 K galaxy. That offset is not added to the sky ratio.

Criterion 2 is Tsky / sqrt(B t) for one element. The pairs are 10 MHz and 1000 h, 12 kHz and 1000 h, 12 kHz and 60 s, and 1 MHz and 1000 h. B and t are planning estimates from the pathfinder reference. The chosen case is 10 MHz and 1000 h. The adopted allowed temperature is the smaller of Criterion 1 and that chosen case. The optional array radiometer uses N = 32 and is not adopted. A persistent tone does not average down, so a longer integration tightens Criterion 2 relative to the tone. At fixed bandwidth, T(60 s) / T(1000 h) = 2.44949e2 (calculated).

Emitter levels are the flat Figure RE102-3 values from 2 MHz to 100 MHz: 24, 34, and 44 dBµV/m (published, MIL-STD-461G). The figure caption covers space systems. The curve labels name aircraft categories. Which curve a space procurement would apply is not established here. All three are carried. They are not measurements of project hardware. E = 10^((L - 120) / 20). RE102 places the antenna 1 m from the test-setup boundary (published, MIL-STD-461G 5.18.3.3). E(d) = E(1 m) * 1 m / d. Rows with d < lambda/(2 pi) are flagged. The scaling is still shown. No near-field correction is applied.

S = E^2 / eta0 with eta0 = 376.730313668 ohm. P = S * A. The dipole area is 1.64 lambda^2 / (4 pi) (calculated). The other area is A_eff = 30 m^2 (planning estimate, published in the pathfinder reference). T = P / (k B_meas). B_meas is the Table II bandwidth (published, MIL-STD-461G): 10 kHz on both rows from 150 kHz to 30 MHz, and 100 kHz from 30 MHz through 1 GHz. The shared endpoint at 30 MHz is assigned to the 100 kHz row. Exactly 150 kHz is outside the rows used here. The limit is read as the field inside B_meas.

Incoherent emitters at one distance add as +10 log10(N). Coherent addition, +20 log10(N), is an upper bound. CISPR 32 / EN 55032 Class B numeric radiated limit: not found in the sources reviewed. Element-enclosure shielding effectiveness at 5-50 MHz: not found in the sources reviewed.

## Tables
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

RE102 reference field at 1 m (calculated from the published limits). Figure RE102-3 is flat at these three levels from 2 MHz to 100 MHz. The caption covers aircraft and space systems. The curve labels name aircraft categories. Which curve a space procurement would apply is not established here. These are reference levels, not measurements of project hardware.

| Emitter | Limit (dBµV/m) | E at 1 m (V/m) |
| --- | --- | --- |
| fixed_wing_external_helicopter | 24 | 1.58489e-5 |
| fixed_wing_internal_under_25m | 34 | 5.01187e-5 |
| fixed_wing_internal_25m_or_more | 44 | 1.58489e-4 |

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

Summation factors (calculated). Incoherent temperatures add as N, +10 log10(N). Coherent addition is +20 log10(N) and is an upper bound, not the adopted sum. At fixed distance, A_req(N) = A_req(1) + that factor. Every emitter in the sum is placed at the same distance. This is not a sum over the P32 coordinates. N = 1 is the element's own electronics. N = 4 is a planning estimate for the nearest core neighbors. N = 23 is the other core elements (calculated). N = 31 is every other P32 element (calculated).

| N | Incoherent (dB) | Coherent upper bound (dB) |
| --- | --- | --- |
| 1 | 0.000 | 0.000 |
| 4 | 6.021 | 12.041 |
| 23 | 13.617 | 27.235 |
| 31 | 14.914 | 29.827 |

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
