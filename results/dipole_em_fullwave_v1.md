# Full-wave dipole on regolith (v1)

Calculated quantities use `sim.dipole_em_fullwave`. They are a thin-wire method-of-moments solution. They are not a measurement. Every CSV row has result class `calculated`.

The wire is 10.0 m tip to tip (planning geometry) with radius 1.0 mm, the same radius as `sim.dipole_regolith`. The baseline height above a flat interface is 0.05 m (planning estimate, not a buried or touching strip). Baseline regolith is eps_r = 3.0, tan d = 0.005/3, the FARSIDE nominal read as eps'' = 0.005 (Burns et al. 2019, as used in DEC-008). The DEC-005 30 m^2 placeholder is an input to the comparison and is not replaced.

nu21 = 1420.405751768 MHz (measured). z = 51 (planning estimate). The z = 51 frequency is 27.315495 MHz (calculated). P32 has 32 elements (calculated from the pathfinder configuration). At that frequency the baseline full-wave high-Z sensitivity is 33.2323 mJy, the E1 analytic high-Z value is 64.7924 mJy, and the 30 m^2 placeholder is 11.0397 mJy (all calculated). Placeholder at three decimal places is 11.040 mJy.

## Validation

The textbook 73.1 + j42.5 ohm value is the induced-EMF impedance of a sinusoidal half-wave current (Balanis; Harrington). The column r_sin_ohm is that reaction on this rooftop matrix. r_ohm is the driven delta-gap solution at the same frequency. The gap is one segment wide, so the driven reactance moves slowly with N. power_ratio is the full-sphere radiated power divided by accepted power. dr_dense_ohm is the production Sommerfeld step (dk = 0.30 rad/m) minus the dense uniform trapezoid (N_PER_CYCLE = 6) at 30 MHz on the baseline stack, -11.2851 + j 1.0753 ohm.

| N | R_drive | X_drive | R_sin | X_sin | symmetry | power_ratio |
| --- | --- | --- | --- | --- | --- | --- |
| 15 | 78.2652 | 42.9107 | 73.3469 | 41.1578 | 8.759e-16 | 1.000000 |
| 25 | 78.6482 | 44.1799 | 73.1753 | 42.0841 | 1.436e-15 | 1.000000 |
| 35 | 78.8438 | 44.5698 | 73.1281 | 42.3082 | 2.867e-15 | 1.000000 |

## Baseline regolith mesh

Baseline regolith, eps_r = 3.0, tan d = 0.005/3, h = 0.05 m. N = 25 repeats the production spectrum at that frequency. Input impedance near the antiresonance shifts with mesh and cannot be stated as converged. Sky-side effective area and P32 high-Z rms move only modestly. A measured Z_in near this antiresonance is not a comparison against a converged calculation. A physical measurement check of the full-wave or layered-medium sky-side effective area A_eff(f) (Package 3, impedance and beam measurement on regolith simulant) is required before reopening DEC-008 or replacing the 30 m^2 placeholder. The numerical tolerance remains undefined.

| MHz | N | R | X | f_sky | A_eff_sky | dS_fw |
| --- | --- | --- | --- | --- | --- | --- |
| 27.315495 | 15 | 2949.2487 | 1331.2898 | 0.160291 | 10.6997 | 32.4554 |
| 27.315495 | 25 | 3512.8945 | 12.4786 | 0.159896 | 10.7309 | 33.2323 |
| 27.315495 | 35 | 3383.9752 | -634.2028 | 0.159783 | 10.7394 | 33.6329 |
| 30.000000 | 15 | 2191.3393 | -1690.8909 | 0.148753 | 9.4301 | 45.3760 |
| 30.000000 | 25 | 1300.5836 | -1656.6410 | 0.147171 | 9.3988 | 46.3000 |
| 30.000000 | 35 | 1060.3960 | -1570.9440 | 0.146735 | 9.3898 | 46.8170 |

## Baseline spectrum

half_eps3.00 is the baseline half-space. A_eff_sky = lambda^2 U_zenith / P_accepted. It is not multiplied by f_sky again. T_A = f_sky T_sky + (1 - f_sky) T_moon, with T_moon = 100 K (Rotermund et al. 2026 night value, a planning input). T_sky is the pathfinder sky model. High-Z coupling uses the same Rout, CB, and v_n as `sim.dipole_regolith`. E1 areas are that analytic model at eps_r = 3, not this solver. Sky-dominated study frequencies (T_A > T_rx_ref): 5.000000, 10.000000, 17.000000 MHz. Receiver-dominated: 27.315495, 30.000000, 40.000000, 50.000000 MHz.

At 30 MHz, full-wave A_eff_sky = 9.3988 m^2 and E1 A_match = 2.8556 m^2 (calculated). The placeholder area is 30 m^2 and is not replaced.

| MHz | R | X | f_sky | A_eff_sky | A_E1 | dS_fw | dS_E1 | dS_30m2 | sky |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | 10.0726 | -1274.0910 | 0.1136 | 140.3892 | 70.5606 | 28.4134 | 65.3076 | 770.1139 | yes |
| 10.000000 | 42.9015 | -335.9521 | 0.1246 | 39.9049 | 18.7401 | 17.0055 | 38.5770 | 136.1382 | yes |
| 17.000000 | 175.2574 | 372.1770 | 0.1412 | 17.3515 | 7.8285 | 9.3458 | 31.6686 | 36.1291 | yes |
| 27.315495 | 3512.8945 | 12.4786 | 0.1599 | 10.7309 | 5.0738 | 33.2323 | 64.7924 | 11.0397 | no |
| 30.000000 | 1300.5836 | -1656.6410 | 0.1472 | 9.3988 | 2.8556 | 46.3000 | 63.0781 | 8.7333 | no |
| 40.000000 | 202.0314 | -72.5815 | 0.0767 | 1.3672 | 1.7303 | 58.5190 | 530.7980 | 4.2543 | no |
| 50.000000 | 588.1900 | 706.9550 | 0.1336 | 0.0130 | 1.2783 | 28252.7762 | 289.3565 | 2.4353 | no |

Baseline first half-wave resonance is 13.179688 MHz, R = 83.5663 ohm, X = -0.8442 ohm (calculated). Free space and the baseline use the sample grid 4, 8, 11, 14, 17, 21, and 26 MHz, bisected 6 times. Other cases are bracketed by the study frequencies and refined by 3 regula-falsi steps. Zenith field factor |exp(jkh)+R_para exp(-jkh)| at 30 MHz is 0.7328 (calculated).

## Sensitivity at 30 MHz and at z = 51

eps_r cases use tan d = 0.005/3 and h = 0.05 m. tan d cases use eps_r = 3 and h = 0.05 m. Height cases use eps_r = 3 and tan d = 0.005/3. Two-layer rows use eps_r1 = 3, tan d1 = 0.005/3, h = 0.05 m, bedrock tan d2 = 0.010 (the Chang'e-6 regolith loss scale used here as a planning value for lossy bedrock, not a measured bedrock loss tangent), and bedrock eps_r in 7.0, 7.5, 8.0. That bracket is the dense mare-basalt range compiled from Apollo samples in Carrier, Olhoeft, and Mendell 1991 and used with Chang'e substrate contrast. It is not a new measurement, and the Lunar Sourcebook tables were not re-read for this package. A 3 to 10 m layer does not reproduce the half-space: the HF attenuation length in this regolith is hundreds of metres, so the bedrock still reflects.

| case | f_res_MHz | R_30 | X_30 | f_sky_30 | A_sky_30 | dS_z51 | dS_E1_z51 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| free | 14.539063 | 4278.0869 | -767.9026 | 0.5000 | 19.5036 | 22.7231 | 64.7924 |
| half_eps2.05 | 13.620490 | 2053.4074 | -1975.0555 | 0.2157 | 12.8980 | 27.7625 | 64.7924 |
| half_eps3.00 | 13.179688 | 1300.5836 | -1656.6410 | 0.1472 | 9.3988 | 33.2323 | 64.7924 |
| half_eps3.85 | 12.952397 | 1056.2526 | -1423.4028 | 0.1103 | 7.2569 | 37.8308 | 64.7924 |
| half_tand0.001 | 13.188943 | 1299.9264 | -1657.5079 | 0.1473 | 9.4063 | 33.2329 | 64.7924 |
| half_tand0.004 | 13.189961 | 1302.8690 | -1653.6030 | 0.1468 | 9.3729 | 33.2303 | 64.7924 |
| half_tand0.010 | 13.191948 | 1308.6387 | -1645.7656 | 0.1458 | 9.3067 | 33.2256 | 64.7924 |
| half_h0.01 | 12.317540 | 433.3137 | -986.6596 | 0.1258 | 8.5447 | 34.7078 | 64.7924 |
| half_h0.10 | 13.533091 | 2048.4080 | -1806.8384 | 0.1563 | 9.7860 | 32.3373 | 64.7924 |
| two_d3_eps7.5 | 13.111070 | 1403.3507 | -1739.5080 | 0.0850 | 5.7074 | 54.9400 | 64.7924 |
| two_d5_eps7.5 | 13.236274 | 1322.5387 | -1571.1882 | 0.2088 | 9.2943 | 23.6713 | 64.7924 |
| two_d10_eps7.5 | 13.137194 | 1239.1113 | -1646.0193 | 0.1613 | 15.5433 | 40.1265 | 64.7924 |
| two_d5_eps7.0 | 13.232216 | 1320.6246 | -1577.2337 | 0.2034 | 9.2689 | 24.2220 | 64.7924 |
| two_d5_eps8.0 | 13.240164 | 1324.1986 | -1565.5454 | 0.2141 | 9.3218 | 23.1773 | 64.7924 |

## Limits

The conductor is a thin PEC wire, not a flat strip on the soil. The interface is an infinite flat plane, with no rocks and no roughness. The wire sits at a finite height above that plane. It is not buried and it does not touch the regolith. Ground power is accepted power minus sky power. It is not a separate integral of a lossy-medium Poynting flux. No bench measurement has been compared with these impedances or areas. Package 3, a regolith-simulant bench, stays gated on Nick's explicit hardware go. Until a measurement check of A_eff(f) exists, DEC-008 does not replace the DEC-005 30 m^2 placeholder.
