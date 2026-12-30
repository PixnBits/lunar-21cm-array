# Inter-cluster 21 cm power-spectrum scaling (v1)

This study calculates how the core-only 21 cm power-spectrum noise of one P32 cluster changes when the cluster is copied. It is the calculation left open by the Phase-1 statement that inter-cluster performance was not modeled. It is a standalone study. It does not change any adopted decision. It does not edit the Phase-1 rollup. DEC-005, DEC-008, and DEC-010 stay as adopted. [Issue #4](https://github.com/PixnBits/lunar-21cm-array/issues/4), [Issue #10](https://github.com/PixnBits/lunar-21cm-array/issues/10), and [Issue #13](https://github.com/PixnBits/lunar-21cm-array/issues/13) remain open.

No number below is a measurement of the lunar sky or of hardware. Each quantitative statement is labeled calculated, planning estimate, or published. The rest frequency 1420.405751768 MHz that underlies the observing frequency is measured; the frequency used here is calculated from it. Primary computational sources are `sim/pathfinder_ref.py`, `sim/delivery_relay.py`, `sim/dipole_em_fullwave.py`, and `sim/dipole_regolith.py`. Paper citations for those formulas are the ones already recorded in `docs/pathfinder-reference-v1.md`, `docs/dipole-regolith-v1.md`, `docs/dipole-em-fullwave-v1.md`, and `docs/delivery-relay-v1.md`. This worktree has no `docs/sources.md` file, so this study does not invent a second bibliography.

## Result in brief

One P32 cluster at 1000 h on the DEC-005 placeholder has D2n/D2s = 128953.93981858244 (1.290e5) and D2n = 5.674e4 mK^2 (calculated). The three architectures coincide at N_c = 1. SNR = D2s/D2n = 7.755e-6 (calculated). A 10-cluster incoherent average reduces that ratio only by sqrt(10), to 4.078e4 (calculated). A 100-cluster visibility stack or compact core reduces it by 100, to 1.290e3 (calculated). A 1000-cluster linear copy leaves 1.290e2 (calculated). The incoherent 1000-cluster ratio is 4.078e3 (calculated). None of those copies reaches D2n/D2s = 1.

On the placeholder at 1000 h, D2n/D2s = 1 requires 16629118595 clusters if spectra are averaged incoherently, and 128954 clusters if noise falls as 1/N_c (calculated). D2n/D2s = 0.2, written here as SNR = 5, requires 415727964869 and 644770 clusters on those same two laws (calculated). The low-battery, zero-allowance Starship landing counts at those four thresholds are 125692731, 975, 3142318270, and 4874 (calculated; the table also lists the high-battery landings). These counts apply the DEC-010 delivery model. They are not a proposed flight manifest.

The 1000 h threshold table covers three element baselines and three architectures. 5000 h and 10000 h, both planning estimates, are in the later table. Because D2n_1 scales as 1/t, the continuous cluster threshold scales as 1/t for the two linear architectures and as 1/t^2 for the incoherent average (calculated). The reported integer is the ceiling of that inverse after a boundary check.

| Architecture | Baseline | t (h) | SNR target | N_c | Elements | Core noise | D2n/D2s | SNR | Rel. load | m low (kg) | Land low | m high (kg) | Land high |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| incoherent_ps_average | dec005_placeholder | 1000 | 1 | 16629118595 | 532131795040 | 24 | 1.000000e+00 | 1.000000e+00 | 16629118595 | 1.257e13 | 125692731 | 4.313e13 | 431280917 |
| incoherent_ps_average | dec005_placeholder | 1000 | 5 | 415727964869 | 13303294875808 | 24 | 2.000000e-01 | 5.000000e+00 | 415727964869 | 3.142e14 | 3142318270 | 1.078e15 | 10782022924 |
| incoherent_ps_average | package1_fullwave | 1000 | 1 | 488424568593 | 15629586194976 | 24 | 1.000000e+00 | 1.000000e+00 | 488424568593 | 3.692e14 | 3691802272 | 1.267e15 | 12667430002 |
| incoherent_ps_average | package1_fullwave | 1000 | 5 | 12210614214807 | 390739654873824 | 24 | 2.000000e-01 | 5.000000e+00 | 12210614214807 | 9.230e15 | 92295056795 | 3.167e16 | 316685750047 |
| incoherent_ps_average | dec008_e1 | 1000 | 1 | 3336949876127 | 106782396036064 | 24 | 1.000000e+00 | 1.000000e+00 | 3336949876127 | 2.522e15 | 25222644244 | 8.654e15 | 86544743434 |
| incoherent_ps_average | dec008_e1 | 1000 | 5 | 83423746903157 | 2669559900901024 | 24 | 2.000000e-01 | 5.000000e+00 | 83423746903157 | 6.306e16 | 630566106096 | 2.164e17 | 2163618585841 |
| coherent_visibility_stack | dec005_placeholder | 1000 | 1 | 128954 | 4126528 | 24 | 9.999995e-01 | 1.000000e+00 | 128954 | 97471073.4821 | 975 | 334445864.0084 | 3345 |
| coherent_visibility_stack | dec005_placeholder | 1000 | 5 | 644770 | 20632640 | 24 | 1.999999e-01 | 5.000002e+00 | 644770 | 487355367.4105 | 4874 | 1672229320.0421 | 16723 |
| coherent_visibility_stack | package1_fullwave | 1000 | 1 | 698874 | 22363968 | 24 | 9.999997e-01 | 1.000000e+00 | 698874 | 528250376.1708 | 5283 | 1812549581.7347 | 18126 |
| coherent_visibility_stack | package1_fullwave | 1000 | 5 | 3494369 | 111819808 | 24 | 2.000000e-01 | 5.000000e+00 | 3494369 | 2641251124.9949 | 26413 | 9062745315.1453 | 90628 |
| coherent_visibility_stack | dec008_e1 | 1000 | 1 | 1826733 | 58455456 | 24 | 9.999995e-01 | 1.000001e+00 | 1826733 | 1380753031.8965 | 13808 | 4737683953.1747 | 47377 |
| coherent_visibility_stack | dec008_e1 | 1000 | 5 | 9133661 | 292277152 | 24 | 2.000000e-01 | 5.000000e+00 | 9133661 | 6903762136.0457 | 69038 | 23688409391.7600 | 236885 |
| full_coherent_compact_core | dec005_placeholder | 1000 | 1 | 128954 | 4126528 | 3094896 | 9.999995e-01 | 1.000000e+00 | 1.717e10 | 97471073.4821 | 975 | 334445864.0084 | 3345 |
| full_coherent_compact_core | dec005_placeholder | 1000 | 5 | 644770 | 20632640 | 15474480 | 1.999999e-01 | 5.000002e+00 | 4.291e11 | 487355367.4105 | 4874 | 1672229320.0421 | 16723 |
| full_coherent_compact_core | package1_fullwave | 1000 | 1 | 698874 | 22363968 | 16772976 | 9.999997e-01 | 1.000000e+00 | 5.042e11 | 528250376.1708 | 5283 | 1812549581.7347 | 18126 |
| full_coherent_compact_core | package1_fullwave | 1000 | 5 | 3494369 | 111819808 | 83864856 | 2.000000e-01 | 5.000000e+00 | 1.260e13 | 2641251124.9949 | 26413 | 9062745315.1453 | 90628 |
| full_coherent_compact_core | dec008_e1 | 1000 | 1 | 1826733 | 58455456 | 43841592 | 9.999995e-01 | 1.000001e+00 | 3.445e12 | 1380753031.8965 | 13808 | 4737683953.1747 | 47377 |
| full_coherent_compact_core | dec008_e1 | 1000 | 5 | 9133661 | 292277152 | 219207864 | 2.000000e-01 | 5.000000e+00 | 8.611e13 | 6903762136.0457 | 69038 | 23688409391.7600 | 236885 |

## Scaling equations

D2n_1 is power_spectrum_noise_mk2 at n_core = 24, s = 17 m, B = 10 MHz, k = 0.1 Mpc^-1, and the Dc, dDc, and wavelength from shared_evaluation at z = 51. With Omega = lambda^2 / A_eff, A_core = n_core s^2, and A_coll = n_core A_eff, D2n_1 = (2/pi) k^1.5 sqrt(Dc^2 dDc Omega) (T_sys^2 / (B t)) (A_core A_eff / A_coll^2). That is proportional to T_sys^2 / (n_core A_eff^1.5 t). Incoherent average: D2n = D2n_1 / sqrt(N_c). Visibility stack: D2n = D2n_1 / N_c. Compact core: the same formula at n_core = 24 N_c, which equals D2n_1 / N_c. SNR = D2s / D2n with D2s = 0.44 mK^2. The SNR = 1 threshold is the smallest integer with D2n/D2s <= 1. The SNR = 5 threshold uses D2n/D2s <= 0.2. The continuous inverses are N_c = (D2n_1 / (D2s r))^2 for the incoherent average and N_c = D2n_1 / (D2s r) for the two linear laws, with r = 1 or r = 0.2, before the integer boundary check. All of these evaluations are calculated.

Local baselines are N_c * 32 * 31 / 2 = N_c * 496 (calculated). The visibility stack counts the same local baselines and sets the number of redundant copies to N_c. The compact core uses N(N-1)/2 baselines with N = 32 N_c (calculated). The local correlator rate is N_c * correlator_mbit_s(32). The compact rate is correlator_mbit_s(32 N_c) (calculated). Delivered mass is the margined total from cluster_mass_kg(N_c, battery, allowance, per_cluster). Landings are landing_count of that mass at 100 t (published capacity; count calculated).

The incoherent law treats D2n as a noise amplitude, so independent spectra improve it by sqrt(N_c). The visibility law treats D2n as proportional to visibility variance, so aligned copies improve it by N_c. Those are different operations. They are not two writings of one factor.

## Constants

z = 51, k = 0.1 Mpc^-1, B = 10 MHz, t = 1000 h, s = 17 m, and A_eff = 30 m^2 are the pathfinder evaluation choices (planning estimates; B, t, and A_eff are also published as planning estimates). D2s = 0.44 mK^2 is the pathfinder signal (calculated, published; Mondal and Barkana 2023, as used in `sim/pathfinder_ref.py`). The noise formula is Koopmans et al. 2015 eq. 5.1, as coded there. Sky Tsys is 5000 K (nu/50 MHz)^-2.5 (planning estimate, published; Polidan et al. 2024 eq. 2) evaluated at the calculated frequency. Dc and dDc come from shared_evaluation (calculated).

| Item | Value | Unit | Label |
| --- | --- | --- | --- |
| Redshift | 51 | 1 | planning estimate |
| Observed frequency | 27.315495 | MHz | calculated |
| Wavelength | 10.975179 | m | calculated |
| Sky Tsys | 22665.8661 | K | calculated |
| Comoving distance Dc | 12227.084691 | Mpc | calculated |
| Comoving depth dDc | 403.321652 | Mpc | calculated |
| k | 0.1 | Mpc^-1 | planning estimate |
| Bandwidth | 10 | MHz | planning estimate, published |
| Spacing | 17 | m | planning estimate |
| D2s | 0.44 | mK^2 | calculated, published |
| P32 D2n | 5.674e4 | mK^2 | calculated |
| P32 D2n/D2s | 1.290e5 | 1 | calculated |
| P32 correlator | 7.936000 | Mbit/s | calculated |
| Equatorial night | 354 | h | published |
| Starship capacity | 100 | t | published |

## Element baselines

The placeholder uses A_eff = 30 m^2 and sky Tsys = 22665.866089554682 K (calculated from the sky model). It does not add a receiver temperature. The P32 point-source rms on that input is 11.0397 mJy (calculated).

Package 1 is one cached full-wave drive at the z = 51 frequency, N = 25, eps_r = 3, tan d = 0.005/3, and h = 0.05 m (baseline geometry as in `sim/dipole_em_fullwave.py`). A_eff_sky = 10.730944229524313 m^2 (calculated). T_A = 3708.1854642715493 K and T_rx_ref = 20697.549946310082 K, so T_sys = 24405.73541058163 K (calculated from `_metrics` on that drive). The P32 high-Z point-source rms is 33.2323 mJy (calculated). SkyPoint does not store Tsys; the temperatures are the `_metrics` fields.

DEC-008 E1 is the analytic surface-laid dipole, h = 0 m, high-impedance front end, eps_r = 3, eta_rad = 1. A_match_sky_lower = 5.07381975409725 m^2 (calculated). T_A lower = 3741.915910083012 K and T_rx_ref = 18756.542790612053 K, so T_sys = 22498.458700695064 K (calculated). The high-Z eta = 1 point-source rms is 64.7924 mJy (calculated). E1 is surface-laid. Package 1 is at 0.05 m. This study keeps that height difference and does not retune either model.

At fixed n_core and integration time, D2n scales as T_sys^2 / A_eff^1.5. Those factors are 3.127e6, 1.694e7, and 4.429e7 (calculated). They order the power-spectrum ratios as placeholder, then Package 1, then E1. The point-source rms values 11.0397, 33.2323, and 64.7924 mJy have the same order (calculated). The power-spectrum order is the calculated order. It was not adjusted to match the point-source order.

| Element baseline | Key | A_eff (m^2) | T_sys (K) | T_A + T_rx (K) | P32 dS (mJy) | T_sys^2/A_eff^1.5 | h (m) | Placement |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DEC-005 placeholder | dec005_placeholder | 30.000000 | 22665.8661 | sky Tsys only | 11.0397 | 3.127e6 | na | area placeholder |
| Package 1 full-wave | package1_fullwave | 10.730944 | 24405.7354 | 3708.1855 + 20697.5499 | 33.2323 | 1.694e7 | 0.05 | elevated above a flat interface |
| DEC-008 analytic E1 | dec008_e1 | 5.073820 | 22498.4587 | 3741.9159 + 18756.5428 | 64.7924 | 4.429e7 | 0.00 | surface-laid |

## Architectures

Incoherent spectral average. Each P32 correlates its own 32 elements. N_c clusters form N_c power spectra, and those spectra are averaged. D2n falls as 1/sqrt(N_c) (calculated law). The correlator load is N_c separate P32 correlators (calculated).

Coherent visibility stack. Correlation remains local. Identical redundant baselines from the N_c clusters are averaged before the power spectrum is formed. Visibility variance falls as 1/N_c, and D2n falls as 1/N_c (calculated law). The assumption is that the clusters are identical, the redundant baselines are perfectly aligned, and inter-cluster calibration loss is zero (planning assumptions of this study).

Full coherent compact core. All 32 N_c elements are correlated as one array. The clusters are tiled into one filled core at 17 m with the same 24/32 core fraction, so the noise core is 24 N_c (planning assumption of the layout). D2n then follows the pathfinder formula and falls as 1/N_c (calculated). Halo elements enter the baseline count and the correlator. They stay out of D2n, as in `sim/pathfinder_ref.py`. Separated clusters would add long baselines at other k and would not necessarily increase redundancy at k = 0.1 Mpc^-1. This study does not model that separated layout.

At N_c = 1 the three laws return the same D2n (calculated). For N_c > 1 the incoherent ratio is larger. The visibility stack and the compact core match in D2n/D2s and differ in baseline count and correlator rate (calculated).

## Integration time

1000 h is the pathfinder baseline (planning estimate, published). 5000 h and 10000 h are planning estimates of this study. Dividing by the published 354 h equatorial night gives 2.824858757, 14.124293785, and 28.248587571 (calculated). Half-up to six decimals these are 2.824859, 14.124294, and 28.248588, about 2.8, 14.1, and 28.2 lunar nights.

| T_int (h) | Nights, 9 decimals | Nights, 6 decimals | About | Label |
| --- | --- | --- | --- | --- |
| 1000 | 2.824858757 | 2.824859 | 2.8 | pathfinder baseline; planning estimate, published |
| 5000 | 14.124293785 | 14.124294 | 14.1 | planning estimate |
| 10000 | 28.248587571 | 28.248588 | 28.2 | planning estimate |

## Comparison at 1, 10, 100, and 1000 clusters

The grid is calculated. Four-significant-figure ratios match the pathfinder display convention. The CSV holds the full float repr. Core noise is 24 on the first two architectures and 24 N_c on the compact core. Mass and landings depend only on N_c.

| Architecture | Baseline | t (h) | N_c | Elements | Core noise | Local bl | Copies | Full bl | D2n | D2n/D2s | SNR | Corr. (Mbit/s) | Rel. load | m low (kg) | m high (kg) | Land low | Land high |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| incoherent_ps_average | dec005_placeholder | 1000 | 1 | 32 | 24 | 496 | na | na | 5.674e4 | 1.290e5 | 7.755e-6 | 7.936000 | 1 | 755.8592 | 2593.5284 | 1 | 1 |
| incoherent_ps_average | dec005_placeholder | 1000 | 10 | 320 | 24 | 4960 | na | na | 1.794e4 | 4.078e4 | 2.452e-5 | 79.360000 | 10 | 7558.5925 | 25935.2842 | 1 | 1 |
| incoherent_ps_average | dec005_placeholder | 1000 | 100 | 3200 | 24 | 49600 | na | na | 5.674e3 | 1.290e4 | 7.755e-5 | 793.600000 | 100 | 75585.9248 | 259352.8421 | 1 | 3 |
| incoherent_ps_average | dec005_placeholder | 1000 | 1000 | 32000 | 24 | 496000 | na | na | 1.794e3 | 4.078e3 | 2.452e-4 | 7936.000000 | 1000 | 755859.2481 | 2593528.4211 | 8 | 26 |
| incoherent_ps_average | dec005_placeholder | 5000 | 1 | 32 | 24 | 496 | na | na | 1.135e4 | 2.579e4 | 3.877e-5 | 7.936000 | 1 | 755.8592 | 2593.5284 | 1 | 1 |
| incoherent_ps_average | dec005_placeholder | 5000 | 10 | 320 | 24 | 4960 | na | na | 3.589e3 | 8.156e3 | 1.226e-4 | 79.360000 | 10 | 7558.5925 | 25935.2842 | 1 | 1 |
| incoherent_ps_average | dec005_placeholder | 5000 | 100 | 3200 | 24 | 49600 | na | na | 1.135e3 | 2.579e3 | 3.877e-4 | 793.600000 | 100 | 75585.9248 | 259352.8421 | 1 | 3 |
| incoherent_ps_average | dec005_placeholder | 5000 | 1000 | 32000 | 24 | 496000 | na | na | 3.589e2 | 8.156e2 | 1.226e-3 | 7936.000000 | 1000 | 755859.2481 | 2593528.4211 | 8 | 26 |
| incoherent_ps_average | dec005_placeholder | 10000 | 1 | 32 | 24 | 496 | na | na | 5.674e3 | 1.290e4 | 7.755e-5 | 7.936000 | 1 | 755.8592 | 2593.5284 | 1 | 1 |
| incoherent_ps_average | dec005_placeholder | 10000 | 10 | 320 | 24 | 4960 | na | na | 1.794e3 | 4.078e3 | 2.452e-4 | 79.360000 | 10 | 7558.5925 | 25935.2842 | 1 | 1 |
| incoherent_ps_average | dec005_placeholder | 10000 | 100 | 3200 | 24 | 49600 | na | na | 5.674e2 | 1.290e3 | 7.755e-4 | 793.600000 | 100 | 75585.9248 | 259352.8421 | 1 | 3 |
| incoherent_ps_average | dec005_placeholder | 10000 | 1000 | 32000 | 24 | 496000 | na | na | 1.794e2 | 4.078e2 | 2.452e-3 | 7936.000000 | 1000 | 755859.2481 | 2593528.4211 | 8 | 26 |
| incoherent_ps_average | package1_fullwave | 1000 | 1 | 32 | 24 | 496 | na | na | 3.075e5 | 6.989e5 | 1.431e-6 | 7.936000 | 1 | 755.8592 | 2593.5284 | 1 | 1 |
| incoherent_ps_average | package1_fullwave | 1000 | 10 | 320 | 24 | 4960 | na | na | 9.724e4 | 2.210e5 | 4.525e-6 | 79.360000 | 10 | 7558.5925 | 25935.2842 | 1 | 1 |
| incoherent_ps_average | package1_fullwave | 1000 | 100 | 3200 | 24 | 49600 | na | na | 3.075e4 | 6.989e4 | 1.431e-5 | 793.600000 | 100 | 75585.9248 | 259352.8421 | 1 | 3 |
| incoherent_ps_average | package1_fullwave | 1000 | 1000 | 32000 | 24 | 496000 | na | na | 9.724e3 | 2.210e4 | 4.525e-5 | 7936.000000 | 1000 | 755859.2481 | 2593528.4211 | 8 | 26 |
| incoherent_ps_average | package1_fullwave | 5000 | 1 | 32 | 24 | 496 | na | na | 6.150e4 | 1.398e5 | 7.154e-6 | 7.936000 | 1 | 755.8592 | 2593.5284 | 1 | 1 |
| incoherent_ps_average | package1_fullwave | 5000 | 10 | 320 | 24 | 4960 | na | na | 1.945e4 | 4.420e4 | 2.262e-5 | 79.360000 | 10 | 7558.5925 | 25935.2842 | 1 | 1 |
| incoherent_ps_average | package1_fullwave | 5000 | 100 | 3200 | 24 | 49600 | na | na | 6.150e3 | 1.398e4 | 7.154e-5 | 793.600000 | 100 | 75585.9248 | 259352.8421 | 1 | 3 |
| incoherent_ps_average | package1_fullwave | 5000 | 1000 | 32000 | 24 | 496000 | na | na | 1.945e3 | 4.420e3 | 2.262e-4 | 7936.000000 | 1000 | 755859.2481 | 2593528.4211 | 8 | 26 |
| incoherent_ps_average | package1_fullwave | 10000 | 1 | 32 | 24 | 496 | na | na | 3.075e4 | 6.989e4 | 1.431e-5 | 7.936000 | 1 | 755.8592 | 2593.5284 | 1 | 1 |
| incoherent_ps_average | package1_fullwave | 10000 | 10 | 320 | 24 | 4960 | na | na | 9.724e3 | 2.210e4 | 4.525e-5 | 79.360000 | 10 | 7558.5925 | 25935.2842 | 1 | 1 |
| incoherent_ps_average | package1_fullwave | 10000 | 100 | 3200 | 24 | 49600 | na | na | 3.075e3 | 6.989e3 | 1.431e-4 | 793.600000 | 100 | 75585.9248 | 259352.8421 | 1 | 3 |
| incoherent_ps_average | package1_fullwave | 10000 | 1000 | 32000 | 24 | 496000 | na | na | 9.724e2 | 2.210e3 | 4.525e-4 | 7936.000000 | 1000 | 755859.2481 | 2593528.4211 | 8 | 26 |
| incoherent_ps_average | dec008_e1 | 1000 | 1 | 32 | 24 | 496 | na | na | 8.038e5 | 1.827e6 | 5.474e-7 | 7.936000 | 1 | 755.8592 | 2593.5284 | 1 | 1 |
| incoherent_ps_average | dec008_e1 | 1000 | 10 | 320 | 24 | 4960 | na | na | 2.542e5 | 5.777e5 | 1.731e-6 | 79.360000 | 10 | 7558.5925 | 25935.2842 | 1 | 1 |
| incoherent_ps_average | dec008_e1 | 1000 | 100 | 3200 | 24 | 49600 | na | na | 8.038e4 | 1.827e5 | 5.474e-6 | 793.600000 | 100 | 75585.9248 | 259352.8421 | 1 | 3 |
| incoherent_ps_average | dec008_e1 | 1000 | 1000 | 32000 | 24 | 496000 | na | na | 2.542e4 | 5.777e4 | 1.731e-5 | 7936.000000 | 1000 | 755859.2481 | 2593528.4211 | 8 | 26 |
| incoherent_ps_average | dec008_e1 | 5000 | 1 | 32 | 24 | 496 | na | na | 1.608e5 | 3.653e5 | 2.737e-6 | 7.936000 | 1 | 755.8592 | 2593.5284 | 1 | 1 |
| incoherent_ps_average | dec008_e1 | 5000 | 10 | 320 | 24 | 4960 | na | na | 5.083e4 | 1.155e5 | 8.656e-6 | 79.360000 | 10 | 7558.5925 | 25935.2842 | 1 | 1 |
| incoherent_ps_average | dec008_e1 | 5000 | 100 | 3200 | 24 | 49600 | na | na | 1.608e4 | 3.653e4 | 2.737e-5 | 793.600000 | 100 | 75585.9248 | 259352.8421 | 1 | 3 |
| incoherent_ps_average | dec008_e1 | 5000 | 1000 | 32000 | 24 | 496000 | na | na | 5.083e3 | 1.155e4 | 8.656e-5 | 7936.000000 | 1000 | 755859.2481 | 2593528.4211 | 8 | 26 |
| incoherent_ps_average | dec008_e1 | 10000 | 1 | 32 | 24 | 496 | na | na | 8.038e4 | 1.827e5 | 5.474e-6 | 7.936000 | 1 | 755.8592 | 2593.5284 | 1 | 1 |
| incoherent_ps_average | dec008_e1 | 10000 | 10 | 320 | 24 | 4960 | na | na | 2.542e4 | 5.777e4 | 1.731e-5 | 79.360000 | 10 | 7558.5925 | 25935.2842 | 1 | 1 |
| incoherent_ps_average | dec008_e1 | 10000 | 100 | 3200 | 24 | 49600 | na | na | 8.038e3 | 1.827e4 | 5.474e-5 | 793.600000 | 100 | 75585.9248 | 259352.8421 | 1 | 3 |
| incoherent_ps_average | dec008_e1 | 10000 | 1000 | 32000 | 24 | 496000 | na | na | 2.542e3 | 5.777e3 | 1.731e-4 | 7936.000000 | 1000 | 755859.2481 | 2593528.4211 | 8 | 26 |
| coherent_visibility_stack | dec005_placeholder | 1000 | 1 | 32 | 24 | 496 | 1 | na | 5.674e4 | 1.290e5 | 7.755e-6 | 7.936000 | 1 | 755.8592 | 2593.5284 | 1 | 1 |
| coherent_visibility_stack | dec005_placeholder | 1000 | 10 | 320 | 24 | 4960 | 10 | na | 5.674e3 | 1.290e4 | 7.755e-5 | 79.360000 | 10 | 7558.5925 | 25935.2842 | 1 | 1 |
| coherent_visibility_stack | dec005_placeholder | 1000 | 100 | 3200 | 24 | 49600 | 100 | na | 5.674e2 | 1.290e3 | 7.755e-4 | 793.600000 | 100 | 75585.9248 | 259352.8421 | 1 | 3 |
| coherent_visibility_stack | dec005_placeholder | 1000 | 1000 | 32000 | 24 | 496000 | 1000 | na | 5.674e1 | 1.290e2 | 7.755e-3 | 7936.000000 | 1000 | 755859.2481 | 2593528.4211 | 8 | 26 |
| coherent_visibility_stack | dec005_placeholder | 5000 | 1 | 32 | 24 | 496 | 1 | na | 1.135e4 | 2.579e4 | 3.877e-5 | 7.936000 | 1 | 755.8592 | 2593.5284 | 1 | 1 |
| coherent_visibility_stack | dec005_placeholder | 5000 | 10 | 320 | 24 | 4960 | 10 | na | 1.135e3 | 2.579e3 | 3.877e-4 | 79.360000 | 10 | 7558.5925 | 25935.2842 | 1 | 1 |
| coherent_visibility_stack | dec005_placeholder | 5000 | 100 | 3200 | 24 | 49600 | 100 | na | 1.135e2 | 2.579e2 | 3.877e-3 | 793.600000 | 100 | 75585.9248 | 259352.8421 | 1 | 3 |
| coherent_visibility_stack | dec005_placeholder | 5000 | 1000 | 32000 | 24 | 496000 | 1000 | na | 1.135e1 | 2.579e1 | 3.877e-2 | 7936.000000 | 1000 | 755859.2481 | 2593528.4211 | 8 | 26 |
| coherent_visibility_stack | dec005_placeholder | 10000 | 1 | 32 | 24 | 496 | 1 | na | 5.674e3 | 1.290e4 | 7.755e-5 | 7.936000 | 1 | 755.8592 | 2593.5284 | 1 | 1 |
| coherent_visibility_stack | dec005_placeholder | 10000 | 10 | 320 | 24 | 4960 | 10 | na | 5.674e2 | 1.290e3 | 7.755e-4 | 79.360000 | 10 | 7558.5925 | 25935.2842 | 1 | 1 |
| coherent_visibility_stack | dec005_placeholder | 10000 | 100 | 3200 | 24 | 49600 | 100 | na | 5.674e1 | 1.290e2 | 7.755e-3 | 793.600000 | 100 | 75585.9248 | 259352.8421 | 1 | 3 |
| coherent_visibility_stack | dec005_placeholder | 10000 | 1000 | 32000 | 24 | 496000 | 1000 | na | 5.674e0 | 1.290e1 | 7.755e-2 | 7936.000000 | 1000 | 755859.2481 | 2593528.4211 | 8 | 26 |
| coherent_visibility_stack | package1_fullwave | 1000 | 1 | 32 | 24 | 496 | 1 | na | 3.075e5 | 6.989e5 | 1.431e-6 | 7.936000 | 1 | 755.8592 | 2593.5284 | 1 | 1 |
| coherent_visibility_stack | package1_fullwave | 1000 | 10 | 320 | 24 | 4960 | 10 | na | 3.075e4 | 6.989e4 | 1.431e-5 | 79.360000 | 10 | 7558.5925 | 25935.2842 | 1 | 1 |
| coherent_visibility_stack | package1_fullwave | 1000 | 100 | 3200 | 24 | 49600 | 100 | na | 3.075e3 | 6.989e3 | 1.431e-4 | 793.600000 | 100 | 75585.9248 | 259352.8421 | 1 | 3 |
| coherent_visibility_stack | package1_fullwave | 1000 | 1000 | 32000 | 24 | 496000 | 1000 | na | 3.075e2 | 6.989e2 | 1.431e-3 | 7936.000000 | 1000 | 755859.2481 | 2593528.4211 | 8 | 26 |
| coherent_visibility_stack | package1_fullwave | 5000 | 1 | 32 | 24 | 496 | 1 | na | 6.150e4 | 1.398e5 | 7.154e-6 | 7.936000 | 1 | 755.8592 | 2593.5284 | 1 | 1 |
| coherent_visibility_stack | package1_fullwave | 5000 | 10 | 320 | 24 | 4960 | 10 | na | 6.150e3 | 1.398e4 | 7.154e-5 | 79.360000 | 10 | 7558.5925 | 25935.2842 | 1 | 1 |
| coherent_visibility_stack | package1_fullwave | 5000 | 100 | 3200 | 24 | 49600 | 100 | na | 6.150e2 | 1.398e3 | 7.154e-4 | 793.600000 | 100 | 75585.9248 | 259352.8421 | 1 | 3 |
| coherent_visibility_stack | package1_fullwave | 5000 | 1000 | 32000 | 24 | 496000 | 1000 | na | 6.150e1 | 1.398e2 | 7.154e-3 | 7936.000000 | 1000 | 755859.2481 | 2593528.4211 | 8 | 26 |
| coherent_visibility_stack | package1_fullwave | 10000 | 1 | 32 | 24 | 496 | 1 | na | 3.075e4 | 6.989e4 | 1.431e-5 | 7.936000 | 1 | 755.8592 | 2593.5284 | 1 | 1 |
| coherent_visibility_stack | package1_fullwave | 10000 | 10 | 320 | 24 | 4960 | 10 | na | 3.075e3 | 6.989e3 | 1.431e-4 | 79.360000 | 10 | 7558.5925 | 25935.2842 | 1 | 1 |
| coherent_visibility_stack | package1_fullwave | 10000 | 100 | 3200 | 24 | 49600 | 100 | na | 3.075e2 | 6.989e2 | 1.431e-3 | 793.600000 | 100 | 75585.9248 | 259352.8421 | 1 | 3 |
| coherent_visibility_stack | package1_fullwave | 10000 | 1000 | 32000 | 24 | 496000 | 1000 | na | 3.075e1 | 6.989e1 | 1.431e-2 | 7936.000000 | 1000 | 755859.2481 | 2593528.4211 | 8 | 26 |
| coherent_visibility_stack | dec008_e1 | 1000 | 1 | 32 | 24 | 496 | 1 | na | 8.038e5 | 1.827e6 | 5.474e-7 | 7.936000 | 1 | 755.8592 | 2593.5284 | 1 | 1 |
| coherent_visibility_stack | dec008_e1 | 1000 | 10 | 320 | 24 | 4960 | 10 | na | 8.038e4 | 1.827e5 | 5.474e-6 | 79.360000 | 10 | 7558.5925 | 25935.2842 | 1 | 1 |
| coherent_visibility_stack | dec008_e1 | 1000 | 100 | 3200 | 24 | 49600 | 100 | na | 8.038e3 | 1.827e4 | 5.474e-5 | 793.600000 | 100 | 75585.9248 | 259352.8421 | 1 | 3 |
| coherent_visibility_stack | dec008_e1 | 1000 | 1000 | 32000 | 24 | 496000 | 1000 | na | 8.038e2 | 1.827e3 | 5.474e-4 | 7936.000000 | 1000 | 755859.2481 | 2593528.4211 | 8 | 26 |
| coherent_visibility_stack | dec008_e1 | 5000 | 1 | 32 | 24 | 496 | 1 | na | 1.608e5 | 3.653e5 | 2.737e-6 | 7.936000 | 1 | 755.8592 | 2593.5284 | 1 | 1 |
| coherent_visibility_stack | dec008_e1 | 5000 | 10 | 320 | 24 | 4960 | 10 | na | 1.608e4 | 3.653e4 | 2.737e-5 | 79.360000 | 10 | 7558.5925 | 25935.2842 | 1 | 1 |
| coherent_visibility_stack | dec008_e1 | 5000 | 100 | 3200 | 24 | 49600 | 100 | na | 1.608e3 | 3.653e3 | 2.737e-4 | 793.600000 | 100 | 75585.9248 | 259352.8421 | 1 | 3 |
| coherent_visibility_stack | dec008_e1 | 5000 | 1000 | 32000 | 24 | 496000 | 1000 | na | 1.608e2 | 3.653e2 | 2.737e-3 | 7936.000000 | 1000 | 755859.2481 | 2593528.4211 | 8 | 26 |
| coherent_visibility_stack | dec008_e1 | 10000 | 1 | 32 | 24 | 496 | 1 | na | 8.038e4 | 1.827e5 | 5.474e-6 | 7.936000 | 1 | 755.8592 | 2593.5284 | 1 | 1 |
| coherent_visibility_stack | dec008_e1 | 10000 | 10 | 320 | 24 | 4960 | 10 | na | 8.038e3 | 1.827e4 | 5.474e-5 | 79.360000 | 10 | 7558.5925 | 25935.2842 | 1 | 1 |
| coherent_visibility_stack | dec008_e1 | 10000 | 100 | 3200 | 24 | 49600 | 100 | na | 8.038e2 | 1.827e3 | 5.474e-4 | 793.600000 | 100 | 75585.9248 | 259352.8421 | 1 | 3 |
| coherent_visibility_stack | dec008_e1 | 10000 | 1000 | 32000 | 24 | 496000 | 1000 | na | 8.038e1 | 1.827e2 | 5.474e-3 | 7936.000000 | 1000 | 755859.2481 | 2593528.4211 | 8 | 26 |
| full_coherent_compact_core | dec005_placeholder | 1000 | 1 | 32 | 24 | na | na | 496 | 5.674e4 | 1.290e5 | 7.755e-6 | 7.936000 | 1 | 755.8592 | 2593.5284 | 1 | 1 |
| full_coherent_compact_core | dec005_placeholder | 1000 | 10 | 320 | 240 | na | na | 51040 | 5.674e3 | 1.290e4 | 7.755e-5 | 816.640000 | 102.903226 | 7558.5925 | 25935.2842 | 1 | 1 |
| full_coherent_compact_core | dec005_placeholder | 1000 | 100 | 3200 | 2400 | na | na | 5118400 | 5.674e2 | 1.290e3 | 7.755e-4 | 81894.400000 | 10319.354839 | 75585.9248 | 259352.8421 | 1 | 3 |
| full_coherent_compact_core | dec005_placeholder | 1000 | 1000 | 32000 | 24000 | na | na | 511984000 | 5.674e1 | 1.290e2 | 7.755e-3 | 8.192e6 | 1.032e6 | 755859.2481 | 2593528.4211 | 8 | 26 |
| full_coherent_compact_core | dec005_placeholder | 5000 | 1 | 32 | 24 | na | na | 496 | 1.135e4 | 2.579e4 | 3.877e-5 | 7.936000 | 1 | 755.8592 | 2593.5284 | 1 | 1 |
| full_coherent_compact_core | dec005_placeholder | 5000 | 10 | 320 | 240 | na | na | 51040 | 1.135e3 | 2.579e3 | 3.877e-4 | 816.640000 | 102.903226 | 7558.5925 | 25935.2842 | 1 | 1 |
| full_coherent_compact_core | dec005_placeholder | 5000 | 100 | 3200 | 2400 | na | na | 5118400 | 1.135e2 | 2.579e2 | 3.877e-3 | 81894.400000 | 10319.354839 | 75585.9248 | 259352.8421 | 1 | 3 |
| full_coherent_compact_core | dec005_placeholder | 5000 | 1000 | 32000 | 24000 | na | na | 511984000 | 1.135e1 | 2.579e1 | 3.877e-2 | 8.192e6 | 1.032e6 | 755859.2481 | 2593528.4211 | 8 | 26 |
| full_coherent_compact_core | dec005_placeholder | 10000 | 1 | 32 | 24 | na | na | 496 | 5.674e3 | 1.290e4 | 7.755e-5 | 7.936000 | 1 | 755.8592 | 2593.5284 | 1 | 1 |
| full_coherent_compact_core | dec005_placeholder | 10000 | 10 | 320 | 240 | na | na | 51040 | 5.674e2 | 1.290e3 | 7.755e-4 | 816.640000 | 102.903226 | 7558.5925 | 25935.2842 | 1 | 1 |
| full_coherent_compact_core | dec005_placeholder | 10000 | 100 | 3200 | 2400 | na | na | 5118400 | 5.674e1 | 1.290e2 | 7.755e-3 | 81894.400000 | 10319.354839 | 75585.9248 | 259352.8421 | 1 | 3 |
| full_coherent_compact_core | dec005_placeholder | 10000 | 1000 | 32000 | 24000 | na | na | 511984000 | 5.674e0 | 1.290e1 | 7.755e-2 | 8.192e6 | 1.032e6 | 755859.2481 | 2593528.4211 | 8 | 26 |
| full_coherent_compact_core | package1_fullwave | 1000 | 1 | 32 | 24 | na | na | 496 | 3.075e5 | 6.989e5 | 1.431e-6 | 7.936000 | 1 | 755.8592 | 2593.5284 | 1 | 1 |
| full_coherent_compact_core | package1_fullwave | 1000 | 10 | 320 | 240 | na | na | 51040 | 3.075e4 | 6.989e4 | 1.431e-5 | 816.640000 | 102.903226 | 7558.5925 | 25935.2842 | 1 | 1 |
| full_coherent_compact_core | package1_fullwave | 1000 | 100 | 3200 | 2400 | na | na | 5118400 | 3.075e3 | 6.989e3 | 1.431e-4 | 81894.400000 | 10319.354839 | 75585.9248 | 259352.8421 | 1 | 3 |
| full_coherent_compact_core | package1_fullwave | 1000 | 1000 | 32000 | 24000 | na | na | 511984000 | 3.075e2 | 6.989e2 | 1.431e-3 | 8.192e6 | 1.032e6 | 755859.2481 | 2593528.4211 | 8 | 26 |
| full_coherent_compact_core | package1_fullwave | 5000 | 1 | 32 | 24 | na | na | 496 | 6.150e4 | 1.398e5 | 7.154e-6 | 7.936000 | 1 | 755.8592 | 2593.5284 | 1 | 1 |
| full_coherent_compact_core | package1_fullwave | 5000 | 10 | 320 | 240 | na | na | 51040 | 6.150e3 | 1.398e4 | 7.154e-5 | 816.640000 | 102.903226 | 7558.5925 | 25935.2842 | 1 | 1 |
| full_coherent_compact_core | package1_fullwave | 5000 | 100 | 3200 | 2400 | na | na | 5118400 | 6.150e2 | 1.398e3 | 7.154e-4 | 81894.400000 | 10319.354839 | 75585.9248 | 259352.8421 | 1 | 3 |
| full_coherent_compact_core | package1_fullwave | 5000 | 1000 | 32000 | 24000 | na | na | 511984000 | 6.150e1 | 1.398e2 | 7.154e-3 | 8.192e6 | 1.032e6 | 755859.2481 | 2593528.4211 | 8 | 26 |
| full_coherent_compact_core | package1_fullwave | 10000 | 1 | 32 | 24 | na | na | 496 | 3.075e4 | 6.989e4 | 1.431e-5 | 7.936000 | 1 | 755.8592 | 2593.5284 | 1 | 1 |
| full_coherent_compact_core | package1_fullwave | 10000 | 10 | 320 | 240 | na | na | 51040 | 3.075e3 | 6.989e3 | 1.431e-4 | 816.640000 | 102.903226 | 7558.5925 | 25935.2842 | 1 | 1 |
| full_coherent_compact_core | package1_fullwave | 10000 | 100 | 3200 | 2400 | na | na | 5118400 | 3.075e2 | 6.989e2 | 1.431e-3 | 81894.400000 | 10319.354839 | 75585.9248 | 259352.8421 | 1 | 3 |
| full_coherent_compact_core | package1_fullwave | 10000 | 1000 | 32000 | 24000 | na | na | 511984000 | 3.075e1 | 6.989e1 | 1.431e-2 | 8.192e6 | 1.032e6 | 755859.2481 | 2593528.4211 | 8 | 26 |
| full_coherent_compact_core | dec008_e1 | 1000 | 1 | 32 | 24 | na | na | 496 | 8.038e5 | 1.827e6 | 5.474e-7 | 7.936000 | 1 | 755.8592 | 2593.5284 | 1 | 1 |
| full_coherent_compact_core | dec008_e1 | 1000 | 10 | 320 | 240 | na | na | 51040 | 8.038e4 | 1.827e5 | 5.474e-6 | 816.640000 | 102.903226 | 7558.5925 | 25935.2842 | 1 | 1 |
| full_coherent_compact_core | dec008_e1 | 1000 | 100 | 3200 | 2400 | na | na | 5118400 | 8.038e3 | 1.827e4 | 5.474e-5 | 81894.400000 | 10319.354839 | 75585.9248 | 259352.8421 | 1 | 3 |
| full_coherent_compact_core | dec008_e1 | 1000 | 1000 | 32000 | 24000 | na | na | 511984000 | 8.038e2 | 1.827e3 | 5.474e-4 | 8.192e6 | 1.032e6 | 755859.2481 | 2593528.4211 | 8 | 26 |
| full_coherent_compact_core | dec008_e1 | 5000 | 1 | 32 | 24 | na | na | 496 | 1.608e5 | 3.653e5 | 2.737e-6 | 7.936000 | 1 | 755.8592 | 2593.5284 | 1 | 1 |
| full_coherent_compact_core | dec008_e1 | 5000 | 10 | 320 | 240 | na | na | 51040 | 1.608e4 | 3.653e4 | 2.737e-5 | 816.640000 | 102.903226 | 7558.5925 | 25935.2842 | 1 | 1 |
| full_coherent_compact_core | dec008_e1 | 5000 | 100 | 3200 | 2400 | na | na | 5118400 | 1.608e3 | 3.653e3 | 2.737e-4 | 81894.400000 | 10319.354839 | 75585.9248 | 259352.8421 | 1 | 3 |
| full_coherent_compact_core | dec008_e1 | 5000 | 1000 | 32000 | 24000 | na | na | 511984000 | 1.608e2 | 3.653e2 | 2.737e-3 | 8.192e6 | 1.032e6 | 755859.2481 | 2593528.4211 | 8 | 26 |
| full_coherent_compact_core | dec008_e1 | 10000 | 1 | 32 | 24 | na | na | 496 | 8.038e4 | 1.827e5 | 5.474e-6 | 7.936000 | 1 | 755.8592 | 2593.5284 | 1 | 1 |
| full_coherent_compact_core | dec008_e1 | 10000 | 10 | 320 | 240 | na | na | 51040 | 8.038e3 | 1.827e4 | 5.474e-5 | 816.640000 | 102.903226 | 7558.5925 | 25935.2842 | 1 | 1 |
| full_coherent_compact_core | dec008_e1 | 10000 | 100 | 3200 | 2400 | na | na | 5118400 | 8.038e2 | 1.827e3 | 5.474e-4 | 81894.400000 | 10319.354839 | 75585.9248 | 259352.8421 | 1 | 3 |
| full_coherent_compact_core | dec008_e1 | 10000 | 1000 | 32000 | 24000 | na | na | 511984000 | 8.038e1 | 1.827e2 | 5.474e-3 | 8.192e6 | 1.032e6 | 755859.2481 | 2593528.4211 | 8 | 26 |

## SNR = 1 and SNR = 5

Each row is the smallest integer N_c that meets the limit for that architecture, element baseline, and integration time (calculated). The 1000 h block is repeated above. This table adds 5000 h and 10000 h. A ratio printed just below 1.000000e+00 or 2.000000e-01 is the passing side of the limit; the previous integer is on the failing side.

| Architecture | Baseline | t (h) | SNR target | N_c | Elements | Core noise | D2n/D2s | SNR | Rel. load | m low (kg) | Land low | m high (kg) | Land high |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| incoherent_ps_average | dec005_placeholder | 5000 | 1 | 665164744 | 21285271808 | 24 | 1.000000e+00 | 1.000000e+00 | 665164744 | 5.028e11 | 5027710 | 1.725e12 | 17251237 |
| incoherent_ps_average | dec005_placeholder | 5000 | 5 | 16629118595 | 532131795040 | 24 | 2.000000e-01 | 5.000000e+00 | 16629118595 | 1.257e13 | 125692731 | 4.313e13 | 431280917 |
| incoherent_ps_average | dec005_placeholder | 10000 | 1 | 166291186 | 5321317952 | 24 | 1.000000e+00 | 1.000000e+00 | 166291186 | 1.257e11 | 1256928 | 4.313e11 | 4312810 |
| incoherent_ps_average | dec005_placeholder | 10000 | 5 | 4157279649 | 133032948768 | 24 | 2.000000e-01 | 5.000000e+00 | 4157279649 | 3.142e12 | 31423183 | 1.078e13 | 107820230 |
| incoherent_ps_average | package1_fullwave | 5000 | 1 | 19536982744 | 625183447808 | 24 | 1.000000e+00 | 1.000000e+00 | 19536982744 | 1.477e13 | 147672091 | 5.067e13 | 506697201 |
| incoherent_ps_average | package1_fullwave | 5000 | 5 | 488424568593 | 15629586194976 | 24 | 2.000000e-01 | 5.000000e+00 | 488424568593 | 3.692e14 | 3691802272 | 1.267e15 | 12667430002 |
| incoherent_ps_average | package1_fullwave | 10000 | 1 | 4884245686 | 156295861952 | 24 | 1.000000e+00 | 1.000000e+00 | 4884245686 | 3.692e12 | 36918023 | 1.267e13 | 126674301 |
| incoherent_ps_average | package1_fullwave | 10000 | 5 | 122106142149 | 3907396548768 | 24 | 2.000000e-01 | 5.000000e+00 | 122106142149 | 9.230e13 | 922950568 | 3.167e14 | 3166857501 |
| incoherent_ps_average | dec008_e1 | 5000 | 1 | 133477995046 | 4271295841472 | 24 | 1.000000e+00 | 1.000000e+00 | 133477995046 | 1.009e14 | 1008905770 | 3.462e14 | 3461789738 |
| incoherent_ps_average | dec008_e1 | 5000 | 5 | 3336949876127 | 106782396036064 | 24 | 2.000000e-01 | 5.000000e+00 | 3336949876127 | 2.522e15 | 25222644244 | 8.654e15 | 86544743434 |
| incoherent_ps_average | dec008_e1 | 10000 | 1 | 33369498762 | 1067823960384 | 24 | 1.000000e+00 | 1.000000e+00 | 33369498762 | 2.522e13 | 252226443 | 8.654e13 | 865447435 |
| incoherent_ps_average | dec008_e1 | 10000 | 5 | 834237469032 | 26695599009024 | 24 | 2.000000e-01 | 5.000000e+00 | 834237469032 | 6.306e14 | 6305661061 | 2.164e15 | 21636185859 |
| coherent_visibility_stack | dec005_placeholder | 5000 | 1 | 25791 | 825312 | 24 | 9.999918e-01 | 1.000008e+00 | 25791 | 19494365.8683 | 195 | 66889691.5074 | 669 |
| coherent_visibility_stack | dec005_placeholder | 5000 | 5 | 128954 | 4126528 | 24 | 1.999999e-01 | 5.000002e+00 | 128954 | 97471073.4821 | 975 | 334445864.0084 | 3345 |
| coherent_visibility_stack | dec005_placeholder | 10000 | 1 | 12896 | 412672 | 24 | 9.999530e-01 | 1.000047e+00 | 12896 | 9747560.8638 | 98 | 33446142.5179 | 335 |
| coherent_visibility_stack | dec005_placeholder | 10000 | 5 | 64477 | 2063264 | 24 | 1.999999e-01 | 5.000002e+00 | 64477 | 48735536.7411 | 488 | 167222932.0042 | 1673 |
| coherent_visibility_stack | package1_fullwave | 5000 | 1 | 139775 | 4472800 | 24 | 9.999983e-01 | 1.000002e+00 | 139775 | 105650226.4060 | 1057 | 362510435.0526 | 3626 |
| coherent_visibility_stack | package1_fullwave | 5000 | 5 | 698874 | 22363968 | 24 | 1.999999e-01 | 5.000002e+00 | 698874 | 528250376.1708 | 5283 | 1812549581.7347 | 18126 |
| coherent_visibility_stack | package1_fullwave | 10000 | 1 | 69888 | 2236416 | 24 | 9.999911e-01 | 1.000009e+00 | 69888 | 52825491.1326 | 529 | 181256514.2905 | 1813 |
| coherent_visibility_stack | package1_fullwave | 10000 | 5 | 349437 | 11181984 | 24 | 1.999999e-01 | 5.000002e+00 | 349437 | 264125188.0854 | 2642 | 906274790.8674 | 9063 |
| coherent_visibility_stack | dec008_e1 | 5000 | 1 | 365347 | 11691104 | 24 | 9.999984e-01 | 1.000002e+00 | 365347 | 276150908.7230 | 2762 | 947537828.0463 | 9476 |
| coherent_visibility_stack | dec008_e1 | 5000 | 5 | 1826733 | 58455456 | 24 | 1.999999e-01 | 5.000003e+00 | 1826733 | 1380753031.8965 | 13808 | 4737683953.1747 | 47377 |
| coherent_visibility_stack | dec008_e1 | 10000 | 1 | 182674 | 5845568 | 24 | 9.999956e-01 | 1.000004e+00 | 182674 | 138075832.2911 | 1381 | 473770210.7874 | 4738 |
| coherent_visibility_stack | dec008_e1 | 10000 | 5 | 913367 | 29227744 | 24 | 1.999998e-01 | 5.000005e+00 | 913367 | 690376893.8779 | 6904 | 2368843273.3516 | 23689 |
| full_coherent_compact_core | dec005_placeholder | 5000 | 1 | 25791 | 825312 | 618984 | 9.999918e-01 | 1.000008e+00 | 6.866e8 | 19494365.8683 | 195 | 66889691.5074 | 669 |
| full_coherent_compact_core | dec005_placeholder | 5000 | 5 | 128954 | 4126528 | 3094896 | 1.999999e-01 | 5.000002e+00 | 1.717e10 | 97471073.4821 | 975 | 334445864.0084 | 3345 |
| full_coherent_compact_core | dec005_placeholder | 10000 | 1 | 12896 | 412672 | 309504 | 9.999530e-01 | 1.000047e+00 | 171671136 | 9747560.8638 | 98 | 33446142.5179 | 335 |
| full_coherent_compact_core | dec005_placeholder | 10000 | 5 | 64477 | 2063264 | 1547448 | 1.999999e-01 | 5.000002e+00 | 4.291e9 | 48735536.7411 | 488 | 167222932.0042 | 1673 |
| full_coherent_compact_core | package1_fullwave | 5000 | 1 | 139775 | 4472800 | 3354600 | 9.999983e-01 | 1.000002e+00 | 2.017e10 | 105650226.4060 | 1057 | 362510435.0526 | 3626 |
| full_coherent_compact_core | package1_fullwave | 5000 | 5 | 698874 | 22363968 | 16772976 | 1.999999e-01 | 5.000002e+00 | 5.042e11 | 528250376.1708 | 5283 | 1812549581.7347 | 18126 |
| full_coherent_compact_core | package1_fullwave | 10000 | 1 | 69888 | 2236416 | 1677312 | 9.999911e-01 | 1.000009e+00 | 5.042e9 | 52825491.1326 | 529 | 181256514.2905 | 1813 |
| full_coherent_compact_core | package1_fullwave | 10000 | 5 | 349437 | 11181984 | 8386488 | 1.999999e-01 | 5.000002e+00 | 1.260e11 | 264125188.0854 | 2642 | 906274790.8674 | 9063 |
| full_coherent_compact_core | dec008_e1 | 5000 | 1 | 365347 | 11691104 | 8768328 | 9.999984e-01 | 1.000002e+00 | 1.378e11 | 276150908.7230 | 2762 | 947537828.0463 | 9476 |
| full_coherent_compact_core | dec008_e1 | 5000 | 5 | 1826733 | 58455456 | 43841592 | 1.999999e-01 | 5.000003e+00 | 3.445e12 | 1380753031.8965 | 13808 | 4737683953.1747 | 47377 |
| full_coherent_compact_core | dec008_e1 | 10000 | 1 | 182674 | 5845568 | 4384176 | 9.999956e-01 | 1.000004e+00 | 3.445e10 | 138075832.2911 | 1381 | 473770210.7874 | 4738 |
| full_coherent_compact_core | dec008_e1 | 10000 | 5 | 913367 | 29227744 | 21920808 | 1.999998e-01 | 5.000005e+00 | 8.612e11 | 690376893.8779 | 6904 | 2368843273.3516 | 23689 |

## Starship landings and the correlator

The delivery model is DEC-010 with deployer_mode per_cluster: one reference rover per cluster, the low or high battery, zero or 500 kg allowance, and the 20% margin inside cluster_mass_kg (calculated). N_c = 1 reproduces mass_cases because one cluster has one rover. N_c = 10 and N_c = 100 reproduce scale_rows. Ten clusters are 7558.5925 kg and 1 landing on the low case, and 25935.2842 kg and 1 landing on the high case (calculated). One hundred clusters are 75585.9248 kg and 1 landing, or 259352.8421 kg and 3 landings (calculated). One thousand clusters are 755859.2481 kg and 8 landings on the low case, and 2593528.4211 kg and 26 landings on the high case (calculated). The noise thresholds are a different scale. The placeholder SNR = 1 linear threshold is 128954 clusters, 97471073.4821 kg and 975 low-case landings, or 334445864.0084 kg and 3345 high-case landings (calculated). The incoherent SNR = 1 threshold is 16629118595 clusters and 125692731 low-case landings (calculated). Package 1 and E1 require still more clusters because their D2n_1 values are higher (calculated).

| N_c | m low (kg) | Land low | m high (kg) | Land high | Identity |
| --- | --- | --- | --- | --- | --- |
| 1 | 755.8592 | 1 | 2593.5284 | 1 | mass_cases |
| 10 | 7558.5925 | 1 | 25935.2842 | 1 | scale_rows |
| 100 | 75585.9248 | 1 | 259352.8421 | 3 | scale_rows |
| 1000 | 755859.2481 | 8 | 2593528.4211 | 26 | cluster_mass_kg |

One P32 correlator is 7.936000 Mbit/s (calculated, `correlator_mbit_s(32)`). Copying clusters and correlating each one locally multiplies that rate by N_c. Tiling them into one compact core replaces the rate with correlator_mbit_s(32 N_c), which scales as the number of baselines, O(N^2). At 10 clusters the local load is 10 and the compact load is 102.903226 (calculated). At the placeholder linear SNR = 1 threshold the compact relative load is 1.717e10 (calculated). A detection-scale compact core is one O(N^2) correlator. The visibility stack keeps N_c copies of the P32 correlator under the assumption of perfect redundant alignment.

| N_c | Local rate (Mbit/s) | Local load | Compact rate (Mbit/s) | Compact load | Local baselines | Full baselines |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 7.936000 | 1 | 7.936000 | 1 | 496 | 496 |
| 10 | 79.360000 | 10 | 816.640000 | 102.903226 | 4960 | 51040 |
| 100 | 793.600000 | 100 | 81894.400000 | 10319.354839 | 49600 | 5118400 |
| 1000 | 7936.000000 | 1000 | 8.192e6 | 1.032e6 | 496000 | 511984000 |

## Checks

The implementation prints these checks and requires each one to pass. They tie N_c = 1 to `evaluate_reference()`, tie N_c = 1, 10, and 100 to `delivery_relay`, and test monotonicity, the threshold inequality, the architecture split, and the element-baseline order.

| Check | Status | Detail |
| --- | --- | --- |
| p32_identity | pass | N_c = 1, DEC-005 placeholder, 1000 h, every architecture: D2n/D2s = 128953.93981858244 (1.290e5), equal to evaluate_reference() P32 (calculated). |
| mass_landing_identity | pass | Per-cluster margined mass and 100 t landings at N_c = 1, 10, and 100 match mass_cases, scale_rows, cluster_mass_kg, and landing_count (calculated). Low/high at one cluster: 755.8592 kg / 1 landing and 2593.5284 kg / 1 landing. |
| monotone_nc | pass | D2n/D2s is strictly decreasing in N_c for every architecture, element baseline, and integration time, on the grid counts and the threshold counts (calculated). |
| monotone_tint | pass | D2n/D2s is strictly decreasing from 1000 h to 5000 h to 10000 h at each grid N_c (calculated). The integer SNR threshold also falls as the integration time rises. |
| threshold_inequality | pass | 54 threshold rows meet D2n/D2s <= 1 (SNR = 1) or D2n/D2s <= 0.2 (SNR = 5). The previous integer fails that inequality (calculated). No threshold in this grid is N_c = 1. |
| architecture_distinction | pass | At fixed N_c and integration time, visibility stacking and the compact core agree in D2n/D2s to a relative tolerance of 1e-12. Incoherent averaging is larger for N_c > 1. They coincide at N_c = 1. Baseline accounting differs: N_c * 496 local baselines, N_c redundant copies, or N(N-1)/2 full baselines (calculated). |
| baseline_ordering | pass | At equal N_c and integration time the calculated order is placeholder < Package 1 < E1. At N_c = 1 and 1000 h the ratios are 128953.93981858244, 698873.7858814354, and 1826732.020884905. Point-source rms values are 11.0397, 33.2323, and 64.7924 mJy. The same order follows from T_sys^2 / A_eff^1.5, which is 3.127e6, 1.694e7, and 4.429e7 (calculated). |

## Limitations

Foreground wedge and horizon-limit loss are outside this model. Inter-cluster mutual coupling is outside this model. Site-topography layout optimization is outside this model. Inter-cluster fiber or optical backhaul mass is outside this model. The within-cluster halo fiber already inside `sim/delivery_relay.py` remains in the copied cluster mass (calculated).

The DEC-005 30 m^2 placeholder is unchanged. Analytic and full-wave areas are comparison inputs in this study. They are not written back into the P32 reference. DEC-008 is not reopened. Issue #10 remains open pending Package 3 measurement. Issue #4 and Issue #13 are untouched. This study does not change any adopted decision.

The compact-core law assumes a filled 17 m grid. A dispersed set of clusters is a different uv coverage and is not given a noise number here. The visibility-stack law assumes perfect alignment and zero inter-cluster calibration loss. The pathfinder treatment of D2n also omits foregrounds, sample variance, and calibration error, and it treats the thermal noise as an order-of-magnitude estimate. Those omissions carry forward.

Regenerate the result tables with `python3 -m sim.intercluster_scaling`. The machine-readable grid is `results/intercluster_scaling_v1.csv`.
