# P32 beamformer, redundant calibration, and pipeline (v1)

Calculated quantities use `sim.beamformer_cal`. The element pattern is isotropic. The DEC-008 element pattern is not applied. Layout, spacing, correlator constants, and the voltage rate are taken from `sim.pathfinder_ref`. The clock model is taken from `sim.halo_link`. No compute hardware is selected. The clock is the DEC-006 first-order model, not a measured oscillator.

## Geometry

Geometry (calculated). The 6 by 4 core at 17 m and the 8-element 500 m ring are planning estimates from DEC-005. U identifies b with -b. Margin = 276 - (24 + U). Mean redundancy is the mean of the group counts.

| Quantity | Value |
| --- | --- |
| Core elements | 24 |
| Halo elements | 8 |
| Core extent x (m) | 85.0000 |
| Core extent y (m) | 51.0000 |
| b max core (m) | 99.126 |
| b max full (m) | 1000.000 |
| Core baselines | 276 |
| Core-halo baselines | 192 |
| Halo-halo baselines | 28 |
| Total baselines | 496 |
| Unique core groups U | 38 |
| Redundancy margin | 214 |
| Min redundancy | 1 |
| Max redundancy | 20 |
| Mean redundancy | 7.263158 |
| Unique core-halo groups | 96 |
| Core-halo singletons | 0 |
| Unique halo-halo groups | 16 |
| Halo-halo singletons | 4 |
| Halo-halo pairs | 12 |
| Core-halo groups shared with the core | 0 |
| Halo-halo groups shared with the core | 0 |

Core-halo and halo-halo baselines are not all unique once b is identified with -b. The P32 layout is centrosymmetric, so each core-halo vector is the negative of another core-halo vector. All 192 core-halo baselines form 96 groups of redundancy 2. 4 halo-halo baselines are unique (the diameters). The other halo-halo baselines form 12 groups of redundancy 2. No halo baseline coincides with a core group (calculated).

Core redundant groups, canonical (dx, dy), with b identified with -b (calculated).

| Group | dx (m) | dy (m) | Length (m) | Count |
| --- | --- | --- | --- | --- |
| 0 | 0.0000 | 17.0000 | 17.0000 | 18 |
| 1 | 17.0000 | 0.0000 | 17.0000 | 20 |
| 2 | 17.0000 | -17.0000 | 24.0416 | 15 |
| 3 | 17.0000 | 17.0000 | 24.0416 | 15 |
| 4 | 0.0000 | 34.0000 | 34.0000 | 12 |
| 5 | 34.0000 | 0.0000 | 34.0000 | 16 |
| 6 | 17.0000 | -34.0000 | 38.0132 | 10 |
| 7 | 17.0000 | 34.0000 | 38.0132 | 10 |
| 8 | 34.0000 | -17.0000 | 38.0132 | 12 |
| 9 | 34.0000 | 17.0000 | 38.0132 | 12 |
| 10 | 34.0000 | -34.0000 | 48.0833 | 8 |
| 11 | 34.0000 | 34.0000 | 48.0833 | 8 |
| 12 | 0.0000 | 51.0000 | 51.0000 | 6 |
| 13 | 51.0000 | 0.0000 | 51.0000 | 12 |
| 14 | 17.0000 | -51.0000 | 53.7587 | 5 |
| 15 | 17.0000 | 51.0000 | 53.7587 | 5 |
| 16 | 51.0000 | -17.0000 | 53.7587 | 9 |
| 17 | 51.0000 | 17.0000 | 53.7587 | 9 |
| 18 | 34.0000 | -51.0000 | 61.2944 | 4 |
| 19 | 34.0000 | 51.0000 | 61.2944 | 4 |
| 20 | 51.0000 | -34.0000 | 61.2944 | 6 |
| 21 | 51.0000 | 34.0000 | 61.2944 | 6 |
| 22 | 68.0000 | 0.0000 | 68.0000 | 8 |
| 23 | 68.0000 | -17.0000 | 70.0928 | 6 |
| 24 | 68.0000 | 17.0000 | 70.0928 | 6 |
| 25 | 51.0000 | -51.0000 | 72.1249 | 3 |
| 26 | 51.0000 | 51.0000 | 72.1249 | 3 |
| 27 | 68.0000 | -34.0000 | 76.0263 | 4 |
| 28 | 68.0000 | 34.0000 | 76.0263 | 4 |
| 29 | 68.0000 | -51.0000 | 85.0000 | 2 |
| 30 | 68.0000 | 51.0000 | 85.0000 | 2 |
| 31 | 85.0000 | 0.0000 | 85.0000 | 4 |
| 32 | 85.0000 | -17.0000 | 86.6833 | 3 |
| 33 | 85.0000 | 17.0000 | 86.6833 | 3 |
| 34 | 85.0000 | -34.0000 | 91.5478 | 2 |
| 35 | 85.0000 | 34.0000 | 91.5478 | 2 |
| 36 | 85.0000 | -51.0000 | 99.1262 | 1 |
| 37 | 85.0000 | 51.0000 | 99.1262 | 1 |

## Grating lobes

The first grating condition for spacing s = 17.0000 m is λ = s, so ν = c/s = 17.634850 MHz (calculated). The first core grating lobe lies inside the visible hemisphere when λ/s < 1. On the horizon, λ/s = 1, which is not inside.

| Frequency (MHz) | lambda (m) | lambda/s | Inside |
| --- | --- | --- | --- |
| 5.000000 | 59.9585 | 3.526970 | no |
| 10.000000 | 29.9792 | 1.763485 | no |
| 17.000000 | 17.6349 | 1.037344 | no |
| 27.315495 | 10.9752 | 0.645599 | yes |
| 30.000000 | 9.9931 | 0.587828 | yes |
| 40.000000 | 7.4948 | 0.440871 | yes |
| 50.000000 | 5.9958 | 0.352697 | yes |

## Synthesized beam

Zenith-phased PSF, normalized to 1 at (l, m) = (0, 0) (calculated). The sum is over unordered baselines of w cos(2π (dx l + dy m) / λ). The cosine is even, so b and -b are both included. Natural weighting gives every unordered baseline weight 1. Uniform weighting gives each core redundant group total weight 1 and each unordered halo baseline total weight 1, even when two halo baselines are geometric negatives. An optional Gaussian taper exp(-|b|^2 / (2 σ^2)) with σ = 0.5 b_max is defined and is not applied to this table. The element pattern is isotropic. FWHM is the sky angle 2 arcsin(l_half) in degrees, where the cut first falls through 0.5. The main lobe is the interior of the first radial minimum after the profile has fallen below half power. The peak sidelobe is the maximum of |PSF| outside that boundary, reported as 20 log10(|PSF|). The search is restricted to l >= 0 and m >= 0. The layout is symmetric under reflection through both axes, so the other quadrants repeat the peak. If several points share that maximum, the reported location is the one with larger l, then larger m. For the regular core that tie selects a grating replica (n λ/s, p λ/s), which can be a higher order than the first. Because the cosine sum is already a power response, a power ratio in decibels is 10 log10(|PSF|), half of the 20 log10 column.

| Frequency (MHz) | Subset | Weight | FWHM l (deg) | FWHM m (deg) | Sidelobe (dB) | l | m |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | core | natural | 29.6960 | 45.9684 | -27.2346 | 0.448927 | 0.882496 |
| 5.000000 | core | uniform | 22.1982 | 35.3815 | -12.0682 | 0.000000 | 0.727741 |
| 5.000000 | full | natural | 5.6761 | 5.7650 | -2.4251 | 0.000000 | 0.145446 |
| 5.000000 | full | uniform | 3.4675 | 3.4770 | -3.3233 | 0.000000 | 0.348079 |
| 10.000000 | core | natural | 14.7228 | 22.5173 | -27.2346 | 0.292984 | 0.453653 |
| 10.000000 | core | uniform | 11.0469 | 17.4787 | -12.0682 | 0.000000 | 0.363870 |
| 10.000000 | full | natural | 2.8372 | 2.8816 | -2.4251 | 0.000000 | 0.072723 |
| 10.000000 | full | uniform | 1.7336 | 1.7383 | -3.3233 | 0.000000 | 0.174040 |
| 17.000000 | core | natural | 8.6449 | 13.1895 | -0.5847 | 0.000000 | 1.000000 |
| 17.000000 | core | uniform | 6.4916 | 10.2554 | -0.9212 | 0.000000 | 1.000000 |
| 17.000000 | full | natural | 1.6688 | 1.6949 | -1.8555 | 0.020804 | 0.999784 |
| 17.000000 | full | uniform | 1.0197 | 1.0225 | -2.8150 | 0.021091 | 0.999778 |
| 27.315495 | core | natural | 5.3771 | 8.1975 | 0.0000 | 0.645599 | 0.645599 |
| 27.315495 | core | uniform | 4.0388 | 6.3773 | 0.0000 | 0.645599 | 0.645599 |
| 27.315495 | full | natural | 1.0386 | 1.0548 | -0.2195 | 0.636646 | 0.636544 |
| 27.315495 | full | uniform | 0.6346 | 0.6364 | -0.1797 | 0.636543 | 0.636496 |
| 30.000000 | core | natural | 4.8956 | 7.4628 | 0.0000 | 0.587828 | 0.587828 |
| 30.000000 | core | uniform | 3.6772 | 5.8061 | 0.0000 | 0.587828 | 0.587828 |
| 30.000000 | full | natural | 0.9456 | 0.9604 | -0.2195 | 0.579677 | 0.579584 |
| 30.000000 | full | uniform | 0.5778 | 0.5794 | -0.1797 | 0.579582 | 0.579540 |
| 40.000000 | core | natural | 3.6712 | 5.5954 | 0.0000 | 0.881743 | 0.440871 |
| 40.000000 | core | uniform | 2.7577 | 4.3538 | 0.0000 | 0.881743 | 0.440871 |
| 40.000000 | full | natural | 0.7092 | 0.7203 | -0.2195 | 0.434758 | 0.434688 |
| 40.000000 | full | uniform | 0.4334 | 0.4346 | -0.1797 | 0.434687 | 0.434655 |
| 50.000000 | core | natural | 2.9368 | 4.4757 | 0.0000 | 0.705394 | 0.705394 |
| 50.000000 | core | uniform | 2.2061 | 3.4827 | 0.0000 | 0.705394 | 0.705394 |
| 50.000000 | full | natural | 0.5674 | 0.5763 | -0.2195 | 0.347806 | 0.347750 |
| 50.000000 | full | uniform | 0.3467 | 0.3476 | -0.1797 | 0.347749 | 0.347724 |

Full-array resolution and sidelobes relative to the core (calculated). The FWHM ratio is full/core. The sidelobe difference is full minus core, in the 20 log10 column.

| Frequency (MHz) | Weight | FWHM l ratio | FWHM m ratio | Sidelobe full - core (dB) |
| --- | --- | --- | --- | --- |
| 5.000000 | natural | 0.191141 | 0.125412 | 24.8095 |
| 5.000000 | uniform | 0.156207 | 0.098272 | 8.7448 |
| 10.000000 | natural | 0.192707 | 0.127972 | 24.8095 |
| 10.000000 | uniform | 0.156927 | 0.099453 | 8.7448 |
| 17.000000 | natural | 0.193042 | 0.128506 | -1.2708 |
| 17.000000 | uniform | 0.157082 | 0.099704 | -1.8939 |
| 27.315495 | natural | 0.193150 | 0.128678 | -0.2195 |
| 27.315495 | uniform | 0.157132 | 0.099785 | -0.1797 |
| 30.000000 | natural | 0.193162 | 0.128696 | -0.2195 |
| 30.000000 | uniform | 0.157138 | 0.099794 | -0.1797 |
| 40.000000 | natural | 0.193187 | 0.128735 | -0.2195 |
| 40.000000 | uniform | 0.157149 | 0.099812 | -0.1797 |
| 50.000000 | natural | 0.193198 | 0.128753 | -0.2195 |
| 50.000000 | uniform | 0.157155 | 0.099821 | -0.1797 |

## Redundant calibration

Measurement model V_ij = g_i conj(g_j) y_(i-j) + n_ij (published form; Dillon et al. 2020 eq. 1). Log-amplitude: ln|V_ij| = η_i + η_j + ln|y_α|. Phase: arg(V_ij) = φ_i - φ_j + θ_α, with the ordered pair oriented so that the baseline vector equals the canonical group vector. Inside a group, phases are unwrapped onto the branch of the reference baseline, the lowest oriented antenna pair. The group median is not subtracted. The normal equations are solved by Gaussian elimination with full pivoting. Free variables are set to 0. Nullity is the count of Jacobi eigenvalues of the normal matrix below 1.000e-8 times the largest eigenvalue. The design matrix does not depend on frequency. Four real degeneracies per frequency and polarization are the published count for a planar array (Liu et al. 2010; Dillon et al. 2020). This solve is one polarization.

| System | Unknowns | Equations | Rank | Nullity | Null residual | Independent |
| --- | --- | --- | --- | --- | --- | --- |
| log-amplitude | 62 | 276 | 61 | 1 | 0 | yes |
| phase | 62 | 276 | 59 | 3 | 0 | yes |

Synthetic gains use log-amplitude scatter 0.100000 neper and phase scatter 20.0000 deg (planning estimates), seed 20261229, generator random.Random. The sky is four off-zenith point sources (planning estimates). Complex noise is circular Gaussian with per-visibility SNR defined by E[|n|^2] = (|V| / SNR)^2. The SNR curve is at 17.000000 MHz with no position error, averaged over 16 realizations (planning estimate). RMS is the mean, over realizations, of the per-realization RMS over the 24 core elements after the gain-error vector is projected orthogonal to the degeneracy subspace. Amplitude RMS is in dB, (20 / ln 10) times the RMS log-amplitude error. Noiseless, unperturbed recovery at that frequency is 2.270e-15 dB and 2.355e-14 deg (calculated).

| SNR | Amplitude RMS (dB) | Phase RMS (deg) |
| --- | --- | --- |
| 1 | 1.071855 | 13.215947 |
| 3 | 0.465721 | 2.709713 |
| 10 | 0.137077 | 0.785870 |
| 30 | 0.045107 | 0.260522 |
| 100 | 0.013582 | 0.075266 |
| 1000 | 0.001360 | 0.007184 |

Position errors are independent Gaussian draws on each core coordinate, with the stated standard deviation (planning estimates). True visibilities use the perturbed positions. Grouping uses the nominal grid. The noisy case uses SNR 30 (planning estimate). The phase scale is 2π σ √2 / λ in degrees (calculated): one baseline coordinate has standard deviation σ √2. The non-redundancy column is the RMS sky-phase scatter inside nominal groups (calculated).

| Frequency (MHz) | sigma (m) | SNR | Amplitude RMS (dB) | Phase RMS (deg) | Phase scale (deg) | Non-redundancy (deg) |
| --- | --- | --- | --- | --- | --- | --- |
| 17.000000 | 0.0000 | inf | 3.354e-15 | 2.547e-14 | 0.0000 | 0 |
| 17.000000 | 0.0000 | 30 | 0.045107 | 0.260522 | 0.0000 | 0 |
| 17.000000 | 0.0500 | inf | 0.017180 | 0.143383 | 1.4435 | 0.629604 |
| 17.000000 | 0.0500 | 30 | 0.048641 | 0.298359 | 1.4435 | 0.629604 |
| 17.000000 | 0.2000 | inf | 0.068577 | 0.577941 | 5.7740 | 2.627164 |
| 17.000000 | 0.2000 | 30 | 0.086298 | 0.630873 | 5.7740 | 2.627164 |
| 17.000000 | 0.5000 | inf | 0.176201 | 1.461520 | 14.4350 | 7.190837 |
| 17.000000 | 0.5000 | 30 | 0.179949 | 1.644383 | 14.4350 | 7.190837 |
| 17.000000 | 1.0000 | inf | 0.283802 | 3.498080 | 28.8699 | 13.658676 |
| 17.000000 | 1.0000 | 30 | 0.284550 | 3.679192 | 28.8699 | 13.658676 |
| 50.000000 | 0.0000 | inf | 4.249e-15 | 3.488e-14 | 0.0000 | 0 |
| 50.000000 | 0.0000 | 30 | 0.046776 | 0.255886 | 0.0000 | 0 |
| 50.000000 | 0.0500 | inf | 0.049366 | 0.702684 | 4.2456 | 2.593125 |
| 50.000000 | 0.0500 | 30 | 0.070831 | 0.720214 | 4.2456 | 2.593125 |
| 50.000000 | 0.2000 | inf | 0.184893 | 2.009451 | 16.9823 | 7.887394 |
| 50.000000 | 0.2000 | 30 | 0.185228 | 2.026461 | 16.9823 | 7.887394 |
| 50.000000 | 0.5000 | inf | 0.472985 | 4.930416 | 42.4558 | 16.154287 |
| 50.000000 | 0.5000 | 30 | 0.475545 | 4.828364 | 42.4558 | 16.154287 |
| 50.000000 | 1.0000 | inf | 0.733071 | 8.552867 | 84.9116 | 28.864984 |
| 50.000000 | 1.0000 | 30 | 0.733226 | 8.493884 | 84.9116 | 28.864984 |

## Halo tie-in and clock

With core gains and the sky model known, each halo gain is g_h = sum_c V_hc g_c y_hc* / sum_c |g_c y_hc|^2, using the 24 core-halo visibilities. Halo-halo visibilities are not required. Noiseless maximum fractional amplitude error is 4.441e-16. Noiseless maximum phase error is 0 deg (calculated).

A free-running halo clock with constant fractional offset σ_y = 1.000e-11 (published; DEX: most available clocks have Allan variances better than 10^-11) accumulates phase 2π ν τ σ_y. Over a window the averaged phasor has magnitude |sinc(φ/2)| and residual phase φ/2, with sinc(x) = sin(x) / x. The 2% coherence jitter is 11.5171 deg and the first-order limit is 63.984 s (calculated, DEC-006). The recovered amplitude ratio and phase below use that phasor on otherwise noiseless visibilities. This is not a Monte Carlo. The model is a constant offset.

| Frequency (MHz) | Window (s) | End phase (deg) | |sinc| | Loss | Residual phase (deg) | Recovered |g| ratio | Recovered phase (deg) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | 1.000000 | 0.0180 | 1.00000000 | 0.00000000 | 0.0090 | 1.00000000 | 0.0090 |
| 5.000000 | 10.000000 | 0.1800 | 0.99999959 | 0.00000041 | 0.0900 | 0.99999959 | 0.0900 |
| 5.000000 | 30.000000 | 0.5400 | 0.99999630 | 0.00000370 | 0.2700 | 0.99999630 | 0.2700 |
| 5.000000 | 60.000000 | 1.0800 | 0.99998520 | 0.00001480 | 0.5400 | 0.99998520 | 0.5400 |
| 5.000000 | 63.983783 | 1.1517 | 0.99998316 | 0.00001684 | 0.5759 | 0.99998316 | 0.5759 |
| 5.000000 | 120.000000 | 2.1600 | 0.99994078 | 0.00005922 | 1.0800 | 0.99994078 | 1.0800 |
| 5.000000 | 600.000000 | 10.8000 | 0.99852022 | 0.00147978 | 5.4000 | 0.99852022 | 5.4000 |
| 5.000000 | 1760.000000 | 31.6800 | 0.98731022 | 0.01268978 | 15.8400 | 0.98731022 | 15.8400 |
| 17.000000 | 1.000000 | 0.0612 | 0.99999995 | 0.00000005 | 0.0306 | 0.99999995 | 0.0306 |
| 17.000000 | 10.000000 | 0.6120 | 0.99999525 | 0.00000475 | 0.3060 | 0.99999525 | 0.3060 |
| 17.000000 | 30.000000 | 1.8360 | 0.99995722 | 0.00004278 | 0.9180 | 0.99995722 | 0.9180 |
| 17.000000 | 60.000000 | 3.6720 | 0.99982887 | 0.00017113 | 1.8360 | 0.99982887 | 1.8360 |
| 17.000000 | 63.983783 | 3.9158 | 0.99980539 | 0.00019461 | 1.9579 | 0.99980539 | 1.9579 |
| 17.000000 | 120.000000 | 7.3440 | 0.99931558 | 0.00068442 | 3.6720 | 0.99931558 | 3.6720 |
| 17.000000 | 600.000000 | 36.7200 | 0.98297376 | 0.01702624 | 18.3600 | 0.98297376 | 18.3600 |
| 17.000000 | 1760.000000 | 107.7120 | 0.85911453 | 0.14088547 | 53.8560 | 0.85911453 | 53.8560 |
| 27.315495 | 1.000000 | 0.0983 | 0.99999988 | 0.00000012 | 0.0492 | 0.99999988 | 0.0492 |
| 27.315495 | 10.000000 | 0.9834 | 0.99998773 | 0.00001227 | 0.4917 | 0.99998773 | 0.4917 |
| 27.315495 | 30.000000 | 2.9501 | 0.99988954 | 0.00011046 | 1.4750 | 0.99988954 | 1.4750 |
| 27.315495 | 60.000000 | 5.9001 | 0.99955821 | 0.00044179 | 2.9501 | 0.99955821 | 2.9501 |
| 27.315495 | 63.983783 | 6.2919 | 0.99949761 | 0.00050239 | 3.1459 | 0.99949761 | 3.1459 |
| 27.315495 | 120.000000 | 11.8003 | 0.99823356 | 0.00176644 | 5.9001 | 0.99823356 | 5.9001 |
| 27.315495 | 600.000000 | 59.0015 | 0.95639758 | 0.04360242 | 29.5007 | 0.95639758 | 29.5007 |
| 27.315495 | 1760.000000 | 173.0710 | 0.66089725 | 0.33910275 | 86.5355 | 0.66089725 | 86.5355 |
| 50.000000 | 1.000000 | 0.1800 | 0.99999959 | 0.00000041 | 0.0900 | 0.99999959 | 0.0900 |
| 50.000000 | 10.000000 | 1.8000 | 0.99995888 | 0.00004112 | 0.9000 | 0.99995888 | 0.9000 |
| 50.000000 | 30.000000 | 5.4000 | 0.99962993 | 0.00037007 | 2.7000 | 0.99962993 | 2.7000 |
| 50.000000 | 60.000000 | 10.8000 | 0.99852022 | 0.00147978 | 5.4000 | 0.99852022 | 5.4000 |
| 50.000000 | 63.983783 | 11.5171 | 0.99831729 | 0.00168271 | 5.7585 | 0.99831729 | 5.7585 |
| 50.000000 | 120.000000 | 21.6000 | 0.99408875 | 0.00591125 | 10.8000 | 0.99408875 | 10.8000 |
| 50.000000 | 600.000000 | 108.0000 | 0.85839369 | 0.14160631 | 54.0000 | 0.85839369 | 54.0000 |
| 50.000000 | 1760.000000 | 316.8000 | 0.13315646 | 0.86684354 | 158.4000 | 0.13315646 | 158.4000 |

## Pipeline compute and cadence

Correlator output uses pathfinder_ref.correlator_mbit_s for 32 elements. Autocorrelations and overhead are excluded. The complex multiply-add rate is baselines × channels × polarization products × channel sample rate (496 × 3750 × 4 × 12000 Hz). The channel rate is the critically sampled width RF_BAND_HZ / NCHAN. The product equals baselines × products × RF bandwidth. These factors are the pathfinder correlator parameters (planning estimates). No compute hardware is selected. Snapshot duty cycles are DEC-006 context and are not recomputed here.

| Quantity | Value | Unit |
| --- | --- | --- |
| Baselines | 496 | count |
| Correlator output | 7.936 | Mbit/s |
| Halo voltage per element | 720.000 | Mbit/s |
| Halo voltage, eight elements | 5760.000 | Mbit/s |
| Complex multiply-adds | 8.928e10 | 1/s |
| Dump | 60 | s |
| Coherence limit at 50 MHz | 63.984 | s |
| DEX recalibration interval | 1760 | s |
| Phase at the dump, 50 MHz | 10.8000 | deg |
| Phase at the limit, 50 MHz | 11.5171 | deg |
| Phase at 1760 s, 50 MHz | 316.8000 | deg |
| 2% coherence jitter | 11.5171 | deg |

At 50 MHz the 60 s dump accumulates 10.8000 deg, inside the 11.5171 deg jitter and inside the 63.984 s limit (calculated). The 1760 s DEX interval accumulates 316.8000 deg and does not (calculated; the interval is published).

## Calibration architectures

Counts are one frequency and one polarization (calculated). Architecture (a) is the redundant core, sky-based breaking of the absolute degeneracies, and a halo tie-in. It is the recommended baseline. (b) is a known-sky gain fit for all 32 elements, with one real degeneracy, the overall phase, because the sky fixes the flux scale. Liu et al. 2010 count two degeneracies when the point-source parameters are solved for as well. (c) stops at the core. (d) keeps the (a) parameter count and tightens placement instead of adding a direction-dependent beam model. A direction-dependent parameter count: not found in the sources reviewed. Sky-model sensitivity is qualitative and is stated in the decision record, from Dillon et al. 2020, Liu et al. 2010, and Orosz et al. 2019.

| Code | Real unknowns | Real degeneracies | Complex measurements |
| --- | --- | --- | --- |
| a | 140 | 4 | 468 |
| b | 64 | 1 | 496 |
| c | 124 | 4 | 276 |
| d | 140 | 4 | 468 |
