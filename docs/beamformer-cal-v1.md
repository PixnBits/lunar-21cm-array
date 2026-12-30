# P32 beamformer, redundant calibration, and pipeline, v1

- **Date:** 2026-12-29
- **Status:** DEC-009 Accepted (2026-12-29), decision point ([issue #11](https://github.com/PixnBits/lunar-21cm-array/issues/11))
- **Model:** `sim/beamformer_cal.py` (`python3 -m sim.beamformer_cal`)
- **Layout:** P32, DEC-005. Clock: DEC-006. Element pattern: not the DEC-008 model.

Quantitative statements are labeled measured, calculated, planning estimate, or published. "Published" means a cited source states the value. Where a figure is absent from the sources in Section 13, the text says so. Every calculated number comes from `sim/beamformer_cal.py` or from the pathfinder and halo-link helpers it calls. None of them is a measurement of an array, a clock, or a beam.

Regenerate the tables with `python3 -m sim.beamformer_cal`. The same blocks are written to `results/beamformer_cal_v1.md`. The full grid is `results/beamformer_cal_v1.csv`. Each CSV row has a `result_class`.

## 1. Scope

This study fixes a Phase-1 calibration architecture for P32 and reports the zenith-phased beam of that layout. P32 is a 24-element wired core on a 6 by 4 grid at 17 m plus 8 wireless halo elements on a 500 m ring (planning estimates, DEC-005). The band is 5-50 MHz (planning estimate, published in the pathfinder reference). The study frequencies are 5, 10, 17, 27.315495, 30, 40, and 50 MHz. 27.315495 MHz is `observed_frequency_hz(51)` at six decimal places (calculated from the measured rest frequency 1420.405751768 MHz). z = 51 is a planning estimate from the pathfinder reference.

The study does four calculations. It counts redundant baselines. It forms the isotropic synthesized beam. It solves a redundant-calibration system on the core, including thermal noise and element-position error. It ties each halo gain to a calibrated core and applies the DEC-006 clock model. It then compares four calibration architectures. It does not select compute hardware, does not recompute the DEC-006 snapshot tables, and does not replace the DEC-005 collecting-area placeholder.

## 2. Sources

Redundant calibration follows Liu, Tegmark, Morrison, Lutomirski, and Zaldarriaga 2010, MNRAS 408, 1029, arXiv:1001.5268. Point-source calibration has two intrinsic degeneracies, overall gain and overall phase. Redundant phase calibration adds two more, tilts in x and y, broken by the constraints sum_i r_{x,i} φ_i = 0 and sum_i r_{y,i} φ_i = 0 (published). That paper simulates 4 by 4 square arrays with Gaussian antenna position errors (published). The square-grid result is not claimed here for the 6 by 4 core. The nullities in Section 6 are calculated for this core.

Zheng et al. 2014, MITEoR, MNRAS 445, 1084, arXiv:1405.5527, is the array on which OMNICAL was developed (published, as cited by Dillon et al. 2020). The algorithm record is ASCL ascl:1907.010. A separate paper titled exactly "Calibrating 21 cm interferometers with OMNICAL" was not found in the sources reviewed. Dillon et al. 2020 state that the omnical algorithm "was originally developed for and used in Zheng et al. (2014), but was never explained in the literature" (published).

Dillon et al. 2020, MNRAS 499, 5840, arXiv:2003.08399, is the HERA redundant-baseline paper used here. The visibility model in Section 6 is their equation 1 (published). A planar array has four degeneracies per polarization and frequency: overall amplitude, overall phase, east-west tip-tilt, and north-south tip-tilt (published). Three can be solved by absolute calibration with a sky model. Overall phase is an arbitrary convention (published). The paper cites Zheng et al. 2014 and Dillon et al. 2018 for degeneracies that need a sky reference (published).

Orosz, Dillon, Ewall-Wice, Parsons, and Thyagarajan 2019, MNRAS 487, 537, arXiv:1809.09728, give HERA antenna-position levels of 0.004 m (low), 0.02 m (fiducial), and 0.1 m (high) in Table 1 (published). Non-redundancy from position, beam size, and beam pointing errors introduces spectral structure (published). The position sweep in Section 7 is a planning estimate. It is not a reproduction of that paper's RMS.

Polidan et al. 2024, FarView, arXiv:2404.03840, compare subarray beamforming with full interferometry (published). Their reference subarray is 300-500 dipoles spaced about 17 m (published). The fringe rate is 28 times slower on the Moon than on Earth (published). Array geometry must be known to a high degree so baselines are computed accurately (published). The band they discuss includes 5-50 MHz (published).

Burns et al. 2019, FARSIDE, arXiv:1911.08649, describe an FX correlator with full cross-correlation every 60 s in 1400 channels of 28.5 kHz (published). Calibration uses astronomical sources plus an orbiting calibration beacon for antenna beam patterns (published).

Brinkerink et al. 2025, DEX, arXiv:2504.03418, state that most available clocks have Allan variances better than 10^-11 (published). The maximum integration before recalibration is about 1760 s, citing Rajan et al. 2016 (published). Regular compact arrays enable simplified processing (published). A central clock needs stable transport (published). The 1760 s figure is that published interval. Rajan et al. 2016 was not reviewed separately.

The pathfinder constants, the P32 coordinates, and the correlator rate are taken from `sim/pathfinder_ref.py` and DEC-005. The clock helpers are taken from `sim/halo_link.py` and DEC-006. Snapshot duty cycles in that decision are context only. They are not recomputed.

## 3. Method and assumptions

The element pattern is isotropic. The DEC-008 dipole pattern is not applied. There is one polarization. The beam is zenith-phased. The PSF at direction cosines (l, m) is the normalized sum over unordered baselines of w cos(2π (dx l + dy m) / λ). The cosine is even, so b and -b are both included. The sum is 1 at (l, m) = (0, 0) (calculated).

Natural weighting gives every unordered baseline weight 1. For that choice the sum equals (|A|^2 - N) / (N (N - 1)), where A is the sum of element phasors (calculated identity). Uniform weighting gives each unique core group, with b identified with -b, total weight 1, and gives each unordered halo baseline weight 1. A geometric negative pair of two different halo baselines therefore contributes weight 2 to one cosine. That addition is an evaluation identity. It does not merge those baselines into one calibration group. An optional Gaussian taper exp(-|b|^2 / (2 σ^2)), with σ = 0.5 b_max of the subset (planning estimate), is defined and is not applied to the reported beams.

The main lobe is the interior of the first radial minimum after the radial profile has fallen below half power. FWHM is 2 arcsin(l_half), in degrees, at the first half-power crossing of the l or m cut. The peak sidelobe is the maximum of |PSF| outside the main lobe, reported as 20 log10(|PSF|). The search uses the quadrant l >= 0, m >= 0. The layout is symmetric under reflection through both axes, so the other quadrants repeat the peak (calculated from the coordinates). If several points share the maximum, the reported location is the one with larger l, then larger m. The cosine sum is already a power response, so a power ratio in decibels is 10 log10(|PSF|), half of the reported 20 log10 figure. A reported 0.0000 dB is 0.0000 dB on either scale.

The core measurement model is V_ij = g_i conj(g_j) y_{i-j} + n_ij (published form; Dillon et al. 2020 eq. 1). Log-amplitude: ln|V_ij| = η_i + η_j + ln|y_α|. Phase: arg(V_ij) = φ_i - φ_j + θ_α. Each baseline is oriented so that the antenna difference equals the canonical group vector. Inside a group, phases are unwrapped onto the branch of the first equation, the lowest oriented antenna pair, by wrapping differences into (-π, π]. The group median is not subtracted, and the sky phase is not removed before the solve. The normal equations are solved by Gaussian elimination with full pivoting. Free variables are set to 0. Nullity is the count of Jacobi eigenvalues below 1e-8 times the largest. Rank is cross-checked against the number of accepted pivots.

Gains are drawn with `random.Random`, seed 20261229. The log-amplitude scatter is 0.10 neper and the phase scatter is 20 deg (planning estimates). The sky is four off-zenith point sources, (l, m, flux) = (0.10, -0.15, 1.00), (-0.25, 0.10, 0.70), (0.20, 0.30, 0.45), and (-0.05, -0.35, 0.30) (planning estimates). A zenith-only sky is not used, because it hides position error. Complex noise is circular Gaussian with E[|n|^2] = (|V| / SNR)^2, so SNR is a per-visibility amplitude ratio. Recovery RMS is the mean, over 16 realizations (planning estimate), of the RMS over the 24 core elements after the gain-error vector is projected orthogonal to the degeneracy subspace. Amplitude RMS is (20 / ln 10) times the RMS log-amplitude error, in dB. Phase RMS is in degrees.

The halo clock is the DEC-006 first-order model, phase = 2π ν τ σ_y with σ_y = 1e-11. It is not a measured oscillator. Over a window the averaged phasor is exp(i φ/2) sinc(φ/2), with sinc(x) = sin(x) / x. The reported coherence is |sinc|. The reported residual phase is φ/2.

## 4. Geometry and redundancy

The core is `grid_coordinates(6, 4, 17.0)`. The halo is `halo_coordinates(8, 500.0)`, starting at angle 0 (planning estimates, DEC-005). Counts below are calculated.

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

496 = 32 × 31 / 2 (calculated). The margin is 276 - (24 + 38) = 214, the same value `redundancy_margin` returns for this core (calculated; matches DEC-005). The core extent is (6 - 1) × 17 m by (4 - 1) × 17 m. The longest core baseline is the corner-to-corner vector. At four decimal places the two corner groups are 99.1262 m. The reported maximum, at three decimal places, is 99.126 m. The full-array maximum is the halo diameter, 1000.000 m (calculated).

Core-halo and halo-halo baselines are not all unique once b is identified with -b. The layout is centrosymmetric: the core is centered, and the 8-element ring has antipodes. Each core-halo vector is the negative of another core-halo vector, so all 192 baselines form 96 groups of redundancy 2, with no singletons (calculated). Of the 28 halo-halo baselines, 4 are the diameters and are unique, and the other 24 form 12 groups of redundancy 2 (calculated). No halo baseline shares a core group (calculated). These pairs are conjugate Fourier modes of distinct antennas. They are not a repeated rectangular grid. DEC-006 is right that the ring is not a redundant grid in that stronger sense. The b with -b count above is the geometric one this beam and this calibration use for the core, and the one this census reports for the halo.

Canonical core groups, b identified with -b (calculated).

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

## 5. PSF and grating lobes

For spacing s = 17 m the first grating condition λ = s gives ν = c / s = 17.634850 MHz (calculated). The first core grating lobe lies inside the visible hemisphere when λ/s < 1. Equality puts it on the horizon, which this rule does not call inside.

| Frequency (MHz) | lambda (m) | lambda/s | Inside |
| --- | --- | --- | --- |
| 5.000000 | 59.9585 | 3.526970 | no |
| 10.000000 | 29.9792 | 1.763485 | no |
| 17.000000 | 17.6349 | 1.037344 | no |
| 27.315495 | 10.9752 | 0.645599 | yes |
| 30.000000 | 9.9931 | 0.587828 | yes |
| 40.000000 | 7.4948 | 0.440871 | yes |
| 50.000000 | 5.9958 | 0.352697 | yes |

Every core baseline is an integer number of 17 m steps, so both the natural and the uniform core PSF equal 1 at every visible replica (n λ/s, p λ/s) (calculated). The tie described in Section 3 then reports the replica with the largest (l, m). That can be a higher order than the first. At 50 MHz the reported core peak is the (2, 2) replica. At 27.315495 MHz it is the (1, 1) replica. At 40 MHz it is (2, 1).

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

FWHM falls with frequency (calculated). The half-power direction cosine scales as λ. The degree width scales only approximately as λ, because the conversion is arcsin. Uniform weighting is narrower than natural weighting on the same elements, because redundant short baselines no longer outvote the long ones (calculated).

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

The ratio is full/core. The sidelobe column is full minus core, on the 20 log10 scale (calculated). The full array is narrower at every study frequency. The sidelobe change is not one-sided. At 5 and 10 MHz the core grating lobe is outside the sky, the core natural sidelobe is -27.2346 dB, and the eight halo elements raise the peak by 24.8095 dB, to -2.4251 dB (calculated). At 17 MHz, λ/s = 1.037344, so the grating center is still outside, but the visible edge is already the peak: -0.5847 dB (core, natural) and -0.9212 dB (core, uniform), both at m = 1 (calculated). The halo improves that shoulder by 1.2708 dB (natural) and 1.8939 dB (uniform) (calculated). From 27.315495 MHz upward the core peak is the unit grating lobe, 0.0000 dB. The full-array peak near that lobe is -0.2195 dB (natural) and -0.1797 dB (uniform) (calculated). Eight halo elements do not cancel a coherent sum of 24 core elements. The natural full/core FWHM ratio at 50 MHz is 0.193198 along l and 0.128753 along m, not the ratio of the maximum baselines, 99.126 / 1000 (calculated). Natural weighting still gives the many short core baselines a large share of the sum.

## 6. Redundant calibration and degeneracies

The design matrix does not depend on frequency. Four real degeneracies per frequency and per polarization are the published planar-array count (Liu et al. 2010; Dillon et al. 2020). This study solves one polarization, so the matrices are built once. Unknowns are 24 antenna gains plus 38 core sky parameters, 62 per real system, 124 real numbers for the complex core gain. There are 276 complex core visibilities, 276 real equations in each system.

| System | Unknowns | Equations | Rank | Nullity | Null residual | Independent |
| --- | --- | --- | --- | --- | --- | --- |
| log-amplitude | 62 | 276 | 61 | 1 | 0 | yes |
| phase | 62 | 276 | 59 | 3 | 0 | yes |

The log-amplitude null is the overall amplitude: η_i → η_i + a and ln|y| → ln|y| - 2a. The phase nulls are an overall phase and the two tilts φ_i → φ_i + Φ_x x_i and φ_i → φ_i + Φ_y y_i, with the sky phase of group α shifted by -Φ · Δr_α (calculated; the analytic residuals are 0). The three phase nulls are linearly independent (calculated). Liu et al. 2010 break the tilts with sum r_x φ_i = 0 and sum r_y φ_i = 0 (published). Dillon et al. 2020 solve three of the four degeneracies by absolute calibration with a sky model and leave the overall phase as a convention (published). A known-sky gain fit, which does not solve for the sources, has one real degeneracy, the overall phase. The two-degeneracy count in Liu et al. 2010 is the point-source case in which the source parameters are solved for as well (published).

After the solve, the reported RMS projects the 24-element gain error orthogonal to that antenna-space subspace. A gauge shift along the null space does not change the RMS (calculated). Noiseless, unperturbed recovery at 17 MHz is 2.270e-15 dB and 2.355e-14 deg (calculated).

The SNR curve is at 17 MHz, with no position error, averaged over 16 realizations (planning estimate for the count and the SNR grid).

| SNR | Amplitude RMS (dB) | Phase RMS (deg) |
| --- | --- | --- |
| 1 | 1.071855 | 13.215947 |
| 3 | 0.465721 | 2.709713 |
| 10 | 0.137077 | 0.785870 |
| 30 | 0.045107 | 0.260522 |
| 100 | 0.013582 | 0.075266 |
| 1000 | 0.001360 | 0.007184 |

Both columns fall as SNR rises (calculated). At the planning-estimate SNR of 30, the core phase RMS is 0.260522 deg.

## 7. Position-error and clock-drift sensitivity

True visibilities use the perturbed element positions. Grouping and the design matrix use the nominal grid. Each coordinate is an independent Gaussian of the stated standard deviation (planning estimates). The phase scale is 2π σ √2 / λ, in degrees (calculated): one baseline coordinate is the difference of two antennas, so its standard deviation is σ √2. The one-way path scale 2π σ / λ is smaller by √2. The non-redundancy column is the RMS sky-phase scatter inside the nominal groups, gains removed (calculated). The noisy rows use SNR 30 (planning estimate).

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

Phase RMS rises with σ at both frequencies, with and without noise (calculated). At every σ > 0 it is larger at 50 MHz than at 17 MHz (calculated), as the scale σ/λ requires. Orosz et al. 2019 Table 1 places the HERA high case at 0.1 m (published). That level sits between the 0.05 m and 0.20 m rows of this planning-estimate sweep. At 0.05 m and 50 MHz, with no thermal noise, the core phase RMS is 0.702684 deg. At 0.20 m it is 2.009451 deg. At 1.00 m it is 8.552867 deg (calculated). These are not the Orosz RMS values.

The clock rows are the same first-order offset, not a stochastic Monte Carlo. σ_y = 1e-11 is the published DEX statement that most available clocks have Allan variances better than 10^-11. The 2% coherence jitter used by DEC-006 is 11.5171 deg, and the first-order limit at 50 MHz is 63.984 s (calculated, DEC-006). On the windows below, φ/2 stays below 180 deg, sinc stays positive, and |sinc| falls as the window grows (calculated).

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

At 60 s and 50 MHz the end phase is 10.8000 deg, inside the 11.5171 deg jitter (calculated). The averaged coherence is 0.99852022 and the residual phase is 5.4000 deg (calculated). The recovered halo amplitude ratio and phase match that phasor (calculated). At 1760 s and 50 MHz the end phase is 316.8000 deg, the coherence is 0.13315646, and the residual is 158.4000 deg (calculated). The published DEX interval does not keep this clock coherent. Applying the same phasor to otherwise noiseless core-halo visibilities recovers it. That check is deterministic. It is not a Monte Carlo of a random clock.

## 8. Halo tie-in

The core gains are taken as known after redundant calibration and sky-based removal of the absolute degeneracies. Each halo gain is

g_h = sum_c V_hc g_c y_hc* / sum_c |g_c y_hc|^2,

with V_hc = g_h conj(g_c) y_hc. The sum uses the 24 core-halo visibilities. Halo-halo visibilities are not used. In the noiseless case the maximum fractional amplitude error is 4.441e-16 and the maximum phase error is 0 deg (calculated).

The tie-in removes the clock phase from the estimate only if the visibilities are corrected, or if the residual is accepted as a gain phase. Section 7 is the size of that residual when the correction is not made. The first-order model does not, by itself, choose the DEC-006 link. DEC-006 already separated the timing limit from the link choice. Snapshot duty cycles in that decision are context for how often a tie-in can be formed. They are not recomputed here.

## 9. Pipeline compute and calibration cadence

Autocorrelations are excluded. The correlator output is `correlator_mbit_s(32)`. The voltage rate is `voltage_element_mbit_s`. The complex multiply-add rate is baselines × channels × polarization products × channel sample rate, which equals baselines × products × RF bandwidth. The factors are the pathfinder correlator parameters (planning estimates): 496 baselines, 3750 channels, 4 products, and a 12000 Hz channel width. No compute hardware is selected.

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

The 60 s dump accumulates 10.8000 deg at 50 MHz, inside the 11.5171 deg jitter and inside the 63.984 s limit (calculated). The 1760 s DEX interval accumulates 316.8000 deg and does not (calculated; the interval is published). If the halo clock is only this good, a calibration or a distributed reference has to sit inside 63.984 s at 50 MHz. The dump does. The DEX interval does not. That timing statement does not select the link architecture.

## 10. Calibration architecture comparison and DEC-009 recommendation

Counts are one frequency and one polarization (calculated). Sky-model sensitivity is qualitative and follows Liu et al. 2010 and Dillon et al. 2020. Position sensitivity is the Section 7 table. Halo coherence is the Section 7 clock table.

| Code | What it solves | Real unknowns | Real degeneracies | Complex measurements | Sky model | Position error | Halo coherence |
| --- | --- | --- | --- | --- | --- | --- | --- |
| (a) | Redundant core, sky-based absolute degeneracies, halo tie-in | 140 | 4 | 468 | Low for the nondegenerate core modes (published). High for the three absolute degeneracies and for the eight halo gains. | Section 7. At 50 MHz, noiseless, 0.702684 deg at 0.05 m and 8.552867 deg at 1.00 m (calculated). | The tie-in can absorb a common clock phase. The average inside the window still has the |sinc| loss. At 60 s and 50 MHz that loss is 0.00147978 (calculated). |
| (b) | Known-sky gains for all 32 elements | 64 | 1 | 496 | High for every element. Liu et al. 2010 count two degeneracies when the source parameters are solved for as well (published). | Not computed. The redundant-fit RMS does not apply. | Not separated from the sky fit. Not computed. |
| (c) | Redundant core only | 124 | 4 | 276 | Same as the core part of (a). The eight halo gains are not solved. | Section 7, core only. | Left to the clock. At 60 s and 50 MHz the end phase is 10.8000 deg, the residual is 5.4000 deg, and |sinc| is 0.99852022 (calculated). At 1760 s, |sinc| is 0.13315646 (calculated). |
| (d) | (a), with a tighter placement tolerance | 140 | 4 | 468 | Same as (a) for this gain model. A direction-dependent parameter count: not found in the sources reviewed. | The Section 7 RMS falls as σ falls (calculated). Orosz et al. 2019 also flag beam size and pointing (published). | Same as (a). |

Architecture (a) is the recommended baseline. The core has 276 measurements for 124 real unknowns and only 4 degeneracies, so the nondegenerate modes do not need a full sky model (calculated counts; published degeneracy structure). (b) is measured, 496 complex visibilities against 64 real unknowns, but every element moves when the sky model is wrong. (c) leaves the halo at a 5.4000 deg residual on each 60 s dump at 50 MHz, which is already larger than the 0.702684 deg core phase RMS from a 0.05 m placement error at that frequency (calculated). (d) is a tolerance on (a), not a substitute. Tightening placement reduces the calculated non-redundancy. It does not remove the four degeneracies, the halo tie-in, or the core grating lobe. Above 17.634850 MHz that lobe is 0.0000 dB in this isotropic model, and the full array only reaches -0.2195 dB (natural) or -0.1797 dB (uniform) (calculated). The halo is still what narrows the beam: at 50 MHz the full-array natural FWHM along l is 0.193198 times the core FWHM (calculated).

The decision is reversible. Re-evaluation triggers, to be recorded in [issue #11](https://github.com/PixnBits/lunar-21cm-array/issues/11): a measured element beam that replaces the isotropic pattern; a measured clock whose Allan deviation is not the 1e-11 model; a measured placement, in particular if it exceeds the 0.1 m HERA high case or the 0.20 m row of Section 7; a sky-model error that breaks the halo tie-in or the three absolute degeneracies; a science requirement on sidelobes above 17.634850 MHz that the calculated grating lobe does not meet.

## 11. 2027 ground tests

This study is a simulation. It operates no transmitter and no powered hardware. Any powered hardware, transmitters, or RF emission tests require Nick's explicit go. A ground test that would support or reopen DEC-009 is a measured beam of the prototype dipole, a measured placement of a 6 by 4 grid at the 0.05 m to 0.20 m level, and a measured clock compared with the 10.8000 deg drift at 60 s and 50 MHz. Those measurements are not in this repository.

## 12. Open items

The element pattern is isotropic. The DEC-008 pattern is not applied. The solve is one polarization. No direction-dependent fit is performed, and a direction-dependent parameter count was not found in the sources reviewed. The clock is the DEC-006 constant-offset model, not a measured oscillator. No compute hardware is selected. Halo-halo visibilities are not used in the tie-in. Snapshot volumes are not recomputed. Analytic element areas are not substituted into the DEC-005 sensitivity. The core grating lobe above 17.634850 MHz is a property of the 17 m grid in this model. Eight halo elements do not remove it.

## 13. References

- Liu, Tegmark, Morrison, Lutomirski, and Zaldarriaga 2010, "Precision Calibration of Radio Interferometers Using Redundant Baselines", MNRAS 408, 1029. https://arxiv.org/abs/1001.5268
- Zheng et al. 2014, MITEoR, MNRAS 445, 1084. https://arxiv.org/abs/1405.5527
- OMNICAL, ASCL ascl:1907.010. A paper titled exactly "Calibrating 21 cm interferometers with OMNICAL" was not found in the sources reviewed.
- Dillon et al. 2020, "Redundant-Baseline Calibration of the Hydrogen Epoch of Reionization Array", MNRAS 499, 5840. https://arxiv.org/abs/2003.08399
- Orosz, Dillon, Ewall-Wice, Parsons, and Thyagarajan 2019, MNRAS 487, 537. https://arxiv.org/abs/1809.09728
- Polidan et al. 2024, FarView. https://arxiv.org/abs/2404.03840
- Burns et al. 2019, FARSIDE. https://arxiv.org/abs/1911.08649
- Brinkerink et al. 2025, DEX. https://arxiv.org/abs/2504.03418
- This repository: `docs/pathfinder-reference-v1.md` (DEC-005), `docs/halo-link-v1.md` (DEC-006), `docs/dipole-regolith-v1.md` (DEC-008).
