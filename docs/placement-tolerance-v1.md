# Placement tolerance of the P32 array (v1)

This note is the placement-tolerance budget for one P32 cluster. It informs DEC-009 (issue #11) and DEC-010 (issue #13). It changes no decision. It closes no issue. DEC-005, DEC-006, DEC-007, DEC-008, DEC-009, and DEC-010 stay as adopted. Issue #11 and issue #13 remain open ([PixnBits/lunar-21cm-array#11](https://github.com/PixnBits/lunar-21cm-array/issues/11), [PixnBits/lunar-21cm-array#13](https://github.com/PixnBits/lunar-21cm-array/issues/13)). Package 6 in the Phase-1 program still has no adopted pass/fail statistic. The thresholds below are planning estimates of this study unless a row says published or calculated.

Regenerate the result tables with `python3 -m sim.placement_tolerance`. That command writes `results/placement_tolerance_v1.csv` and `results/placement_tolerance_v1.md`. This narrative is `render_document()` in `sim/placement_tolerance.py` and embeds that result text.

## Method

The core is the 6 by 4 grid at 17 m. The halo is eight elements on a 500 m ring. Both are the P32 layout from `sim.pathfinder_ref` (planning estimates, DEC-005). Frequencies are 5 MHz, 17 MHz, the z = 51 line `observed_frequency_hz(51)`, and 50 MHz. The unknown-offset solver, the sky, the degeneracy projection, and the natural beam definition are imported from `sim.beamformer_cal`. Constants are not re-typed. The redundant-calibration degeneracy structure follows Liu et al. 2010 (arXiv:1001.5268) and Dillon et al. 2020 (arXiv:2003.08399), as already used in that module.

Four position cases are separated. Unknown: the solver sees the nominal groups while the sky is evaluated on the true baselines. Known and used: the measured visibility is multiplied by y(b_nominal) / y(b_true) and the same solver runs. Known and ignored: the positions are recorded and then withheld from the solver, which returns the unknown residual. Mixed: the surveyed baseline replaces the true baseline in the denominator, so the residual is what the survey missed.

The power-spectrum maps are first-order. SNR loss is 1 - Gamma^2 with Gamma the coherent baseline retention of the residual gains. Leakage L multiplies (T_sky / T_sig)^2 by epsilon_rms^2. T_sky is the pathfinder sky temperature. T_sig is sqrt(D2s). No foreground filter is applied. Allowable sigma values use log-log interpolation on the computed curve.

Terrain heights use the SLDEM2015 slope and roughness already reduced in `data/candidate_sites_v1.csv`. The reduction method is `docs/site-candidates-v1.md`. The DEC-003 order is `results/ranking_adopted.csv`.

## Results

Calculated quantities use `sim.placement_tolerance`. Primary inputs are `sim/beamformer_cal.py`, `sim/pathfinder_ref.py`, `sim/emissions_budget.py`, `sim/intercluster_scaling.py`, `data/candidate_sites_v1.csv`, and `results/ranking_adopted.csv`. No quantity in this file is a measurement of a placed antenna. This study changes no decision. It closes no issue. DEC-005 through DEC-010 stay as adopted. Issue #11 and issue #13 remain open.

## Definitions

An unknown offset is the Section 7 model. Each core coordinate is an independent Gaussian of standard deviation sigma_u. The seed is 20261229. The calibration mean uses 16 realizations (planning estimate, the DEC-009 count). True visibilities use the perturbed positions. Grouping and the design matrix use the nominal grid. The main sweep is noiseless.

A known offset is removed before that solve. With several sky sources a baseline error is not one phase factor, so the correction is V_corr = V_meas * y(b_nominal) / y(b_true), where y is sky_visibility. Gains cancel in the ratio. A denominator or a model amplitude below 1.000e-8 refuses the correction and is counted. The refused count in this run is zero (calculated). Imaging with surveyed positions uses the true geometry. The visibility ratio is the redundant-calibration form of that statement.

Positions that are known but ignored by the solver are the unknown case. A nominal group splits when two member baselines differ by more than 1.000e-6 m, the numerical key tolerance in `sim.pathfinder_ref`. The core has 38 nominal groups, of which 36 have more than one member (calculated).

The first-order sensitivity factor uses the residual complex gains after the same degeneracy projection as recovery_rms. r_i = g_hat_i / g_i in that subspace. m_ij = r_i conj(r_j). Gamma is the absolute value of the mean of m_ij over the 276 core baselines. The within-group retention is the mean over the 38 groups of the absolute value of the mean of m_ij inside the group. The incoherent retention is the mean of |m_ij|^2. The power-spectrum signal is taken to scale as Gamma^2, so SNR_eff/SNR = Gamma^2 and the SNR loss is 1 - Gamma^2. The reported loss is the mean of that quantity over realizations. The sensitivity budget is an SNR loss of 10 percent or less (planning estimate). k = 0.1 Mpc^-1 is the pathfinder mode. This factor multiplies the signal. It does not recompute the Koopmans noise formula.

The first-order leakage model takes epsilon_rms as the RMS, over the 24 core elements, of |r_i - 1|. The reported epsilon_rms is the mean of that RMS over realizations. The leaked foreground amplitude fraction is epsilon_rms. The leaked power fraction is epsilon_rms^2. T_sig = sqrt(D2s) = 0.663325 mK, from D2s = 0.44 mK^2 (calculated, published; Mondal and Barkana 2023, arXiv:2305.08593). T_sky is system_temperature_k(nu), converted from K to mK. L = (T_sky / T_sig)^2 * epsilon_rms^2. L is leaked power over signal power. The SNR = 1 threshold in `sim.intercluster_scaling` is D2n/D2s = 1. The SNR = 5 threshold is D2n/D2s = 0.2. L <= 1 means the leaked power is at most the signal, which equals the noise at the SNR = 1 threshold. L <= 0.2 means the leaked power is at most the noise at the SNR = 5 threshold. Foreground avoidance and subtraction are omitted. A published Dark Ages foreground-to-signal leakage requirement was not found in the sources reviewed. The leakage column is a proxy. It is not a placement specification.

## Unknown-offset calibration

Phase RMS at 50 MHz is 0.702684 deg at 0.05 m, 2.009451 deg at 0.20 m, and 8.552867 deg at 1.00 m (calculated). Those three values match `position_rows` in `sim.beamformer_cal` at six decimal places. The phase scale is 2 pi sigma sqrt(2) / lambda (calculated).

| Frequency (MHz) | sigma_u (m) | Amp RMS (dB) | Phase RMS (deg) | Phase scale (deg) | Non-redundancy (deg) | Groups split | True keys |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | 0 | 2.700e-15 | 1.872e-14 | 0 | 0 | 0 | 38 |
| 5.000000 | 0.005000 | 5.724e-4 | 0.002977 | 0.042456 | 0.006984 | 36 | 276 |
| 5.000000 | 0.010000 | 0.001185 | 0.006205 | 0.084912 | 0.014203 | 36 | 276 |
| 5.000000 | 0.020000 | 0.002324 | 0.012201 | 0.169823 | 0.029054 | 36 | 276 |
| 5.000000 | 0.050000 | 0.005836 | 0.031945 | 0.424558 | 0.072935 | 36 | 276 |
| 5.000000 | 0.100000 | 0.012560 | 0.065151 | 0.849116 | 0.149516 | 36 | 276 |
| 5.000000 | 0.200000 | 0.023853 | 0.124870 | 1.698231 | 0.296716 | 36 | 276 |
| 5.000000 | 0.500000 | 0.058849 | 0.317893 | 4.245578 | 0.761571 | 36 | 276 |
| 5.000000 | 1.000000 | 0.119104 | 0.700148 | 8.491156 | 1.626563 | 36 | 276 |
| 17.000000 | 0 | 3.354e-15 | 2.547e-14 | 0 | 0 | 0 | 38 |
| 17.000000 | 0.005000 | 0.001937 | 0.015419 | 0.144350 | 0.067139 | 36 | 276 |
| 17.000000 | 0.010000 | 0.003312 | 0.027397 | 0.288699 | 0.117025 | 36 | 276 |
| 17.000000 | 0.020000 | 0.007196 | 0.057588 | 0.577399 | 0.252365 | 36 | 276 |
| 17.000000 | 0.050000 | 0.017180 | 0.143383 | 1.443496 | 0.629604 | 36 | 276 |
| 17.000000 | 0.100000 | 0.034815 | 0.303564 | 2.886993 | 1.279444 | 36 | 276 |
| 17.000000 | 0.200000 | 0.068577 | 0.577941 | 5.773986 | 2.627164 | 36 | 276 |
| 17.000000 | 0.500000 | 0.176201 | 1.461520 | 14.434965 | 7.190837 | 36 | 276 |
| 17.000000 | 1.000000 | 0.283802 | 3.498080 | 28.869929 | 13.658676 | 36 | 276 |
| 27.315495 | 0 | 1.561e-15 | 2.605e-14 | 0 | 0 | 0 | 38 |
| 27.315495 | 0.005000 | 0.001845 | 0.021478 | 0.231940 | 0.070976 | 36 | 276 |
| 27.315495 | 0.010000 | 0.003753 | 0.046061 | 0.463880 | 0.156857 | 36 | 276 |
| 27.315495 | 0.020000 | 0.007065 | 0.086208 | 0.927760 | 0.295271 | 36 | 276 |
| 27.315495 | 0.050000 | 0.018123 | 0.233184 | 2.319401 | 0.785660 | 36 | 276 |
| 27.315495 | 0.100000 | 0.038887 | 0.414061 | 4.638802 | 1.475818 | 36 | 276 |
| 27.315495 | 0.200000 | 0.074067 | 0.861187 | 9.277605 | 2.962690 | 36 | 276 |
| 27.315495 | 0.500000 | 0.205493 | 2.287787 | 23.194012 | 7.567136 | 36 | 276 |
| 27.315495 | 1.000000 | 0.382682 | 4.250227 | 46.388024 | 14.177911 | 36 | 276 |
| 50.000000 | 0 | 4.249e-15 | 3.488e-14 | 0 | 0 | 0 | 38 |
| 50.000000 | 0.005000 | 0.005075 | 0.074351 | 0.424558 | 0.272938 | 36 | 276 |
| 50.000000 | 0.010000 | 0.009670 | 0.137759 | 0.849116 | 0.512889 | 36 | 276 |
| 50.000000 | 0.020000 | 0.017678 | 0.240292 | 1.698231 | 0.913725 | 36 | 276 |
| 50.000000 | 0.050000 | 0.049366 | 0.702684 | 4.245578 | 2.593125 | 36 | 276 |
| 50.000000 | 0.100000 | 0.096443 | 1.311767 | 8.491156 | 4.805124 | 36 | 276 |
| 50.000000 | 0.200000 | 0.184893 | 2.009451 | 16.982311 | 7.887394 | 36 | 276 |
| 50.000000 | 0.500000 | 0.472985 | 4.930416 | 42.455778 | 16.154287 | 36 | 276 |
| 50.000000 | 1.000000 | 0.733071 | 8.552867 | 84.911556 | 28.864984 | 36 | 276 |

At every sigma_u above zero in this grid, all 36 multi-member groups split and the 276 baselines have 276 distinct true keys (calculated). The key tolerance is 1e-6 m, so any deployment-scale offset splits the exact groups. The calibration error that matters is the phase RMS, not the split count. With the positions in the model, the split does not set the residual.

## Known offset

The corrected residual below uses the first 4 realizations of the same position and gain draws (planning estimate for the shorter count). It is numerical beside the unknown residual.

| Frequency (MHz) | sigma (m) | Corrected phase (deg) | Unknown phase (deg) | Corrected amp (dB) | Refused corrections |
| --- | --- | --- | --- | --- | --- |
| 5.000000 | 0.050000 | 1.967e-14 | 0.031945 | 2.133e-15 | 0 |
| 5.000000 | 0.200000 | 1.931e-14 | 0.124870 | 2.085e-15 | 0 |
| 5.000000 | 1.000000 | 2.164e-14 | 0.700148 | 1.398e-15 | 0 |
| 17.000000 | 0.050000 | 2.303e-14 | 0.143383 | 3.735e-15 | 0 |
| 17.000000 | 0.200000 | 2.157e-14 | 0.577941 | 3.905e-15 | 0 |
| 17.000000 | 1.000000 | 2.271e-14 | 3.498080 | 3.348e-15 | 0 |
| 27.315495 | 0.050000 | 2.436e-14 | 0.233184 | 9.471e-16 | 0 |
| 27.315495 | 0.200000 | 2.521e-14 | 0.861187 | 1.374e-15 | 0 |
| 27.315495 | 1.000000 | 2.739e-14 | 4.250227 | 1.218e-15 | 0 |
| 50.000000 | 0.050000 | 3.170e-14 | 0.702684 | 4.655e-15 | 0 |
| 50.000000 | 0.200000 | 3.256e-14 | 2.009451 | 4.022e-15 | 0 |
| 50.000000 | 1.000000 | 3.025e-14 | 8.552867 | 4.316e-15 | 0 |

Known positions that the solver ignores reproduce the unknown column. Redundancy loss matters for calibration when the solver ignores the positions.

## Mixed known offset and survey residual

The surveyed coordinate is the nominal grid plus the known offset. The true coordinate adds an independent unknown residual of standard deviation sigma_u. The correction uses y(b_nominal) / y(b_surveyed). The multi-source rows use 4 realizations at 17 MHz and 50 MHz (planning estimate). A one-source control uses the first entry of SKY_SOURCES.

| Sky | Frequency (MHz) | sigma_known (m) | sigma_u (m) | Phase RMS (deg) | Amp RMS (dB) |
| --- | --- | --- | --- | --- | --- |
| multi | 17.000000 | 0.200000 | 0 | 2.043e-14 | 3.252e-15 |
| multi | 17.000000 | 0.200000 | 0.050000 | 0.147159 | 0.017870 |
| multi | 17.000000 | 0.200000 | 1.000000 | 4.046758 | 0.348532 |
| multi | 17.000000 | 1.000000 | 0 | 2.462e-14 | 2.850e-15 |
| multi | 17.000000 | 1.000000 | 0.050000 | 0.136878 | 0.019630 |
| multi | 17.000000 | 1.000000 | 1.000000 | 3.936166 | 0.387117 |
| multi | 50.000000 | 0.200000 | 0 | 3.331e-14 | 4.005e-15 |
| multi | 50.000000 | 0.200000 | 0.050000 | 0.644325 | 0.054993 |
| multi | 50.000000 | 0.200000 | 1.000000 | 7.501266 | 0.699022 |
| multi | 50.000000 | 1.000000 | 0 | 3.102e-14 | 4.224e-15 |
| multi | 50.000000 | 1.000000 | 0.050000 | 0.430693 | 0.066976 |
| multi | 50.000000 | 1.000000 | 1.000000 | 7.276367 | 0.739202 |
| single | 50.000000 | 0.200000 | 0 | 2.303e-14 | 7.982e-16 |
| single | 50.000000 | 0.200000 | 0.050000 | 0.570671 | 8.999e-16 |
| single | 50.000000 | 0.200000 | 1.000000 | 8.798199 | 7.589e-16 |
| single | 50.000000 | 1.000000 | 0 | 2.401e-14 | 7.429e-16 |
| single | 50.000000 | 1.000000 | 0.050000 | 0.570671 | 7.990e-16 |
| single | 50.000000 | 1.000000 | 1.000000 | 8.798199 | 7.852e-16 |

At sigma_u = 0 the corrected phase is numerical for every known offset in the table (calculated). The one-source residual is the same at both known offsets for a fixed sigma_u (calculated): a single phase factor depends only on the unknown baseline. The four-source sky does not factor that way. Its corrected phase tracks sigma_u and also moves with the known offset (calculated).

## Power-spectrum map

| Frequency (MHz) | sigma_u (m) | Gamma | Group Gamma | Mean \|m\|^2 | SNR loss | epsilon_rms | L |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | 0 | 1.000000 | 1.000000 | 1.000000 | 0 | 4.685e-16 | 1.247e-12 |
| 5.000000 | 0.005000 | 1.000000 | 0.999999 | 1.000000 | -2.589e-9 | 8.418e-5 | 4.026e10 |
| 5.000000 | 0.010000 | 1.000000 | 1.000005 | 1.000000 | -1.169e-8 | 1.749e-4 | 1.738e11 |
| 5.000000 | 0.020000 | 1.000000 | 1.000009 | 1.000000 | -4.400e-8 | 3.435e-4 | 6.705e11 |
| 5.000000 | 0.050000 | 1.000000 | 0.999951 | 1.000002 | -2.459e-7 | 8.768e-4 | 4.368e12 |
| 5.000000 | 0.100000 | 1.000001 | 0.999975 | 1.000008 | -1.374e-6 | 0.001853 | 1.951e13 |
| 5.000000 | 0.200000 | 1.000002 | 1.000006 | 1.000030 | -4.663e-6 | 0.003527 | 7.069e13 |
| 5.000000 | 0.500000 | 1.000012 | 1.000239 | 1.000181 | -2.341e-5 | 0.008808 | 4.408e14 |
| 5.000000 | 1.000000 | 1.000022 | 1.000453 | 1.000742 | -4.447e-5 | 0.018459 | 1.936e15 |
| 17.000000 | 0 | 1.000000 | 1.000000 | 1.000000 | 0 | 6.005e-16 | 4.509e-15 |
| 17.000000 | 0.005000 | 1.000000 | 0.999998 | 1.000000 | 5.603e-8 | 3.517e-4 | 1.547e9 |
| 17.000000 | 0.010000 | 1.000000 | 0.999994 | 1.000001 | 2.063e-7 | 6.136e-4 | 4.709e9 |
| 17.000000 | 0.020000 | 1.000000 | 1.000074 | 1.000003 | 8.208e-7 | 0.001310 | 2.147e10 |
| 17.000000 | 0.050000 | 0.999997 | 1.000096 | 1.000015 | 5.694e-6 | 0.003202 | 1.282e11 |
| 17.000000 | 0.100000 | 0.999986 | 1.000103 | 1.000064 | 2.767e-5 | 0.006670 | 5.563e11 |
| 17.000000 | 0.200000 | 0.999950 | 1.000150 | 1.000245 | 1.000e-4 | 0.012852 | 2.066e12 |
| 17.000000 | 0.500000 | 0.999701 | 1.000287 | 1.001649 | 5.986e-4 | 0.032902 | 1.354e13 |
| 17.000000 | 1.000000 | 0.996885 | 1.000471 | 1.004350 | 0.006215 | 0.069916 | 6.113e13 |
| 27.315495 | 0 | 1.000000 | 1.000000 | 1.000000 | 0 | 4.971e-16 | 2.885e-16 |
| 27.315495 | 0.005000 | 1.000000 | 0.999993 | 1.000000 | 2.126e-7 | 4.325e-4 | 2.184e8 |
| 27.315495 | 0.010000 | 0.999999 | 1.000011 | 1.000001 | 1.033e-6 | 9.143e-4 | 9.760e8 |
| 27.315495 | 0.020000 | 0.999998 | 1.000021 | 1.000003 | 3.577e-6 | 0.001717 | 3.443e9 |
| 27.315495 | 0.050000 | 0.999987 | 1.000104 | 1.000017 | 2.660e-5 | 0.004586 | 2.456e10 |
| 27.315495 | 0.100000 | 0.999963 | 0.999989 | 1.000078 | 7.489e-5 | 0.008540 | 8.515e10 |
| 27.315495 | 0.200000 | 0.999830 | 0.999683 | 1.000287 | 3.403e-4 | 0.017349 | 3.514e11 |
| 27.315495 | 0.500000 | 0.998843 | 0.998691 | 1.002210 | 0.002313 | 0.046658 | 2.542e12 |
| 27.315495 | 1.000000 | 0.995828 | 0.994741 | 1.007540 | 0.008320 | 0.086441 | 8.724e12 |
| 50.000000 | 0 | 1.000000 | 1.000000 | 1.000000 | 0 | 7.979e-16 | 3.617e-17 |
| 50.000000 | 0.005000 | 0.999999 | 0.999994 | 1.000001 | 2.896e-6 | 0.001429 | 1.160e8 |
| 50.000000 | 0.010000 | 0.999995 | 0.999970 | 1.000005 | 1.006e-5 | 0.002658 | 4.014e8 |
| 50.000000 | 0.020000 | 0.999985 | 0.999916 | 1.000016 | 3.038e-5 | 0.004682 | 1.245e9 |
| 50.000000 | 0.050000 | 0.999868 | 0.999955 | 1.000134 | 2.640e-4 | 0.013582 | 1.048e10 |
| 50.000000 | 0.100000 | 0.999547 | 0.999270 | 1.000488 | 9.058e-4 | 0.025568 | 3.714e10 |
| 50.000000 | 0.200000 | 0.999095 | 0.998641 | 1.001764 | 0.001808 | 0.041310 | 9.696e10 |
| 50.000000 | 0.500000 | 0.994861 | 0.993208 | 1.011836 | 0.010236 | 0.102447 | 5.963e11 |
| 50.000000 | 1.000000 | 0.983587 | 0.989224 | 1.028339 | 0.032515 | 0.171702 | 1.675e12 |

Labels on this table: Gamma, the SNR loss, epsilon_rms, and L are first-order and calculated. sigma_u is a planning estimate. The epsilon that produces L = 1 is T_sig / T_sky. At 5.000000 MHz it is 4.195e-10, 17.000000 MHz it is 8.942e-9, 27.315495 MHz it is 2.927e-8, 50.000000 MHz it is 1.327e-7 (calculated). A pure phase error of that size is approximately that many radians. The small-angle translation is a reading aid. The tabulated epsilon_rms already includes amplitude and phase. At 5 MHz through 1.00 m, Gamma sits slightly above 1 and the SNR loss is slightly negative (calculated). The projected log-amplitude residuals have mean zero, and exp(eta) is convex, so the coherent amplitude factor sits above 1 while the phase errors are still a fraction of a degree. That bias is below 1e-4 on the tabulated grid. It is not a sensitivity gain. The 10 percent budget is the later crossing, where phase washout drives Gamma below 1.

Sky temperatures, from system_temperature_k, are 5.000000 MHz sky temperature 1.581e6 K; 17.000000 MHz sky temperature 74177.588729 K; 27.315495 MHz sky temperature 22665.866090 K; 50.000000 MHz sky temperature 5000.000000 K (calculated). The model is 5000 K (nu/50 MHz)^-2.5 (planning estimate, published; Polidan et al. 2024 eq. 2, arXiv:2404.03840).

## Allowable unknown sigma

Each allowable sigma is a log-log interpolation between computed points. The SNR-loss search extends past 1.00 m by doubling, at most 5 times, when the main sweep stays under 10 percent. Those extension points use 8 realizations (planning estimate). The leakage search places extra points below 0.005 m around the sigma implied by a linear epsilon, then interpolates. A result outside the computed points is reported as below 0.005 m or above the last computed sigma.

| Frequency (MHz) | Budget | Target | Status | Allowable sigma_u |
| --- | --- | --- | --- | --- |
| 5.000000 | snr_loss_10 | 0.100000 | inside | 24.223489 m (0.404004 wavelengths, calculated) |
| 5.000000 | leakage_snr1 | 1.000000 | inside | 2.355e-8 m (3.928e-10 wavelengths, calculated) |
| 5.000000 | leakage_snr5 | 0.200000 | inside | 1.069e-8 m (1.782e-10 wavelengths, calculated) |
| 17.000000 | snr_loss_10 | 0.100000 | inside | 5.204855 m (0.295146 wavelengths, calculated) |
| 17.000000 | leakage_snr1 | 1.000000 | inside | 1.465e-7 m (8.306e-9 wavelengths, calculated) |
| 17.000000 | leakage_snr5 | 0.200000 | inside | 5.622e-8 m (3.188e-9 wavelengths, calculated) |
| 27.315495 | snr_loss_10 | 0.100000 | inside | 2.891363 m (0.263446 wavelengths, calculated) |
| 27.315495 | leakage_snr1 | 1.000000 | inside | 3.459e-7 m (3.152e-8 wavelengths, calculated) |
| 27.315495 | leakage_snr5 | 0.200000 | inside | 1.525e-7 m (1.389e-8 wavelengths, calculated) |
| 50.000000 | snr_loss_10 | 0.100000 | inside | 1.636429 m (0.272927 wavelengths, calculated) |
| 50.000000 | leakage_snr1 | 1.000000 | inside | 5.526e-7 m (9.216e-8 wavelengths, calculated) |
| 50.000000 | leakage_snr5 | 0.200000 | inside | 2.234e-7 m (3.726e-8 wavelengths, calculated) |

The required survey accuracy is this allowable sigma_u. The unknown residual is the survey error. On the sensitivity budget the allowable residual at 50 MHz is 1.636429 m (0.272927 wavelengths, calculated). At 5 MHz it is 24.223489 m (0.404004 wavelengths, calculated). The leakage proxy at 50 MHz for L = 1 is 5.526e-7 m (9.216e-8 wavelengths, calculated). The sensitivity figures are the operative calibration budget (planning estimate of the 10 percent loss; sigma calculated). The leakage figures are the first-order proxy and are not a placement specification. Rover odometry and visual-localization accuracy: not found in the sources reviewed. In-situ self-calibration accuracy of antenna positions from visibilities: not found in the sources reviewed. Orosz et al. 2019 Table 1 gives HERA position levels of 0.004 m, 0.02 m, and 0.1 m (published levels, arXiv:1809.09728; not a survey accuracy achieved here). The published DEX location figure is <= 0.30 m, and the published planarity figure is <= 0.19 m (Brinkerink et al. 2025, arXiv:2504.03418). The DEC-009 planning tolerance is 0.05 m to 0.20 m. Those three statements are requirements or input levels. They are not measured placement accuracies. At 50 MHz the allowable sensitivity residual is wider than the published DEX 0.30 m location figure and wider than the DEC-009 band. The leakage-proxy residual is far smaller than both. Polidan et al. 2024 state that array geometry must be known to a high degree (published, arXiv:2404.03840). They do not give a metre tolerance in the sources used here.

## Re-placement of a known offset

A surveyed offset can be modeled. Re-placement is for a geometry change the model does not undo. The spacing rule uses 0.90 of the 17 m core spacing, which is 15.300000 m (planning estimate). The statistic is the mean, over 16 geometry realizations, of the minimum length among the 38 nominal nearest-neighbour edges. An emissions limit on reduced spacing: not found in the sources reviewed. DEC-007 uses 17 m as a fixed core-spacing distance. The near-field boundary lambda / (2 pi) is reported as context from `sim.emissions_budget` and is not a placement limit.

| sigma (m) | Mean of min NN (m) | Worst min NN (m) | Mean edge (m) | Below 0.90 spacing |
| --- | --- | --- | --- | --- |
| 0 | 17.000000 | 17.000000 | 17.000000 | no |
| 0.005000 | 16.984090 | 16.979785 | 17.000177 | no |
| 0.010000 | 16.971766 | 16.962895 | 16.999839 | no |
| 0.020000 | 16.941985 | 16.911057 | 17.000573 | no |
| 0.050000 | 16.865678 | 16.827157 | 17.000892 | no |
| 0.100000 | 16.704185 | 16.582024 | 17.001093 | no |
| 0.200000 | 16.422476 | 16.177779 | 16.998098 | no |
| 0.500000 | 15.503325 | 15.132540 | 17.040281 | no |
| 1.000000 | 14.172673 | 11.854141 | 17.062661 | yes |

| Frequency (MHz) | Near-field boundary (m) |
| --- | --- |
| 5.000000 | 9.542690 |
| 17.000000 | 2.806674 |
| 27.315495 | 1.746754 |
| 50.000000 | 0.954269 |

The beam rule is a core natural-weight beam. FWHM uses the half-power definition in `sim.beamformer_cal`. On the nominal grid it calls `_half_power`. On an offset grid the two sides are measured separately because the symmetry check in `_half_power` is for the regular grid. The sidelobe is the maximum of |PSF| outside three half-widths of the main lobe, from an element-sum grid with step lambda / (4 b_max) and a local polish, including the grating seeds. That element sum is the natural-weight definition in `natural_psf`. FWHM uses 4 realizations and the sidelobe uses 2 (planning estimates). Re-place when the mean FWHM changes by more than 10 percent or the mean peak sidelobe rises by more than 1 dB (planning estimates).

| Frequency (MHz) | sigma (m) | FWHM l (deg) | FWHM m (deg) | l ratio | m ratio | Sidelobe (dB) | Sidelobe change (dB) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 27.315495 | 0 | 5.377072 | 8.197475 | 1.000000 | 1.000000 | 0 | 0 |
| 50.000000 | 0 | 2.936791 | 4.475681 | 1.000000 | 1.000000 | 0 | 0 |
| 27.315495 | 0.050000 | 5.377048 | 8.197930 | 0.999995 | 1.000055 | -0.001952 | -0.001952 |
| 50.000000 | 0.050000 | 2.936778 | 4.475929 | 0.999995 | 1.000055 | -0.001952 | -0.001952 |
| 27.315495 | 0.200000 | 5.379767 | 8.199867 | 1.000501 | 1.000292 | -0.038225 | -0.038225 |
| 50.000000 | 0.200000 | 2.938262 | 4.476985 | 1.000501 | 1.000291 | -0.038225 | -0.038225 |
| 27.315495 | 0.500000 | 5.375105 | 8.193190 | 0.999634 | 0.999477 | -0.204529 | -0.204529 |
| 50.000000 | 0.500000 | 2.935718 | 4.473344 | 0.999634 | 0.999478 | -0.204529 | -0.204529 |
| 27.315495 | 1.000000 | 5.398452 | 8.231705 | 1.003976 | 1.004176 | -0.902469 | -0.902469 |
| 50.000000 | 1.000000 | 2.948462 | 4.494344 | 1.003974 | 1.004170 | -0.902469 | -0.902469 |
| 27.315495 | 2.000000 | 5.389543 | 8.101627 | 1.002319 | 0.988308 | -5.298536 | -5.298536 |
| 50.000000 | 2.000000 | 2.943599 | 4.423409 | 1.002318 | 0.988321 | -5.298536 | -5.298536 |

The nominal peak outside the main lobe is the core grating lobe. It is 0 dB once that lobe is inside the visible hemisphere (calculated). At the grating coordinate the wavelength cancels, so a fixed physical offset moves that lobe by the same factor at both PSF frequencies (calculated). The lobe falls as the offset grows. The re-placement rule trips when the lobe rises by more than 1 dB. A fall does not trip it. The FWHM ratio is nearly the same at the two frequencies because both beams scale with wavelength (calculated).

Re-place a known offset when the mean minimum nearest neighbour is below 15.300000 m, or when either core FWHM ratio leaves the 10 percent band, or when the grating lobe rises by more than 1 dB (planning estimates for the three thresholds). The mean minimum crosses 15.300000 m between 0.500000 m and 1.000000 m. Linear interpolation in sigma places that crossing at 0.576400 m (calculated).

The DEC-009 reference band remains 0.05 m to 0.20 m (planning estimate). This study does not replace that band. Inside the band, a known offset is surveyed and modeled. Re-placement follows the spacing rule and the beam rule above. Through the 2.00 m PSF grid the FWHM change stays inside 10 percent and the grating lobe falls, so the beam rule does not call for re-placement (calculated).

## Height and planarity

Neighbour height is 17 m * tan(mean slope). The slope baseline is 500 m and the roughness window is 1000 m (planning estimates; `sim.extract_sites`, method in `docs/site-candidates-v1.md`). Neither window resolves 17 m. The adopted slopes are the `candidate_sites_v1.csv` values joined to `ranking_adopted.csv`. The 5 km and 10 km rows in `footprint_check_v1.csv` are a radius check, not the adopted slope. The off-zenith example is 30 degrees (planning estimate). Phase is 2 pi delta_z cos(theta_z) / lambda. At zenith, cos(theta_z) = 1 and the phase is a direction-independent antenna phase, absorbed by the gain phase. The difference between zenith and the example angle is not absorbed by one gain phase.

| Site | Rank | Slope (deg) | Roughness (m) | Neighbour height (m) | 5 km slope (deg) | 10 km slope (deg) |
| --- | --- | --- | --- | --- | --- | --- |
| ISAEV | 1 | 0.627900 | 1.652700 | 0.186309 | 0.561800 | 0.794200 |
| MARE_MOSCOVIENSE | 2 | 0.352800 | 1.437300 | 0.104679 | 0.391600 | 0.359900 |
| TSIOLKOVSKY | 3 | 0.458000 | 1.831600 | 0.135894 | 0.427100 | 0.493700 |

The slope and roughness extremes over the 13 candidate sites are minimum slope: MARE_MOSCOVIENSE, slope 0.352800 deg, roughness 1.437300 m, neighbour height 0.104679 m; maximum slope: UNNAMED_SMALL_CRATER, slope 8.310300 deg, roughness 9.779500 m, neighbour height 2.483153 m; minimum roughness: PAULI, slope 0.357500 deg, roughness 1.246900 m, neighbour height 0.106074 m; maximum roughness: UNNAMED_SMALL_CRATER, slope 8.310300 deg, roughness 9.779500 m, neighbour height 2.483153 m (calculated).

| Case | Frequency (MHz) | delta_z (m) | Zenith phase (deg) | 30 deg phase (deg) | Differential (deg) |
| --- | --- | --- | --- | --- | --- |
| ISAEV | 5.000000 | 0.186309 | 1.118629 | 0.968761 | 0.149868 |
| ISAEV | 17.000000 | 0.186309 | 3.803338 | 3.293787 | 0.509551 |
| ISAEV | 27.315495 | 0.186309 | 6.111179 | 5.292437 | 0.818743 |
| ISAEV | 50.000000 | 0.186309 | 11.186287 | 9.687609 | 1.498678 |
| MARE_MOSCOVIENSE | 5.000000 | 0.104679 | 0.628510 | 0.544306 | 0.084204 |
| MARE_MOSCOVIENSE | 17.000000 | 0.104679 | 2.136934 | 1.850639 | 0.286295 |
| MARE_MOSCOVIENSE | 27.315495 | 0.104679 | 3.433612 | 2.973595 | 0.460017 |
| MARE_MOSCOVIENSE | 50.000000 | 0.104679 | 6.285099 | 5.443056 | 0.842044 |
| TSIOLKOVSKY | 5.000000 | 0.135894 | 0.815930 | 0.706616 | 0.109314 |
| TSIOLKOVSKY | 17.000000 | 0.135894 | 2.774161 | 2.402494 | 0.371667 |
| TSIOLKOVSKY | 27.315495 | 0.135894 | 4.457506 | 3.860313 | 0.597193 |
| TSIOLKOVSKY | 50.000000 | 0.135894 | 8.159298 | 7.066160 | 1.093139 |
| DEX_PLANARITY | 5.000000 | 0.190000 | 1.140789 | 0.987952 | 0.152837 |
| DEX_PLANARITY | 17.000000 | 0.190000 | 3.878683 | 3.359038 | 0.519645 |
| DEX_PLANARITY | 27.315495 | 0.190000 | 6.232244 | 5.397282 | 0.834962 |
| DEX_PLANARITY | 50.000000 | 0.190000 | 11.407892 | 9.879524 | 1.528368 |

Roughness on the 1000 m window is an alternate height scale, not a 17 m planarity measurement. It is larger than the published 0.19 m planarity figure at every adopted site (calculated). That comparison does not by itself fail the DEX planarity requirement.

## Dipole orientation

The element pattern in the calibration model is isotropic. A rotation alpha multiplies the co-polar voltage by cos(alpha) and the cross-polar voltage by sin(alpha). The co-polar factor is antenna-based, so the redundant amplitude solution absorbs it. Cross-polar leakage is outside that single-polarization model. The planning threshold is sin(alpha) = 0.05. A direction-dependent beam difference between redundant elements is not calculated.

| alpha (deg) | Co-polar (dB) | sin(alpha) | Cross-polar (dB) | tan(alpha) (dB) | Class |
| --- | --- | --- | --- | --- | --- |
| 0.5 | -3.307e-4 | 0.008727 | -41.183163 | -41.182832 | tolerate |
| 1.0 | -0.001323 | 0.017452 | -35.162894 | -35.161571 | tolerate |
| 2.0 | -0.005293 | 0.034899 | -29.143617 | -29.138324 | tolerate |
| 5.0 | -0.033115 | 0.087156 | -21.194080 | -21.160964 | must correct |
| 10.0 | -0.132971 | 0.173648 | -15.206595 | -15.073625 | must correct |

## Halo ring

Eight halo elements sit on the 500 m ring (planning estimate, DEC-005). A radial offset is along the radius. An azimuthal offset is the tangential displacement in metres. The ensemble has 8 realizations (planning estimate). The phase scale is 2 pi sigma / lambda for a fully projected one-element offset (calculated). The visibility phase is the RMS argument difference between the true and nominal core-halo sky visibilities. The unknown tie-in solves each halo gain with the nominal sky model. The known tie-in uses the true sky model. The DEC-006 first-order clock residual at 50 MHz over the 60 s dump is 5.400000 deg (calculated).

| Frequency (MHz) | Mode | sigma (m) | Scale (deg) | Visibility RMS (deg) | Unknown tie (deg) | Known tie (deg) | Radius bias (m) | Radius RMS (m) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | radial | 0.050000 | 0.300208 | 0.070734 | 0.006074 | 0 | -0.006867 | 0.049278 |
| 17.000000 | radial | 0.050000 | 1.020706 | 0.322109 | 0.020990 | 0 | -0.006867 | 0.049278 |
| 27.315495 | radial | 0.050000 | 1.640064 | 0.757541 | 0.035378 | 0 | -0.006867 | 0.049278 |
| 50.000000 | radial | 0.050000 | 3.002077 | 0.599917 | 0.058056 | 0 | -0.006867 | 0.049278 |
| 5.000000 | azimuthal | 0.050000 | 0.300208 | 0.169349 | 0.008889 | 0 | 2.207e-6 | 4.381e-6 |
| 17.000000 | azimuthal | 0.050000 | 1.020706 | 0.227209 | 0.022561 | 0 | 2.207e-6 | 4.381e-6 |
| 27.315495 | azimuthal | 0.050000 | 1.640064 | 0.538677 | 0.032520 | 0 | 2.207e-6 | 4.381e-6 |
| 50.000000 | azimuthal | 0.050000 | 3.002077 | 0.762096 | 0.069874 | 0 | 2.207e-6 | 4.381e-6 |
| 27.315495 | radial | 0.200000 | 6.560257 | 2.664497 | 0.135882 | 0 | 0.026144 | 0.201233 |
| 50.000000 | radial | 0.200000 | 12.008307 | 2.572448 | 0.220297 | 0 | 0.026144 | 0.201233 |
| 27.315495 | azimuthal | 0.200000 | 6.560257 | 2.165492 | 0.130801 | 0 | 3.552e-5 | 5.242e-5 |
| 50.000000 | azimuthal | 0.200000 | 12.008307 | 3.331714 | 0.303145 | 3.976e-16 | 3.552e-5 | 5.242e-5 |
| 5.000000 | radial | 0.300000 | 1.801246 | 0.528139 | 0.046329 | 3.976e-16 | -0.008956 | 0.323618 |
| 17.000000 | radial | 0.300000 | 6.124237 | 1.922763 | 0.156247 | 0 | -0.008956 | 0.323618 |
| 27.315495 | radial | 0.300000 | 9.840386 | 5.731739 | 0.251828 | 0 | -0.008956 | 0.323618 |
| 50.000000 | radial | 0.300000 | 18.012461 | 4.695235 | 0.399964 | 0 | -0.008956 | 0.323618 |
| 5.000000 | azimuthal | 0.300000 | 1.801246 | 1.039717 | 0.057999 | 0 | 8.970e-5 | 1.475e-4 |
| 17.000000 | azimuthal | 0.300000 | 6.124237 | 1.587997 | 0.133034 | 0 | 8.970e-5 | 1.475e-4 |
| 27.315495 | azimuthal | 0.300000 | 9.840386 | 3.309443 | 0.197128 | 0 | 8.970e-5 | 1.475e-4 |
| 50.000000 | azimuthal | 0.300000 | 18.012461 | 6.097008 | 0.431328 | 0 | 8.970e-5 | 1.475e-4 |
| 27.315495 | radial | 1.000000 | 32.801286 | 16.414955 | 0.788006 | 0 | 0.097762 | 1.134884 |
| 50.000000 | radial | 1.000000 | 60.041537 | 19.627506 | 1.358923 | 0 | 0.097762 | 1.134884 |
| 27.315495 | azimuthal | 1.000000 | 32.801286 | 10.147590 | 0.649325 | 0 | 7.975e-4 | 0.001243 |
| 50.000000 | azimuthal | 1.000000 | 60.041537 | 15.695919 | 1.474596 | 0 | 7.975e-4 | 0.001243 |

The full halo grid, including 5 MHz and 17 MHz, is in `results/placement_tolerance_v1.csv`. A known halo position drives the tie-in phase to the numerical floor (calculated). An unknown halo position leaves the tie-in residual in the table (calculated). The visibility-phase RMS is the argument of the four-source sky model, so it does not have to rise at every step in frequency. The geometric scale in the scale column does. The same known-versus-unknown split applies to the halo as to the core: a surveyed halo coordinate is modeled, and an unknown halo coordinate remains in the tie-in.

## Summary

Classes are tolerate, survey-and-model, and must correct (re-place or re-level). Thresholds carry the labels in the threshold cell.

| Error mode | Class | Threshold |
| --- | --- | --- |
| unknown core horizontal offset | survey-and-model | Sensitivity budget SNR loss <= 10 percent (planning estimate): 5.000000 MHz 24.223489 m; 17.000000 MHz 5.204855 m; 27.315495 MHz 2.891363 m; 50.000000 MHz 1.636429 m. Leakage proxy L <= 1 and L <= 0.2 (first-order, not a placement specification): 5.000000 MHz 2.355e-8 m; 17.000000 MHz 1.465e-7 m; 27.315495 MHz 3.459e-7 m; 50.000000 MHz 5.526e-7 m and 5.000000 MHz 1.069e-8 m; 17.000000 MHz 5.622e-8 m; 27.315495 MHz 1.525e-7 m; 50.000000 MHz 2.234e-7 m. DEC-009 reference band 0.05-0.20 m (planning estimate). |
| known core horizontal offset | survey-and-model | Model the surveyed position. Re-place (must correct) when the spacing rule or the beam rule fails. mean minimum nearest neighbour stays at or above 15.300000 m (0.90 of 17 m, planning estimate); the mean minimum first drops below that at the 1.000000 m grid point, between 0.500000 m and 1.000000 m; a linear interpolation in sigma crosses 15.300000 m at 0.576400 m (calculated). core natural FWHM changes by at most 10 percent and the peak sidelobe rises by at most 1 dB (planning estimates) through the 2.00 m PSF grid (calculated). Calibration residual after the visibility correction is numerical (calculated). |
| height and planarity | survey-and-model | Zenith height phase is a per-antenna phase and is absorbed by the gain phase. Off-zenith height phase is modeled once the height is surveyed. Re-level (must correct) when a planarity survey exceeds the published DEX 0.19 m figure. ISAEV slope-implied neighbour height 0.186309 m is under 0.19 m; MARE_MOSCOVIENSE slope-implied neighbour height 0.104679 m is under 0.19 m; TSIOLKOVSKY slope-implied neighbour height 0.135894 m is under 0.19 m (calculated from the 500 m mean slope; that baseline does not resolve 17 m). |
| dipole orientation | tolerate / must correct | Tolerate while sin(alpha) <= 0.05 (planning estimate). Must correct (re-align) above that cross-polar fraction. A scalar co-polar factor cos(alpha) is antenna-based and is absorbed by the redundant amplitude solution. |
| halo radial | survey-and-model | A known radial offset is removed by using the surveyed halo coordinate in the tie-in. An unknown radial offset leaves a core-halo phase. Compare the ring-radius error with the published DEX 0.30 m location figure. Re-place when that location figure is the requirement being applied and the radial error exceeds it. |
| halo azimuthal | survey-and-model | Same known-versus-unknown split as the radial error for the tie-in phase. The 500 m ring radius changes only at second order in an azimuthal offset (calculated). |

## Checks

| Check | Result | Detail |
| --- | --- | --- |
| identity_50.000000_0.05 | pass | 0.702684 vs 0.702684 |
| identity_50.000000_0.2 | pass | 2.009451 vs 2.009451 |
| identity_50.000000_1.0 | pass | 8.552867 vs 8.552867 |
| phase_monotone_5.000000 | pass | phase RMS versus sigma |
| loss_monotone_5.000000 | pass | SNR loss versus sigma |
| zero_sigma_5.000000 | pass | phase 1.8721797274751702e-14 splits 0 keys 38 |
| phase_monotone_17.000000 | pass | phase RMS versus sigma |
| loss_monotone_17.000000 | pass | SNR loss versus sigma |
| zero_sigma_17.000000 | pass | phase 2.5467247147071637e-14 splits 0 keys 38 |
| phase_monotone_27.315495 | pass | phase RMS versus sigma |
| loss_monotone_27.315495 | pass | SNR loss versus sigma |
| zero_sigma_27.315495 | pass | phase 2.604783571617914e-14 splits 0 keys 38 |
| phase_monotone_50.000000 | pass | phase RMS versus sigma |
| loss_monotone_50.000000 | pass | SNR loss versus sigma |
| zero_sigma_50.000000 | pass | phase 3.488349544557605e-14 splits 0 keys 38 |
| freq_order_0.005 | pass | 0.002977,0.015419,0.021478,0.074351 |
| freq_order_0.01 | pass | 0.006205,0.027397,0.046061,0.137759 |
| freq_order_0.02 | pass | 0.012201,0.057588,0.086208,0.240292 |
| freq_order_0.05 | pass | 0.031945,0.143383,0.233184,0.702684 |
| freq_order_0.1 | pass | 0.065151,0.303564,0.414061,1.311767 |
| freq_order_0.2 | pass | 0.124870,0.577941,0.861187,2.009451 |
| freq_order_0.5 | pass | 0.317893,1.461520,2.287787,4.930416 |
| freq_order_1.0 | pass | 0.700148,3.498080,4.250227,8.552867 |
| known_ratio_5.000000_0.05 | pass | ratio 6.156182585790881e-13 near 0 |
| known_ratio_5.000000_0.2 | pass | ratio 1.5465295320556152e-13 near 0 |
| known_ratio_5.000000_1.0 | pass | ratio 3.0905875074090595e-14 near 0 |
| known_ratio_17.000000_0.05 | pass | ratio 1.606493246953038e-13 near 0 |
| known_ratio_17.000000_0.2 | pass | ratio 3.732144885803052e-14 near 0 |
| known_ratio_17.000000_1.0 | pass | ratio 6.49353799036482e-15 near 0 |
| known_ratio_27.315495_0.05 | pass | ratio 1.0446713164638047e-13 near 0 |
| known_ratio_27.315495_0.2 | pass | ratio 2.9268793201705316e-14 near 0 |
| known_ratio_27.315495_1.0 | pass | ratio 6.443553518770381e-15 near 0 |
| known_ratio_50.000000_0.05 | pass | ratio 4.5115920479566016e-14 near 0 |
| known_ratio_50.000000_0.2 | pass | ratio 1.6204424162122934e-14 near 0 |
| known_ratio_50.000000_1.0 | pass | ratio 3.5364933421077324e-15 near 0 |
| mixed_zero_independent | pass | 3.331e-14 |
| single_source_depends_on_sigma_u | pass | phase spread across known offsets |
| split_5.000000_0.005 | pass | splits 36 keys 276 |
| split_5.000000_0.01 | pass | splits 36 keys 276 |
| split_5.000000_0.02 | pass | splits 36 keys 276 |
| split_5.000000_0.05 | pass | splits 36 keys 276 |
| split_5.000000_0.1 | pass | splits 36 keys 276 |
| split_5.000000_0.2 | pass | splits 36 keys 276 |
| split_5.000000_0.5 | pass | splits 36 keys 276 |
| split_5.000000_1.0 | pass | splits 36 keys 276 |
| split_17.000000_0.005 | pass | splits 36 keys 276 |
| split_17.000000_0.01 | pass | splits 36 keys 276 |
| split_17.000000_0.02 | pass | splits 36 keys 276 |
| split_17.000000_0.05 | pass | splits 36 keys 276 |
| split_17.000000_0.1 | pass | splits 36 keys 276 |
| split_17.000000_0.2 | pass | splits 36 keys 276 |
| split_17.000000_0.5 | pass | splits 36 keys 276 |
| split_17.000000_1.0 | pass | splits 36 keys 276 |
| split_27.315495_0.005 | pass | splits 36 keys 276 |
| split_27.315495_0.01 | pass | splits 36 keys 276 |
| split_27.315495_0.02 | pass | splits 36 keys 276 |
| split_27.315495_0.05 | pass | splits 36 keys 276 |
| split_27.315495_0.1 | pass | splits 36 keys 276 |
| split_27.315495_0.2 | pass | splits 36 keys 276 |
| split_27.315495_0.5 | pass | splits 36 keys 276 |
| split_27.315495_1.0 | pass | splits 36 keys 276 |
| split_50.000000_0.005 | pass | splits 36 keys 276 |
| split_50.000000_0.01 | pass | splits 36 keys 276 |
| split_50.000000_0.02 | pass | splits 36 keys 276 |
| split_50.000000_0.05 | pass | splits 36 keys 276 |
| split_50.000000_0.1 | pass | splits 36 keys 276 |
| split_50.000000_0.2 | pass | splits 36 keys 276 |
| split_50.000000_0.5 | pass | splits 36 keys 276 |
| split_50.000000_1.0 | pass | splits 36 keys 276 |
| budget_snr_loss_10_5.000000 | pass | inside |
| budget_leakage_snr1_5.000000 | pass | inside |
| budget_leakage_snr5_5.000000 | pass | inside |
| budget_snr_loss_10_17.000000 | pass | inside |
| budget_leakage_snr1_17.000000 | pass | inside |
| budget_leakage_snr5_17.000000 | pass | inside |
| budget_snr_loss_10_27.315495 | pass | inside |
| budget_leakage_snr1_27.315495 | pass | inside |
| budget_leakage_snr5_27.315495 | pass | inside |
| budget_snr_loss_10_50.000000 | pass | inside |
| budget_leakage_snr1_50.000000 | pass | inside |
| budget_leakage_snr5_50.000000 | pass | inside |
| budget_order_5.000000 | pass | leak 2.3551243210106216e-08 sens 24.22348905765697 |
| budget_order_17.000000 | pass | leak 1.4647817741244104e-07 sens 5.2048546645172795 |
| budget_order_27.315495 | pass | leak 3.4591431051135577e-07 sens 2.891363290362663 |
| budget_order_50.000000 | pass | leak 5.525562270111797e-07 sens 1.6364293545204347 |
| y_near_zero | pass | 0 |
| finite_metrics | pass | unknown rows |
| edges | pass | 38 |
| summary_count | pass | 6 |
| nominal_50_fwhm | pass | core natural FWHM l at 50 MHz |

Regenerate the tables with `python3 -m sim.placement_tolerance`. The machine-readable grid is `results/placement_tolerance_v1.csv`.

## Limitations

The element pattern is isotropic and the main sweep is noiseless. Calibration means use 16 realizations. Known-offset residuals use 4. Mixed rows use 4. Beam sidelobes use 2 realizations on a step of lambda / (4 b_max). That search follows the natural-weight element sum. It is coarser than `peak_sidelobe`.

The leakage proxy treats the whole sky temperature as a foreground that leaks at fraction epsilon_rms. Avoidance and subtraction are omitted, so L is far above 1 across the 0.005 m to 1.00 m grid. A published Dark Ages leakage requirement was not found in the sources reviewed. The proxy is reported beside the sensitivity budget and is not used as the re-placement rule.

The 500 m slope baseline and the 1000 m roughness window do not resolve a 17 m spacing. Neighbour height from the mean slope is a calculated scale, not a surveyed antenna height. Rover placement accuracy, hopper landing accuracy, and in-situ position self-calibration accuracy were not found in the sources reviewed.

An emissions limit that tightens when the core spacing shrinks was not found in the sources reviewed. The 0.90 spacing threshold and the beam thresholds are planning estimates of this note. They do not edit DEC-007 or DEC-009.

The four-source sky makes a mixed residual that depends on the known offset as well as on sigma_u. The one-source control is the case that depends only on sigma_u. At 5 MHz the coherent retention can sit slightly above 1 while phase errors are a fraction of a degree. The sensitivity budget uses the later crossing where that retention falls.

## References

- Liu, Tegmark, Morrison, Lutomirski, and Zaldarriaga 2010. https://arxiv.org/abs/1001.5268
- Dillon et al. 2020. https://arxiv.org/abs/2003.08399
- Orosz, Dillon, Ewall-Wice, Parsons, and Thyagarajan 2019. https://arxiv.org/abs/1809.09728
- Polidan et al. 2024, FarView. https://arxiv.org/abs/2404.03840
- Brinkerink et al. 2025, DEX. https://arxiv.org/abs/2504.03418
- Mondal and Barkana 2023. https://arxiv.org/abs/2305.08593
- Repo method notes: `docs/beamformer-cal-v1.md`, `docs/delivery-relay-v1.md`, `docs/emissions-budget-v1.md`, `docs/pathfinder-reference-v1.md`, `docs/site-candidates-v1.md`, `docs/intercluster-scaling-v1.md`.
