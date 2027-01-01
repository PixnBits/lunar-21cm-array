# Shared-position multi-band calibration (v1)

DEC-011 is accepted (reversible decision-point baseline; reliance gated) by N Oliver on 2026-12-31. Reliance is gated on (1) a demonstrated shared-position multi-band solver, (2) a realistic sky model with re-run epsilon sweeps and leakage budgets, and (3) 5 MHz treated as a special case. The DEC-010 placement tolerance is not relaxed. This study establishes that gate 1 is demonstrated (MC/CRLB 8.593e-1 at 1000 h and 9.469e-1 at 10000 h, calculated; 1000 h and 10000 h are planning estimates), that gate 2 has a first realisation with documented limitations, and that gate 3 (5 MHz) is not met (calculated). Issue #28 remains open ([PixnBits/lunar-21cm-array#28](https://github.com/PixnBits/lunar-21cm-array/issues/28)).

Question: on a diffuse Galactic plus global-HI sky, does a solver that shares element positions across the four clock bands, with a degree-1 complex log-gain in each band, put the residual position error inside the PR #25 degree-1 conservative horizon allowance, and does that residual stay within a small factor of the joint Cramér-Rao bound?

5 MHz does not meet the PR #25 allowance of 1.053e-7 m on the tested grid of 1000 h and 10000 h (calculated). The joint CRLB at 1000 h is 1.528e-6 m and at 10000 h is 4.833e-7 m (calculated). The Monte Carlo position RMS at epsilon = 0 is 1.313e-6 m at 1000 h and 4.577e-7 m at 10000 h (calculated). Closing 5 MHz on the joint CRLB takes 2.107e5 h, and closing it on the Monte Carlo residual takes 1.556e5 h (calculated extrapolations, 1/sqrt(t), noiseless floor removed). The higher bands are in the headline table. They do not change the 5 MHz result.

## Headline

Position RMS is the shared-position residual after the mean translation is removed. It is one number at each integration. The allowance and the leakage are per frequency. Monte Carlo rows use epsilon = 0, sigma = 0.050000 m, and 4 draws (planning estimate of the draw count). The joint CRLB is the unit-gain bound on this sky (calculated).

| MHz | hours | MC RMS (m) | joint CRLB (m) | MC/CRLB | PR #25 (m) | position | MC horizon leakage | leakage | tolerable epsilon at 0.05 m |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | 1000.000000 | 1.313e-6 | 1.528e-6 | 8.593e-1 | 1.053e-7 | does not meet | 7.184e3 | does not meet | 1.000e-8 |
| 5.000000 | 10000.000000 | 4.577e-7 | 4.833e-7 | 9.469e-1 | 1.053e-7 | does not meet | 5.966e2 | does not meet | 1.000e-8 |
| 17.000000 | 1000.000000 | 1.313e-6 | 1.528e-6 | 8.593e-1 | 1.451e-6 | meets (not robust) | 2.113e1 | does not meet | 2.000e-7 |
| 17.000000 | 10000.000000 | 4.577e-7 | 4.833e-7 | 9.469e-1 | 1.451e-6 | meets | 2.703e0 | does not meet | 2.000e-7 |
| 27.315495 | 1000.000000 | 1.313e-6 | 1.528e-6 | 8.593e-1 | 2.994e-6 | meets | 2.312e0 | does not meet | 2.000e-7 |
| 27.315495 | 10000.000000 | 4.577e-7 | 4.833e-7 | 9.469e-1 | 2.994e-6 | meets | 2.054e-1 | meets | 2.000e-7 |
| 50.000000 | 1000.000000 | 1.313e-6 | 1.528e-6 | 8.593e-1 | 2.067e-6 | meets | 8.026e-1 | meets | 2.000e-7 |
| 50.000000 | 10000.000000 | 4.577e-7 | 4.833e-7 | 9.469e-1 | 2.067e-6 | meets | 8.949e-2 | meets | 2.000e-7 |

Position and leakage flags are calculated. A position meet means the printed Monte Carlo RMS is at or below the printed allowance. A leakage meet means the conservative horizon ratio is at or below 1. Tolerable epsilon is the largest fine-grid value at which the noiseless shared solve, at that sigma, keeps the position RMS at or below the allowance and keeps both conservative shell ratios at or below 1. Hours are a planning estimate.

Each clock, stated on its own:

5.000000 MHz: 1000.000000 h position does not meet, horizon leakage does not meet; 10000.000000 h position does not meet, horizon leakage does not meet (calculated).
17.000000 MHz: 1000.000000 h position meets, horizon leakage does not meet; 10000.000000 h position meets, horizon leakage does not meet (calculated).
27.315495 MHz: 1000.000000 h position meets, horizon leakage does not meet; 10000.000000 h position meets, horizon leakage meets (calculated).
50.000000 MHz: 1000.000000 h position meets, horizon leakage meets; 10000.000000 h position meets, horizon leakage meets (calculated).

A position flag compares the Monte Carlo mean with the PR #25 length. A leakage flag compares the conservative horizon ratio with 1. On this sky the two flags can disagree: the PR #25 length was set on the 21-pixel sky. At 17 MHz and 1000 h the Monte Carlo mean is under that length and the joint CRLB is over it. The sample standard deviation of the four position draws at 1000 h is 1.641e-7 m (calculated). The standard error of the mean is that value over sqrt(4). The gap between the mean and the allowance is smaller than that scatter, so the 17 MHz position flag at 1000 h is the printed comparison and not a stable clearance.

## 5 MHz

The 5 MHz clock is the clipped 5–10 MHz band used by the wedge and position studies. Polar free-free transmission at 5 MHz is 7.103e-1 (calculated from tau = (5/3)^{-2.1} = 3.421e-1). On the plane band the transmission is 5.986e-1 (calculated). The noiseless shared solve at sigma = 0.050000 m and epsilon = 0 leaves 5.223e-14 m (calculated), with conservative horizon leakage 1.543e-13 and buffer leakage 2.370e-14 (calculated). That noiseless residual is at or below the allowance.

At 1000 h the Monte Carlo RMS is 1.313e-6 m against the joint CRLB 1.528e-6 m and the allowance 1.053e-7 m (calculated). Conservative horizon leakage is 7.184e3 and buffer leakage is 9.430e2 (calculated). At 10000 h the Monte Carlo RMS is 4.577e-7 m against 4.833e-7 m (calculated). Conservative horizon leakage is 5.966e2 and buffer leakage is 7.408e1 (calculated). The tested grid does not meet the allowance. 1000.000000 h Monte Carlo position does not meet and the joint CRLB does not meet. 10000.000000 h Monte Carlo position does not meet and the joint CRLB does not meet. The ratio of the 1000 h RMS to the 10000 h RMS is 2.870e0 (calculated). White scaling in time is sqrt(10) ≈ 3.162. The sample standard deviations are 1.641e-7 m at 1000 h and 9.345e-8 m at 10000 h (calculated). The departure from sqrt(10) sits inside that four-draw scatter.

The noiseless solve at epsilon = 2.000e-7 and sigma = 0.050000 m leaves 1.218e-6 m and conservative horizon leakage 1.644e2 (calculated). That position residual is the same order as the 1000 h Monte Carlo residual. The thermal horizon leakage is much larger. The CRLB-sized leakage column matches the thermal leakage, and that column refits degree-1 gains to the same noisy visibilities. The thermal leakage is therefore not the position residual alone.

Sky-model tolerance at 5 MHz and sigma = 0.050000 m, noiseless, is 1.000e-8 (calculated). A passing epsilon removes the systematic floor. It does not remove the thermal floor. The integration that puts the joint CRLB on the allowance is 2.107e5 h (outside 1000 h and 10000 h, calculated extrapolation). The integration that puts the demonstrated Monte Carlo residual on the allowance, if the residual keeps the 1/sqrt(t) scaling, is 1.556e5 h (outside 1000 h and 10000 h, calculated extrapolation).

Sigma dependence of the noiseless tolerable epsilon:

| MHz | sigma (m) | tolerable epsilon |
| --- | --- | --- |
| 5.000000 | 1.000e-6 | 1.000e-8 |
| 5.000000 | 1.000e-4 | 1.000e-8 |
| 5.000000 | 0.001000 | 1.000e-8 |
| 5.000000 | 0.010000 | 1.000e-8 |
| 5.000000 | 0.050000 | 1.000e-8 |
| 5.000000 | 0.200000 | 1.000e-8 |
| 17.000000 | 1.000e-6 | 2.000e-7 |
| 17.000000 | 1.000e-4 | 2.000e-7 |
| 17.000000 | 0.001000 | 2.000e-7 |
| 17.000000 | 0.010000 | 2.000e-7 |
| 17.000000 | 0.050000 | 2.000e-7 |
| 17.000000 | 0.200000 | 1.000e-7 |
| 27.315495 | 1.000e-6 | 5.000e-7 |
| 27.315495 | 1.000e-4 | 5.000e-7 |
| 27.315495 | 0.001000 | 5.000e-7 |
| 27.315495 | 0.010000 | 5.000e-7 |
| 27.315495 | 0.050000 | 2.000e-7 |
| 27.315495 | 0.200000 | 2.000e-7 |
| 50.000000 | 1.000e-6 | 2.000e-7 |
| 50.000000 | 1.000e-4 | 2.000e-7 |
| 50.000000 | 0.001000 | 2.000e-7 |
| 50.000000 | 0.010000 | 2.000e-7 |
| 50.000000 | 0.050000 | 2.000e-7 |
| 50.000000 | 0.200000 | 2.000e-7 |

## Gate 4

| hours | MC RMS / joint CRLB | above 2 | trigger at 3 |
| --- | --- | --- | --- |
| 1000.000000 | 8.593e-1 | no | does not fire |
| 10000.000000 | 9.469e-1 | no | does not fire |

The trigger threshold is 3.000000 (planning estimate of the factor named in the gate). It is evaluated at epsilon = 0, where the solver's sky matches the sky that generated the visibilities, and at sigma = 0.050000 m. The same thermal weights enter the Monte Carlo solve and the Cramér-Rao bound. The bound is the unit-gain catalogue bound, the PR #29 convention, extended to this sky (calculated). The Monte Carlo ratio sits below 1. The bound uses unit gains. The draws use the beamformer gain scatter, 0.10 neper in log amplitude, which raises the average weight by a few percent. Four draws then move the mean by about the sample standard error quoted in the 5 MHz section. That is a small-sample fluctuation around the unit-gain bound, not a solver that beats the bound, and not an inefficiency. The trigger does not fire at either integration.

CRLB-predicted leakage holds the position error at the joint CRLB along the true offset, fits degree-1 gains to the same noisy visibilities, and passes those gains through the PR #25 shell engine. The ratio is Monte Carlo horizon leakage divided by that prediction, at epsilon = 0 (calculated). The position ratio is the Gate 4 trigger. A leakage ratio is not read as a solver inefficiency when both leakages sit below 1e-6 of D2s.

| MHz | hours | MC horizon leakage | CRLB-sized horizon leakage | ratio |
| --- | --- | --- | --- | --- |
| 5.000000 | 1000.000000 | 7.184e3 | 6.788e3 | 1.058e0 |
| 5.000000 | 10000.000000 | 5.966e2 | 5.269e2 | 1.132e0 |
| 17.000000 | 1000.000000 | 2.113e1 | 2.019e1 | 1.047e0 |
| 17.000000 | 10000.000000 | 2.703e0 | 2.357e0 | 1.147e0 |
| 27.315495 | 1000.000000 | 2.312e0 | 2.165e0 | 1.068e0 |
| 27.315495 | 10000.000000 | 2.054e-1 | 2.038e-1 | 1.008e0 |
| 50.000000 | 1000.000000 | 8.026e-1 | 7.800e-1 | 1.029e0 |
| 50.000000 | 10000.000000 | 8.949e-2 | 8.635e-2 | 1.036e0 |

## Recovered position RMS

Noiseless shared solves. Two realizations (planning estimate). Epsilon = 0 is a perfect model of this synthetic sky.

| sigma (m) | epsilon | RMS (m) | converged | max iterations |
| --- | --- | --- | --- | --- |
| 1.000e-6 | 0 | 7.485e-15 | yes | 3 |
| 1.000e-6 | 1.000e-7 | 5.620e-7 | yes | 2 |
| 1.000e-6 | 1.000e-6 | 5.620e-6 | yes | 3 |
| 1.000e-6 | 1.000e-5 | 5.620e-5 | yes | 3 |
| 1.000e-4 | 0 | 3.224e-14 | yes | 3 |
| 1.000e-4 | 1.000e-7 | 5.620e-7 | yes | 2 |
| 1.000e-4 | 1.000e-6 | 5.620e-6 | yes | 3 |
| 1.000e-4 | 1.000e-5 | 5.620e-5 | yes | 3 |
| 0.001000 | 0 | 8.142e-15 | yes | 4 |
| 0.001000 | 1.000e-7 | 5.619e-7 | yes | 2 |
| 0.001000 | 1.000e-6 | 5.619e-6 | yes | 3 |
| 0.001000 | 1.000e-5 | 5.619e-5 | yes | 3 |
| 0.010000 | 0 | 6.121e-15 | yes | 5 |
| 0.010000 | 1.000e-7 | 5.618e-7 | yes | 2 |
| 0.010000 | 1.000e-6 | 5.618e-6 | yes | 3 |
| 0.010000 | 1.000e-5 | 5.618e-5 | yes | 3 |
| 0.050000 | 0 | 5.223e-14 | yes | 6 |
| 0.050000 | 1.000e-7 | 6.092e-7 | yes | 2 |
| 0.050000 | 1.000e-6 | 6.092e-6 | yes | 3 |
| 0.050000 | 1.000e-5 | 6.092e-5 | yes | 3 |
| 0.200000 | 0 | 3.459e-14 | yes | 11 |
| 0.200000 | 1.000e-7 | 6.032e-7 | yes | 2 |
| 0.200000 | 1.000e-6 | 6.032e-6 | yes | 3 |
| 0.200000 | 1.000e-5 | 6.032e-5 | yes | 4 |

The full epsilon grid is in the CSV. Convergence requires a position step below 1e-12 m in the noiseless runs, or below 0.1 of the joint CRLB in the noisy runs, and an objective decrease on the last accepted step (calculated). The iteration cap is 14. A hit on that cap would be marked converged = no.

## Sky model

Diffuse pixels: 113 on a direction-cosine step of 0.150000 with l^2 + m^2 at most 0.810000 (calculated count, planning-estimate grid). The legacy sky has 21 pixels at step 0.300000 and radius squared 0.640000 (calculated count, planning-estimate grid). Baseline temperature index 2.500000 (planning estimate, the FV24 exponent). Curvature -0.100000 (planning estimate). Free-free turnover 3.000000 MHz (planning estimate). Global HI center 16.300000 MHz and depth 40.200000 mK are the pathfinder constants (published in sim/pathfinder_ref.py). The Gaussian width is 4.000000 MHz (planning estimate). The trough center falls in the 17.000000 MHz clock band (calculated). D2s = 0.440000 mK^2 (published in sim/pathfinder_ref.py).

One-at-a-time parameter sweep of the joint CRLB at 1000 h. Beta values 2.1, 2.54, and 2.7 are published Guzmán et al. 2011 temperature indices (range 2.1–2.7, mean 2.54, most of the sky 2.5–2.6). The other variants are planning estimates.

| variant | value | class | joint CRLB at 1000 h (m) | ratio | transmission at 5 MHz |
| --- | --- | --- | --- | --- | --- |
| baseline | 2.500000 | planning estimate | 1.528e-6 | 1.000e0 | 7.103e-1 |
| beta_2.1 | 2.100000 | published | 1.528e-6 | 1.000e0 | 7.103e-1 |
| beta_2.54 | 2.540000 | published | 1.528e-6 | 1.000e0 | 7.103e-1 |
| beta_2.7 | 2.700000 | published | 1.528e-6 | 1.000e0 | 7.103e-1 |
| turn_1mhz | 1.000000 | planning estimate | 1.526e-6 | 9.984e-1 | 9.665e-1 |
| turn_6mhz | 6.000000 | planning estimate | 1.537e-6 | 1.006e0 | 2.307e-1 |
| contrast_0.5 | 0.500000 | planning estimate | 1.493e-6 | 9.767e-1 | 7.103e-1 |
| contrast_1.5 | 1.500000 | planning estimate | 1.567e-6 | 1.025e0 | 7.103e-1 |
| gamma_0 | 0 | planning estimate | 1.528e-6 | 1.000e0 | 7.103e-1 |
| gamma_m0.2 | -0.200000 | planning estimate | 1.528e-6 | 1.000e0 | 7.103e-1 |

Beta and gamma leave the joint CRLB unchanged at the printed precision. A spatially uniform spectral rescaling multiplies every component flux at a channel by the same factor, and the visibility weight uses that flux sum, so the log-visibility Fisher does not move (calculated). Turnover and contrast do move it. Free-free absorption is stronger on the plane, and the catalogue sources are not absorbed, so those choices change the spatial mix. The ratios are a few percent across the planning-estimate range.


## Identity

Coupling off, legacy 21-pixel sky, sigma = 0.000100 m, epsilon = 0, realization 0. The solver is sim.position_cal._joint_solve. A second call matches the first. The 50 MHz entry is that solver's iteration-cap residual. The shared solver's noiseless floor at the same sigma is the epsilon = 0 row in the recovery table.

| MHz | per-band RMS (m) | repeat difference (m) |
| --- | --- | --- |
| 5.000000 | 1.666e-13 | 0 |
| 17.000000 | 5.300e-14 | 0 |
| 27.315495 | 1.062e-13 | 0 |
| 50.000000 | 2.002e-10 | 0 |

Legacy joint CRLB, reproduced with the PR #29 Fisher sum:

| hours | legacy joint CRLB (m) |
| --- | --- |
| 1000.000000 | 1.348e-6 |
| 10000.000000 | 4.263e-7 |

Per-band legacy CRLBs use sim.position_cal._crlb_one_hour (calculated).

| MHz | legacy per-band CRLB at 1000 h (m) | at 10000 h (m) |
| --- | --- | --- |
| 5.000000 | 1.179e-5 | 3.727e-6 |
| 17.000000 | 3.620e-6 | 1.145e-6 |
| 27.315495 | 2.127e-6 | 6.727e-7 |
| 50.000000 | 2.194e-6 | 6.937e-7 |

A rigid translation changes the diffuse-sky visibilities by at most 0 (calculated).

Every quantitative row above is calculated, a published constant, or a planning estimate, as labeled in the CSV.
