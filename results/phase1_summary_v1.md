# Phase-1 summary v1

Deterministic ledger from `python3 -m sim.phase1_summary`. Values come from the simulation modules. They are not copied from committed result files. Classes are measured, calculated, planning estimate, or published. A row may list more than one class when both apply.

The 354 h figure is the published equatorial lunar-night duration used for storage sizing. DEC-010 also uses that length as the deployment-time comparison window.

## Sites

Top five sites kept by the DEC-003 screen, in adopted rank order. FoM is calculated. The published source name is the FarView table spelling.

| ID | Item | Quantity | Value | Unit | Class | Module | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| site_rank_1_id | rank 1 | site_id | ISAEV | 1 | published | sim.adopted_ranking | DEC-003 |
| site_rank_1_name | rank 1 | published source name | Isaev | 1 | published | data/candidate_sources_v1.csv | DEC-002 |
| site_rank_1_fom | rank 1 ISAEV | adopted FoM | 0.814013 | 1 | calculated | sim.adopted_ranking | DEC-003 |
| site_rank_2_id | rank 2 | site_id | MARE_MOSCOVIENSE | 1 | published | sim.adopted_ranking | DEC-003 |
| site_rank_2_name | rank 2 | published source name | Mare Muscoviense | 1 | published | data/candidate_sources_v1.csv | DEC-002 |
| site_rank_2_fom | rank 2 MARE_MOSCOVIENSE | adopted FoM | 0.808113 | 1 | calculated | sim.adopted_ranking | DEC-003 |
| site_rank_3_id | rank 3 | site_id | TSIOLKOVSKY | 1 | published | sim.adopted_ranking | DEC-003 |
| site_rank_3_name | rank 3 | published source name | Tsiolkovsky | 1 | published | data/candidate_sources_v1.csv | DEC-002 |
| site_rank_3_fom | rank 3 TSIOLKOVSKY | adopted FoM | 0.802917 | 1 | calculated | sim.adopted_ranking | DEC-003 |
| site_rank_4_id | rank 4 | site_id | THOMSON_MARE_INGENII | 1 | published | sim.adopted_ranking | DEC-003 |
| site_rank_4_name | rank 4 | published source name | Thomson/Mare Ingenii | 1 | published | data/candidate_sources_v1.csv | DEC-002 |
| site_rank_4_fom | rank 4 THOMSON_MARE_INGENII | adopted FoM | 0.773004 | 1 | calculated | sim.adopted_ranking | DEC-003 |
| site_rank_5_id | rank 5 | site_id | LEIBNITZ | 1 | published | sim.adopted_ranking | DEC-003 |
| site_rank_5_name | rank 5 | published source name | Leibnitz | 1 | published | data/candidate_sources_v1.csv | DEC-002 |
| site_rank_5_fom | rank 5 LEIBNITZ | adopted FoM | 0.755688 | 1 | calculated | sim.adopted_ranking | DEC-003 |

## Night power

The 354 h duration is the published equatorial night used to size storage. DEC-010 also uses that length as the deployment-time comparison window. The specific-mass inputs 160 Wh/kg, usable fraction 0.70, and discharge efficiency 0.95 are published constants in sim.night_power_sizing.

| ID | Item | Quantity | Value | Unit | Class | Module | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| night_hours | equatorial lunar night used for sizing | duration | 354 | h | published | sim.night_power_sizing | DEC-004 |
| li_ion_kg_per_w | usable-basis Li-ion, 160 Wh/kg, usable fraction 0.70, discharge efficiency 0.95 | specific mass | 3.327068 | kg/W | calculated | sim.night_power_sizing | DEC-004 |
| mmrtg_crossover_w | one MMRTG mass equals usable-basis Li-ion mass | crossover power | 13.53 | W | calculated | sim.night_power_sizing | DEC-004 |

## Pathfinder

P32 reference quantities from sim.pathfinder_ref. The 30 m^2 element area is a placeholder (planning estimate, published). Analytic dipole areas are not substituted.

| ID | Item | Quantity | Value | Unit | Class | Module | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| p32_n_core | P32 wired core | element count | 24 | count | planning estimate | sim.pathfinder_ref | DEC-005 |
| p32_n_halo | P32 wireless halo | element count | 8 | count | planning estimate | sim.pathfinder_ref | DEC-005 |
| p32_spacing_m | P32 core grid | spacing | 17 | m | planning estimate | sim.pathfinder_ref | DEC-005 |
| p32_halo_radius_m | P32 halo ring | radius | 500 | m | planning estimate | sim.pathfinder_ref | DEC-005 |
| p32_n_baselines | P32 full array | unique unordered baselines | 496 | count | calculated | sim.pathfinder_ref | DEC-005 |
| p32_resolution_deg | P32 full array at z=51 | resolution lambda/b_max | 0.629 | deg | calculated | sim.pathfinder_ref | DEC-005 |
| p32_area_m2 | P32 full array, 30 m^2 placeholder per element | collecting area | 960 | m^2 | calculated, planning estimate | sim.pathfinder_ref | DEC-005 |
| p32_rms_mjy | P32 full array, placeholder A_eff and T_sys = T_sky | point-source rms | 11.040 | mJy | calculated | sim.pathfinder_ref | DEC-005 |
| p32_d2n_over_d2s | P32 core, z=51, k=0.1 Mpc^-1, 10 MHz, 1000 h | D2n/D2s | 1.290e5 | 1 | calculated | sim.pathfinder_ref | DEC-005 |
| p32_correlator_mbit_s | P32 uncompressed correlator output | rate | 7.936 | Mbit/s | calculated | sim.pathfinder_ref | DEC-005 |
| p32_power_low_w | P32 total, low per-element envelope | night power | 40 | W | calculated | sim.pathfinder_ref | DEC-005 |
| p32_power_high_w | P32 total, high per-element envelope | night power | 350 | W | calculated | sim.pathfinder_ref | DEC-005 |
| p32_mass_low_kg | P32 total, usable-basis Li-ion, low power | battery mass | 133.1 | kg | calculated | sim.pathfinder_ref | DEC-005 |
| p32_mass_high_kg | P32 total, usable-basis Li-ion, high power | battery mass | 1164.5 | kg | calculated | sim.pathfinder_ref | DEC-005 |

## Halo link

Halo rates, the lowest capture duty, the L0 reverse broadcast, and the dump-length clock drift.

| ID | Item | Quantity | Value | Unit | Class | Module | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| halo_raw_mbit_s | one halo element, L0 | raw voltage rate | 720.000 | Mbit/s | calculated | sim.halo_link | DEC-006 |
| halo_duty_low | lowest snapshot capture duty | duty cycle | 0.01 | 1 | planning estimate | sim.halo_link | DEC-006 |
| halo_duty_low_mbit_s | L0 average return at the lowest capture duty | rate | 7.200 | Mbit/s | calculated | sim.halo_link | DEC-006 |
| halo_duty_low_noise | noise scale 1/sqrt(duty) at the lowest capture duty | factor | 10.000000 | 1 | calculated | sim.halo_link | DEC-006 |
| halo_reverse_mbit_s | L0 core-to-halo broadcast, one transmission | rate | 17280.000 | Mbit/s | calculated | sim.halo_link | DEC-006 |
| halo_drift_dump_deg | first-order phase at the correlator dump and halo timing frequency | phase drift | 10.8000 | deg | calculated | sim.halo_link | DEC-006 |

## Emissions

Adopted allowed temperatures and far-field attenuation ranges. The feedthrough row is unmet attenuation after the largest published 10 MHz insertion loss, not spare margin.

| ID | Item | Quantity | Value | Unit | Class | Module | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| emissions_t_adopted_5p000000 | 5.000000 MHz, binding criterion_1 | adopted allowed temperature | 15.000 | mK | calculated | sim.emissions_budget | DEC-007 |
| emissions_t_adopted_17p000000 | 17.000000 MHz, binding criterion_2 | adopted allowed temperature | 12.363 | mK | calculated | sim.emissions_budget | DEC-007 |
| emissions_t_adopted_27p315495 | 27.315495 MHz, binding criterion_2 | adopted allowed temperature | 3.778 | mK | calculated | sim.emissions_budget | DEC-007 |
| emissions_t_adopted_50p000000 | 50.000000 MHz, binding criterion_2 | adopted allowed temperature | 0.833 | mK | calculated | sim.emissions_budget | DEC-007 |
| emissions_core_db_min | 17 m core spacing, N=1, dipole area, far field | minimum adopted attenuation | 69.735 | dB | calculated | sim.emissions_budget | DEC-007 |
| emissions_core_db_max | 17 m core spacing, N=1, dipole area, far field | maximum adopted attenuation | 107.182 | dB | calculated | sim.emissions_budget | DEC-007 |
| emissions_halo_db_min | 500 m halo radius, N=1, dipole area, far field | minimum adopted attenuation | 40.365 | dB | calculated | sim.emissions_budget | DEC-007 |
| emissions_halo_db_max | 500 m halo radius, N=1, dipole area, far field | maximum adopted attenuation | 77.812 | dB | calculated | sim.emissions_budget | DEC-007 |
| emissions_neighbor_db | four incoherent neighbors | sum factor | 6.021 | dB | calculated | sim.emissions_budget | DEC-007 |
| emissions_feedthrough_il_db | 4700 nF feedthrough, 10 MHz | insertion loss | 74.000 | dB | published | sim.emissions_budget | DEC-007 |
| emissions_feedthrough_remainder_db | minimum core-spacing N=4 dipole row after that feedthrough | unmet attenuation | 1.756 | dB | calculated | sim.emissions_budget | DEC-007 |

## Dipole

E1 analytic comparison at the published eps_r = 3.00 case. The placeholder rms stays on the DEC-005 30 m^2 area (planning estimate, published).

| ID | Item | Quantity | Value | Unit | Class | Module | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| dipole_eps_r | E1 baseline regolith | relative permittivity | 3.00 | 1 | published | sim.dipole_regolith | DEC-008 |
| dipole_f_res_mhz | E1, eps_r = 3, sinusoidal model | resonance | 10.302804 | MHz | calculated | sim.dipole_regolith | DEC-008 |
| dipole_area_30mhz_m2 | E1, eps_r = 3, 30 MHz, sky-side matched area; equals high-Z delivered area at eta_rad = 1 | area | 2.8556 | m^2 | calculated | sim.dipole_regolith | DEC-008 |
| dipole_crossover_sky_mhz | E1, eps_r = 3, high-Z, last sky-noise-dominated study frequency | frequency | 17.000000 | MHz | calculated | sim.dipole_regolith | DEC-008 |
| dipole_crossover_rx_mhz | E1, eps_r = 3, high-Z, first receiver-noise-dominated study frequency | frequency | 27.315495 | MHz | calculated | sim.dipole_regolith | DEC-008 |
| dipole_ratio_sky | T_A/T_rx_ref at the last sky-noise-dominated frequency | ratio | 2.455e0 | 1 | calculated | sim.dipole_regolith | DEC-008 |
| dipole_ratio_rx | T_A/T_rx_ref at the first receiver-noise-dominated frequency | ratio | 1.995e-1 | 1 | calculated | sim.dipole_regolith | DEC-008 |
| dipole_rms_analytic_mjy | E1 high-Z, eps_r = 3, z=51, eta_rad = 1 | P32 analytic rms | 64.7924 | mJy | calculated | sim.dipole_regolith | DEC-008 |
| dipole_rms_placeholder_mjy | same geometry, DEC-005 30 m^2 placeholder, not substituted | P32 placeholder rms | 11.040 | mJy | calculated | sim.dipole_regolith | DEC-008 |

## Package 1

Thin-wire full-wave dipole on the baseline regolith (eps_r = 3, tan d = 0.005/3, h = 0.05 m, planning estimate). The DEC-005 30 m^2 placeholder is not replaced. Input impedance near the antiresonance is not mesh-converged. Sky-side area and P32 rms move only modestly from N = 25 to N = 35 (calculated). The two-layer rms range is the minimum and maximum of the 3, 5, and 10 m depths (planning estimates) at bedrock eps_r = 7.5. The 10 m case lies inside that range (calculated). A physical measurement check of the full-wave or layered-medium sky-side effective area A_eff(f) (Package 3, impedance and beam measurement on regolith simulant) is required before reopening DEC-008 or replacing the 30 m^2 placeholder. The numerical tolerance remains undefined.

| ID | Item | Quantity | Value | Unit | Class | Module | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| fw_f_res_mhz | baseline regolith, eps_r = 3, tan d = 0.005/3, h = 0.05 m (planning estimate), N = 25 | first reactance zero | 13.179688 | MHz | calculated | sim.dipole_em_fullwave | DEC-008 |
| fw_area_30mhz_m2 | baseline regolith, N = 25, 30 MHz (planning estimate) | sky-side effective area | 9.3988 | m^2 | calculated | sim.dipole_em_fullwave | DEC-008 |
| fw_rms_z51_n25_mjy | baseline regolith, N = 25, 27.315495 MHz (calculated), high-Z | P32 rms | 33.2323 | mJy | calculated | sim.dipole_em_fullwave | DEC-008 |
| fw_two_rms_min_mjy | two-layer depths 3, 5, and 10 m (planning estimates) at bedrock eps_r = 7.5; minimum is two_d5_eps7.5 at 5 m (planning estimate) | P32 rms | 23.6713 | mJy | calculated | sim.dipole_em_fullwave | DEC-008 |
| fw_two_rms_max_mjy | two-layer depths 3, 5, and 10 m (planning estimates) at bedrock eps_r = 7.5; maximum is two_d3_eps7.5 at 3 m (planning estimate) | P32 rms | 54.9400 | mJy | calculated | sim.dipole_em_fullwave | DEC-008 |
| fw_rms_z51_n35_mjy | baseline regolith, N = 35, 27.315495 MHz (calculated), high-Z, compared with N = 25 | P32 rms | 33.6329 | mJy | calculated | sim.dipole_em_fullwave | DEC-008 |

## Beamformer

Core redundancy, grating onset, beams at the halo timing frequency, noiseless placement phase RMS, clock coherence limit, and correlator multiply-add rate. Placement sigmas are planning estimates.

| ID | Item | Quantity | Value | Unit | Class | Module | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| bf_core_baselines | 6 by 4 core | baselines | 276 | count | calculated | sim.beamformer_cal | DEC-009 |
| bf_core_groups | core, b identified with -b | unique groups | 38 | count | calculated | sim.beamformer_cal | DEC-009 |
| bf_margin | core redundancy margin | count | 214 | count | calculated | sim.beamformer_cal | DEC-009 |
| bf_grating_mhz | first core grating condition c/spacing | frequency | 17.634850 | MHz | calculated | sim.beamformer_cal | DEC-009 |
| bf_core_natural_fwhm_l_deg | core array, natural weighting, timing frequency | FWHM l | 2.9368 | deg | calculated | sim.beamformer_cal | DEC-009 |
| bf_core_natural_fwhm_m_deg | core array, natural weighting, timing frequency | FWHM m | 4.4757 | deg | calculated | sim.beamformer_cal | DEC-009 |
| bf_core_natural_sidelobe_db | core array, natural weighting, timing frequency | peak sidelobe | 0.0000 | dB | calculated | sim.beamformer_cal | DEC-009 |
| bf_core_uniform_fwhm_l_deg | core array, uniform weighting, timing frequency | FWHM l | 2.2061 | deg | calculated | sim.beamformer_cal | DEC-009 |
| bf_core_uniform_fwhm_m_deg | core array, uniform weighting, timing frequency | FWHM m | 3.4827 | deg | calculated | sim.beamformer_cal | DEC-009 |
| bf_core_uniform_sidelobe_db | core array, uniform weighting, timing frequency | peak sidelobe | 0.0000 | dB | calculated | sim.beamformer_cal | DEC-009 |
| bf_full_natural_fwhm_l_deg | full array, natural weighting, timing frequency | FWHM l | 0.5674 | deg | calculated | sim.beamformer_cal | DEC-009 |
| bf_full_natural_fwhm_m_deg | full array, natural weighting, timing frequency | FWHM m | 0.5763 | deg | calculated | sim.beamformer_cal | DEC-009 |
| bf_full_natural_sidelobe_db | full array, natural weighting, timing frequency | peak sidelobe | -0.2195 | dB | calculated | sim.beamformer_cal | DEC-009 |
| bf_full_uniform_fwhm_l_deg | full array, uniform weighting, timing frequency | FWHM l | 0.3467 | deg | calculated | sim.beamformer_cal | DEC-009 |
| bf_full_uniform_fwhm_m_deg | full array, uniform weighting, timing frequency | FWHM m | 0.3476 | deg | calculated | sim.beamformer_cal | DEC-009 |
| bf_full_uniform_sidelobe_db | full array, uniform weighting, timing frequency | peak sidelobe | -0.1797 | dB | calculated | sim.beamformer_cal | DEC-009 |
| bf_phase_rms_0p05_deg | core placement sigma 0.05 m, no thermal noise, timing frequency | phase RMS | 0.702684 | deg | calculated | sim.beamformer_cal | DEC-009 |
| bf_phase_rms_0p20_deg | core placement sigma 0.20 m, no thermal noise, timing frequency | phase RMS | 2.009451 | deg | calculated | sim.beamformer_cal | DEC-009 |
| bf_phase_rms_1p00_deg | core placement sigma 1.00 m, no thermal noise, timing frequency | phase RMS | 8.552867 | deg | calculated | sim.beamformer_cal | DEC-009 |
| bf_coherence_s | first-order halo clock coherence limit | time | 63.984 | s | calculated | sim.beamformer_cal | DEC-009 |
| bf_cmac_per_s | full-band P32 correlator complex multiply-adds | rate | 8.928e10 | 1/s | calculated | sim.beamformer_cal | DEC-009 |

## Delivery

One P32 cluster. The 354 h night is the sizing duration and the deployment-time comparison window. It is not a measured traverse.

| ID | Item | Quantity | Value | Unit | Class | Module | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| del_mass_low_kg | low battery, minimum allowance, 20% margin | delivered mass | 755.8592 | kg | calculated | sim.delivery_relay | DEC-010 |
| del_mass_high_kg | high battery, maximum allowance, 20% margin | delivered mass | 2593.5284 | kg | calculated | sim.delivery_relay | DEC-010 |
| del_capacity_t | Starship-class cargo target | capacity | 100 | t | published | sim.delivery_relay | DEC-010 |
| del_fraction_low | low-battery delivered mass over 100 t | cargo fraction | 0.007559 | 1 | calculated | sim.delivery_relay | DEC-010 |
| del_fraction_high | high-battery delivered mass over 100 t | cargo fraction | 0.025935 | 1 | calculated | sim.delivery_relay | DEC-010 |
| del_landings_low | low-battery case on the 100 t target | landings | 1 | count | calculated | sim.delivery_relay | DEC-010 |
| del_landings_high | high-battery case on the 100 t target | landings | 1 | count | calculated | sim.delivery_relay | DEC-010 |
| del_traverse_m | baseline rover traverse | distance | 5073.063379 | m | calculated | sim.delivery_relay | DEC-010 |
| del_speed_m_s | first planning traverse speed | speed | 0.05 | m/s | planning estimate | sim.delivery_relay | DEC-010 |
| del_traverse_h | baseline traverse at that speed, motion only | duration | 28.1837 | h | calculated | sim.delivery_relay | DEC-010 |
| del_stop_h | placement stops, 1 h per element applied to 32 elements | duration | 32.0000 | h | planning estimate, published | sim.delivery_relay | DEC-010 |
| del_total_h | motion plus stops, compared with the 354 h night | duration | 60.1837 | h | calculated | sim.delivery_relay | DEC-010 |
| del_gb_24h | correlator output, 24 h | volume | 85.7088 | GB | calculated | sim.delivery_relay | DEC-010 |
| del_gb_night | correlator output over the equatorial night | volume | 1264.2048 | GB | calculated | sim.delivery_relay | DEC-010 |
| del_burst_published_duty | published FARSIDE: Lunar Gateway in view 85% of the time | duty cycle | 0.85 | 1 | published | sim.delivery_relay | DEC-010 |
| del_burst_published_mbit_s | published FARSIDE: Lunar Gateway in view 85% of the time | burst rate | 9.336471 | Mbit/s | calculated | sim.delivery_relay | DEC-010 |
| del_burst_low_duty_duty | single low orbiter, planning estimate | duty cycle | 0.05 | 1 | planning estimate | sim.delivery_relay | DEC-010 |
| del_burst_low_duty_mbit_s | single low orbiter, planning estimate | burst rate | 158.720000 | Mbit/s | calculated | sim.delivery_relay | DEC-010 |

## Relay orbit

Geometric site contact at the 10 deg elevation mask (planning estimate) for Isaev, Mare Moscoviense, and Tsiolkovsky, the top three DEC-003 sites. The published catalog spelling of the second site is Mare Muscoviense. Duty is site contact duty (calculated). The peak buffer is the running-balance store-and-forward depth (calculated). The gap buffer is the correlator volume over the longest blackout (calculated). Northern and southern L2 halo contact uses the planning-estimate amplitudes in sim.relay_orbit. The comparison cases are a 12 h ELFO with southern apoapsis and one 100 km polar spacecraft. The ELFO period, apoapsis hemisphere, and polar altitude are planning estimates. Some ELFO and polar cases have a lower joint Earth/site duty (calculated). At Isaev the 100 km polar joint duty is 0.000000 (calculated). At Mare Moscoviense the 12 h southern-apoapsis ELFO site duty is 0.054302 and the joint duty is 0.035671 (calculated). The Moon is a sphere. Crater-rim terrain masking, RF link margin, and measured contact are outside this calculation. DEC-010 is unchanged. Issue #13 remains open.

| ID | Item | Quantity | Value | Unit | Class | Module | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| relay_mask_deg | baseline elevation mask | elevation mask | 10 | deg | planning estimate | sim.relay_orbit | DEC-010 |
| relay_isaev_halo_n_duty | Isaev, L2 halo, northern, 10 deg elevation mask (planning estimate) | site contact duty | 1.000000 | 1 | calculated | sim.relay_orbit | DEC-010 |
| relay_isaev_halo_n_blackout_h | Isaev, L2 halo, northern, 10 deg elevation mask (planning estimate) | maximum blackout | 0.000000 | h | calculated | sim.relay_orbit | DEC-010 |
| relay_isaev_halo_n_peak_gb | Isaev, L2 halo, northern, 10 deg elevation mask (planning estimate) | peak running-balance buffer | 0.0000 | GB | calculated | sim.relay_orbit | DEC-010 |
| relay_isaev_halo_n_burst_mbit_s | Isaev, L2 halo, northern, 10 deg elevation mask (planning estimate) | downlink burst rate | 7.936000 | Mbit/s | calculated | sim.relay_orbit | DEC-010 |
| relay_isaev_halo_s_duty | Isaev, L2 halo, southern, 10 deg elevation mask (planning estimate) | site contact duty | 1.000000 | 1 | calculated | sim.relay_orbit | DEC-010 |
| relay_isaev_halo_s_blackout_h | Isaev, L2 halo, southern, 10 deg elevation mask (planning estimate) | maximum blackout | 0.000000 | h | calculated | sim.relay_orbit | DEC-010 |
| relay_isaev_halo_s_peak_gb | Isaev, L2 halo, southern, 10 deg elevation mask (planning estimate) | peak running-balance buffer | 0.0000 | GB | calculated | sim.relay_orbit | DEC-010 |
| relay_isaev_halo_s_burst_mbit_s | Isaev, L2 halo, southern, 10 deg elevation mask (planning estimate) | downlink burst rate | 7.936000 | Mbit/s | calculated | sim.relay_orbit | DEC-010 |
| relay_isaev_elfo12s_duty | Isaev, ELFO 12 h, apoapsis south, 10 deg elevation mask (planning estimate) | site contact duty | 0.378072 | 1 | calculated | sim.relay_orbit | DEC-010 |
| relay_isaev_elfo12s_blackout_h | Isaev, ELFO 12 h, apoapsis south, 10 deg elevation mask (planning estimate) | maximum blackout | 145.567077 | h | calculated | sim.relay_orbit | DEC-010 |
| relay_isaev_elfo12s_peak_gb | Isaev, ELFO 12 h, apoapsis south, 10 deg elevation mask (planning estimate) | peak running-balance buffer | 704.2714 | GB | calculated | sim.relay_orbit | DEC-010 |
| relay_isaev_elfo12s_burst_mbit_s | Isaev, ELFO 12 h, apoapsis south, 10 deg elevation mask (planning estimate) | downlink burst rate | 20.990712 | Mbit/s | calculated | sim.relay_orbit | DEC-010 |
| relay_isaev_polar100_duty | Isaev, Polar 100 km, 1 sat, 10 deg elevation mask (planning estimate) | site contact duty | 0.006590 | 1 | calculated | sim.relay_orbit | DEC-010 |
| relay_isaev_polar100_blackout_h | Isaev, Polar 100 km, 1 sat, 10 deg elevation mask (planning estimate) | maximum blackout | 287.590056 | h | calculated | sim.relay_orbit | DEC-010 |
| relay_isaev_polar100_peak_gb | Isaev, Polar 100 km, 1 sat, 10 deg elevation mask (planning estimate) | peak running-balance buffer | 1027.0416 | GB | calculated | sim.relay_orbit | DEC-010 |
| relay_isaev_polar100_burst_mbit_s | Isaev, Polar 100 km, 1 sat, 10 deg elevation mask (planning estimate) | downlink burst rate | 1204.337980 | Mbit/s | calculated | sim.relay_orbit | DEC-010 |
| relay_mare_moscoviense_halo_n_duty | Mare Moscoviense, L2 halo, northern, 10 deg elevation mask (planning estimate) | site contact duty | 1.000000 | 1 | calculated | sim.relay_orbit | DEC-010 |
| relay_mare_moscoviense_halo_n_blackout_h | Mare Moscoviense, L2 halo, northern, 10 deg elevation mask (planning estimate) | maximum blackout | 0.000000 | h | calculated | sim.relay_orbit | DEC-010 |
| relay_mare_moscoviense_halo_n_peak_gb | Mare Moscoviense, L2 halo, northern, 10 deg elevation mask (planning estimate) | peak running-balance buffer | 0.0000 | GB | calculated | sim.relay_orbit | DEC-010 |
| relay_mare_moscoviense_halo_n_burst_mbit_s | Mare Moscoviense, L2 halo, northern, 10 deg elevation mask (planning estimate) | downlink burst rate | 7.936000 | Mbit/s | calculated | sim.relay_orbit | DEC-010 |
| relay_mare_moscoviense_halo_s_duty | Mare Moscoviense, L2 halo, southern, 10 deg elevation mask (planning estimate) | site contact duty | 1.000000 | 1 | calculated | sim.relay_orbit | DEC-010 |
| relay_mare_moscoviense_halo_s_blackout_h | Mare Moscoviense, L2 halo, southern, 10 deg elevation mask (planning estimate) | maximum blackout | 0.000000 | h | calculated | sim.relay_orbit | DEC-010 |
| relay_mare_moscoviense_halo_s_peak_gb | Mare Moscoviense, L2 halo, southern, 10 deg elevation mask (planning estimate) | peak running-balance buffer | 0.0000 | GB | calculated | sim.relay_orbit | DEC-010 |
| relay_mare_moscoviense_halo_s_burst_mbit_s | Mare Moscoviense, L2 halo, southern, 10 deg elevation mask (planning estimate) | downlink burst rate | 7.936000 | Mbit/s | calculated | sim.relay_orbit | DEC-010 |
| relay_mare_moscoviense_elfo12s_duty | Mare Moscoviense, ELFO 12 h, apoapsis south, 10 deg elevation mask (planning estimate) | site contact duty | 0.054302 | 1 | calculated | sim.relay_orbit | DEC-010 |
| relay_mare_moscoviense_elfo12s_blackout_h | Mare Moscoviense, ELFO 12 h, apoapsis south, 10 deg elevation mask (planning estimate) | maximum blackout | 165.438981 | h | calculated | sim.relay_orbit | DEC-010 |
| relay_mare_moscoviense_elfo12s_peak_gb | Mare Moscoviense, ELFO 12 h, apoapsis south, 10 deg elevation mask (planning estimate) | peak running-balance buffer | 593.8880 | GB | calculated | sim.relay_orbit | DEC-010 |
| relay_mare_moscoviense_elfo12s_burst_mbit_s | Mare Moscoviense, ELFO 12 h, apoapsis south, 10 deg elevation mask (planning estimate) | downlink burst rate | 146.145082 | Mbit/s | calculated | sim.relay_orbit | DEC-010 |
| relay_mare_moscoviense_polar100_duty | Mare Moscoviense, Polar 100 km, 1 sat, 10 deg elevation mask (planning estimate) | site contact duty | 0.007089 | 1 | calculated | sim.relay_orbit | DEC-010 |
| relay_mare_moscoviense_polar100_blackout_h | Mare Moscoviense, Polar 100 km, 1 sat, 10 deg elevation mask (planning estimate) | maximum blackout | 284.082385 | h | calculated | sim.relay_orbit | DEC-010 |
| relay_mare_moscoviense_polar100_peak_gb | Mare Moscoviense, Polar 100 km, 1 sat, 10 deg elevation mask (planning estimate) | peak running-balance buffer | 1014.5150 | GB | calculated | sim.relay_orbit | DEC-010 |
| relay_mare_moscoviense_polar100_burst_mbit_s | Mare Moscoviense, Polar 100 km, 1 sat, 10 deg elevation mask (planning estimate) | downlink burst rate | 1119.504305 | Mbit/s | calculated | sim.relay_orbit | DEC-010 |
| relay_tsiolkovsky_halo_n_duty | Tsiolkovsky, L2 halo, northern, 10 deg elevation mask (planning estimate) | site contact duty | 0.825242 | 1 | calculated | sim.relay_orbit | DEC-010 |
| relay_tsiolkovsky_halo_n_blackout_h | Tsiolkovsky, L2 halo, northern, 10 deg elevation mask (planning estimate) | maximum blackout | 66.465686 | h | calculated | sim.relay_orbit | DEC-010 |
| relay_tsiolkovsky_halo_n_peak_gb | Tsiolkovsky, L2 halo, northern, 10 deg elevation mask (planning estimate) | peak running-balance buffer | 237.3623 | GB | calculated | sim.relay_orbit | DEC-010 |
| relay_tsiolkovsky_halo_n_burst_mbit_s | Tsiolkovsky, L2 halo, northern, 10 deg elevation mask (planning estimate) | downlink burst rate | 9.616577 | Mbit/s | calculated | sim.relay_orbit | DEC-010 |
| relay_tsiolkovsky_halo_s_duty | Tsiolkovsky, L2 halo, southern, 10 deg elevation mask (planning estimate) | site contact duty | 0.856893 | 1 | calculated | sim.relay_orbit | DEC-010 |
| relay_tsiolkovsky_halo_s_blackout_h | Tsiolkovsky, L2 halo, southern, 10 deg elevation mask (planning estimate) | maximum blackout | 46.919072 | h | calculated | sim.relay_orbit | DEC-010 |
| relay_tsiolkovsky_halo_s_peak_gb | Tsiolkovsky, L2 halo, southern, 10 deg elevation mask (planning estimate) | peak running-balance buffer | 181.9768 | GB | calculated | sim.relay_orbit | DEC-010 |
| relay_tsiolkovsky_halo_s_burst_mbit_s | Tsiolkovsky, L2 halo, southern, 10 deg elevation mask (planning estimate) | downlink burst rate | 9.261367 | Mbit/s | calculated | sim.relay_orbit | DEC-010 |
| relay_tsiolkovsky_elfo12s_duty | Tsiolkovsky, ELFO 12 h, apoapsis south, 10 deg elevation mask (planning estimate) | site contact duty | 0.404155 | 1 | calculated | sim.relay_orbit | DEC-010 |
| relay_tsiolkovsky_elfo12s_blackout_h | Tsiolkovsky, ELFO 12 h, apoapsis south, 10 deg elevation mask (planning estimate) | maximum blackout | 141.511687 | h | calculated | sim.relay_orbit | DEC-010 |
| relay_tsiolkovsky_elfo12s_peak_gb | Tsiolkovsky, ELFO 12 h, apoapsis south, 10 deg elevation mask (planning estimate) | peak running-balance buffer | 676.9605 | GB | calculated | sim.relay_orbit | DEC-010 |
| relay_tsiolkovsky_elfo12s_burst_mbit_s | Tsiolkovsky, ELFO 12 h, apoapsis south, 10 deg elevation mask (planning estimate) | downlink burst rate | 19.636035 | Mbit/s | calculated | sim.relay_orbit | DEC-010 |
| relay_tsiolkovsky_polar100_duty | Tsiolkovsky, Polar 100 km, 1 sat, 10 deg elevation mask (planning estimate) | site contact duty | 0.006784 | 1 | calculated | sim.relay_orbit | DEC-010 |
| relay_tsiolkovsky_polar100_blackout_h | Tsiolkovsky, Polar 100 km, 1 sat, 10 deg elevation mask (planning estimate) | maximum blackout | 285.684599 | h | calculated | sim.relay_orbit | DEC-010 |
| relay_tsiolkovsky_polar100_peak_gb | Tsiolkovsky, Polar 100 km, 1 sat, 10 deg elevation mask (planning estimate) | peak running-balance buffer | 1022.5824 | GB | calculated | sim.relay_orbit | DEC-010 |
| relay_tsiolkovsky_polar100_burst_mbit_s | Tsiolkovsky, Polar 100 km, 1 sat, 10 deg elevation mask (planning estimate) | downlink burst rate | 1169.866305 | Mbit/s | calculated | sim.relay_orbit | DEC-010 |
| relay_isaev_polar100_joint_duty | Isaev, Polar 100 km, 1 sat, 10 deg elevation mask (planning estimate) | joint Earth/site duty | 0.000000 | 1 | calculated | sim.relay_orbit | DEC-010 |
| relay_mare_moscoviense_elfo12s_joint_duty | Mare Moscoviense, ELFO 12 h, apoapsis south, 10 deg elevation mask (planning estimate) | joint Earth/site duty | 0.035671 | 1 | calculated | sim.relay_orbit | DEC-010 |

## Scaling

Linear replication of one cluster. Inter-cluster baselines, sensitivity, calibration, and correlator performance are not modeled, and no inter-cluster performance number is listed.

| ID | Item | Quantity | Value | Unit | Class | Module | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| scale_1_low_clusters | 1 cluster(s), low battery, allowance 0 kg, one deployer per cluster | clusters | 1 | count | planning estimate | sim.delivery_relay | DEC-010 |
| scale_1_low_elements | 1 cluster(s), low battery, allowance 0 kg, one deployer per cluster | elements | 32 | count | calculated, planning estimate | sim.delivery_relay | DEC-010 |
| scale_1_low_mass_kg | 1 cluster(s), low battery, allowance 0 kg, one deployer per cluster | margined mass | 755.8592 | kg | calculated | sim.delivery_relay | DEC-010 |
| scale_1_low_fraction | 1 cluster(s), low battery, allowance 0 kg, one deployer per cluster | fraction of 100 t | 0.007559 | 1 | calculated | sim.delivery_relay | DEC-010 |
| scale_1_low_landings | 1 cluster(s), low battery, allowance 0 kg, one deployer per cluster | landings at 100 t | 1 | count | calculated | sim.delivery_relay | DEC-010 |
| scale_1_high_clusters | 1 cluster(s), high battery, allowance 500 kg, one deployer per cluster | clusters | 1 | count | planning estimate | sim.delivery_relay | DEC-010 |
| scale_1_high_elements | 1 cluster(s), high battery, allowance 500 kg, one deployer per cluster | elements | 32 | count | calculated, planning estimate | sim.delivery_relay | DEC-010 |
| scale_1_high_mass_kg | 1 cluster(s), high battery, allowance 500 kg, one deployer per cluster | margined mass | 2593.5284 | kg | calculated | sim.delivery_relay | DEC-010 |
| scale_1_high_fraction | 1 cluster(s), high battery, allowance 500 kg, one deployer per cluster | fraction of 100 t | 0.025935 | 1 | calculated | sim.delivery_relay | DEC-010 |
| scale_1_high_landings | 1 cluster(s), high battery, allowance 500 kg, one deployer per cluster | landings at 100 t | 1 | count | calculated | sim.delivery_relay | DEC-010 |
| scale_10_low_clusters | 10 cluster(s), low battery, allowance 0 kg, one deployer per cluster | clusters | 10 | count | planning estimate | sim.delivery_relay | DEC-010 |
| scale_10_low_elements | 10 cluster(s), low battery, allowance 0 kg, one deployer per cluster | elements | 320 | count | calculated, planning estimate | sim.delivery_relay | DEC-010 |
| scale_10_low_mass_kg | 10 cluster(s), low battery, allowance 0 kg, one deployer per cluster | margined mass | 7558.5925 | kg | calculated | sim.delivery_relay | DEC-010 |
| scale_10_low_fraction | 10 cluster(s), low battery, allowance 0 kg, one deployer per cluster | fraction of 100 t | 0.075586 | 1 | calculated | sim.delivery_relay | DEC-010 |
| scale_10_low_landings | 10 cluster(s), low battery, allowance 0 kg, one deployer per cluster | landings at 100 t | 1 | count | calculated | sim.delivery_relay | DEC-010 |
| scale_10_high_clusters | 10 cluster(s), high battery, allowance 500 kg, one deployer per cluster | clusters | 10 | count | planning estimate | sim.delivery_relay | DEC-010 |
| scale_10_high_elements | 10 cluster(s), high battery, allowance 500 kg, one deployer per cluster | elements | 320 | count | calculated, planning estimate | sim.delivery_relay | DEC-010 |
| scale_10_high_mass_kg | 10 cluster(s), high battery, allowance 500 kg, one deployer per cluster | margined mass | 25935.2842 | kg | calculated | sim.delivery_relay | DEC-010 |
| scale_10_high_fraction | 10 cluster(s), high battery, allowance 500 kg, one deployer per cluster | fraction of 100 t | 0.259353 | 1 | calculated | sim.delivery_relay | DEC-010 |
| scale_10_high_landings | 10 cluster(s), high battery, allowance 500 kg, one deployer per cluster | landings at 100 t | 1 | count | calculated | sim.delivery_relay | DEC-010 |
| scale_100_low_clusters | 100 cluster(s), low battery, allowance 0 kg, one deployer per cluster | clusters | 100 | count | planning estimate | sim.delivery_relay | DEC-010 |
| scale_100_low_elements | 100 cluster(s), low battery, allowance 0 kg, one deployer per cluster | elements | 3200 | count | calculated, planning estimate | sim.delivery_relay | DEC-010 |
| scale_100_low_mass_kg | 100 cluster(s), low battery, allowance 0 kg, one deployer per cluster | margined mass | 75585.9248 | kg | calculated | sim.delivery_relay | DEC-010 |
| scale_100_low_fraction | 100 cluster(s), low battery, allowance 0 kg, one deployer per cluster | fraction of 100 t | 0.755859 | 1 | calculated | sim.delivery_relay | DEC-010 |
| scale_100_low_landings | 100 cluster(s), low battery, allowance 0 kg, one deployer per cluster | landings at 100 t | 1 | count | calculated | sim.delivery_relay | DEC-010 |
| scale_100_high_clusters | 100 cluster(s), high battery, allowance 500 kg, one deployer per cluster | clusters | 100 | count | planning estimate | sim.delivery_relay | DEC-010 |
| scale_100_high_elements | 100 cluster(s), high battery, allowance 500 kg, one deployer per cluster | elements | 3200 | count | calculated, planning estimate | sim.delivery_relay | DEC-010 |
| scale_100_high_mass_kg | 100 cluster(s), high battery, allowance 500 kg, one deployer per cluster | margined mass | 259352.8421 | kg | calculated | sim.delivery_relay | DEC-010 |
| scale_100_high_fraction | 100 cluster(s), high battery, allowance 500 kg, one deployer per cluster | fraction of 100 t | 2.593528 | 1 | calculated | sim.delivery_relay | DEC-010 |
| scale_100_high_landings | 100 cluster(s), high battery, allowance 500 kg, one deployer per cluster | landings at 100 t | 3 | count | calculated | sim.delivery_relay | DEC-010 |

## Consistency checks

Each check reads two module entry points. A failed check prevents this file from being written.

| Check | Left source | Left value | Right source | Right value | Status |
| --- | --- | --- | --- | --- | --- |
| p32_count_delivery_vs_pathfinder | sim.delivery_relay.N_ELEMENTS | 32 | sim.pathfinder_ref.P32 | 32 | pass |
| p32_count_parts_vs_dipole | sim.delivery_relay.N_CORE_X*N_CORE_Y+N_HALO | 32 | sim.dipole_regolith.p32_element_count | 32 | pass |
| p32_count_geometry_vs_emissions | sim.beamformer_cal.geometry.n_total | 32 | sim.emissions_budget.layout_counts.n_total | 32 | pass |
| p32_count_halo_vs_pathfinder | sim.halo_link.P32 | 32 | sim.pathfinder_ref.P32 | 32 | pass |
| p32_count_beamformer_config_vs_dipole | sim.beamformer_cal.P32 | 32 | sim.dipole_regolith.P32 | 32 | pass |
| core_count_delivery_vs_emissions | sim.delivery_relay.N_CORE_X*N_CORE_Y | 24 | sim.emissions_budget.layout_counts.n_core | 24 | pass |
| core_count_halo_vs_geometry | sim.halo_link.p32_core_row.n_core | 24 | sim.beamformer_cal.geometry.n_core | 24 | pass |
| halo_count_delivery_vs_geometry | sim.delivery_relay.N_HALO | 8 | sim.beamformer_cal.geometry.n_halo | 8 | pass |
| spacing_pathfinder_vs_emissions | sim.pathfinder_ref.SPACING_M | 17 | sim.emissions_budget.SPACING_M | 17 | pass |
| spacing_beamformer_vs_delivery | sim.beamformer_cal.SPACING_M | 17 | sim.delivery_relay.SPACING_M | 17 | pass |
| spacing_extent_vs_pathfinder | sim.beamformer_cal.geometry.core_extent_x/(nx-1) | 17 | sim.pathfinder_ref.SPACING_M | 17 | pass |
| spacing_emissions_distance_vs_pathfinder | sim.emissions_budget.distance.core_spacing | 17 | sim.pathfinder_ref.SPACING_M | 17 | pass |
| grating_vs_pathfinder_c_over_spacing | sim.beamformer_cal.grating_onset_hz | 17634850.470588 | sim.pathfinder_ref.C_M_S/SPACING_M | 17634850.470588 | pass |
| halo_radius_pathfinder_vs_delivery | sim.pathfinder_ref.P32.halo_radius_m | 500 | sim.delivery_relay.HALO_RADIUS_M | 500 | pass |
| halo_radius_emissions_vs_geometry | sim.emissions_budget.distance.halo_radius | 500 | sim.beamformer_cal.geometry.halo_radius_m | 500 | pass |
| halo_radius_halo_config_vs_delivery | sim.halo_link.P32.halo_radius_m | 500 | sim.delivery_relay.HALO_RADIUS_M | 500 | pass |
| night_hours_night_power_vs_pathfinder | sim.night_power_sizing.NIGHT_HOURS_EQUATORIAL | 354 | sim.pathfinder_ref.NIGHT_HOURS_EQUATORIAL | 354 | pass |
| night_hours_halo_vs_delivery | sim.halo_link.NIGHT_HOURS_EQUATORIAL | 354 | sim.delivery_relay.NIGHT_HOURS_EQUATORIAL | 354 | pass |
| night_hours_in_delivery_outage | sim.night_power_sizing.NIGHT_HOURS_EQUATORIAL in sim.delivery_relay.OUTAGE_HOURS | 1 | required | 1 | pass |
| night_hours_snapshot_default_vs_night_power | sim.halo_link.snapshot_volume_gb default hours | 354 | sim.night_power_sizing.NIGHT_HOURS_EQUATORIAL | 354 | pass |
| dump_pathfinder_vs_halo | sim.pathfinder_ref.DUMP_S | 60 | sim.halo_link.DUMP_S | 60 | pass |
| dump_pathfinder_vs_beamformer | sim.pathfinder_ref.DUMP_S | 60 | sim.beamformer_cal.DUMP_S | 60 | pass |
| dump_in_halo_drift_taus | sim.pathfinder_ref.DUMP_S in sim.halo_link.DRIFT_TAUS_S | 1 | required | 1 | pass |
| correlator_pathfinder_vs_delivery | sim.pathfinder_ref.correlator_mbit_s(P32) | 7.936000 | sim.delivery_relay.correlator_rate_mbit_s | 7.936000 | pass |
| correlator_beamformer_vs_pathfinder | sim.beamformer_cal.compute_summary.correlator_mbit_s | 7.936000 | sim.pathfinder_ref.correlator_mbit_s(P32) | 7.936000 | pass |
| cmac_beamformer_vs_pathfinder_constants | sim.beamformer_cal.compute_summary.cmac_per_s | 89280000000 | sim.pathfinder_ref N_baselines*N_pol*RF_BAND_HZ | 89280000000 | pass |
| power_low_pathfinder_vs_delivery | sim.pathfinder_ref.P32*W_LOW | 40 | sim.delivery_relay.BATTERY_LOW_W | 40 | pass |
| power_high_pathfinder_vs_delivery | sim.pathfinder_ref.P32*W_HIGH | 350 | sim.delivery_relay.BATTERY_HIGH_W | 350 | pass |
| power_low_halo_binding_vs_delivery | sim.halo_link.P32*W_LOW | 40 | sim.delivery_relay.BATTERY_LOW_W | 40 | pass |
| power_high_halo_binding_vs_delivery | sim.halo_link.P32*W_HIGH | 350 | sim.delivery_relay.BATTERY_HIGH_W | 350 | pass |
| core_power_low_halo_vs_pathfinder_core | sim.halo_link.p32_core_row.power_low_w | 30 | sim.pathfinder_ref.n_core*W_LOW | 30 | pass |
| battery_mass_low_night_power_vs_pathfinder | sim.night_power_sizing.storage_mass_kg(low) | 133.082707 | sim.pathfinder_ref.li_ion_mass_kg(low) | 133.082707 | pass |
| battery_mass_low_delivery_vs_pathfinder | sim.delivery_relay.battery_mass_kg(low) | 133.082707 | sim.pathfinder_ref.li_ion_mass_kg(low) | 133.082707 | pass |
| battery_mass_high_night_power_vs_delivery | sim.night_power_sizing.storage_mass_kg(high) | 1164.473684 | sim.delivery_relay.battery_mass_kg(high) | 1164.473684 | pass |
| baselines_geometry_vs_combinatorial | sim.beamformer_cal.geometry.n_total_baselines | 496 | N(N-1)/2 from sim.delivery_relay.N_ELEMENTS | 496 | pass |
| core_baselines_geometry_vs_combinatorial | sim.beamformer_cal.geometry.n_core_baselines | 276 | n_core(n_core-1)/2 | 276 | pass |
| redundancy_margin_vs_definition | sim.beamformer_cal.geometry.margin | 214 | n_core_baselines-(n_core+n_unique) | 214 | pass |
| a_eff_pathfinder_vs_dipole | sim.pathfinder_ref.A_EFF_M2 | 30 | sim.dipole_regolith.A_EFF_M2 | 30 | pass |
| fw_length_vs_e1 | sim.dipole_em_fullwave.LENGTH_M | 10 | sim.dipole_regolith.E1.length_m | 10 | pass |
| fw_radius_vs_dipole | sim.dipole_em_fullwave.RADIUS_M | 0.001000 | sim.dipole_regolith.WIRE_RADIUS_M | 0.001000 | pass |
| fw_eps_vs_dipole | sim.dipole_em_fullwave.baseline_stack.eps_r | 3 | sim.dipole_regolith.EPS_FARSIDE | 3 | pass |
| fw_tand_vs_dipole | sim.dipole_em_fullwave.baseline_stack.tan_d | 0.001667 | sim.dipole_regolith.TAN_D_BASELINE | 0.001667 | pass |
| fw_aeff_vs_pathfinder | sim.dipole_em_fullwave.A_EFF_M2 | 30 | sim.pathfinder_ref.A_EFF_M2 | 30 | pass |
| fw_c_vs_pathfinder | sim.dipole_em_fullwave.C_M_S | 299792458 | sim.pathfinder_ref.C_M_S | 299792458 | pass |
| fw_halfwave_vs_pathfinder_c | sim.dipole_em_fullwave.halfwave_hz | 14989622.900000 | sim.pathfinder_ref.C_M_S/(2 L) | 14989622.900000 | pass |
| fw_halfwave_vs_dipole_ideal | sim.dipole_em_fullwave.halfwave_hz | 14989622.900000 | sim.dipole_regolith.ideal_halfwave_hz(E1, n_eff=1) | 14989622.900000 | pass |
| fw_z51_hz_vs_pathfinder | sim.dipole_em_fullwave.study_frequencies_hz z=51 | 27315495.226308 | sim.pathfinder_ref.observed_frequency_hz(Z_EVAL) | 27315495.226308 | pass |
| fw_element_count_vs_pathfinder | sim.dipole_em_fullwave.p32_element_count | 32 | sim.pathfinder_ref.P32 | 32 | pass |
| fw_tmoon_vs_dipole | sim.dipole_em_fullwave.T_MOON_K | 100 | sim.dipole_regolith.T_MOON_K | 100 | pass |
| fw_receiver_r_vs_dipole | sim.dipole_em_fullwave.receiver_impedance(z=51) real | 0.027713 | sim.dipole_regolith.receiver_impedance(z=51) real | 0.027713 | pass |
| fw_receiver_x_vs_dipole | sim.dipole_em_fullwave.receiver_impedance(z=51) imag | -166.472690 | sim.dipole_regolith.receiver_impedance(z=51) imag | -166.472690 | pass |
| voltage_halo_vs_pathfinder | sim.halo_link.raw_voltage_mbit_s | 720 | sim.pathfinder_ref.voltage_element_mbit_s | 720 | pass |
| voltage_beamformer_vs_halo | sim.beamformer_cal.compute_summary.voltage_element_mbit_s | 720 | sim.halo_link.raw_voltage_mbit_s | 720 | pass |
| reverse_n_core_vs_delivery | sim.halo_link.reverse_L0.n_core | 24 | sim.delivery_relay.N_CORE_X*N_CORE_Y | 24 | pass |
| reverse_rate_vs_function | sim.halo_link.reverse_L0.broadcast_mbit_s | 17280 | sim.halo_link.reverse_broadcast_mbit_s(delivery n_core, raw) | 17280 | pass |
| snapshot_duty_rate_vs_function | sim.halo_link.snapshot_L0.average_return_mbit_s | 7.200000 | sim.halo_link.average_return_mbit_s(raw, min duty) | 7.200000 | pass |
| snapshot_noise_vs_function | sim.halo_link.snapshot_L0.noise_factor | 10 | sim.halo_link.noise_factor(min duty) | 10 | pass |
| relay_gb_bytes_vs_delivery | sim.relay_orbit.GB_BYTES | 1000000000 | sim.delivery_relay.GB_BYTES | 1000000000 | pass |
| relay_gb_bytes_vs_volume_formula | sim.relay_orbit.GB_BYTES | 1000000000 | 1e6*3600/8/sim.delivery_relay.volume_gb(1 Mbit/s, 1 h) | 1000000000 | pass |
| relay_night_hours_vs_delivery | sim.relay_orbit.NIGHT_HOURS_EQUATORIAL | 354 | sim.delivery_relay.NIGHT_HOURS_EQUATORIAL | 354 | pass |
| relay_baseline_mask_deg | sim.relay_orbit.BASELINE_MASK_DEG | 10 | 10 deg planning-estimate elevation mask | 10 | pass |
| clock_drift_halo_vs_beamformer_row | sim.halo_link.phase_drift_deg(dump, NU_TIMING_HZ) | 10.800000 | sim.beamformer_cal.clock.end_phase_deg | 10.800000 | pass |
| coherence_limit_halo_vs_beamformer | sim.halo_link.coherence_tau_limit_s | 63.983783 | sim.beamformer_cal.compute_summary.tau_limit_s | 63.983783 | pass |
| clock_drift_beamformer_binding_vs_halo | sim.beamformer_cal.phase_drift_deg(dump, NU_TIMING_HZ, beamformer ALLAN_DEVIATION) | 10.800000 | sim.halo_link.phase_drift_deg(dump, NU_TIMING_HZ) | 10.800000 | pass |
| volume_24h_delivery_vs_pathfinder | sim.delivery_relay.volume_24h_gb | 85.708800 | sim.pathfinder_ref.gb_per_24h(P32) | 85.708800 | pass |
| volume_night_mixed_sources_vs_delivery | volume_gb(pathfinder rate, night_power hours) | 1264.204800 | sim.delivery_relay.night_volume_gb | 1264.204800 | pass |
| baselines_pathfinder_row_vs_geometry | sim.pathfinder_ref.P32.n_baselines | 496 | sim.beamformer_cal.geometry.n_total_baselines | 496 | pass |
| unique_core_pathfinder_vs_geometry | sim.pathfinder_ref.P32.n_unique_core | 38 | sim.beamformer_cal.geometry.n_unique_core | 38 | pass |
| margin_pathfinder_vs_geometry | sim.pathfinder_ref.P32.redundancy_margin | 214 | sim.beamformer_cal.geometry.margin | 214 | pass |
| power_low_pathfinder_row_vs_delivery | sim.pathfinder_ref.P32.power_total_low_w | 40 | sim.delivery_relay.BATTERY_LOW_W | 40 | pass |
| power_high_pathfinder_row_vs_delivery | sim.pathfinder_ref.P32.power_total_high_w | 350 | sim.delivery_relay.BATTERY_HIGH_W | 350 | pass |
| mass_low_pathfinder_row_vs_delivery | sim.pathfinder_ref.P32.mass_total_low_kg | 133.082707 | sim.delivery_relay.battery_mass_kg(low) | 133.082707 | pass |
| mass_high_pathfinder_row_vs_delivery | sim.pathfinder_ref.P32.mass_total_high_kg | 1164.473684 | sim.delivery_relay.battery_mass_kg(high) | 1164.473684 | pass |
| rate_pathfinder_row_vs_delivery | sim.pathfinder_ref.P32.rate_mbit_s | 7.936000 | sim.delivery_relay.correlator_rate_mbit_s | 7.936000 | pass |
| gb24_pathfinder_row_vs_delivery | sim.pathfinder_ref.P32.gb_per_24h | 85.708800 | sim.delivery_relay.volume_24h_gb | 85.708800 | pass |
| placeholder_rms_dipole_vs_pathfinder | sim.dipole_regolith.E1.ds_placeholder_mjy | 11.039700 | sim.pathfinder_ref.P32.ds_mjy | 11.039700 | pass |
| dipole_30mhz_sky_area_equals_eta1 | sim.dipole_regolith.a_match_sky_lower_m2 at 30 MHz | 2.855578 | sim.dipole_regolith.a_del_eta1_lower_m2 at 30 MHz | 2.855578 | pass |
| e1_baseline_rows_unflagged | E1 eps_r=3 rows flagged | 0 | required | 0 | pass |
| dipole_noise_regime_single_transition | E1 sky-noise flag transitions | 1 | required | 1 | pass |
| core_attenuation_far_field | core-spacing dipole rows flagged near field | 0 | required | 0 | pass |
| halo_attenuation_far_field | halo-radius dipole rows flagged near field | 0 | required | 0 | pass |
| neighbor_sum_matches_row_delta | max \|A_req(N=4)-A_req(N=1)-sum_factor_db\| | 0 | required | 0 | pass |
| feedthrough_remainder_vs_row | sim.emissions_budget.remaining_enclosure_db(min N=4, max IL) | 1.755649 | budget row remain_db at that feedthrough | 1.755649 | pass |
| cluster_mass_one_low_vs_mass_case | sim.delivery_relay.cluster_mass_kg(1, low, min allowance) | 755.859248 | sim.delivery_relay.mass_cases low | 755.859248 | pass |
| cluster_mass_one_high_vs_mass_case | sim.delivery_relay.cluster_mass_kg(1, high, max allowance) | 2593.528421 | sim.delivery_relay.mass_cases high | 2593.528421 | pass |
| scale_10_low_vs_cluster_mass | sim.delivery_relay.scale_rows 10 low | 7558.592481 | sim.delivery_relay.cluster_mass_kg | 7558.592481 | pass |
| scale_10_high_vs_cluster_mass | sim.delivery_relay.scale_rows 10 high | 25935.284211 | sim.delivery_relay.cluster_mass_kg | 25935.284211 | pass |
| scale_100_low_vs_cluster_mass | sim.delivery_relay.scale_rows 100 low | 75585.924812 | sim.delivery_relay.cluster_mass_kg | 75585.924812 | pass |
| scale_100_high_vs_cluster_mass | sim.delivery_relay.scale_rows 100 high | 259352.842105 | sim.delivery_relay.cluster_mass_kg | 259352.842105 | pass |
| traverse_hours_vs_function | sim.delivery_relay.timing baseline hours | 28.183685 | sim.delivery_relay.traverse_hours(baseline, first planning speed) | 28.183685 | pass |
| placement_stops_vs_timing | sim.delivery_relay.timing.stop_hours | 32 | sim.delivery_relay.placement_stop_hours | 32 | pass |
| burst_0.85_vs_function | sim.delivery_relay.burst_rows | 9.336471 | sim.delivery_relay.burst_mbit_s | 9.336471 | pass |
| burst_0.05_vs_function | sim.delivery_relay.burst_rows | 158.720000 | sim.delivery_relay.burst_mbit_s | 158.720000 | pass |
| ranking_has_five_sites | sim.adopted_ranking kept-site count is at least 5 | 1 | required | 1 | pass |
| ranking_top_is_kept_order | sim.adopted_ranking rank 1 | 1 | required | 1 | pass |
| fw_e1_area_30_vs_dipole | sim.dipole_em_fullwave.comparison_anchors area at 30 MHz | 2.855578 | sim.dipole_regolith.a_match_sky_lower_m2 at 30 MHz | 2.855578 | pass |
| fw_e1_rms_z51_vs_dipole | sim.dipole_em_fullwave.comparison_anchors E1 rms at z=51 | 64.792379 | sim.dipole_regolith.ds_highz_eta1_lower_mjy at z=51 | 64.792379 | pass |
| fw_placeholder_rms_vs_pathfinder | sim.dipole_em_fullwave.comparison_anchors placeholder rms | 11.039700 | sim.pathfinder_ref.P32.ds_mjy | 11.039700 | pass |
| fw_z51_15_passive | sim.dipole_em_fullwave.baseline_point N=15 R>0 and 0<f_sky<1 | 1 | required | 1 | pass |
| fw_z51_25_passive | sim.dipole_em_fullwave.baseline_point N=25 R>0 and 0<f_sky<1 | 1 | required | 1 | pass |
| fw_z51_35_passive | sim.dipole_em_fullwave.baseline_point N=35 R>0 and 0<f_sky<1 | 1 | required | 1 | pass |
| fw_two_layer_frequency_vs_pathfinder | sim.dipole_em_fullwave.two_layer_rms_span frequency | 27315495.226308 | sim.pathfinder_ref.observed_frequency_hz(Z_EVAL) | 27315495.226308 | pass |
| fw_two_layer_frequency_pair | sim.dipole_em_fullwave.two_layer_rms_span maximum-rms case frequency | 27315495.226308 | sim.dipole_em_fullwave.two_layer_rms_span minimum-rms case frequency | 27315495.226308 | pass |
| relay_rate_vs_delivery | sim.relay_orbit.study.rate_mbit_s | 7.936000 | sim.delivery_relay.correlator_rate_mbit_s | 7.936000 | pass |
| relay_coverage_has_positive_duty | sim.relay_orbit.coverage rows with duty > 0 exist | 1 | required | 1 | pass |
| relay_burst_identity_vs_delivery | sim.relay_orbit.coverage rows with burst = rate/duty | 144 | sim.relay_orbit.coverage row count | 144 | pass |
| relay_gap_buffer_vs_volume_gb | sim.relay_orbit.coverage rows with gap buffer = volume_gb(rate, blackout_h) | 144 | sim.relay_orbit.coverage row count | 144 | pass |
| relay_burst_tsiolkovsky_north_vs_delivery | sim.relay_orbit.coverage TSIOLKOVSKY l2_halo_north mask 10 burst_mbit_s | 9.616577 | sim.delivery_relay.burst_mbit_s(P32 rate, site duty) | 9.616577 | pass |
| relay_gap_tsiolkovsky_south_vs_volume | sim.relay_orbit.coverage TSIOLKOVSKY l2_halo_south mask 10 buffer_gap_gb | 167.557388 | sim.delivery_relay.volume_gb(P32 rate, blackout_h) | 167.557388 | pass |
| relay_adopted_site_count | sim.relay_orbit non-reference site count | 3 | DEC-003 top-three count | 3 | pass |
| relay_top3_ids_vs_ranking | sim.relay_orbit non-reference site_ids | ISAEV,MARE_MOSCOVIENSE,TSIOLKOVSKY | sim.adopted_ranking top three site_ids | ISAEV,MARE_MOSCOVIENSE,TSIOLKOVSKY | pass |
| relay_top3_ids_are_dec003 | sim.adopted_ranking top three site_ids | ISAEV,MARE_MOSCOVIENSE,TSIOLKOVSKY | DEC-003 Isaev, Mare Moscoviense, Tsiolkovsky | ISAEV,MARE_MOSCOVIENSE,TSIOLKOVSKY | pass |
| relay_lat_isaev_vs_ranking | sim.relay_orbit.sites ISAEV lat_deg | -17.500000 | sim.adopted_ranking ISAEV lat_deg | -17.500000 | pass |
| relay_lon_isaev_vs_ranking | sim.relay_orbit.sites ISAEV lon_deg | 147.900000 | sim.adopted_ranking ISAEV lon_deg | 147.900000 | pass |
| relay_lat_mare_moscoviense_vs_ranking | sim.relay_orbit.sites MARE_MOSCOVIENSE lat_deg | 27.700000 | sim.adopted_ranking MARE_MOSCOVIENSE lat_deg | 27.700000 | pass |
| relay_lon_mare_moscoviense_vs_ranking | sim.relay_orbit.sites MARE_MOSCOVIENSE lon_deg | 151.600000 | sim.adopted_ranking MARE_MOSCOVIENSE lon_deg | 151.600000 | pass |
| relay_lat_tsiolkovsky_vs_ranking | sim.relay_orbit.sites TSIOLKOVSKY lat_deg | -22.300000 | sim.adopted_ranking TSIOLKOVSKY lat_deg | -22.300000 | pass |
| relay_lon_tsiolkovsky_vs_ranking | sim.relay_orbit.sites TSIOLKOVSKY lon_deg | 128.800000 | sim.adopted_ranking TSIOLKOVSKY lon_deg | 128.800000 | pass |
| relay_sanity_count | sim.relay_orbit.sanity count | 7 | expected geometry sanity count | 7 | pass |
| relay_sanity_names | sim.relay_orbit.sanity names | kepler_residual,horizon_gamma,l2_axis_elevation,l2_axis_earth_block,spherical_cap,mask_monotonicity,constellation_monotonicity | expected geometry sanity names | kepler_residual,horizon_gamma,l2_axis_elevation,l2_axis_earth_block,spherical_cap,mask_monotonicity,constellation_monotonicity | pass |
| relay_sanity_passed | sim.relay_orbit.sanity passed count | 7 | sim.relay_orbit.sanity count | 7 | pass |
