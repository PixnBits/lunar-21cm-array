# Gain smoothing and sky-model calibration for unknown placement error (v1)

This note asks whether smoothing the per-channel redundant gains, or replacing that solve with a sky-model gain solve, moves the chromatic leakage tolerance on unknown placement error up to a length a deployer can meet. It informs DEC-009 (issue #11) and DEC-010 (issue #13). It changes no decision. It closes no issue. DEC-001 through DEC-010 stay as adopted. Issue #11 and issue #13 remain open ([PixnBits/lunar-21cm-array#11](https://github.com/PixnBits/lunar-21cm-array/issues/11), [PixnBits/lunar-21cm-array#13](https://github.com/PixnBits/lunar-21cm-array/issues/13)).

Regenerate the result tables with `python3 -m sim.cal_smoothing`. That command writes `results/cal_smoothing_v1.csv` and `results/cal_smoothing_v1.md`. This narrative is `render_document()` in `sim/cal_smoothing.py` and embeds that result text. Pass `--write-doc` to write this file. The default command does not.

## Method

The foreground-wedge study found that per-channel redundant calibration with an unknown placement error leaks foreground power beyond the horizon on a multi-source sky. That calculation applied no spectral smoothing to the gain solutions. This study keeps the same 16 realizations, the same position and gain draws, the same three skies, the same Blackman-Harris delay transform, and the same horizon and buffer shell ratios. Each realization is solved once. The residual gains and the sky visibilities are cached. Every smoother is applied to that cache.

The drawn true gains do not depend on channel. The maximum absolute change of a true gain between the stored draw and the gain used on the band is 0 (calculated). A delay filter and a polynomial fit are linear. For a channel-independent true gain, smoothing the solved gain and dividing by that true gain is the same operation as smoothing the residual gain. The code smooths the residual.

The delay filter uses the foreground-wedge DFT convention. Delay of a signed bin is |bin| / (N dnu), with dnu the channel spacing. Bins with absolute delay at or below a multiple of the core-horizon delay are kept and inverse-transformed. The multiples are 1, 1.5, 2, 3, and 4. A polynomial fit is an unweighted least-squares fit of degree 1, 2, 3, 4, or 5 to the real part and the imaginary part separately, on an affine map of the channel frequency onto [-1, 1]. The fitted values are the unique polynomial of that degree. Four-source leakage is required to be nondecreasing in that degree on both shells.

The delay keep is a hard rectangle in the DFT. A sharp cutoff rings. A wider rectangle can remove shell power that the narrower cutoff's ringing added, so the horizon-shell ratio and the buffer-shell ratio are not monotone functions of tau_cut. The decreases found on the four-source core sigmas are pinned. A new decrease fails the check. A tapered window was not substituted for this rectangular sweep. The retained power of (residual - 1) on the nested kept bins is the quantity that is nondecreasing in the cut.

Leakage is recomputed with the same shell metric: power in the |k| = 0.1 Mpc^-1 shell outside the horizon, or outside the horizon plus the published buffer, divided by D2s. Allowable sigma_u is the log-log interpolation of that ratio to 1 and to 0.2. The original sigma grid is unchanged. The grid is extended upward through 1 m so an allowance above the unsmoothed grid can be located. If the ratio never reaches the target, the status is above the grid. If it exceeds the target at the first positive sample, the status is below the grid. Neither case is extrapolated. If the ratio is not monotone in sigma, the note says so and uses the first upward crossing.

The headline allowance is the minimum over a six-point sensitivity grid. The half-widths are 0.050000, 0.065000, and 0.080000 Mpc^-1 (planning estimate). The windows are the RMS-normalized Blackman-Harris window and a mixed window. The mixed window is 0.850000 times that window plus 0.150000, and that sum is RMS-normalized again by the same rule (planning estimate). A below-grid cell is the most restrictive. An above-grid cell is the least restrictive. The result is not extrapolated. The nominal tables keep half-width 0.05 Mpc^-1 and the Blackman-Harris window, which is the foreground-wedge shell. Those tables are a reference. They are not the headline. At that nominal point the unsmoothed rows match the foreground-wedge study. Any material shift of the unsmoothed allowance will be carried into the Phase-1 rollup later. This note does not edit those results.

Best realistic uses cost limits fixed before the sweep. It is the delay or polynomial setting with the largest conservative four-source horizon SNR=1 allowance whose planning-estimate signal-amplitude bias is at most 0.010000 and whose planning-estimate flat-signal power beyond the horizon is at most 0.200000. The grid is a robustness rule applied to those same candidates. It is not the original pre-registration. The cost used for that test is the greater of the two sigma endpoints that bracket the limiting grid point. The unconstrained best is the largest conservative allowance with no cost test, reported so the trade is visible.

The noise gain of a delay filter is the number of kept bins over 21. The noise gain of a degree-n polynomial is (n+1)/21. Both are calculated properties of the linear smoother. The sweep adds no thermal noise, so these are not measured noise gains.

The sky-model alternative, four-source sky only, fits antenna log-amplitudes and phases. There is no free amplitude or phase for the 38 redundant groups. log|V_obs / V_model| = eta_i + eta_j and arg(V_obs / V_model) = phi_i - phi_j. V_model is the four-source sky at the nominal antenna positions. Each source flux is multiplied by (1 + epsilon s_k) with the fixed signs +1, -1, +1, and -1. A common flux scale is not the test: the amplitude gauge would absorb it. Epsilon is a planning-estimate fractional accuracy of that catalogue, not a fit. After the solve, the comparison residual is projected into the redundant-calibration gauge: the common log-amplitude, the common phase, and the two planar phase gradients. The antenna-only amplitude matrix is full rank. The phase matrix is degenerate only in the common phase, which solve_normal sets to 0. The extra amplitude and tip-tilt projections are applied after the solve so the residual can be compared with the redundant residual. The sky-model placement sigmas are 0, 1e-8, 1e-6, 1e-4, 1e-2, and 1 m, with all 16 realizations. Sigma = 0 is the model-error floor. Allowances use only the positive points and are not extrapolated. The sky-model rows are reported beside the smoother. They are not inside the pre-registered delay and polynomial ranking. Kern et al. 2020 smooth absolute-calibration gains; the cuts here are not their published settings. A numerical gain-smoothing width for this array: not found in the sources reviewed.

## Results

Calculated quantities use `sim.cal_smoothing`. The unsmoothed rows reproduce `sim.foreground_wedge`. No quantity in this file is a measurement of a placed antenna. This study changes no decision. It closes no issue. DEC-001 through DEC-010 stay as adopted. Issue #11 and issue #13 remain open.

## Delay bins and noise gain

The horizon delay of the longest core baseline is 3.306e-7 s (calculated). A delay filter keeps DFT bins with absolute delay at or below the listed multiple of that horizon. The noise gain is the number of kept bins divided by 21, the ratio to an unsmoothed per-channel solution (calculated property of the smoother; the sweep is noiseless). A polynomial of degree n has noise gain (n+1)/21 (calculated).

| Frequency (MHz) | Factor | Signed bins | Kept | Noise gain | Identity |
| --- | --- | --- | --- | --- | --- |
| 5.000000 | 1.000000 | 0 1 -1 | 3 | 1.429e-1 | no |
| 5.000000 | 1.500000 | 0 1 2 -2 -1 | 5 | 2.381e-1 | no |
| 5.000000 | 2.000000 | 0 1 2 3 -3 -2 -1 | 7 | 3.333e-1 | no |
| 5.000000 | 3.000000 | 0 1 2 3 4 5 -5 -4 -3 -2 -1 | 11 | 5.238e-1 | no |
| 5.000000 | 4.000000 | 0 1 2 3 4 5 6 -6 -5 -4 -3 -2 -1 | 13 | 6.190e-1 | no |
| 17.000000 | 1.000000 | 0 1 2 3 -3 -2 -1 | 7 | 3.333e-1 | no |
| 17.000000 | 1.500000 | 0 1 2 3 4 5 -5 -4 -3 -2 -1 | 11 | 5.238e-1 | no |
| 17.000000 | 2.000000 | 0 1 2 3 4 5 6 -6 -5 -4 -3 -2 -1 | 13 | 6.190e-1 | no |
| 17.000000 | 3.000000 | 0 1 2 3 4 5 6 7 8 9 10 -10 -9 -8 -7 -6 -5 -4 -3 -2 -1 | 21 | 1.000e0 | yes |
| 17.000000 | 4.000000 | 0 1 2 3 4 5 6 7 8 9 10 -10 -9 -8 -7 -6 -5 -4 -3 -2 -1 | 21 | 1.000e0 | yes |
| 27.315495 | 1.000000 | 0 1 2 3 -3 -2 -1 | 7 | 3.333e-1 | no |
| 27.315495 | 1.500000 | 0 1 2 3 4 5 -5 -4 -3 -2 -1 | 11 | 5.238e-1 | no |
| 27.315495 | 2.000000 | 0 1 2 3 4 5 6 -6 -5 -4 -3 -2 -1 | 13 | 6.190e-1 | no |
| 27.315495 | 3.000000 | 0 1 2 3 4 5 6 7 8 9 10 -10 -9 -8 -7 -6 -5 -4 -3 -2 -1 | 21 | 1.000e0 | yes |
| 27.315495 | 4.000000 | 0 1 2 3 4 5 6 7 8 9 10 -10 -9 -8 -7 -6 -5 -4 -3 -2 -1 | 21 | 1.000e0 | yes |
| 50.000000 | 1.000000 | 0 1 -1 | 3 | 1.429e-1 | no |
| 50.000000 | 1.500000 | 0 1 2 -2 -1 | 5 | 2.381e-1 | no |
| 50.000000 | 2.000000 | 0 1 2 3 -3 -2 -1 | 7 | 3.333e-1 | no |
| 50.000000 | 3.000000 | 0 1 2 3 4 5 -5 -4 -3 -2 -1 | 11 | 5.238e-1 | no |
| 50.000000 | 4.000000 | 0 1 2 3 4 5 6 -6 -5 -4 -3 -2 -1 | 13 | 6.190e-1 | no |

| Degree | Coefficients | Noise gain |
| --- | --- | --- |
| 1 | 2 | 9.524e-2 |
| 2 | 3 | 1.429e-1 |
| 3 | 4 | 1.905e-1 |
| 4 | 5 | 2.381e-1 |
| 5 | 6 | 2.857e-1 |

## Conservative allowances

The headline allowance is the minimum across six combinations of shell half-width and delay window (calculated). The half-widths are 0.050000, 0.065000, and 0.080000 Mpc^-1 (planning estimate). The windows are the RMS-normalized Blackman-Harris window and a mixed window. The mixed window is 0.850000 times that window plus 0.150000, and that sum is RMS-normalized again by the same rule (planning estimate). A below-grid cell is more restrictive than any finite allowance. An above-grid cell is less restrictive. Equal allowances keep the first grid point: half-width order 0.050000, 0.065000, 0.080000, and within a half-width the Blackman-Harris window before the mixed window. The allowance is not extrapolated. The cost limits, bias at most 0.010000 and flat-signal fraction at most 0.200000, were fixed before the sweep (planning estimates). The grid is a robustness rule applied to the same delay-filter and polynomial candidates. It is not the original pre-registration and it changes no decision.

At 17 MHz, degree 1, horizon SNR=1, half-width 0.065000 Mpc^-1 with the Blackman-Harris window gives 4.771e-6 m (calculated). Half-width 0.050000 Mpc^-1 with the mixed window gives 6.354e-6 m (calculated). Both cells use the full smoother sigma grid, including the sample between 1.000e-6 m and 1.000e-5 m. Removing that interior sample is the reviewer diagnostic, recorded by shell_window_review. That diagnostic is not the headline.

| Frequency (MHz) | Budget | Unsmoothed | Unsmoothed limiting point | Best delay | Best delay allowance | Best polynomial | Best polynomial allowance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | horizon SNR=1 | 1.148e-8 m | 0.080000 blackman-harris | delay:1.000000 | 4.146e-8 m | poly:1 | 1.053e-7 m |
| 5.000000 | horizon SNR=5 | 4.910e-9 m | 0.080000 blackman-harris | delay:1.000000 | 1.821e-8 m | poly:1 | 4.704e-8 m |
| 5.000000 | buffer SNR=1 | 2.108e-8 m | 0.050000 blackman-harris | delay:1.000000 | 1.174e-6 m | poly:1 | 4.879e-7 m |
| 5.000000 | buffer SNR=5 | 8.468e-9 m | 0.050000 blackman-harris | delay:1.000000 | 5.259e-7 m | poly:1 | 2.225e-7 m |
| 17.000000 | horizon SNR=1 | 2.123e-7 m | 0.080000 blackman-harris | delay:1.000000 | 3.130e-7 m | poly:1 | 1.451e-6 m |
| 17.000000 | horizon SNR=5 | 9.403e-8 m | 0.080000 blackman-harris | delay:1.000000 | 1.358e-7 m | poly:1 | 6.353e-7 m |
| 17.000000 | buffer SNR=1 | 7.589e-7 m | 0.050000 blackman-harris | delay:1.000000 | 1.216e-5 m | poly:1 | 9.639e-6 m |
| 17.000000 | buffer SNR=5 | 3.371e-7 m | 0.050000 blackman-harris | delay:1.000000 | 5.516e-6 m | poly:1 | 4.457e-6 m |
| 27.315495 | horizon SNR=1 | 7.499e-7 m | 0.080000 mixed | delay:1.500000 | 7.588e-7 m | poly:1 | 2.994e-6 m |
| 27.315495 | horizon SNR=5 | 2.999e-7 m | 0.080000 mixed | delay:1.000000 | 3.043e-7 m | poly:1 | 1.373e-6 m |
| 27.315495 | buffer SNR=1 | 2.418e-6 m | 0.050000 mixed | delay:1.000000 | 1.422e-5 m | poly:1 | 1.682e-5 m |
| 27.315495 | buffer SNR=5 | 1.134e-6 m | 0.050000 mixed | delay:1.000000 | 6.212e-6 m | poly:1 | 7.520e-6 m |
| 50.000000 | horizon SNR=1 | 4.361e-7 m | 0.065000 mixed | delay:1.000000 | 5.710e-7 m | poly:1 | 2.067e-6 m |
| 50.000000 | horizon SNR=5 | 1.936e-7 m | 0.065000 mixed | delay:1.000000 | 2.483e-7 m | poly:1 | 1.035e-6 m |
| 50.000000 | buffer SNR=1 | 1.126e-6 m | 0.065000 mixed | delay:1.000000 | 1.922e-6 m | poly:1 | 8.887e-6 m |
| 50.000000 | buffer SNR=5 | 4.967e-7 m | 0.065000 mixed | delay:1.000000 | 9.243e-7 m | poly:1 | 3.500e-6 m |

Best delay and best polynomial are the largest conservative allowances inside each family whose bias is at most 0.010000 and whose flat-signal fraction is at most 0.200000 (planning estimates). A below-grid headline is ineligible. The overall best realistic choice, reported under Achievability, is the larger of those two families under the same cost limits.

The nominal degree-1 horizon SNR=1 allowance (half-width 0.05, Blackman-Harris) cross-frequency spread, maximum divided by minimum, is 1.009e3 (calculated): 5.000000 MHz 9.472e-6 m; 17.000000 MHz 0.003268 m; 27.315495 MHz 9.570e-5 m; 50.000000 MHz 3.239e-6 m.
The conservative degree-1 horizon SNR=1 allowance cross-frequency spread, maximum divided by minimum, is 2.844e1 (calculated): 5.000000 MHz 1.053e-7 m; 17.000000 MHz 1.451e-6 m; 27.315495 MHz 2.994e-6 m; 50.000000 MHz 2.067e-6 m.
The nominal unsmoothed horizon SNR=1 allowance (half-width 0.05, Blackman-Harris) cross-frequency spread, maximum divided by minimum, is 1.061e2 (calculated): 5.000000 MHz 1.496e-8 m; 17.000000 MHz 3.795e-7 m; 27.315495 MHz 1.587e-6 m; 50.000000 MHz 6.599e-7 m.
The conservative unsmoothed horizon SNR=1 allowance cross-frequency spread, maximum divided by minimum, is 6.533e1 (calculated): 5.000000 MHz 1.148e-8 m; 17.000000 MHz 2.123e-7 m; 27.315495 MHz 7.499e-7 m; 50.000000 MHz 4.361e-7 m.
The ratio of the 17 MHz and 27.315495 MHz degree-1 horizon SNR=1 allowances, larger divided by smaller, is 2.064e0 for the conservative headlines and 3.415e1 for the nominal half-width 0.05 Blackman-Harris reference (calculated). The documented bound is 8.000000 (planning estimate). The bound sits above the corrected ratio and below the nominal ratio, so a return to that nominal discrepancy fails the check.

The best-realistic horizon SNR=1 allowance cross-frequency spread, maximum divided by minimum, is 2.844e1 (calculated): 5.000000 MHz 1.053e-7 m; 17.000000 MHz 1.451e-6 m; 27.315495 MHz 2.994e-6 m; 50.000000 MHz 2.067e-6 m.
The best-delay horizon SNR=1 allowance cross-frequency spread, maximum divided by minimum, is 1.830e1 (calculated): 5.000000 MHz 4.146e-8 m; 17.000000 MHz 3.130e-7 m; 27.315495 MHz 7.588e-7 m; 50.000000 MHz 5.710e-7 m.
The best-polynomial horizon SNR=1 allowance cross-frequency spread, maximum divided by minimum, is 2.844e1 (calculated): 5.000000 MHz 1.053e-7 m; 17.000000 MHz 1.451e-6 m; 27.315495 MHz 2.994e-6 m; 50.000000 MHz 2.067e-6 m.
The best-realistic horizon SNR=5 allowance cross-frequency spread, maximum divided by minimum, is 2.920e1 (calculated): 5.000000 MHz 4.704e-8 m; 17.000000 MHz 6.353e-7 m; 27.315495 MHz 1.373e-6 m; 50.000000 MHz 1.035e-6 m.
The best-delay horizon SNR=5 allowance cross-frequency spread, maximum divided by minimum, is 1.671e1 (calculated): 5.000000 MHz 1.821e-8 m; 17.000000 MHz 1.358e-7 m; 27.315495 MHz 3.043e-7 m; 50.000000 MHz 2.483e-7 m.
The best-polynomial horizon SNR=5 allowance cross-frequency spread, maximum divided by minimum, is 2.920e1 (calculated): 5.000000 MHz 4.704e-8 m; 17.000000 MHz 6.353e-7 m; 27.315495 MHz 1.373e-6 m; 50.000000 MHz 1.035e-6 m.
The best-realistic buffer SNR=1 allowance cross-frequency spread, maximum divided by minimum, is 1.433e1 (calculated): 5.000000 MHz 1.174e-6 m; 17.000000 MHz 1.216e-5 m; 27.315495 MHz 1.682e-5 m; 50.000000 MHz 8.887e-6 m.
The best-delay buffer SNR=1 allowance cross-frequency spread, maximum divided by minimum, is 1.211e1 (calculated): 5.000000 MHz 1.174e-6 m; 17.000000 MHz 1.216e-5 m; 27.315495 MHz 1.422e-5 m; 50.000000 MHz 1.922e-6 m.
The best-polynomial buffer SNR=1 allowance cross-frequency spread, maximum divided by minimum, is 3.448e1 (calculated): 5.000000 MHz 4.879e-7 m; 17.000000 MHz 9.639e-6 m; 27.315495 MHz 1.682e-5 m; 50.000000 MHz 8.887e-6 m.
The best-realistic buffer SNR=5 allowance cross-frequency spread, maximum divided by minimum, is 1.430e1 (calculated): 5.000000 MHz 5.259e-7 m; 17.000000 MHz 5.516e-6 m; 27.315495 MHz 7.520e-6 m; 50.000000 MHz 3.500e-6 m.
The best-delay buffer SNR=5 allowance cross-frequency spread, maximum divided by minimum, is 1.181e1 (calculated): 5.000000 MHz 5.259e-7 m; 17.000000 MHz 5.516e-6 m; 27.315495 MHz 6.212e-6 m; 50.000000 MHz 9.243e-7 m.
The best-polynomial buffer SNR=5 allowance cross-frequency spread, maximum divided by minimum, is 3.380e1 (calculated): 5.000000 MHz 2.225e-7 m; 17.000000 MHz 4.457e-6 m; 27.315495 MHz 7.520e-6 m; 50.000000 MHz 3.500e-6 m.

## Shell and window sensitivity

Each cell is the calculated allowance at that half-width and window. Half-widths and windows are planning estimates. The conservative minimum is the headline. Delay filters that keep every bin copy the unsmoothed sensitivity totals. For unsmoothed rows, and for those identity filters, the half-width 0.050000 Blackman-Harris cell uses the exact foreground-wedge shell sum. Control skies are not on this grid.

| Frequency (MHz) | Method | Budget | 0.050000 BH | 0.050000 mixed | 0.065000 BH | 0.065000 mixed | 0.080000 BH | 0.080000 mixed | Conservative minimum | Limiting grid point |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | delay:1.000000 | horizon SNR=1 | 8.662e-7 m | 5.279e-7 m | 1.227e-7 m | 1.395e-7 m | 4.146e-8 m | 4.596e-8 m | 4.146e-8 m | 0.080000 blackman-harris |
| 5.000000 | delay:1.000000 | horizon SNR=5 | 3.904e-7 m | 2.374e-7 m | 5.542e-8 m | 6.314e-8 m | 1.821e-8 m | 2.030e-8 m | 1.821e-8 m | 0.080000 blackman-harris |
| 5.000000 | delay:1.000000 | buffer SNR=1 | 7.362e-4 m | 1.174e-6 m | 7.362e-4 m | 1.174e-6 m | 7.362e-4 m | 1.174e-6 m | 1.174e-6 m | 0.050000 mixed |
| 5.000000 | delay:1.000000 | buffer SNR=5 | 3.314e-4 m | 5.259e-7 m | 3.314e-4 m | 5.259e-7 m | 3.314e-4 m | 5.259e-7 m | 5.259e-7 m | 0.050000 mixed |
| 5.000000 | delay:1.500000 | horizon SNR=1 | 1.590e-7 m | 1.744e-7 m | 5.199e-8 m | 5.797e-8 m | 2.740e-8 m | 2.759e-8 m | 2.740e-8 m | 0.080000 blackman-harris |
| 5.000000 | delay:1.500000 | horizon SNR=5 | 7.282e-8 m | 8.051e-8 m | 2.288e-8 m | 2.563e-8 m | 1.159e-8 m | 1.171e-8 m | 1.159e-8 m | 0.080000 blackman-harris |
| 5.000000 | delay:1.500000 | buffer SNR=1 | 1.523e-4 m | 9.307e-7 m | 1.523e-4 m | 9.307e-7 m | 1.523e-4 m | 9.307e-7 m | 9.307e-7 m | 0.050000 mixed |
| 5.000000 | delay:1.500000 | buffer SNR=5 | 6.555e-5 m | 4.081e-7 m | 6.555e-5 m | 4.081e-7 m | 6.555e-5 m | 4.081e-7 m | 4.081e-7 m | 0.050000 mixed |
| 5.000000 | delay:2.000000 | horizon SNR=1 | 6.305e-8 m | 6.920e-8 m | 3.186e-8 m | 3.190e-8 m | 2.042e-8 m | 2.075e-8 m | 2.042e-8 m | 0.080000 blackman-harris |
| 5.000000 | delay:2.000000 | horizon SNR=5 | 2.801e-8 m | 3.070e-8 m | 1.382e-8 m | 1.390e-8 m | 8.802e-9 m | 8.943e-9 m | 8.802e-9 m | 0.080000 blackman-harris |
| 5.000000 | delay:2.000000 | buffer SNR=1 | 2.176e-6 m | 5.946e-7 m | 2.176e-6 m | 5.946e-7 m | 2.176e-6 m | 5.946e-7 m | 5.946e-7 m | 0.050000 mixed |
| 5.000000 | delay:2.000000 | buffer SNR=5 | 9.492e-7 m | 2.649e-7 m | 9.492e-7 m | 2.649e-7 m | 9.492e-7 m | 2.649e-7 m | 2.649e-7 m | 0.050000 mixed |
| 5.000000 | delay:3.000000 | horizon SNR=1 | 2.706e-8 m | 2.716e-8 m | 1.971e-8 m | 1.997e-8 m | 1.541e-8 m | 1.567e-8 m | 1.541e-8 m | 0.080000 blackman-harris |
| 5.000000 | delay:3.000000 | horizon SNR=5 | 1.137e-8 m | 1.142e-8 m | 8.358e-9 m | 8.479e-9 m | 6.645e-9 m | 6.758e-9 m | 6.645e-9 m | 0.080000 blackman-harris |
| 5.000000 | delay:3.000000 | buffer SNR=1 | 1.007e-7 m | 1.094e-7 m | 1.007e-7 m | 1.094e-7 m | 1.007e-7 m | 1.094e-7 m | 1.007e-7 m | 0.050000 blackman-harris |
| 5.000000 | delay:3.000000 | buffer SNR=5 | 4.550e-8 m | 4.945e-8 m | 4.550e-8 m | 4.945e-8 m | 4.550e-8 m | 4.945e-8 m | 4.550e-8 m | 0.050000 blackman-harris |
| 5.000000 | delay:4.000000 | horizon SNR=1 | 2.166e-8 m | 2.191e-8 m | 1.717e-8 m | 1.745e-8 m | 1.404e-8 m | 1.431e-8 m | 1.404e-8 m | 0.080000 blackman-harris |
| 5.000000 | delay:4.000000 | horizon SNR=5 | 9.016e-9 m | 9.126e-9 m | 7.254e-9 m | 7.378e-9 m | 6.038e-9 m | 6.150e-9 m | 6.038e-9 m | 0.080000 blackman-harris |
| 5.000000 | delay:4.000000 | buffer SNR=1 | 5.136e-8 m | 5.200e-8 m | 5.136e-8 m | 5.200e-8 m | 5.136e-8 m | 5.200e-8 m | 5.136e-8 m | 0.050000 blackman-harris |
| 5.000000 | delay:4.000000 | buffer SNR=5 | 2.336e-8 m | 2.369e-8 m | 2.336e-8 m | 2.369e-8 m | 2.336e-8 m | 2.369e-8 m | 2.336e-8 m | 0.050000 blackman-harris |
| 5.000000 | poly:1 | horizon SNR=1 | 9.472e-6 m | 3.427e-7 m | 4.132e-7 m | 2.054e-7 m | 1.053e-7 m | 1.373e-7 m | 1.053e-7 m | 0.080000 blackman-harris |
| 5.000000 | poly:1 | horizon SNR=5 | 4.141e-6 m | 1.585e-7 m | 1.890e-7 m | 9.523e-8 m | 4.704e-8 m | 6.224e-8 m | 4.704e-8 m | 0.080000 blackman-harris |
| 5.000000 | poly:1 | buffer SNR=1 | 5.559e-4 m | 4.879e-7 m | 5.559e-4 m | 4.879e-7 m | 5.559e-4 m | 4.879e-7 m | 4.879e-7 m | 0.050000 mixed |
| 5.000000 | poly:1 | buffer SNR=5 | 2.551e-4 m | 2.225e-7 m | 2.551e-4 m | 2.225e-7 m | 2.551e-4 m | 2.225e-7 m | 2.225e-7 m | 0.050000 mixed |
| 5.000000 | poly:2 | horizon SNR=1 | 3.591e-6 m | 2.925e-7 m | 2.526e-7 m | 1.722e-7 m | 6.479e-8 m | 7.818e-8 m | 6.479e-8 m | 0.080000 blackman-harris |
| 5.000000 | poly:2 | horizon SNR=5 | 1.592e-6 m | 1.358e-7 m | 1.164e-7 m | 7.869e-8 m | 2.853e-8 m | 3.436e-8 m | 2.853e-8 m | 0.080000 blackman-harris |
| 5.000000 | poly:2 | buffer SNR=1 | 4.158e-4 m | 4.368e-7 m | 4.158e-4 m | 4.368e-7 m | 4.158e-4 m | 4.368e-7 m | 4.368e-7 m | 0.050000 mixed |
| 5.000000 | poly:2 | buffer SNR=5 | 1.867e-4 m | 2.000e-7 m | 1.867e-4 m | 2.000e-7 m | 1.867e-4 m | 2.000e-7 m | 2.000e-7 m | 0.050000 mixed |
| 5.000000 | poly:3 | horizon SNR=1 | 1.352e-6 m | 1.966e-7 m | 1.648e-7 m | 1.423e-7 m | 5.226e-8 m | 5.474e-8 m | 5.226e-8 m | 0.080000 blackman-harris |
| 5.000000 | poly:3 | horizon SNR=5 | 6.068e-7 m | 9.201e-8 m | 7.481e-8 m | 6.451e-8 m | 2.318e-8 m | 2.426e-8 m | 2.318e-8 m | 0.080000 blackman-harris |
| 5.000000 | poly:3 | buffer SNR=1 | 2.887e-4 m | 2.930e-7 m | 2.887e-4 m | 2.930e-7 m | 2.887e-4 m | 2.930e-7 m | 2.930e-7 m | 0.050000 mixed |
| 5.000000 | poly:3 | buffer SNR=5 | 1.266e-4 m | 1.385e-7 m | 1.266e-4 m | 1.385e-7 m | 1.266e-4 m | 1.385e-7 m | 1.385e-7 m | 0.050000 mixed |
| 5.000000 | poly:4 | horizon SNR=1 | 6.905e-7 m | 1.783e-7 m | 1.159e-7 m | 1.172e-7 m | 4.317e-8 m | 4.328e-8 m | 4.317e-8 m | 0.080000 blackman-harris |
| 5.000000 | poly:4 | horizon SNR=5 | 3.020e-7 m | 8.268e-8 m | 5.214e-8 m | 5.251e-8 m | 1.893e-8 m | 1.901e-8 m | 1.893e-8 m | 0.080000 blackman-harris |
| 5.000000 | poly:4 | buffer SNR=1 | 1.746e-4 m | 2.750e-7 m | 1.746e-4 m | 2.750e-7 m | 1.746e-4 m | 2.750e-7 m | 2.750e-7 m | 0.050000 mixed |
| 5.000000 | poly:4 | buffer SNR=5 | 7.426e-5 m | 1.301e-7 m | 7.426e-5 m | 1.301e-7 m | 7.426e-5 m | 1.301e-7 m | 1.301e-7 m | 0.050000 mixed |
| 5.000000 | poly:5 | horizon SNR=1 | 3.507e-7 m | 1.622e-7 m | 8.113e-8 m | 8.048e-8 m | 3.511e-8 m | 3.475e-8 m | 3.475e-8 m | 0.080000 mixed |
| 5.000000 | poly:5 | horizon SNR=5 | 1.639e-7 m | 7.461e-8 m | 3.638e-8 m | 3.577e-8 m | 1.505e-8 m | 1.496e-8 m | 1.496e-8 m | 0.080000 mixed |
| 5.000000 | poly:5 | buffer SNR=1 | 1.167e-4 m | 2.367e-7 m | 1.167e-4 m | 2.367e-7 m | 1.167e-4 m | 2.367e-7 m | 2.367e-7 m | 0.050000 mixed |
| 5.000000 | poly:5 | buffer SNR=5 | 4.975e-5 m | 1.127e-7 m | 4.975e-5 m | 1.127e-7 m | 4.975e-5 m | 1.127e-7 m | 1.127e-7 m | 0.050000 mixed |
| 17.000000 | delay:1.000000 | horizon SNR=1 | 2.485e-6 m | 2.731e-6 m | 4.468e-7 m | 4.557e-7 m | 3.130e-7 m | 3.151e-7 m | 3.130e-7 m | 0.080000 blackman-harris |
| 17.000000 | delay:1.000000 | horizon SNR=5 | 1.077e-6 m | 1.186e-6 m | 1.954e-7 m | 1.994e-7 m | 1.358e-7 m | 1.366e-7 m | 1.358e-7 m | 0.080000 blackman-harris |
| 17.000000 | delay:1.000000 | buffer SNR=1 | 0.001500 m | 1.216e-5 m | 0.001500 m | 1.216e-5 m | 0.001500 m | 1.216e-5 m | 1.216e-5 m | 0.050000 mixed |
| 17.000000 | delay:1.000000 | buffer SNR=5 | 6.786e-4 m | 5.516e-6 m | 6.786e-4 m | 5.516e-6 m | 6.786e-4 m | 5.516e-6 m | 5.516e-6 m | 0.050000 mixed |
| 17.000000 | delay:1.500000 | horizon SNR=1 | 7.180e-7 m | 7.320e-7 m | 3.082e-7 m | 3.166e-7 m | 2.467e-7 m | 2.509e-7 m | 2.467e-7 m | 0.080000 blackman-harris |
| 17.000000 | delay:1.500000 | horizon SNR=5 | 3.247e-7 m | 3.304e-7 m | 1.346e-7 m | 1.386e-7 m | 1.078e-7 m | 1.096e-7 m | 1.078e-7 m | 0.080000 blackman-harris |
| 17.000000 | delay:1.500000 | buffer SNR=1 | 8.706e-6 m | 7.716e-6 m | 8.706e-6 m | 7.716e-6 m | 8.706e-6 m | 7.716e-6 m | 7.716e-6 m | 0.050000 mixed |
| 17.000000 | delay:1.500000 | buffer SNR=5 | 4.041e-6 m | 3.562e-6 m | 4.041e-6 m | 3.562e-6 m | 4.041e-6 m | 3.562e-6 m | 3.562e-6 m | 0.050000 mixed |
| 17.000000 | delay:2.000000 | horizon SNR=1 | 5.026e-7 m | 5.166e-7 m | 2.749e-7 m | 2.833e-7 m | 2.286e-7 m | 2.332e-7 m | 2.286e-7 m | 0.080000 blackman-harris |
| 17.000000 | delay:2.000000 | horizon SNR=5 | 2.241e-7 m | 2.300e-7 m | 1.210e-7 m | 1.248e-7 m | 1.005e-7 m | 1.024e-7 m | 1.005e-7 m | 0.080000 blackman-harris |
| 17.000000 | delay:2.000000 | buffer SNR=1 | 2.835e-6 m | 3.075e-6 m | 2.835e-6 m | 3.075e-6 m | 2.835e-6 m | 3.075e-6 m | 2.835e-6 m | 0.050000 blackman-harris |
| 17.000000 | delay:2.000000 | buffer SNR=5 | 1.227e-6 m | 1.334e-6 m | 1.227e-6 m | 1.334e-6 m | 1.227e-6 m | 1.334e-6 m | 1.227e-6 m | 0.050000 blackman-harris |
| 17.000000 | delay:3.000000 | horizon SNR=1 | 3.795e-7 m | 3.919e-7 m | 2.479e-7 m | 2.560e-7 m | 2.123e-7 m | 2.172e-7 m | 2.123e-7 m | 0.080000 blackman-harris |
| 17.000000 | delay:3.000000 | horizon SNR=5 | 1.701e-7 m | 1.756e-7 m | 1.094e-7 m | 1.131e-7 m | 9.403e-8 m | 9.597e-8 m | 9.403e-8 m | 0.080000 blackman-harris |
| 17.000000 | delay:3.000000 | buffer SNR=1 | 7.589e-7 m | 7.831e-7 m | 7.589e-7 m | 7.831e-7 m | 7.589e-7 m | 7.831e-7 m | 7.589e-7 m | 0.050000 blackman-harris |
| 17.000000 | delay:3.000000 | buffer SNR=5 | 3.371e-7 m | 3.478e-7 m | 3.371e-7 m | 3.478e-7 m | 3.371e-7 m | 3.478e-7 m | 3.371e-7 m | 0.050000 blackman-harris |
| 17.000000 | delay:4.000000 | horizon SNR=1 | 3.795e-7 m | 3.919e-7 m | 2.479e-7 m | 2.560e-7 m | 2.123e-7 m | 2.172e-7 m | 2.123e-7 m | 0.080000 blackman-harris |
| 17.000000 | delay:4.000000 | horizon SNR=5 | 1.701e-7 m | 1.756e-7 m | 1.094e-7 m | 1.131e-7 m | 9.403e-8 m | 9.597e-8 m | 9.403e-8 m | 0.080000 blackman-harris |
| 17.000000 | delay:4.000000 | buffer SNR=1 | 7.589e-7 m | 7.831e-7 m | 7.589e-7 m | 7.831e-7 m | 7.589e-7 m | 7.831e-7 m | 7.589e-7 m | 0.050000 blackman-harris |
| 17.000000 | delay:4.000000 | buffer SNR=5 | 3.371e-7 m | 3.478e-7 m | 3.371e-7 m | 3.478e-7 m | 3.371e-7 m | 3.478e-7 m | 3.371e-7 m | 0.050000 blackman-harris |
| 17.000000 | poly:1 | horizon SNR=1 | 0.003268 m | 6.354e-6 m | 4.771e-6 m | 3.030e-6 m | 1.451e-6 m | 1.854e-6 m | 1.451e-6 m | 0.080000 blackman-harris |
| 17.000000 | poly:1 | horizon SNR=5 | 0.001566 m | 2.930e-6 m | 2.160e-6 m | 1.332e-6 m | 6.353e-7 m | 8.124e-7 m | 6.353e-7 m | 0.080000 blackman-harris |
| 17.000000 | poly:1 | buffer SNR=1 | 0.009626 m | 9.639e-6 m | 0.009626 m | 9.639e-6 m | 0.009626 m | 9.639e-6 m | 9.639e-6 m | 0.050000 mixed |
| 17.000000 | poly:1 | buffer SNR=5 | 0.004099 m | 4.457e-6 m | 0.004099 m | 4.457e-6 m | 0.004099 m | 4.457e-6 m | 4.457e-6 m | 0.050000 mixed |
| 17.000000 | poly:2 | horizon SNR=1 | 0.001184 m | 4.856e-6 m | 2.756e-6 m | 2.237e-6 m | 8.148e-7 m | 9.559e-7 m | 8.148e-7 m | 0.080000 blackman-harris |
| 17.000000 | poly:2 | horizon SNR=5 | 5.148e-4 m | 2.181e-6 m | 1.187e-6 m | 9.686e-7 m | 3.533e-7 m | 4.140e-7 m | 3.533e-7 m | 0.080000 blackman-harris |
| 17.000000 | poly:2 | buffer SNR=1 | 0.007515 m | 7.598e-6 m | 0.007515 m | 7.598e-6 m | 0.007515 m | 7.598e-6 m | 7.598e-6 m | 0.050000 mixed |
| 17.000000 | poly:2 | buffer SNR=5 | 0.003187 m | 3.489e-6 m | 0.003187 m | 3.489e-6 m | 0.003187 m | 3.489e-6 m | 3.489e-6 m | 0.050000 mixed |
| 17.000000 | poly:3 | horizon SNR=1 | 3.831e-4 m | 4.099e-6 m | 1.929e-6 m | 1.855e-6 m | 6.732e-7 m | 7.373e-7 m | 6.732e-7 m | 0.080000 blackman-harris |
| 17.000000 | poly:3 | horizon SNR=5 | 1.704e-4 m | 1.819e-6 m | 8.374e-7 m | 8.061e-7 m | 2.956e-7 m | 3.235e-7 m | 2.956e-7 m | 0.080000 blackman-harris |
| 17.000000 | poly:3 | buffer SNR=1 | 0.006031 m | 6.337e-6 m | 0.006031 m | 6.337e-6 m | 0.006031 m | 6.337e-6 m | 6.337e-6 m | 0.050000 mixed |
| 17.000000 | poly:3 | buffer SNR=5 | 0.002589 m | 2.935e-6 m | 0.002589 m | 2.935e-6 m | 0.002589 m | 2.935e-6 m | 2.935e-6 m | 0.050000 mixed |
| 17.000000 | poly:4 | horizon SNR=1 | 1.385e-4 m | 3.760e-6 m | 1.373e-6 m | 1.456e-6 m | 5.434e-7 m | 5.731e-7 m | 5.434e-7 m | 0.080000 blackman-harris |
| 17.000000 | poly:4 | horizon SNR=5 | 6.164e-5 m | 1.667e-6 m | 6.018e-7 m | 6.366e-7 m | 2.421e-7 m | 2.551e-7 m | 2.421e-7 m | 0.080000 blackman-harris |
| 17.000000 | poly:4 | buffer SNR=1 | 0.004759 m | 5.901e-6 m | 0.004759 m | 5.901e-6 m | 0.004759 m | 5.901e-6 m | 5.901e-6 m | 0.050000 mixed |
| 17.000000 | poly:4 | buffer SNR=5 | 0.002106 m | 2.687e-6 m | 0.002106 m | 2.687e-6 m | 0.002106 m | 2.687e-6 m | 2.687e-6 m | 0.050000 mixed |
| 17.000000 | poly:5 | horizon SNR=1 | 5.341e-5 m | 4.066e-6 m | 9.953e-7 m | 1.124e-6 m | 4.622e-7 m | 4.731e-7 m | 4.622e-7 m | 0.080000 blackman-harris |
| 17.000000 | poly:5 | horizon SNR=5 | 2.361e-5 m | 1.814e-6 m | 4.397e-7 m | 4.925e-7 m | 2.062e-7 m | 2.108e-7 m | 2.062e-7 m | 0.080000 blackman-harris |
| 17.000000 | poly:5 | buffer SNR=1 | 0.003895 m | 6.678e-6 m | 0.003895 m | 6.678e-6 m | 0.003895 m | 6.678e-6 m | 6.678e-6 m | 0.050000 mixed |
| 17.000000 | poly:5 | buffer SNR=5 | 0.001746 m | 2.993e-6 m | 0.001746 m | 2.993e-6 m | 0.001746 m | 2.993e-6 m | 2.993e-6 m | 0.050000 mixed |
| 27.315495 | delay:1.000000 | horizon SNR=1 | 1.833e-6 m | 1.939e-6 m | 1.094e-6 m | 1.088e-6 m | 7.472e-7 m | 7.492e-7 m | 7.472e-7 m | 0.080000 blackman-harris |
| 27.315495 | delay:1.000000 | horizon SNR=5 | 8.039e-7 m | 8.553e-7 m | 4.498e-7 m | 4.481e-7 m | 3.043e-7 m | 3.049e-7 m | 3.043e-7 m | 0.080000 blackman-harris |
| 27.315495 | delay:1.000000 | buffer SNR=1 | 5.143e-5 m | 1.422e-5 m | 5.143e-5 m | 1.422e-5 m | 5.143e-5 m | 1.422e-5 m | 1.422e-5 m | 0.050000 mixed |
| 27.315495 | delay:1.000000 | buffer SNR=5 | 2.268e-5 m | 6.212e-6 m | 2.268e-5 m | 6.212e-6 m | 2.268e-5 m | 6.212e-6 m | 6.212e-6 m | 0.050000 mixed |
| 27.315495 | delay:1.500000 | horizon SNR=1 | 1.485e-6 m | 1.419e-6 m | 1.133e-6 m | 1.085e-6 m | 7.788e-7 m | 7.588e-7 m | 7.588e-7 m | 0.080000 mixed |
| 27.315495 | delay:1.500000 | horizon SNR=5 | 6.371e-7 m | 6.019e-7 m | 4.532e-7 m | 4.313e-7 m | 3.107e-7 m | 3.026e-7 m | 3.026e-7 m | 0.080000 mixed |
| 27.315495 | delay:1.500000 | buffer SNR=1 | 4.271e-6 m | 4.475e-6 m | 4.271e-6 m | 4.475e-6 m | 4.271e-6 m | 4.475e-6 m | 4.271e-6 m | 0.050000 blackman-harris |
| 27.315495 | delay:1.500000 | buffer SNR=5 | 1.993e-6 m | 2.084e-6 m | 1.993e-6 m | 2.084e-6 m | 1.993e-6 m | 2.084e-6 m | 1.993e-6 m | 0.050000 blackman-harris |
| 27.315495 | delay:2.000000 | horizon SNR=1 | 1.488e-6 m | 1.396e-6 m | 1.128e-6 m | 1.071e-6 m | 7.778e-7 m | 7.535e-7 m | 7.535e-7 m | 0.080000 mixed |
| 27.315495 | delay:2.000000 | horizon SNR=5 | 6.374e-7 m | 5.906e-7 m | 4.563e-7 m | 4.289e-7 m | 3.129e-7 m | 3.025e-7 m | 3.025e-7 m | 0.080000 mixed |
| 27.315495 | delay:2.000000 | buffer SNR=1 | 3.080e-6 m | 2.998e-6 m | 3.080e-6 m | 2.998e-6 m | 3.080e-6 m | 2.998e-6 m | 2.998e-6 m | 0.050000 mixed |
| 27.315495 | delay:2.000000 | buffer SNR=5 | 1.404e-6 m | 1.364e-6 m | 1.404e-6 m | 1.364e-6 m | 1.404e-6 m | 1.364e-6 m | 1.364e-6 m | 0.050000 mixed |
| 27.315495 | delay:3.000000 | horizon SNR=1 | 1.587e-6 m | 1.379e-6 m | 1.172e-6 m | 1.064e-6 m | 7.948e-7 m | 7.499e-7 m | 7.499e-7 m | 0.080000 mixed |
| 27.315495 | delay:3.000000 | horizon SNR=5 | 6.915e-7 m | 5.799e-7 m | 4.745e-7 m | 4.230e-7 m | 3.184e-7 m | 2.999e-7 m | 2.999e-7 m | 0.080000 mixed |
| 27.315495 | delay:3.000000 | buffer SNR=1 | 3.091e-6 m | 2.418e-6 m | 3.091e-6 m | 2.418e-6 m | 3.091e-6 m | 2.418e-6 m | 2.418e-6 m | 0.050000 mixed |
| 27.315495 | delay:3.000000 | buffer SNR=5 | 1.451e-6 m | 1.134e-6 m | 1.451e-6 m | 1.134e-6 m | 1.451e-6 m | 1.134e-6 m | 1.134e-6 m | 0.050000 mixed |
| 27.315495 | delay:4.000000 | horizon SNR=1 | 1.587e-6 m | 1.379e-6 m | 1.172e-6 m | 1.064e-6 m | 7.948e-7 m | 7.499e-7 m | 7.499e-7 m | 0.080000 mixed |
| 27.315495 | delay:4.000000 | horizon SNR=5 | 6.915e-7 m | 5.799e-7 m | 4.745e-7 m | 4.230e-7 m | 3.184e-7 m | 2.999e-7 m | 2.999e-7 m | 0.080000 mixed |
| 27.315495 | delay:4.000000 | buffer SNR=1 | 3.091e-6 m | 2.418e-6 m | 3.091e-6 m | 2.418e-6 m | 3.091e-6 m | 2.418e-6 m | 2.418e-6 m | 0.050000 mixed |
| 27.315495 | delay:4.000000 | buffer SNR=5 | 1.451e-6 m | 1.134e-6 m | 1.451e-6 m | 1.134e-6 m | 1.451e-6 m | 1.134e-6 m | 1.134e-6 m | 0.050000 mixed |
| 27.315495 | poly:1 | horizon SNR=1 | 9.570e-5 m | 1.051e-5 m | 9.552e-6 m | 5.892e-6 m | 2.994e-6 m | 3.772e-6 m | 2.994e-6 m | 0.080000 blackman-harris |
| 27.315495 | poly:1 | horizon SNR=5 | 4.252e-5 m | 4.762e-6 m | 4.282e-6 m | 2.658e-6 m | 1.373e-6 m | 1.719e-6 m | 1.373e-6 m | 0.080000 blackman-harris |
| 27.315495 | poly:1 | buffer SNR=1 | 0.014905 m | 1.682e-5 m | 0.014905 m | 1.682e-5 m | 0.014905 m | 1.682e-5 m | 1.682e-5 m | 0.050000 mixed |
| 27.315495 | poly:1 | buffer SNR=5 | 0.006837 m | 7.520e-6 m | 0.006837 m | 7.520e-6 m | 0.006837 m | 7.520e-6 m | 7.520e-6 m | 0.050000 mixed |
| 27.315495 | poly:2 | horizon SNR=1 | 4.314e-5 m | 6.936e-6 m | 4.848e-6 m | 4.002e-6 m | 1.576e-6 m | 1.804e-6 m | 1.576e-6 m | 0.080000 blackman-harris |
| 27.315495 | poly:2 | horizon SNR=5 | 1.883e-5 m | 3.141e-6 m | 2.180e-6 m | 1.826e-6 m | 7.078e-7 m | 8.260e-7 m | 7.078e-7 m | 0.080000 blackman-harris |
| 27.315495 | poly:2 | buffer SNR=1 | 0.009416 m | 1.148e-5 m | 0.009416 m | 1.148e-5 m | 0.009416 m | 1.148e-5 m | 1.148e-5 m | 0.050000 mixed |
| 27.315495 | poly:2 | buffer SNR=5 | 0.004079 m | 5.150e-6 m | 0.004079 m | 5.150e-6 m | 0.004079 m | 5.150e-6 m | 5.150e-6 m | 0.050000 mixed |
| 27.315495 | poly:3 | horizon SNR=1 | 2.387e-5 m | 6.114e-6 m | 3.443e-6 m | 3.386e-6 m | 1.257e-6 m | 1.383e-6 m | 1.257e-6 m | 0.080000 blackman-harris |
| 27.315495 | poly:3 | horizon SNR=5 | 1.090e-5 m | 2.758e-6 m | 1.544e-6 m | 1.530e-6 m | 5.542e-7 m | 6.134e-7 m | 5.542e-7 m | 0.080000 blackman-harris |
| 27.315495 | poly:3 | buffer SNR=1 | 0.007004 m | 1.033e-5 m | 0.007004 m | 1.033e-5 m | 0.007004 m | 1.033e-5 m | 1.033e-5 m | 0.050000 mixed |
| 27.315495 | poly:3 | buffer SNR=5 | 0.002936 m | 4.663e-6 m | 0.002936 m | 4.663e-6 m | 0.002936 m | 4.663e-6 m | 4.663e-6 m | 0.050000 mixed |
| 27.315495 | poly:4 | horizon SNR=1 | 1.323e-5 m | 5.170e-6 m | 2.559e-6 m | 2.683e-6 m | 1.076e-6 m | 1.128e-6 m | 1.076e-6 m | 0.080000 blackman-harris |
| 27.315495 | poly:4 | horizon SNR=5 | 5.923e-6 m | 2.331e-6 m | 1.152e-6 m | 1.216e-6 m | 4.592e-7 m | 4.833e-7 m | 4.592e-7 m | 0.080000 blackman-harris |
| 27.315495 | poly:4 | buffer SNR=1 | 0.004140 m | 8.869e-6 m | 0.004140 m | 8.869e-6 m | 0.004140 m | 8.869e-6 m | 8.869e-6 m | 0.050000 mixed |
| 27.315495 | poly:4 | buffer SNR=5 | 0.001822 m | 4.015e-6 m | 0.001822 m | 4.015e-6 m | 0.001822 m | 4.015e-6 m | 4.015e-6 m | 0.050000 mixed |
| 27.315495 | poly:5 | horizon SNR=1 | 8.948e-6 m | 4.888e-6 m | 2.111e-6 m | 2.259e-6 m | 9.890e-7 m | 1.020e-6 m | 9.890e-7 m | 0.080000 blackman-harris |
| 27.315495 | poly:5 | horizon SNR=5 | 3.943e-6 m | 2.204e-6 m | 9.685e-7 m | 1.041e-6 m | 4.197e-7 m | 4.329e-7 m | 4.197e-7 m | 0.080000 blackman-harris |
| 27.315495 | poly:5 | buffer SNR=1 | 0.003178 m | 8.817e-6 m | 0.003178 m | 8.817e-6 m | 0.003178 m | 8.817e-6 m | 8.817e-6 m | 0.050000 mixed |
| 27.315495 | poly:5 | buffer SNR=5 | 0.001415 m | 3.974e-6 m | 0.001415 m | 3.974e-6 m | 0.001415 m | 3.974e-6 m | 3.974e-6 m | 0.050000 mixed |
| 50.000000 | delay:1.000000 | horizon SNR=1 | 9.285e-7 m | 1.023e-6 m | 5.818e-7 m | 5.710e-7 m | 5.818e-7 m | 5.710e-7 m | 5.710e-7 m | 0.065000 mixed |
| 50.000000 | delay:1.000000 | horizon SNR=5 | 3.948e-7 m | 4.362e-7 m | 2.526e-7 m | 2.483e-7 m | 2.526e-7 m | 2.483e-7 m | 2.483e-7 m | 0.065000 mixed |
| 50.000000 | delay:1.000000 | buffer SNR=1 | 1.926e-6 m | 2.167e-6 m | 1.922e-6 m | 2.155e-6 m | 1.922e-6 m | 2.155e-6 m | 1.922e-6 m | 0.065000 blackman-harris |
| 50.000000 | delay:1.000000 | buffer SNR=5 | 9.266e-7 m | 1.055e-6 m | 9.243e-7 m | 1.049e-6 m | 9.243e-7 m | 1.049e-6 m | 9.243e-7 m | 0.065000 blackman-harris |
| 50.000000 | delay:1.500000 | horizon SNR=1 | 6.104e-7 m | 6.271e-7 m | 4.327e-7 m | 4.290e-7 m | 4.327e-7 m | 4.290e-7 m | 4.290e-7 m | 0.065000 mixed |
| 50.000000 | delay:1.500000 | horizon SNR=5 | 2.606e-7 m | 2.665e-7 m | 1.930e-7 m | 1.915e-7 m | 1.930e-7 m | 1.915e-7 m | 1.915e-7 m | 0.065000 mixed |
| 50.000000 | delay:1.500000 | buffer SNR=1 | 1.240e-6 m | 1.303e-6 m | 1.217e-6 m | 1.282e-6 m | 1.217e-6 m | 1.282e-6 m | 1.217e-6 m | 0.065000 blackman-harris |
| 50.000000 | delay:1.500000 | buffer SNR=5 | 5.445e-7 m | 5.769e-7 m | 5.323e-7 m | 5.657e-7 m | 5.323e-7 m | 5.657e-7 m | 5.323e-7 m | 0.065000 blackman-harris |
| 50.000000 | delay:2.000000 | horizon SNR=1 | 6.098e-7 m | 5.985e-7 m | 4.299e-7 m | 4.186e-7 m | 4.299e-7 m | 4.186e-7 m | 4.186e-7 m | 0.065000 mixed |
| 50.000000 | delay:2.000000 | horizon SNR=5 | 2.632e-7 m | 2.579e-7 m | 1.913e-7 m | 1.868e-7 m | 1.913e-7 m | 1.868e-7 m | 1.868e-7 m | 0.065000 mixed |
| 50.000000 | delay:2.000000 | buffer SNR=1 | 1.143e-6 m | 1.128e-6 m | 1.040e-6 m | 1.045e-6 m | 1.040e-6 m | 1.045e-6 m | 1.040e-6 m | 0.065000 blackman-harris |
| 50.000000 | delay:2.000000 | buffer SNR=5 | 5.049e-7 m | 4.945e-7 m | 4.478e-7 m | 4.489e-7 m | 4.478e-7 m | 4.489e-7 m | 4.478e-7 m | 0.065000 blackman-harris |
| 50.000000 | delay:3.000000 | horizon SNR=1 | 6.597e-7 m | 6.471e-7 m | 4.494e-7 m | 4.301e-7 m | 4.494e-7 m | 4.301e-7 m | 4.301e-7 m | 0.065000 mixed |
| 50.000000 | delay:3.000000 | horizon SNR=5 | 2.851e-7 m | 2.785e-7 m | 1.989e-7 m | 1.911e-7 m | 1.989e-7 m | 1.911e-7 m | 1.911e-7 m | 0.065000 mixed |
| 50.000000 | delay:3.000000 | buffer SNR=1 | 1.256e-6 m | 1.234e-6 m | 1.129e-6 m | 1.092e-6 m | 1.129e-6 m | 1.092e-6 m | 1.092e-6 m | 0.065000 mixed |
| 50.000000 | delay:3.000000 | buffer SNR=5 | 5.733e-7 m | 5.571e-7 m | 5.014e-7 m | 4.773e-7 m | 5.014e-7 m | 4.773e-7 m | 4.773e-7 m | 0.065000 mixed |
| 50.000000 | delay:4.000000 | horizon SNR=1 | 6.599e-7 m | 6.481e-7 m | 4.553e-7 m | 4.361e-7 m | 4.553e-7 m | 4.361e-7 m | 4.361e-7 m | 0.065000 mixed |
| 50.000000 | delay:4.000000 | horizon SNR=5 | 2.851e-7 m | 2.789e-7 m | 2.013e-7 m | 1.936e-7 m | 2.013e-7 m | 1.936e-7 m | 1.936e-7 m | 0.065000 mixed |
| 50.000000 | delay:4.000000 | buffer SNR=1 | 1.256e-6 m | 1.235e-6 m | 1.162e-6 m | 1.126e-6 m | 1.162e-6 m | 1.126e-6 m | 1.126e-6 m | 0.065000 mixed |
| 50.000000 | delay:4.000000 | buffer SNR=5 | 5.732e-7 m | 5.579e-7 m | 5.208e-7 m | 4.969e-7 m | 5.208e-7 m | 4.969e-7 m | 4.969e-7 m | 0.065000 mixed |
| 50.000000 | poly:1 | horizon SNR=1 | 3.239e-6 m | 4.608e-6 m | 2.263e-6 m | 2.067e-6 m | 2.263e-6 m | 2.067e-6 m | 2.067e-6 m | 0.065000 mixed |
| 50.000000 | poly:1 | horizon SNR=5 | 1.593e-6 m | 2.061e-6 m | 1.133e-6 m | 1.035e-6 m | 1.133e-6 m | 1.035e-6 m | 1.035e-6 m | 0.065000 mixed |
| 50.000000 | poly:1 | buffer SNR=1 | 8.889e-6 m | 1.051e-5 m | 8.887e-6 m | 1.005e-5 m | 8.887e-6 m | 1.005e-5 m | 8.887e-6 m | 0.065000 blackman-harris |
| 50.000000 | poly:1 | buffer SNR=5 | 3.501e-6 m | 4.191e-6 m | 3.500e-6 m | 3.988e-6 m | 3.500e-6 m | 3.988e-6 m | 3.500e-6 m | 0.065000 blackman-harris |
| 50.000000 | poly:2 | horizon SNR=1 | 1.661e-6 m | 1.947e-6 m | 9.677e-7 m | 9.301e-7 m | 9.677e-7 m | 9.301e-7 m | 9.301e-7 m | 0.065000 mixed |
| 50.000000 | poly:2 | horizon SNR=5 | 7.710e-7 m | 9.256e-7 m | 4.154e-7 m | 3.991e-7 m | 4.154e-7 m | 3.991e-7 m | 3.991e-7 m | 0.065000 mixed |
| 50.000000 | poly:2 | buffer SNR=1 | 3.770e-6 m | 4.660e-6 m | 3.768e-6 m | 4.540e-6 m | 3.768e-6 m | 4.540e-6 m | 3.768e-6 m | 0.065000 blackman-harris |
| 50.000000 | poly:2 | buffer SNR=5 | 1.742e-6 m | 2.083e-6 m | 1.742e-6 m | 2.038e-6 m | 1.742e-6 m | 2.038e-6 m | 1.742e-6 m | 0.050000 blackman-harris |
| 50.000000 | poly:3 | horizon SNR=1 | 1.266e-6 m | 1.432e-6 m | 7.954e-7 m | 7.671e-7 m | 7.954e-7 m | 7.671e-7 m | 7.671e-7 m | 0.065000 mixed |
| 50.000000 | poly:3 | horizon SNR=5 | 5.650e-7 m | 6.538e-7 m | 3.405e-7 m | 3.283e-7 m | 3.405e-7 m | 3.283e-7 m | 3.283e-7 m | 0.065000 mixed |
| 50.000000 | poly:3 | buffer SNR=1 | 2.671e-6 m | 3.147e-6 m | 2.669e-6 m | 3.110e-6 m | 2.669e-6 m | 3.110e-6 m | 2.669e-6 m | 0.065000 blackman-harris |
| 50.000000 | poly:3 | buffer SNR=5 | 1.308e-6 m | 1.526e-6 m | 1.307e-6 m | 1.511e-6 m | 1.307e-6 m | 1.511e-6 m | 1.307e-6 m | 0.065000 blackman-harris |
| 50.000000 | poly:4 | horizon SNR=1 | 7.959e-7 m | 8.459e-7 m | 5.084e-7 m | 5.010e-7 m | 5.084e-7 m | 5.010e-7 m | 5.010e-7 m | 0.065000 mixed |
| 50.000000 | poly:4 | horizon SNR=5 | 3.322e-7 m | 3.518e-7 m | 2.228e-7 m | 2.200e-7 m | 2.228e-7 m | 2.200e-7 m | 2.200e-7 m | 0.065000 mixed |
| 50.000000 | poly:4 | buffer SNR=1 | 1.674e-6 m | 1.842e-6 m | 1.670e-6 m | 1.829e-6 m | 1.670e-6 m | 1.829e-6 m | 1.670e-6 m | 0.065000 blackman-harris |
| 50.000000 | poly:4 | buffer SNR=5 | 7.739e-7 m | 8.641e-7 m | 7.714e-7 m | 8.567e-7 m | 7.714e-7 m | 8.567e-7 m | 7.714e-7 m | 0.065000 blackman-harris |
| 50.000000 | poly:5 | horizon SNR=1 | 7.416e-7 m | 7.722e-7 m | 4.894e-7 m | 4.815e-7 m | 4.894e-7 m | 4.815e-7 m | 4.815e-7 m | 0.065000 mixed |
| 50.000000 | poly:5 | horizon SNR=5 | 3.118e-7 m | 3.236e-7 m | 2.159e-7 m | 2.128e-7 m | 2.159e-7 m | 2.128e-7 m | 2.128e-7 m | 0.065000 mixed |
| 50.000000 | poly:5 | buffer SNR=1 | 1.548e-6 m | 1.669e-6 m | 1.540e-6 m | 1.657e-6 m | 1.540e-6 m | 1.657e-6 m | 1.540e-6 m | 0.065000 blackman-harris |
| 50.000000 | poly:5 | buffer SNR=5 | 7.073e-7 m | 7.708e-7 m | 7.030e-7 m | 7.646e-7 m | 7.030e-7 m | 7.646e-7 m | 7.030e-7 m | 0.065000 blackman-harris |

## Unsmoothed shell sensitivity

The unsmoothed allowance on the same six-point grid (calculated). The ratio is the conservative allowance divided by the original PR #24 allowance. A ratio below 1 means the conservative shell is tighter than the published foreground-wedge value. Any material shift will be carried into the Phase-1 rollup later. This study does not edit the foreground-wedge results.

| Frequency (MHz) | Budget | 0.050000 BH | 0.050000 mixed | 0.065000 BH | 0.065000 mixed | 0.080000 BH | 0.080000 mixed | Conservative minimum | Limiting grid point | Conservative / PR #24 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | horizon SNR=1 | 1.496e-8 m | 1.521e-8 m | 1.311e-8 m | 1.335e-8 m | 1.148e-8 m | 1.171e-8 m | 1.148e-8 m | 0.080000 blackman-harris | 7.671e-1 |
| 5.000000 | horizon SNR=5 | 6.193e-9 m | 6.298e-9 m | 5.510e-9 m | 5.612e-9 m | 4.910e-9 m | 5.005e-9 m | 4.910e-9 m | 0.080000 blackman-harris | 7.928e-1 |
| 5.000000 | buffer SNR=1 | 2.108e-8 m | 2.142e-8 m | 2.108e-8 m | 2.142e-8 m | 2.108e-8 m | 2.142e-8 m | 2.108e-8 m | 0.050000 blackman-harris | 1.000e0 |
| 5.000000 | buffer SNR=5 | 8.468e-9 m | 8.609e-9 m | 8.468e-9 m | 8.609e-9 m | 8.468e-9 m | 8.609e-9 m | 8.468e-9 m | 0.050000 blackman-harris | 1.000e0 |
| 17.000000 | horizon SNR=1 | 3.795e-7 m | 3.919e-7 m | 2.479e-7 m | 2.560e-7 m | 2.123e-7 m | 2.172e-7 m | 2.123e-7 m | 0.080000 blackman-harris | 5.596e-1 |
| 17.000000 | horizon SNR=5 | 1.701e-7 m | 1.756e-7 m | 1.094e-7 m | 1.131e-7 m | 9.403e-8 m | 9.597e-8 m | 9.403e-8 m | 0.080000 blackman-harris | 5.529e-1 |
| 17.000000 | buffer SNR=1 | 7.589e-7 m | 7.831e-7 m | 7.589e-7 m | 7.831e-7 m | 7.589e-7 m | 7.831e-7 m | 7.589e-7 m | 0.050000 blackman-harris | 1.000e0 |
| 17.000000 | buffer SNR=5 | 3.371e-7 m | 3.478e-7 m | 3.371e-7 m | 3.478e-7 m | 3.371e-7 m | 3.478e-7 m | 3.371e-7 m | 0.050000 blackman-harris | 1.000e0 |
| 27.315495 | horizon SNR=1 | 1.587e-6 m | 1.379e-6 m | 1.172e-6 m | 1.064e-6 m | 7.948e-7 m | 7.499e-7 m | 7.499e-7 m | 0.080000 mixed | 4.724e-1 |
| 27.315495 | horizon SNR=5 | 6.915e-7 m | 5.799e-7 m | 4.745e-7 m | 4.230e-7 m | 3.184e-7 m | 2.999e-7 m | 2.999e-7 m | 0.080000 mixed | 4.337e-1 |
| 27.315495 | buffer SNR=1 | 3.091e-6 m | 2.418e-6 m | 3.091e-6 m | 2.418e-6 m | 3.091e-6 m | 2.418e-6 m | 2.418e-6 m | 0.050000 mixed | 7.823e-1 |
| 27.315495 | buffer SNR=5 | 1.451e-6 m | 1.134e-6 m | 1.451e-6 m | 1.134e-6 m | 1.451e-6 m | 1.134e-6 m | 1.134e-6 m | 0.050000 mixed | 7.811e-1 |
| 50.000000 | horizon SNR=1 | 6.599e-7 m | 6.478e-7 m | 4.552e-7 m | 4.361e-7 m | 4.552e-7 m | 4.361e-7 m | 4.361e-7 m | 0.065000 mixed | 6.608e-1 |
| 50.000000 | horizon SNR=5 | 2.851e-7 m | 2.787e-7 m | 2.013e-7 m | 1.936e-7 m | 2.013e-7 m | 1.936e-7 m | 1.936e-7 m | 0.065000 mixed | 6.790e-1 |
| 50.000000 | buffer SNR=1 | 1.256e-6 m | 1.235e-6 m | 1.161e-6 m | 1.126e-6 m | 1.161e-6 m | 1.126e-6 m | 1.126e-6 m | 0.065000 mixed | 8.964e-1 |
| 50.000000 | buffer SNR=5 | 5.732e-7 m | 5.577e-7 m | 5.203e-7 m | 4.967e-7 m | 5.203e-7 m | 4.967e-7 m | 4.967e-7 m | 0.065000 mixed | 8.666e-1 |

## Nominal unsmoothed allowances (half-width 0.05, Blackman-Harris)

These allowances use only the original foreground-wedge sigma grid. They are the PR #24 chromatic budgets (calculated). This table is the nominal reference at half-width 0.05 Mpc^-1 with the Blackman-Harris window. It is not the headline.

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

## Nominal smoothed allowances (half-width 0.05, Blackman-Harris)

Nominal reference at half-width 0.05 Mpc^-1 with the Blackman-Harris window, four-source budget sky (calculated). The headline is the conservative minimum in the sensitivity table above. Status above means the ratio stays under the target through the largest computed sigma, 1.000000 m. Status below means the ratio already exceeds the target at the smallest computed sigma. The allowance is not extrapolated past the grid. A non-monotonic sigma series uses the first upward crossing.

| Frequency (MHz) | Method | Budget | Status | Allowable sigma_u | Monotone in sigma |
| --- | --- | --- | --- | --- | --- |
| 5.000000 | delay:1.000000 | horizon SNR=1 | inside | 8.662e-7 m | yes |
| 5.000000 | delay:1.000000 | horizon SNR=5 | inside | 3.904e-7 m | yes |
| 5.000000 | delay:1.000000 | buffer SNR=1 | inside | 7.362e-4 m | yes |
| 5.000000 | delay:1.000000 | buffer SNR=5 | inside | 3.314e-4 m | yes |
| 5.000000 | delay:1.500000 | horizon SNR=1 | inside | 1.590e-7 m | yes |
| 5.000000 | delay:1.500000 | horizon SNR=5 | inside | 7.282e-8 m | yes |
| 5.000000 | delay:1.500000 | buffer SNR=1 | inside | 1.523e-4 m | yes |
| 5.000000 | delay:1.500000 | buffer SNR=5 | inside | 6.555e-5 m | yes |
| 5.000000 | delay:2.000000 | horizon SNR=1 | inside | 6.305e-8 m | yes |
| 5.000000 | delay:2.000000 | horizon SNR=5 | inside | 2.801e-8 m | yes |
| 5.000000 | delay:2.000000 | buffer SNR=1 | inside | 2.176e-6 m | yes |
| 5.000000 | delay:2.000000 | buffer SNR=5 | inside | 9.492e-7 m | yes |
| 5.000000 | delay:3.000000 | horizon SNR=1 | inside | 2.706e-8 m | yes |
| 5.000000 | delay:3.000000 | horizon SNR=5 | inside | 1.137e-8 m | yes |
| 5.000000 | delay:3.000000 | buffer SNR=1 | inside | 1.007e-7 m | yes |
| 5.000000 | delay:3.000000 | buffer SNR=5 | inside | 4.550e-8 m | yes |
| 5.000000 | delay:4.000000 | horizon SNR=1 | inside | 2.166e-8 m | yes |
| 5.000000 | delay:4.000000 | horizon SNR=5 | inside | 9.016e-9 m | yes |
| 5.000000 | delay:4.000000 | buffer SNR=1 | inside | 5.136e-8 m | yes |
| 5.000000 | delay:4.000000 | buffer SNR=5 | inside | 2.336e-8 m | yes |
| 5.000000 | poly:1 | horizon SNR=1 | inside | 9.472e-6 m | yes |
| 5.000000 | poly:1 | horizon SNR=5 | inside | 4.141e-6 m | yes |
| 5.000000 | poly:1 | buffer SNR=1 | inside | 5.559e-4 m | yes |
| 5.000000 | poly:1 | buffer SNR=5 | inside | 2.551e-4 m | yes |
| 5.000000 | poly:2 | horizon SNR=1 | inside | 3.591e-6 m | yes |
| 5.000000 | poly:2 | horizon SNR=5 | inside | 1.592e-6 m | yes |
| 5.000000 | poly:2 | buffer SNR=1 | inside | 4.158e-4 m | yes |
| 5.000000 | poly:2 | buffer SNR=5 | inside | 1.867e-4 m | yes |
| 5.000000 | poly:3 | horizon SNR=1 | inside | 1.352e-6 m | yes |
| 5.000000 | poly:3 | horizon SNR=5 | inside | 6.068e-7 m | yes |
| 5.000000 | poly:3 | buffer SNR=1 | inside | 2.887e-4 m | yes |
| 5.000000 | poly:3 | buffer SNR=5 | inside | 1.266e-4 m | yes |
| 5.000000 | poly:4 | horizon SNR=1 | inside | 6.905e-7 m | yes |
| 5.000000 | poly:4 | horizon SNR=5 | inside | 3.020e-7 m | yes |
| 5.000000 | poly:4 | buffer SNR=1 | inside | 1.746e-4 m | yes |
| 5.000000 | poly:4 | buffer SNR=5 | inside | 7.426e-5 m | yes |
| 5.000000 | poly:5 | horizon SNR=1 | inside | 3.507e-7 m | yes |
| 5.000000 | poly:5 | horizon SNR=5 | inside | 1.639e-7 m | yes |
| 5.000000 | poly:5 | buffer SNR=1 | inside | 1.167e-4 m | yes |
| 5.000000 | poly:5 | buffer SNR=5 | inside | 4.975e-5 m | yes |
| 17.000000 | delay:1.000000 | horizon SNR=1 | inside | 2.485e-6 m | yes |
| 17.000000 | delay:1.000000 | horizon SNR=5 | inside | 1.077e-6 m | yes |
| 17.000000 | delay:1.000000 | buffer SNR=1 | inside | 0.001500 m | yes |
| 17.000000 | delay:1.000000 | buffer SNR=5 | inside | 6.786e-4 m | yes |
| 17.000000 | delay:1.500000 | horizon SNR=1 | inside | 7.180e-7 m | yes |
| 17.000000 | delay:1.500000 | horizon SNR=5 | inside | 3.247e-7 m | yes |
| 17.000000 | delay:1.500000 | buffer SNR=1 | inside | 8.706e-6 m | yes |
| 17.000000 | delay:1.500000 | buffer SNR=5 | inside | 4.041e-6 m | yes |
| 17.000000 | delay:2.000000 | horizon SNR=1 | inside | 5.026e-7 m | yes |
| 17.000000 | delay:2.000000 | horizon SNR=5 | inside | 2.241e-7 m | yes |
| 17.000000 | delay:2.000000 | buffer SNR=1 | inside | 2.835e-6 m | yes |
| 17.000000 | delay:2.000000 | buffer SNR=5 | inside | 1.227e-6 m | yes |
| 17.000000 | delay:3.000000 | horizon SNR=1 | inside | 3.795e-7 m | yes |
| 17.000000 | delay:3.000000 | horizon SNR=5 | inside | 1.701e-7 m | yes |
| 17.000000 | delay:3.000000 | buffer SNR=1 | inside | 7.589e-7 m | yes |
| 17.000000 | delay:3.000000 | buffer SNR=5 | inside | 3.371e-7 m | yes |
| 17.000000 | delay:4.000000 | horizon SNR=1 | inside | 3.795e-7 m | yes |
| 17.000000 | delay:4.000000 | horizon SNR=5 | inside | 1.701e-7 m | yes |
| 17.000000 | delay:4.000000 | buffer SNR=1 | inside | 7.589e-7 m | yes |
| 17.000000 | delay:4.000000 | buffer SNR=5 | inside | 3.371e-7 m | yes |
| 17.000000 | poly:1 | horizon SNR=1 | inside | 0.003268 m | yes |
| 17.000000 | poly:1 | horizon SNR=5 | inside | 0.001566 m | yes |
| 17.000000 | poly:1 | buffer SNR=1 | inside | 0.009626 m | yes |
| 17.000000 | poly:1 | buffer SNR=5 | inside | 0.004099 m | yes |
| 17.000000 | poly:2 | horizon SNR=1 | inside | 0.001184 m | yes |
| 17.000000 | poly:2 | horizon SNR=5 | inside | 5.148e-4 m | yes |
| 17.000000 | poly:2 | buffer SNR=1 | inside | 0.007515 m | yes |
| 17.000000 | poly:2 | buffer SNR=5 | inside | 0.003187 m | yes |
| 17.000000 | poly:3 | horizon SNR=1 | inside | 3.831e-4 m | yes |
| 17.000000 | poly:3 | horizon SNR=5 | inside | 1.704e-4 m | yes |
| 17.000000 | poly:3 | buffer SNR=1 | inside | 0.006031 m | yes |
| 17.000000 | poly:3 | buffer SNR=5 | inside | 0.002589 m | yes |
| 17.000000 | poly:4 | horizon SNR=1 | inside | 1.385e-4 m | yes |
| 17.000000 | poly:4 | horizon SNR=5 | inside | 6.164e-5 m | yes |
| 17.000000 | poly:4 | buffer SNR=1 | inside | 0.004759 m | yes |
| 17.000000 | poly:4 | buffer SNR=5 | inside | 0.002106 m | yes |
| 17.000000 | poly:5 | horizon SNR=1 | inside | 5.341e-5 m | yes |
| 17.000000 | poly:5 | horizon SNR=5 | inside | 2.361e-5 m | yes |
| 17.000000 | poly:5 | buffer SNR=1 | inside | 0.003895 m | yes |
| 17.000000 | poly:5 | buffer SNR=5 | inside | 0.001746 m | yes |
| 27.315495 | delay:1.000000 | horizon SNR=1 | inside | 1.833e-6 m | yes |
| 27.315495 | delay:1.000000 | horizon SNR=5 | inside | 8.039e-7 m | yes |
| 27.315495 | delay:1.000000 | buffer SNR=1 | inside | 5.143e-5 m | yes |
| 27.315495 | delay:1.000000 | buffer SNR=5 | inside | 2.268e-5 m | yes |
| 27.315495 | delay:1.500000 | horizon SNR=1 | inside | 1.485e-6 m | yes |
| 27.315495 | delay:1.500000 | horizon SNR=5 | inside | 6.371e-7 m | yes |
| 27.315495 | delay:1.500000 | buffer SNR=1 | inside | 4.271e-6 m | yes |
| 27.315495 | delay:1.500000 | buffer SNR=5 | inside | 1.993e-6 m | yes |
| 27.315495 | delay:2.000000 | horizon SNR=1 | inside | 1.488e-6 m | yes |
| 27.315495 | delay:2.000000 | horizon SNR=5 | inside | 6.374e-7 m | yes |
| 27.315495 | delay:2.000000 | buffer SNR=1 | inside | 3.080e-6 m | yes |
| 27.315495 | delay:2.000000 | buffer SNR=5 | inside | 1.404e-6 m | yes |
| 27.315495 | delay:3.000000 | horizon SNR=1 | inside | 1.587e-6 m | yes |
| 27.315495 | delay:3.000000 | horizon SNR=5 | inside | 6.915e-7 m | yes |
| 27.315495 | delay:3.000000 | buffer SNR=1 | inside | 3.091e-6 m | yes |
| 27.315495 | delay:3.000000 | buffer SNR=5 | inside | 1.451e-6 m | yes |
| 27.315495 | delay:4.000000 | horizon SNR=1 | inside | 1.587e-6 m | yes |
| 27.315495 | delay:4.000000 | horizon SNR=5 | inside | 6.915e-7 m | yes |
| 27.315495 | delay:4.000000 | buffer SNR=1 | inside | 3.091e-6 m | yes |
| 27.315495 | delay:4.000000 | buffer SNR=5 | inside | 1.451e-6 m | yes |
| 27.315495 | poly:1 | horizon SNR=1 | inside | 9.570e-5 m | yes |
| 27.315495 | poly:1 | horizon SNR=5 | inside | 4.252e-5 m | yes |
| 27.315495 | poly:1 | buffer SNR=1 | inside | 0.014905 m | yes |
| 27.315495 | poly:1 | buffer SNR=5 | inside | 0.006837 m | yes |
| 27.315495 | poly:2 | horizon SNR=1 | inside | 4.314e-5 m | yes |
| 27.315495 | poly:2 | horizon SNR=5 | inside | 1.883e-5 m | yes |
| 27.315495 | poly:2 | buffer SNR=1 | inside | 0.009416 m | yes |
| 27.315495 | poly:2 | buffer SNR=5 | inside | 0.004079 m | yes |
| 27.315495 | poly:3 | horizon SNR=1 | inside | 2.387e-5 m | yes |
| 27.315495 | poly:3 | horizon SNR=5 | inside | 1.090e-5 m | yes |
| 27.315495 | poly:3 | buffer SNR=1 | inside | 0.007004 m | yes |
| 27.315495 | poly:3 | buffer SNR=5 | inside | 0.002936 m | yes |
| 27.315495 | poly:4 | horizon SNR=1 | inside | 1.323e-5 m | yes |
| 27.315495 | poly:4 | horizon SNR=5 | inside | 5.923e-6 m | yes |
| 27.315495 | poly:4 | buffer SNR=1 | inside | 0.004140 m | yes |
| 27.315495 | poly:4 | buffer SNR=5 | inside | 0.001822 m | yes |
| 27.315495 | poly:5 | horizon SNR=1 | inside | 8.948e-6 m | yes |
| 27.315495 | poly:5 | horizon SNR=5 | inside | 3.943e-6 m | yes |
| 27.315495 | poly:5 | buffer SNR=1 | inside | 0.003178 m | yes |
| 27.315495 | poly:5 | buffer SNR=5 | inside | 0.001415 m | yes |
| 50.000000 | delay:1.000000 | horizon SNR=1 | inside | 9.285e-7 m | yes |
| 50.000000 | delay:1.000000 | horizon SNR=5 | inside | 3.948e-7 m | yes |
| 50.000000 | delay:1.000000 | buffer SNR=1 | inside | 1.926e-6 m | yes |
| 50.000000 | delay:1.000000 | buffer SNR=5 | inside | 9.266e-7 m | yes |
| 50.000000 | delay:1.500000 | horizon SNR=1 | inside | 6.104e-7 m | yes |
| 50.000000 | delay:1.500000 | horizon SNR=5 | inside | 2.606e-7 m | yes |
| 50.000000 | delay:1.500000 | buffer SNR=1 | inside | 1.240e-6 m | yes |
| 50.000000 | delay:1.500000 | buffer SNR=5 | inside | 5.445e-7 m | yes |
| 50.000000 | delay:2.000000 | horizon SNR=1 | inside | 6.098e-7 m | yes |
| 50.000000 | delay:2.000000 | horizon SNR=5 | inside | 2.632e-7 m | yes |
| 50.000000 | delay:2.000000 | buffer SNR=1 | inside | 1.143e-6 m | yes |
| 50.000000 | delay:2.000000 | buffer SNR=5 | inside | 5.049e-7 m | yes |
| 50.000000 | delay:3.000000 | horizon SNR=1 | inside | 6.597e-7 m | yes |
| 50.000000 | delay:3.000000 | horizon SNR=5 | inside | 2.851e-7 m | yes |
| 50.000000 | delay:3.000000 | buffer SNR=1 | inside | 1.256e-6 m | yes |
| 50.000000 | delay:3.000000 | buffer SNR=5 | inside | 5.733e-7 m | yes |
| 50.000000 | delay:4.000000 | horizon SNR=1 | inside | 6.599e-7 m | yes |
| 50.000000 | delay:4.000000 | horizon SNR=5 | inside | 2.851e-7 m | yes |
| 50.000000 | delay:4.000000 | buffer SNR=1 | inside | 1.256e-6 m | yes |
| 50.000000 | delay:4.000000 | buffer SNR=5 | inside | 5.732e-7 m | yes |
| 50.000000 | poly:1 | horizon SNR=1 | inside | 3.239e-6 m | yes |
| 50.000000 | poly:1 | horizon SNR=5 | inside | 1.593e-6 m | yes |
| 50.000000 | poly:1 | buffer SNR=1 | inside | 8.889e-6 m | yes |
| 50.000000 | poly:1 | buffer SNR=5 | inside | 3.501e-6 m | yes |
| 50.000000 | poly:2 | horizon SNR=1 | inside | 1.661e-6 m | yes |
| 50.000000 | poly:2 | horizon SNR=5 | inside | 7.710e-7 m | yes |
| 50.000000 | poly:2 | buffer SNR=1 | inside | 3.770e-6 m | yes |
| 50.000000 | poly:2 | buffer SNR=5 | inside | 1.742e-6 m | yes |
| 50.000000 | poly:3 | horizon SNR=1 | inside | 1.266e-6 m | yes |
| 50.000000 | poly:3 | horizon SNR=5 | inside | 5.650e-7 m | yes |
| 50.000000 | poly:3 | buffer SNR=1 | inside | 2.671e-6 m | yes |
| 50.000000 | poly:3 | buffer SNR=5 | inside | 1.308e-6 m | yes |
| 50.000000 | poly:4 | horizon SNR=1 | inside | 7.959e-7 m | yes |
| 50.000000 | poly:4 | horizon SNR=5 | inside | 3.322e-7 m | yes |
| 50.000000 | poly:4 | buffer SNR=1 | inside | 1.674e-6 m | yes |
| 50.000000 | poly:4 | buffer SNR=5 | inside | 7.739e-7 m | yes |
| 50.000000 | poly:5 | horizon SNR=1 | inside | 7.416e-7 m | yes |
| 50.000000 | poly:5 | horizon SNR=5 | inside | 3.118e-7 m | yes |
| 50.000000 | poly:5 | buffer SNR=1 | inside | 1.548e-6 m | yes |
| 50.000000 | poly:5 | buffer SNR=5 | inside | 7.073e-7 m | yes |

Control skies use the same smoothers. Their horizon SNR=1 allowances are calculated. They do not set the best-realistic choice.

| Frequency (MHz) | Sky | Method | Status | Horizon SNR=1 sigma_u | Monotone in sigma |
| --- | --- | --- | --- | --- | --- |
| 5.000000 | one | delay:1.000000 | inside | 1.389e-6 m | yes |
| 5.000000 | one | delay:1.500000 | inside | 5.454e-7 m | yes |
| 5.000000 | one | delay:2.000000 | inside | 3.161e-7 m | yes |
| 5.000000 | one | delay:3.000000 | inside | 3.402e-7 m | yes |
| 5.000000 | one | delay:4.000000 | inside | 3.825e-7 m | yes |
| 5.000000 | one | poly:1 | inside | 9.765e-6 m | yes |
| 5.000000 | one | poly:2 | inside | 9.765e-6 m | yes |
| 5.000000 | one | poly:3 | inside | 9.765e-6 m | yes |
| 5.000000 | one | poly:4 | inside | 9.765e-6 m | yes |
| 5.000000 | one | poly:5 | inside | 9.765e-6 m | yes |
| 5.000000 | many | delay:1.000000 | inside | 4.339e-8 m | yes |
| 5.000000 | many | delay:1.500000 | inside | 9.025e-9 m | yes |
| 5.000000 | many | delay:2.000000 | inside | 3.480e-9 m | yes |
| 5.000000 | many | delay:3.000000 | below | below 3.000e-9 m | yes |
| 5.000000 | many | delay:4.000000 | below | below 3.000e-9 m | yes |
| 5.000000 | many | poly:1 | inside | 2.306e-7 m | yes |
| 5.000000 | many | poly:2 | inside | 1.092e-7 m | yes |
| 5.000000 | many | poly:3 | inside | 5.550e-8 m | yes |
| 5.000000 | many | poly:4 | inside | 2.296e-8 m | yes |
| 5.000000 | many | poly:5 | inside | 1.366e-8 m | yes |
| 17.000000 | one | delay:1.000000 | inside | 6.856e-6 m | yes |
| 17.000000 | one | delay:1.500000 | inside | 3.870e-6 m | yes |
| 17.000000 | one | delay:2.000000 | inside | 4.121e-6 m | yes |
| 17.000000 | one | delay:3.000000 | inside | 0.001315 m | yes |
| 17.000000 | one | delay:4.000000 | inside | 0.001315 m | yes |
| 17.000000 | one | poly:1 | inside | 0.001315 m | yes |
| 17.000000 | one | poly:2 | inside | 0.001315 m | yes |
| 17.000000 | one | poly:3 | inside | 0.001315 m | yes |
| 17.000000 | one | poly:4 | inside | 0.001315 m | yes |
| 17.000000 | one | poly:5 | inside | 0.001315 m | yes |
| 17.000000 | many | delay:1.000000 | inside | 9.017e-8 m | yes |
| 17.000000 | many | delay:1.500000 | inside | 2.246e-8 m | yes |
| 17.000000 | many | delay:2.000000 | inside | 1.802e-8 m | yes |
| 17.000000 | many | delay:3.000000 | inside | 9.350e-9 m | yes |
| 17.000000 | many | delay:4.000000 | inside | 9.350e-9 m | yes |
| 17.000000 | many | poly:1 | inside | 2.373e-5 m | yes |
| 17.000000 | many | poly:2 | inside | 5.328e-6 m | yes |
| 17.000000 | many | poly:3 | inside | 3.083e-6 m | yes |
| 17.000000 | many | poly:4 | inside | 1.666e-6 m | yes |
| 17.000000 | many | poly:5 | inside | 5.654e-7 m | yes |
| 27.315495 | one | delay:1.000000 | inside | 1.039e-5 m | yes |
| 27.315495 | one | delay:1.500000 | inside | 1.149e-5 m | yes |
| 27.315495 | one | delay:2.000000 | inside | 1.291e-5 m | yes |
| 27.315495 | one | delay:3.000000 | inside | 9.483e-5 m | yes |
| 27.315495 | one | delay:4.000000 | inside | 9.483e-5 m | yes |
| 27.315495 | one | poly:1 | inside | 9.483e-5 m | yes |
| 27.315495 | one | poly:2 | inside | 9.483e-5 m | yes |
| 27.315495 | one | poly:3 | inside | 9.483e-5 m | yes |
| 27.315495 | one | poly:4 | inside | 9.483e-5 m | yes |
| 27.315495 | one | poly:5 | inside | 9.483e-5 m | yes |
| 27.315495 | many | delay:1.000000 | inside | 2.610e-8 m | yes |
| 27.315495 | many | delay:1.500000 | inside | 1.756e-8 m | yes |
| 27.315495 | many | delay:2.000000 | inside | 1.819e-8 m | yes |
| 27.315495 | many | delay:3.000000 | inside | 5.843e-8 m | yes |
| 27.315495 | many | delay:4.000000 | inside | 5.843e-8 m | yes |
| 27.315495 | many | poly:1 | inside | 3.722e-7 m | yes |
| 27.315495 | many | poly:2 | inside | 1.742e-7 m | yes |
| 27.315495 | many | poly:3 | inside | 1.854e-7 m | yes |
| 27.315495 | many | poly:4 | inside | 1.832e-7 m | yes |
| 27.315495 | many | poly:5 | inside | 7.419e-8 m | yes |
| 50.000000 | one | delay:1.000000 | inside | 2.176e-5 m | yes |
| 50.000000 | one | delay:1.500000 | inside | 7.095e-5 m | yes |
| 50.000000 | one | delay:2.000000 | inside | 3.362e-5 m | yes |
| 50.000000 | one | delay:3.000000 | inside | 4.251e-5 m | yes |
| 50.000000 | one | delay:4.000000 | inside | 4.264e-5 m | yes |
| 50.000000 | one | poly:1 | inside | 4.264e-5 m | yes |
| 50.000000 | one | poly:2 | inside | 4.264e-5 m | yes |
| 50.000000 | one | poly:3 | inside | 4.264e-5 m | yes |
| 50.000000 | one | poly:4 | inside | 4.264e-5 m | yes |
| 50.000000 | one | poly:5 | inside | 4.264e-5 m | yes |
| 50.000000 | many | delay:1.000000 | inside | 1.981e-7 m | yes |
| 50.000000 | many | delay:1.500000 | inside | 9.146e-8 m | yes |
| 50.000000 | many | delay:2.000000 | inside | 7.170e-8 m | yes |
| 50.000000 | many | delay:3.000000 | inside | 7.395e-8 m | yes |
| 50.000000 | many | delay:4.000000 | inside | 7.466e-8 m | yes |
| 50.000000 | many | poly:1 | inside | 1.022e-6 m | yes |
| 50.000000 | many | poly:2 | inside | 4.704e-7 m | yes |
| 50.000000 | many | poly:3 | inside | 2.031e-7 m | yes |
| 50.000000 | many | poly:4 | inside | 2.088e-7 m | yes |
| 50.000000 | many | poly:5 | inside | 1.107e-7 m | yes |

## Cost

The summary sigma is 0.030000 m, the nearest computed smoother-grid point to 0.05 m (planning-estimate comparison point). RMS gain is the root mean square of |residual - 1| over antennas, channels, and realizations (calculated). Kept horizon and kept buffer are the mean delay power of (residual - 1) on bins with delay at or below the core horizon, and at or below the horizon plus the published buffer converted to delay, divided by the same power of the unsmoothed residual (calculated). Bias is the mean absolute fractional departure of the band-averaged gain-product amplitude from 1 (planning estimate). The flat-signal fraction is the share of that gain product's delay power beyond the core horizon (planning estimate). Mean |m|^2 is the mean squared gain-product amplitude. It is the first-order factor by which a residual gain multiplies visibility noise power (calculated). Values above 1 mean that factor increases the noise. Estimation noise gain is the smoother's mean leverage for independent per-channel gain noise, kept bins over 21 or (degree+1)/21 (calculated property; the sweep is noiseless). A value below 1 is a reduction of gain-estimation noise. Smoothing is applied to the gain solutions, not to the visibilities. The redundant solve can absorb a spectrally structured piece of the sky into the gains. This sweep does not draw a 21 cm sky, so that absorption is not quantified. The flat-signal numbers estimate only the multiplicative effect of the smoothed residual. The pre-registered cost limit is bias <= 0.010000 and flat-signal fraction <= 0.200000.

| Frequency (MHz) | Method | RMS \|r-1\| | RMS / unsmoothed | Kept horizon / unsmoothed | Kept buffer / unsmoothed | Bias | Power beyond horizon | Mean \|m\|^2 | Estimation noise gain | \|m\|^2 increases noise |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | unsmoothed | 1.157e-3 | 1.000e0 | 1.000e0 | 1.000e0 | 4.772e-4 | 1.070e-6 | 1.000e0 | 1.000e0 | no |
| 5.000000 | delay:1.000000 | 9.139e-4 | 7.897e-1 | 1.000e0 | 6.721e-1 | 4.772e-4 | 2.425e-14 | 1.000e0 | 1.429e-1 | no |
| 5.000000 | delay:1.500000 | 9.722e-4 | 8.401e-1 | 1.000e0 | 7.599e-1 | 4.772e-4 | 2.292e-7 | 1.000e0 | 2.381e-1 | no |
| 5.000000 | delay:2.000000 | 1.014e-3 | 8.764e-1 | 1.000e0 | 8.267e-1 | 4.772e-4 | 4.048e-7 | 1.000e0 | 3.333e-1 | no |
| 5.000000 | delay:3.000000 | 1.072e-3 | 9.266e-1 | 1.000e0 | 9.253e-1 | 4.772e-4 | 6.634e-7 | 1.000e0 | 5.238e-1 | no |
| 5.000000 | delay:4.000000 | 1.094e-3 | 9.454e-1 | 1.000e0 | 9.640e-1 | 4.772e-4 | 7.637e-7 | 1.000e0 | 6.190e-1 | no |
| 5.000000 | poly:1 | 9.025e-4 | 7.799e-1 | 8.953e-1 | 6.529e-1 | 4.772e-4 | 1.510e-7 | 1.000e0 | 9.524e-2 | no |
| 5.000000 | poly:2 | 9.524e-4 | 8.230e-1 | 9.939e-1 | 7.243e-1 | 4.772e-4 | 1.647e-7 | 1.000e0 | 1.429e-1 | no |
| 5.000000 | poly:3 | 1.000e-3 | 8.642e-1 | 9.951e-1 | 7.868e-1 | 4.772e-4 | 3.642e-7 | 1.000e0 | 1.905e-1 | no |
| 5.000000 | poly:4 | 1.030e-3 | 8.898e-1 | 9.944e-1 | 8.351e-1 | 4.772e-4 | 4.940e-7 | 1.000e0 | 2.381e-1 | no |
| 5.000000 | poly:5 | 1.055e-3 | 9.117e-1 | 9.988e-1 | 8.651e-1 | 4.772e-4 | 5.942e-7 | 1.000e0 | 2.857e-1 | no |
| 17.000000 | unsmoothed | 1.758e-3 | 1.000e0 | 1.000e0 | 1.000e0 | 6.658e-4 | 5.260e-7 | 1.000e0 | 1.000e0 | no |
| 17.000000 | delay:1.000000 | 1.682e-3 | 9.565e-1 | 1.000e0 | 9.204e-1 | 6.658e-4 | 3.521e-13 | 1.000e0 | 3.333e-1 | no |
| 17.000000 | delay:1.500000 | 1.728e-3 | 9.828e-1 | 1.000e0 | 9.709e-1 | 6.658e-4 | 3.155e-7 | 1.000e0 | 5.238e-1 | no |
| 17.000000 | delay:2.000000 | 1.741e-3 | 9.901e-1 | 1.000e0 | 9.853e-1 | 6.658e-4 | 4.051e-7 | 1.000e0 | 6.190e-1 | no |
| 17.000000 | delay:3.000000 | 1.758e-3 | 1.000e0 | 1.000e0 | 1.000e0 | 6.658e-4 | 5.260e-7 | 1.000e0 | 1.000e0 | no |
| 17.000000 | delay:4.000000 | 1.758e-3 | 1.000e0 | 1.000e0 | 1.000e0 | 6.658e-4 | 5.260e-7 | 1.000e0 | 1.000e0 | no |
| 17.000000 | poly:1 | 1.452e-3 | 8.260e-1 | 7.214e-1 | 6.863e-1 | 6.658e-4 | 1.534e-7 | 1.000e0 | 9.524e-2 | no |
| 17.000000 | poly:2 | 1.547e-3 | 8.796e-1 | 8.192e-1 | 7.768e-1 | 6.658e-4 | 1.563e-7 | 1.000e0 | 1.429e-1 | no |
| 17.000000 | poly:3 | 1.601e-3 | 9.105e-1 | 8.573e-1 | 8.302e-1 | 6.658e-4 | 2.847e-7 | 1.000e0 | 1.905e-1 | no |
| 17.000000 | poly:4 | 1.636e-3 | 9.307e-1 | 8.948e-1 | 8.679e-1 | 6.658e-4 | 3.045e-7 | 1.000e0 | 2.381e-1 | no |
| 17.000000 | poly:5 | 1.665e-3 | 9.468e-1 | 9.395e-1 | 8.989e-1 | 6.658e-4 | 2.314e-7 | 1.000e0 | 2.857e-1 | no |
| 27.315495 | unsmoothed | 3.515e-3 | 1.000e0 | 1.000e0 | 1.000e0 | 9.903e-4 | 3.196e-6 | 1.000e0 | 1.000e0 | no |
| 27.315495 | delay:1.000000 | 3.284e-3 | 9.342e-1 | 1.000e0 | 8.972e-1 | 9.903e-4 | 4.450e-12 | 1.000e0 | 3.333e-1 | no |
| 27.315495 | delay:1.500000 | 3.389e-3 | 9.640e-1 | 1.000e0 | 9.552e-1 | 9.903e-4 | 1.430e-6 | 1.000e0 | 5.238e-1 | no |
| 27.315495 | delay:2.000000 | 3.418e-3 | 9.724e-1 | 1.000e0 | 9.718e-1 | 9.903e-4 | 1.836e-6 | 1.000e0 | 6.190e-1 | no |
| 27.315495 | delay:3.000000 | 3.515e-3 | 1.000e0 | 1.000e0 | 1.000e0 | 9.903e-4 | 3.196e-6 | 1.000e0 | 1.000e0 | no |
| 27.315495 | delay:4.000000 | 3.515e-3 | 1.000e0 | 1.000e0 | 1.000e0 | 9.903e-4 | 3.196e-6 | 1.000e0 | 1.000e0 | no |
| 27.315495 | poly:1 | 2.878e-3 | 8.187e-1 | 7.464e-1 | 6.860e-1 | 9.903e-4 | 4.882e-7 | 1.000e0 | 9.524e-2 | no |
| 27.315495 | poly:2 | 3.060e-3 | 8.705e-1 | 8.460e-1 | 7.758e-1 | 9.903e-4 | 4.997e-7 | 1.000e0 | 1.429e-1 | no |
| 27.315495 | poly:3 | 3.147e-3 | 8.954e-1 | 8.835e-1 | 8.184e-1 | 9.903e-4 | 7.699e-7 | 1.000e0 | 1.905e-1 | no |
| 27.315495 | poly:4 | 3.226e-3 | 9.176e-1 | 9.243e-1 | 8.591e-1 | 9.903e-4 | 8.684e-7 | 1.000e0 | 2.381e-1 | no |
| 27.315495 | poly:5 | 3.261e-3 | 9.276e-1 | 9.490e-1 | 8.784e-1 | 9.903e-4 | 7.905e-7 | 1.000e0 | 2.857e-1 | no |
| 50.000000 | unsmoothed | 1.201e-2 | 1.000e0 | 1.000e0 | 1.000e0 | 3.290e-3 | 1.750e-4 | 1.000e0 | 1.000e0 | no |
| 50.000000 | delay:1.000000 | 7.876e-3 | 6.560e-1 | 1.000e0 | 6.667e-1 | 3.290e-3 | 9.825e-10 | 1.000e0 | 1.429e-1 | no |
| 50.000000 | delay:1.500000 | 8.854e-3 | 7.374e-1 | 1.000e0 | 8.446e-1 | 3.290e-3 | 3.377e-5 | 1.000e0 | 2.381e-1 | no |
| 50.000000 | delay:2.000000 | 9.623e-3 | 8.015e-1 | 1.000e0 | 1.000e0 | 3.290e-3 | 6.358e-5 | 1.000e0 | 3.333e-1 | no |
| 50.000000 | delay:3.000000 | 1.052e-2 | 8.759e-1 | 1.000e0 | 1.000e0 | 3.290e-3 | 1.019e-4 | 1.000e0 | 5.238e-1 | no |
| 50.000000 | delay:4.000000 | 1.088e-2 | 9.065e-1 | 1.000e0 | 1.000e0 | 3.290e-3 | 1.187e-4 | 1.000e0 | 6.190e-1 | no |
| 50.000000 | poly:1 | 5.936e-3 | 4.944e-1 | 4.710e-1 | 3.522e-1 | 3.290e-3 | 1.222e-5 | 1.000e0 | 9.524e-2 | no |
| 50.000000 | poly:2 | 7.271e-3 | 6.056e-1 | 7.330e-1 | 5.397e-1 | 3.290e-3 | 1.481e-5 | 1.000e0 | 1.429e-1 | no |
| 50.000000 | poly:3 | 7.765e-3 | 6.467e-1 | 8.976e-1 | 6.309e-1 | 3.290e-3 | 9.328e-6 | 1.000e0 | 1.905e-1 | no |
| 50.000000 | poly:4 | 8.452e-3 | 7.039e-1 | 9.998e-1 | 7.448e-1 | 3.290e-3 | 1.947e-5 | 1.000e0 | 2.381e-1 | no |
| 50.000000 | poly:5 | 8.754e-3 | 7.291e-1 | 1.000e0 | 7.973e-1 | 3.290e-3 | 3.005e-5 | 1.000e0 | 2.857e-1 | no |

At 0.030000 m, mean |m|^2 rounds to 1.000 at four significant figures for every listed method. At that precision the residual gain does not increase visibility noise. The estimation noise gain is separate. A value below 1 reduces gain-estimation noise. It is not multiplied by |m|^2.

The selected-allowance table uses each bracketing grid endpoint of the conservative best-realistic horizon SNR=1 choice. Those endpoints belong to the limiting shell and window. The selection itself takes the greater bias and the greater flat-signal fraction of those two endpoints (planning estimate). Kept-mode ratios compare the smoothed residual with the unsmoothed residual at the same sigma_u (calculated).

| Frequency (MHz) | Method | sigma_u (m) | RMS \|r-1\| | RMS / unsmoothed | Kept horizon / unsmoothed | Kept buffer / unsmoothed | Bias | Power beyond horizon | Mean \|m\|^2 | Estimation noise gain | \|m\|^2 increases noise |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | poly:1 | 1.000e-7 | 3.118e-9 | 7.770e-1 | 8.964e-1 | 6.477e-1 | 1.566e-9 | 1.716e-18 | 1.000e0 | 9.524e-2 | no |
| 5.000000 | poly:1 | 3.000e-7 | 9.567e-9 | 7.612e-1 | 8.997e-1 | 6.257e-1 | 5.202e-9 | 1.714e-17 | 1.000e0 | 9.524e-2 | no |
| 17.000000 | poly:1 | 1.000e-6 | 5.234e-8 | 8.372e-1 | 7.402e-1 | 7.033e-1 | 2.363e-8 | 1.860e-16 | 1.000e0 | 9.524e-2 | no |
| 17.000000 | poly:1 | 3.000e-6 | 1.478e-7 | 8.359e-1 | 7.372e-1 | 7.026e-1 | 6.871e-8 | 1.604e-15 | 1.000e0 | 9.524e-2 | no |
| 27.315495 | poly:1 | 1.000e-6 | 8.956e-8 | 8.198e-1 | 7.474e-1 | 6.924e-1 | 3.053e-8 | 4.546e-16 | 1.000e0 | 9.524e-2 | no |
| 27.315495 | poly:1 | 3.000e-6 | 2.725e-7 | 8.148e-1 | 7.357e-1 | 6.799e-1 | 9.114e-8 | 4.436e-15 | 1.000e0 | 9.524e-2 | no |
| 50.000000 | poly:1 | 1.000e-6 | 1.910e-7 | 5.076e-1 | 4.958e-1 | 3.782e-1 | 1.067e-7 | 1.243e-14 | 1.000e0 | 9.524e-2 | no |
| 50.000000 | poly:1 | 3.000e-6 | 6.566e-7 | 4.978e-1 | 4.843e-1 | 3.732e-1 | 3.403e-7 | 1.626e-13 | 1.000e0 | 9.524e-2 | no |

At the selected-allowance endpoints, mean |m|^2 rounds to 1.000 at four significant figures. At that precision the residual gain does not increase visibility noise. The estimation noise gain is the smoother's reduction of gain-estimation variance and is not multiplied by |m|^2.

## Sky-model calibration

The solve fits only antenna log-amplitudes and phases. log|V_obs / V_model| = eta_i + eta_j and arg(V_obs / V_model) = phi_i - phi_j. There is no free amplitude or phase for the 38 redundant groups. The comparison residual removes the redundant-calibration gauge: the common log-amplitude, the common phase, and the two planar phase gradients. The antenna-only phase normal matrix is degenerate only in the common phase. solve_normal sets that free variable to 0. The amplitude system is full rank. The extra amplitude and tip-tilt projections are applied after the solve so the residual sits in the same gauge as the redundant residual. V_model is the four-source sky at the nominal positions. Each source flux is multiplied by (1 + epsilon s_k) with the fixed signs +1, -1, +1, -1 (planning-estimate sweep). A common flux scale is not used. At shared positive sigmas, where the epsilon = 0 horizon-shell ratio exceeds 1.000e-6, that solve differs from redundant calibration by at most a relative 4.370e-1 (calculated). On those same points, epsilon = 0.010000 changes the epsilon = 0 ratio by at most a relative 8.100e13 (calculated). That relative change is largest at small sigma_u, where the flux error dominates placement error. Sigma = 0 is left out of the relative comparison when the epsilon = 0 ratio is at or below the floor. Sigma = 0 is the model-error floor with no placement error. If that horizon-shell ratio already exceeds 1, the catalogue error alone misses the horizon SNR=1 target and the placement allowance is below the computed grid. The positive sky-model sigmas are 1e-8, 1e-6, 1e-4, 1e-2, and 1 m. Allowances interpolate only those positive points and are not extrapolated.

| Frequency (MHz) | Epsilon | sigma_u (m) | Horizon shell ratio | Buffer shell ratio |
| --- | --- | --- | --- | --- |
| 5.000000 | 0 | 0 | 1.371e-13 | 8.898e-14 |
| 5.000000 | 0 | 1.000e-8 | 4.754e-1 | 2.646e-1 |
| 5.000000 | 0 | 1.000e-6 | 5.199e3 | 2.945e3 |
| 5.000000 | 0 | 1.000e-4 | 5.045e7 | 2.827e7 |
| 5.000000 | 0 | 0.010000 | 4.589e11 | 2.571e11 |
| 5.000000 | 0 | 1.000000 | 3.748e15 | 1.954e15 |
| 5.000000 | 1.000e-8 | 0 | 4.264e1 | 2.072e1 |
| 5.000000 | 1.000e-8 | 1.000e-8 | 4.343e1 | 2.119e1 |
| 5.000000 | 1.000e-8 | 1.000e-6 | 5.247e3 | 2.976e3 |
| 5.000000 | 1.000e-8 | 1.000e-4 | 5.045e7 | 2.827e7 |
| 5.000000 | 1.000e-8 | 0.010000 | 4.589e11 | 2.571e11 |
| 5.000000 | 1.000e-8 | 1.000000 | 3.748e15 | 1.954e15 |
| 5.000000 | 1.000e-7 | 0 | 4.264e3 | 2.072e3 |
| 5.000000 | 1.000e-7 | 1.000e-8 | 4.268e3 | 2.074e3 |
| 5.000000 | 1.000e-7 | 1.000e-6 | 9.515e3 | 5.118e3 |
| 5.000000 | 1.000e-7 | 1.000e-4 | 5.045e7 | 2.827e7 |
| 5.000000 | 1.000e-7 | 0.010000 | 4.589e11 | 2.571e11 |
| 5.000000 | 1.000e-7 | 1.000000 | 3.748e15 | 1.954e15 |
| 5.000000 | 1.000e-6 | 0 | 4.264e5 | 2.072e5 |
| 5.000000 | 1.000e-6 | 1.000e-8 | 4.265e5 | 2.072e5 |
| 5.000000 | 1.000e-6 | 1.000e-6 | 4.321e5 | 2.111e5 |
| 5.000000 | 1.000e-6 | 1.000e-4 | 5.087e7 | 2.844e7 |
| 5.000000 | 1.000e-6 | 0.010000 | 4.589e11 | 2.571e11 |
| 5.000000 | 1.000e-6 | 1.000000 | 3.748e15 | 1.954e15 |
| 5.000000 | 1.000e-5 | 0 | 4.264e7 | 2.072e7 |
| 5.000000 | 1.000e-5 | 1.000e-8 | 4.264e7 | 2.072e7 |
| 5.000000 | 1.000e-5 | 1.000e-6 | 4.265e7 | 2.073e7 |
| 5.000000 | 1.000e-5 | 1.000e-4 | 9.301e7 | 4.860e7 |
| 5.000000 | 1.000e-5 | 0.010000 | 4.587e11 | 2.569e11 |
| 5.000000 | 1.000e-5 | 1.000000 | 3.748e15 | 1.954e15 |
| 5.000000 | 1.000e-4 | 0 | 4.258e9 | 2.067e9 |
| 5.000000 | 1.000e-4 | 1.000e-8 | 4.258e9 | 2.067e9 |
| 5.000000 | 1.000e-4 | 1.000e-6 | 4.258e9 | 2.067e9 |
| 5.000000 | 1.000e-4 | 1.000e-4 | 4.308e9 | 2.092e9 |
| 5.000000 | 1.000e-4 | 0.010000 | 4.603e11 | 2.571e11 |
| 5.000000 | 1.000e-4 | 1.000000 | 3.746e15 | 1.953e15 |
| 5.000000 | 0.001000 | 0 | 4.207e11 | 2.025e11 |
| 5.000000 | 0.001000 | 1.000e-8 | 4.207e11 | 2.025e11 |
| 5.000000 | 0.001000 | 1.000e-6 | 4.207e11 | 2.025e11 |
| 5.000000 | 0.001000 | 1.000e-4 | 4.207e11 | 2.024e11 |
| 5.000000 | 0.001000 | 0.010000 | 8.509e11 | 4.387e11 |
| 5.000000 | 0.001000 | 1.000000 | 3.729e15 | 1.943e15 |
| 5.000000 | 0.010000 | 0 | 3.850e13 | 1.694e13 |
| 5.000000 | 0.010000 | 1.000e-8 | 3.850e13 | 1.694e13 |
| 5.000000 | 0.010000 | 1.000e-6 | 3.850e13 | 1.694e13 |
| 5.000000 | 0.010000 | 1.000e-4 | 3.850e13 | 1.694e13 |
| 5.000000 | 0.010000 | 0.010000 | 3.872e13 | 1.701e13 |
| 5.000000 | 0.010000 | 1.000000 | 3.613e15 | 1.871e15 |
| 17.000000 | 0 | 0 | 3.026e-16 | 1.479e-16 |
| 17.000000 | 0 | 1.000e-8 | 6.359e-4 | 1.527e-4 |
| 17.000000 | 0 | 1.000e-6 | 6.547e0 | 1.651e0 |
| 17.000000 | 0 | 1.000e-4 | 5.918e4 | 1.502e4 |
| 17.000000 | 0 | 0.010000 | 4.785e8 | 1.219e8 |
| 17.000000 | 0 | 1.000000 | 5.660e12 | 1.760e12 |
| 17.000000 | 1.000e-8 | 0 | 8.555e-3 | 2.067e-3 |
| 17.000000 | 1.000e-8 | 1.000e-8 | 9.242e-3 | 2.232e-3 |
| 17.000000 | 1.000e-8 | 1.000e-6 | 6.546e0 | 1.650e0 |
| 17.000000 | 1.000e-8 | 1.000e-4 | 5.918e4 | 1.502e4 |
| 17.000000 | 1.000e-8 | 0.010000 | 4.785e8 | 1.219e8 |
| 17.000000 | 1.000e-8 | 1.000000 | 5.660e12 | 1.760e12 |
| 17.000000 | 1.000e-7 | 0 | 8.555e-1 | 2.067e-1 |
| 17.000000 | 1.000e-7 | 1.000e-8 | 8.566e-1 | 2.070e-1 |
| 17.000000 | 1.000e-7 | 1.000e-6 | 7.310e0 | 1.826e0 |
| 17.000000 | 1.000e-7 | 1.000e-4 | 5.919e4 | 1.502e4 |
| 17.000000 | 1.000e-7 | 0.010000 | 4.785e8 | 1.219e8 |
| 17.000000 | 1.000e-7 | 1.000000 | 5.660e12 | 1.760e12 |
| 17.000000 | 1.000e-6 | 0 | 8.555e1 | 2.067e1 |
| 17.000000 | 1.000e-6 | 1.000e-8 | 8.556e1 | 2.067e1 |
| 17.000000 | 1.000e-6 | 1.000e-6 | 9.118e1 | 2.201e1 |
| 17.000000 | 1.000e-6 | 1.000e-4 | 5.936e4 | 1.507e4 |
| 17.000000 | 1.000e-6 | 0.010000 | 4.785e8 | 1.219e8 |
| 17.000000 | 1.000e-6 | 1.000000 | 5.660e12 | 1.760e12 |
| 17.000000 | 1.000e-5 | 0 | 8.556e3 | 2.068e3 |
| 17.000000 | 1.000e-5 | 1.000e-8 | 8.556e3 | 2.068e3 |
| 17.000000 | 1.000e-5 | 1.000e-6 | 8.553e3 | 2.066e3 |
| 17.000000 | 1.000e-5 | 1.000e-4 | 6.868e4 | 1.739e4 |
| 17.000000 | 1.000e-5 | 0.010000 | 4.786e8 | 1.219e8 |
| 17.000000 | 1.000e-5 | 1.000000 | 5.660e12 | 1.760e12 |
| 17.000000 | 1.000e-4 | 0 | 8.561e5 | 2.070e5 |
| 17.000000 | 1.000e-4 | 1.000e-8 | 8.561e5 | 2.070e5 |
| 17.000000 | 1.000e-4 | 1.000e-6 | 8.561e5 | 2.069e5 |
| 17.000000 | 1.000e-4 | 1.000e-4 | 9.247e5 | 2.250e5 |
| 17.000000 | 1.000e-4 | 0.010000 | 4.805e8 | 1.224e8 |
| 17.000000 | 1.000e-4 | 1.000000 | 5.660e12 | 1.760e12 |
| 17.000000 | 0.001000 | 0 | 8.621e7 | 2.092e7 |
| 17.000000 | 0.001000 | 1.000e-8 | 8.621e7 | 2.092e7 |
| 17.000000 | 0.001000 | 1.000e-6 | 8.621e7 | 2.092e7 |
| 17.000000 | 0.001000 | 1.000e-4 | 8.636e7 | 2.096e7 |
| 17.000000 | 0.001000 | 0.010000 | 5.770e8 | 1.457e8 |
| 17.000000 | 0.001000 | 1.000000 | 5.661e12 | 1.760e12 |
| 17.000000 | 0.010000 | 0 | 9.312e9 | 2.362e9 |
| 17.000000 | 0.010000 | 1.000e-8 | 9.312e9 | 2.362e9 |
| 17.000000 | 0.010000 | 1.000e-6 | 9.311e9 | 2.362e9 |
| 17.000000 | 0.010000 | 1.000e-4 | 9.312e9 | 2.363e9 |
| 17.000000 | 0.010000 | 0.010000 | 9.935e9 | 2.522e9 |
| 17.000000 | 0.010000 | 1.000000 | 5.604e12 | 1.726e12 |
| 27.315495 | 0 | 0 | 3.394e-17 | 1.835e-17 |
| 27.315495 | 0 | 1.000e-8 | 5.586e-5 | 1.472e-5 |
| 27.315495 | 0 | 1.000e-6 | 4.607e-1 | 1.211e-1 |
| 27.315495 | 0 | 1.000e-4 | 5.923e3 | 1.683e3 |
| 27.315495 | 0 | 0.010000 | 6.003e7 | 1.558e7 |
| 27.315495 | 0 | 1.000000 | 5.221e11 | 1.517e11 |
| 27.315495 | 1.000e-8 | 0 | 7.653e-4 | 2.763e-4 |
| 27.315495 | 1.000e-8 | 1.000e-8 | 8.252e-4 | 2.941e-4 |
| 27.315495 | 1.000e-8 | 1.000e-6 | 4.622e-1 | 1.215e-1 |
| 27.315495 | 1.000e-8 | 1.000e-4 | 5.923e3 | 1.683e3 |
| 27.315495 | 1.000e-8 | 0.010000 | 6.003e7 | 1.558e7 |
| 27.315495 | 1.000e-8 | 1.000000 | 5.221e11 | 1.517e11 |
| 27.315495 | 1.000e-7 | 0 | 7.653e-2 | 2.763e-2 |
| 27.315495 | 1.000e-7 | 1.000e-8 | 7.662e-2 | 2.767e-2 |
| 27.315495 | 1.000e-7 | 1.000e-6 | 5.455e-1 | 1.507e-1 |
| 27.315495 | 1.000e-7 | 1.000e-4 | 5.922e3 | 1.684e3 |
| 27.315495 | 1.000e-7 | 0.010000 | 6.003e7 | 1.558e7 |
| 27.315495 | 1.000e-7 | 1.000000 | 5.221e11 | 1.517e11 |
| 27.315495 | 1.000e-6 | 0 | 7.653e0 | 2.763e0 |
| 27.315495 | 1.000e-6 | 1.000e-8 | 7.653e0 | 2.763e0 |
| 27.315495 | 1.000e-6 | 1.000e-6 | 8.196e0 | 2.904e0 |
| 27.315495 | 1.000e-6 | 1.000e-4 | 5.915e3 | 1.689e3 |
| 27.315495 | 1.000e-6 | 0.010000 | 6.003e7 | 1.558e7 |
| 27.315495 | 1.000e-6 | 1.000000 | 5.221e11 | 1.517e11 |
| 27.315495 | 1.000e-5 | 0 | 7.653e2 | 2.763e2 |
| 27.315495 | 1.000e-5 | 1.000e-8 | 7.653e2 | 2.763e2 |
| 27.315495 | 1.000e-5 | 1.000e-6 | 7.666e2 | 2.766e2 |
| 27.315495 | 1.000e-5 | 1.000e-4 | 6.526e3 | 1.987e3 |
| 27.315495 | 1.000e-5 | 0.010000 | 6.003e7 | 1.558e7 |
| 27.315495 | 1.000e-5 | 1.000000 | 5.221e11 | 1.517e11 |
| 27.315495 | 1.000e-4 | 0 | 7.651e4 | 2.761e4 |
| 27.315495 | 1.000e-4 | 1.000e-8 | 7.651e4 | 2.761e4 |
| 27.315495 | 1.000e-4 | 1.000e-6 | 7.652e4 | 2.761e4 |
| 27.315495 | 1.000e-4 | 1.000e-4 | 8.081e4 | 2.957e4 |
| 27.315495 | 1.000e-4 | 0.010000 | 6.014e7 | 1.562e7 |
| 27.315495 | 1.000e-4 | 1.000000 | 5.221e11 | 1.517e11 |
| 27.315495 | 0.001000 | 0 | 7.637e6 | 2.745e6 |
| 27.315495 | 0.001000 | 1.000e-8 | 7.637e6 | 2.745e6 |
| 27.315495 | 0.001000 | 1.000e-6 | 7.637e6 | 2.745e6 |
| 27.315495 | 0.001000 | 1.000e-4 | 7.626e6 | 2.749e6 |
| 27.315495 | 0.001000 | 0.010000 | 6.803e7 | 1.845e7 |
| 27.315495 | 0.001000 | 1.000000 | 5.282e11 | 1.541e11 |
| 27.315495 | 0.010000 | 0 | 7.471e8 | 2.568e8 |
| 27.315495 | 0.010000 | 1.000e-8 | 7.471e8 | 2.568e8 |
| 27.315495 | 0.010000 | 1.000e-6 | 7.471e8 | 2.568e8 |
| 27.315495 | 0.010000 | 1.000e-4 | 7.469e8 | 2.568e8 |
| 27.315495 | 0.010000 | 0.010000 | 8.114e8 | 2.738e8 |
| 27.315495 | 0.010000 | 1.000000 | 5.255e11 | 1.650e11 |
| 50.000000 | 0 | 0 | 4.067e-19 | 1.340e-19 |
| 50.000000 | 0 | 1.000e-8 | 2.496e-4 | 6.543e-5 |
| 50.000000 | 0 | 1.000e-6 | 2.050e0 | 5.418e-1 |
| 50.000000 | 0 | 1.000e-4 | 2.359e4 | 6.405e3 |
| 50.000000 | 0 | 0.010000 | 2.151e8 | 5.754e7 |
| 50.000000 | 0 | 1.000000 | 3.668e11 | 9.207e10 |
| 50.000000 | 1.000e-8 | 0 | 8.620e-4 | 2.513e-4 |
| 50.000000 | 1.000e-8 | 1.000e-8 | 1.123e-3 | 3.213e-4 |
| 50.000000 | 1.000e-8 | 1.000e-6 | 2.053e0 | 5.424e-1 |
| 50.000000 | 1.000e-8 | 1.000e-4 | 2.359e4 | 6.405e3 |
| 50.000000 | 1.000e-8 | 0.010000 | 2.151e8 | 5.754e7 |
| 50.000000 | 1.000e-8 | 1.000000 | 3.668e11 | 9.207e10 |
| 50.000000 | 1.000e-7 | 0 | 8.620e-2 | 2.513e-2 |
| 50.000000 | 1.000e-7 | 1.000e-8 | 8.657e-2 | 2.524e-2 |
| 50.000000 | 1.000e-7 | 1.000e-6 | 2.157e0 | 5.702e-1 |
| 50.000000 | 1.000e-7 | 1.000e-4 | 2.359e4 | 6.405e3 |
| 50.000000 | 1.000e-7 | 0.010000 | 2.151e8 | 5.754e7 |
| 50.000000 | 1.000e-7 | 1.000000 | 3.668e11 | 9.207e10 |
| 50.000000 | 1.000e-6 | 0 | 8.620e0 | 2.513e0 |
| 50.000000 | 1.000e-6 | 1.000e-8 | 8.622e0 | 2.514e0 |
| 50.000000 | 1.000e-6 | 1.000e-6 | 1.087e1 | 3.088e0 |
| 50.000000 | 1.000e-6 | 1.000e-4 | 2.361e4 | 6.411e3 |
| 50.000000 | 1.000e-6 | 0.010000 | 2.151e8 | 5.754e7 |
| 50.000000 | 1.000e-6 | 1.000000 | 3.668e11 | 9.207e10 |
| 50.000000 | 1.000e-5 | 0 | 8.620e2 | 2.513e2 |
| 50.000000 | 1.000e-5 | 1.000e-8 | 8.620e2 | 2.513e2 |
| 50.000000 | 1.000e-5 | 1.000e-6 | 8.661e2 | 2.522e2 |
| 50.000000 | 1.000e-5 | 1.000e-4 | 2.461e4 | 6.692e3 |
| 50.000000 | 1.000e-5 | 0.010000 | 2.152e8 | 5.754e7 |
| 50.000000 | 1.000e-5 | 1.000000 | 3.668e11 | 9.207e10 |
| 50.000000 | 1.000e-4 | 0 | 8.615e4 | 2.511e4 |
| 50.000000 | 1.000e-4 | 1.000e-8 | 8.615e4 | 2.511e4 |
| 50.000000 | 1.000e-4 | 1.000e-6 | 8.618e4 | 2.512e4 |
| 50.000000 | 1.000e-4 | 1.000e-4 | 1.114e5 | 3.187e4 |
| 50.000000 | 1.000e-4 | 0.010000 | 2.154e8 | 5.759e7 |
| 50.000000 | 1.000e-4 | 1.000000 | 3.673e11 | 9.205e10 |
| 50.000000 | 0.001000 | 0 | 8.572e6 | 2.496e6 |
| 50.000000 | 0.001000 | 1.000e-8 | 8.572e6 | 2.496e6 |
| 50.000000 | 0.001000 | 1.000e-6 | 8.572e6 | 2.496e6 |
| 50.000000 | 0.001000 | 1.000e-4 | 8.612e6 | 2.506e6 |
| 50.000000 | 0.001000 | 0.010000 | 2.253e8 | 6.025e7 |
| 50.000000 | 0.001000 | 1.000000 | 3.678e11 | 9.224e10 |
| 50.000000 | 0.010000 | 0 | 8.224e8 | 2.361e8 |
| 50.000000 | 0.010000 | 1.000e-8 | 8.224e8 | 2.361e8 |
| 50.000000 | 0.010000 | 1.000e-6 | 8.224e8 | 2.361e8 |
| 50.000000 | 0.010000 | 1.000e-4 | 8.226e8 | 2.361e8 |
| 50.000000 | 0.010000 | 0.010000 | 1.055e9 | 2.971e8 |
| 50.000000 | 0.010000 | 1.000000 | 3.708e11 | 9.379e10 |

The sky-model ratio table and the allowance table below use the nominal half-width 0.050000 Mpc^-1 Blackman-Harris shell (calculated). They are not the headline. Epsilon = 0 is also evaluated on the conservative grid. That value is the survey ceiling.

| Frequency (MHz) | Epsilon | Horizon SNR=1 | Horizon SNR=5 | Buffer SNR=1 | Buffer SNR=5 |
| --- | --- | --- | --- | --- | --- |
| 5.000000 | 0 | inside 1.445e-8 m | below below 1.000e-8 m | inside 1.929e-8 m | below below 1.000e-8 m |
| 5.000000 | 1.000e-8 | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m |
| 5.000000 | 1.000e-7 | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m |
| 5.000000 | 1.000e-6 | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m |
| 5.000000 | 1.000e-5 | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m |
| 5.000000 | 1.000e-4 | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m |
| 5.000000 | 0.001000 | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m |
| 5.000000 | 0.010000 | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m |
| 17.000000 | 0 | inside 3.920e-7 m | inside 1.757e-7 m | inside 7.800e-7 m | inside 3.512e-7 m |
| 17.000000 | 1.000e-8 | inside 2.676e-7 m | inside 8.649e-8 m | inside 7.054e-7 m | inside 2.297e-7 m |
| 17.000000 | 1.000e-7 | inside 1.394e-8 m | below below 1.000e-8 m | inside 2.799e-7 m | below below 1.000e-8 m |
| 17.000000 | 1.000e-6 | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m |
| 17.000000 | 1.000e-5 | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m |
| 17.000000 | 1.000e-4 | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m |
| 17.000000 | 0.001000 | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m |
| 17.000000 | 0.010000 | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m |
| 27.315495 | 0 | inside 1.458e-6 m | inside 6.531e-7 m | inside 2.771e-6 m | inside 1.274e-6 m |
| 27.315495 | 1.000e-8 | inside 1.456e-6 m | inside 5.435e-7 m | inside 2.767e-6 m | inside 1.272e-6 m |
| 27.315495 | 1.000e-7 | inside 1.350e-6 m | inside 9.498e-8 m | inside 2.547e-6 m | inside 1.150e-6 m |
| 27.315495 | 1.000e-6 | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m |
| 27.315495 | 1.000e-5 | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m |
| 27.315495 | 1.000e-4 | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m |
| 27.315495 | 0.001000 | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m |
| 27.315495 | 0.010000 | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m |
| 50.000000 | 0 | inside 6.929e-7 m | inside 3.045e-7 m | inside 1.351e-6 m | inside 6.013e-7 m |
| 50.000000 | 1.000e-8 | inside 6.433e-7 m | inside 2.398e-7 m | inside 1.350e-6 m | inside 5.389e-7 m |
| 50.000000 | 1.000e-7 | inside 3.326e-7 m | inside 3.318e-8 m | inside 1.320e-6 m | inside 2.127e-7 m |
| 50.000000 | 1.000e-6 | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m |
| 50.000000 | 1.000e-5 | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m |
| 50.000000 | 1.000e-4 | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m |
| 50.000000 | 0.001000 | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m |
| 50.000000 | 0.010000 | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m | below below 1.000e-8 m |

## Achievability

Best realistic uses the pre-registered cost limits on the conservative allowance: delay or polynomial only, four-source leakage at most the named target, bias at most 0.010000, and flat-signal power beyond the horizon at most 0.200000 (planning estimates). The allowance in that rule is the minimum over the six-point shell and window grid. The cost limits were fixed before the sweep. The grid is a robustness rule, not the original pre-registration. Horizon SNR=1 is the primary selection. The other three selections use the same cost limit. The sky-model rows are not part of that argmax. Epsilon = 0 uses the same conservative grid. Epsilon = 0.010000 stays on the nominal half-width 0.05 Blackman-Harris shell and is labeled as such. Both use signs +1, -1, +1, -1 (planning estimates). A reference satisfies the allowance when its length is at or below the allowable sigma_u, so a placement error of that size meets the leakage target. The ratio is reference length divided by the allowable sigma_u (calculated). References: 50 MHz sensitivity 1.636429 m (calculated), re-placement 0.576400 m (calculated), DEC-009 0.050000-0.200000 m (planning estimate), DEX location 0.300000 m (published), HERA 0.004000, 0.020000, and 0.100000 m (published).

| Frequency (MHz) | Kind | Method | Status | Allowable sigma_u | Bias | Power fraction | Within limit |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | best_realistic | poly:1 | inside | 1.053e-7 m | 5.202e-9 | 1.714e-17 | yes |
| 5.000000 | best_horizon_snr5 | poly:1 | inside | 4.704e-8 m | 1.566e-9 | 1.716e-18 | yes |
| 5.000000 | best_buffer_snr1 | delay:1.000000 | inside | 1.174e-6 m | 4.881e-8 | 1.126e-29 | yes |
| 5.000000 | best_buffer_snr5 | delay:1.000000 | inside | 5.259e-7 m | 1.697e-8 | 8.666e-30 | yes |
| 17.000000 | best_realistic | poly:1 | inside | 1.451e-6 m | 6.871e-8 | 1.604e-15 | yes |
| 17.000000 | best_horizon_snr5 | poly:1 | inside | 6.353e-7 m | 2.363e-8 | 1.860e-16 | yes |
| 17.000000 | best_buffer_snr1 | delay:1.000000 | inside | 1.216e-5 m | 6.624e-7 | 3.167e-25 | yes |
| 17.000000 | best_buffer_snr5 | delay:1.000000 | inside | 5.516e-6 m | 2.510e-7 | 5.646e-27 | yes |
| 27.315495 | best_realistic | poly:1 | inside | 2.994e-6 m | 9.114e-8 | 4.436e-15 | yes |
| 27.315495 | best_horizon_snr5 | poly:1 | inside | 1.373e-6 m | 9.114e-8 | 4.436e-15 | yes |
| 27.315495 | best_buffer_snr1 | poly:1 | inside | 1.682e-5 m | 1.019e-6 | 4.399e-13 | yes |
| 27.315495 | best_buffer_snr5 | poly:1 | inside | 7.520e-6 m | 3.092e-7 | 5.008e-14 | yes |
| 50.000000 | best_realistic | poly:1 | inside | 2.067e-6 m | 3.403e-7 | 1.626e-13 | yes |
| 50.000000 | best_horizon_snr5 | poly:1 | inside | 1.035e-6 m | 3.403e-7 | 1.626e-13 | yes |
| 50.000000 | best_buffer_snr1 | poly:1 | inside | 8.887e-6 m | 1.071e-6 | 1.273e-12 | yes |
| 50.000000 | best_buffer_snr5 | poly:1 | inside | 3.500e-6 m | 1.071e-6 | 1.273e-12 | yes |

| Frequency (MHz) | Budget | Method | Reference | Reference (m) | Reference class | Reference / allowable | Reference satisfies allowance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | horizon SNR=1 | poly:1 | sensitivity 50 MHz | 1.636429 | calculated | 1.555e7 | no |
| 5.000000 | horizon SNR=1 | poly:1 | re-placement | 0.576400 | calculated | 5.476e6 | no |
| 5.000000 | horizon SNR=1 | poly:1 | DEC-009 low | 0.050000 | planning estimate | 4.750e5 | no |
| 5.000000 | horizon SNR=1 | poly:1 | DEC-009 high | 0.200000 | planning estimate | 1.900e6 | no |
| 5.000000 | horizon SNR=1 | poly:1 | DEX location | 0.300000 | published | 2.850e6 | no |
| 5.000000 | horizon SNR=1 | poly:1 | HERA low | 0.004000 | published | 3.800e4 | no |
| 5.000000 | horizon SNR=1 | poly:1 | HERA fiducial | 0.020000 | published | 1.900e5 | no |
| 5.000000 | horizon SNR=1 | poly:1 | HERA high | 0.100000 | published | 9.501e5 | no |
| 5.000000 | horizon SNR=5 | poly:1 | sensitivity 50 MHz | 1.636429 | calculated | 3.479e7 | no |
| 5.000000 | horizon SNR=5 | poly:1 | re-placement | 0.576400 | calculated | 1.225e7 | no |
| 5.000000 | horizon SNR=5 | poly:1 | DEC-009 low | 0.050000 | planning estimate | 1.063e6 | no |
| 5.000000 | horizon SNR=5 | poly:1 | DEC-009 high | 0.200000 | planning estimate | 4.252e6 | no |
| 5.000000 | horizon SNR=5 | poly:1 | DEX location | 0.300000 | published | 6.378e6 | no |
| 5.000000 | horizon SNR=5 | poly:1 | HERA low | 0.004000 | published | 8.504e4 | no |
| 5.000000 | horizon SNR=5 | poly:1 | HERA fiducial | 0.020000 | published | 4.252e5 | no |
| 5.000000 | horizon SNR=5 | poly:1 | HERA high | 0.100000 | published | 2.126e6 | no |
| 5.000000 | buffer SNR=1 | delay:1.000000 | sensitivity 50 MHz | 1.636429 | calculated | 1.393e6 | no |
| 5.000000 | buffer SNR=1 | delay:1.000000 | re-placement | 0.576400 | calculated | 4.908e5 | no |
| 5.000000 | buffer SNR=1 | delay:1.000000 | DEC-009 low | 0.050000 | planning estimate | 4.258e4 | no |
| 5.000000 | buffer SNR=1 | delay:1.000000 | DEC-009 high | 0.200000 | planning estimate | 1.703e5 | no |
| 5.000000 | buffer SNR=1 | delay:1.000000 | DEX location | 0.300000 | published | 2.555e5 | no |
| 5.000000 | buffer SNR=1 | delay:1.000000 | HERA low | 0.004000 | published | 3.406e3 | no |
| 5.000000 | buffer SNR=1 | delay:1.000000 | HERA fiducial | 0.020000 | published | 1.703e4 | no |
| 5.000000 | buffer SNR=1 | delay:1.000000 | HERA high | 0.100000 | published | 8.515e4 | no |
| 5.000000 | buffer SNR=5 | delay:1.000000 | sensitivity 50 MHz | 1.636429 | calculated | 3.112e6 | no |
| 5.000000 | buffer SNR=5 | delay:1.000000 | re-placement | 0.576400 | calculated | 1.096e6 | no |
| 5.000000 | buffer SNR=5 | delay:1.000000 | DEC-009 low | 0.050000 | planning estimate | 9.508e4 | no |
| 5.000000 | buffer SNR=5 | delay:1.000000 | DEC-009 high | 0.200000 | planning estimate | 3.803e5 | no |
| 5.000000 | buffer SNR=5 | delay:1.000000 | DEX location | 0.300000 | published | 5.705e5 | no |
| 5.000000 | buffer SNR=5 | delay:1.000000 | HERA low | 0.004000 | published | 7.606e3 | no |
| 5.000000 | buffer SNR=5 | delay:1.000000 | HERA fiducial | 0.020000 | published | 3.803e4 | no |
| 5.000000 | buffer SNR=5 | delay:1.000000 | HERA high | 0.100000 | published | 1.902e5 | no |
| 5.000000 | sky epsilon 0 horizon SNR=1 | sky:0 | sensitivity 50 MHz | 1.636429 | calculated | 1.428e8 | no |
| 5.000000 | sky epsilon 0 horizon SNR=1 | sky:0 | re-placement | 0.576400 | calculated | 5.028e7 | no |
| 5.000000 | sky epsilon 0 horizon SNR=1 | sky:0 | DEC-009 low | 0.050000 | planning estimate | 4.362e6 | no |
| 5.000000 | sky epsilon 0 horizon SNR=1 | sky:0 | DEC-009 high | 0.200000 | planning estimate | 1.745e7 | no |
| 5.000000 | sky epsilon 0 horizon SNR=1 | sky:0 | DEX location | 0.300000 | published | 2.617e7 | no |
| 5.000000 | sky epsilon 0 horizon SNR=1 | sky:0 | HERA low | 0.004000 | published | 3.490e5 | no |
| 5.000000 | sky epsilon 0 horizon SNR=1 | sky:0 | HERA fiducial | 0.020000 | published | 1.745e6 | no |
| 5.000000 | sky epsilon 0 horizon SNR=1 | sky:0 | HERA high | 0.100000 | published | 8.724e6 | no |
| 5.000000 | sky epsilon 0 buffer SNR=1 | sky:0 | sensitivity 50 MHz | 1.636429 | calculated | 8.483e7 | no |
| 5.000000 | sky epsilon 0 buffer SNR=1 | sky:0 | re-placement | 0.576400 | calculated | 2.988e7 | no |
| 5.000000 | sky epsilon 0 buffer SNR=1 | sky:0 | DEC-009 low | 0.050000 | planning estimate | 2.592e6 | no |
| 5.000000 | sky epsilon 0 buffer SNR=1 | sky:0 | DEC-009 high | 0.200000 | planning estimate | 1.037e7 | no |
| 5.000000 | sky epsilon 0 buffer SNR=1 | sky:0 | DEX location | 0.300000 | published | 1.555e7 | no |
| 5.000000 | sky epsilon 0 buffer SNR=1 | sky:0 | HERA low | 0.004000 | published | 2.074e5 | no |
| 5.000000 | sky epsilon 0 buffer SNR=1 | sky:0 | HERA fiducial | 0.020000 | published | 1.037e6 | no |
| 5.000000 | sky epsilon 0 buffer SNR=1 | sky:0 | HERA high | 0.100000 | published | 5.184e6 | no |
| 5.000000 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | sensitivity 50 MHz | 1.636429 | calculated | no allowance | no |
| 5.000000 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | re-placement | 0.576400 | calculated | no allowance | no |
| 5.000000 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | DEC-009 low | 0.050000 | planning estimate | no allowance | no |
| 5.000000 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | DEC-009 high | 0.200000 | planning estimate | no allowance | no |
| 5.000000 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | DEX location | 0.300000 | published | no allowance | no |
| 5.000000 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | HERA low | 0.004000 | published | no allowance | no |
| 5.000000 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | HERA fiducial | 0.020000 | published | no allowance | no |
| 5.000000 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | HERA high | 0.100000 | published | no allowance | no |
| 5.000000 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | sensitivity 50 MHz | 1.636429 | calculated | no allowance | no |
| 5.000000 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | re-placement | 0.576400 | calculated | no allowance | no |
| 5.000000 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | DEC-009 low | 0.050000 | planning estimate | no allowance | no |
| 5.000000 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | DEC-009 high | 0.200000 | planning estimate | no allowance | no |
| 5.000000 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | DEX location | 0.300000 | published | no allowance | no |
| 5.000000 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | HERA low | 0.004000 | published | no allowance | no |
| 5.000000 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | HERA fiducial | 0.020000 | published | no allowance | no |
| 5.000000 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | HERA high | 0.100000 | published | no allowance | no |
| 17.000000 | horizon SNR=1 | poly:1 | sensitivity 50 MHz | 1.636429 | calculated | 1.128e6 | no |
| 17.000000 | horizon SNR=1 | poly:1 | re-placement | 0.576400 | calculated | 3.973e5 | no |
| 17.000000 | horizon SNR=1 | poly:1 | DEC-009 low | 0.050000 | planning estimate | 3.446e4 | no |
| 17.000000 | horizon SNR=1 | poly:1 | DEC-009 high | 0.200000 | planning estimate | 1.379e5 | no |
| 17.000000 | horizon SNR=1 | poly:1 | DEX location | 0.300000 | published | 2.068e5 | no |
| 17.000000 | horizon SNR=1 | poly:1 | HERA low | 0.004000 | published | 2.757e3 | no |
| 17.000000 | horizon SNR=1 | poly:1 | HERA fiducial | 0.020000 | published | 1.379e4 | no |
| 17.000000 | horizon SNR=1 | poly:1 | HERA high | 0.100000 | published | 6.893e4 | no |
| 17.000000 | horizon SNR=5 | poly:1 | sensitivity 50 MHz | 1.636429 | calculated | 2.576e6 | no |
| 17.000000 | horizon SNR=5 | poly:1 | re-placement | 0.576400 | calculated | 9.073e5 | no |
| 17.000000 | horizon SNR=5 | poly:1 | DEC-009 low | 0.050000 | planning estimate | 7.870e4 | no |
| 17.000000 | horizon SNR=5 | poly:1 | DEC-009 high | 0.200000 | planning estimate | 3.148e5 | no |
| 17.000000 | horizon SNR=5 | poly:1 | DEX location | 0.300000 | published | 4.722e5 | no |
| 17.000000 | horizon SNR=5 | poly:1 | HERA low | 0.004000 | published | 6.296e3 | no |
| 17.000000 | horizon SNR=5 | poly:1 | HERA fiducial | 0.020000 | published | 3.148e4 | no |
| 17.000000 | horizon SNR=5 | poly:1 | HERA high | 0.100000 | published | 1.574e5 | no |
| 17.000000 | buffer SNR=1 | delay:1.000000 | sensitivity 50 MHz | 1.636429 | calculated | 1.345e5 | no |
| 17.000000 | buffer SNR=1 | delay:1.000000 | re-placement | 0.576400 | calculated | 4.739e4 | no |
| 17.000000 | buffer SNR=1 | delay:1.000000 | DEC-009 low | 0.050000 | planning estimate | 4.111e3 | no |
| 17.000000 | buffer SNR=1 | delay:1.000000 | DEC-009 high | 0.200000 | planning estimate | 1.644e4 | no |
| 17.000000 | buffer SNR=1 | delay:1.000000 | DEX location | 0.300000 | published | 2.466e4 | no |
| 17.000000 | buffer SNR=1 | delay:1.000000 | HERA low | 0.004000 | published | 3.289e2 | no |
| 17.000000 | buffer SNR=1 | delay:1.000000 | HERA fiducial | 0.020000 | published | 1.644e3 | no |
| 17.000000 | buffer SNR=1 | delay:1.000000 | HERA high | 0.100000 | published | 8.222e3 | no |
| 17.000000 | buffer SNR=5 | delay:1.000000 | sensitivity 50 MHz | 1.636429 | calculated | 2.967e5 | no |
| 17.000000 | buffer SNR=5 | delay:1.000000 | re-placement | 0.576400 | calculated | 1.045e5 | no |
| 17.000000 | buffer SNR=5 | delay:1.000000 | DEC-009 low | 0.050000 | planning estimate | 9.065e3 | no |
| 17.000000 | buffer SNR=5 | delay:1.000000 | DEC-009 high | 0.200000 | planning estimate | 3.626e4 | no |
| 17.000000 | buffer SNR=5 | delay:1.000000 | DEX location | 0.300000 | published | 5.439e4 | no |
| 17.000000 | buffer SNR=5 | delay:1.000000 | HERA low | 0.004000 | published | 7.252e2 | no |
| 17.000000 | buffer SNR=5 | delay:1.000000 | HERA fiducial | 0.020000 | published | 3.626e3 | no |
| 17.000000 | buffer SNR=5 | delay:1.000000 | HERA high | 0.100000 | published | 1.813e4 | no |
| 17.000000 | sky epsilon 0 horizon SNR=1 | sky:0 | sensitivity 50 MHz | 1.636429 | calculated | 7.483e6 | no |
| 17.000000 | sky epsilon 0 horizon SNR=1 | sky:0 | re-placement | 0.576400 | calculated | 2.636e6 | no |
| 17.000000 | sky epsilon 0 horizon SNR=1 | sky:0 | DEC-009 low | 0.050000 | planning estimate | 2.286e5 | no |
| 17.000000 | sky epsilon 0 horizon SNR=1 | sky:0 | DEC-009 high | 0.200000 | planning estimate | 9.146e5 | no |
| 17.000000 | sky epsilon 0 horizon SNR=1 | sky:0 | DEX location | 0.300000 | published | 1.372e6 | no |
| 17.000000 | sky epsilon 0 horizon SNR=1 | sky:0 | HERA low | 0.004000 | published | 1.829e4 | no |
| 17.000000 | sky epsilon 0 horizon SNR=1 | sky:0 | HERA fiducial | 0.020000 | published | 9.146e4 | no |
| 17.000000 | sky epsilon 0 horizon SNR=1 | sky:0 | HERA high | 0.100000 | published | 4.573e5 | no |
| 17.000000 | sky epsilon 0 buffer SNR=1 | sky:0 | sensitivity 50 MHz | 1.636429 | calculated | 2.098e6 | no |
| 17.000000 | sky epsilon 0 buffer SNR=1 | sky:0 | re-placement | 0.576400 | calculated | 7.390e5 | no |
| 17.000000 | sky epsilon 0 buffer SNR=1 | sky:0 | DEC-009 low | 0.050000 | planning estimate | 6.410e4 | no |
| 17.000000 | sky epsilon 0 buffer SNR=1 | sky:0 | DEC-009 high | 0.200000 | planning estimate | 2.564e5 | no |
| 17.000000 | sky epsilon 0 buffer SNR=1 | sky:0 | DEX location | 0.300000 | published | 3.846e5 | no |
| 17.000000 | sky epsilon 0 buffer SNR=1 | sky:0 | HERA low | 0.004000 | published | 5.128e3 | no |
| 17.000000 | sky epsilon 0 buffer SNR=1 | sky:0 | HERA fiducial | 0.020000 | published | 2.564e4 | no |
| 17.000000 | sky epsilon 0 buffer SNR=1 | sky:0 | HERA high | 0.100000 | published | 1.282e5 | no |
| 17.000000 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | sensitivity 50 MHz | 1.636429 | calculated | no allowance | no |
| 17.000000 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | re-placement | 0.576400 | calculated | no allowance | no |
| 17.000000 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | DEC-009 low | 0.050000 | planning estimate | no allowance | no |
| 17.000000 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | DEC-009 high | 0.200000 | planning estimate | no allowance | no |
| 17.000000 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | DEX location | 0.300000 | published | no allowance | no |
| 17.000000 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | HERA low | 0.004000 | published | no allowance | no |
| 17.000000 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | HERA fiducial | 0.020000 | published | no allowance | no |
| 17.000000 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | HERA high | 0.100000 | published | no allowance | no |
| 17.000000 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | sensitivity 50 MHz | 1.636429 | calculated | no allowance | no |
| 17.000000 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | re-placement | 0.576400 | calculated | no allowance | no |
| 17.000000 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | DEC-009 low | 0.050000 | planning estimate | no allowance | no |
| 17.000000 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | DEC-009 high | 0.200000 | planning estimate | no allowance | no |
| 17.000000 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | DEX location | 0.300000 | published | no allowance | no |
| 17.000000 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | HERA low | 0.004000 | published | no allowance | no |
| 17.000000 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | HERA fiducial | 0.020000 | published | no allowance | no |
| 17.000000 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | HERA high | 0.100000 | published | no allowance | no |
| 27.315495 | horizon SNR=1 | poly:1 | sensitivity 50 MHz | 1.636429 | calculated | 5.466e5 | no |
| 27.315495 | horizon SNR=1 | poly:1 | re-placement | 0.576400 | calculated | 1.925e5 | no |
| 27.315495 | horizon SNR=1 | poly:1 | DEC-009 low | 0.050000 | planning estimate | 1.670e4 | no |
| 27.315495 | horizon SNR=1 | poly:1 | DEC-009 high | 0.200000 | planning estimate | 6.681e4 | no |
| 27.315495 | horizon SNR=1 | poly:1 | DEX location | 0.300000 | published | 1.002e5 | no |
| 27.315495 | horizon SNR=1 | poly:1 | HERA low | 0.004000 | published | 1.336e3 | no |
| 27.315495 | horizon SNR=1 | poly:1 | HERA fiducial | 0.020000 | published | 6.681e3 | no |
| 27.315495 | horizon SNR=1 | poly:1 | HERA high | 0.100000 | published | 3.340e4 | no |
| 27.315495 | horizon SNR=5 | poly:1 | sensitivity 50 MHz | 1.636429 | calculated | 1.192e6 | no |
| 27.315495 | horizon SNR=5 | poly:1 | re-placement | 0.576400 | calculated | 4.197e5 | no |
| 27.315495 | horizon SNR=5 | poly:1 | DEC-009 low | 0.050000 | planning estimate | 3.641e4 | no |
| 27.315495 | horizon SNR=5 | poly:1 | DEC-009 high | 0.200000 | planning estimate | 1.456e5 | no |
| 27.315495 | horizon SNR=5 | poly:1 | DEX location | 0.300000 | published | 2.185e5 | no |
| 27.315495 | horizon SNR=5 | poly:1 | HERA low | 0.004000 | published | 2.913e3 | no |
| 27.315495 | horizon SNR=5 | poly:1 | HERA fiducial | 0.020000 | published | 1.456e4 | no |
| 27.315495 | horizon SNR=5 | poly:1 | HERA high | 0.100000 | published | 7.282e4 | no |
| 27.315495 | buffer SNR=1 | poly:1 | sensitivity 50 MHz | 1.636429 | calculated | 9.727e4 | no |
| 27.315495 | buffer SNR=1 | poly:1 | re-placement | 0.576400 | calculated | 3.426e4 | no |
| 27.315495 | buffer SNR=1 | poly:1 | DEC-009 low | 0.050000 | planning estimate | 2.972e3 | no |
| 27.315495 | buffer SNR=1 | poly:1 | DEC-009 high | 0.200000 | planning estimate | 1.189e4 | no |
| 27.315495 | buffer SNR=1 | poly:1 | DEX location | 0.300000 | published | 1.783e4 | no |
| 27.315495 | buffer SNR=1 | poly:1 | HERA low | 0.004000 | published | 2.378e2 | no |
| 27.315495 | buffer SNR=1 | poly:1 | HERA fiducial | 0.020000 | published | 1.189e3 | no |
| 27.315495 | buffer SNR=1 | poly:1 | HERA high | 0.100000 | published | 5.944e3 | no |
| 27.315495 | buffer SNR=5 | poly:1 | sensitivity 50 MHz | 1.636429 | calculated | 2.176e5 | no |
| 27.315495 | buffer SNR=5 | poly:1 | re-placement | 0.576400 | calculated | 7.665e4 | no |
| 27.315495 | buffer SNR=5 | poly:1 | DEC-009 low | 0.050000 | planning estimate | 6.649e3 | no |
| 27.315495 | buffer SNR=5 | poly:1 | DEC-009 high | 0.200000 | planning estimate | 2.659e4 | no |
| 27.315495 | buffer SNR=5 | poly:1 | DEX location | 0.300000 | published | 3.989e4 | no |
| 27.315495 | buffer SNR=5 | poly:1 | HERA low | 0.004000 | published | 5.319e2 | no |
| 27.315495 | buffer SNR=5 | poly:1 | HERA fiducial | 0.020000 | published | 2.659e3 | no |
| 27.315495 | buffer SNR=5 | poly:1 | HERA high | 0.100000 | published | 1.330e4 | no |
| 27.315495 | sky epsilon 0 horizon SNR=1 | sky:0 | sensitivity 50 MHz | 1.636429 | calculated | 2.197e6 | no |
| 27.315495 | sky epsilon 0 horizon SNR=1 | sky:0 | re-placement | 0.576400 | calculated | 7.739e5 | no |
| 27.315495 | sky epsilon 0 horizon SNR=1 | sky:0 | DEC-009 low | 0.050000 | planning estimate | 6.714e4 | no |
| 27.315495 | sky epsilon 0 horizon SNR=1 | sky:0 | DEC-009 high | 0.200000 | planning estimate | 2.685e5 | no |
| 27.315495 | sky epsilon 0 horizon SNR=1 | sky:0 | DEX location | 0.300000 | published | 4.028e5 | no |
| 27.315495 | sky epsilon 0 horizon SNR=1 | sky:0 | HERA low | 0.004000 | published | 5.371e3 | no |
| 27.315495 | sky epsilon 0 horizon SNR=1 | sky:0 | HERA fiducial | 0.020000 | published | 2.685e4 | no |
| 27.315495 | sky epsilon 0 horizon SNR=1 | sky:0 | HERA high | 0.100000 | published | 1.343e5 | no |
| 27.315495 | sky epsilon 0 buffer SNR=1 | sky:0 | sensitivity 50 MHz | 1.636429 | calculated | 7.402e5 | no |
| 27.315495 | sky epsilon 0 buffer SNR=1 | sky:0 | re-placement | 0.576400 | calculated | 2.607e5 | no |
| 27.315495 | sky epsilon 0 buffer SNR=1 | sky:0 | DEC-009 low | 0.050000 | planning estimate | 2.262e4 | no |
| 27.315495 | sky epsilon 0 buffer SNR=1 | sky:0 | DEC-009 high | 0.200000 | planning estimate | 9.047e4 | no |
| 27.315495 | sky epsilon 0 buffer SNR=1 | sky:0 | DEX location | 0.300000 | published | 1.357e5 | no |
| 27.315495 | sky epsilon 0 buffer SNR=1 | sky:0 | HERA low | 0.004000 | published | 1.809e3 | no |
| 27.315495 | sky epsilon 0 buffer SNR=1 | sky:0 | HERA fiducial | 0.020000 | published | 9.047e3 | no |
| 27.315495 | sky epsilon 0 buffer SNR=1 | sky:0 | HERA high | 0.100000 | published | 4.523e4 | no |
| 27.315495 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | sensitivity 50 MHz | 1.636429 | calculated | no allowance | no |
| 27.315495 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | re-placement | 0.576400 | calculated | no allowance | no |
| 27.315495 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | DEC-009 low | 0.050000 | planning estimate | no allowance | no |
| 27.315495 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | DEC-009 high | 0.200000 | planning estimate | no allowance | no |
| 27.315495 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | DEX location | 0.300000 | published | no allowance | no |
| 27.315495 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | HERA low | 0.004000 | published | no allowance | no |
| 27.315495 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | HERA fiducial | 0.020000 | published | no allowance | no |
| 27.315495 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | HERA high | 0.100000 | published | no allowance | no |
| 27.315495 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | sensitivity 50 MHz | 1.636429 | calculated | no allowance | no |
| 27.315495 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | re-placement | 0.576400 | calculated | no allowance | no |
| 27.315495 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | DEC-009 low | 0.050000 | planning estimate | no allowance | no |
| 27.315495 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | DEC-009 high | 0.200000 | planning estimate | no allowance | no |
| 27.315495 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | DEX location | 0.300000 | published | no allowance | no |
| 27.315495 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | HERA low | 0.004000 | published | no allowance | no |
| 27.315495 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | HERA fiducial | 0.020000 | published | no allowance | no |
| 27.315495 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | HERA high | 0.100000 | published | no allowance | no |
| 50.000000 | horizon SNR=1 | poly:1 | sensitivity 50 MHz | 1.636429 | calculated | 7.918e5 | no |
| 50.000000 | horizon SNR=1 | poly:1 | re-placement | 0.576400 | calculated | 2.789e5 | no |
| 50.000000 | horizon SNR=1 | poly:1 | DEC-009 low | 0.050000 | planning estimate | 2.419e4 | no |
| 50.000000 | horizon SNR=1 | poly:1 | DEC-009 high | 0.200000 | planning estimate | 9.677e4 | no |
| 50.000000 | horizon SNR=1 | poly:1 | DEX location | 0.300000 | published | 1.452e5 | no |
| 50.000000 | horizon SNR=1 | poly:1 | HERA low | 0.004000 | published | 1.935e3 | no |
| 50.000000 | horizon SNR=1 | poly:1 | HERA fiducial | 0.020000 | published | 9.677e3 | no |
| 50.000000 | horizon SNR=1 | poly:1 | HERA high | 0.100000 | published | 4.839e4 | no |
| 50.000000 | horizon SNR=5 | poly:1 | sensitivity 50 MHz | 1.636429 | calculated | 1.581e6 | no |
| 50.000000 | horizon SNR=5 | poly:1 | re-placement | 0.576400 | calculated | 5.569e5 | no |
| 50.000000 | horizon SNR=5 | poly:1 | DEC-009 low | 0.050000 | planning estimate | 4.831e4 | no |
| 50.000000 | horizon SNR=5 | poly:1 | DEC-009 high | 0.200000 | planning estimate | 1.932e5 | no |
| 50.000000 | horizon SNR=5 | poly:1 | DEX location | 0.300000 | published | 2.899e5 | no |
| 50.000000 | horizon SNR=5 | poly:1 | HERA low | 0.004000 | published | 3.865e3 | no |
| 50.000000 | horizon SNR=5 | poly:1 | HERA fiducial | 0.020000 | published | 1.932e4 | no |
| 50.000000 | horizon SNR=5 | poly:1 | HERA high | 0.100000 | published | 9.662e4 | no |
| 50.000000 | buffer SNR=1 | poly:1 | sensitivity 50 MHz | 1.636429 | calculated | 1.841e5 | no |
| 50.000000 | buffer SNR=1 | poly:1 | re-placement | 0.576400 | calculated | 6.486e4 | no |
| 50.000000 | buffer SNR=1 | poly:1 | DEC-009 low | 0.050000 | planning estimate | 5.626e3 | no |
| 50.000000 | buffer SNR=1 | poly:1 | DEC-009 high | 0.200000 | planning estimate | 2.250e4 | no |
| 50.000000 | buffer SNR=1 | poly:1 | DEX location | 0.300000 | published | 3.376e4 | no |
| 50.000000 | buffer SNR=1 | poly:1 | HERA low | 0.004000 | published | 4.501e2 | no |
| 50.000000 | buffer SNR=1 | poly:1 | HERA fiducial | 0.020000 | published | 2.250e3 | no |
| 50.000000 | buffer SNR=1 | poly:1 | HERA high | 0.100000 | published | 1.125e4 | no |
| 50.000000 | buffer SNR=5 | poly:1 | sensitivity 50 MHz | 1.636429 | calculated | 4.676e5 | no |
| 50.000000 | buffer SNR=5 | poly:1 | re-placement | 0.576400 | calculated | 1.647e5 | no |
| 50.000000 | buffer SNR=5 | poly:1 | DEC-009 low | 0.050000 | planning estimate | 1.429e4 | no |
| 50.000000 | buffer SNR=5 | poly:1 | DEC-009 high | 0.200000 | planning estimate | 5.714e4 | no |
| 50.000000 | buffer SNR=5 | poly:1 | DEX location | 0.300000 | published | 8.572e4 | no |
| 50.000000 | buffer SNR=5 | poly:1 | HERA low | 0.004000 | published | 1.143e3 | no |
| 50.000000 | buffer SNR=5 | poly:1 | HERA fiducial | 0.020000 | published | 5.714e3 | no |
| 50.000000 | buffer SNR=5 | poly:1 | HERA high | 0.100000 | published | 2.857e4 | no |
| 50.000000 | sky epsilon 0 horizon SNR=1 | sky:0 | sensitivity 50 MHz | 1.636429 | calculated | 3.551e6 | no |
| 50.000000 | sky epsilon 0 horizon SNR=1 | sky:0 | re-placement | 0.576400 | calculated | 1.251e6 | no |
| 50.000000 | sky epsilon 0 horizon SNR=1 | sky:0 | DEC-009 low | 0.050000 | planning estimate | 1.085e5 | no |
| 50.000000 | sky epsilon 0 horizon SNR=1 | sky:0 | DEC-009 high | 0.200000 | planning estimate | 4.339e5 | no |
| 50.000000 | sky epsilon 0 horizon SNR=1 | sky:0 | DEX location | 0.300000 | published | 6.509e5 | no |
| 50.000000 | sky epsilon 0 horizon SNR=1 | sky:0 | HERA low | 0.004000 | published | 8.679e3 | no |
| 50.000000 | sky epsilon 0 horizon SNR=1 | sky:0 | HERA fiducial | 0.020000 | published | 4.339e4 | no |
| 50.000000 | sky epsilon 0 horizon SNR=1 | sky:0 | HERA high | 0.100000 | published | 2.170e5 | no |
| 50.000000 | sky epsilon 0 buffer SNR=1 | sky:0 | sensitivity 50 MHz | 1.636429 | calculated | 1.385e6 | no |
| 50.000000 | sky epsilon 0 buffer SNR=1 | sky:0 | re-placement | 0.576400 | calculated | 4.879e5 | no |
| 50.000000 | sky epsilon 0 buffer SNR=1 | sky:0 | DEC-009 low | 0.050000 | planning estimate | 4.232e4 | no |
| 50.000000 | sky epsilon 0 buffer SNR=1 | sky:0 | DEC-009 high | 0.200000 | planning estimate | 1.693e5 | no |
| 50.000000 | sky epsilon 0 buffer SNR=1 | sky:0 | DEX location | 0.300000 | published | 2.539e5 | no |
| 50.000000 | sky epsilon 0 buffer SNR=1 | sky:0 | HERA low | 0.004000 | published | 3.386e3 | no |
| 50.000000 | sky epsilon 0 buffer SNR=1 | sky:0 | HERA fiducial | 0.020000 | published | 1.693e4 | no |
| 50.000000 | sky epsilon 0 buffer SNR=1 | sky:0 | HERA high | 0.100000 | published | 8.464e4 | no |
| 50.000000 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | sensitivity 50 MHz | 1.636429 | calculated | no allowance | no |
| 50.000000 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | re-placement | 0.576400 | calculated | no allowance | no |
| 50.000000 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | DEC-009 low | 0.050000 | planning estimate | no allowance | no |
| 50.000000 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | DEC-009 high | 0.200000 | planning estimate | no allowance | no |
| 50.000000 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | DEX location | 0.300000 | published | no allowance | no |
| 50.000000 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | HERA low | 0.004000 | published | no allowance | no |
| 50.000000 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | HERA fiducial | 0.020000 | published | no allowance | no |
| 50.000000 | sky epsilon 0.010000 nominal shell horizon SNR=1 | sky:0.010000 | HERA high | 0.100000 | published | no allowance | no |
| 50.000000 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | sensitivity 50 MHz | 1.636429 | calculated | no allowance | no |
| 50.000000 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | re-placement | 0.576400 | calculated | no allowance | no |
| 50.000000 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | DEC-009 low | 0.050000 | planning estimate | no allowance | no |
| 50.000000 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | DEC-009 high | 0.200000 | planning estimate | no allowance | no |
| 50.000000 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | DEX location | 0.300000 | published | no allowance | no |
| 50.000000 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | HERA low | 0.004000 | published | no allowance | no |
| 50.000000 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | HERA fiducial | 0.020000 | published | no allowance | no |
| 50.000000 | sky epsilon 0.010000 nominal shell buffer SNR=1 | sky:0.010000 | HERA high | 0.100000 | published | no allowance | no |

At 5.000000 MHz the buffer SNR=1 selection is delay:1.000000, and the horizon SNR=1 selection is poly:1.
At 17.000000 MHz the buffer SNR=1 selection is delay:1.000000, and the horizon SNR=1 selection is poly:1.

At 5.000000 MHz the best realistic setting is poly:1, allowance 1.053e-7 m (calculated). Unknown placement error remains a driver at this frequency: the best-realistic allowance is below 0.05 m. The unconstrained best is poly:1, allowance 1.053e-7 m, bias 5.202e-9, flat-signal fraction 1.714e-17 (planning estimate of the cost).

At 17.000000 MHz the best realistic setting is poly:1, allowance 1.451e-6 m (calculated). Unknown placement error remains a driver at this frequency: the best-realistic allowance is below 0.05 m. The unconstrained best is poly:1, allowance 1.451e-6 m, bias 6.871e-8, flat-signal fraction 1.604e-15 (planning estimate of the cost).

At 27.315495 MHz the best realistic setting is poly:1, allowance 2.994e-6 m (calculated). Unknown placement error remains a driver at this frequency: the best-realistic allowance is below 0.05 m. The unconstrained best is poly:1, allowance 2.994e-6 m, bias 9.114e-8, flat-signal fraction 4.436e-15 (planning estimate of the cost).

At 50.000000 MHz the best realistic setting is poly:1, allowance 2.067e-6 m (calculated). Unknown placement error remains a driver at this frequency: the best-realistic allowance is below 0.05 m. The unconstrained best is poly:1, allowance 2.067e-6 m, bias 3.403e-7, flat-signal fraction 1.626e-13 (planning estimate of the cost).

## Placement classes

Classes use the same names as the foreground-wedge note. Only the unknown-offset row is retold from this sweep. The other rows are copied from that note and are not re-decided.

| Mode | Class | Threshold |
| --- | --- | --- |
| unknown core horizontal offset | tolerate | Unknown offset may remain unknown while leakage stays at or below the signal. 5.000000 MHz sigma_u at or below 1.053e-7 m (poly:1); 17.000000 MHz sigma_u at or below 1.451e-6 m (poly:1); 27.315495 MHz sigma_u at or below 2.994e-6 m (poly:1); 50.000000 MHz sigma_u at or below 2.067e-6 m (poly:1). Thresholds are the calculated four-source horizon SNR=1 conservative allowances, the minimum over the shell and window grid. Best realistic smoothing uses cost limits fixed before the sweep: bias at most 0.010000 and flat-signal power beyond the horizon at most 0.200000 (planning estimates). The six-point grid is a robustness rule applied to those candidates. It is not the original pre-registration. The survey-and-model ceiling is the antenna-only sky model at epsilon = 0 on the same conservative grid, a perfect four-source catalogue at the nominal positions (planning estimate of a known sky). Epsilon = 0.010000 with signs +1,-1,+1,-1 is the stressed catalogue, stays on the nominal shell, and is not this ceiling. The conservative unsmoothed horizon SNR=1 allowance is 5.000000 MHz 1.148e-8 m; 17.000000 MHz 2.123e-7 m; 27.315495 MHz 7.499e-7 m; 50.000000 MHz 4.361e-7 m (calculated). The original PR #24 value, half-width 0.05 Mpc^-1 and the Blackman-Harris window, remains 5.000000 MHz 1.496e-8 m; 17.000000 MHz 3.795e-7 m; 27.315495 MHz 1.587e-6 m; 50.000000 MHz 6.599e-7 m (calculated). Any material shift of that unsmoothed allowance will be carried into the Phase-1 rollup later. This table does not edit the foreground-wedge results or DEC-009. DEC-009 0.05-0.20 m is a reference (planning estimate). |
| unknown core horizontal offset | survey-and-model | Survey the position and calibrate with the four-source model at the nominal coordinates. 5.000000 MHz no interval; epsilon = 0 sky-model allowance 1.146e-8 m does not exceed smoothing; 17.000000 MHz no interval; epsilon = 0 sky-model allowance 2.187e-7 m does not exceed smoothing; 27.315495 MHz no interval; epsilon = 0 sky-model allowance 7.448e-7 m does not exceed smoothing; 50.000000 MHz no interval; epsilon = 0 sky-model allowance 4.609e-7 m does not exceed smoothing. Thresholds are the calculated four-source horizon SNR=1 conservative allowances, the minimum over the shell and window grid. Best realistic smoothing uses cost limits fixed before the sweep: bias at most 0.010000 and flat-signal power beyond the horizon at most 0.200000 (planning estimates). The six-point grid is a robustness rule applied to those candidates. It is not the original pre-registration. The survey-and-model ceiling is the antenna-only sky model at epsilon = 0 on the same conservative grid, a perfect four-source catalogue at the nominal positions (planning estimate of a known sky). Epsilon = 0.010000 with signs +1,-1,+1,-1 is the stressed catalogue, stays on the nominal shell, and is not this ceiling. The conservative unsmoothed horizon SNR=1 allowance is 5.000000 MHz 1.148e-8 m; 17.000000 MHz 2.123e-7 m; 27.315495 MHz 7.499e-7 m; 50.000000 MHz 4.361e-7 m (calculated). The original PR #24 value, half-width 0.05 Mpc^-1 and the Blackman-Harris window, remains 5.000000 MHz 1.496e-8 m; 17.000000 MHz 3.795e-7 m; 27.315495 MHz 1.587e-6 m; 50.000000 MHz 6.599e-7 m (calculated). Any material shift of that unsmoothed allowance will be carried into the Phase-1 rollup later. This table does not edit the foreground-wedge results or DEC-009. DEC-009 0.05-0.20 m is a reference (planning estimate). |
| unknown core horizontal offset | must correct | Reduce the physical offset. Smoothing and a perfect four-source model both miss the leakage target. 5.000000 MHz above 1.053e-7 m (epsilon = 0.010000 sky-model allowance below 1.000e-8 m, reported separately); 17.000000 MHz above 1.451e-6 m (epsilon = 0.010000 sky-model allowance below 1.000e-8 m, reported separately); 27.315495 MHz above 2.994e-6 m (epsilon = 0.010000 sky-model allowance below 1.000e-8 m, reported separately); 50.000000 MHz above 2.067e-6 m (epsilon = 0.010000 sky-model allowance below 1.000e-8 m, reported separately). Thresholds are the calculated four-source horizon SNR=1 conservative allowances, the minimum over the shell and window grid. Best realistic smoothing uses cost limits fixed before the sweep: bias at most 0.010000 and flat-signal power beyond the horizon at most 0.200000 (planning estimates). The six-point grid is a robustness rule applied to those candidates. It is not the original pre-registration. The survey-and-model ceiling is the antenna-only sky model at epsilon = 0 on the same conservative grid, a perfect four-source catalogue at the nominal positions (planning estimate of a known sky). Epsilon = 0.010000 with signs +1,-1,+1,-1 is the stressed catalogue, stays on the nominal shell, and is not this ceiling. The conservative unsmoothed horizon SNR=1 allowance is 5.000000 MHz 1.148e-8 m; 17.000000 MHz 2.123e-7 m; 27.315495 MHz 7.499e-7 m; 50.000000 MHz 4.361e-7 m (calculated). The original PR #24 value, half-width 0.05 Mpc^-1 and the Blackman-Harris window, remains 5.000000 MHz 1.496e-8 m; 17.000000 MHz 3.795e-7 m; 27.315495 MHz 1.587e-6 m; 50.000000 MHz 6.599e-7 m (calculated). Any material shift of that unsmoothed allowance will be carried into the Phase-1 rollup later. This table does not edit the foreground-wedge results or DEC-009. DEC-009 0.05-0.20 m is a reference (planning estimate). |
| known core horizontal offset | survey-and-model | Model the surveyed position. Re-place (must correct) when the spacing rule or the beam rule fails. mean minimum nearest neighbour stays at or above 15.300000 m (0.90 of 17 m, planning estimate); the mean minimum first drops below that at the 1.000000 m grid point, between 0.500000 m and 1.000000 m; a linear interpolation in sigma crosses 15.300000 m at 0.576400 m (calculated). core natural FWHM changes by at most 10 percent and the peak sidelobe rises by at most 1 dB (planning estimates) through the 2.00 m PSF grid (calculated). Calibration residual after the visibility correction is numerical (calculated). |
| height and planarity | survey-and-model | Zenith height phase is a per-antenna phase and is absorbed by the gain phase. Off-zenith height phase is modeled once the height is surveyed. Re-level (must correct) when a planarity survey exceeds the published DEX 0.19 m figure. ISAEV slope-implied neighbour height 0.186309 m is under 0.19 m; MARE_MOSCOVIENSE slope-implied neighbour height 0.104679 m is under 0.19 m; TSIOLKOVSKY slope-implied neighbour height 0.135894 m is under 0.19 m (calculated from the 500 m mean slope; that baseline does not resolve 17 m). |
| dipole orientation | tolerate / must correct | Tolerate while sin(alpha) <= 0.05 (planning estimate). Must correct (re-align) above that cross-polar fraction. A scalar co-polar factor cos(alpha) is antenna-based and is absorbed by the redundant amplitude solution. |
| halo radial | survey-and-model | A known radial offset is removed by using the surveyed halo coordinate in the tie-in. An unknown radial offset leaves a core-halo phase. Compare the ring-radius error with the published DEX 0.30 m location figure. Re-place when that location figure is the requirement being applied and the radial error exceeds it. |
| halo azimuthal | survey-and-model | Same known-versus-unknown split as the radial error for the tie-in phase. The 500 m ring radius changes only at second order in an azimuthal offset (calculated). |

## Checks

All 14 of 14 checks passed.

| Check | Status | Detail |
| --- | --- | --- |
| true_gain_constant | pass | max true-gain span across the band is 0 (calculated) |
| delay_roundtrip | pass | keeping every delay bin restores a probe to 1.088e-14 (calculated) |
| poly_line | pass | order-1 fit reproduces a straight line to 2.220e-16 (calculated) |
| unsmoothed_pr24 | pass | unsmoothed rows match foreground_wedge_v1.csv |
| bias_limit_fixed | pass | bias <= 0.010000 and flat-signal fraction <= 0.200000 (planning estimate) |
| slope_window | pass | four-source log-log slopes between 1e-8 m and 1e-6 m lie in [1.500000, 2.500000] when both ratios exceed 1.000e-6 (calculated) |
| poly_order_monotone | pass | four-source horizon and buffer leakage are nondecreasing in polynomial order on the core sigmas (calculated) |
| delay_leak_pinned | pass | 18 delay-leakage decreases match the pinned rectangular-cut list (calculated) |
| delay_retained_power | pass | retained gain-error power of (residual - 1) is nondecreasing in tau_cut (calculated) |
| sky_solver_rank | pass | antenna-only amplitude rank 24 of 24, phase rank 23 (calculated). The comparison residual removes the redundant-calibration gauge: the common log-amplitude, the common phase, and the two planar phase gradients. The antenna-only phase normal matrix is degenerate only in the common phase. solve_normal sets that free variable to 0. The amplitude system is full rank. The extra amplitude and tip-tilt projections are applied after the solve so the residual sits in the same gauge as the redundant residual. |
| sky_source_epsilon | pass | source-flux epsilon 0.010000 moves the horizon-shell ratio by a relative 8.100e13 (calculated) |
| shell_window_review | pass | 17 MHz degree-1 horizon SNR=1, with sigma samples 3.000e-6 m removed, is 4.674e-6 m at half-width 0.065000 Mpc^-1 with the Blackman-Harris window and 6.273e-6 m at half-width 0.050000 Mpc^-1 with the mixed window (calculated). The headline keeps those samples. |
| unsmoothed_shell_identity | pass | unsmoothed half-width 0.05 Blackman-Harris grid cell matches the PR #24 allowance (calculated) |
| headline_frequency_ratio | pass | 17 MHz to 27.315495 MHz degree-1 horizon SNR=1 conservative headline ratio 2.064e0 is at most 8.000000 (calculated). The bound is a planning threshold below 34 so the nominal discrepancy fails the check. |

Four-source leakage is required to be nondecreasing in polynomial degree on the horizon shell and on the horizon-plus-buffer shell at sigma_u of 1e-8, 1e-6, and 1e-4 m (calculated). A hard rectangular delay cutoff rings. Widening the cut can remove shell power that the narrower cutoff placed in the shell, so the horizon-shell ratio and the buffer-shell ratio can fall as tau_cut grows. Those decreases are an explicit pinned list. A decrease that is not on the list fails the check. The rectangular bins are the requested sweep. A tapered delay window was not substituted. The retained delay power of the unsmoothed residual minus one, summed independently on each cut's kept bins and averaged over antennas, is nondecreasing in tau_cut (calculated). That retained power, not the shell ratio, is the monotone delay-filter quantity.

Reported smoothing exceptions: delay-horizon 27.315495 MHz sigma 1.000e-8 delay:1.500000 5.273e-5 then delay:2.000000 4.956e-5; delay-horizon 27.315495 MHz sigma 1.000e-8 delay:2.000000 4.956e-5 then delay:3.000000 3.980e-5; delay-buffer 27.315495 MHz sigma 1.000e-8 delay:2.000000 1.181e-5 then delay:3.000000 9.513e-6; delay-horizon 27.315495 MHz sigma 1.000e-6 delay:2.000000 0.430924 then delay:3.000000 0.369450; delay-buffer 27.315495 MHz sigma 1.000e-6 delay:2.000000 0.099778 then delay:3.000000 0.090215; delay-horizon 27.315495 MHz sigma 1.000e-4 delay:1.500000 5438.804727 then delay:2.000000 5301.816137; delay-horizon 27.315495 MHz sigma 1.000e-4 delay:2.000000 5301.816137 then delay:3.000000 4365.848285; delay-buffer 27.315495 MHz sigma 1.000e-4 delay:2.000000 1293.918222 then delay:3.000000 1172.092663; delay-horizon 50.000000 MHz sigma 1.000e-8 delay:2.000000 3.082e-4 then delay:3.000000 2.664e-4; delay-horizon 50.000000 MHz sigma 1.000e-8 delay:3.000000 2.664e-4 then delay:4.000000 2.662e-4; delay-buffer 50.000000 MHz sigma 1.000e-8 delay:2.000000 8.800e-5 then delay:3.000000 6.986e-5; delay-buffer 50.000000 MHz sigma 1.000e-8 delay:3.000000 6.986e-5 then delay:4.000000 6.985e-5; delay-horizon 50.000000 MHz sigma 1.000e-6 delay:2.000000 2.546743 then delay:3.000000 2.214252; delay-horizon 50.000000 MHz sigma 1.000e-6 delay:3.000000 2.214252 then delay:4.000000 2.212692; delay-buffer 50.000000 MHz sigma 1.000e-6 delay:2.000000 0.734803 then delay:3.000000 0.586882; delay-horizon 50.000000 MHz sigma 1.000e-4 delay:2.000000 29658.216453 then delay:3.000000 25492.938034; delay-horizon 50.000000 MHz sigma 1.000e-4 delay:3.000000 25492.938034 then delay:4.000000 25480.195924; delay-buffer 50.000000 MHz sigma 1.000e-4 delay:2.000000 8813.437758 then delay:3.000000 6974.730960.

Regenerate the tables with `python3 -m sim.cal_smoothing`.

## Limitations

The element pattern is isotropic, as in the beamformer calibration. The sweep is noiseless. Sixteen realizations are the DEC-009 count (planning estimate).

Signal loss is a flat-spectrum proxy of the multiplicative residual. Smoothing acts on the gain solutions. The redundant solve uses the foreground sky only. The 21 cm sky is not drawn, so any absorption of the 21 cm signal into the gains is not estimated. Smoothing is not applied to the visibilities themselves. The bias and the beyond-horizon power fraction are planning estimates of the residual's multiplicative effect.

The estimation noise gain assumes independent per-channel gain noise and reports the mean leverage of the smoother. It is not a radiometer equation. Mean |m|^2 is the first-order factor by which a residual gain multiplies visibility noise power. A value above 1 increases that noise. The two factors are reported separately and are not combined into one net noise.

The sky-model solve is antenna-only. The catalogue error is the fixed per-source flux pattern. Direction-dependent errors beyond that four-source pattern are not swept. A baseline-independent complex scale would still be removed by the amplitude and phase gauge and is not the test. Byrne et al. 2019 discuss the coupling of non-redundancy and sky-model error into redundant calibration; a numerical bound for this layout: not found in the sources reviewed.

The four-source budget sky is evaluated on the original grid and on the extended grid through 1 m, including the half-decade points. A control sky keeps the original grid and the extension at 1e-4, 1e-3, 1e-2, 1e-1, and 1 m. It omits 3e-5, 3e-4, 3e-3, 3e-2, and 3e-1 m. The sky-model rows use sigma_u of 0, 1e-8, 1e-6, 1e-4, 1e-2, and 1 m. No omitted point is filled by extrapolation. The headline shell is the minimum over the six-point half-width and window grid. Control skies, and sky epsilon other than 0, stay on the nominal half-width 0.05 Blackman-Harris shell. Epsilon = 0 is on the conservative grid because it sets the survey ceiling.

Rover localization accuracy and a published smoothing width that meets 0.05 m on this band: not found in the sources reviewed. The allowances are calculated. They do not edit DEC-009.

## References

- Byrne, Morales, Hazelton, and Li 2019, arXiv:1811.01378. https://arxiv.org/abs/1811.01378
- Orosz, Dillon, Ewall-Wice, Parsons, and Thyagarajan 2019, arXiv:1809.09728. https://arxiv.org/abs/1809.09728
- Barry, Hazelton, Sullivan, Morales, and Pober 2016, arXiv:1603.00607. https://arxiv.org/abs/1603.00607
- Ewall-Wice, Dillon, Liu, and Hewitt 2017, arXiv:1610.02689. https://arxiv.org/abs/1610.02689
- Kern, Dillon, Parsons, et al. 2020, arXiv:1910.12943, doi:10.3847/1538-4357/ab67bc. https://arxiv.org/abs/1910.12943
- Dillon, Lee, Ali, Parsons, et al. 2020, arXiv:2003.08399, doi:10.1093/mnras/staa3001. https://arxiv.org/abs/2003.08399
- Parsons, Pober, Aguirre, Carilli, Jacobs, and Moore 2012, arXiv:1204.4749. https://arxiv.org/abs/1204.4749
- Pober et al. 2014, arXiv:1310.7031. https://arxiv.org/abs/1310.7031
- Datta, Bowman, and Carilli 2010, arXiv:1005.4071. https://arxiv.org/abs/1005.4071
- Morales, Hazelton, Sullivan, and Beardsley 2012, arXiv:1202.3830. https://arxiv.org/abs/1202.3830
- Thyagarajan et al. 2013, ApJ, 776, 6.
- Thyagarajan et al. 2015, ApJ, 804, 14. https://doi.org/10.1088/0004-637X/804/1/14
- Liu, Tegmark, Morrison, Lutomirski, and Zaldarriaga 2010, arXiv:1001.5268. https://arxiv.org/abs/1001.5268
- Polidan et al. 2024, FarView, arXiv:2404.03840. https://arxiv.org/abs/2404.03840
- Brinkerink et al. 2025, DEX, arXiv:2504.03418. https://arxiv.org/abs/2504.03418
- Mondal and Barkana 2023, arXiv:2305.08593. https://arxiv.org/abs/2305.08593
- Repo method notes: `docs/foreground-wedge-v1.md`, `docs/placement-tolerance-v1.md`, `docs/beamformer-cal-v1.md`.
