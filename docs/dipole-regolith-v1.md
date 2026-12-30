# Dipole on regolith, analytic element model, v1

- **Date:** 2026-12-29
- **Status:** DEC-008 Accepted (2026-12-29), decision point ([issue #10](https://github.com/PixnBits/lunar-21cm-array/issues/10))
- **Model:** `sim/dipole_regolith.py` (`python3 -m sim.dipole_regolith`)
- **Layout:** P32, DEC-005. Element: crossed 10 m dipoles, one linear arm in this model. Emissions budget: DEC-007.

Quantitative statements are labeled measured, calculated, planning estimate, or published. "Published" means a cited source states the value. Where a figure is absent from the sources in Section 10, the text says so. Every calculated number in this note comes from the analytic model. None of them is a full-wave electromagnetic simulation, and none is a measurement.

Regenerate the tables with `python3 -m sim.dipole_regolith`. The same blocks are written to `results/dipole_regolith_v1.md`. The full grid is `results/dipole_regolith_v1.csv`. The result class on every CSV row is `calculated`.

## 1. Scope

DEC-001 calls for a validated dipole-on-regolith model as part of the 2027 ground program. This study supplies the Phase-1 comparison model for one element over 5-50 MHz (planning estimate, published in the pathfinder reference). It compares four element options against the constant 30 m^2 placeholder used by DEC-005. It does not replace that placeholder.

The layout that consumes the element is P32: 32 elements (calculated from the pathfinder configuration, 6 by 4 plus 8 halo). Point-source rms uses N = 32, B = 10 MHz, and t = 1000 h, the same bandwidth and integration as `point_source_rms_mjy` in the pathfinder reference (planning estimates). The study frequencies are 5, 10, 17, 27.315495, 30, 40, and 50 MHz. 27.315495 MHz is the z = 51 frequency, `observed_frequency_hz(51)`, with the measured rest frequency 1420.405751768 MHz (calculated). z = 51 is a planning estimate from the pathfinder reference.

The element options are:

- E1, the baseline: a surface-laid 10 m tip-to-tip dipole into a high-impedance front end.
- E2: a surface-laid 5 m tip-to-tip dipole, with the high-impedance front end and with a 50 ohm receiver, direct and conjugate-tuned.
- E3: a 10 m dipole elevated 1 m above the regolith (planning estimate), with the same three front ends. The height is the distance at which Rotermund et al. 2026 report that impedance is insensitive to eps_r.
- E4: the E1 geometry into a 50 ohm receiver, direct and conjugate-tuned. E1 itself carries only the high-impedance front end.

The pathfinder element is a crossed dipole (DEC-005). This model treats one arm as a single linear dipole. Mutual coupling between the two arms, and among the 32 elements, is not computed.

The study does not install an electromagnetic solver, does not select a flight front end, and does not operate a transmitter or any powered hardware.

## 2. Sources and published regolith and antenna values

### 2.1 Collecting-area placeholder and flight antennas

The pathfinder placeholder is A_eff = 30 m^2 per element per polarization, constant in frequency (planning estimate, published; Smith and Pober 2025, ApJ 984, 116, "Aeff = 30 m2 per polarization"). FarView uses "10-m tip-to-tip thin-wire antennas" and states that the effective collecting area was "modeled using NEC4.2 simulations which consider that the dipole wires rest directly on the regolith (~30 m2 per dipole or ~3 km2 for full array at 30 MHz)" (published; Polidan et al. 2024). That NEC result is an input to the comparison. It is not reproduced by the analytic areas in Section 4.

FARSIDE uses 128 dual-polarization dipoles of 20 m tip-to-tip, so 10 m arms, and a high-impedance amplifier that measures open-circuit voltage (published; Burns et al. 2019). The short-dipole radiation resistance quoted there is 20 π^2 (L/λ)^2 (published). Their NEC4.2 half-space is eps_r = 3 + 0.005j, taken from Carrier, Olhoeft and Mendell 1991, Lunar Sourcebook (published, as cited by FARSIDE). A transmitting antenna on a dielectric radiates more power into the dielectric than into space by a factor eps_r^(3/2), citing Rutledge and Muha, about 5 (7 dB) for eps_r = 3 (published). Regolith reflection reduces the effective height to 73% of free space (published). The Lunar Sourcebook primary tables were not reviewed directly.

DEX starts from a 5 m tip-to-tip antenna with no ground plane (published; Brinkerink et al. 2025). CDF simulations of dipoles on regolith with Chang'E-3 properties gave preliminary reassurance for two-dimensional dipoles directly on the surface (published). The sensitivity example assumes λ^2/3 per dipole (published). Regolith impact was not taken into account in the design at the time (published). λ^2/3 is recorded as that published assumption. It is not this model's effective area.

LuSEE-Night uses dipoles about 6 m tip-to-tip and a high-impedance low-noise JFET front end (published; Bale et al. 2023). Voltage measurement is described as robust against impedance mismatch (published). The band cited for that instrument is 1-50 MHz (published).

ROLSES-1 uses four 2.5 m stacer monopoles on the Odysseus lander (published; Hibbard et al. 2025). A regolith permittivity derived from ROLSES-1: not found in the sources reviewed.

Rotermund, Suzuki, Bale and Slosar 2026 report an HFSS integral-equation simulation of a 6 m tip-to-tip dipole, 1 mm wide PEC strips, 50 ohm port, at heights 0-5 m over a lossless half-space eps_r = 4, from 1 to 50 MHz (published). Impedance is largely unaffected by height except below about 20 cm (published). At 0 m the peak real-impedance frequency shifts by over 15 MHz (published). On the surface the peak shifts to lower frequency as eps_r goes from 4 to 6, 8, and 12 (published). At 1 m, changes in eps_r have negligible effect on impedance (published). At 0.1 m the changes are small (published). Their antenna temperature is T_A = T_sky F_sky + T_moon (1 - F_sky), with T_moon = 100 K at night (published assumption). The voltage-divider front end, after Zaslavsky et al. 2011, is Z_rec = 1 / (1/R_out + i ω C_B), with R_out = 1 MΩ and C_B = 35 pF, the STEREO/WAVES values, and a JFET noise floor of 3 nV/√Hz (published assumptions). Their conclusion is that a dipole on or very near the surface has a response highly sensitive to regolith permittivity, that a small height largely removes that dependence, and that raising the dipole increases sky coupling and beam complexity (published). Zaslavsky et al. 2011 was not reviewed directly. Saliwanchik et al. 2024 was not reviewed for this study.

### 2.2 ITU-R P.2170-0

ITU-R P.2170-0 (09/2025), Annex C, gives the regolith real permittivity as eps'_reg = 1.919^ρ, with ρ in g/cm^3, independent of frequency and temperature from 1 MHz to 37 GHz (published). The loss tangent is tan δ = 10^((0.0272 f_GHz + 0.2967) ρ + 0.027 S - 3.058), with S = %TiO2 + %FeO (published). Bulk density is ρ(z) = 1.890 (0.0169 + z) / (0.0290 + z) g/cm^3. The recommendation prints minus signs on the depth terms and states that the minus sign on the depth axis is not shown. This study takes z as depth, positive downward (published relation, that reading). The complex permittivity in the recommendation is eps' - i eps' tan δ (published).

Figures 6 and 7 of the recommendation use TiO2 = 4% and FeO = 15%, so S = 19, as an example, with a typical regolith thickness of 2 m (published example). A far-side site value of S: not found in the sources reviewed. In the absence of local data the recommendation says eps' can be assumed to be 2.0 (published). That default is not substituted for the three permittivity cases in Section 3. Olhoeft and Strangway 1975 are cited by the recommendation. Those primary tables were not reviewed directly.

The relations are implemented as `regolith_density_g_cm3`, `regolith_eps_real`, and `regolith_loss_tangent`. At the surface, z = 0, the calculated density is 1.1014 g/cm^3 and eps' is 2.0501. At 0.1, 0.5, and 1 m the calculated densities are 1.7127, 1.8468, and 1.8678 g/cm^3, and eps' is 3.0537, 3.3325, and 3.3785. At S = 19 and z = 0, tan δ is 0.006053 at 5 MHz and 0.006071 at 50 MHz (calculated). The frequency slope across the science band is small. These ITU values are context. The dipole cases use the published eps_r and tan δ values in Section 2.3, not a depth integral of the ITU profile.

### 2.3 Published permittivity and loss used as cases

Dasgupta 2026, citing Hayne et al., gives a surface density of 1.10 g/cm^3 and a deep density of 1.80 g/cm^3, and eps' = 2.05 at the surface and 3.23 at the deep density (published). ChaSTE, on Chandrayaan-3, has a mean density of 1.94 g/cm^3 over the upper 10 cm and eps' about 3.5, against 1.43 g/cm^3 and about 2.5 from the Hayne profile over the same depth (published). Chang'E-4 radar at 500 MHz gives regolith eps' = 2.64-3.85 and tan δ = 0.0032-0.0044 (published). Two analyses of the upper 30 cm give 2.35 ± 0.20 and 2.78 ± 0.01 (published). Chang'E-6 gives eps' = 2.22 ± 0.72 and tan δ = 0.010 ± 0.002 (published). Dasgupta states that the loss tangent below 0.2 GHz is not fixed by sample measurements (published), and that an impedance-boundary approximation differs from that paper's layered calculation by 0.13-0.17 in ground fraction for a 6 m dipole 0.3-3.5 m above a far-side profile (published). Hayne et al. were not reviewed directly.

The real-permittivity cases are 2.05 (surface, density-based; published), 3.00 (FARSIDE nominal, the baseline; published), and 3.85 (upper end of the Chang'E-4 regolith range; published). The loss-tangent cases are 0.001667, 0.004, and 0.010. The value 0.001667 is 0.005/3. The FARSIDE value 3 + 0.005j is read here as eps'' = 0.005, so tan δ = eps'' / eps' (calculated from the published complex value). 0.004 is the Chang'E-4 scale (published). 0.010 is the Chang'E-6 value (published). The baseline tan δ is 0.001667. The analytic radiation-efficiency bounds do not depend on tan δ. tan δ enters only the plane-wave attenuation length.

## 3. Method and validity limits

The calculation is analytic. A full-wave or layered-medium solution of a dipole on lossy, graded regolith is the check this model is waiting for. Until that check exists, the numbers below are comparison figures.

**Interface permittivity.** A wire on the vacuum-regolith interface uses eps_eff = (1 + eps_r) / 2 (quasi-static analytic approximation). The shortening factor is n_eff = sqrt(eps_eff), and λ_eff = λ0 / n_eff, with λ0 = c / f and c = 299792458 m/s from the pathfinder module. For eps_r = 3.00, eps_eff = 2 and n_eff = 1.414214 (calculated). The elevated case uses eps_eff = 1 and the free-space wavelength. That step is justified qualitatively by the Rotermund et al. result that impedance at 1 m is insensitive to eps_r (published). It is not a continuous function of height. Height enters only as the binary choice surface or 1 m.

**Impedance.** The feed impedance is the induced-EMF formula for a thin center-fed dipole with a sinusoidal current (Balanis). The wavenumber is k = 2π / λ_eff. The medium impedance is η = η0 / n_eff on the surface and η0 for the elevated case, with η0 = 376.730313668 ohm. Resistance and reactance are referred to the feed current by dividing by sin^2(k L / 2). The wire radius is a = 1 mm (planning estimate, taken from the 1 mm strip width in Rotermund et al.). Si and Ci are computed by power series below argument 16 and by the asymptotic expansion at and above 16. The standard-library math module has neither function. Loss tangent is not inserted into the antenna impedance. η stays real.

A free-space half-wave dipole at a = 1 mm returns 73.0790 + j42.5151 ohm (calculated). That lies within 0.1 ohm of the classical 73.1 + j42.5 ohm figure. The difference is the use of η0 rather than 120π. A short dipole, L = 0.01 λ, has a radiation resistance within a relative error of 10^−3 of 20 π^2 (L/λ)^2, and a negative reactance (calculated). The resistance formula does not depend on radius. At a fixed frequency the three planning radii 0.5, 1, and 2 mm therefore share one resistance. Reactance, and the frequency at which reactance crosses zero, do depend on radius.

Rows with |sin(k L / 2)| < 0.1 are flagged `sinusoidal_model_unreliable`. The assumed feed current is near zero, so the referred impedance is not a design value. Flagged rows stay in the CSV. They are omitted from the design comparisons below.

**Resonance.** The resonance frequency is the first frequency at which feed reactance crosses zero from negative, found by a scan and bisection. The ideal half-wave frequency is c / (2 L n_eff). The shift is reported against the free-space ideal c / (2 L). Finite radius places the reactance zero slightly below the ideal half-wave. This zero is a property of the sinusoidal model. It is not a measured resonance and not a full-wave resonance.

**Mismatch and the high-impedance front end.** Power mismatch efficiency is η_m = 4 R_A R_L / ((R_A + R_L)^2 + (X_A + X_L)^2). Direct 50 ohm rows use R_L = 50 ohm and X_L = 0. Conjugate-tuned rows use X_L = −X_A (planning case). The tuner is lossless in this model. A high-impedance voltage amplifier is not characterized by power-match efficiency. Its figure of merit is the voltage division and the amplifier voltage noise. The divider factor is |Z_rec / (Z_rec + Z_A)|^2, with the Rotermund values R_out = 1 MΩ and C_B = 35 pF (published assumptions). That factor can exceed 1 when the inductive dipole and the capacitive receiver form a series resonance. The excess is a voltage step-up. It is kept.

**Sky fraction.** F_sky = 1 / (1 + eps_r^1.5), from the published eps_r^(3/2) power partition (FARSIDE, citing Rutledge and Muha), applied here as an analytic approximation. For eps_r = 3 the value is 0.161390 (calculated), about 0.1614. The accuracy of this partition for a horizontal dipole on regolith requires full-wave verification. On the surface the lower and upper bounds are this value. For the dipole at 1 m, a numerical F_sky: not found in the sources reviewed. Rotermund et al. give sky fraction only in figures. The elevated rows are bracketed by the surface F_sky and by 1.

The FARSIDE statement that regolith reflection reduces effective height to 73% of free space is recorded and is not applied. F_sky already partitions the power. Stacking the 73% factor on that partition would count the regolith twice. The factor remains a published statement awaiting a full-wave check.

**Radiation efficiency.** The upper bound is η_rad = 1, a lossless antenna. The lower bound is η_rad = F_sky, the pessimistic case in which every watt launched into the regolith is absorbed. Neither bound depends on tan δ. The plane-wave power attenuation length in the regolith is reported as context: L_att = 1 / (2α), with α = (2π f / c) sqrt(eps_r / 2) sqrt(sqrt(1 + tan^2 δ) − 1), using the ground eps_r. A near-field dielectric-loss efficiency for a dipole on lossy regolith requires a full-wave or layered-medium calculation. It is not computed here. The lower delivered area multiplies by F_sky twice, once inside the sky-side area and once as η_rad. That product is the stated pessimistic bound.

**Effective area.** Directivity D is the sinusoidal free-space pattern at electrical length k_eff L / 2, integrated numerically. It is not a half-space beam. The sky-side matched area is A_match_sky = D λ0^2 / (4π) × F_sky. For a 50 ohm front end the delivered area is A_del = A_match_sky × η_m × η_rad. For the high-impedance front end the delivered area used for interferometry is A_match_sky × η_rad. The voltage divider scales the signal and the sky noise together, so it is not applied to that area. The baseline comparisons use η_rad = 1. The lower bound is shown beside it. These areas are not written into DEC-005.

**Antenna temperature and noise.** T_A = F_sky T_sky + (1 − F_sky) T_moon. T_sky is `system_temperature_k`, the FV24 law T = 5000 K (ν_MHz / 50)^(−2.5) (planning estimate, published, as used by the pathfinder reference). T_moon = 100 K (published assumption, Rotermund et al.). For the high-impedance front end, V_oc^2/Hz = 4 k_B T_A R_A and V_out^2 = V_oc^2 |divider|^2, with k_B = 1.380649 × 10^(−23) J/K. The comparison noise is v_n = 3 nV/√Hz (published assumption, Rotermund et al.). The ratio (V_out / v_n)^2 is reported. The receiver noise referred to the antenna terminals is T_rx_ref = v_n^2 / (4 k_B R_A) / |divider|^2. The row is sky-noise dominated when T_A > T_rx_ref. A separate ratio, T_sky × η_rad × |divider|^2 / T_rx_ref at η_rad = 1, is also reported. The divider sits in that numerator and already sits inside T_rx_ref, so the two ratios answer different questions. The dominance test used here is T_A / T_rx_ref.

A receiver noise temperature for a 50 ohm LNA: not found in the sources reviewed. The 50 ohm rows are reported at T_rx = 100, 300, and 1000 K (planning estimates), as T_A η_m against T_rx. For those rows the transfer factor in T_sky × η_rad × η_transfer / T_rx is η_m.

**Point-source rms.** The P32 rms is dS = 2 k_B T_sys_eff / (A_sky sqrt(N (N − 1) B t)), the pathfinder helper, in mJy. For the high-impedance rows, T_sys_eff = T_A + T_rx_ref and A_sky = A_match_sky × η_rad. For the 50 ohm rows, T_sys_eff = T_A + T_rx / η_m and A_sky = A_match_sky × η_rad. η_m is inside T_sys and is not applied to A_sky a second time. The placeholder uses A_eff = 30 m^2 and T_sys = T_sky. At 27.315495 MHz that placeholder is 11.0397 mJy, which is 11.040 mJy at three decimal places (calculated). The ratio dS_model / dS_placeholder is reported. When η_rad = 1 and receiver noise is small, F_sky largely cancels between T_A and A_match_sky, and the ratio moves toward 30 / (D λ0^2 / 4π).

## 4. Element performance across 5-50 MHz

### 4.1 Resonance

Wire radius 1 mm (planning estimate). Frequencies are MHz. Shifts are relative to the free-space ideal half-wave. All values are calculated.

| Geometry | eps_r | f_res | f_half ideal | f_half free space | Shift of f_res | R at resonance (ohm) |
| --- | --- | --- | --- | --- | --- | --- |
| E1 and E4, 10 m, surface | 2.05 | 11.798737 | 12.138242 | 14.989623 | -3.190886 | 54.4901 |
| E1 and E4, 10 m, surface | 3.00 | 10.302804 | 10.599264 | 14.989623 | -4.686819 | 47.5815 |
| E1 and E4, 10 m, surface | 3.85 | 9.356525 | 9.625756 | 14.989623 | -5.633098 | 43.2113 |
| E2, 5 m, surface | 2.05 | 23.533502 | 24.276484 | 29.979246 | -6.445744 | 54.0672 |
| E2, 5 m, surface | 3.00 | 20.549747 | 21.198528 | 29.979246 | -9.429499 | 47.2122 |
| E2, 5 m, surface | 3.85 | 18.662319 | 19.251511 | 29.979246 | -11.316927 | 42.8759 |
| E3, 10 m, 1 m | any of the three | 14.570365 | 14.989623 | 14.989623 | -0.419258 | 67.2903 |

Caption: sinusoidal-model resonance (calculated). E3 does not depend on eps_r because the elevated approximation uses free space. The surface resonances move down as eps_r rises, in the same direction as the published HFSS trend for a dipole on the surface (Rotermund et al.). The ideal half-wave at eps_r = 3 for the 10 m dipole is 10.599264 MHz, 4.390359 MHz below the free-space ideal (calculated). The finite-radius zero sits another 0.296460 MHz lower, at 10.302804 MHz.

Varying the planning radius at eps_r = 3 for the 10 m surface dipole moves the resonance from 10.326298 MHz at 0.5 mm, to 10.302804 MHz at 1 mm, to 10.274874 MHz at 2 mm (calculated). Resistance at those three zeros is 47.8942, 47.5815, and 47.2122 ohm because the zero has moved, not because the resistance formula contains the radius. At 5 MHz the shared resistance is 8.3716 ohm and the reactances are -752.8152, -688.5743, and -624.3334 ohm (calculated).

### 4.2 Baseline E1 at eps_r = 3

F_sky = 0.161390 (calculated). On this surface row the two sky-fraction bounds are equal, so A_match_sky and A_del at η_rad = 1 are the same number. The pessimistic delivered area uses η_rad = F_sky. No E1 row is flagged. The high-impedance divider is reported and is not folded into A_del.

| f (MHz) | R (ohm) | X (ohm) | Divider | A_match and A_del, η_rad = 1 (m^2) | A_del, η_rad = F_sky (m^2) | T_A (K) | T_rx_ref (K) | T_A/T_rx_ref | Dominated |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | 8.3716 | -688.5743 | 0.323876 | 70.5606 | 11.3878 | 255264.612 | 60105.131 | 4.247e0 | yes |
| 10.000000 | 43.7183 | -30.6547 | 0.870548 | 18.7401 | 3.0245 | 45193.871 | 4281.965 | 1.055e1 | yes |
| 17.000000 | 418.4104 | 1120.1909 | 0.079303 | 7.8285 | 1.2634 | 12055.417 | 4911.431 | 2.455e0 | yes |
| 27.315495 | 108.9710 | -412.9199 | 0.079733 | 5.0738 | 0.8189 | 3741.916 | 18756.543 | 1.995e-1 | no |
| 30.000000 | 65.3047 | -134.4514 | 0.266908 | 2.8556 | 0.4609 | 2977.669 | 9349.591 | 3.185e-1 | no |
| 40.000000 | 1579.7082 | 2392.2248 | 0.001681 | 1.7303 | 0.2793 | 1493.549 | 61363.573 | 2.434e-2 | no |
| 50.000000 | 94.2685 | -237.6272 | 0.070785 | 1.2783 | 0.2063 | 890.813 | 24422.538 | 3.648e-2 | no |

Caption: E1 baseline, eps_r = 3.00, tan δ not in the impedance, wire radius 1 mm (calculated analytic approximation). Areas are the sky-side values. The placeholder beside every row is 30.0000 m^2. T_sky at 27.315495 MHz is 22665.866 K (calculated). T_moon = 100 K (published assumption).

The same three eps_r values give F_sky = 0.254120, 0.161390, and 0.116901 (calculated). At 27.315495 MHz the E1 sky-side areas are 6.9763, 5.0738, and 2.4392 m^2 (calculated).

At 30 MHz the free-space pattern area D λ0^2 / (4π), before F_sky, is 17.6936 m^2 (calculated). At 10 MHz it is 116.1162 m^2 (calculated). The published NEC figure at 30 MHz is about 30 m^2. The analytic sky-side area at that frequency is 2.8556 m^2. Both the pattern, which is a free-space sinusoid, and the F_sky partition contribute to that gap. The gap is why Section 7 keeps the placeholder.

### 4.3 Flagged rows

Twelve rows are flagged `sinusoidal_model_unreliable` (calculated). The 5 m surface dipole at eps_r = 2.05 and 50 MHz has |sin(k L / 2)| = 0.093493 on all three of its front ends. The 10 m elevated dipole at 30 MHz has |sin(k L / 2)| = 0.002175 at all three permittivities and all three front ends. A free-space 10 m dipole is nearly one wavelength at 30 MHz (λ0 = 9.9931 m, calculated). Those nine elevated rows, and the three 5 m rows, are not design values. The E1 baseline has no flagged frequency.

### 4.4 Attenuation length

At eps_r = 3 and the baseline tan δ, L_att is 3305.686 m at 5 MHz, 1652.843 m at 10 MHz, 972.261 m at 17 MHz, 605.094 m at 27.315495 MHz, 550.948 m at 30 MHz, 413.211 m at 40 MHz, and 330.569 m at 50 MHz (calculated). At tan δ = 0.004 and 0.010 the 30 MHz lengths are 229.562 m and 91.826 m (calculated). These lengths are many dipole lengths. They are context for a plane wave. They are not a dipole radiation efficiency. The lower η_rad bound remains the pessimistic assignment, independent of these lengths.

## 5. Sensitivity to regolith, length, height, and the receiver

**Permittivity.** On the surface, raising eps_r from 2.05 to 3.85 lowers the 10 m resonance from 11.798737 MHz to 9.356525 MHz and lowers F_sky from 0.254120 to 0.116901 (calculated). At 27.315495 MHz the E1 high-Z rms values are 47.6547, 64.7924, and 65.7706 mJy, ratios 4.3167, 5.8690, and 5.9576 to the placeholder (calculated). None of the three is sky-noise dominated at that frequency: the T_A / T_rx_ref ratios are 3.449e-1, 1.995e-1, and 3.322e-1 (calculated). The elevated impedance at 10 MHz is 25.6966 − j500.6371 ohm at all three permittivities (calculated), which is the content of the free-space approximation.

**Loss tangent.** The three tan δ values change L_att and leave the impedance, F_sky, η_rad bounds, and the rms unchanged (calculated). Dasgupta's statement that tan δ below 0.2 GHz is not fixed by sample measurements (published) is why three published values are carried and why none of them is promoted to a radiation efficiency.

**Length.** The 5 m surface dipole at eps_r = 3 resonates at 20.549747 MHz (calculated). Its high-Z sky-side area at 27.315495 MHz is 2.7188 m^2 and its rms is 32.5325 mJy, ratio 2.9469 (calculated). That row is sky-noise dominated, ratio 1.619e0. At 5, 10, 17, 30, 40, and 50 MHz the same option is not sky-noise dominated (calculated). The 40 MHz high-Z rms is 1400.9060 mJy, ratio 329.2904, on an unflagged row whose resistance is 4749.0487 ohm (calculated). A shorter dipole moves the resonance up into the science band and leaves the band edges electrically short or close to the unreliable region.

**Height.** At eps_r = 3 the elevated high-Z rms, using the surface F_sky as the lower bracket and 1 as the upper bracket, is 97.1961 to 60.4180 mJy at 5 MHz, 59.4764 to 40.3218 mJy at 10 MHz, and 26.6615 to 26.0222 mJy at 17 MHz (calculated). The upper bracket is the smaller rms because A_sky grows with F_sky while T_A grows with it as well, and in these rows the area wins. At 27.315495 MHz the bracket is 282.7282 to 58.9048 mJy (calculated). The 30 MHz elevated rows are flagged and are not used. Impedance at 1 m does not track eps_r in this approximation, which is the modeling reason the height was chosen. The sky fraction at 1 m remains an open bracket.

**Receiver.** On the E1 geometry at eps_r = 3, conjugate tuning into 50 ohm with T_rx = 300 K (planning estimate) gives rms values 52.9873, 35.4733, 23.9696, 11.7780, 16.7992, 33.9088, and 13.9686 mJy at the seven frequencies, ratios 0.0688, 0.2606, 0.6634, 1.0669, 1.9236, 7.9704, and 5.7359 (calculated). The mismatch efficiencies are 0.491400, 0.995507, 0.381399, 0.862393, 0.982382, 0.118956, and 0.905844 (calculated). At 27.315495 MHz this planning case is 11.7780 mJy against the high-Z value 64.7924 mJy. At 50 MHz it is 13.9686 mJy against 289.3565 mJy. Direct 50 ohm, with X_L = 0, is less efficient wherever the reactance is large: at 27.315495 MHz, η_m = 0.111323 and the 300 K rms is 18.5370 mJy (calculated). Near the baseline resonance, at 10 MHz, the three front ends are close: high-Z 38.5770 mJy, direct 35.4984 mJy, tuned 35.4733 mJy (calculated).

The high-Z divider on E3 at 17 MHz is 5.960192 (calculated), above 1. That is the series step-up. It is not clipped.

## 6. P32 sensitivity against the 30 m^2 placeholder

The placeholder rms at the seven frequencies is 770.1139, 136.1382, 36.1291, 11.0397, 8.7333, 4.2543, and 2.4353 mJy (calculated). The z = 51 entry is 11.040 mJy at three decimal places.

For E1 at eps_r = 3 and η_rad = 1, the high-Z rms and the ratio to that placeholder are:

| f (MHz) | dS high-Z (mJy) | Ratio | dS, η_rad = F_sky (mJy) | Pessimistic ratio | dS, 50 ohm tuned, 300 K (mJy) | Tuned ratio |
| --- | --- | --- | --- | --- | --- | --- |
| 5.000000 | 65.3076 | 0.0848 | 404.6558 | 0.5254 | 52.9873 | 0.0688 |
| 10.000000 | 38.5770 | 0.2834 | 239.0290 | 1.7558 | 35.4733 | 0.2606 |
| 17.000000 | 31.6686 | 0.8765 | 196.2234 | 5.4312 | 23.9696 | 0.6634 |
| 27.315495 | 64.7924 | 5.8690 | 401.4635 | 36.3654 | 11.7780 | 1.0669 |
| 30.000000 | 63.0781 | 7.2227 | 390.8417 | 44.7532 | 16.7992 | 1.9236 |
| 40.000000 | 530.7980 | 124.7669 | 3288.9054 | 773.0746 | 33.9088 | 7.9704 |
| 50.000000 | 289.3565 | 118.8169 | 1792.8969 | 736.2077 | 13.9686 | 5.7359 |

Caption: P32 point-source rms (calculated). N = 32, B = 10 MHz, t = 1000 h. High-Z uses T_sys = T_A + T_rx_ref and A_sky = A_match_sky × η_rad. The tuned column uses T_rx = 300 K (planning estimate), η_rad = 1, and F_sky = 0.161390. The 40 and 50 MHz high-Z ratios are large because the divider is small and T_rx_ref exceeds T_A. The pessimistic column assigns η_rad = F_sky and is an upper envelope on the rms, not a loss measurement.

At 10 MHz, where the baseline is sky-noise dominated, the free-space pattern area is 116.1162 m^2 and 30 / 116.1162 is 0.2584 (calculated). The model ratio is 0.2834. The two are close, which is the F_sky cancellation described in Section 3. At 30 MHz the free-space pattern area is 17.6936 m^2, so the same cancellation would leave a ratio near 30 / 17.6936 = 1.6955 (calculated). The actual high-Z ratio is 7.2227 because T_rx_ref = 9349.591 K sits above T_A = 2977.669 K (calculated). The analytic model therefore misses the published ~30 m^2 both in area and, above the resonance region, in the noise budget. Neither miss is repaired by writing the analytic area into DEC-005.

## 7. Findings and DEC-008 recommendation

The baseline surface dipole, 10 m tip-to-tip, eps_r = 3, wire radius 1 mm, resonates at 10.302804 MHz in the sinusoidal model, with feed resistance 47.5815 ohm (calculated). The ideal half-wave in the interface medium is 10.599264 MHz. The free-space ideal is 14.989623 MHz. F_sky at this permittivity is 0.161390 (calculated). The sky-side areas at η_rad = 1 are 70.5606, 18.7401, 7.8285, 5.0738, 2.8556, 1.7303, and 1.2783 m^2 across the seven frequencies (calculated). At 30 MHz the free-space pattern area before F_sky is 17.6936 m^2 (calculated), set next to the published NEC figure of about 30 m^2.

The placeholder rms at 27.315495 MHz is 11.040 mJy at three decimal places (calculated). The baseline high-Z rms values are 65.3076, 38.5770, 31.6686, 64.7924, 63.0781, 530.7980, and 289.3565 mJy, ratios 0.0848, 0.2834, 0.8765, 5.8690, 7.2227, 124.7669, and 118.8169 (calculated). T_A / T_rx_ref is 4.247e0 at 5 MHz, 1.055e1 at 10 MHz, and 2.455e0 at 17 MHz, so those three frequencies are sky-noise dominated (calculated). At 27.315495, 30, 40, and 50 MHz the ratios are 1.995e-1, 3.185e-1, 2.434e-2, and 3.648e-2, so referred receiver noise exceeds T_A (calculated). The 50 MHz high-Z rms is 289.3565 mJy, ratio 118.8169.

The 5 m surface resonance at eps_r = 3 is 20.549747 MHz (calculated). The elevated 10 m resonance is 14.570365 MHz and does not depend on eps_r in this approximation (calculated). Twelve rows are flagged `sinusoidal_model_unreliable`. No E1 row is flagged. A conjugate-tuned 50 ohm receiver at the planning temperature 300 K gives 11.7780 mJy at 27.315495 MHz on the baseline geometry (calculated), against the high-Z value 64.7924 mJy. A measured 50 ohm LNA noise temperature: not found in the sources reviewed.

**Decision.** Adopt the analytic dipole-on-regolith model as the Phase-1 comparison model for the element, and retain the FarView-style surface-laid 10 m tip-to-tip dipole with a high-impedance front end as the Phase-1 element modeling baseline. Keep the constant 30 m^2 placeholder in the DEC-005 P32 reference until a full-wave or layered-medium solution, checked against measurement, provides frequency-dependent A_eff. Do not substitute analytic A_eff values into DEC-005 sensitivity. The decision is reversible. The record is DEC-008.

The high-Z baseline remains the comparison element for four reasons that sit in the same grid. The analytic area at 30 MHz is 2.8556 m^2 on the sky side and 17.6936 m^2 before F_sky, and neither is the published NEC area of about 30 m^2, so the grid is not yet an A_eff to install in DEC-005. The 50 ohm temperatures are planning estimates. FARSIDE, LuSEE-Night, and the Rotermund voltage-divider model use a high-impedance voltage measurement (published), for the reason this grid also shows: surface reactance is large and permittivity-dependent, and a power match has to track it. The E1 rows are inside the sinusoidal model at every study frequency. The rms gap versus alternative (d) is recorded, and it is a measurement task for the front end.

Alternatives that stay computable:

- (a) Replace the placeholder now with the analytic A_eff(f). The 30 MHz sky-side area would become 2.8556 m^2 (calculated) in place of 30 m^2. That step is not taken.
- (b) A surface-laid 5 m dipole. Its resonance at eps_r = 3 is 20.549747 MHz (calculated). The band edges are electrically shorter, and the 50 MHz, eps_r = 2.05 rows are flagged.
- (c) A 10 m dipole elevated about 1 m. Impedance loses its eps_r dependence in this approximation, and F_sky is an open bracket from the surface value to 1. The 30 MHz rows are flagged `sinusoidal_model_unreliable`. The resonance is 14.570365 MHz (calculated).
- (d) A 50 ohm receiver with conjugate matching instead of a high-impedance front end. At T_rx = 300 K (planning estimate) and eps_r = 3, the rms at 27.315495 MHz is 11.7780 mJy (calculated). The match must track X_A(f, eps_r).

## 8. 2027 ground and EM-solver tests

Proposed work, not results of this study:

1. A full-wave or layered-medium solution for A_eff(f), impedance, and the sky and ground beams of the 10 m dipole, on a half-space and on a graded-density profile, at the study frequencies, for eps_r = 2.05, 3.00, and 3.85 and tan δ = 0.001667, 0.004, and 0.010, at heights 0 and 1 m.
2. A measured impedance and beam of a prototype dipole on regolith simulant, at the same frequencies, for comparison with that solution and with this analytic grid.
3. A measured noise and input impedance of the high-impedance front end and of any 50 ohm candidate, so the 3 nV/√Hz and 35 pF assumptions, and the planning temperatures 100, 300, and 1000 K, can be replaced.
4. A site-specific far-side permittivity and loss tangent at 5-50 MHz, so S = 19 and the three published cases can be replaced by a local profile.

Any test that uses powered hardware or a transmitter requires Nick's explicit go. This study operates no transmitter and no powered hardware. Installing NEC, FEKO, or HFSS is outside this increment. The comparisons above remain the analytic grid until those measurements exist.

## 9. Open items

- Full-wave or layered-medium A_eff(f), checked against measurement, is not available. Analytic areas stay out of DEC-005.
- The elevated F_sky at 1 m: not found in the sources reviewed. The bracket is the surface value and 1.
- A 50 ohm LNA noise temperature: not found in the sources reviewed. The 100, 300, and 1000 K columns are planning estimates.
- A regolith permittivity derived from ROLSES-1: not found in the sources reviewed.
- A far-side value of S = %TiO2 + %FeO: not found in the sources reviewed. The ITU table uses S = 19 as the recommendation's figure example.
- Olhoeft and Strangway 1975 and the Lunar Sourcebook primary tables were not reviewed directly. Saliwanchik et al. 2024 was not reviewed.
- Near-field dielectric loss of a dipole on lossy regolith is not computed. L_att is a plane-wave length.
- The ITU density profile is tabulated and is not integrated into the dipole. The dipole uses one real eps_r.
- Dasgupta's layered calculation and the impedance-boundary approximation differ by 0.13-0.17 in ground fraction for a 6 m dipole 0.3-3.5 m up (published). This model does not resolve that difference.
- The 73% effective-height factor (published, FARSIDE) is not applied on top of F_sky.
- Crossed-dipole coupling and array mutual coupling are not computed. The pathfinder element is crossed (DEC-005).
- Wire radius 0.5, 1, and 2 mm, the 1 m height, and the lossless series reactance −X_A are planning estimates.
- Twelve sinusoidal-model rows are not design values. A 10 m free-space dipole at 30 MHz is the elevated case.
- The full re-evaluation table for DEC-008 will be recorded in [issue #10](https://github.com/PixnBits/lunar-21cm-array/issues/10). The triggers are a full-wave or layered-medium A_eff(f); a measured impedance or beam on regolith simulant; a site-specific far-side permittivity and loss tangent at 5-50 MHz; a measured front-end noise and input impedance; a change of element length or height; and Rotermund-type evidence that surface-placement chromaticity is unacceptable for calibration.

## 10. References

- Balanis, C. A. Antenna Theory: Analysis and Design. Induced-EMF method for a thin center-fed dipole with sinusoidal current. The equation numbers are edition-dependent and are not cited here.
- Bale et al. 2023, LuSEE-Night. https://arxiv.org/abs/2301.10345
- Brinkerink et al. 2025, DEX. https://arxiv.org/abs/2504.03418
- Burns et al. 2019, FARSIDE. https://arxiv.org/abs/1907.05407
- Carrier, Olhoeft and Mendell 1991, Lunar Sourcebook. Cited as cited by FARSIDE and by Dasgupta. Not reviewed directly.
- Dasgupta 2026. https://arxiv.org/abs/2611.38758
- Hayne et al. Cited as cited by Dasgupta. Not reviewed directly.
- Hibbard et al. 2025, ROLSES-1. https://arxiv.org/abs/2503.09842
- ITU-R P.2170-0 (09/2025), Methods and models for predicting lunar radio-wave propagation characteristics. Annex C. https://www.itu.int/dms_pubrec/itu-r/rec/p/R-REC-P.2170-0-202509-I!!PDF-E.pdf
- Olhoeft and Strangway 1975. Cited as cited by ITU-R P.2170-0. Not reviewed directly.
- Polidan et al. 2024, FarView. https://arxiv.org/abs/2404.03840
- Rotermund, Suzuki, Bale and Slosar 2026. https://arxiv.org/abs/2602.22194
- Rutledge and Muha. Cited as cited by FARSIDE. Not reviewed directly.
- Smith and Pober 2025, ApJ 984, 116. https://arxiv.org/abs/2504.08965
- Zaslavsky et al. 2011. Cited as cited by Rotermund et al. Not reviewed directly.
- Pathfinder reference, this repository: `docs/pathfinder-reference-v1.md`. Decision record: `docs/decision-log.md`, DEC-005 and DEC-008.
