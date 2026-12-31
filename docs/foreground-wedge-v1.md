# Foreground wedge and horizon limit for the P32 array (v1)

This note calculates the foreground wedge for one P32 cluster, the fraction of modes that remain outside it, the coherent-stack and compact-core cluster counts after that cut, and a chromatic calibration leakage tolerance. The leakage tolerance replaces the no-avoidance proxy in the placement-tolerance study. It informs DEC-009 (issue #11) and DEC-010 (issue #13). It changes no decision. It closes no issue. DEC-001 through DEC-010 stay as adopted. Issue #11 and issue #13 remain open ([PixnBits/lunar-21cm-array#11](https://github.com/PixnBits/lunar-21cm-array/issues/11), [PixnBits/lunar-21cm-array#13](https://github.com/PixnBits/lunar-21cm-array/issues/13)).

Regenerate the result tables with `python3 -m sim.foreground_wedge`. That command writes `results/foreground_wedge_v1.csv` and `results/foreground_wedge_v1.md`. This narrative is `render_document()` in `sim/foreground_wedge.py` and embeds that result text. The command does not write this file.

## Method

Wedge slopes use the published delay mapping. H0 is kept as 1/D_H, with D_H the Hubble distance in Mpc, because the slope is dimensionless and repo k is Mpc^-1. The Pober et al. 2014 Table 2 buffer of 0.1 h Mpc^-1 is converted by h = H0/100. The optimistic beam limit uses a free-space dipole FWHM because the beamformer element is isotropic and the repository defines no element primary-beam FWHM. That FWHM is a planning estimate. A horizon-pointing dipole sees the horizon.

Mode retention on |k| = k0 assumes mu uniform on [-1, 1]. The noise factor is the sampled fraction, not the full-shell fraction. D2n,wedge = D2n / sqrt(f_sampled) for the coherent visibility stack and the compact core. The no-wedge column calls the intercluster threshold and landing functions with no extra factor. The pessimistic redundant-only condition is stated and is not given an extra numeric penalty.

Chromatic leakage reuses the placement redundant-calibration residuals. The delay power is the Blackman-Harris DFT of the smooth sky times the frequency-dependent part of m_ij. The budget is the power that lands in a |k| = 0.1 Mpc^-1 shell outside the horizon, or outside the horizon plus the published buffer, divided by D2s. Allowable sigma_u is interpolated on that ratio.

## Results

Calculated quantities use `sim.foreground_wedge`. Primary inputs are `sim/pathfinder_ref.py`, `sim/intercluster_scaling.py`, `sim/beamformer_cal.py`, `sim/dipole_regolith.py`, and `sim/placement_tolerance.py`. No quantity in this file is a measurement of a placed antenna. This study changes no decision. It closes no issue. DEC-001 through DEC-010 stay as adopted. Issue #11 and issue #13 remain open.

## Definitions

The wedge follows the delay mapping of Datta, Bowman and Carilli 2010 (arXiv:1005.4071), Morales et al. 2012 (arXiv:1202.3830), Parsons et al. 2012 (arXiv:1204.4749), Thyagarajan et al. 2013 (ApJ, 776, 6), Pober et al. 2014 (arXiv:1310.7031), and Thyagarajan et al. 2015 (ApJ, 804, 14). k_perp = 2 pi u / Dc and k_parallel = 2 pi nu21 H0 E(z) eta / (c (1+z)^2), with the horizon delay eta = b sin(theta) / c. The ratio is k_parallel / k_perp = Dc H0 E(z) sin(theta) / (c (1+z)). H0/c = 1/D_H and D_H = hubble_distance_mpc(), so H0 is 1 over the Hubble distance in Mpc. The shorthand Dc E(z) / (c (1+z)) omits this H0. Repo k is Mpc^-1. h = H0/100 = 0.676600 (calculated). Pober et al. 2014 Table 2 place a buffer of 0.100000 h Mpc^-1 beyond the horizon (published). The converted buffer is 0.067660 Mpc^-1 (calculated).

Pober et al. 2014 Table 2 label three models (published definitions). Optimistic: the wedge extends to the FWHM of the primary beam, k_par,pb = sin(FWHM/2) k_par,hor. Moderate: the wedge extends 0.1 h Mpc^-1 beyond the horizon. Pessimistic: the same 0.1 h Mpc^-1 buffer, and only instantaneously redundant baselines are combined coherently. `sim.beamformer_cal` uses an isotropic element and defines no element FWHM. The optimistic slope uses the free-space sinusoidal-current pattern in `sim.dipole_regolith` for the DEC-008 E1 length, with beta = pi L / lambda_free (planning estimate). At z = 51 that FWHM is 53.596592 deg (planning estimate). A surface-laid dipole has a horizontal axis. A horizon-pointing dipole sees the horizon, and the isotropic beamformer element sees the horizon as well. The horizon line remains the geometric bound.

On a shell of radius k0, mu = k_parallel / |k| is uniform on [-1, 1]. A mode lies inside the wedge when |k_parallel| < slope k_perp + buffer. With a zero buffer the retained fraction is 1 - slope / sqrt(1 + slope^2), counting both hemispheres. The sampled fraction is the share of modes whose k_perp lies in the layout interval and that sit outside the wedge. Thermal noise on the spherically averaged power spectrum is taken to scale as 1/sqrt(number of independent modes) (planning estimate). Foreground avoidance removes modes the no-wedge calculation counted, so D2n,wedge = D2n / sqrt(f_sampled) and the no-wedge D2n is the reference. f_sampled at z = 51 and k = 0.1 Mpc^-1 is the factor applied to the coherent visibility stack and to the compact core. The full-shell fraction is reported and is not that factor. The incoherent spectral average is left at its no-wedge count. Band-edge retention is geometry and is not a second noise law.

The P32 core has 276 baselines in 38 groups, of which 274 baselines sit in multi-member groups (fraction 0.992754, calculated). The pessimistic line uses the moderate buffer. The published redundant-only condition is not given a separate noise factor. An unknown offset above the 1.000e-6 m group-key tolerance splits every multi-member group in the placement-tolerance study, so instantaneous redundancy is absent at those deployment scales.

k_perp = 2 pi b / (lambda Dc), the inverse of perpendicular_baseline_m. The core minimum baseline is 17.0 m. The core maximum is the 6 by 4 diagonal, 99.126182 m at every frequency (calculated). The halo ring reaches 1000.000000 m (calculated). Core-halo and halo-halo spacings leave a gap between the core diagonal and the ring. The P32+halo sampled fraction integrates the filled interval from 17 m to that maximum (planning estimate of the sampled range). Noise thresholds exclude the halo, as in the pathfinder and intercluster formulas. The compact core tiles 24 N_c noise-core elements on a 17 m grid. The grid is the most square factor pair with nx >= ny. N_c = 1 is the 6 by 4 core. Empty sites are not added.

At N_c = 1 the tile is 6 by 4, b_max = 99.126182 m, k_perp max = 4.641e-3 Mpc^-1 (calculated). At the no-wedge placeholder SNR = 1 count for 10,000 h, N_c = 12896, the tile is 624 by 496, b_max = 13527.065683 m, k_perp max = 6.334e-1 Mpc^-1 (calculated). The baseline for k = 0.1 Mpc^-1 at z = 51 is 2135.770956 m (calculated).

Chromatic leakage uses the same 16 realizations, position tags, and gain tags as `sim.placement_tolerance`. Positions are drawn once per realization, sigma_u, and nominal frequency, and held across the band. Residual complex gains are the degeneracy-projected gains. m_ij = r_i conj(r_j) multiplies the visibility, the placement convention. A spectrally flat complex factor is removed by subtracting the mean of m_ij over the channel grid. The smooth sky is the beamformer point-source sum, scaled so the mean square visibility equals T_sky^2 in mK^2. T_sky is system_temperature_k, the pathfinder model from Polidan et al. 2024 (arXiv:2404.03840). T_sig = sqrt(D2s), from Mondal and Barkana 2023 (arXiv:2305.08593). Moving smooth-spectrum foregrounds through a chromatic calibration residual is the leakage discussed by Barry et al. 2016 (arXiv:1603.00607) and Ewall-Wice et al. 2017 (arXiv:1610.02689). The delay transform is a 21-channel DFT. The taper is a 4-term Blackman-Harris window with coefficients 0.35875, 0.48829, 0.14128, and 0.01168, normalized to unit mean square. Parsons et al. 2012 (arXiv:1204.4749) define the windowed delay spectrum. Those four coefficients are the taper used here. The power-spectrum band is B_PS_HZ centred on each clock frequency and clipped to 5-50 MHz. At 5 MHz the window is 5-10 MHz. At 50 MHz it is 45-50 MHz. k_parallel uses the nominal frequency. k_perp uses the perturbed baseline at the nominal wavelength. The horizon shell sums delay bins with |k_parallel| above the horizon, ||k| - 0.1| <= 0.050000 Mpc^-1, and the baseline's |k| = 0.1 mode outside the horizon. The buffer shell uses the horizon bound plus the converted 0.1 h Mpc^-1 buffer. The ratio is that power, averaged over core baselines and realizations, divided by D2s. The half-width is a planning estimate set beside the delay-bin spacing. Integrated super-horizon power is reported and is not the budget metric. The normal-matrix map is linear in the right-hand side, so each gain solve is a product with the particular solution from solve_normal.

## Geometry

| Frequency (MHz) | z | Dc (Mpc) | FWHM (deg) | sin(FWHM/2) | Horizon slope | Primary slope | b(k=0.1) (m) | b core max (m) | b full max (m) | k core max | k full max |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | 283.081150 | 13487.766862 | 88.684992 | 0.698946 | 28.615120 | 20.000421 | 12870.958225 | 99.126182 | 1000.000000 | 7.702e-4 | 7.769e-3 |
| 17.000000 | 82.553280 | 12692.228395 | 74.714925 | 0.606786 | 14.603426 | 8.861153 | 3562.294266 | 99.126182 | 1000.000000 | 2.783e-3 | 2.807e-2 |
| 27.315495 | 51.000000 | 12227.084691 | 53.596592 | 0.450851 | 11.098449 | 5.003747 | 2135.770956 | 99.126182 | 1000.000000 | 4.641e-3 | 4.682e-2 |
| 50.000000 | 27.408115 | 11449.420735 | 32.815810 | 0.282474 | 7.681747 | 2.169892 | 1092.582764 | 99.126182 | 1000.000000 | 9.073e-3 | 9.153e-2 |

## k-mode retention

f_full is the full-shell retained fraction. f_core uses the P32 core baseline interval. f_halo uses the filled interval from 17 m to the halo-ring maximum. Noise scaling uses f_core for one cluster and the compact-core sampled fraction for the tiled core.

| Frequency (MHz) | Line | f_full | f_core | f_halo |
| --- | --- | --- | --- | --- |
| 5.000000 | primary_beam | 1.248e-3 | 1.000e0 | 4.126e-1 |
| 5.000000 | horizon | 6.101e-4 | 1.000e0 | 2.016e-1 |
| 5.000000 | moderate | 6.384e-5 | 1.000e0 | 2.084e-2 |
| 5.000000 | pessimistic | 6.384e-5 | 1.000e0 | 2.084e-2 |
| 17.000000 | primary_beam | 6.308e-3 | 1.000e0 | 1.566e-1 |
| 17.000000 | horizon | 2.336e-3 | 1.000e0 | 5.784e-2 |
| 17.000000 | moderate | 2.449e-4 | 6.212e-1 | 5.808e-3 |
| 17.000000 | pessimistic | 2.449e-4 | 6.212e-1 | 5.808e-3 |
| 27.315495 | primary_beam | 1.939e-2 | 1.000e0 | 1.664e-1 |
| 27.315495 | horizon | 4.035e-3 | 1.000e0 | 3.440e-2 |
| 27.315495 | moderate | 4.235e-4 | 3.746e-1 | 3.368e-3 |
| 27.315495 | pessimistic | 4.235e-4 | 3.746e-1 | 3.368e-3 |
| 50.000000 | primary_beam | 9.180e-2 | 1.000e0 | 1.536e-1 |
| 50.000000 | horizon | 8.367e-3 | 1.000e0 | 1.381e-2 |
| 50.000000 | moderate | 8.818e-4 | 1.900e-1 | 1.274e-3 |
| 50.000000 | pessimistic | 8.818e-4 | 1.900e-1 | 1.274e-3 |

The CSV carries the same fractions at 0.05, 0.1, 0.2, 0.5, and 1.0 Mpc^-1. Where the buffer exceeds k0 the retained fraction is 0 and a threshold would read no window. At k = 0.1 Mpc^-1 the buffer is inside the shell.

At z = 51 and k = 0.1 Mpc^-1 (calculated): primary_beam f_full 0.019391, f_core 1.000000; horizon f_full 0.004035, f_core 1.000000; moderate f_full 4.235e-4, f_core 0.374630; pessimistic f_full 4.235e-4, f_core 0.374630.

## Revised cluster thresholds

The no-wedge rows reproduce `sim.intercluster_scaling` at the same element baselines, integrations, and SNR limits. Visibility-stack and compact-core rows divide D2n by sqrt(f_sampled). Landings reuse the intercluster cargo function and the DEC-005 battery cases. A missing window is written as no window.

| Baseline | Hours | SNR | Architecture | Line | f_sampled | Clusters | Landings | D2n/D2s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| dec005_placeholder | 1000 | snr_1 | incoherent_ps_average | none | not applied | 16629118595 | 125692731-431280917 | 1.000000 |
| dec005_placeholder | 1000 | snr_1 | coherent_visibility_stack | none | not applied | 128954 | 975-3345 | 1.000000 |
| dec005_placeholder | 1000 | snr_1 | full_coherent_compact_core | none | not applied | 128954 | 975-3345 | 1.000000 |
| dec005_placeholder | 1000 | snr_1 | coherent_visibility_stack | primary_beam | 1.000000 | 128954 | 975-3345 | 1.000000 |
| dec005_placeholder | 1000 | snr_1 | full_coherent_compact_core | primary_beam | 0.019360 | 926791 | 7006-24037 | 1.000000 |
| dec005_placeholder | 1000 | snr_1 | coherent_visibility_stack | horizon | 1.000000 | 128954 | 975-3345 | 1.000000 |
| dec005_placeholder | 1000 | snr_1 | full_coherent_compact_core | horizon | 0.004003 | 2038140 | 15406-52860 | 1.000000 |
| dec005_placeholder | 1000 | snr_1 | coherent_visibility_stack | moderate | 0.374630 | 210685 | 1593-5465 | 0.999999 |
| dec005_placeholder | 1000 | snr_1 | full_coherent_compact_core | moderate | 3.919e-4 | 6514330 | 49240-168951 | 1.000000 |
| dec005_placeholder | 1000 | snr_1 | coherent_visibility_stack | pessimistic | 0.374630 | 210685 | 1593-5465 | 0.999999 |
| dec005_placeholder | 1000 | snr_1 | full_coherent_compact_core | pessimistic | 3.919e-4 | 6514330 | 49240-168951 | 1.000000 |
| dec005_placeholder | 1000 | snr_5 | incoherent_ps_average | none | not applied | 415727964869 | 3142318270-10782022924 | 0.200000 |
| dec005_placeholder | 1000 | snr_5 | coherent_visibility_stack | none | not applied | 644770 | 4874-16723 | 0.200000 |
| dec005_placeholder | 1000 | snr_5 | full_coherent_compact_core | none | not applied | 644770 | 4874-16723 | 0.200000 |
| dec005_placeholder | 1000 | snr_5 | coherent_visibility_stack | primary_beam | 1.000000 | 644770 | 4874-16723 | 0.200000 |
| dec005_placeholder | 1000 | snr_5 | full_coherent_compact_core | primary_beam | 0.019360 | 4633954 | 35027-120183 | 0.200000 |
| dec005_placeholder | 1000 | snr_5 | coherent_visibility_stack | horizon | 1.000000 | 644770 | 4874-16723 | 0.200000 |
| dec005_placeholder | 1000 | snr_5 | full_coherent_compact_core | horizon | 0.004003 | 10190700 | 77028-264299 | 0.200000 |
| dec005_placeholder | 1000 | snr_5 | coherent_visibility_stack | moderate | 0.374630 | 1053425 | 7963-27321 | 0.200000 |
| dec005_placeholder | 1000 | snr_5 | full_coherent_compact_core | moderate | 3.919e-4 | 32571648 | 246196-844755 | 0.200000 |
| dec005_placeholder | 1000 | snr_5 | coherent_visibility_stack | pessimistic | 0.374630 | 1053425 | 7963-27321 | 0.200000 |
| dec005_placeholder | 1000 | snr_5 | full_coherent_compact_core | pessimistic | 3.919e-4 | 32571648 | 246196-844755 | 0.200000 |
| dec005_placeholder | 5000 | snr_1 | incoherent_ps_average | none | not applied | 665164744 | 5027710-17251237 | 1.000000 |
| dec005_placeholder | 5000 | snr_1 | coherent_visibility_stack | none | not applied | 25791 | 195-669 | 0.999992 |
| dec005_placeholder | 5000 | snr_1 | full_coherent_compact_core | none | not applied | 25791 | 195-669 | 0.999992 |
| dec005_placeholder | 5000 | snr_1 | coherent_visibility_stack | primary_beam | 1.000000 | 25791 | 195-669 | 0.999992 |
| dec005_placeholder | 5000 | snr_1 | full_coherent_compact_core | primary_beam | 0.019360 | 185359 | 1402-4808 | 0.999995 |
| dec005_placeholder | 5000 | snr_1 | coherent_visibility_stack | horizon | 1.000000 | 25791 | 195-669 | 0.999992 |
| dec005_placeholder | 5000 | snr_1 | full_coherent_compact_core | horizon | 0.004003 | 407628 | 3082-10572 | 1.000000 |
| dec005_placeholder | 5000 | snr_1 | coherent_visibility_stack | moderate | 0.374630 | 42137 | 319-1093 | 0.999999 |
| dec005_placeholder | 5000 | snr_1 | full_coherent_compact_core | moderate | 3.919e-4 | 1302866 | 9848-33791 | 1.000000 |
| dec005_placeholder | 5000 | snr_1 | coherent_visibility_stack | pessimistic | 0.374630 | 42137 | 319-1093 | 0.999999 |
| dec005_placeholder | 5000 | snr_1 | full_coherent_compact_core | pessimistic | 3.919e-4 | 1302866 | 9848-33791 | 1.000000 |
| dec005_placeholder | 5000 | snr_5 | incoherent_ps_average | none | not applied | 16629118595 | 125692731-431280917 | 0.200000 |
| dec005_placeholder | 5000 | snr_5 | coherent_visibility_stack | none | not applied | 128954 | 975-3345 | 0.200000 |
| dec005_placeholder | 5000 | snr_5 | full_coherent_compact_core | none | not applied | 128954 | 975-3345 | 0.200000 |
| dec005_placeholder | 5000 | snr_5 | coherent_visibility_stack | primary_beam | 1.000000 | 128954 | 975-3345 | 0.200000 |
| dec005_placeholder | 5000 | snr_5 | full_coherent_compact_core | primary_beam | 0.019360 | 926791 | 7006-24037 | 0.200000 |
| dec005_placeholder | 5000 | snr_5 | coherent_visibility_stack | horizon | 1.000000 | 128954 | 975-3345 | 0.200000 |
| dec005_placeholder | 5000 | snr_5 | full_coherent_compact_core | horizon | 0.004003 | 2038140 | 15406-52860 | 0.200000 |
| dec005_placeholder | 5000 | snr_5 | coherent_visibility_stack | moderate | 0.374630 | 210685 | 1593-5465 | 0.200000 |
| dec005_placeholder | 5000 | snr_5 | full_coherent_compact_core | moderate | 3.919e-4 | 6514330 | 49240-168951 | 0.200000 |
| dec005_placeholder | 5000 | snr_5 | coherent_visibility_stack | pessimistic | 0.374630 | 210685 | 1593-5465 | 0.200000 |
| dec005_placeholder | 5000 | snr_5 | full_coherent_compact_core | pessimistic | 3.919e-4 | 6514330 | 49240-168951 | 0.200000 |
| dec005_placeholder | 10000 | snr_1 | incoherent_ps_average | none | not applied | 166291186 | 1256928-4312810 | 1.000000 |
| dec005_placeholder | 10000 | snr_1 | coherent_visibility_stack | none | not applied | 12896 | 98-335 | 0.999953 |
| dec005_placeholder | 10000 | snr_1 | full_coherent_compact_core | none | not applied | 12896 | 98-335 | 0.999953 |
| dec005_placeholder | 10000 | snr_1 | coherent_visibility_stack | primary_beam | 1.000000 | 12896 | 98-335 | 0.999953 |
| dec005_placeholder | 10000 | snr_1 | full_coherent_compact_core | primary_beam | 0.019360 | 92680 | 701-2404 | 0.999990 |
| dec005_placeholder | 10000 | snr_1 | coherent_visibility_stack | horizon | 1.000000 | 12896 | 98-335 | 0.999953 |
| dec005_placeholder | 10000 | snr_1 | full_coherent_compact_core | horizon | 0.004003 | 203814 | 1541-5286 | 1.000000 |
| dec005_placeholder | 10000 | snr_1 | coherent_visibility_stack | moderate | 0.374630 | 21069 | 160-547 | 0.999976 |
| dec005_placeholder | 10000 | snr_1 | full_coherent_compact_core | moderate | 3.919e-4 | 651433 | 4924-16896 | 1.000000 |
| dec005_placeholder | 10000 | snr_1 | coherent_visibility_stack | pessimistic | 0.374630 | 21069 | 160-547 | 0.999976 |
| dec005_placeholder | 10000 | snr_1 | full_coherent_compact_core | pessimistic | 3.919e-4 | 651433 | 4924-16896 | 1.000000 |
| dec005_placeholder | 10000 | snr_5 | incoherent_ps_average | none | not applied | 4157279649 | 31423183-107820230 | 0.200000 |
| dec005_placeholder | 10000 | snr_5 | coherent_visibility_stack | none | not applied | 64477 | 488-1673 | 0.200000 |
| dec005_placeholder | 10000 | snr_5 | full_coherent_compact_core | none | not applied | 64477 | 488-1673 | 0.200000 |
| dec005_placeholder | 10000 | snr_5 | coherent_visibility_stack | primary_beam | 1.000000 | 64477 | 488-1673 | 0.200000 |
| dec005_placeholder | 10000 | snr_5 | full_coherent_compact_core | primary_beam | 0.019360 | 463396 | 3503-12019 | 0.200000 |
| dec005_placeholder | 10000 | snr_5 | coherent_visibility_stack | horizon | 1.000000 | 64477 | 488-1673 | 0.200000 |
| dec005_placeholder | 10000 | snr_5 | full_coherent_compact_core | horizon | 0.004003 | 1019070 | 7703-26430 | 0.200000 |
| dec005_placeholder | 10000 | snr_5 | coherent_visibility_stack | moderate | 0.374630 | 105343 | 797-2733 | 0.199999 |
| dec005_placeholder | 10000 | snr_5 | full_coherent_compact_core | moderate | 3.919e-4 | 3257165 | 24620-84476 | 0.200000 |
| dec005_placeholder | 10000 | snr_5 | coherent_visibility_stack | pessimistic | 0.374630 | 105343 | 797-2733 | 0.199999 |
| dec005_placeholder | 10000 | snr_5 | full_coherent_compact_core | pessimistic | 3.919e-4 | 3257165 | 24620-84476 | 0.200000 |
| package1_fullwave | 1000 | snr_1 | incoherent_ps_average | none | not applied | 488424568593 | 3691802272-12667430002 | 1.000000 |
| package1_fullwave | 1000 | snr_1 | coherent_visibility_stack | none | not applied | 698874 | 5283-18126 | 1.000000 |
| package1_fullwave | 1000 | snr_1 | full_coherent_compact_core | none | not applied | 698874 | 5283-18126 | 1.000000 |
| package1_fullwave | 1000 | snr_1 | coherent_visibility_stack | primary_beam | 1.000000 | 698874 | 5283-18126 | 1.000000 |
| package1_fullwave | 1000 | snr_1 | full_coherent_compact_core | primary_beam | 0.019360 | 5022799 | 37966-130268 | 1.000000 |
| package1_fullwave | 1000 | snr_1 | coherent_visibility_stack | horizon | 1.000000 | 698874 | 5283-18126 | 1.000000 |
| package1_fullwave | 1000 | snr_1 | full_coherent_compact_core | horizon | 0.004003 | 11045825 | 83491-286477 | 1.000000 |
| package1_fullwave | 1000 | snr_1 | coherent_visibility_stack | moderate | 0.374630 | 1141820 | 8631-29614 | 1.000000 |
| package1_fullwave | 1000 | snr_1 | full_coherent_compact_core | moderate | 3.919e-4 | 35304809 | 266855-915641 | 1.000000 |
| package1_fullwave | 1000 | snr_1 | coherent_visibility_stack | pessimistic | 0.374630 | 1141820 | 8631-29614 | 1.000000 |
| package1_fullwave | 1000 | snr_1 | full_coherent_compact_core | pessimistic | 3.919e-4 | 35304809 | 266855-915641 | 1.000000 |
| package1_fullwave | 1000 | snr_5 | incoherent_ps_average | none | not applied | 12210614214807 | 92295056795-316685750047 | 0.200000 |
| package1_fullwave | 1000 | snr_5 | coherent_visibility_stack | none | not applied | 3494369 | 26413-90628 | 0.200000 |
| package1_fullwave | 1000 | snr_5 | full_coherent_compact_core | none | not applied | 3494369 | 26413-90628 | 0.200000 |
| package1_fullwave | 1000 | snr_5 | coherent_visibility_stack | primary_beam | 1.000000 | 3494369 | 26413-90628 | 0.200000 |
| package1_fullwave | 1000 | snr_5 | full_coherent_compact_core | primary_beam | 0.019360 | 25113994 | 189827-651339 | 0.200000 |
| package1_fullwave | 1000 | snr_5 | coherent_visibility_stack | horizon | 1.000000 | 3494369 | 26413-90628 | 0.200000 |
| package1_fullwave | 1000 | snr_5 | full_coherent_compact_core | horizon | 0.004003 | 55229122 | 417455-1432383 | 0.200000 |
| package1_fullwave | 1000 | snr_5 | coherent_visibility_stack | moderate | 0.374630 | 5709098 | 43153-148068 | 0.200000 |
| package1_fullwave | 1000 | snr_5 | full_coherent_compact_core | moderate | 3.919e-4 | 176524044 | 1334274-4578202 | 0.200000 |
| package1_fullwave | 1000 | snr_5 | coherent_visibility_stack | pessimistic | 0.374630 | 5709098 | 43153-148068 | 0.200000 |
| package1_fullwave | 1000 | snr_5 | full_coherent_compact_core | pessimistic | 3.919e-4 | 176524044 | 1334274-4578202 | 0.200000 |
| package1_fullwave | 5000 | snr_1 | incoherent_ps_average | none | not applied | 19536982744 | 147672091-506697201 | 1.000000 |
| package1_fullwave | 5000 | snr_1 | coherent_visibility_stack | none | not applied | 139775 | 1057-3626 | 0.999998 |
| package1_fullwave | 5000 | snr_1 | full_coherent_compact_core | none | not applied | 139775 | 1057-3626 | 0.999998 |
| package1_fullwave | 5000 | snr_1 | coherent_visibility_stack | primary_beam | 1.000000 | 139775 | 1057-3626 | 0.999998 |
| package1_fullwave | 5000 | snr_1 | full_coherent_compact_core | primary_beam | 0.019360 | 1004560 | 7594-26054 | 1.000000 |
| package1_fullwave | 5000 | snr_1 | coherent_visibility_stack | horizon | 1.000000 | 139775 | 1057-3626 | 0.999998 |
| package1_fullwave | 5000 | snr_1 | full_coherent_compact_core | horizon | 0.004003 | 2209165 | 16699-57296 | 1.000000 |
| package1_fullwave | 5000 | snr_1 | coherent_visibility_stack | moderate | 0.374630 | 228364 | 1727-5923 | 1.000000 |
| package1_fullwave | 5000 | snr_1 | full_coherent_compact_core | moderate | 3.919e-4 | 7060962 | 53371-183129 | 1.000000 |
| package1_fullwave | 5000 | snr_1 | coherent_visibility_stack | pessimistic | 0.374630 | 228364 | 1727-5923 | 1.000000 |
| package1_fullwave | 5000 | snr_1 | full_coherent_compact_core | pessimistic | 3.919e-4 | 7060962 | 53371-183129 | 1.000000 |
| package1_fullwave | 5000 | snr_5 | incoherent_ps_average | none | not applied | 488424568593 | 3691802272-12667430002 | 0.200000 |
| package1_fullwave | 5000 | snr_5 | coherent_visibility_stack | none | not applied | 698874 | 5283-18126 | 0.200000 |
| package1_fullwave | 5000 | snr_5 | full_coherent_compact_core | none | not applied | 698874 | 5283-18126 | 0.200000 |
| package1_fullwave | 5000 | snr_5 | coherent_visibility_stack | primary_beam | 1.000000 | 698874 | 5283-18126 | 0.200000 |
| package1_fullwave | 5000 | snr_5 | full_coherent_compact_core | primary_beam | 0.019360 | 5022799 | 37966-130268 | 0.200000 |
| package1_fullwave | 5000 | snr_5 | coherent_visibility_stack | horizon | 1.000000 | 698874 | 5283-18126 | 0.200000 |
| package1_fullwave | 5000 | snr_5 | full_coherent_compact_core | horizon | 0.004003 | 11045825 | 83491-286477 | 0.200000 |
| package1_fullwave | 5000 | snr_5 | coherent_visibility_stack | moderate | 0.374630 | 1141820 | 8631-29614 | 0.200000 |
| package1_fullwave | 5000 | snr_5 | full_coherent_compact_core | moderate | 3.919e-4 | 35304809 | 266855-915641 | 0.200000 |
| package1_fullwave | 5000 | snr_5 | coherent_visibility_stack | pessimistic | 0.374630 | 1141820 | 8631-29614 | 0.200000 |
| package1_fullwave | 5000 | snr_5 | full_coherent_compact_core | pessimistic | 3.919e-4 | 35304809 | 266855-915641 | 0.200000 |
| package1_fullwave | 10000 | snr_1 | incoherent_ps_average | none | not applied | 4884245686 | 36918023-126674301 | 1.000000 |
| package1_fullwave | 10000 | snr_1 | coherent_visibility_stack | none | not applied | 69888 | 529-1813 | 0.999991 |
| package1_fullwave | 10000 | snr_1 | full_coherent_compact_core | none | not applied | 69888 | 529-1813 | 0.999991 |
| package1_fullwave | 10000 | snr_1 | coherent_visibility_stack | primary_beam | 1.000000 | 69888 | 529-1813 | 0.999991 |
| package1_fullwave | 10000 | snr_1 | full_coherent_compact_core | primary_beam | 0.019360 | 502280 | 3797-13027 | 1.000000 |
| package1_fullwave | 10000 | snr_1 | coherent_visibility_stack | horizon | 1.000000 | 69888 | 529-1813 | 0.999991 |
| package1_fullwave | 10000 | snr_1 | full_coherent_compact_core | horizon | 0.004003 | 1104583 | 8350-28648 | 0.999999 |
| package1_fullwave | 10000 | snr_1 | coherent_visibility_stack | moderate | 0.374630 | 114182 | 864-2962 | 1.000000 |
| package1_fullwave | 10000 | snr_1 | full_coherent_compact_core | moderate | 3.919e-4 | 3530481 | 26686-91565 | 1.000000 |
| package1_fullwave | 10000 | snr_1 | coherent_visibility_stack | pessimistic | 0.374630 | 114182 | 864-2962 | 1.000000 |
| package1_fullwave | 10000 | snr_1 | full_coherent_compact_core | pessimistic | 3.919e-4 | 3530481 | 26686-91565 | 1.000000 |
| package1_fullwave | 10000 | snr_5 | incoherent_ps_average | none | not applied | 122106142149 | 922950568-3166857501 | 0.200000 |
| package1_fullwave | 10000 | snr_5 | coherent_visibility_stack | none | not applied | 349437 | 2642-9063 | 0.200000 |
| package1_fullwave | 10000 | snr_5 | full_coherent_compact_core | none | not applied | 349437 | 2642-9063 | 0.200000 |
| package1_fullwave | 10000 | snr_5 | coherent_visibility_stack | primary_beam | 1.000000 | 349437 | 2642-9063 | 0.200000 |
| package1_fullwave | 10000 | snr_5 | full_coherent_compact_core | primary_beam | 0.019360 | 2511400 | 18983-65134 | 0.200000 |
| package1_fullwave | 10000 | snr_5 | coherent_visibility_stack | horizon | 1.000000 | 349437 | 2642-9063 | 0.200000 |
| package1_fullwave | 10000 | snr_5 | full_coherent_compact_core | horizon | 0.004003 | 5522913 | 41746-143239 | 0.200000 |
| package1_fullwave | 10000 | snr_5 | coherent_visibility_stack | moderate | 0.374630 | 570910 | 4316-14807 | 0.200000 |
| package1_fullwave | 10000 | snr_5 | full_coherent_compact_core | moderate | 3.919e-4 | 17652405 | 133428-457821 | 0.200000 |
| package1_fullwave | 10000 | snr_5 | coherent_visibility_stack | pessimistic | 0.374630 | 570910 | 4316-14807 | 0.200000 |
| package1_fullwave | 10000 | snr_5 | full_coherent_compact_core | pessimistic | 3.919e-4 | 17652405 | 133428-457821 | 0.200000 |
| dec008_e1 | 1000 | snr_1 | incoherent_ps_average | none | not applied | 3336949876127 | 25222644244-86544743434 | 1.000000 |
| dec008_e1 | 1000 | snr_1 | coherent_visibility_stack | none | not applied | 1826733 | 13808-47377 | 0.999999 |
| dec008_e1 | 1000 | snr_1 | full_coherent_compact_core | none | not applied | 1826733 | 13808-47377 | 0.999999 |
| dec008_e1 | 1000 | snr_1 | coherent_visibility_stack | primary_beam | 1.000000 | 1826733 | 13808-47377 | 0.999999 |
| dec008_e1 | 1000 | snr_1 | full_coherent_compact_core | primary_beam | 0.019360 | 13128705 | 99235-340497 | 1.000000 |
| dec008_e1 | 1000 | snr_1 | coherent_visibility_stack | horizon | 1.000000 | 1826733 | 13808-47377 | 0.999999 |
| dec008_e1 | 1000 | snr_1 | full_coherent_compact_core | horizon | 0.004003 | 28871824 | 218231-748799 | 1.000000 |
| dec008_e1 | 1000 | snr_1 | coherent_visibility_stack | moderate | 0.374630 | 2984514 | 22559-77405 | 1.000000 |
| dec008_e1 | 1000 | snr_1 | full_coherent_compact_core | moderate | 3.919e-4 | 92280503 | 697511-2393322 | 1.000000 |
| dec008_e1 | 1000 | snr_1 | coherent_visibility_stack | pessimistic | 0.374630 | 2984514 | 22559-77405 | 1.000000 |
| dec008_e1 | 1000 | snr_1 | full_coherent_compact_core | pessimistic | 3.919e-4 | 92280503 | 697511-2393322 | 1.000000 |
| dec008_e1 | 1000 | snr_5 | incoherent_ps_average | none | not applied | 83423746903157 | 630566106096-2163618585841 | 0.200000 |
| dec008_e1 | 1000 | snr_5 | coherent_visibility_stack | none | not applied | 9133661 | 69038-236885 | 0.200000 |
| dec008_e1 | 1000 | snr_5 | full_coherent_compact_core | none | not applied | 9133661 | 69038-236885 | 0.200000 |
| dec008_e1 | 1000 | snr_5 | coherent_visibility_stack | primary_beam | 1.000000 | 9133661 | 69038-236885 | 0.200000 |
| dec008_e1 | 1000 | snr_5 | full_coherent_compact_core | primary_beam | 0.019360 | 65643522 | 496173-1702484 | 0.200000 |
| dec008_e1 | 1000 | snr_5 | coherent_visibility_stack | horizon | 1.000000 | 9133661 | 69038-236885 | 0.200000 |
| dec008_e1 | 1000 | snr_5 | full_coherent_compact_core | horizon | 0.004003 | 144359120 | 1091152-3743995 | 0.200000 |
| dec008_e1 | 1000 | snr_5 | coherent_visibility_stack | moderate | 0.374630 | 14922567 | 112794-387022 | 0.200000 |
| dec008_e1 | 1000 | snr_5 | full_coherent_compact_core | moderate | 3.919e-4 | 461402515 | 3487554-11966606 | 0.200000 |
| dec008_e1 | 1000 | snr_5 | coherent_visibility_stack | pessimistic | 0.374630 | 14922567 | 112794-387022 | 0.200000 |
| dec008_e1 | 1000 | snr_5 | full_coherent_compact_core | pessimistic | 3.919e-4 | 461402515 | 3487554-11966606 | 0.200000 |
| dec008_e1 | 5000 | snr_1 | incoherent_ps_average | none | not applied | 133477995046 | 1008905770-3461789738 | 1.000000 |
| dec008_e1 | 5000 | snr_1 | coherent_visibility_stack | none | not applied | 365347 | 2762-9476 | 0.999998 |
| dec008_e1 | 5000 | snr_1 | full_coherent_compact_core | none | not applied | 365347 | 2762-9476 | 0.999998 |
| dec008_e1 | 5000 | snr_1 | coherent_visibility_stack | primary_beam | 1.000000 | 365347 | 2762-9476 | 0.999998 |
| dec008_e1 | 5000 | snr_1 | full_coherent_compact_core | primary_beam | 0.019360 | 2625741 | 19847-68100 | 1.000000 |
| dec008_e1 | 5000 | snr_1 | coherent_visibility_stack | horizon | 1.000000 | 365347 | 2762-9476 | 0.999998 |
| dec008_e1 | 5000 | snr_1 | full_coherent_compact_core | horizon | 0.004003 | 5774365 | 43647-149760 | 1.000000 |
| dec008_e1 | 5000 | snr_1 | coherent_visibility_stack | moderate | 0.374630 | 596903 | 4512-15481 | 0.999999 |
| dec008_e1 | 5000 | snr_1 | full_coherent_compact_core | moderate | 3.919e-4 | 18456101 | 139503-478665 | 1.000000 |
| dec008_e1 | 5000 | snr_1 | coherent_visibility_stack | pessimistic | 0.374630 | 596903 | 4512-15481 | 0.999999 |
| dec008_e1 | 5000 | snr_1 | full_coherent_compact_core | pessimistic | 3.919e-4 | 18456101 | 139503-478665 | 1.000000 |
| dec008_e1 | 5000 | snr_5 | incoherent_ps_average | none | not applied | 3336949876127 | 25222644244-86544743434 | 0.200000 |
| dec008_e1 | 5000 | snr_5 | coherent_visibility_stack | none | not applied | 1826733 | 13808-47377 | 0.200000 |
| dec008_e1 | 5000 | snr_5 | full_coherent_compact_core | none | not applied | 1826733 | 13808-47377 | 0.200000 |
| dec008_e1 | 5000 | snr_5 | coherent_visibility_stack | primary_beam | 1.000000 | 1826733 | 13808-47377 | 0.200000 |
| dec008_e1 | 5000 | snr_5 | full_coherent_compact_core | primary_beam | 0.019360 | 13128705 | 99235-340497 | 0.200000 |
| dec008_e1 | 5000 | snr_5 | coherent_visibility_stack | horizon | 1.000000 | 1826733 | 13808-47377 | 0.200000 |
| dec008_e1 | 5000 | snr_5 | full_coherent_compact_core | horizon | 0.004003 | 28871824 | 218231-748799 | 0.200000 |
| dec008_e1 | 5000 | snr_5 | coherent_visibility_stack | moderate | 0.374630 | 2984514 | 22559-77405 | 0.200000 |
| dec008_e1 | 5000 | snr_5 | full_coherent_compact_core | moderate | 3.919e-4 | 92280503 | 697511-2393322 | 0.200000 |
| dec008_e1 | 5000 | snr_5 | coherent_visibility_stack | pessimistic | 0.374630 | 2984514 | 22559-77405 | 0.200000 |
| dec008_e1 | 5000 | snr_5 | full_coherent_compact_core | pessimistic | 3.919e-4 | 92280503 | 697511-2393322 | 0.200000 |
| dec008_e1 | 10000 | snr_1 | incoherent_ps_average | none | not applied | 33369498762 | 252226443-865447435 | 1.000000 |
| dec008_e1 | 10000 | snr_1 | coherent_visibility_stack | none | not applied | 182674 | 1381-4738 | 0.999996 |
| dec008_e1 | 10000 | snr_1 | full_coherent_compact_core | none | not applied | 182674 | 1381-4738 | 0.999996 |
| dec008_e1 | 10000 | snr_1 | coherent_visibility_stack | primary_beam | 1.000000 | 182674 | 1381-4738 | 0.999996 |
| dec008_e1 | 10000 | snr_1 | full_coherent_compact_core | primary_beam | 0.019360 | 1312871 | 9924-34050 | 1.000000 |
| dec008_e1 | 10000 | snr_1 | coherent_visibility_stack | horizon | 1.000000 | 182674 | 1381-4738 | 0.999996 |
| dec008_e1 | 10000 | snr_1 | full_coherent_compact_core | horizon | 0.004003 | 2887183 | 21824-74880 | 1.000000 |
| dec008_e1 | 10000 | snr_1 | coherent_visibility_stack | moderate | 0.374630 | 298452 | 2256-7741 | 0.999998 |
| dec008_e1 | 10000 | snr_1 | full_coherent_compact_core | moderate | 3.919e-4 | 9228051 | 69752-239333 | 1.000000 |
| dec008_e1 | 10000 | snr_1 | coherent_visibility_stack | pessimistic | 0.374630 | 298452 | 2256-7741 | 0.999998 |
| dec008_e1 | 10000 | snr_1 | full_coherent_compact_core | pessimistic | 3.919e-4 | 9228051 | 69752-239333 | 1.000000 |
| dec008_e1 | 10000 | snr_5 | incoherent_ps_average | none | not applied | 834237469032 | 6305661061-21636185859 | 0.200000 |
| dec008_e1 | 10000 | snr_5 | coherent_visibility_stack | none | not applied | 913367 | 6904-23689 | 0.200000 |
| dec008_e1 | 10000 | snr_5 | full_coherent_compact_core | none | not applied | 913367 | 6904-23689 | 0.200000 |
| dec008_e1 | 10000 | snr_5 | coherent_visibility_stack | primary_beam | 1.000000 | 913367 | 6904-23689 | 0.200000 |
| dec008_e1 | 10000 | snr_5 | full_coherent_compact_core | primary_beam | 0.019360 | 6564353 | 49618-170249 | 0.200000 |
| dec008_e1 | 10000 | snr_5 | coherent_visibility_stack | horizon | 1.000000 | 913367 | 6904-23689 | 0.200000 |
| dec008_e1 | 10000 | snr_5 | full_coherent_compact_core | horizon | 0.004003 | 14435912 | 109116-374400 | 0.200000 |
| dec008_e1 | 10000 | snr_5 | coherent_visibility_stack | moderate | 0.374630 | 1492257 | 11280-38703 | 0.200000 |
| dec008_e1 | 10000 | snr_5 | full_coherent_compact_core | moderate | 3.919e-4 | 46140252 | 348756-1196661 | 0.200000 |
| dec008_e1 | 10000 | snr_5 | coherent_visibility_stack | pessimistic | 0.374630 | 1492257 | 11280-38703 | 0.200000 |
| dec008_e1 | 10000 | snr_5 | full_coherent_compact_core | pessimistic | 3.919e-4 | 46140252 | 348756-1196661 | 0.200000 |

## Chromatic leakage

The budget metric is leaked foreground power in the |k| = 0.1 Mpc^-1 shell divided by D2s. SNR = 1 means that ratio is at most 1. SNR = 5 means the ratio is at most 0.2, the same numerical targets as the intercluster noise thresholds (planning estimate of the comparison). Allowable sigma_u is the log-log interpolation used by `sim.placement_tolerance`. The no-avoidance proxy L at the same sigma_u is the placement leakage, reported for comparison. This chromatic tolerance replaces that proxy as the realistic leakage tolerance. Both are calculated. Neither is adopted into DEC-009.

| Frequency (MHz) | sigma_u (m) | Horizon shell | Buffer shell | Horizon integral | Proxy L | Integral fraction |
| --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | 1.000e-10 | 4.709e-5 | 2.635e-5 | 8.182e-5 | 1.827e-5 | 0.902628 |
| 5.000000 | 1.000e-9 | 5.249e-3 | 2.940e-3 | 9.066e-3 | 1.786e-3 | 0.908399 |
| 5.000000 | 3.000e-9 | 5.193e-2 | 2.936e-2 | 8.733e-2 | 1.709e-2 | 0.908123 |
| 5.000000 | 1.000e-8 | 4.878e-1 | 2.720e-1 | 8.914e-1 | 1.920e-1 | 0.894355 |
| 5.000000 | 3.000e-8 | 3.451e0 | 1.851e0 | 6.551e0 | 1.561e0 | 0.888099 |
| 5.000000 | 1.000e-7 | 4.665e1 | 2.626e1 | 8.281e1 | 1.863e1 | 0.900096 |
| 5.000000 | 3.000e-7 | 4.825e2 | 2.673e2 | 8.552e2 | 1.565e2 | 0.904493 |
| 5.000000 | 1.000e-6 | 5.461e3 | 3.097e3 | 9.419e3 | 1.795e3 | 0.905219 |
| 5.000000 | 3.000e-6 | 4.828e4 | 2.692e4 | 8.684e4 | 1.616e4 | 0.899265 |
| 5.000000 | 1.000e-5 | 4.514e5 | 2.536e5 | 8.117e5 | 1.706e5 | 0.897060 |
| 17.000000 | 1.000e-10 | 6.344e-8 | 1.591e-8 | 2.228e-7 | 5.541e-7 | 0.627565 |
| 17.000000 | 1.000e-9 | 6.240e-6 | 1.584e-6 | 2.260e-5 | 5.930e-5 | 0.627819 |
| 17.000000 | 3.000e-9 | 5.854e-5 | 1.474e-5 | 2.054e-4 | 5.370e-4 | 0.627071 |
| 17.000000 | 1.000e-8 | 6.997e-4 | 1.696e-4 | 2.417e-3 | 6.301e-3 | 0.625366 |
| 17.000000 | 3.000e-8 | 5.418e-3 | 1.336e-3 | 1.939e-2 | 5.288e-2 | 0.622825 |
| 17.000000 | 1.000e-7 | 6.867e-2 | 1.750e-2 | 2.466e-1 | 6.367e-1 | 0.642452 |
| 17.000000 | 3.000e-7 | 6.268e-1 | 1.587e-1 | 2.137e0 | 5.245e0 | 0.635497 |
| 17.000000 | 1.000e-6 | 6.863e0 | 1.728e0 | 2.366e1 | 6.257e1 | 0.638726 |
| 17.000000 | 3.000e-6 | 5.049e1 | 1.288e1 | 1.723e2 | 4.520e2 | 0.635113 |
| 17.000000 | 1.000e-5 | 7.460e2 | 1.896e2 | 2.500e3 | 5.948e3 | 0.648804 |
| 27.315495 | 1.000e-10 | 4.393e-9 | 1.145e-9 | 2.125e-8 | 8.572e-8 | 0.432996 |
| 27.315495 | 1.000e-9 | 3.548e-7 | 8.504e-8 | 1.790e-6 | 8.971e-6 | 0.431097 |
| 27.315495 | 3.000e-9 | 3.793e-6 | 9.315e-7 | 1.937e-5 | 7.185e-5 | 0.433505 |
| 27.315495 | 1.000e-8 | 3.980e-5 | 9.513e-6 | 2.272e-4 | 9.613e-4 | 0.422296 |
| 27.315495 | 3.000e-8 | 2.774e-4 | 6.064e-5 | 1.603e-3 | 7.536e-3 | 0.422727 |
| 27.315495 | 1.000e-7 | 4.021e-3 | 9.652e-4 | 2.056e-2 | 9.731e-2 | 0.434471 |
| 27.315495 | 3.000e-7 | 4.987e-2 | 1.256e-2 | 2.303e-1 | 8.717e-1 | 0.449139 |
| 27.315495 | 1.000e-6 | 3.694e-1 | 9.021e-2 | 1.981e0 | 9.272e0 | 0.428250 |
| 27.315495 | 3.000e-6 | 3.942e0 | 9.446e-1 | 2.015e1 | 8.372e1 | 0.434595 |
| 27.315495 | 1.000e-5 | 4.039e1 | 9.465e0 | 2.056e2 | 9.823e2 | 0.437336 |
| 50.000000 | 1.000e-10 | 2.486e-8 | 6.579e-9 | 5.252e-8 | 3.753e-8 | 0.716328 |
| 50.000000 | 1.000e-9 | 2.618e-6 | 7.002e-7 | 5.514e-6 | 4.400e-6 | 0.723559 |
| 50.000000 | 3.000e-9 | 2.317e-5 | 6.091e-6 | 5.049e-5 | 3.688e-5 | 0.709720 |
| 50.000000 | 1.000e-8 | 2.662e-4 | 6.985e-5 | 5.833e-4 | 4.171e-4 | 0.708188 |
| 50.000000 | 3.000e-8 | 2.029e-3 | 5.064e-4 | 4.524e-3 | 3.633e-3 | 0.696597 |
| 50.000000 | 1.000e-7 | 2.397e-2 | 6.479e-3 | 5.213e-2 | 4.175e-2 | 0.711141 |
| 50.000000 | 3.000e-7 | 2.217e-1 | 5.717e-2 | 5.004e-1 | 3.463e-1 | 0.700679 |
| 50.000000 | 1.000e-6 | 2.213e0 | 5.869e-1 | 4.854e0 | 3.974e0 | 0.707003 |
| 50.000000 | 3.000e-6 | 2.867e1 | 7.665e0 | 5.988e1 | 4.147e1 | 0.718242 |
| 50.000000 | 1.000e-5 | 2.464e2 | 6.354e1 | 5.339e2 | 4.006e2 | 0.704949 |

| Frequency (MHz) | Budget | Target | Status | Allowable sigma_u |
| --- | --- | --- | --- | --- |
| 5.000000 | chromatic_horizon_snr1 | 1.000000 | inside | 1.496e-8 m |
| 5.000000 | chromatic_horizon_snr5 | 0.200000 | inside | 6.193e-9 m |
| 5.000000 | chromatic_buffer_snr1 | 1.000000 | inside | 2.108e-8 m |
| 5.000000 | chromatic_buffer_snr5 | 0.200000 | inside | 8.468e-9 m |
| 17.000000 | chromatic_horizon_snr1 | 1.000000 | inside | 3.795e-7 m |
| 17.000000 | chromatic_horizon_snr5 | 0.200000 | inside | 1.701e-7 m |
| 17.000000 | chromatic_buffer_snr1 | 1.000000 | inside | 7.589e-7 m |
| 17.000000 | chromatic_buffer_snr5 | 0.200000 | inside | 3.371e-7 m |
| 27.315495 | chromatic_horizon_snr1 | 1.000000 | inside | 1.587e-6 m |
| 27.315495 | chromatic_horizon_snr5 | 0.200000 | inside | 6.915e-7 m |
| 27.315495 | chromatic_buffer_snr1 | 1.000000 | inside | 3.091e-6 m |
| 27.315495 | chromatic_buffer_snr5 | 0.200000 | inside | 1.451e-6 m |
| 50.000000 | chromatic_horizon_snr1 | 1.000000 | inside | 6.599e-7 m |
| 50.000000 | chromatic_horizon_snr5 | 0.200000 | inside | 2.851e-7 m |
| 50.000000 | chromatic_buffer_snr1 | 1.000000 | inside | 1.256e-6 m |
| 50.000000 | chromatic_buffer_snr5 | 0.200000 | inside | 5.732e-7 m |

## Residual diagnostics

The budget sky remains the four point sources in `sim.beamformer_cal`. Two controls use the same gains, the same position draws, and the same per-channel redundant solve. The single-source control is one off-zenith point at direction cosines l = 0.3 and m = 0.2, flux 1. The lattice control has 29 equal-flux sources. l and m each run over -0.6, -0.4, -0.2, 0, 0.2, 0.4, and 0.6, and a source is kept when l^2 + m^2 <= 0.36. Every flux is 1. The list is fixed. It does not use a random draw. The gain draw and the position draw sit outside the channel loop. The true gain vector applied on the first channel is the vector applied on the last channel.

A fixed baseline error adds the phase 2 pi nu b·delta / c. On one tone that phase is linear in frequency. After the tilt and the mean phase are projected out, the residual stays at delays inside the horizon. Its high-delay power is the Blackman-Harris sidelobe floor. Several tones make log|V| and arg(V) inside a nominal redundant group differ from baseline to baseline. Those differences already carry combination delays of the source tones. The per-channel log-gain solution inherits that spectrum. A continuous phase reference, unwrapped along frequency and aligned once from channel 0, leaves the projected residual unchanged at the roundoff recorded below. The normal matrix is factored once. Its pivot path does not change with channel. The fast part of the four-source residual is therefore the multi-source calibration residual.

Barry et al. 2016 (arXiv:1603.00607) show that per-frequency calibration with an incomplete sky model contaminates power-spectrum modes that would otherwise stay clear of the foregrounds. Ewall-Wice et al. 2017 (arXiv:1610.02689) show that visibility errors which follow the wedge put frequency structure into per-frequency gain solutions. Both papers analyze sky-based calibration. This calculation is redundant calibration with non-redundant true positions. The shared result is that a per-frequency gain solution carries spectral structure from the visibilities, and the product of that structure with the foreground leaks outside the horizon wedge.

The delay cuts use the core diagonal b_max = 99.126182 m. tau_horizon = b_max / c = 3.306e-7 s (calculated). tau_sep = b_max |Δs|_max / c, with |Δs|_max the largest source separation in the plane of direction cosines. tau_sum = tau_horizon + tau_sep. High-bin power is the Blackman-Harris delay power in bins |k| >= 4 of the mean-subtracted degeneracy-projected complex gain, summed over antennas and the 16 realizations. The rows are at 27.315495 MHz and sigma_u = 1.000e-6 m. The sigma^2 index is the horizon-shell ratio at 1e-6 m divided by the ratio at 1e-8 m, then divided by 1.000e4. An index of 1 is exact sigma_u^2 scaling (calculated). N = 11, 21, and 41 are horizon-shell ratios at the same frequency and sigma_u with 4 realizations. The budget transform stays at 21 channels.

| Sky | Sources | max separation | Gain span | Unwrap delta | High-bin fraction | Beyond sep | Beyond horizon | Beyond sum | sigma^2 index | N=11 | N=21 | N=41 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| one | 1 | 0 | 0 | 1.285e-13 | 8.379e-6 | 1.000e0 | 8.379e-6 | 8.379e-6 | 0.937055 | 2.570e-4 | 1.097e-4 | 6.662e-5 |
| four | 4 | 0.696419 | 0 | 2.776e-14 | 7.983e-2 | 1.548e-1 | 7.983e-2 | 3.105e-2 | 0.928317 | 4.460e-1 | 4.600e-1 | 3.872e-1 |
| many | 29 | 1.200000 | 0 | 5.074e-14 | 5.193e-2 | 4.579e-2 | 5.193e-2 | 2.324e-2 | 0.936161 | 2.552e2 | 3.444e2 | 3.125e2 |

For the single source, max |Δs| = 0, so τ_sep = 0 and τ_sum = τ_horizon. The fraction beyond τ_sep is the chromatic fraction. The fraction beyond τ_horizon is 8.379e-6 (calculated), next to the high-bin fraction 8.379e-6. The phase second difference is 1.046e-14 rad (calculated). The four-source phase second difference is 4.200e-8 rad (calculated), and 3.105e-2 of its gain-delay power sits beyond τ_sum (τ_sep = 2.303e-7 s, τ_sum = 5.609e-7 s). The lattice phase second difference is 1.974e-14 rad. Its horizon-shell ratio at this point is 3.236e2 (calculated), against 3.694e-1 for four sources and 1.117e-4 for one source. The lattice includes spectral nulls of a discrete equal-flux grid. A smooth Galactic spectrum is a different sky. The lattice does not set the allowance.

Control allowances use the same log-log targets as the budget. The budget column is the four-source allowance already tabulated above.

| Frequency (MHz) | Sky | Budget | Status | Allowable sigma_u |
| --- | --- | --- | --- | --- |
| 5.000000 | one | horizon SNR=1 | inside | 9.765e-6 m |
| 5.000000 | one | horizon SNR=5 | inside | 4.265e-6 m |
| 5.000000 | one | buffer SNR=1 | above | above 1.000e-5 m |
| 5.000000 | one | buffer SNR=5 | above | above 1.000e-5 m |
| 5.000000 | four | horizon SNR=1 | inside | 1.496e-8 m |
| 5.000000 | four | horizon SNR=5 | inside | 6.193e-9 m |
| 5.000000 | four | buffer SNR=1 | inside | 2.108e-8 m |
| 5.000000 | four | buffer SNR=5 | inside | 8.468e-9 m |
| 5.000000 | many | horizon SNR=1 | inside | 1.306e-9 m |
| 5.000000 | many | horizon SNR=5 | inside | 6.068e-10 m |
| 5.000000 | many | buffer SNR=1 | inside | 1.679e-9 m |
| 5.000000 | many | buffer SNR=5 | inside | 7.783e-10 m |
| 17.000000 | one | horizon SNR=1 | above | above 1.000e-5 m |
| 17.000000 | one | horizon SNR=5 | above | above 1.000e-5 m |
| 17.000000 | one | buffer SNR=1 | above | above 1.000e-5 m |
| 17.000000 | one | buffer SNR=5 | above | above 1.000e-5 m |
| 17.000000 | four | horizon SNR=1 | inside | 3.795e-7 m |
| 17.000000 | four | horizon SNR=5 | inside | 1.701e-7 m |
| 17.000000 | four | buffer SNR=1 | inside | 7.589e-7 m |
| 17.000000 | four | buffer SNR=5 | inside | 3.371e-7 m |
| 17.000000 | many | horizon SNR=1 | inside | 9.350e-9 m |
| 17.000000 | many | horizon SNR=5 | inside | 4.299e-9 m |
| 17.000000 | many | buffer SNR=1 | inside | 1.366e-8 m |
| 17.000000 | many | buffer SNR=5 | inside | 6.057e-9 m |
| 27.315495 | one | horizon SNR=1 | above | above 1.000e-5 m |
| 27.315495 | one | horizon SNR=5 | above | above 1.000e-5 m |
| 27.315495 | one | buffer SNR=1 | above | above 1.000e-5 m |
| 27.315495 | one | buffer SNR=5 | above | above 1.000e-5 m |
| 27.315495 | four | horizon SNR=1 | inside | 1.587e-6 m |
| 27.315495 | four | horizon SNR=5 | inside | 6.915e-7 m |
| 27.315495 | four | buffer SNR=1 | inside | 3.091e-6 m |
| 27.315495 | four | buffer SNR=5 | inside | 1.451e-6 m |
| 27.315495 | many | horizon SNR=1 | inside | 5.843e-8 m |
| 27.315495 | many | horizon SNR=5 | inside | 2.588e-8 m |
| 27.315495 | many | buffer SNR=1 | inside | 8.001e-8 m |
| 27.315495 | many | buffer SNR=5 | inside | 3.606e-8 m |
| 50.000000 | one | horizon SNR=1 | above | above 1.000e-5 m |
| 50.000000 | one | horizon SNR=5 | above | above 1.000e-5 m |
| 50.000000 | one | buffer SNR=1 | above | above 1.000e-5 m |
| 50.000000 | one | buffer SNR=5 | above | above 1.000e-5 m |
| 50.000000 | four | horizon SNR=1 | inside | 6.599e-7 m |
| 50.000000 | four | horizon SNR=5 | inside | 2.851e-7 m |
| 50.000000 | four | buffer SNR=1 | inside | 1.256e-6 m |
| 50.000000 | four | buffer SNR=5 | inside | 5.732e-7 m |
| 50.000000 | many | horizon SNR=1 | inside | 7.468e-8 m |
| 50.000000 | many | horizon SNR=5 | inside | 3.389e-8 m |
| 50.000000 | many | buffer SNR=1 | inside | 1.216e-7 m |
| 50.000000 | many | buffer SNR=5 | inside | 5.478e-8 m |

At 50 MHz the four-source horizon SNR = 1 allowance is the revised tolerance used for the comparison below. It sits below the 1.636429 m sensitivity tolerance, the 0.576400 m re-placement criterion, the DEC-009 0.05-0.20 m band, the DEX 0.30 m location figure, and the HERA 0.004 m low level. The gap ratio is each reference length divided by that allowance. Required survey accuracy is sigma_survey <= the allowable sigma_u. The allowance is calculated. It is not adopted into DEC-009.

## Comparison

Achieved survey accuracies for rover localization or visibility-based position solving: not found in the sources reviewed. The required survey accuracy is sigma_survey <= the allowable sigma_u of the chromatic budget.

At 5.000000 MHz the horizon SNR = 1 allowance is 1.496e-8 m (calculated). The no-avoidance proxy L = 1 allowance in `sim.placement_tolerance` is 2.355e-8 m (calculated). The proxy allowance divided by the chromatic allowance is 1.573717 (calculated). The sensitivity tolerance is 24.223489 m, a factor 1.619e9 above the chromatic allowance (calculated length over calculated sigma_u). The re-placement criterion is 0.576400 m, a factor 3.852e7 above the chromatic allowance (calculated length over calculated sigma_u). The DEC-009 low edge is 0.050000 m, a factor 3.341e6 above the chromatic allowance (planning estimate length over calculated sigma_u). The DEC-009 high edge is 0.200000 m, a factor 1.336e7 above the chromatic allowance (planning estimate length over calculated sigma_u). The HERA low level is 0.004000 m, a factor 2.673e5 above the chromatic allowance (published length over calculated sigma_u). The HERA high case is 0.100000 m, a factor 6.682e6 above the chromatic allowance (published length over calculated sigma_u). The DEX location figure is 0.300000 m, a factor 2.005e7 above the chromatic allowance (published length over calculated sigma_u). The horizon-plus-buffer SNR = 1 allowance is 2.108e-8 m (calculated).

At 17.000000 MHz the horizon SNR = 1 allowance is 3.795e-7 m (calculated). The no-avoidance proxy L = 1 allowance in `sim.placement_tolerance` is 1.465e-7 m (calculated). The proxy allowance divided by the chromatic allowance is 0.386061 (calculated). The sensitivity tolerance is 5.204855 m, a factor 1.372e7 above the chromatic allowance (calculated length over calculated sigma_u). The re-placement criterion is 0.576400 m, a factor 1.519e6 above the chromatic allowance (calculated length over calculated sigma_u). The DEC-009 low edge is 0.050000 m, a factor 1.318e5 above the chromatic allowance (planning estimate length over calculated sigma_u). The DEC-009 high edge is 0.200000 m, a factor 5.270e5 above the chromatic allowance (planning estimate length over calculated sigma_u). The HERA low level is 0.004000 m, a factor 1.054e4 above the chromatic allowance (published length over calculated sigma_u). The HERA high case is 0.100000 m, a factor 2.635e5 above the chromatic allowance (published length over calculated sigma_u). The DEX location figure is 0.300000 m, a factor 7.906e5 above the chromatic allowance (published length over calculated sigma_u). The horizon-plus-buffer SNR = 1 allowance is 7.589e-7 m (calculated).

At 27.315495 MHz the horizon SNR = 1 allowance is 1.587e-6 m (calculated). The no-avoidance proxy L = 1 allowance in `sim.placement_tolerance` is 3.459e-7 m (calculated). The proxy allowance divided by the chromatic allowance is 0.217908 (calculated). The sensitivity tolerance is 2.891363 m, a factor 1.821e6 above the chromatic allowance (calculated length over calculated sigma_u). The re-placement criterion is 0.576400 m, a factor 3.631e5 above the chromatic allowance (calculated length over calculated sigma_u). The DEC-009 low edge is 0.050000 m, a factor 3.150e4 above the chromatic allowance (planning estimate length over calculated sigma_u). The DEC-009 high edge is 0.200000 m, a factor 1.260e5 above the chromatic allowance (planning estimate length over calculated sigma_u). The HERA low level is 0.004000 m, a factor 2.520e3 above the chromatic allowance (published length over calculated sigma_u). The HERA high case is 0.100000 m, a factor 6.300e4 above the chromatic allowance (published length over calculated sigma_u). The DEX location figure is 0.300000 m, a factor 1.890e5 above the chromatic allowance (published length over calculated sigma_u). The horizon-plus-buffer SNR = 1 allowance is 3.091e-6 m (calculated).

At 50.000000 MHz the horizon SNR = 1 allowance is 6.599e-7 m (calculated). The no-avoidance proxy L = 1 allowance in `sim.placement_tolerance` is 5.526e-7 m (calculated). The proxy allowance divided by the chromatic allowance is 0.837366 (calculated). The sensitivity tolerance is 1.636429 m, a factor 2.480e6 above the chromatic allowance (calculated length over calculated sigma_u). The re-placement criterion is 0.576400 m, a factor 8.734e5 above the chromatic allowance (calculated length over calculated sigma_u). The DEC-009 low edge is 0.050000 m, a factor 7.577e4 above the chromatic allowance (planning estimate length over calculated sigma_u). The DEC-009 high edge is 0.200000 m, a factor 3.031e5 above the chromatic allowance (planning estimate length over calculated sigma_u). The HERA low level is 0.004000 m, a factor 6.061e3 above the chromatic allowance (published length over calculated sigma_u). The HERA high case is 0.100000 m, a factor 1.515e5 above the chromatic allowance (published length over calculated sigma_u). The DEX location figure is 0.300000 m, a factor 4.546e5 above the chromatic allowance (published length over calculated sigma_u). The horizon-plus-buffer SNR = 1 allowance is 1.256e-6 m (calculated).

Orosz et al. 2019 Table 1 give HERA position levels of 0.004 m, 0.02 m, and 0.1 m (published, arXiv:1809.09728). Brinkerink et al. 2025 give DEX location <= 0.30 m and planarity <= 0.19 m (published, arXiv:2504.03418). The DEC-009 planning tolerance is 0.05-0.20 m. Where the chromatic allowance sits below these levels, the ratio above is the gap.

## Placement classes

Classes match `sim.placement_tolerance`. The unknown-offset threshold now states the chromatic leakage tolerance and the survey accuracy it requires. The class remains survey-and-model.

| Mode | Class | Threshold |
| --- | --- | --- |
| unknown core horizontal offset | survey-and-model | Sensitivity budget SNR loss <= 10 percent (planning estimate, sigma from sim.placement_tolerance): 5.000000 MHz 24.223489 m; 17.000000 MHz 5.204855 m; 27.315495 MHz 2.891363 m; 50.000000 MHz 1.636429 m. Realistic chromatic leakage replaces the no-avoidance proxy. Horizon-window leaked power over D2s <= 1 (calculated): 5.000000 MHz 1.496e-8 m; 17.000000 MHz 3.795e-7 m; 27.315495 MHz 1.587e-6 m; 50.000000 MHz 6.599e-7 m. Horizon-window leaked power over D2s <= 0.2 (calculated): 5.000000 MHz 6.193e-9 m; 17.000000 MHz 1.701e-7 m; 27.315495 MHz 6.915e-7 m; 50.000000 MHz 2.851e-7 m. Horizon plus the published 0.1 h Mpc^-1 buffer, leaked power over D2s <= 1 (calculated): 5.000000 MHz 2.108e-8 m; 17.000000 MHz 7.589e-7 m; 27.315495 MHz 3.091e-6 m; 50.000000 MHz 1.256e-6 m. The same buffer at <= 0.2 (calculated): 5.000000 MHz 8.468e-9 m; 17.000000 MHz 3.371e-7 m; 27.315495 MHz 1.451e-6 m; 50.000000 MHz 5.732e-7 m. Required survey accuracy is sigma_survey <= the allowable sigma_u. The allowance uses the four point sources in sim.beamformer_cal. A single source at direction cosines l = 0.3, m = 0.2 and a deterministic direction-cosine lattice are controls. They do not set this allowance. DEC-009 reference band 0.05-0.20 m (planning estimate). |
| known core horizontal offset | survey-and-model | Model the surveyed position. Re-place (must correct) when the spacing rule or the beam rule fails. mean minimum nearest neighbour stays at or above 15.300000 m (0.90 of 17 m, planning estimate); the mean minimum first drops below that at the 1.000000 m grid point, between 0.500000 m and 1.000000 m; a linear interpolation in sigma crosses 15.300000 m at 0.576400 m (calculated). core natural FWHM changes by at most 10 percent and the peak sidelobe rises by at most 1 dB (planning estimates) through the 2.00 m PSF grid (calculated). Calibration residual after the visibility correction is numerical (calculated). |
| height and planarity | survey-and-model | Zenith height phase is a per-antenna phase and is absorbed by the gain phase. Off-zenith height phase is modeled once the height is surveyed. Re-level (must correct) when a planarity survey exceeds the published DEX 0.19 m figure. ISAEV slope-implied neighbour height 0.186309 m is under 0.19 m; MARE_MOSCOVIENSE slope-implied neighbour height 0.104679 m is under 0.19 m; TSIOLKOVSKY slope-implied neighbour height 0.135894 m is under 0.19 m (calculated from the 500 m mean slope; that baseline does not resolve 17 m). |
| dipole orientation | tolerate / must correct | Tolerate while sin(alpha) <= 0.05 (planning estimate). Must correct (re-align) above that cross-polar fraction. A scalar co-polar factor cos(alpha) is antenna-based and is absorbed by the redundant amplitude solution. |
| halo radial | survey-and-model | A known radial offset is removed by using the surveyed halo coordinate in the tie-in. An unknown radial offset leaves a core-halo phase. Compare the ring-radius error with the published DEX 0.30 m location figure. Re-place when that location figure is the requirement being applied and the radial error exceeds it. |
| halo azimuthal | survey-and-model | Same known-versus-unknown split as the radial error for the tie-in phase. The 500 m ring radius changes only at second order in an azimuthal offset (calculated). |

## Checks

All 22 checks passed.

| Check | Status | Detail |
| --- | --- | --- |
| slope_identity | pass | delay-mapping slope matches Dc H0 E(z) sin(theta) / (c (1+z)) |
| zero_buffer_formula | pass | zero-buffer retention equals 1 - slope/sqrt(1+slope^2) |
| retention_monotone | pass | full-shell retention is non-increasing in the buffer |
| z51_distance | pass | z = 51 uses the pathfinder comoving distance and perpendicular baseline |
| compact_tile_n1 | pass | N_c = 1 tiling reproduces the 6 by 4 core diagonal |
| d2n_pathfinder | pass | placeholder one-cluster D2n matches evaluate_reference P32 |
| nowedge_locks | pass | no-wedge coherent counts match the intercluster locks |
| visibility_factor | pass | visibility thresholds match the no-wedge count when f_sampled = 1 and rise when f_sampled < 1 |
| pessimistic_buffer_only | pass | pessimistic thresholds use the moderate buffer and add no redundant-only factor |
| compact_integer | pass | each compact threshold meets the limit and the predecessor does not |
| group_census | pass | 276 grouped baselines and 38 groups |
| solver_agreement | pass | max abs gain difference amp 3.102e-15 phase 1.704e-14 |
| sky_inline | pass | inline sky differs from sky_visibility by 0.000e+00 |
| parseval | pass | windowed DFT power differs from the mean square by 1.355e-20 |
| chromatic_monotone | pass | horizon-shell and buffer-shell ratios are non-decreasing in sigma_u |
| fwhm_range | pass | free-space element FWHM lies in (0, 180] deg |
| buffer_conversion | pass | 0.1 h Mpc^-1 converts with h = H0/100 into Mpc^-1 |
| retention_bounds | pass | retention fractions lie in [0, 1] |
| diagnostic_smooth_control | pass | one high-bin 8.379e-06, four high-bin 7.983e-02, unwrap 1.285e-13 2.776e-14 5.074e-14 |
| diagnostic_sigma_square | pass | horizon-shell ratio from 1e-8 m to 1e-6 m over 10000 is one 0.937, four 0.928, many 0.936 |
| diagnostic_convergence | pass | N=41 over N=21 at 4 realizations is one N21 1.097e-04 N41 6.662e-05, four N21 4.600e-01 N41 3.872e-01, many N21 3.444e+02 N41 3.125e+02 |
| diagnostic_control_order | pass | horizon SNR=1 allowances order one, four, lattice; 5.000000 inside 9.765e-6 m; inside 1.496e-8 m; inside 1.306e-9 m; 17.000000 above above 1.000e-5 m; inside 3.795e-7 m; inside 9.350e-9 m; 27.315495 above above 1.000e-5 m; inside 1.587e-6 m; inside 5.843e-8 m; 50.000000 above above 1.000e-5 m; inside 6.599e-7 m; inside 7.468e-8 m |

Regenerate the tables with `python3 -m sim.foreground_wedge`.

## Limitations

The element pattern in the calibration solve is isotropic. The primary-beam wedge uses a free-space FWHM of the E1 dipole and is a planning estimate. A horizon-pointing dipole sees the horizon, so the horizon line is the geometric bound used for the leakage budget.

The P32+halo sampled fraction fills the gap between the core and the ring. That filled interval is a planning estimate and does not enter D2n. Halo baselines stay out of the noise formula.

The compact core is a square-ish tiling of 24 N_c elements at 17 m. Real separated clusters would add long baselines at other k. That layout is not modeled.

The noise scaling 1/sqrt(f) is a planning estimate of this study. It treats the discarded modes as an independent subset of the modes the no-wedge formula counted. f is evaluated only at z = 51 and k = 0.1 Mpc^-1.

The pessimistic model of Pober et al. 2014 also restricts coherent combination to instantaneously redundant baselines. This study does not multiply the noise by a redundant-only factor. The core redundancy census is 274 of 276 baselines.

The delay spectrum identifies binned mK^2 with power at that delay. The shell half-width is 0.050000 Mpc^-1 (planning estimate). The 10 MHz band, and the clipped 5 MHz bands at the edges, set the delay resolution. A constant gain is removed before the transform so a flat residual does not count as leakage. The budget sky is the four point sources of the beamformer study, scaled to T_sky. A single source at l = 0.3, m = 0.2 and a deterministic direction-cosine lattice are controls. The lattice keeps l and m on a 0.2 grid from -0.6 to 0.6 with l^2 + m^2 <= 0.36 and unit flux. Per-channel redundant calibration on several tones leaves a residual whose delay spectrum follows log|V| and arg(V). A continuous cross-channel phase reference does not remove it. The four-source solve is unchanged. Sixteen realizations are the DEC-009 count (planning estimate). The sweep is noiseless.

Rover localization accuracy and visibility-based position accuracy: not found in the sources reviewed. The chromatic allowance is a calculated planning estimate. It does not edit DEC-009.

## References

- Datta, Bowman, and Carilli 2010, arXiv:1005.4071. https://arxiv.org/abs/1005.4071
- Morales, Hazelton, Sullivan, and Beardsley 2012, arXiv:1202.3830. https://arxiv.org/abs/1202.3830
- Parsons, Pober, Aguirre, Carilli, Jacobs, and Moore 2012, arXiv:1204.4749. https://arxiv.org/abs/1204.4749
- Thyagarajan et al. 2013, ApJ, 776, 6.
- Thyagarajan et al. 2015, ApJ, 804, 14. https://doi.org/10.1088/0004-637X/804/1/14
- Pober et al. 2014, arXiv:1310.7031. https://arxiv.org/abs/1310.7031
- Barry, Hazelton, Sullivan, Morales, and Pober 2016, arXiv:1603.00607. https://arxiv.org/abs/1603.00607
- Ewall-Wice et al. 2017, arXiv:1610.02689. https://arxiv.org/abs/1610.02689
- Liu, Tegmark, Morrison, Lutomirski, and Zaldarriaga 2010, arXiv:1001.5268. https://arxiv.org/abs/1001.5268
- Dillon et al. 2020, arXiv:2003.08399. https://arxiv.org/abs/2003.08399
- Orosz, Dillon, Ewall-Wice, Parsons, and Thyagarajan 2019, arXiv:1809.09728. https://arxiv.org/abs/1809.09728
- Polidan et al. 2024, FarView, arXiv:2404.03840. https://arxiv.org/abs/2404.03840
- Brinkerink et al. 2025, DEX, arXiv:2504.03418. https://arxiv.org/abs/2504.03418
- Mondal and Barkana 2023, arXiv:2305.08593. https://arxiv.org/abs/2305.08593
- Koopmans et al. 2015 is the noise formula already implemented in `sim.pathfinder_ref`.
- Repo method notes: `docs/pathfinder-reference-v1.md`, `docs/beamformer-cal-v1.md`, `docs/intercluster-scaling-v1.md`, `docs/placement-tolerance-v1.md`.
