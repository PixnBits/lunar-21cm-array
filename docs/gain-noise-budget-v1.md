# Gain-solution noise budget (v1)

This note derives the thermal covariance of the per-band degree-1 gain solution and the conservative horizon leakage that covariance produces. It uses the diffuse sky, the thermal weight, and the shell engine already in the position and smoothing studies. It changes no decision. It closes no issue. It does not relax DEC-010.

Regenerate the tables with `python3 -m sim.gain_noise_budget`. That command writes `results/gain_noise_budget_v1.csv` and `results/gain_noise_budget_v1.md`. This narrative is `render_document()` in `sim/gain_noise_budget.py` and embeds that result text. Pass `--write-doc` to write this file. The default command does not.

## Method

The core is the P32 24-element, 6 by 4, 17 m wired grid, one polarisation, isotropic elements. Comparison cores are P16 (4 by 3) and P64 (8 by 6) from `sim.pathfinder_ref.CONFIGURATIONS`, at the same spacing. Those two layouts are planning estimates already carried as alternatives in DEC-005. The halo is not in the gain solve.

Each clock is the 21-channel band from `sim.position_cal`, clipped to 5–50 MHz. The gain in a band is exp(alpha + gamma x) exp(i (beta + delta x)), with x the channel frequency on [-1, 1]. The Fisher matrix is the normal matrix of `sim.position_cal._accumulate` with thermal weights and with positions held out. The weight matches PR #34: on ln|V| and on arg V the standard deviation is F(nu) / (|g_i| |g_j| |S| sqrt(2 dnu t)). The unit-gain matrix is evaluated at the catalogue. Beta and delta are pinned with the relative ridge from PR #27, and the reported beta and delta RMS values have the antenna mean removed, as `_solve_factor` does. Alpha and gamma are left unpinned because the sky scale and the sky spectrum fix them.

The marginal covariance of the slope coefficients is diagonalised in that Fisher metric. Horizon power is a quadratic form on those coefficients once the complex gain error is small. Each eigenmode is passed through `sim.position_cal._residual_from_gains` and `_powers` at the reference amplitude 1/sqrt(mu). The expected shell pack is the sum of those mode packs, weighted by the sampling variance of the solved mode. With no prior that weight is 1/(alpha mu). A ridge of precision lambda, held fixed as integration grows, changes the weight to (alpha mu)/(alpha mu + lambda)^2. That is the variance of the penalised solution when the true slope is zero, which is the gain that would be applied. The conservative ratio is the worst cell, divided by the baseline count and by D2s = 0.44 mK^2. Because the pack is quadratic in the coefficients, a change of integration or of prior precision rescales the modes and does not rebuild the shells. The Monte Carlo draws thermal noise with `sim.position_cal_multiband._noise_weights`, solves with `_gain_solve`, and scores leakage with the same residual and power calls.

The PR #34 identity replay is narrower. It reuses the four gain seeds, position seeds, and thermal seeds of the multi-band Monte Carlo, holds the position at the joint Cramér-Rao length along the true offset, and refits the degree-1 gains. That is the prediction column of the multi-band study.

## Assumptions labelled as planning estimates

Integration times of 1000 h and 10000 h. Monte Carlo draw counts, other than the four PR #34 identity seeds. The P16 and P64 cores and the 17 m spacing, as already used for DEC-005. Kappa grids for the slope prior and the inter-band penalty. A checkerboard true slope of 1e-4 neper and 1e-4 rad, used only to show the prior floor. The baseline truth remains the spectrally flat gain draw. Point-source flux scales of 10 and 100. Gain stability over each averaging window in the stability table. Isotropic elements and one polarisation.

## Results


Question: how large is the thermal noise on a per-band degree-1 gain solution, what conservative horizon leakage does that noise produce, and which degree-1 mitigation brings the leakage to 1 or below?

The array baseline is the P32 wired core. Leakage is shell power divided by the baseline count and by D2s = 0.440000 mK^2. The conservative ratio is the worst cell of the six-point shell and window grid. Hours of 1000 and 10000 are planning estimates. Fisher values and Monte Carlo values below are calculated.

## Headline

Fisher leakage is the expected shell power of the unit-gain coefficient covariance at the catalogue. Monte Carlo leakage averages the shell packs over unit-gain draws at that same position, then takes the worst cell. The replay column holds the position at the joint Cramér-Rao bound and refits degree-1 gains on the PR #34 noise seeds. The published Monte Carlo column is the joint position-and-gain solve in `results/position_cal_multiband_v1.csv`.

| MHz | hours | Fisher horizon | MC horizon | Fisher/MC | CRLB-hold replay | published joint MC | Fisher | t_req Fisher (h) | t_req MC (h) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | 1000.000000 | 7.257e3 | 7.627e3 | 9.515e-1 | 6.788e3 | 7.184e3 | does not meet | 7.257e6 | 7.627e6 |
| 5.000000 | 10000.000000 | 7.257e2 | 7.607e2 | 9.540e-1 | 5.269e2 | 5.966e2 | does not meet | 7.257e6 | 7.607e6 |
| 17.000000 | 1000.000000 | 2.060e1 | 2.210e1 | 9.321e-1 | 2.019e1 | 2.113e1 | does not meet | 2.060e4 | 2.210e4 |
| 17.000000 | 10000.000000 | 2.060e0 | 2.079e0 | 9.908e-1 | 2.357e0 | 2.703e0 | does not meet | 2.060e4 | 2.079e4 |
| 27.315495 | 1000.000000 | 2.386e0 | 2.506e0 | 9.522e-1 | 2.165e0 | 2.312e0 | does not meet | 2.386e3 | 2.506e3 |
| 27.315495 | 10000.000000 | 2.386e-1 | 2.617e-1 | 9.118e-1 | 2.038e-1 | 2.054e-1 | meets | 2.386e3 | 2.617e3 |
| 50.000000 | 1000.000000 | 8.125e-1 | 8.048e-1 | 1.010e0 | 7.800e-1 | 8.026e-1 | meets | 8.125e2 | 8.048e2 |
| 50.000000 | 10000.000000 | 8.125e-2 | 8.544e-2 | 9.510e-1 | 8.635e-2 | 8.949e-2 | meets | 8.125e2 | 8.544e2 |

A meet means the printed horizon ratio is at or below 1. t_req is the averaging time that puts that ratio on 1 if leakage scales as 1/t. The Monte Carlo t_req is a calculated extrapolation from the tabulated integration. The Fisher t_req uses the same scaling on the quadratic form.

## Gain-coefficient noise

RMS values are the root-mean-square of the coefficient variance across the core. Beta and delta have the antenna mean removed, as in the gain solve. Alpha and gamma keep the mean. The chromatic RMS is sqrt(mean(x^2) (rms_gamma^2 + rms_delta^2)), with x the channel coordinate on [-1, 1]. The maximum RMS scales the whole coefficient covariance until the Fisher horizon ratio is 1.

| MHz | hours | rms alpha | rms beta | rms gamma | rms delta | chromatic RMS | max chromatic RMS | MC/Fisher gamma | MC/Fisher delta |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | 1000.000000 | 1.361e-7 | 1.302e-7 | 2.114e-7 | 2.023e-7 | 1.772e-7 | 2.080e-9 | 1.055e0 | 1.010e0 |
| 5.000000 | 10000.000000 | 4.304e-8 | 4.116e-8 | 6.684e-8 | 6.398e-8 | 5.603e-8 | 2.080e-9 | 1.010e0 | 1.016e0 |
| 17.000000 | 1000.000000 | 1.426e-7 | 1.355e-7 | 2.337e-7 | 2.220e-7 | 1.952e-7 | 4.300e-8 | 1.007e0 | 1.066e0 |
| 17.000000 | 10000.000000 | 4.509e-8 | 4.285e-8 | 7.389e-8 | 7.020e-8 | 6.172e-8 | 4.300e-8 | 1.044e0 | 9.649e-1 |
| 27.315495 | 1000.000000 | 1.347e-7 | 1.278e-7 | 2.261e-7 | 2.145e-7 | 1.887e-7 | 1.222e-7 | 9.933e-1 | 1.058e0 |
| 27.315495 | 10000.000000 | 4.259e-8 | 4.043e-8 | 7.148e-8 | 6.783e-8 | 5.967e-8 | 1.222e-7 | 1.032e0 | 1.063e0 |
| 50.000000 | 1000.000000 | 1.959e-7 | 1.860e-7 | 3.247e-7 | 3.082e-7 | 2.711e-7 | 3.007e-7 | 1.005e0 | 9.840e-1 |
| 50.000000 | 10000.000000 | 6.194e-8 | 5.882e-8 | 1.027e-7 | 9.747e-8 | 8.572e-8 | 3.007e-7 | 1.046e0 | 9.894e-1 |

## PR #34 identity

| MHz | hours | replay | sample std | published prediction | published joint MC | matches prediction | z versus joint MC |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | 1000.000000 | 6.788e3 | 2.422e3 | 6.788e3 | 7.184e3 | yes | 1.635e-1 |
| 5.000000 | 10000.000000 | 5.269e2 | 1.884e2 | 5.269e2 | 5.966e2 | yes | 3.699e-1 |
| 17.000000 | 1000.000000 | 2.019e1 | 6.883e0 | 2.019e1 | 2.113e1 | yes | 1.361e-1 |
| 17.000000 | 10000.000000 | 2.357e0 | 7.359e-1 | 2.357e0 | 2.703e0 | yes | 4.695e-1 |
| 27.315495 | 1000.000000 | 2.165e0 | 8.528e-1 | 2.165e0 | 2.312e0 | yes | 1.727e-1 |
| 27.315495 | 10000.000000 | 2.038e-1 | 7.244e-2 | 2.038e-1 | 2.054e-1 | yes | 2.200e-2 |
| 50.000000 | 1000.000000 | 7.800e-1 | 2.189e-2 | 7.800e-1 | 8.026e-1 | yes | 1.033e0 |
| 50.000000 | 10000.000000 | 8.635e-2 | 1.663e-2 | 8.635e-2 | 8.949e-2 | yes | 1.887e-1 |

The replay uses the PR #34 gain draw, position draw, and thermal seeds. The position is held on the line from the truth to the catalogue at the joint Cramér-Rao length, and the degree-1 gains are refit with `sim.position_cal._gain_solve`. The published prediction is `mc, leak_pred` in the multi-band CSV. The identity replay reproduces the PR #34 prediction column (`mc, leak_pred`) exactly, and the PR #34 noisy joint MC within scatter. z is (published joint MC − replay) / sample standard deviation of the four replay draws. The eight calculated z values are 1.635e-1 (5.000000 MHz, 1000.000000 h); 3.699e-1 (5.000000 MHz, 10000.000000 h); 1.361e-1 (17.000000 MHz, 1000.000000 h); 4.695e-1 (17.000000 MHz, 10000.000000 h); 1.727e-1 (27.315495 MHz, 1000.000000 h); 2.200e-2 (27.315495 MHz, 10000.000000 h); 1.033e0 (50.000000 MHz, 1000.000000 h); 1.887e-1 (50.000000 MHz, 10000.000000 h). The Fisher horizon is a different calculation: unit gains at the catalogue, with positions known. The replay draws the PR #34 gain scatter and holds a Cramér-Rao position error. Both numbers are calculated and are listed side by side above.

## Array configuration

P16, P32, and P64 are the wired cores in `sim.pathfinder_ref.CONFIGURATIONS`. Spacing is 17 m (planning estimate). The halo is outside this gain solve, as in the core calibration studies. P32 is the baseline. P16 and P64 are the existing comparison layouts (planning estimates of those layouts; the noise on each layout is calculated).

| config | elements | baselines | unique | margin |
| --- | --- | --- | --- | --- |
| P16 | 12 | 66 | 17 | 37 |
| P32 | 24 | 276 | 38 | 214 |
| P64 | 48 | 1128 | 82 | 998 |

| config | MHz | hours | Fisher horizon | MC horizon | Fisher |
| --- | --- | --- | --- | --- | --- |
| P16 | 5.000000 | 1000.000000 | 7.886e3 | 7.893e3 | does not meet |
| P16 | 5.000000 | 10000.000000 | 7.886e2 |  | does not meet |
| P16 | 17.000000 | 1000.000000 | 5.675e1 | 5.624e1 | does not meet |
| P16 | 17.000000 | 10000.000000 | 5.675e0 |  | does not meet |
| P16 | 27.315495 | 1000.000000 | 6.338e0 | 5.681e0 | does not meet |
| P16 | 27.315495 | 10000.000000 | 6.338e-1 |  | meets |
| P16 | 50.000000 | 1000.000000 | 2.325e0 | 2.453e0 | does not meet |
| P16 | 50.000000 | 10000.000000 | 2.325e-1 |  | meets |
| P32 | 5.000000 | 1000.000000 | 7.257e3 | 7.627e3 | does not meet |
| P32 | 5.000000 | 10000.000000 | 7.257e2 | 7.607e2 | does not meet |
| P32 | 17.000000 | 1000.000000 | 2.060e1 | 2.210e1 | does not meet |
| P32 | 17.000000 | 10000.000000 | 2.060e0 | 2.079e0 | does not meet |
| P32 | 27.315495 | 1000.000000 | 2.386e0 | 2.506e0 | does not meet |
| P32 | 27.315495 | 10000.000000 | 2.386e-1 | 2.617e-1 | meets |
| P32 | 50.000000 | 1000.000000 | 8.125e-1 | 8.048e-1 | meets |
| P32 | 50.000000 | 10000.000000 | 8.125e-2 | 8.544e-2 | meets |
| P64 | 5.000000 | 1000.000000 | 5.438e3 | 4.976e3 | does not meet |
| P64 | 5.000000 | 10000.000000 | 5.438e2 |  | does not meet |
| P64 | 17.000000 | 1000.000000 | 6.578e0 | 6.729e0 | does not meet |
| P64 | 17.000000 | 10000.000000 | 6.578e-1 |  | meets |
| P64 | 27.315495 | 1000.000000 | 7.452e-1 | 6.980e-1 | meets |
| P64 | 27.315495 | 10000.000000 | 7.452e-2 |  | meets |
| P64 | 50.000000 | 1000.000000 | 2.705e-1 | 2.609e-1 | meets |
| P64 | 50.000000 | 10000.000000 | 2.705e-2 |  | meets |

Monte Carlo cells are empty where that layout was not drawn. The 10000 h Fisher column for P16 and P64 is the quadratic form scaled as 1/t from the 1000 h covariance.

## Slope prior

The prior is independent Gaussian shrinkage of every degree-1 slope coefficient, gamma and delta, toward zero. Kappa multiplies the median eigenvalue of that band's marginal slope Fisher at 1000 h. Kappa = 0 is the baseline. The prior precision does not grow with integration, so the same kappa is a weaker constraint at 10000 h. The variance column is the thermal leakage of the penalised solve when the true slope is zero, the flat-gain model used by `_draw_gains`. The bias column is the noiseless leakage of the solution's pull when the truth is a checkerboard of amplitude 1.000e-4 neper and 1.000e-4 rad (planning estimate). The total is the worst cell of the sum of the noise pack and the bias pack.

| MHz | kappa | variance leakage | rms gamma | gamma variance ratio | bias leakage | total | variance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | 0 | 7.257e3 | 2.114e-7 | 1.000e0 | 0 | 7.257e3 | does not meet |
| 5.000000 | 1.000e-4 | 7.255e3 | 2.114e-7 | 9.998e-1 | 2.964e1 | 7.285e3 | does not meet |
| 5.000000 | 1.000e-3 | 7.241e3 | 2.111e-7 | 9.976e-1 | 2.956e3 | 1.020e4 | does not meet |
| 5.000000 | 1.000e-2 | 7.096e3 | 2.089e-7 | 9.768e-1 | 2.878e5 | 2.949e5 | does not meet |
| 5.000000 | 1.000e-1 | 5.873e3 | 1.893e-7 | 8.021e-1 | 2.249e7 | 2.249e7 | does not meet |
| 5.000000 | 1.000e0 | 1.712e3 | 1.004e-7 | 2.257e-1 | 5.184e8 | 5.184e8 | does not meet |
| 5.000000 | 1.000e1 | 5.892e1 | 1.850e-8 | 7.656e-3 | 1.544e9 | 1.544e9 | does not meet |
| 5.000000 | 1.000e2 | 7.108e-1 | 2.034e-9 | 9.262e-5 | 1.829e9 | 1.829e9 | meets |
| 5.000000 | 1.000e3 | 7.251e-3 | 2.055e-10 | 9.454e-7 | 1.863e9 | 1.863e9 | meets |
| 5.000000 | 1.000e4 | 7.266e-5 | 2.057e-11 | 9.473e-9 | 1.866e9 | 1.866e9 | meets |
| 17.000000 | 0 | 2.060e1 | 2.337e-7 | 1.000e0 | 0 | 2.060e1 | does not meet |
| 17.000000 | 1.000e-4 | 2.059e1 | 2.336e-7 | 9.998e-1 | 4.282e-2 | 2.064e1 | does not meet |
| 17.000000 | 1.000e-3 | 2.055e1 | 2.334e-7 | 9.979e-1 | 4.274e0 | 2.483e1 | does not meet |
| 17.000000 | 1.000e-2 | 2.018e1 | 2.312e-7 | 9.792e-1 | 4.196e2 | 4.397e2 | does not meet |
| 17.000000 | 1.000e-1 | 1.691e1 | 2.114e-7 | 8.183e-1 | 3.517e4 | 3.519e4 | does not meet |
| 17.000000 | 1.000e0 | 5.025e0 | 1.146e-7 | 2.404e-1 | 1.041e6 | 1.041e6 | does not meet |
| 17.000000 | 1.000e1 | 1.661e-1 | 2.089e-8 | 7.995e-3 | 3.403e6 | 3.403e6 | meets |
| 17.000000 | 1.000e2 | 1.974e-3 | 2.285e-9 | 9.563e-5 | 4.033e6 | 4.033e6 | meets |
| 17.000000 | 1.000e3 | 2.010e-5 | 2.307e-10 | 9.747e-7 | 4.106e6 | 4.106e6 | meets |
| 17.000000 | 1.000e4 | 2.014e-7 | 2.309e-11 | 9.766e-9 | 4.113e6 | 4.113e6 | meets |
| 27.315495 | 0 | 2.386e0 | 2.261e-7 | 1.000e0 | 0 | 2.386e0 | does not meet |
| 27.315495 | 1.000e-4 | 2.386e0 | 2.260e-7 | 9.998e-1 | 5.084e-3 | 2.391e0 | does not meet |
| 27.315495 | 1.000e-3 | 2.381e0 | 2.258e-7 | 9.979e-1 | 5.074e-1 | 2.889e0 | does not meet |
| 27.315495 | 1.000e-2 | 2.338e0 | 2.237e-7 | 9.796e-1 | 4.983e1 | 5.217e1 | does not meet |
| 27.315495 | 1.000e-1 | 1.966e0 | 2.049e-7 | 8.213e-1 | 4.194e3 | 4.196e3 | does not meet |
| 27.315495 | 1.000e0 | 5.930e-1 | 1.119e-7 | 2.450e-1 | 1.264e5 | 1.264e5 | meets |
| 27.315495 | 1.000e1 | 1.987e-2 | 2.056e-8 | 8.274e-3 | 4.199e5 | 4.199e5 | meets |
| 27.315495 | 1.000e2 | 2.369e-4 | 2.253e-9 | 9.930e-5 | 4.991e5 | 4.991e5 | meets |
| 27.315495 | 1.000e3 | 2.413e-6 | 2.275e-10 | 1.013e-6 | 5.083e5 | 5.083e5 | meets |
| 27.315495 | 1.000e4 | 2.417e-8 | 2.277e-11 | 1.014e-8 | 5.092e5 | 5.092e5 | meets |
| 50.000000 | 0 | 8.125e-1 | 3.247e-7 | 1.000e0 | 0 | 8.125e-1 | meets |
| 50.000000 | 1.000e-4 | 8.123e-1 | 3.246e-7 | 9.998e-1 | 8.842e-4 | 8.132e-1 | meets |
| 50.000000 | 1.000e-3 | 8.108e-1 | 3.243e-7 | 9.978e-1 | 8.825e-2 | 8.990e-1 | meets |
| 50.000000 | 1.000e-2 | 7.955e-1 | 3.212e-7 | 9.787e-1 | 8.661e0 | 9.456e0 | meets |
| 50.000000 | 1.000e-1 | 6.644e-1 | 2.931e-7 | 8.147e-1 | 7.244e2 | 7.251e2 | meets |
| 50.000000 | 1.000e0 | 1.954e-1 | 1.579e-7 | 2.367e-1 | 2.129e4 | 2.129e4 | meets |
| 50.000000 | 1.000e1 | 6.465e-3 | 2.881e-8 | 7.873e-3 | 6.959e4 | 6.959e4 | meets |
| 50.000000 | 1.000e2 | 7.695e-5 | 3.153e-9 | 9.430e-5 | 8.253e4 | 8.253e4 | meets |
| 50.000000 | 1.000e3 | 7.837e-7 | 3.183e-10 | 9.613e-7 | 8.402e4 | 8.402e4 | meets |
| 50.000000 | 1.000e4 | 7.852e-9 | 3.186e-11 | 9.632e-9 | 8.417e4 | 8.417e4 | meets |

Same prior at 10000 h:

| MHz | kappa | variance leakage | bias leakage | total | variance |
| --- | --- | --- | --- | --- | --- |
| 5.000000 | 0 | 7.257e2 | 0 | 7.257e2 | does not meet |
| 5.000000 | 1.000e0 | 5.873e2 | 2.249e7 | 2.249e7 | does not meet |
| 5.000000 | 1.000e2 | 5.892e0 | 1.544e9 | 1.544e9 | does not meet |
| 5.000000 | 1.000e4 | 7.251e-4 | 1.863e9 | 1.863e9 | meets |
| 17.000000 | 0 | 2.060e0 | 0 | 2.060e0 | does not meet |
| 17.000000 | 1.000e0 | 1.691e0 | 3.517e4 | 3.518e4 | does not meet |
| 17.000000 | 1.000e2 | 1.661e-2 | 3.403e6 | 3.403e6 | meets |
| 17.000000 | 1.000e4 | 2.010e-6 | 4.106e6 | 4.106e6 | meets |
| 27.315495 | 0 | 2.386e-1 | 0 | 2.386e-1 | meets |
| 27.315495 | 1.000e0 | 1.966e-1 | 4.194e3 | 4.194e3 | meets |
| 27.315495 | 1.000e2 | 1.987e-3 | 4.199e5 | 4.199e5 | meets |
| 27.315495 | 1.000e4 | 2.413e-7 | 5.083e5 | 5.083e5 | meets |
| 50.000000 | 0 | 8.125e-2 | 0 | 8.125e-2 | meets |
| 50.000000 | 1.000e0 | 6.644e-2 | 7.244e2 | 7.245e2 | meets |
| 50.000000 | 1.000e2 | 6.465e-4 | 6.959e4 | 6.959e4 | meets |
| 50.000000 | 1.000e4 | 7.837e-8 | 8.402e4 | 8.402e4 | meets |

Infinite prior leaves the checkerboard uncorrected. That floor, and the checkerboard neper amplitude that would put the floor on 1, are calculated.

| MHz | floor at the stated checkerboard | neper amplitude for floor = 1 |
| --- | --- | --- |
| 5.000000 | 1.866e9 | 2.315e-9 |
| 17.000000 | 4.114e6 | 4.930e-8 |
| 27.315495 | 5.093e5 | 1.401e-7 |
| 50.000000 | 8.419e4 | 3.446e-7 |

A flat-truth Monte Carlo at kappa = 1.000e2, 17 MHz, and 1000 h gives Fisher/MC 9.463e-1 (calculated).

## Inter-band slope sharing

Adjacent clocks are tied by a Gaussian penalty on the difference of physical slopes, d(log gain)/d(frequency) = gamma / half-span, and the same for delta. Half-span is half the clipped 10 MHz band. Kappa = 1 sets the penalty on a 17 MHz physical-slope difference equal to that band's median slope eigenvalue. The common physical slope is unpenalised. The horizon is the sampling variance of that penalised solve when the true slope is zero. Values are calculated. Kappa is a planning estimate.

| MHz | hours | kappa | horizon | ratio to baseline | meets |
| --- | --- | --- | --- | --- | --- |
| 5.000000 | 1000.000000 | 1.000e-2 | 6.779e3 | 9.342e-1 | does not meet |
| 5.000000 | 1000.000000 | 1.000e0 | 1.327e3 | 1.828e-1 | does not meet |
| 5.000000 | 1000.000000 | 1.000e2 | 8.868e2 | 1.222e-1 | does not meet |
| 5.000000 | 10000.000000 | 1.000e-2 | 7.206e2 | 9.930e-1 | does not meet |
| 5.000000 | 10000.000000 | 1.000e0 | 4.308e2 | 5.937e-1 | does not meet |
| 5.000000 | 10000.000000 | 1.000e2 | 8.964e1 | 1.235e-1 | does not meet |
| 17.000000 | 1000.000000 | 1.000e-2 | 1.979e1 | 9.609e-1 | does not meet |
| 17.000000 | 1000.000000 | 1.000e0 | 9.091e0 | 4.414e-1 | does not meet |
| 17.000000 | 1000.000000 | 1.000e2 | 8.051e0 | 3.909e-1 | does not meet |
| 17.000000 | 10000.000000 | 1.000e-2 | 2.051e0 | 9.959e-1 | does not meet |
| 17.000000 | 10000.000000 | 1.000e0 | 1.535e0 | 7.452e-1 | does not meet |
| 17.000000 | 10000.000000 | 1.000e2 | 8.074e-1 | 3.920e-1 | meets |
| 27.315495 | 1000.000000 | 1.000e-2 | 2.302e0 | 9.645e-1 | does not meet |
| 27.315495 | 1000.000000 | 1.000e0 | 1.172e0 | 4.910e-1 | does not meet |
| 27.315495 | 1000.000000 | 1.000e2 | 9.963e-1 | 4.175e-1 | meets |
| 27.315495 | 10000.000000 | 1.000e-2 | 2.377e-1 | 9.962e-1 | meets |
| 27.315495 | 10000.000000 | 1.000e0 | 1.884e-1 | 7.897e-1 | meets |
| 27.315495 | 10000.000000 | 1.000e2 | 1.001e-1 | 4.193e-1 | meets |
| 50.000000 | 1000.000000 | 1.000e-2 | 6.971e-1 | 8.579e-1 | meets |
| 50.000000 | 1000.000000 | 1.000e0 | 5.923e-2 | 7.290e-2 | meets |
| 50.000000 | 1000.000000 | 1.000e2 | 4.120e-2 | 5.070e-2 | meets |
| 50.000000 | 10000.000000 | 1.000e-2 | 7.995e-2 | 9.840e-1 | meets |
| 50.000000 | 10000.000000 | 1.000e0 | 2.860e-2 | 3.519e-1 | meets |
| 50.000000 | 10000.000000 | 1.000e2 | 4.155e-3 | 5.114e-2 | meets |

## Averaging time

The baseline gain solution uses the full campaign as its averaging window, which is the PR #34 weight. If the degree-1 gain is constant over a shorter or longer window (planning estimate), the horizon ratio is the 1000 h Fisher ratio times 1000/t. A window longer than the time on which the gain is actually stable is outside this model.

| MHz | t_req (h) | horizon leakage ratio, 1.000000 h | horizon leakage ratio, 10.000000 h | horizon leakage ratio, 100.000000 h | horizon leakage ratio, 1000.000000 h | horizon leakage ratio, 10000.000000 h |
| --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | 7.257e6 | 7.257e6 | 7.257e5 | 7.257e4 | 7.257e3 | 7.257e2 |
| 17.000000 | 2.060e4 | 2.060e4 | 2.060e3 | 2.060e2 | 2.060e1 | 2.060e0 |
| 27.315495 | 2.386e3 | 2.386e3 | 2.386e2 | 2.386e1 | 2.386e0 | 2.386e-1 |
| 50.000000 | 8.125e2 | 8.125e2 | 8.125e1 | 8.125e0 | 8.125e-1 | 8.125e-2 |

## Calibrator flux

The thermal weight is flux_sum / (|S| sqrt(2 dnu t)). A uniform scale of every diffuse weight, diffuse cell, and catalogue flux leaves that ratio unchanged. At scale 10.000000 the gamma-RMS ratio to the baseline is 5.000000 1.000e0, 17.000000 1.000e0, 27.315495 1.000e0, 50.000000 1.000e0 (calculated).

The point-source sweep multiplies only the four catalogue fluxes. The scale factors are planning estimates. The diffuse sky and the noise formula are the existing model. The centre-channel point-source fraction of the flux sum is calculated:

| MHz | point fraction |
| --- | --- |
| 5.000000 | 3.751e-1 |
| 17.000000 | 3.418e-1 |
| 27.315495 | 3.373e-1 |
| 50.000000 | 3.355e-1 |

| MHz | hours | point scale | horizon | horizon ratio | gamma RMS ratio | meets |
| --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | 1000.000000 | 10.000000 | 1.997e3 | 2.752e-1 | 5.207e-1 | does not meet |
| 5.000000 | 1000.000000 | 100.000000 | 1.591e3 | 2.192e-1 | 4.622e-1 | does not meet |
| 5.000000 | 10000.000000 | 10.000000 | 1.997e2 | 2.752e-1 | 5.207e-1 | does not meet |
| 5.000000 | 10000.000000 | 100.000000 | 1.591e2 | 2.192e-1 | 4.622e-1 | does not meet |
| 17.000000 | 1000.000000 | 10.000000 | 3.354e0 | 1.628e-1 | 3.973e-1 | does not meet |
| 17.000000 | 1000.000000 | 100.000000 | 2.431e0 | 1.180e-1 | 3.383e-1 | does not meet |
| 17.000000 | 10000.000000 | 10.000000 | 3.354e-1 | 1.628e-1 | 3.973e-1 | meets |
| 17.000000 | 10000.000000 | 100.000000 | 2.431e-1 | 1.180e-1 | 3.383e-1 | meets |
| 27.315495 | 1000.000000 | 10.000000 | 3.866e-1 | 1.620e-1 | 4.156e-1 | meets |
| 27.315495 | 1000.000000 | 100.000000 | 2.800e-1 | 1.173e-1 | 3.531e-1 | meets |
| 27.315495 | 10000.000000 | 10.000000 | 3.866e-2 | 1.620e-1 | 4.156e-1 | meets |
| 27.315495 | 10000.000000 | 100.000000 | 2.800e-2 | 1.173e-1 | 3.531e-1 | meets |
| 50.000000 | 1000.000000 | 10.000000 | 1.339e-1 | 1.648e-1 | 4.066e-1 | meets |
| 50.000000 | 1000.000000 | 100.000000 | 9.692e-2 | 1.193e-1 | 3.454e-1 | meets |
| 50.000000 | 10000.000000 | 10.000000 | 1.339e-2 | 1.648e-1 | 4.066e-1 | meets |
| 50.000000 | 10000.000000 | 100.000000 | 9.692e-3 | 1.193e-1 | 3.454e-1 | meets |

At 17 MHz, 1000 h, and point scale 10.000000, Fisher/MC is 1.001e0 (calculated).

## What closes

Closes means conservative horizon leakage at or below 1. The prior column is the smallest tested kappa, including zero, whose flat-truth variance leakage meets that line. A reported 0 means the baseline already meets. The checkerboard-total column is the smallest kappa, including zero, whose noise-plus-bias leakage meets. That bias uses the stated checkerboard (planning estimate). The share and point-source columns are the smallest positive strength on those grids, for a flat truth. None on the grid means every tested strength still misses.

| MHz | hours | baseline | smallest prior kappa | checkerboard total | smallest share kappa | smallest point scale | t_req Fisher (h) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | 1000.000000 | does not meet | 1.000e2 | none on the grid | none on the grid | none on the grid | 7.257e6 |
| 5.000000 | 10000.000000 | does not meet | 1.000e3 | none on the grid | none on the grid | none on the grid | 7.257e6 |
| 17.000000 | 1000.000000 | does not meet | 1.000e1 | none on the grid | none on the grid | none on the grid | 2.060e4 |
| 17.000000 | 10000.000000 | does not meet | 1.000e1 | none on the grid | 1.000e2 | 10.000000 | 2.060e4 |
| 27.315495 | 1000.000000 | does not meet | 1.000e0 | none on the grid | 1.000e2 | 10.000000 | 2.386e3 |
| 27.315495 | 10000.000000 | meets | 0 | 0 | 1.000e-2 | 10.000000 | 2.386e3 |
| 50.000000 | 1000.000000 | meets | 0 | 0 | 1.000e-2 | 10.000000 | 8.125e2 |
| 50.000000 | 10000.000000 | meets | 0 | 0 | 1.000e-2 | 10.000000 | 8.125e2 |

## DEC-011 and DEC-010

DEC-011 remains accepted as a reversible decision-point baseline with reliance gated. This note does not change that status and does not open an issue. Gate 1, the shared-position solver, does not by itself retire horizon leakage. At the joint Cramér-Rao position the degree-1 gain solution still misses a horizon ratio of 1 at 5 MHz, at 17 MHz, and at 27.315495 MHz for 1000 h. Gate 2 is the diffuse sky used here. Gate 3 is the separate 5 MHz position allowance. This note does not re-decide it. DEC-010 placement tolerance stays as accepted. A further decision point, not opened here, is whether reliance on DEC-011 should also require an explicit gain-solution noise allocation: averaging time, a slope prior with a stated truth, or calibrator flux.

## Checks

| check | status | detail |
| --- | --- | --- |
| p32_redundancy | pass | margin 214, baselines 276 |
| identity_replay | pass | 17.000000 h=1000.000000 2.019e1 vs pred 2.019e1, z=1.361e-1; 17.000000 h=10000.000000 2.357e0 vs pred 2.357e0, z=4.695e-1; 27.315495 h=1000.000000 2.165e0 vs pred 2.165e0, z=1.727e-1 |
| fisher_mc_p32 | pass | P16 5.000000 leak 9.992e-1 gamma 9.278e-1 beta 9.541e-1; P16 17.000000 leak 1.009e0 gamma 1.013e0 beta 1.027e0; P16 27.315495 leak 1.116e0 gamma 9.454e-1 beta 1.014e0; P16 50.000000 leak 9.477e-1 gamma 1.008e0 beta 8.862e-1; P32 5.000000 leak 9.515e-1 gamma 1.055e0 beta 1.080e0; P32 17.000000 leak 9.321e-1 gamma 1.007e0 beta 9.867e-1; P32 27.315495 leak 9.522e-1 gamma 9.933e-1 beta 9.992e-1; P32 50.000000 leak 1.010e0 gamma 1.005e0 beta 1.047e0; P64 5.000000 leak 1.093e0 gamma 9.555e-1 beta 1.076e0; P64 17.000000 leak 9.775e-1 gamma 9.824e-1 beta 1.012e0; P64 27.315495 leak 1.068e0 gamma 9.596e-1 beta 9.846e-1; P64 50.000000 leak 1.037e0 gamma 9.755e-1 beta 9.595e-1 |
| mc_time_scaling | pass | P32 Monte Carlo 1000 h / 10000 h near 10 |
| jacobi_matches_beamformer | pass | 17 MHz worst relative eigenvalue difference 1.045e-6 |
| uniform_flux_null | pass | scale 10.000000 gamma RMS ratio |
| prior_mc | pass | kappa 1.000e2 Fisher/MC 9.463e-1 |
| prior_monotone | pass | gamma RMS falls as kappa rises at 1000 h |

## Monte Carlo time ratio

White gain noise puts the horizon ratio on a 1/t line, so the 1000 h Monte Carlo divided by the 10000 h Monte Carlo is 10.

| MHz | MC 1000 h / 10000 h |
| --- | --- |
| 5.000000 | 1.003e1 |
| 17.000000 | 1.063e1 |
| 27.315495 | 9.576e0 |
| 50.000000 | 9.420e0 |

