# Full-wave dipole on lunar regolith, Package 1, v1

- **Date:** 2026-12-30
- **Status:** Computational Package 1. DEC-008 stays Accepted (2026-12-29), decision point ([issue #10](https://github.com/PixnBits/lunar-21cm-array/issues/10)). The DEC-005 30 m^2 placeholder is not replaced.
- **Model:** `sim/dipole_em_fullwave.py` (`python3 -m sim.dipole_em_fullwave`)
- **Comparison model:** `sim/dipole_regolith.py`, option E1, high-Z front end, eps_r = 3

Quantitative statements are labeled measured, calculated, or planning estimate. "Published" means a cited source states the value. Every calculated number in this note comes from the full-wave solver or from the analytic E1 row it calls. None of them is a bench measurement.

Regenerate the tables with `python3 -m sim.dipole_em_fullwave`. The same blocks are written to `results/dipole_em_fullwave_v1.md`. The full grid is `results/dipole_em_fullwave_v1.csv`. The result class on every CSV row is `calculated`.

## 1. Executive summary

Package 1 is a thin-wire method-of-moments model of one 10 m tip-to-tip horizontal dipole from 5 to 50 MHz, in free space, over a lossy regolith half-space, and over a regolith layer on bedrock. It is pure Python. It does not drive hardware. The wire radius is 1.0 mm, the same planning radius as the analytic model. The baseline height is 0.05 m above a flat interface (planning estimate). The baseline ground is eps_r = 3.0 and tan δ = 0.005/3, the FARSIDE nominal read as eps'' = 0.005 (published, Burns et al. 2019, as used in DEC-008).

Three collecting areas are in play at 30 MHz, all calculated except the placeholder, which is a published planning estimate:

| Quantity at 30 MHz | Full-wave baseline | Analytic E1 | DEC-005 placeholder |
| --- | --- | --- | --- |
| Sky-side area (m^2) | 9.3988 | 2.8556 | 30 |
| Role | This package | DEC-008 comparison model | P32 reference input |

At the z = 51 frequency, 27.315495 MHz (calculated from the measured rest frequency 1420.405751768 MHz and the planning redshift z = 51), the P32 point-source rms with N = 32, B = 10 MHz, and t = 1000 h is:

| Sensitivity at 27.315495 MHz | mJy rms |
| --- | --- |
| Full-wave baseline, high-Z, sky-side area | 33.2323 |
| Analytic E1, high-Z | 64.7924 |
| 30 m^2 placeholder, sky temperature only | 11.040 |

The full-wave element is quieter than E1 at this frequency and noisier than the placeholder. The placeholder stays in the DEC-005 reference. A physical measurement check of the full-wave or layered-medium sky-side effective area A_eff(f) (Package 3, impedance and beam measurement on regolith simulant) is required before reopening DEC-008 or replacing the 30 m^2 placeholder. The numerical tolerance remains undefined. Package 3 remains gated on Nick's explicit hardware go. Package 1 is computational and does not need that go.

On the baseline regolith, N = 15, 25, and 35 were solved at 27.315495 MHz (calculated) and at 30 MHz (planning estimate). At 27.315495 MHz, near the antiresonance, Z_in moves from 2949.2487 + j1331.2898 ohm at N = 15, through 3512.8945 + j12.4786 ohm at N = 25, to 3383.9752 - j634.2028 ohm at N = 35 (calculated). That impedance cannot be stated as converged. Sky-side area moves from 10.6997 m^2 to 10.7394 m^2 and the P32 high-Z rms from 32.4554 mJy to 33.6329 mJy (calculated). At 30 MHz the resistance still moves from 2191.3393 ohm to 1060.3960 ohm, while the sky-side area stays within 9.3898 m^2 to 9.4301 m^2 and the rms within 45.3760 mJy to 46.8170 mJy (calculated). A measured Z_in near the antiresonance is not a comparison against a converged calculation.

The free-space check at L = λ/2 (14.989623 MHz, calculated) separates two impedances. The sinusoidal induced-EMF reaction on the N = 25 rooftop matrix is 73.1753 + j42.0841 ohm (calculated), against the textbook 73.1 + j42.5 ohm (published, Balanis; Harrington). The driven delta-gap solution on the same mesh is 78.6482 + j44.1799 ohm (calculated). The gap is one segment wide, so that driven value is not the textbook figure. The first free-space reactance zero is 14.539063 MHz, L/λ = 0.4850, with R = 71.8902 ohm and X = -1.4666 ohm (calculated). That sits at the top of the usual thin-wire shortening band near 0.48 λ.

On the baseline regolith the first reactance zero is 13.179688 MHz, R = 83.5663 ohm, X = -0.8442 ohm (calculated). From 5 to 17 MHz the baseline is sky-noise dominated. From 27.315495 MHz upward it is receiver-noise dominated, the same crossover location as E1.

## 2. Method

Time dependence is e^{jωt}. The vertical wavenumber uses the square root with Im(k_z) ≤ 0, so a wave e^{-j k_z |z|} decays away from the interface. Loss is ε = ε_r ε_0 (1 − j tan δ), so Im(k) ≤ 0. A positive tan δ is loss, not gain.

### 2.1 Thin-wire method of moments

The unknown is the current on a straight PEC wire of length L = 10 m and radius a = 1 mm, along x. The basis is the rooftop (piecewise-linear triangle) on interior nodes. Segment counts are odd, so no node sits at the feed. The center gap lies between the two nodes that straddle x = 0. End nodes are fixed at I = 0. The production mesh is N = 25 segments. N = 15 and N = 35 are the convergence check, in free space at L = λ/2 and on the baseline regolith at 27.315495 MHz (calculated) and at 30 MHz (planning estimate).

The direct impedance uses the exact thin-wire kernel R = sqrt((x − x')^2 + a^2) and the free-space Green's function G = e^{-jkR} / (4πR). In the rooftop Galerkin form,

Z_direct = jωμ ∫∫ Λ_t Λ_s G dx dx' + 1/(jωε) ∫∫ (dΛ_t)(dΛ_s) G dx dx'.

The static part of the double integral is analytic in the inner coordinate. The dynamic part, (e^{-jkR} − 1)/(4πR), is a product Gauss rule. The straight-wire matrix is Toeplitz and is stored as its first row.

The feed is a delta gap of one segment. For a 1 V gap the two rooftops that touch the gap each receive 1/2 on the right-hand side. The gap current is the average of those two node currents, and Z_in = 1 / I_gap. Accepted power for this normalization is P_in = (1/2) Re(I_gap).

The textbook comparison is not this driven solution. It is the induced-EMF reaction of a nodal sinusoid, I^T Z I / I_gap^2, on the free-space matrix at L = λ/2 (Harrington 1968; Balanis).

### 2.2 Sommerfeld integral

The reflected field is the full tangential E_x of a horizontal electric dipole, not a separate scalar potential. For both source and observer at height h,

the spectral weight carries e^{-j k_{z0} (2h)} / (2 j k_{z0}), the factor (R_⊥ + γ R_∥) J_0(k_ρ ρ) + (R_⊥ − γ R_∥) J_2(k_ρ ρ), and γ = k_{z0}^2 / k_0^2.

ρ = |x − x'|. The production integral deforms the path from the origin to k_end = 1.40 |k_0| sqrt(ε_max) + 0.25 onto

k_ρ(t) = k_end t + j (0.35 |k_0|) sin(π t),

with a 40-point Gauss–Legendre rule. The bow stays off the branch points at k_0 and k_1 and off the guided-wave poles on the real axis. A real-axis trapezoid then runs from k_end to max(k_end, 12 / (2h)), which is twelve nepers of vertical decay. The production step is dk = 0.30 rad/m. The dense check uses six samples per free-space cycle on the wire, dk = 2π / (6 L). J_0 and J_2 use the power series for |z| < 10 and the Hankel expansion above that. A one-term cosine is not accurate enough for J_2, and the rooftop charge operator turns a 0.01 error in J_2 into a large error in Z_in.

The sampled kernel is projected onto the rooftops by exact integration of a piecewise-linear interpolant. Free space, and any stack whose permittivities are all unity and whose loss tangents are zero, skips the integral. The reflected matrix is Toeplitz and is added to the direct row.

At 30 MHz on the baseline stack, production minus dense is −11.2851 + j1.0753 ohm (calculated), on a production impedance of 1300.5836 − j1656.6410 ohm. That residual is the quadrature uncertainty quoted with the baseline areas.

### 2.3 Layered-medium reflection

Tangential-E Fresnel coefficients, incidence from medium i into medium j (Chew 1995):

R_⊥ = (k_{zi} − k_{zj}) / (k_{zi} + k_{zj}),

R_∥ = (ε_i k_{zj} − ε_j k_{zi}) / (ε_i k_{zj} + ε_j k_{zi}).

Both tend to −1 for a perfect electric conductor. At normal incidence and eps_r = 3 the factor |1 + R_∥| is 0.732 (calculated at 15 MHz in the validation of the coefficient; the baseline zenith factor at 30 MHz is 0.7328). FARSIDE states that regolith reflection reduces the effective height to 73% of free space (published, Burns et al. 2019). The zenith factor is that statement as computed here. It is not applied a second time on top of the power partition.

A layer of depth d over bedrock uses the input reflection

R = (r_{01} + r_{12} e^{-j 2 k_{z1} d}) / (1 + r_{01} r_{12} e^{-j 2 k_{z1} d}),

with the same form for perpendicular and parallel polarization. Transmission into the bedrock is t_{01} t_{12} e^{-j k_{z1} d} / (1 + r_{01} r_{12} e^{-j 2 k_{z1} d}). The half-space is the same formula with r_{12} = 0. If the two permittivities and loss tangents are equal, r_{12} = 0 at every k_ρ and the layer reproduces the half-space. As d → 0 the formula reduces to the single interface between free space and bedrock.

### 2.4 Sky and ground from the solved current

The far field uses the solved rooftop current. The array factor is the analytic Fourier transform of the rooftops. With θ measured from zenith,

E_θ ∝ cos θ cos φ [e^{+j k h cos θ} + R_∥ e^{-j k h cos θ}] AF,

E_φ ∝ −sin φ [e^{+j k h cos θ} + R_⊥ e^{-j k h cos θ}] AF.

Quadrant symmetry in φ is used because I(−x) = I(x). Upper-hemisphere power is P_sky. Over a lossy stack the spherical-wave flux in the ground at infinity is not the absorbed power, so P_ground is the thermodynamic remainder P_in − P_sky. It is assigned to the Moon at T_moon and is not a separate Poynting integral. f_sky = P_sky / P_in. In free space the same kernel is integrated over the sphere, and the power ratio P_full / P_in is the passivity check.

Zenith gain and area use accepted power once:

G_z = 4π U_z / P_in,    A_eff,sky = λ^2 U_z / P_in = λ^2 G_z / (4π).

A_eff,sky is not multiplied by f_sky again. The analytic E1 model does multiply a free-space pattern area by F_sky. Copying that product here would count the ground twice. The total matched area in the CSV is λ^2 U_peak / P_in. Sensitivity uses the zenith sky-side area, which is the boresight relevant to a zenith-pointed array.

Antenna temperature is T_A = f_sky T_sky + (1 − f_sky) T_moon. T_sky is the pathfinder model, 5000 K (ν_MHz / 50)^{-2.5} (planning estimate, as in DEC-005). T_moon = 100 K is the Rotermund et al. 2026 night value (published assumption).

### 2.5 High-Z coupling and the point-source rms

The front end is the same object as in `sim.dipole_regolith`: R_out = 1 MΩ, C_B = 35 pF, v_n = 3 nV/√Hz (published assumptions, Rotermund et al. 2026, after the STEREO/WAVES values). Z_rec = 1 / (1/R_out + jω C_B). The divider is |Z_rec / (Z_rec + Z_A)|^2. Referred receiver temperature uses `referred_receiver_temperature_k`. The band is sky-dominated when T_A > T_rx,ref.

The point-source rms is the pathfinder expression

dS = 2 k_B (T_A + T_rx,ref) / (A_eff,sky sqrt(N(N−1) B t)),

with N = 32, B = 10 MHz, and t = 1000 h, reported in mJy. The placeholder uses A = 30 m^2 and T_sys = T_sky, with no receiver term. E1 anchors are computed by `build_row` on option E1 at each frequency. They are not retyped constants.

## 3. Sources

Sommerfeld, A. 1909, Ann. Phys. 333, 665. The half-space reflected field is the Sommerfeld integral used in section 2.2.

Harrington, R. F. 1968, *Field Computation by Moment Methods*. Rooftop Galerkin testing and the induced-EMF reaction.

Balanis, C. A., *Antenna Theory*. The sinusoidal half-wave impedance 73.1 + j42.5 ohm, the thin-wire kernel, and the Hertzian near field used to check the perfect-conductor image.

Chew, W. C. 1995, *Waves and Fields in Inhomogeneous Media*. Layered-medium reflection and transmission, section 2.3.

Burns, J. O., et al. 2019, the FARSIDE concept. eps_r = 3 + 0.005j, cited there from Carrier, Olhoeft, and Mendell 1991, and the statement that regolith reflection leaves about 73% of the free-space effective height. The 3 + 0.005j value is read in this repository as eps'' = 0.005, so tan δ = 0.005/3.

Polidan, R. S., et al. 2024, FarView. Published NEC4.2 areas of about 30 m^2 for 10 m wires resting on regolith. That figure is the heritage of the placeholder. This solver does not reproduce it.

Smith, D. J. B., and Pober, J. C. 2025, ApJ, 984, 116. The pathfinder statement A_eff = 30 m^2 per polarization (planning estimate, published). It remains the DEC-005 input.

Rotermund, K., Suzuki, A., Bale, S. D., and Slosar, A. 2026. HFSS context for a dipole near regolith, T_moon = 100 K at night, and the high-Z divider (R_out = 1 MΩ, C_B = 35 pF, 3 nV/√Hz). Their finding that impedance below about 20 cm still feels the ground is why h = 0.05 m is inside the sensitive range. Zaslavsky et al. 2011 was not reviewed directly.

Carrier, W. D., Olhoeft, G. R., and Mendell, W. W. 1991, Lunar Sourcebook. Apollo sample permittivities increase with density. The bedrock cases use eps_r = 7.0, 7.5, and 8.0 as a dense mare-basalt bracket consistent with that compilation and with Chang'e substrate contrast. The Lunar Sourcebook tables were not re-read for this package. The numbers are not a new measurement.

Chang'e-4 regolith permittivity up to 3.85 and Chang'e-6 tan δ = 0.010 ± 0.002 are the published ranges already used by `sim.dipole_regolith` (Dasgupta 2026, citing those analyses). Bedrock tan δ = 0.010 reuses the Chang'e-6 regolith loss scale as a planning value for a lossy substrate. It is not a measured bedrock loss tangent. Primary Chang'e tables were not re-reduced here.

## 4. Validation and convergence

The half-wave frequency below is c / (2 L) = 14.989623 MHz (calculated). Symmetry is max |I(x) − I(−x)| / max|I|. power_ratio is full-sphere radiated power over accepted power.

| N | R_drive (ohm) | X_drive (ohm) | R_sin (ohm) | X_sin (ohm) | symmetry | power_ratio |
| --- | --- | --- | --- | --- | --- | --- |
| 15 | 78.2652 | 42.9107 | 73.3469 | 41.1578 | 8.759e-16 | 1.000000 |
| 25 | 78.6482 | 44.1799 | 73.1753 | 42.0841 | 1.436e-15 | 1.000000 |
| 35 | 78.8438 | 44.5698 | 73.1281 | 42.3082 | 2.867e-15 | 1.000000 |

From N = 25 to N = 35 the driven impedance moves by +0.1956 + j0.3899 ohm (calculated). From N = 15 to N = 25 it moves by +0.3830 + j1.2692 ohm (calculated). The slow drift is the shrinking gap, not a failure of the sinusoidal reaction. That reaction at N = 25 is 0.075 ohm in resistance and 0.416 ohm in reactance from 73.1 + j42.5.

### Baseline regolith mesh

The production mesh on the baseline regolith (eps_r = 3.0, tan δ = 0.005/3, h = 0.05 m, planning estimate) is N = 25. N = 15 and N = 35 are the same odd segment counts used in free space. N = 25 matches the baseline spectrum at each frequency. The table below is the generated mesh block.

| MHz | N | R | X | f_sky | A_eff_sky | dS_fw |
| --- | --- | --- | --- | --- | --- | --- |
| 27.315495 | 15 | 2949.2487 | 1331.2898 | 0.160291 | 10.6997 | 32.4554 |
| 27.315495 | 25 | 3512.8945 | 12.4786 | 0.159896 | 10.7309 | 33.2323 |
| 27.315495 | 35 | 3383.9752 | -634.2028 | 0.159783 | 10.7394 | 33.6329 |
| 30.000000 | 15 | 2191.3393 | -1690.8909 | 0.148753 | 9.4301 | 45.3760 |
| 30.000000 | 25 | 1300.5836 | -1656.6410 | 0.147171 | 9.3988 | 46.3000 |
| 30.000000 | 35 | 1060.3960 | -1570.9440 | 0.146735 | 9.3898 | 46.8170 |

R and X are the driven input impedance in ohm. A_eff_sky is the sky-side effective area in m^2. dS_fw is the P32 high-Z rms in mJy. Every entry is calculated.

At 27.315495 MHz (calculated) the feed is near the antiresonance. From N = 15 to N = 25 the driven impedance moves by +563.6458 - j1318.8112 ohm (calculated). From N = 25 to N = 35 it moves by -128.9193 - j646.6814 ohm (calculated). The reactance changes sign. Input impedance near the antiresonance shifts substantially with mesh and cannot be stated as converged. Sky-side area moves from 10.6997 m^2 to 10.7394 m^2, a span of 0.0397 m^2 (calculated). P32 high-Z rms moves from 32.4554 mJy to 33.6329 mJy, a span of 1.1775 mJy (calculated). From N = 25 to N = 35 the rms moves by +0.4006 mJy (calculated). f_sky stays between 0.159783 and 0.160291 (calculated).

At 30 MHz (planning estimate) the resistance moves from 2191.3393 ohm at N = 15 to 1060.3960 ohm at N = 35, a drop of 1130.9433 ohm (calculated). Reactance moves from -1690.8909 ohm to -1570.9440 ohm (calculated). Sky-side area stays within 9.3898 m^2 to 9.4301 m^2 and the rms within 45.3760 mJy to 46.8170 mJy (calculated).

The implication for Package 3 is that a measured Z_in, near the antiresonance or in the high-impedance region above it, cannot be compared with a single mesh as a converged prediction. Sky-side area and P32 sensitivity are the stable calculated quantities for that comparison. Neither quantity reopens DEC-008. The numerical tolerance remains undefined.

Passivity on the baseline spectrum holds at every study frequency: R_in > 0 and 0 < f_sky < 1 (calculated). Free-space f_sky is 0.500000 and the power ratio is 1.000000 at the half-wave mesh, and 1.000008 at 50 MHz (calculated).

The production Sommerfeld step minus the dense trapezoid, baseline, 30 MHz, N = 25, is −11.2851 + j1.0753 ohm (calculated).

A forced R = −1 spectral integral reproduces the exact negative image of a Hertzian dipole at low height to a relative error of about 10^{-3} in the near field (calculated check inside the solver). The prefactor was not retuned after that check.

Coefficient identities, calculated and independent of the wire: eps_r = 1 gives R = 0; a perfect-conductor limit gives R_⊥ and R_∥ near −1; a layer with the bedrock identical to the regolith reproduces the half-space coefficient; d → 0 reproduces the single interface into the bedrock; a deep or very lossy layer approaches the half-space coefficient. The plane-wave power attenuation length at eps_r = 3 and tan δ = 0.005/3 is 3305.7 m at 5 MHz and 330.6 m at 50 MHz (calculated with the same formula as `sim.dipole_regolith`). A 3 to 10 m layer is not an absorbing half-space. The bedrock still reflects.

## 5. Full-wave, E1, and the 30 m^2 placeholder

Baseline stack: eps_r = 3, tan δ = 0.005/3, h = 0.05 m, N = 25. A_eff,sky and dS_fw are full-wave. A_E1 and dS_E1 are the analytic E1 high-Z row. dS_30m2 is the placeholder. Sky means T_A > T_rx,ref.

| MHz | R (ohm) | X (ohm) | f_sky | A_eff,sky (m^2) | A_E1 (m^2) | dS_fw (mJy) | dS_E1 (mJy) | dS_30m2 (mJy) | sky |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | 10.0726 | -1274.0910 | 0.1136 | 140.3892 | 70.5606 | 28.4134 | 65.3076 | 770.1139 | yes |
| 10.000000 | 42.9015 | -335.9521 | 0.1246 | 39.9049 | 18.7401 | 17.0055 | 38.5770 | 136.1382 | yes |
| 17.000000 | 175.2574 | 372.1770 | 0.1412 | 17.3515 | 7.8285 | 9.3458 | 31.6686 | 36.1291 | yes |
| 27.315495 | 3512.8945 | 12.4786 | 0.1599 | 10.7309 | 5.0738 | 33.2323 | 64.7924 | 11.0397 | no |
| 30.000000 | 1300.5836 | -1656.6410 | 0.1472 | 9.3988 | 2.8556 | 46.3000 | 63.0781 | 8.7333 | no |
| 40.000000 | 202.0314 | -72.5815 | 0.0767 | 1.3672 | 1.7303 | 58.5190 | 530.7980 | 4.2543 | no |
| 50.000000 | 588.1900 | 706.9550 | 0.1336 | 0.0130 | 1.2783 | 28252.7762 | 289.3565 | 2.4353 | no |

Analytic F_sky at eps_r = 3 is 0.161390 and does not depend on frequency (calculated in E1). The full-wave fraction is 0.1136 at 5 MHz and 0.1599 at 27.315495 MHz (calculated). They meet near z = 51 and differ at the bottom of the band, where the wire is short and the finite height matters. The two models are not forced to agree.

At 50 MHz the wire is 1.6678 λ long (calculated). The solved current reverses along the wire, the broadside moment is small, and the free-space zenith gain is 0.1089 (calculated). On the baseline regolith the zenith gain is 0.0045 and A_eff,sky is 0.0130 m^2 (calculated). The point-source rms becomes 28252.7762 mJy. That is a property of a 10 m wire at 50 MHz in this model, not a failure of the power-balance test. The free-space power ratio at that frequency is 1.000008.

At 27.315495 MHz the three rms values to carry forward are 33.2323 mJy (full-wave), 64.7924 mJy (E1), and 11.040 mJy (placeholder, three decimal places). At 30 MHz the three areas are 9.3988 m^2, 2.8556 m^2, and 30 m^2.

## 6. Sensitivity

Each row is calculated. f_res for free space and for half_eps3.00 comes from the grid 4, 8, 11, 14, 17, 21, and 26 MHz, bisected six times. Other roots are bracketed by the study frequencies and refined by three regula-falsi steps. eps_r cases use tan δ = 0.005/3 and h = 0.05 m. Loss cases use eps_r = 3 and h = 0.05 m. Height cases use eps_r = 3 and tan δ = 0.005/3. Two-layer rows use eps_r1 = 3, tan δ1 = 0.005/3, h = 0.05 m, bedrock tan δ2 = 0.010 (planning value, section 3), and bedrock eps_r of 7.0, 7.5, or 8.0.

| case | f_res (MHz) | R at 30 MHz | X at 30 MHz | f_sky at 30 MHz | A_sky at 30 MHz (m^2) | dS at z = 51 (mJy) |
| --- | --- | --- | --- | --- | --- | --- |
| free | 14.539063 | 4278.0869 | -767.9026 | 0.5000 | 19.5036 | 22.7231 |
| half_eps2.05 | 13.620490 | 2053.4074 | -1975.0555 | 0.2157 | 12.8980 | 27.7625 |
| half_eps3.00 | 13.179688 | 1300.5836 | -1656.6410 | 0.1472 | 9.3988 | 33.2323 |
| half_eps3.85 | 12.952397 | 1056.2526 | -1423.4028 | 0.1103 | 7.2569 | 37.8308 |
| half_tand0.001 | 13.188943 | 1299.9264 | -1657.5079 | 0.1473 | 9.4063 | 33.2329 |
| half_tand0.004 | 13.189961 | 1302.8690 | -1653.6030 | 0.1468 | 9.3729 | 33.2303 |
| half_tand0.010 | 13.191948 | 1308.6387 | -1645.7656 | 0.1458 | 9.3067 | 33.2256 |
| half_h0.01 | 12.317540 | 433.3137 | -986.6596 | 0.1258 | 8.5447 | 34.7078 |
| half_h0.10 | 13.533091 | 2048.4080 | -1806.8384 | 0.1563 | 9.7860 | 32.3373 |
| two_d3_eps7.5 | 13.111070 | 1403.3507 | -1739.5080 | 0.0850 | 5.7074 | 54.9400 |
| two_d5_eps7.5 | 13.236274 | 1322.5387 | -1571.1882 | 0.2088 | 9.2943 | 23.6713 |
| two_d10_eps7.5 | 13.137194 | 1239.1113 | -1646.0193 | 0.1613 | 15.5433 | 40.1265 |
| two_d5_eps7.0 | 13.232216 | 1320.6246 | -1577.2337 | 0.2034 | 9.2689 | 24.2220 |
| two_d5_eps8.0 | 13.240164 | 1324.1986 | -1565.5454 | 0.2141 | 9.3218 | 23.1773 |

Loss tangent from 0.001 to 0.010 moves the z = 51 rms by less than 0.01 mJy (calculated). Permittivity moves it from 27.7625 mJy at eps_r = 2.05 to 37.8308 mJy at eps_r = 3.85 (calculated). Height from 0.01 m to 0.10 m moves the 30 MHz resistance from 433.3137 ohm to 2048.4080 ohm (calculated). A bedrock interface at 3 m drops f_sky at 30 MHz to 0.0850 and raises the z = 51 rms to 54.9400 mJy (calculated). The same interface at 5 m, eps_r2 = 7.5, gives 23.6713 mJy. Depth and bedrock permittivity move the answer by more than the loss tangent does. None of these rows replaces the 30 m^2 placeholder.

## 7. Implications for DEC-008 and Package 3

DEC-008 adopted the analytic E1 comparison and kept the constant 30 m^2 placeholder in the P32 reference. This package supplies the full-wave and layered-medium calculation. It does not supply the measurement. A physical measurement check of the full-wave or layered-medium sky-side effective area A_eff(f) (Package 3, impedance and beam measurement on regolith simulant) is required before reopening DEC-008 or replacing the 30 m^2 placeholder. The numerical tolerance remains undefined. Issue #10 stays open. `sim/phase1_summary.py` now records the Package 1 quantities in the Phase-1 rollup. The DEC-005 30 m^2 placeholder is not edited.

What the calculation changes in the argument, without changing the reference, is the size and the shape of the gap. At 30 MHz the full-wave sky-side area is 9.3988 m^2, about three times the E1 area of 2.8556 m^2 and about one third of the placeholder. At 27.315495 MHz the full-wave rms is 33.2323 mJy, about half the E1 rms of 64.7924 mJy and about three times the placeholder rms of 11.040 mJy. A funder should treat 30 m^2 as an inherited planning input (Smith and Pober 2025; FarView NEC), not as the prediction of this solver.

Package 3 is the regolith-simulant measurement of impedance and beam. It is powered RF. It does not start without Nick's explicit hardware go. Near the antiresonance, calculated Z_in shifts by hundreds of ohms from N = 15 to N = 35 (calculated, Section 4). A measured Z_in should not be accepted or rejected against one mesh as if that impedance were converged. Sky-side area and the P32 rms move only modestly and are the quantities to carry into the comparison, at the baseline eps_r = 3 case and at a second permittivity inside 2.05 to 3.85. They still do not replace the placeholder. The numerical tolerance remains undefined.

## 8. Limitations

The conductor is a thin PEC wire. It is not a flat strip on the soil. The interface is an infinite flat plane, with no rocks and no roughness. The wire sits at a finite height. The baseline 0.05 m is a planning estimate. The wire is not buried and it does not touch the regolith. h = 0 is a perfect-conductor short of the tangential field and is not a physical regolith case.

Ground power is accepted power minus sky power. Dielectric loss and any surface-wave power sit in that remainder. They are not resolved separately, and they are not a flux through a hemisphere inside the Moon.

The production Sommerfeld step differs from the dense trapezoid by −11.2851 + j1.0753 ohm at the baseline 30 MHz point (calculated). Areas and sensitivities inherit that quadrature uncertainty. The Hankel expansion for the Bessel functions is accurate to about 10^{-11} at |z| = 15 (calculated against the power series). It is not the dominant error.

No bench measurement has been compared with these impedances or areas. A physical measurement check of the full-wave or layered-medium sky-side effective area A_eff(f) (Package 3, impedance and beam measurement on regolith simulant) is required before reopening DEC-008 or replacing the 30 m^2 placeholder. The numerical tolerance remains undefined.
