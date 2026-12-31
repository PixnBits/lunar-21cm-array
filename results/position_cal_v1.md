# Joint position and smooth-gain calibration (v1)

Question: does a joint solve for element positions and degree-1 complex log-gains, fit to a diffuse-plus-point sky, bring residual position error and chromatic leakage inside the conservative allowances of the smoothing study?

Smoothness is inside the least-squares objective. A per-channel redundant solve is not smoothed afterwards. Three modes share the diffuse sky: unsmoothed (positions fixed, one gain per channel), smooth_fixed (degree-1 log-gains, positions fixed at the catalogue), and joint (degree-1 log-gains and positions). The diffuse sweep uses 2 realizations (planning estimate). Identity on the four-source sky uses 16 realizations (planning estimate).

## Anchors

| item | value | unit | class |
| --- | --- | --- | --- |
| diffuse pixels | 21 | 1 | calculated |
| catalogue sources | 4 | 1 | planning estimate |
| PR #24 sigmas | 1.000e-10 1.000e-9 3.000e-9 1.000e-8 3.000e-8 1.000e-7 3.000e-7 1.000e-6 3.000e-6 1.000e-5 | m | planning estimate |
| deployment sigmas | 1.000e-4 0.001000 0.010000 0.050000 0.200000 | m | planning estimate |
| re-place threshold | 0.576400 | m | calculated |
| DEX location | 0.300000 | m | published |
| DEC-009 low | 0.050000 | m | planning estimate |
| DEC-009 high | 0.200000 | m | planning estimate |
| HERA low | 0.004000 | m | published |
| HERA fiducial | 0.020000 | m | published |
| HERA high | 0.100000 | m | published |
| largest PR #25 allowance | 1.682e-5 | m | calculated |

## Degeneracy

A global translation leaves every baseline unchanged, so visibilities are invariant. On this planar core the redundant-only position nullspace is the planar affine family: in-plane rotation, dilation, and shear, the two in-plane translations, the z translation, and two tip-tilts. A known sky model removes every mode except the three translations. Degree-1 gains add a common phase and a common phase slope. They do not restore dilation or shear. The gauge subtracts the antenna-mean of those five null updates after the solve. Dillon et al. 2020 (arXiv:2003.08399) count the gain degeneracies of a planar array. Liu et al. 2010 (arXiv:1001.5268) give the redundant-calibration nullspace this gauge follows.

| MHz | sky nullity | redundant nullity | joint rank | gain rank | translation max | Cholesky minus GE (m) |
| --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | 3 | 9 | 163 | 94 | 0 | 1.005e-12 |
| 17.000000 | 3 | 9 | 163 | 94 | 0 | 3.377e-13 |
| 27.315495 | 3 | 9 | 163 | 94 | 0 | 1.259e-13 |
| 50.000000 | 3 | 9 | 163 | 94 | 0 | 6.346e-14 |

Nullities, ranks, and the translation residual are calculated. The translation test shifts the array by 0.25 m, -0.50 m, and 0.125 m (planning estimate of the probe, not a deployment error).

## Identity

Position solving off and smoothing off, on the four-source sky and the foreground-wedge sigma grid, reproduces the unsmoothed chromatic rows and the four chromatic budgets. The six-point headline is the minimum allowance over half-widths 0.050000, 0.065000, and 0.080000 Mpc^-1 (planning estimate) and over the RMS-normalized Blackman-Harris window and the RMS-normalized mixed window (0.850000 times Blackman-Harris plus 0.150000, planning estimate). The nominal cell is the foreground-wedge sum.

| MHz | unsmoothed horizon SNR=1 (m) | half-width | window | ratio to PR #24 |
| --- | --- | --- | --- | --- |
| 5.000000 | 1.148e-8 | 0.080000 | blackman-harris | 7.671e-1 |
| 17.000000 | 2.123e-7 | 0.080000 | blackman-harris | 5.596e-1 |
| 27.315495 | 7.499e-7 | 0.080000 | mixed | 4.724e-1 |
| 50.000000 | 4.361e-7 | 0.065000 | mixed | 6.608e-1 |

## Recovered position RMS at epsilon = 0

RMS is the root-mean-square of the three-vector error after the mean translation is removed (calculated). Unsmoothed and smooth_fixed do not move positions, so their RMS is the gauge-fixed initial draw.

| MHz | sigma (m) | grid | unsmoothed | smooth_fixed | joint |
| --- | --- | --- | --- | --- | --- |
| 5.000000 | 1.000e-10 | pr24 | 1.340e-10 | 1.340e-10 | 1.044e-13 |
| 5.000000 | 1.000e-9 | pr24 | 1.286e-9 | 1.286e-9 | 9.739e-14 |
| 5.000000 | 3.000e-9 | pr24 | 4.245e-9 | 4.245e-9 | 1.282e-13 |
| 5.000000 | 1.000e-8 | pr24 | 1.401e-8 | 1.401e-8 | 1.272e-13 |
| 5.000000 | 3.000e-8 | pr24 | 4.368e-8 | 4.368e-8 | 1.327e-13 |
| 5.000000 | 1.000e-7 | pr24 | 1.347e-7 | 1.347e-7 | 1.026e-13 |
| 5.000000 | 3.000e-7 | pr24 | 3.921e-7 | 3.921e-7 | 1.214e-13 |
| 5.000000 | 1.000e-6 | pr24 | 1.223e-6 | 1.223e-6 | 6.233e-13 |
| 5.000000 | 3.000e-6 | pr24 | 4.383e-6 | 4.383e-6 | 9.377e-12 |
| 5.000000 | 1.000e-5 | pr24 | 1.262e-5 | 1.262e-5 | 7.048e-11 |
| 5.000000 | 1.000e-4 | deploy | 1.325e-4 | 1.325e-4 | 1.513e-13 |
| 5.000000 | 0.001000 | deploy | 1.364e-3 | 1.364e-3 | 1.068e-13 |
| 5.000000 | 0.010000 | deploy | 1.327e-2 | 1.327e-2 | 1.194e-13 |
| 5.000000 | 0.050000 | deploy | 7.108e-2 | 7.108e-2 | 1.365e-13 |
| 5.000000 | 0.200000 | deploy | 2.824e-1 | 2.824e-1 | 1.845e-13 |
| 17.000000 | 1.000e-10 | pr24 | 1.251e-10 | 1.251e-10 | 6.215e-14 |
| 17.000000 | 1.000e-9 | pr24 | 1.396e-9 | 1.396e-9 | 9.169e-14 |
| 17.000000 | 3.000e-9 | pr24 | 4.624e-9 | 4.624e-9 | 6.897e-14 |
| 17.000000 | 1.000e-8 | pr24 | 1.391e-8 | 1.391e-8 | 7.537e-14 |
| 17.000000 | 3.000e-8 | pr24 | 3.503e-8 | 3.503e-8 | 5.196e-14 |
| 17.000000 | 1.000e-7 | pr24 | 1.356e-7 | 1.356e-7 | 5.281e-14 |
| 17.000000 | 3.000e-7 | pr24 | 4.234e-7 | 4.234e-7 | 1.597e-13 |
| 17.000000 | 1.000e-6 | pr24 | 1.344e-6 | 1.344e-6 | 1.179e-12 |
| 17.000000 | 3.000e-6 | pr24 | 4.012e-6 | 4.012e-6 | 9.385e-12 |
| 17.000000 | 1.000e-5 | pr24 | 1.178e-5 | 1.178e-5 | 8.479e-11 |
| 17.000000 | 1.000e-4 | deploy | 1.158e-4 | 1.158e-4 | 6.153e-14 |
| 17.000000 | 0.001000 | deploy | 1.514e-3 | 1.514e-3 | 7.008e-14 |
| 17.000000 | 0.010000 | deploy | 1.468e-2 | 1.468e-2 | 1.195e-13 |
| 17.000000 | 0.050000 | deploy | 5.990e-2 | 5.990e-2 | 6.881e-14 |
| 17.000000 | 0.200000 | deploy | 2.473e-1 | 2.473e-1 | 8.412e-14 |
| 27.315495 | 1.000e-10 | pr24 | 1.355e-10 | 1.355e-10 | 6.107e-14 |
| 27.315495 | 1.000e-9 | pr24 | 1.246e-9 | 1.246e-9 | 7.049e-14 |
| 27.315495 | 3.000e-9 | pr24 | 4.326e-9 | 4.326e-9 | 4.647e-14 |
| 27.315495 | 1.000e-8 | pr24 | 1.477e-8 | 1.477e-8 | 6.011e-14 |
| 27.315495 | 3.000e-8 | pr24 | 3.871e-8 | 3.871e-8 | 6.268e-14 |
| 27.315495 | 1.000e-7 | pr24 | 1.222e-7 | 1.222e-7 | 4.514e-14 |
| 27.315495 | 3.000e-7 | pr24 | 4.127e-7 | 4.127e-7 | 9.552e-14 |
| 27.315495 | 1.000e-6 | pr24 | 1.527e-6 | 1.527e-6 | 7.601e-13 |
| 27.315495 | 3.000e-6 | pr24 | 4.152e-6 | 4.152e-6 | 6.999e-12 |
| 27.315495 | 1.000e-5 | pr24 | 1.346e-5 | 1.346e-5 | 1.118e-10 |
| 27.315495 | 1.000e-4 | deploy | 1.374e-4 | 1.374e-4 | 8.198e-14 |
| 27.315495 | 0.001000 | deploy | 1.367e-3 | 1.367e-3 | 8.770e-14 |
| 27.315495 | 0.010000 | deploy | 1.330e-2 | 1.330e-2 | 1.140e-13 |
| 27.315495 | 0.050000 | deploy | 6.607e-2 | 6.607e-2 | 4.897e-14 |
| 27.315495 | 0.200000 | deploy | 2.673e-1 | 2.673e-1 | 7.990e-14 |
| 50.000000 | 1.000e-10 | pr24 | 1.431e-10 | 1.431e-10 | 3.423e-14 |
| 50.000000 | 1.000e-9 | pr24 | 1.421e-9 | 1.421e-9 | 2.842e-14 |
| 50.000000 | 3.000e-9 | pr24 | 4.041e-9 | 4.041e-9 | 3.092e-14 |
| 50.000000 | 1.000e-8 | pr24 | 1.491e-8 | 1.491e-8 | 1.990e-14 |
| 50.000000 | 3.000e-8 | pr24 | 3.887e-8 | 3.887e-8 | 4.599e-14 |
| 50.000000 | 1.000e-7 | pr24 | 1.468e-7 | 1.468e-7 | 8.186e-13 |
| 50.000000 | 3.000e-7 | pr24 | 4.174e-7 | 4.174e-7 | 6.114e-12 |
| 50.000000 | 1.000e-6 | pr24 | 1.172e-6 | 1.172e-6 | 8.403e-11 |
| 50.000000 | 3.000e-6 | pr24 | 4.156e-6 | 4.156e-6 | 6.117e-10 |
| 50.000000 | 1.000e-5 | pr24 | 1.394e-5 | 1.394e-5 | 7.198e-9 |
| 50.000000 | 1.000e-4 | deploy | 1.431e-4 | 1.431e-4 | 1.072e-10 |
| 50.000000 | 0.001000 | deploy | 1.488e-3 | 1.488e-3 | 7.645e-12 |
| 50.000000 | 0.010000 | deploy | 1.295e-2 | 1.295e-2 | 2.212e-14 |
| 50.000000 | 0.050000 | deploy | 8.025e-2 | 8.025e-2 | 7.358e-14 |
| 50.000000 | 0.200000 | deploy | 2.726e-1 | 2.726e-1 | 3.554e-14 |

At 50.000000 MHz and epsilon = 0 the joint recovered RMS is 8.186e-13 m at sigma 1.000e-7 m, 8.403e-11 m at 1.000e-6 m, and 7.198e-9 m at 1.000e-5 m, against 3.554e-14 m at 0.200000 m (calculated). That elevation is an iteration-cap residual, not a stopping-tolerance residual. At epsilon = 0 the cap is 1 when sigma is at most 1.000e-5 m and 2 at 1.000e-4 m. The residual stays far below the PR #25 allowance of 2.067e-6 m at this frequency (calculated).

## Allowances at selected sky-model errors

Each allowance is the minimum over the six shell and window cells (calculated). Status above means the ratio stays at or under the target through 0.200000 m. Status below means the ratio is already over the target at 1.000e-10 m. No allowance is extrapolated past the computed sigmas.

| MHz | epsilon | mode | horizon SNR=1 status | horizon SNR=1 (m) | buffer SNR=1 (m) |
| --- | --- | --- | --- | --- | --- |
| 5.000000 | 0 | unsmoothed | inside | 1.496e-8 | 1.991e-8 |
| 5.000000 | 0 | smooth_fixed | inside | 1.178e-7 | 4.523e-7 |
| 5.000000 | 0 | joint | above | above | above |
| 5.000000 | 1.000e-6 | unsmoothed | inside | 1.496e-8 | 1.991e-8 |
| 5.000000 | 1.000e-6 | smooth_fixed | below | below | below |
| 5.000000 | 1.000e-6 | joint | below | below | below |
| 5.000000 | 1.000e-4 | unsmoothed | inside | 1.496e-8 | 1.991e-8 |
| 5.000000 | 1.000e-4 | smooth_fixed | below | below | below |
| 5.000000 | 1.000e-4 | joint | below | below | below |
| 5.000000 | 0.010000 | unsmoothed | inside | 1.496e-8 | 1.991e-8 |
| 5.000000 | 0.010000 | smooth_fixed | below | below | below |
| 5.000000 | 0.010000 | joint | below | below | below |
| 17.000000 | 0 | unsmoothed | inside | 1.291e-7 | 2.858e-7 |
| 17.000000 | 0 | smooth_fixed | inside | 1.608e-6 | 9.969e-6 |
| 17.000000 | 0 | joint | above | above | above |
| 17.000000 | 1.000e-6 | unsmoothed | inside | 1.291e-7 | 2.858e-7 |
| 17.000000 | 1.000e-6 | smooth_fixed | below | below | 7.993e-6 |
| 17.000000 | 1.000e-6 | joint | below | below | above |
| 17.000000 | 1.000e-4 | unsmoothed | inside | 1.291e-7 | 2.858e-7 |
| 17.000000 | 1.000e-4 | smooth_fixed | below | below | below |
| 17.000000 | 1.000e-4 | joint | below | below | below |
| 17.000000 | 0.010000 | unsmoothed | inside | 1.291e-7 | 2.858e-7 |
| 17.000000 | 0.010000 | smooth_fixed | below | below | below |
| 17.000000 | 0.010000 | joint | below | below | below |
| 27.315495 | 0 | unsmoothed | inside | 3.609e-7 | 7.722e-7 |
| 27.315495 | 0 | smooth_fixed | inside | 3.095e-6 | 1.977e-5 |
| 27.315495 | 0 | joint | above | above | above |
| 27.315495 | 1.000e-6 | unsmoothed | inside | 3.609e-7 | 7.722e-7 |
| 27.315495 | 1.000e-6 | smooth_fixed | inside | 2.414e-6 | 1.927e-5 |
| 27.315495 | 1.000e-6 | joint | above | above | above |
| 27.315495 | 1.000e-4 | unsmoothed | inside | 3.609e-7 | 7.722e-7 |
| 27.315495 | 1.000e-4 | smooth_fixed | below | below | below |
| 27.315495 | 1.000e-4 | joint | below | below | below |
| 27.315495 | 0.010000 | unsmoothed | inside | 3.609e-7 | 7.722e-7 |
| 27.315495 | 0.010000 | smooth_fixed | below | below | below |
| 27.315495 | 0.010000 | joint | below | below | below |
| 50.000000 | 0 | unsmoothed | inside | 5.189e-7 | 1.452e-6 |
| 50.000000 | 0 | smooth_fixed | inside | 2.604e-6 | 8.793e-6 |
| 50.000000 | 0 | joint | above | above | above |
| 50.000000 | 1.000e-6 | unsmoothed | inside | 5.189e-7 | 1.452e-6 |
| 50.000000 | 1.000e-6 | smooth_fixed | inside | 2.646e-7 | 7.959e-6 |
| 50.000000 | 1.000e-6 | joint | above | above | above |
| 50.000000 | 1.000e-4 | unsmoothed | inside | 5.189e-7 | 1.452e-6 |
| 50.000000 | 1.000e-4 | smooth_fixed | below | below | below |
| 50.000000 | 1.000e-4 | joint | below | below | below |
| 50.000000 | 0.010000 | unsmoothed | inside | 5.189e-7 | 1.452e-6 |
| 50.000000 | 0.010000 | smooth_fixed | below | below | below |
| 50.000000 | 0.010000 | joint | below | below | below |

## Thermal floor

The visibility noise is the radiometer equation. Per-baseline real and imaginary parts in kelvin have standard deviation T_sys / sqrt(2 dnu t) (calculated). dnu is the 21-channel spacing of the clipped band (calculated). The zero-spacing visibility is scaled to T_sys so the position solution can be quoted in kelvin (planning estimate). T_sys cancels in the high-SNR weight. The Cramér-Rao bound is the linearized Fisher matrix at the catalogue and at unit gains, after the mean translation is removed (calculated). Monte Carlo draws use the same gain and position seeds as the noiseless sweep, with high-SNR noise on ln|V| and arg V (calculated). A weighted iteration stops when the position step drops below 0.100000 of that bound, or after 14 iterations (planning estimate).

| MHz | hours | CRLB RMS at 0.05 m start (m) | Monte Carlo RMS (m) |
| --- | --- | --- | --- |
| 5.000000 | 1.000000 | 3.727e-4 | 4.516e-4 |
| 5.000000 | 10.000000 | 1.179e-4 | 1.129e-4 |
| 5.000000 | 100.000000 | 3.727e-5 | 3.662e-5 |
| 5.000000 | 1000.000000 | 1.179e-5 | 1.186e-5 |
| 5.000000 | 10000.000000 | 3.727e-6 | 3.542e-6 |
| 17.000000 | 1.000000 | 1.145e-4 | 1.211e-4 |
| 17.000000 | 10.000000 | 3.620e-5 | 3.660e-5 |
| 17.000000 | 100.000000 | 1.145e-5 | 9.309e-6 |
| 17.000000 | 1000.000000 | 3.620e-6 | 3.610e-6 |
| 17.000000 | 10000.000000 | 1.145e-6 | 1.159e-6 |
| 27.315495 | 1.000000 | 6.727e-5 | 6.722e-5 |
| 27.315495 | 10.000000 | 2.127e-5 | 2.160e-5 |
| 27.315495 | 100.000000 | 6.727e-6 | 5.024e-6 |
| 27.315495 | 1000.000000 | 2.127e-6 | 2.155e-6 |
| 27.315495 | 10000.000000 | 6.727e-7 | 6.184e-7 |
| 50.000000 | 1.000000 | 6.937e-5 | 6.412e-5 |
| 50.000000 | 10.000000 | 2.194e-5 | 2.036e-5 |
| 50.000000 | 100.000000 | 6.937e-6 | 6.560e-6 |
| 50.000000 | 1000.000000 | 2.194e-6 | 1.932e-6 |
| 50.000000 | 10000.000000 | 6.937e-7 | 6.754e-7 |

## Verdict

| MHz | joint RMS at 0.20 m, eps 0 | joint horizon SNR=1 | smooth_fixed horizon SNR=1 | unsmoothed horizon SNR=1 | PR #25 poly:1 horizon SNR=1 | CRLB at 1000 h | largest eps, horizon SNR=1 at 0.05 m | largest eps, all four budgets at 0.05 m | hours for CRLB under PR #25 | noiseless RMS inside PR #25 | leakage meets 0.20 m |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | 1.845e-13 | above | 1.178e-7 | 1.496e-8 | 1.053e-7 | 1.179e-5 | 0 | 0 | none | yes | yes |
| 17.000000 | 8.412e-14 | above | 1.608e-6 | 1.291e-7 | 1.451e-6 | 3.620e-6 | 1.000e-7 | 1.000e-8 | 10000.000000 | yes | yes |
| 27.315495 | 7.990e-14 | above | 3.095e-6 | 3.609e-7 | 2.994e-6 | 2.127e-6 | 1.000e-6 | 1.000e-7 | 1000.000000 | yes | yes |
| 50.000000 | 3.554e-14 | above | 2.604e-6 | 5.189e-7 | 2.067e-6 | 2.194e-6 | 1.000e-6 | 1.000e-7 | 10000.000000 | yes | yes |

Joint leakage over signal on the nominal shell, half-width 0.050000 Mpc^-1 with the Blackman-Harris window (calculated). The allowance columns above are the six-point minimum, not this one cell.

| MHz | horizon, sigma 1e-6, eps 0 | buffer, sigma 1e-6, eps 0 | horizon, sigma 0.05, eps 0 | buffer, sigma 0.05, eps 0 | horizon, sigma 0.05, eps 1e-2 | buffer, sigma 0.05, eps 1e-2 |
| --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | 4.507e-14 | 1.054e-14 | 1.920e-14 | 1.089e-14 | 9.063e8 | 7.981e4 |
| 17.000000 | 2.977e-16 | 2.041e-17 | 3.184e-17 | 1.606e-17 | 4.595e5 | 1.161e2 |
| 27.315495 | 4.526e-16 | 2.636e-18 | 6.771e-18 | 1.806e-18 | 2.378e5 | 1.714e0 |
| 50.000000 | 1.511e-10 | 2.044e-11 | 5.822e-17 | 8.200e-18 | 1.054e7 | 1.361e6 |

A yes under noiseless RMS inside PR #25, or under leakage meets 0.20 m, is calculated on this grid. It is not a published measurement of a lunar array. The largest-epsilon columns use 0.050000 m (planning estimate, the DEC-009 low edge). The first of those columns is the horizon SNR=1 budget alone. The second requires horizon and buffer at both SNR = 1 and SNR = 5. The epsilon grid is decade-spaced (0, 1.000e-8, 1.000e-7, 1.000e-6, 1.000e-5, 1.000e-4, 0.001000, 0.010000; planning estimate), so these tolerances are resolved only to within a decade (calculated).

The full (sigma, epsilon, shell) table is `results/position_cal_v1.csv`.

## Joint multi-band Cramér-Rao bound

Element positions are shared across the four clock bands. Each band keeps its own degree-1 log-gain. The bands are independent measurements, so the joint Fisher information for the shared positions is the sum of the per-band position information after those gains are marginalized (calculated). The per-band information uses the same unit-gain, catalogue, gauge-fixed Fisher matrix as the per-band bound. The joint figure is a Cramér-Rao bound for that shared-position model. It is not a demonstrated solver result. The solver in this study solves each band separately.

The per-band bound meets the PR #25 allowance at 27.315495 MHz at 1000 h, 17.000000 MHz at 10000 h, 27.315495 MHz at 10000 h, 50.000000 MHz at 10000 h, and does not meet it at 5.000000 MHz at 1000 h, 17.000000 MHz at 1000 h, 50.000000 MHz at 1000 h, 5.000000 MHz at 10000 h (calculated).

| MHz | hours | per-band CRLB (m) | joint CRLB (m) | PR #25 allowance (m) | per-band | joint |
| --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | 1000.000000 | 1.179e-5 | 1.348e-6 | 1.053e-7 | does not meet | does not meet |
| 17.000000 | 1000.000000 | 3.620e-6 | 1.348e-6 | 1.451e-6 | does not meet | meets |
| 27.315495 | 1000.000000 | 2.127e-6 | 1.348e-6 | 2.994e-6 | meets | meets |
| 50.000000 | 1000.000000 | 2.194e-6 | 1.348e-6 | 2.067e-6 | does not meet | meets |
| 5.000000 | 10000.000000 | 3.727e-6 | 4.263e-7 | 1.053e-7 | does not meet | does not meet |
| 17.000000 | 10000.000000 | 1.145e-6 | 4.263e-7 | 1.451e-6 | meets | meets |
| 27.315495 | 10000.000000 | 6.727e-7 | 4.263e-7 | 2.994e-6 | meets | meets |
| 50.000000 | 10000.000000 | 6.937e-7 | 4.263e-7 | 2.067e-6 | meets | meets |

Every entry in the table is calculated. A meets entry means the printed bound is at or below the printed PR #25 degree-1 conservative horizon allowance. The joint bound changes the per-band result at 17.000000 MHz at 1000 h (does not meet per band, meets for the joint bound); 50.000000 MHz at 1000 h (does not meet per band, meets for the joint bound) (calculated).
