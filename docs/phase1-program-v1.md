# Phase-1 program v1

Funding brief for the lunar far-side 21 cm pathfinder. Every number below is labeled measured, calculated, planning estimate, or published. A statement may carry more than one label when both apply. No cost, schedule, mass, or measurement has been added beyond the decision log and the simulation modules. Where a figure was not found, the text says so.

## 1. Executive summary

The science target is the redshifted 21 cm signal from the Cosmic Dark Ages (measured rest-frame HI transition). DEC-001 (accepted) adopts a modular, Earth-built, pathfinder-first architecture and defers full ISRU manufacturing and an initial dispersal of about 500,000 probes (planning estimate, reference concept). Starship-class cargo is assumed available in 2028 and after (planning estimate, DEC-001). That date is not a project schedule.

P32 is the Phase-1 reference (DEC-005, decision point, [issue #4](https://github.com/PixnBits/lunar-21cm-array/issues/4)). The layout is a 24-element wired core on a 6 by 4 grid at 17 m plus 8 wireless halo elements on a 500 m ring (planning estimates). The cluster has 32 elements and, on the published 100 t cargo target, one landing in both battery cases (element count calculated from the layout; landing count calculated). Under the Phase-1 assumptions, P32 is the analytical design candidate intended to be calibrated, shielded, powered through one equatorial night, placed, and returned through a relay. These capabilities are design objectives, analytically assessed under those assumptions and pending hardware verification in the 2027 test program (Section 5). Open gaps remain (Section 6): four neighbors leave 1.756 dB of shielding unmet (calculated), no pathfinder night-power budget is defined, halo power is undecided, and geometric far-side site contact duty is calculated in docs/relay-orbit-v1.md (PR #19), while measured contact, RF link margin, and crater-rim terrain masking remain open (DEC-010, issue #13). No project hardware has been measured. Dark Ages power-spectrum detection is out of scope for P32. D2n/D2s, thermal noise over the power-spectrum signal at z = 51, k = 0.1 Mpc^-1, 10 MHz, and 1000 h, is 1.290e5 (calculated). Published power-spectrum concepts are a minimum near 50,000 dipoles and 0.3 km^2 in the core (calculated, published) or of order 10^6 antennas (planning estimate, published).

What one cluster can retire is the engineering risk in front of that megarray: a redundant-core calibration demonstration at deployer scale, in-band self-interference, survival across the night, and delivery of a single cluster. What it cannot retire is the power-spectrum detection itself, or the imaging and calibration performance of many clusters working together. Unknown-position chromatic leakage is not retired by that demonstration. Inter-cluster sensitivity and the compact-core correlator rate are calculated in docs/intercluster-scaling-v1.md (PR #21) and in the Inter-cluster scaling ledger (calculated). Inter-cluster calibration remains unmodeled. Foreground wedge and horizon-limit loss are calculated in the Foreground wedge and Calibration smoothing ledgers. Mutual coupling, topography, and inter-cluster backhaul mass remain unmodeled.

Chromatic leakage from an unknown core position is the lead program risk. Cost-limited allowances at SNR = 1 (planning estimate) are 1.053e-7 m to 1.682e-5 m (calculated); cost-limited SNR = 5 (planning estimate) and the unsmoothed conservative grid reach 4.704e-8 m and 4.910e-9 m, below 1e-7 m (calculated). The largest allowance, 1.682e-5 m (calculated), is below every reference placement length, the shortest of which is the published HERA low level of 0.004000 m, so calibration must determine the actual antenna positions, or a stronger calibration constraint is required. A joint solve of element positions and degree-1 log-gains removes the dependence on placement accuracy for this sky: at epsilon = 0 it recovers a 0.200000 m start to 3.554e-14 m through 1.845e-13 m (calculated). It needs a sky model whose fractional error is at most 0 at 5.000000 MHz, 1.000e-7 at 17.000000 MHz, and 1.000e-6 at 27.315495 MHz and 50.000000 MHz on the horizon SNR = 1 allowance at 0.050000 m (calculated). The stricter four-budget tolerance is 0, 1.000e-8, 1.000e-7, and 1.000e-7 at those frequencies (calculated). The epsilon grid is decade-spaced, so these tolerances are resolved only to within a decade (calculated). The per-band Cramér-Rao bound meets the PR #25 allowance at 27.315495 MHz at 1000 h, and at 17.000000 MHz and 50.000000 MHz at 10000 h, and does not meet it at 5.000000 MHz (calculated). The joint multi-band bound shares positions across the four clocks and is 1.348e-6 m at 1000 h and 4.263e-7 m at 10000 h (calculated). That bound meets the allowance at 17.000000 MHz and at 50.000000 MHz at 1000 h, which the per-band bound does not, and it still does not meet the allowance at 5.000000 MHz at 1000 h or at 10000 h (calculated). The joint figure is a Cramér-Rao bound for that shared-position model, not a demonstrated solver result. DEC-011 is accepted by N Oliver on 2026-12-31 as a reversible decision-point baseline with reliance gated. Sky-model fidelity is the calibration risk. The DEC-010 placement tolerance is not relaxed until a shared-position multi-band solver is demonstrated and the sky-model sensitivity is re-quantified. 5 MHz does not close.

The shared-position study is the current record of that reliance (docs/position-cal-multiband-v1.md, Headline, 5 MHz, and Gate 4; Shared-position multi-band calibration ledger). Gate 1 is demonstrated: MC/CRLB is 8.593e-1 at 1000 h and 9.469e-1 at 10000 h (calculated; 1000 h and 10000 h are planning estimates). Gate 2 has a first realisation, a 113-pixel diffuse Galactic sky plus a global-HI monopole, with spectral index, curvature, and free-free absorption (calculated pixel count). It is not a HEALPix realisation of the Guzmán, Dowell, or Cong maps, it is not polarised, and it does not rotate with LST. Several parameters are planning estimates. The sky-model sweep moves the joint CRLB by a few percent (calculated; docs/position-cal-multiband-v1.md, Sky model). Gate 3 is met by N Oliver's 2027-01-01 explicit acceptance that the PR #25 conservative allowance (1.053e-7 m, calculated) is not met at 5 MHz on the present grid. The numerical allowance is not met. At 5 MHz the Monte Carlo RMS is 1.313e-6 m at 1000 h and 4.577e-7 m at 10000 h, against the PR #25 allowance of 1.053e-7 m (calculated; docs/cal-smoothing-v1.md, Conservative allowances). The diffuse-sky joint CRLB is 1.528e-6 m at 1000 h and 4.833e-7 m at 10000 h (calculated), distinct from the legacy-sky joint bound above. Closing the allowance takes 2.107e5 h on the joint CRLB or 1.556e5 h on the Monte Carlo residual (calculated extrapolations). Longer integration and a tighter sky model remain computable mitigations; neither is selected as the baseline. Higher bands must still meet their allowances. At 17 MHz and 1000 h the headline position flag is meets (not robust). At 17 MHz and 27.315495 MHz the noiseless shared solve at epsilon = 2.000e-7 and sigma = 0.050000 m (planning estimate) gives conservative horizon leakage 7.870e-1 and 5.277e-2 (calculated). The noisy Monte Carlo horizon leakage at 1000 h is 2.113e1 and 2.312e0, and the CRLB-sized prediction that refits degree-1 gains is 2.019e1 and 2.165e0 (calculated; ratios 1.047e0 and 1.068e0). Thermal noise in the gain refit, not the position residual, dominates those leakage misses. The gain-noise budget is results/gain_noise_budget_v1.csv (PR #39). DEC-013 is Proposed; none of cross-band slope sharing, catalogue scale, or a 64-element core is the baseline. Gate 2 is a first realisation only, and DEC-013 is pending. Gate 4 uses the factor 3.000000 (planning estimate) and does not fire at 1000 h or at 10000 h. DEC-010 is not relaxed. Issue #28 stays open.

The 354 h figure is the published equatorial night used to size storage (DEC-004). DEC-010 also uses that length as the deployment-time comparison window. It is not a measured traverse and it is not a separate lunar-day claim. Usable-basis lithium-ion storage is 3.327068 kg/W (calculated). One MMRTG mass crosses that storage at 13.53 W (calculated). The wired-core baseline remains solar photovoltaic generation plus lithium-ion because of availability, launch authorization, and flight heritage, not because it is the lighter option (DEC-004). Halo power is undecided.

DEC-012 Variant A is the ranking of record: Pauli, Mare Moscoviense, and Isaev lead, with FoMs 0.903041, 0.838591, and 0.825024 (calculated; ledger rows v3a_rank_1_fom, v3a_rank_2_fom, and v3a_rank_3_fom, read from `results/site_fom_v3.csv`). Variant B is a sensitivity case. Issue #30 stays open. The access term measures whether the ~60 m pixels (one pixel 59.2253 m at the equator, calculated) inside the disk are tilted and planar. It does not certify a boulder-free landing. Higher-resolution local DEMs (LROC NAC stereo or equivalent) are the next product for Pauli, Mare Moscoviense, and Isaev (docs/site-ranking-v3.md). No public lander specification is used. The DEC-003 screen's five leading sites remain in the ledger as the superseded ranking. The published source spelling of the second of those five is Mare Muscoviense. DEC-002 prose uses Mare Moscoviense. Scores are in the ledger.

No project cost is computed. Costs and schedules for the 2027 work are not found / not yet costed. The year 2027 is the DEC-001 planning estimate for the ground program, not a funded schedule. Any test that powers an RF or optical transmitter, a power rig, or moving or heating hardware requires Nick's explicit go. Computational Package 1 is complete. Packages 2-6 remain gated on Nick's explicit hardware go. DEC-008 and issue #10 remain open pending Package 3 measurement. The DEC-005 30 m^2 placeholder is unchanged.

## 2. Unified P32 baseline

The text in this section is `results/phase1_summary_v1.md`, copied byte for byte from `python3 -m sim.phase1_summary`. Classes sit in the Class column. Consistency checks were run before the file was written.

# Phase-1 summary v1

Deterministic ledger from `python3 -m sim.phase1_summary`. Site ranking v3 rows are read from `results/site_fom_v3.csv`. Shared-position multi-band rows are read from `results/position_cal_multiband_v1.csv`. Gain-solution noise rows are read from `results/gain_noise_budget_v1.csv`. Other values come from the simulation modules and are not copied from committed result files. Classes are measured, calculated, planning estimate, or published. A row may list more than one class when both apply.

The 354 h figure is the published equatorial lunar-night duration used for storage sizing. DEC-010 also uses that length as the deployment-time comparison window.

## Sites

Top five sites of the superseded DEC-003 ranking, in adopted rank order. DEC-012 Variant A is the ranking of record and is in Site ranking v3. FoM is calculated. The published source name is the FarView table spelling.

| ID | Item | Quantity | Value | Unit | Class | Module | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| site_rank_1_id | superseded DEC-003 rank 1 | site_id | ISAEV | 1 | published | sim.adopted_ranking | DEC-003 |
| site_rank_1_name | superseded DEC-003 rank 1 | published source name | Isaev | 1 | published | data/candidate_sources_v1.csv | DEC-002 |
| site_rank_1_fom | superseded DEC-003 rank 1 ISAEV | adopted FoM | 0.814013 | 1 | calculated | sim.adopted_ranking | DEC-003 |
| site_rank_2_id | superseded DEC-003 rank 2 | site_id | MARE_MOSCOVIENSE | 1 | published | sim.adopted_ranking | DEC-003 |
| site_rank_2_name | superseded DEC-003 rank 2 | published source name | Mare Muscoviense | 1 | published | data/candidate_sources_v1.csv | DEC-002 |
| site_rank_2_fom | superseded DEC-003 rank 2 MARE_MOSCOVIENSE | adopted FoM | 0.808113 | 1 | calculated | sim.adopted_ranking | DEC-003 |
| site_rank_3_id | superseded DEC-003 rank 3 | site_id | TSIOLKOVSKY | 1 | published | sim.adopted_ranking | DEC-003 |
| site_rank_3_name | superseded DEC-003 rank 3 | published source name | Tsiolkovsky | 1 | published | data/candidate_sources_v1.csv | DEC-002 |
| site_rank_3_fom | superseded DEC-003 rank 3 TSIOLKOVSKY | adopted FoM | 0.802917 | 1 | calculated | sim.adopted_ranking | DEC-003 |
| site_rank_4_id | superseded DEC-003 rank 4 | site_id | THOMSON_MARE_INGENII | 1 | published | sim.adopted_ranking | DEC-003 |
| site_rank_4_name | superseded DEC-003 rank 4 | published source name | Thomson/Mare Ingenii | 1 | published | data/candidate_sources_v1.csv | DEC-002 |
| site_rank_4_fom | superseded DEC-003 rank 4 THOMSON_MARE_INGENII | adopted FoM | 0.773004 | 1 | calculated | sim.adopted_ranking | DEC-003 |
| site_rank_5_id | superseded DEC-003 rank 5 | site_id | LEIBNITZ | 1 | published | sim.adopted_ranking | DEC-003 |
| site_rank_5_name | superseded DEC-003 rank 5 | published source name | Leibnitz | 1 | published | data/candidate_sources_v1.csv | DEC-002 |
| site_rank_5_fom | superseded DEC-003 rank 5 LEIBNITZ | adopted FoM | 0.755688 | 1 | calculated | sim.adopted_ranking | DEC-003 |

## Site ranking v3

Variant A is the DEC-012 ranking of record, read from results/site_fom_v3.csv. Variant B is a sensitivity case and is not a ranking. The centred disk and the 5 km diagnostic stay comparison columns. The access term measures whether the ~60 m pixels (one pixel 59.2253 m at the equator, calculated) inside the disk are tilted and planar. It does not certify a boulder-free landing. Higher-resolution local DEMs (LROC NAC stereo or equivalent) are the natural next product for the top-ranked sites Pauli, Mare Moscoviense, and Isaev. No public lander specification is used. The 5, 10, and 15 deg slope-limit sweep stays a sensitivity study. The magnetic column is reported at weight 0. The DEC-003 rows in Sites are the superseded ranking.

| ID | Item | Quantity | Value | Unit | Class | Module | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| v3a_rank_1_id | variant A rank 1, ranking of record | site_id | PAULI | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3a_rank_1_fom | variant A rank 1 PAULI, ranking of record | variant A FoM | 0.903041 | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3a_rank_2_id | variant A rank 2, ranking of record | site_id | MARE_MOSCOVIENSE | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3a_rank_2_fom | variant A rank 2 MARE_MOSCOVIENSE, ranking of record | variant A FoM | 0.838591 | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3a_rank_3_id | variant A rank 3, ranking of record | site_id | ISAEV | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3a_rank_3_fom | variant A rank 3 ISAEV, ranking of record | variant A FoM | 0.825024 | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3a_rank_4_id | variant A rank 4, ranking of record | site_id | THOMSON_MARE_INGENII | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3a_rank_4_fom | variant A rank 4 THOMSON_MARE_INGENII, ranking of record | variant A FoM | 0.819425 | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3a_rank_5_id | variant A rank 5, ranking of record | site_id | LEIBNITZ | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3a_rank_5_fom | variant A rank 5 LEIBNITZ, ranking of record | variant A FoM | 0.818818 | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3a_rank_6_id | variant A rank 6, ranking of record | site_id | TSIOLKOVSKY | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3a_rank_6_fom | variant A rank 6 TSIOLKOVSKY, ranking of record | variant A FoM | 0.812506 | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3a_rank_7_id | variant A rank 7, ranking of record | site_id | VON_KARMAN | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3a_rank_7_fom | variant A rank 7 VON_KARMAN, ranking of record | variant A FoM | 0.763232 | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3a_rank_8_id | variant A rank 8, ranking of record | site_id | VAN_DE_GRAAFF | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3a_rank_8_fom | variant A rank 8 VAN_DE_GRAAFF, ranking of record | variant A FoM | 0.759643 | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3a_rank_9_id | variant A rank 9, ranking of record | site_id | LACUS_LUXURIAE | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3a_rank_9_fom | variant A rank 9 LACUS_LUXURIAE, ranking of record | variant A FoM | 0.709637 | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3a_rank_10_id | variant A rank 10, ranking of record | site_id | KOHLSCHUTTER | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3a_rank_10_fom | variant A rank 10 KOHLSCHUTTER, ranking of record | variant A FoM | 0.659697 | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3a_rank_11_id | variant A rank 11, ranking of record | site_id | CROCCO | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3a_rank_11_fom | variant A rank 11 CROCCO, ranking of record | variant A FoM | 0.642449 | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3a_rank_12_id | variant A rank 12, ranking of record | site_id | SOUTHERN_APOLLO | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3a_rank_12_fom | variant A rank 12 SOUTHERN_APOLLO, ranking of record | variant A FoM | 0.631181 | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3a_rank_13_id | variant A rank 13, ranking of record | site_id | UNNAMED_SMALL_CRATER | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3a_rank_13_fom | variant A rank 13 UNNAMED_SMALL_CRATER, ranking of record | variant A FoM | 0.255028 | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3a_order | variant A order, ranking of record | site_id sequence | PAULI,MARE_MOSCOVIENSE,ISAEV,THOMSON_MARE_INGENII,LEIBNITZ,TSIOLKOVSKY,VON_KARMAN,VAN_DE_GRAAFF,LACUS_LUXURIAE,KOHLSCHUTTER,CROCCO,SOUTHERN_APOLLO,UNNAMED_SMALL_CRATER | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3b_rank_1_id | variant B rank 1, sensitivity | site_id | PAULI | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3b_rank_1_fom | variant B rank 1 PAULI, sensitivity | variant B FoM | 0.828981 | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3b_rank_2_id | variant B rank 2, sensitivity | site_id | MARE_MOSCOVIENSE | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3b_rank_2_fom | variant B rank 2 MARE_MOSCOVIENSE, sensitivity | variant B FoM | 0.823352 | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3b_rank_3_id | variant B rank 3, sensitivity | site_id | ISAEV | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3b_rank_3_fom | variant B rank 3 ISAEV, sensitivity | variant B FoM | 0.819518 | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3b_rank_4_id | variant B rank 4, sensitivity | site_id | TSIOLKOVSKY | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3b_rank_4_fom | variant B rank 4 TSIOLKOVSKY, sensitivity | variant B FoM | 0.807711 | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3b_rank_5_id | variant B rank 5, sensitivity | site_id | THOMSON_MARE_INGENII | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3b_rank_5_fom | variant B rank 5 THOMSON_MARE_INGENII, sensitivity | variant B FoM | 0.796215 | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3b_rank_6_id | variant B rank 6, sensitivity | site_id | LEIBNITZ | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3b_rank_6_fom | variant B rank 6 LEIBNITZ, sensitivity | variant B FoM | 0.787253 | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3b_rank_7_id | variant B rank 7, sensitivity | site_id | VAN_DE_GRAAFF | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3b_rank_7_fom | variant B rank 7 VAN_DE_GRAAFF, sensitivity | variant B FoM | 0.749367 | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3b_rank_8_id | variant B rank 8, sensitivity | site_id | VON_KARMAN | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3b_rank_8_fom | variant B rank 8 VON_KARMAN, sensitivity | variant B FoM | 0.715533 | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3b_rank_9_id | variant B rank 9, sensitivity | site_id | LACUS_LUXURIAE | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3b_rank_9_fom | variant B rank 9 LACUS_LUXURIAE, sensitivity | variant B FoM | 0.713552 | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3b_rank_10_id | variant B rank 10, sensitivity | site_id | KOHLSCHUTTER | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3b_rank_10_fom | variant B rank 10 KOHLSCHUTTER, sensitivity | variant B FoM | 0.668813 | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3b_rank_11_id | variant B rank 11, sensitivity | site_id | SOUTHERN_APOLLO | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3b_rank_11_fom | variant B rank 11 SOUTHERN_APOLLO, sensitivity | variant B FoM | 0.598976 | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3b_rank_12_id | variant B rank 12, sensitivity | site_id | CROCCO | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3b_rank_12_fom | variant B rank 12 CROCCO, sensitivity | variant B FoM | 0.582608 | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3b_rank_13_id | variant B rank 13, sensitivity | site_id | UNNAMED_SMALL_CRATER | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3b_rank_13_fom | variant B rank 13 UNNAMED_SMALL_CRATER, sensitivity | variant B FoM | 0.250664 | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3b_order | variant B order, sensitivity | site_id sequence | PAULI,MARE_MOSCOVIENSE,ISAEV,TSIOLKOVSKY,THOMSON_MARE_INGENII,LEIBNITZ,VAN_DE_GRAAFF,VON_KARMAN,LACUS_LUXURIAE,KOHLSCHUTTER,SOUTHERN_APOLLO,CROCCO,UNNAMED_SMALL_CRATER | 1 | calculated | sim.site_fom_v3 | DEC-012 |
| v3_equator_m_per_px | one SLDEM2015 pixel at the equator; access does not certify a boulder-free landing | ground spacing | 59.2253 | m | calculated | sim.site_fom_v3 | DEC-012 |
| v3_magnetic_weight | reported magnetic column | weight | 0 | 1 | calculated | sim.site_fom_v3 | DEC-012 |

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

Linear replication of one cluster for delivered mass, landing count, and element headcount. Inter-cluster sensitivity and the compact-core correlator rate are in the Inter-cluster scaling section (calculated). Foreground-wedge compact-core horizon-avoidance cluster counts are in the Foreground wedge section (calculated). Inter-cluster calibration remains unmodeled. Mutual coupling, topography, and inter-cluster backhaul mass remain unmodeled.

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

## Inter-cluster scaling

Core-only thermal-noise thresholds for copied P32 clusters, from sim.intercluster_scaling (calculated). D2n follows Koopmans et al. 2015 eq. 5.1 as implemented in sim.pathfinder_ref, at z = 51, k = 0.1 Mpc^-1, and 10 MHz. SNR = 1 is D2n/D2s <= 1. SNR = 5 is D2n/D2s <= 0.2. D2s = 0.44 mK^2 (calculated, published). Halo elements are in the element total and the correlator and are left out of D2n. Coherent visibility stacking and the full coherent compact core share one integer N_c, the same element total, and the same Starship landing counts (calculated). The ledger lists that shared row once. A consistency check requires the two architectures to match. Incoherent averaging of separate power spectra is the comparison row set. Its noise falls as 1/sqrt(N_c). The other two laws fall as 1/N_c (calculated). Cluster counts, element counts, and landing counts are exact integers. 1000 h is the pathfinder integration (planning estimate, published). 5000 h and 10000 h are planning estimates. Landings use the DEC-010 per-cluster mass model and the published 100 t capacity (count calculated). At N_c = 1, the DEC-005 placeholder, and 1000 h, D2n/D2s is 1.290e5 (calculated), equal to the P32 value from sim.pathfinder_ref. Compact-core correlator rates are correlator_mbit_s(32 N_c) at N_c = 10, 100, and 1000 (calculated). One P32 correlator is correlator_mbit_s(32) = 7.936 Mbit/s (calculated). On the linear law at 1000 h and SNR = 1, the cluster-count penalty versus the 30 m^2 placeholder is 5.42x for Package 1 and 14.17x for DEC-008 E1 (calculated). The Package 3 A_eff measurement governs which factor applies. The visibility stack assumes identical clusters, perfect redundant alignment, and zero inter-cluster calibration loss (planning assumptions). Inter-cluster calibration remains unmodeled. The compact core in this thermal-noise law is one filled 17 m grid, not a dispersed layout. Foreground wedge and horizon-limit loss for the visibility stack and the compact core are calculated in the Foreground wedge section. Mutual coupling, topography, and inter-cluster backhaul mass remain unmodeled. DEC-005, DEC-008, and DEC-010 are unchanged. Issues #4, #10, and #13 remain open.

| ID | Item | Quantity | Value | Unit | Class | Module | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ic_lin_dec005_placeholder_1000_snr_1_nc | coherent visibility stacking and compact core, DEC-005 30 m^2 placeholder, 1000 h (planning estimate, published), SNR = 1 | cluster threshold | 128954 | count | calculated | sim.intercluster_scaling | DEC-005 |
| ic_lin_dec005_placeholder_1000_snr_1_elements | coherent visibility stacking and compact core, DEC-005 30 m^2 placeholder, 1000 h (planning estimate, published), SNR = 1 | total elements | 4126528 | count | calculated | sim.intercluster_scaling | DEC-005 |
| ic_lin_dec005_placeholder_1000_snr_1_land_low | coherent visibility stacking and compact core, DEC-005 30 m^2 placeholder, 1000 h (planning estimate, published), SNR = 1 | low-battery Starship 100 t landings | 975 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_dec005_placeholder_1000_snr_1_land_high | coherent visibility stacking and compact core, DEC-005 30 m^2 placeholder, 1000 h (planning estimate, published), SNR = 1 | high-battery Starship 100 t landings | 3345 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_dec005_placeholder_1000_snr_5_nc | coherent visibility stacking and compact core, DEC-005 30 m^2 placeholder, 1000 h (planning estimate, published), SNR = 5 | cluster threshold | 644770 | count | calculated | sim.intercluster_scaling | DEC-005 |
| ic_lin_dec005_placeholder_1000_snr_5_elements | coherent visibility stacking and compact core, DEC-005 30 m^2 placeholder, 1000 h (planning estimate, published), SNR = 5 | total elements | 20632640 | count | calculated | sim.intercluster_scaling | DEC-005 |
| ic_lin_dec005_placeholder_1000_snr_5_land_low | coherent visibility stacking and compact core, DEC-005 30 m^2 placeholder, 1000 h (planning estimate, published), SNR = 5 | low-battery Starship 100 t landings | 4874 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_dec005_placeholder_1000_snr_5_land_high | coherent visibility stacking and compact core, DEC-005 30 m^2 placeholder, 1000 h (planning estimate, published), SNR = 5 | high-battery Starship 100 t landings | 16723 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_dec005_placeholder_5000_snr_1_nc | coherent visibility stacking and compact core, DEC-005 30 m^2 placeholder, 5000 h (planning estimate), SNR = 1 | cluster threshold | 25791 | count | calculated | sim.intercluster_scaling | DEC-005 |
| ic_lin_dec005_placeholder_5000_snr_1_elements | coherent visibility stacking and compact core, DEC-005 30 m^2 placeholder, 5000 h (planning estimate), SNR = 1 | total elements | 825312 | count | calculated | sim.intercluster_scaling | DEC-005 |
| ic_lin_dec005_placeholder_5000_snr_1_land_low | coherent visibility stacking and compact core, DEC-005 30 m^2 placeholder, 5000 h (planning estimate), SNR = 1 | low-battery Starship 100 t landings | 195 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_dec005_placeholder_5000_snr_1_land_high | coherent visibility stacking and compact core, DEC-005 30 m^2 placeholder, 5000 h (planning estimate), SNR = 1 | high-battery Starship 100 t landings | 669 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_dec005_placeholder_5000_snr_5_nc | coherent visibility stacking and compact core, DEC-005 30 m^2 placeholder, 5000 h (planning estimate), SNR = 5 | cluster threshold | 128954 | count | calculated | sim.intercluster_scaling | DEC-005 |
| ic_lin_dec005_placeholder_5000_snr_5_elements | coherent visibility stacking and compact core, DEC-005 30 m^2 placeholder, 5000 h (planning estimate), SNR = 5 | total elements | 4126528 | count | calculated | sim.intercluster_scaling | DEC-005 |
| ic_lin_dec005_placeholder_5000_snr_5_land_low | coherent visibility stacking and compact core, DEC-005 30 m^2 placeholder, 5000 h (planning estimate), SNR = 5 | low-battery Starship 100 t landings | 975 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_dec005_placeholder_5000_snr_5_land_high | coherent visibility stacking and compact core, DEC-005 30 m^2 placeholder, 5000 h (planning estimate), SNR = 5 | high-battery Starship 100 t landings | 3345 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_dec005_placeholder_10000_snr_1_nc | coherent visibility stacking and compact core, DEC-005 30 m^2 placeholder, 10000 h (planning estimate), SNR = 1 | cluster threshold | 12896 | count | calculated | sim.intercluster_scaling | DEC-005 |
| ic_lin_dec005_placeholder_10000_snr_1_elements | coherent visibility stacking and compact core, DEC-005 30 m^2 placeholder, 10000 h (planning estimate), SNR = 1 | total elements | 412672 | count | calculated | sim.intercluster_scaling | DEC-005 |
| ic_lin_dec005_placeholder_10000_snr_1_land_low | coherent visibility stacking and compact core, DEC-005 30 m^2 placeholder, 10000 h (planning estimate), SNR = 1 | low-battery Starship 100 t landings | 98 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_dec005_placeholder_10000_snr_1_land_high | coherent visibility stacking and compact core, DEC-005 30 m^2 placeholder, 10000 h (planning estimate), SNR = 1 | high-battery Starship 100 t landings | 335 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_dec005_placeholder_10000_snr_5_nc | coherent visibility stacking and compact core, DEC-005 30 m^2 placeholder, 10000 h (planning estimate), SNR = 5 | cluster threshold | 64477 | count | calculated | sim.intercluster_scaling | DEC-005 |
| ic_lin_dec005_placeholder_10000_snr_5_elements | coherent visibility stacking and compact core, DEC-005 30 m^2 placeholder, 10000 h (planning estimate), SNR = 5 | total elements | 2063264 | count | calculated | sim.intercluster_scaling | DEC-005 |
| ic_lin_dec005_placeholder_10000_snr_5_land_low | coherent visibility stacking and compact core, DEC-005 30 m^2 placeholder, 10000 h (planning estimate), SNR = 5 | low-battery Starship 100 t landings | 488 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_dec005_placeholder_10000_snr_5_land_high | coherent visibility stacking and compact core, DEC-005 30 m^2 placeholder, 10000 h (planning estimate), SNR = 5 | high-battery Starship 100 t landings | 1673 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_package1_fullwave_1000_snr_1_nc | coherent visibility stacking and compact core, Package 1 full-wave, 1000 h (planning estimate, published), SNR = 1 | cluster threshold | 698874 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_lin_package1_fullwave_1000_snr_1_elements | coherent visibility stacking and compact core, Package 1 full-wave, 1000 h (planning estimate, published), SNR = 1 | total elements | 22363968 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_lin_package1_fullwave_1000_snr_1_land_low | coherent visibility stacking and compact core, Package 1 full-wave, 1000 h (planning estimate, published), SNR = 1 | low-battery Starship 100 t landings | 5283 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_package1_fullwave_1000_snr_1_land_high | coherent visibility stacking and compact core, Package 1 full-wave, 1000 h (planning estimate, published), SNR = 1 | high-battery Starship 100 t landings | 18126 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_package1_fullwave_1000_snr_5_nc | coherent visibility stacking and compact core, Package 1 full-wave, 1000 h (planning estimate, published), SNR = 5 | cluster threshold | 3494369 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_lin_package1_fullwave_1000_snr_5_elements | coherent visibility stacking and compact core, Package 1 full-wave, 1000 h (planning estimate, published), SNR = 5 | total elements | 111819808 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_lin_package1_fullwave_1000_snr_5_land_low | coherent visibility stacking and compact core, Package 1 full-wave, 1000 h (planning estimate, published), SNR = 5 | low-battery Starship 100 t landings | 26413 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_package1_fullwave_1000_snr_5_land_high | coherent visibility stacking and compact core, Package 1 full-wave, 1000 h (planning estimate, published), SNR = 5 | high-battery Starship 100 t landings | 90628 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_package1_fullwave_5000_snr_1_nc | coherent visibility stacking and compact core, Package 1 full-wave, 5000 h (planning estimate), SNR = 1 | cluster threshold | 139775 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_lin_package1_fullwave_5000_snr_1_elements | coherent visibility stacking and compact core, Package 1 full-wave, 5000 h (planning estimate), SNR = 1 | total elements | 4472800 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_lin_package1_fullwave_5000_snr_1_land_low | coherent visibility stacking and compact core, Package 1 full-wave, 5000 h (planning estimate), SNR = 1 | low-battery Starship 100 t landings | 1057 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_package1_fullwave_5000_snr_1_land_high | coherent visibility stacking and compact core, Package 1 full-wave, 5000 h (planning estimate), SNR = 1 | high-battery Starship 100 t landings | 3626 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_package1_fullwave_5000_snr_5_nc | coherent visibility stacking and compact core, Package 1 full-wave, 5000 h (planning estimate), SNR = 5 | cluster threshold | 698874 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_lin_package1_fullwave_5000_snr_5_elements | coherent visibility stacking and compact core, Package 1 full-wave, 5000 h (planning estimate), SNR = 5 | total elements | 22363968 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_lin_package1_fullwave_5000_snr_5_land_low | coherent visibility stacking and compact core, Package 1 full-wave, 5000 h (planning estimate), SNR = 5 | low-battery Starship 100 t landings | 5283 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_package1_fullwave_5000_snr_5_land_high | coherent visibility stacking and compact core, Package 1 full-wave, 5000 h (planning estimate), SNR = 5 | high-battery Starship 100 t landings | 18126 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_package1_fullwave_10000_snr_1_nc | coherent visibility stacking and compact core, Package 1 full-wave, 10000 h (planning estimate), SNR = 1 | cluster threshold | 69888 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_lin_package1_fullwave_10000_snr_1_elements | coherent visibility stacking and compact core, Package 1 full-wave, 10000 h (planning estimate), SNR = 1 | total elements | 2236416 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_lin_package1_fullwave_10000_snr_1_land_low | coherent visibility stacking and compact core, Package 1 full-wave, 10000 h (planning estimate), SNR = 1 | low-battery Starship 100 t landings | 529 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_package1_fullwave_10000_snr_1_land_high | coherent visibility stacking and compact core, Package 1 full-wave, 10000 h (planning estimate), SNR = 1 | high-battery Starship 100 t landings | 1813 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_package1_fullwave_10000_snr_5_nc | coherent visibility stacking and compact core, Package 1 full-wave, 10000 h (planning estimate), SNR = 5 | cluster threshold | 349437 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_lin_package1_fullwave_10000_snr_5_elements | coherent visibility stacking and compact core, Package 1 full-wave, 10000 h (planning estimate), SNR = 5 | total elements | 11181984 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_lin_package1_fullwave_10000_snr_5_land_low | coherent visibility stacking and compact core, Package 1 full-wave, 10000 h (planning estimate), SNR = 5 | low-battery Starship 100 t landings | 2642 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_package1_fullwave_10000_snr_5_land_high | coherent visibility stacking and compact core, Package 1 full-wave, 10000 h (planning estimate), SNR = 5 | high-battery Starship 100 t landings | 9063 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_dec008_e1_1000_snr_1_nc | coherent visibility stacking and compact core, DEC-008 E1, 1000 h (planning estimate, published), SNR = 1 | cluster threshold | 1826733 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_lin_dec008_e1_1000_snr_1_elements | coherent visibility stacking and compact core, DEC-008 E1, 1000 h (planning estimate, published), SNR = 1 | total elements | 58455456 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_lin_dec008_e1_1000_snr_1_land_low | coherent visibility stacking and compact core, DEC-008 E1, 1000 h (planning estimate, published), SNR = 1 | low-battery Starship 100 t landings | 13808 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_dec008_e1_1000_snr_1_land_high | coherent visibility stacking and compact core, DEC-008 E1, 1000 h (planning estimate, published), SNR = 1 | high-battery Starship 100 t landings | 47377 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_dec008_e1_1000_snr_5_nc | coherent visibility stacking and compact core, DEC-008 E1, 1000 h (planning estimate, published), SNR = 5 | cluster threshold | 9133661 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_lin_dec008_e1_1000_snr_5_elements | coherent visibility stacking and compact core, DEC-008 E1, 1000 h (planning estimate, published), SNR = 5 | total elements | 292277152 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_lin_dec008_e1_1000_snr_5_land_low | coherent visibility stacking and compact core, DEC-008 E1, 1000 h (planning estimate, published), SNR = 5 | low-battery Starship 100 t landings | 69038 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_dec008_e1_1000_snr_5_land_high | coherent visibility stacking and compact core, DEC-008 E1, 1000 h (planning estimate, published), SNR = 5 | high-battery Starship 100 t landings | 236885 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_dec008_e1_5000_snr_1_nc | coherent visibility stacking and compact core, DEC-008 E1, 5000 h (planning estimate), SNR = 1 | cluster threshold | 365347 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_lin_dec008_e1_5000_snr_1_elements | coherent visibility stacking and compact core, DEC-008 E1, 5000 h (planning estimate), SNR = 1 | total elements | 11691104 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_lin_dec008_e1_5000_snr_1_land_low | coherent visibility stacking and compact core, DEC-008 E1, 5000 h (planning estimate), SNR = 1 | low-battery Starship 100 t landings | 2762 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_dec008_e1_5000_snr_1_land_high | coherent visibility stacking and compact core, DEC-008 E1, 5000 h (planning estimate), SNR = 1 | high-battery Starship 100 t landings | 9476 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_dec008_e1_5000_snr_5_nc | coherent visibility stacking and compact core, DEC-008 E1, 5000 h (planning estimate), SNR = 5 | cluster threshold | 1826733 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_lin_dec008_e1_5000_snr_5_elements | coherent visibility stacking and compact core, DEC-008 E1, 5000 h (planning estimate), SNR = 5 | total elements | 58455456 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_lin_dec008_e1_5000_snr_5_land_low | coherent visibility stacking and compact core, DEC-008 E1, 5000 h (planning estimate), SNR = 5 | low-battery Starship 100 t landings | 13808 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_dec008_e1_5000_snr_5_land_high | coherent visibility stacking and compact core, DEC-008 E1, 5000 h (planning estimate), SNR = 5 | high-battery Starship 100 t landings | 47377 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_dec008_e1_10000_snr_1_nc | coherent visibility stacking and compact core, DEC-008 E1, 10000 h (planning estimate), SNR = 1 | cluster threshold | 182674 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_lin_dec008_e1_10000_snr_1_elements | coherent visibility stacking and compact core, DEC-008 E1, 10000 h (planning estimate), SNR = 1 | total elements | 5845568 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_lin_dec008_e1_10000_snr_1_land_low | coherent visibility stacking and compact core, DEC-008 E1, 10000 h (planning estimate), SNR = 1 | low-battery Starship 100 t landings | 1381 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_dec008_e1_10000_snr_1_land_high | coherent visibility stacking and compact core, DEC-008 E1, 10000 h (planning estimate), SNR = 1 | high-battery Starship 100 t landings | 4738 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_dec008_e1_10000_snr_5_nc | coherent visibility stacking and compact core, DEC-008 E1, 10000 h (planning estimate), SNR = 5 | cluster threshold | 913367 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_lin_dec008_e1_10000_snr_5_elements | coherent visibility stacking and compact core, DEC-008 E1, 10000 h (planning estimate), SNR = 5 | total elements | 29227744 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_lin_dec008_e1_10000_snr_5_land_low | coherent visibility stacking and compact core, DEC-008 E1, 10000 h (planning estimate), SNR = 5 | low-battery Starship 100 t landings | 6904 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_lin_dec008_e1_10000_snr_5_land_high | coherent visibility stacking and compact core, DEC-008 E1, 10000 h (planning estimate), SNR = 5 | high-battery Starship 100 t landings | 23689 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_dec005_placeholder_1000_snr_1_nc | incoherent power-spectrum averaging, DEC-005 30 m^2 placeholder, 1000 h (planning estimate, published), SNR = 1 | cluster threshold | 16629118595 | count | calculated | sim.intercluster_scaling | DEC-005 |
| ic_inc_dec005_placeholder_1000_snr_1_elements | incoherent power-spectrum averaging, DEC-005 30 m^2 placeholder, 1000 h (planning estimate, published), SNR = 1 | total elements | 532131795040 | count | calculated | sim.intercluster_scaling | DEC-005 |
| ic_inc_dec005_placeholder_1000_snr_1_land_low | incoherent power-spectrum averaging, DEC-005 30 m^2 placeholder, 1000 h (planning estimate, published), SNR = 1 | low-battery Starship 100 t landings | 125692731 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_dec005_placeholder_1000_snr_1_land_high | incoherent power-spectrum averaging, DEC-005 30 m^2 placeholder, 1000 h (planning estimate, published), SNR = 1 | high-battery Starship 100 t landings | 431280917 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_dec005_placeholder_1000_snr_5_nc | incoherent power-spectrum averaging, DEC-005 30 m^2 placeholder, 1000 h (planning estimate, published), SNR = 5 | cluster threshold | 415727964869 | count | calculated | sim.intercluster_scaling | DEC-005 |
| ic_inc_dec005_placeholder_1000_snr_5_elements | incoherent power-spectrum averaging, DEC-005 30 m^2 placeholder, 1000 h (planning estimate, published), SNR = 5 | total elements | 13303294875808 | count | calculated | sim.intercluster_scaling | DEC-005 |
| ic_inc_dec005_placeholder_1000_snr_5_land_low | incoherent power-spectrum averaging, DEC-005 30 m^2 placeholder, 1000 h (planning estimate, published), SNR = 5 | low-battery Starship 100 t landings | 3142318270 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_dec005_placeholder_1000_snr_5_land_high | incoherent power-spectrum averaging, DEC-005 30 m^2 placeholder, 1000 h (planning estimate, published), SNR = 5 | high-battery Starship 100 t landings | 10782022924 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_dec005_placeholder_5000_snr_1_nc | incoherent power-spectrum averaging, DEC-005 30 m^2 placeholder, 5000 h (planning estimate), SNR = 1 | cluster threshold | 665164744 | count | calculated | sim.intercluster_scaling | DEC-005 |
| ic_inc_dec005_placeholder_5000_snr_1_elements | incoherent power-spectrum averaging, DEC-005 30 m^2 placeholder, 5000 h (planning estimate), SNR = 1 | total elements | 21285271808 | count | calculated | sim.intercluster_scaling | DEC-005 |
| ic_inc_dec005_placeholder_5000_snr_1_land_low | incoherent power-spectrum averaging, DEC-005 30 m^2 placeholder, 5000 h (planning estimate), SNR = 1 | low-battery Starship 100 t landings | 5027710 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_dec005_placeholder_5000_snr_1_land_high | incoherent power-spectrum averaging, DEC-005 30 m^2 placeholder, 5000 h (planning estimate), SNR = 1 | high-battery Starship 100 t landings | 17251237 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_dec005_placeholder_5000_snr_5_nc | incoherent power-spectrum averaging, DEC-005 30 m^2 placeholder, 5000 h (planning estimate), SNR = 5 | cluster threshold | 16629118595 | count | calculated | sim.intercluster_scaling | DEC-005 |
| ic_inc_dec005_placeholder_5000_snr_5_elements | incoherent power-spectrum averaging, DEC-005 30 m^2 placeholder, 5000 h (planning estimate), SNR = 5 | total elements | 532131795040 | count | calculated | sim.intercluster_scaling | DEC-005 |
| ic_inc_dec005_placeholder_5000_snr_5_land_low | incoherent power-spectrum averaging, DEC-005 30 m^2 placeholder, 5000 h (planning estimate), SNR = 5 | low-battery Starship 100 t landings | 125692731 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_dec005_placeholder_5000_snr_5_land_high | incoherent power-spectrum averaging, DEC-005 30 m^2 placeholder, 5000 h (planning estimate), SNR = 5 | high-battery Starship 100 t landings | 431280917 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_dec005_placeholder_10000_snr_1_nc | incoherent power-spectrum averaging, DEC-005 30 m^2 placeholder, 10000 h (planning estimate), SNR = 1 | cluster threshold | 166291186 | count | calculated | sim.intercluster_scaling | DEC-005 |
| ic_inc_dec005_placeholder_10000_snr_1_elements | incoherent power-spectrum averaging, DEC-005 30 m^2 placeholder, 10000 h (planning estimate), SNR = 1 | total elements | 5321317952 | count | calculated | sim.intercluster_scaling | DEC-005 |
| ic_inc_dec005_placeholder_10000_snr_1_land_low | incoherent power-spectrum averaging, DEC-005 30 m^2 placeholder, 10000 h (planning estimate), SNR = 1 | low-battery Starship 100 t landings | 1256928 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_dec005_placeholder_10000_snr_1_land_high | incoherent power-spectrum averaging, DEC-005 30 m^2 placeholder, 10000 h (planning estimate), SNR = 1 | high-battery Starship 100 t landings | 4312810 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_dec005_placeholder_10000_snr_5_nc | incoherent power-spectrum averaging, DEC-005 30 m^2 placeholder, 10000 h (planning estimate), SNR = 5 | cluster threshold | 4157279649 | count | calculated | sim.intercluster_scaling | DEC-005 |
| ic_inc_dec005_placeholder_10000_snr_5_elements | incoherent power-spectrum averaging, DEC-005 30 m^2 placeholder, 10000 h (planning estimate), SNR = 5 | total elements | 133032948768 | count | calculated | sim.intercluster_scaling | DEC-005 |
| ic_inc_dec005_placeholder_10000_snr_5_land_low | incoherent power-spectrum averaging, DEC-005 30 m^2 placeholder, 10000 h (planning estimate), SNR = 5 | low-battery Starship 100 t landings | 31423183 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_dec005_placeholder_10000_snr_5_land_high | incoherent power-spectrum averaging, DEC-005 30 m^2 placeholder, 10000 h (planning estimate), SNR = 5 | high-battery Starship 100 t landings | 107820230 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_package1_fullwave_1000_snr_1_nc | incoherent power-spectrum averaging, Package 1 full-wave, 1000 h (planning estimate, published), SNR = 1 | cluster threshold | 488424568593 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_inc_package1_fullwave_1000_snr_1_elements | incoherent power-spectrum averaging, Package 1 full-wave, 1000 h (planning estimate, published), SNR = 1 | total elements | 15629586194976 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_inc_package1_fullwave_1000_snr_1_land_low | incoherent power-spectrum averaging, Package 1 full-wave, 1000 h (planning estimate, published), SNR = 1 | low-battery Starship 100 t landings | 3691802272 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_package1_fullwave_1000_snr_1_land_high | incoherent power-spectrum averaging, Package 1 full-wave, 1000 h (planning estimate, published), SNR = 1 | high-battery Starship 100 t landings | 12667430002 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_package1_fullwave_1000_snr_5_nc | incoherent power-spectrum averaging, Package 1 full-wave, 1000 h (planning estimate, published), SNR = 5 | cluster threshold | 12210614214807 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_inc_package1_fullwave_1000_snr_5_elements | incoherent power-spectrum averaging, Package 1 full-wave, 1000 h (planning estimate, published), SNR = 5 | total elements | 390739654873824 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_inc_package1_fullwave_1000_snr_5_land_low | incoherent power-spectrum averaging, Package 1 full-wave, 1000 h (planning estimate, published), SNR = 5 | low-battery Starship 100 t landings | 92295056795 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_package1_fullwave_1000_snr_5_land_high | incoherent power-spectrum averaging, Package 1 full-wave, 1000 h (planning estimate, published), SNR = 5 | high-battery Starship 100 t landings | 316685750047 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_package1_fullwave_5000_snr_1_nc | incoherent power-spectrum averaging, Package 1 full-wave, 5000 h (planning estimate), SNR = 1 | cluster threshold | 19536982744 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_inc_package1_fullwave_5000_snr_1_elements | incoherent power-spectrum averaging, Package 1 full-wave, 5000 h (planning estimate), SNR = 1 | total elements | 625183447808 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_inc_package1_fullwave_5000_snr_1_land_low | incoherent power-spectrum averaging, Package 1 full-wave, 5000 h (planning estimate), SNR = 1 | low-battery Starship 100 t landings | 147672091 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_package1_fullwave_5000_snr_1_land_high | incoherent power-spectrum averaging, Package 1 full-wave, 5000 h (planning estimate), SNR = 1 | high-battery Starship 100 t landings | 506697201 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_package1_fullwave_5000_snr_5_nc | incoherent power-spectrum averaging, Package 1 full-wave, 5000 h (planning estimate), SNR = 5 | cluster threshold | 488424568593 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_inc_package1_fullwave_5000_snr_5_elements | incoherent power-spectrum averaging, Package 1 full-wave, 5000 h (planning estimate), SNR = 5 | total elements | 15629586194976 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_inc_package1_fullwave_5000_snr_5_land_low | incoherent power-spectrum averaging, Package 1 full-wave, 5000 h (planning estimate), SNR = 5 | low-battery Starship 100 t landings | 3691802272 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_package1_fullwave_5000_snr_5_land_high | incoherent power-spectrum averaging, Package 1 full-wave, 5000 h (planning estimate), SNR = 5 | high-battery Starship 100 t landings | 12667430002 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_package1_fullwave_10000_snr_1_nc | incoherent power-spectrum averaging, Package 1 full-wave, 10000 h (planning estimate), SNR = 1 | cluster threshold | 4884245686 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_inc_package1_fullwave_10000_snr_1_elements | incoherent power-spectrum averaging, Package 1 full-wave, 10000 h (planning estimate), SNR = 1 | total elements | 156295861952 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_inc_package1_fullwave_10000_snr_1_land_low | incoherent power-spectrum averaging, Package 1 full-wave, 10000 h (planning estimate), SNR = 1 | low-battery Starship 100 t landings | 36918023 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_package1_fullwave_10000_snr_1_land_high | incoherent power-spectrum averaging, Package 1 full-wave, 10000 h (planning estimate), SNR = 1 | high-battery Starship 100 t landings | 126674301 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_package1_fullwave_10000_snr_5_nc | incoherent power-spectrum averaging, Package 1 full-wave, 10000 h (planning estimate), SNR = 5 | cluster threshold | 122106142149 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_inc_package1_fullwave_10000_snr_5_elements | incoherent power-spectrum averaging, Package 1 full-wave, 10000 h (planning estimate), SNR = 5 | total elements | 3907396548768 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_inc_package1_fullwave_10000_snr_5_land_low | incoherent power-spectrum averaging, Package 1 full-wave, 10000 h (planning estimate), SNR = 5 | low-battery Starship 100 t landings | 922950568 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_package1_fullwave_10000_snr_5_land_high | incoherent power-spectrum averaging, Package 1 full-wave, 10000 h (planning estimate), SNR = 5 | high-battery Starship 100 t landings | 3166857501 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_dec008_e1_1000_snr_1_nc | incoherent power-spectrum averaging, DEC-008 E1, 1000 h (planning estimate, published), SNR = 1 | cluster threshold | 3336949876127 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_inc_dec008_e1_1000_snr_1_elements | incoherent power-spectrum averaging, DEC-008 E1, 1000 h (planning estimate, published), SNR = 1 | total elements | 106782396036064 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_inc_dec008_e1_1000_snr_1_land_low | incoherent power-spectrum averaging, DEC-008 E1, 1000 h (planning estimate, published), SNR = 1 | low-battery Starship 100 t landings | 25222644244 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_dec008_e1_1000_snr_1_land_high | incoherent power-spectrum averaging, DEC-008 E1, 1000 h (planning estimate, published), SNR = 1 | high-battery Starship 100 t landings | 86544743434 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_dec008_e1_1000_snr_5_nc | incoherent power-spectrum averaging, DEC-008 E1, 1000 h (planning estimate, published), SNR = 5 | cluster threshold | 83423746903157 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_inc_dec008_e1_1000_snr_5_elements | incoherent power-spectrum averaging, DEC-008 E1, 1000 h (planning estimate, published), SNR = 5 | total elements | 2669559900901024 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_inc_dec008_e1_1000_snr_5_land_low | incoherent power-spectrum averaging, DEC-008 E1, 1000 h (planning estimate, published), SNR = 5 | low-battery Starship 100 t landings | 630566106096 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_dec008_e1_1000_snr_5_land_high | incoherent power-spectrum averaging, DEC-008 E1, 1000 h (planning estimate, published), SNR = 5 | high-battery Starship 100 t landings | 2163618585841 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_dec008_e1_5000_snr_1_nc | incoherent power-spectrum averaging, DEC-008 E1, 5000 h (planning estimate), SNR = 1 | cluster threshold | 133477995046 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_inc_dec008_e1_5000_snr_1_elements | incoherent power-spectrum averaging, DEC-008 E1, 5000 h (planning estimate), SNR = 1 | total elements | 4271295841472 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_inc_dec008_e1_5000_snr_1_land_low | incoherent power-spectrum averaging, DEC-008 E1, 5000 h (planning estimate), SNR = 1 | low-battery Starship 100 t landings | 1008905770 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_dec008_e1_5000_snr_1_land_high | incoherent power-spectrum averaging, DEC-008 E1, 5000 h (planning estimate), SNR = 1 | high-battery Starship 100 t landings | 3461789738 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_dec008_e1_5000_snr_5_nc | incoherent power-spectrum averaging, DEC-008 E1, 5000 h (planning estimate), SNR = 5 | cluster threshold | 3336949876127 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_inc_dec008_e1_5000_snr_5_elements | incoherent power-spectrum averaging, DEC-008 E1, 5000 h (planning estimate), SNR = 5 | total elements | 106782396036064 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_inc_dec008_e1_5000_snr_5_land_low | incoherent power-spectrum averaging, DEC-008 E1, 5000 h (planning estimate), SNR = 5 | low-battery Starship 100 t landings | 25222644244 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_dec008_e1_5000_snr_5_land_high | incoherent power-spectrum averaging, DEC-008 E1, 5000 h (planning estimate), SNR = 5 | high-battery Starship 100 t landings | 86544743434 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_dec008_e1_10000_snr_1_nc | incoherent power-spectrum averaging, DEC-008 E1, 10000 h (planning estimate), SNR = 1 | cluster threshold | 33369498762 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_inc_dec008_e1_10000_snr_1_elements | incoherent power-spectrum averaging, DEC-008 E1, 10000 h (planning estimate), SNR = 1 | total elements | 1067823960384 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_inc_dec008_e1_10000_snr_1_land_low | incoherent power-spectrum averaging, DEC-008 E1, 10000 h (planning estimate), SNR = 1 | low-battery Starship 100 t landings | 252226443 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_dec008_e1_10000_snr_1_land_high | incoherent power-spectrum averaging, DEC-008 E1, 10000 h (planning estimate), SNR = 1 | high-battery Starship 100 t landings | 865447435 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_dec008_e1_10000_snr_5_nc | incoherent power-spectrum averaging, DEC-008 E1, 10000 h (planning estimate), SNR = 5 | cluster threshold | 834237469032 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_inc_dec008_e1_10000_snr_5_elements | incoherent power-spectrum averaging, DEC-008 E1, 10000 h (planning estimate), SNR = 5 | total elements | 26695599009024 | count | calculated | sim.intercluster_scaling | DEC-008 |
| ic_inc_dec008_e1_10000_snr_5_land_low | incoherent power-spectrum averaging, DEC-008 E1, 10000 h (planning estimate), SNR = 5 | low-battery Starship 100 t landings | 6305661061 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_inc_dec008_e1_10000_snr_5_land_high | incoherent power-spectrum averaging, DEC-008 E1, 10000 h (planning estimate), SNR = 5 | high-battery Starship 100 t landings | 21636185859 | count | calculated | sim.intercluster_scaling | DEC-010 |
| ic_compact_corr_10 | full coherent compact core, N_c = 10 (planning estimate) | correlator rate | 816.640000 | Mbit/s | calculated | sim.intercluster_scaling | DEC-005 |
| ic_compact_corr_100 | full coherent compact core, N_c = 100 (planning estimate) | correlator rate | 81894.400000 | Mbit/s | calculated | sim.intercluster_scaling | DEC-005 |
| ic_compact_corr_1000 | full coherent compact core, N_c = 1000 (planning estimate) | correlator rate | 8191744.000000 | Mbit/s | calculated | sim.intercluster_scaling | DEC-005 |
| ic_penalty_package1_fullwave | Package 1 full-wave over the DEC-005 30 m^2 placeholder, coherent visibility stacking and compact core, 1000 h (planning estimate, published), SNR = 1 | cluster-count penalty | 5.42 | 1 | calculated | sim.intercluster_scaling | DEC-008 |
| ic_penalty_dec008_e1 | DEC-008 E1 over the DEC-005 30 m^2 placeholder, coherent visibility stacking and compact core, 1000 h (planning estimate, published), SNR = 1 | cluster-count penalty | 14.17 | 1 | calculated | sim.intercluster_scaling | DEC-008 |

## Placement tolerance

Unknown-position sensitivity and first-order leakage proxies for the wired core, from sim.placement_tolerance (calculated). The spacing limit is 0.900000 of the core spacing, 15.300000 m (planning estimate). The re-placement crossing is 0.576400 m (calculated). Leakage proxies are first-order and are not the chromatic specification. Chromatic allowances are in the Calibration smoothing section. DEC-009 and DEC-010 are unchanged.

| ID | Item | Quantity | Value | Unit | Class | Module | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| pt_spacing_limit_m | mean nearest-neighbour limit, 0.900000 of the core spacing (planning estimate) | spacing limit | 15.300000 | m | planning estimate | sim.placement_tolerance | DEC-010 |
| pt_re_place_m | linear crossing of the mean nearest-neighbour distance through the spacing limit | re-placement sigma | 0.576400 | m | calculated | sim.placement_tolerance | DEC-010 |
| pt_snr_5p000000 | 5.000000 MHz, 10 percent SNR loss | allowance | 24.223489 | m | calculated | sim.placement_tolerance | DEC-009 |
| pt_l1_5p000000 | 5.000000 MHz, first-order leakage proxy at SNR = 1; first-order proxy, not the chromatic specification | allowance | 2.355e-8 | m | calculated | sim.placement_tolerance | DEC-009 |
| pt_l5_5p000000 | 5.000000 MHz, first-order leakage proxy at SNR = 5; first-order proxy, not the chromatic specification | allowance | 1.069e-8 | m | calculated | sim.placement_tolerance | DEC-009 |
| pt_snr_17p000000 | 17.000000 MHz, 10 percent SNR loss | allowance | 5.204855 | m | calculated | sim.placement_tolerance | DEC-009 |
| pt_l1_17p000000 | 17.000000 MHz, first-order leakage proxy at SNR = 1; first-order proxy, not the chromatic specification | allowance | 1.465e-7 | m | calculated | sim.placement_tolerance | DEC-009 |
| pt_l5_17p000000 | 17.000000 MHz, first-order leakage proxy at SNR = 5; first-order proxy, not the chromatic specification | allowance | 5.622e-8 | m | calculated | sim.placement_tolerance | DEC-009 |
| pt_snr_27p315495 | 27.315495 MHz, 10 percent SNR loss | allowance | 2.891363 | m | calculated | sim.placement_tolerance | DEC-009 |
| pt_l1_27p315495 | 27.315495 MHz, first-order leakage proxy at SNR = 1; first-order proxy, not the chromatic specification | allowance | 3.459e-7 | m | calculated | sim.placement_tolerance | DEC-009 |
| pt_l5_27p315495 | 27.315495 MHz, first-order leakage proxy at SNR = 5; first-order proxy, not the chromatic specification | allowance | 1.525e-7 | m | calculated | sim.placement_tolerance | DEC-009 |
| pt_snr_50p000000 | 50.000000 MHz, 10 percent SNR loss | allowance | 1.636429 | m | calculated | sim.placement_tolerance | DEC-009 |
| pt_l1_50p000000 | 50.000000 MHz, first-order leakage proxy at SNR = 1; first-order proxy, not the chromatic specification | allowance | 5.526e-7 | m | calculated | sim.placement_tolerance | DEC-009 |
| pt_l5_50p000000 | 50.000000 MHz, first-order leakage proxy at SNR = 5; first-order proxy, not the chromatic specification | allowance | 2.234e-7 | m | calculated | sim.placement_tolerance | DEC-009 |

## Foreground wedge

Foreground wedge and horizon-limit loss, from sim.foreground_wedge (calculated). At z = 51 and k = 0.1 Mpc^-1 the horizon-line core retention is 1.000e0 (calculated). The single-cluster core is outside the horizon wedge on that shell (calculated). The compact core is a filled layout, so horizon avoidance removes modes the single cluster still samples. On the DEC-005 placeholder at 1000 h and SNR = 1 the compact-core horizon line keeps a sampled shell fraction 0.004003 and needs 2038140 clusters, with Starship landings 15406 to 52860 (calculated). At 1000 h and SNR = 1 the compact-core horizon-avoidance cluster-count penalty matches the no-wedge penalty: 5.42x for Package 1 and 14.17x for DEC-008 E1 (calculated). PR #24 nominal chromatic allowances use half-width 0.050000 Mpc^-1 and the Blackman-Harris window (planning estimates). They are not the conservative headlines. Those headlines are in the Calibration smoothing section. DEC-005, DEC-008, DEC-009, and DEC-010 are unchanged.

| ID | Item | Quantity | Value | Unit | Class | Module | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| wdg_fcore_primary_beam | z = 51, k = 0.1 Mpc^-1, line primary_beam, single-cluster core | core retention | 1.000e0 | 1 | calculated | sim.foreground_wedge | DEC-009 |
| wdg_fcore_horizon | z = 51, k = 0.1 Mpc^-1, line horizon, single-cluster core | core retention | 1.000e0 | 1 | calculated | sim.foreground_wedge | DEC-009 |
| wdg_fcore_moderate | z = 51, k = 0.1 Mpc^-1, line moderate, single-cluster core | core retention | 3.746e-1 | 1 | calculated | sim.foreground_wedge | DEC-009 |
| wdg_fcore_pessimistic | z = 51, k = 0.1 Mpc^-1, line pessimistic, single-cluster core | core retention | 3.746e-1 | 1 | calculated | sim.foreground_wedge | DEC-009 |
| wdg_nominal_h1_5p000000 | 5.000000 MHz, horizon SNR = 1, PR #24 nominal, half-width 0.050000 Mpc^-1, Blackman-Harris, not the headline | PR #24 nominal allowance | 1.496e-8 | m | calculated | sim.foreground_wedge | DEC-009 |
| wdg_nominal_h5_5p000000 | 5.000000 MHz, horizon SNR = 5, PR #24 nominal, half-width 0.050000 Mpc^-1, Blackman-Harris, not the headline | PR #24 nominal allowance | 6.193e-9 | m | calculated | sim.foreground_wedge | DEC-009 |
| wdg_nominal_b1_5p000000 | 5.000000 MHz, buffer SNR = 1, PR #24 nominal, half-width 0.050000 Mpc^-1, Blackman-Harris, not the headline | PR #24 nominal allowance | 2.108e-8 | m | calculated | sim.foreground_wedge | DEC-009 |
| wdg_nominal_b5_5p000000 | 5.000000 MHz, buffer SNR = 5, PR #24 nominal, half-width 0.050000 Mpc^-1, Blackman-Harris, not the headline | PR #24 nominal allowance | 8.468e-9 | m | calculated | sim.foreground_wedge | DEC-009 |
| wdg_nominal_h1_17p000000 | 17.000000 MHz, horizon SNR = 1, PR #24 nominal, half-width 0.050000 Mpc^-1, Blackman-Harris, not the headline | PR #24 nominal allowance | 3.795e-7 | m | calculated | sim.foreground_wedge | DEC-009 |
| wdg_nominal_h5_17p000000 | 17.000000 MHz, horizon SNR = 5, PR #24 nominal, half-width 0.050000 Mpc^-1, Blackman-Harris, not the headline | PR #24 nominal allowance | 1.701e-7 | m | calculated | sim.foreground_wedge | DEC-009 |
| wdg_nominal_b1_17p000000 | 17.000000 MHz, buffer SNR = 1, PR #24 nominal, half-width 0.050000 Mpc^-1, Blackman-Harris, not the headline | PR #24 nominal allowance | 7.589e-7 | m | calculated | sim.foreground_wedge | DEC-009 |
| wdg_nominal_b5_17p000000 | 17.000000 MHz, buffer SNR = 5, PR #24 nominal, half-width 0.050000 Mpc^-1, Blackman-Harris, not the headline | PR #24 nominal allowance | 3.371e-7 | m | calculated | sim.foreground_wedge | DEC-009 |
| wdg_nominal_h1_27p315495 | 27.315495 MHz, horizon SNR = 1, PR #24 nominal, half-width 0.050000 Mpc^-1, Blackman-Harris, not the headline | PR #24 nominal allowance | 1.587e-6 | m | calculated | sim.foreground_wedge | DEC-009 |
| wdg_nominal_h5_27p315495 | 27.315495 MHz, horizon SNR = 5, PR #24 nominal, half-width 0.050000 Mpc^-1, Blackman-Harris, not the headline | PR #24 nominal allowance | 6.915e-7 | m | calculated | sim.foreground_wedge | DEC-009 |
| wdg_nominal_b1_27p315495 | 27.315495 MHz, buffer SNR = 1, PR #24 nominal, half-width 0.050000 Mpc^-1, Blackman-Harris, not the headline | PR #24 nominal allowance | 3.091e-6 | m | calculated | sim.foreground_wedge | DEC-009 |
| wdg_nominal_b5_27p315495 | 27.315495 MHz, buffer SNR = 5, PR #24 nominal, half-width 0.050000 Mpc^-1, Blackman-Harris, not the headline | PR #24 nominal allowance | 1.451e-6 | m | calculated | sim.foreground_wedge | DEC-009 |
| wdg_nominal_h1_50p000000 | 50.000000 MHz, horizon SNR = 1, PR #24 nominal, half-width 0.050000 Mpc^-1, Blackman-Harris, not the headline | PR #24 nominal allowance | 6.599e-7 | m | calculated | sim.foreground_wedge | DEC-009 |
| wdg_nominal_h5_50p000000 | 50.000000 MHz, horizon SNR = 5, PR #24 nominal, half-width 0.050000 Mpc^-1, Blackman-Harris, not the headline | PR #24 nominal allowance | 2.851e-7 | m | calculated | sim.foreground_wedge | DEC-009 |
| wdg_nominal_b1_50p000000 | 50.000000 MHz, buffer SNR = 1, PR #24 nominal, half-width 0.050000 Mpc^-1, Blackman-Harris, not the headline | PR #24 nominal allowance | 1.256e-6 | m | calculated | sim.foreground_wedge | DEC-009 |
| wdg_nominal_b5_50p000000 | 50.000000 MHz, buffer SNR = 5, PR #24 nominal, half-width 0.050000 Mpc^-1, Blackman-Harris, not the headline | PR #24 nominal allowance | 5.732e-7 | m | calculated | sim.foreground_wedge | DEC-009 |
| wdg_hz_dec005_placeholder_1000_snr_1_nc | compact core, horizon line, DEC-005 30 m^2 placeholder, 1000 h (planning estimate, published), SNR = 1 | cluster threshold | 2038140 | count | calculated | sim.foreground_wedge | DEC-005 |
| wdg_hz_dec005_placeholder_1000_snr_1_land_low | compact core, horizon line, DEC-005 30 m^2 placeholder, 1000 h (planning estimate, published), SNR = 1 | low-battery Starship 100 t landings | 15406 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_dec005_placeholder_1000_snr_1_land_high | compact core, horizon line, DEC-005 30 m^2 placeholder, 1000 h (planning estimate, published), SNR = 1 | high-battery Starship 100 t landings | 52860 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_dec005_placeholder_1000_snr_1_f | compact core, horizon line, DEC-005 30 m^2 placeholder, 1000 h (planning estimate, published), SNR = 1 | sampled shell fraction | 0.004003 | 1 | calculated | sim.foreground_wedge | DEC-005 |
| wdg_hz_dec005_placeholder_1000_snr_5_nc | compact core, horizon line, DEC-005 30 m^2 placeholder, 1000 h (planning estimate, published), SNR = 5 | cluster threshold | 10190700 | count | calculated | sim.foreground_wedge | DEC-005 |
| wdg_hz_dec005_placeholder_1000_snr_5_land_low | compact core, horizon line, DEC-005 30 m^2 placeholder, 1000 h (planning estimate, published), SNR = 5 | low-battery Starship 100 t landings | 77028 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_dec005_placeholder_1000_snr_5_land_high | compact core, horizon line, DEC-005 30 m^2 placeholder, 1000 h (planning estimate, published), SNR = 5 | high-battery Starship 100 t landings | 264299 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_dec005_placeholder_1000_snr_5_f | compact core, horizon line, DEC-005 30 m^2 placeholder, 1000 h (planning estimate, published), SNR = 5 | sampled shell fraction | 0.004003 | 1 | calculated | sim.foreground_wedge | DEC-005 |
| wdg_hz_dec005_placeholder_5000_snr_1_nc | compact core, horizon line, DEC-005 30 m^2 placeholder, 5000 h (planning estimate), SNR = 1 | cluster threshold | 407628 | count | calculated | sim.foreground_wedge | DEC-005 |
| wdg_hz_dec005_placeholder_5000_snr_1_land_low | compact core, horizon line, DEC-005 30 m^2 placeholder, 5000 h (planning estimate), SNR = 1 | low-battery Starship 100 t landings | 3082 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_dec005_placeholder_5000_snr_1_land_high | compact core, horizon line, DEC-005 30 m^2 placeholder, 5000 h (planning estimate), SNR = 1 | high-battery Starship 100 t landings | 10572 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_dec005_placeholder_5000_snr_1_f | compact core, horizon line, DEC-005 30 m^2 placeholder, 5000 h (planning estimate), SNR = 1 | sampled shell fraction | 0.004003 | 1 | calculated | sim.foreground_wedge | DEC-005 |
| wdg_hz_dec005_placeholder_5000_snr_5_nc | compact core, horizon line, DEC-005 30 m^2 placeholder, 5000 h (planning estimate), SNR = 5 | cluster threshold | 2038140 | count | calculated | sim.foreground_wedge | DEC-005 |
| wdg_hz_dec005_placeholder_5000_snr_5_land_low | compact core, horizon line, DEC-005 30 m^2 placeholder, 5000 h (planning estimate), SNR = 5 | low-battery Starship 100 t landings | 15406 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_dec005_placeholder_5000_snr_5_land_high | compact core, horizon line, DEC-005 30 m^2 placeholder, 5000 h (planning estimate), SNR = 5 | high-battery Starship 100 t landings | 52860 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_dec005_placeholder_5000_snr_5_f | compact core, horizon line, DEC-005 30 m^2 placeholder, 5000 h (planning estimate), SNR = 5 | sampled shell fraction | 0.004003 | 1 | calculated | sim.foreground_wedge | DEC-005 |
| wdg_hz_dec005_placeholder_10000_snr_1_nc | compact core, horizon line, DEC-005 30 m^2 placeholder, 10000 h (planning estimate), SNR = 1 | cluster threshold | 203814 | count | calculated | sim.foreground_wedge | DEC-005 |
| wdg_hz_dec005_placeholder_10000_snr_1_land_low | compact core, horizon line, DEC-005 30 m^2 placeholder, 10000 h (planning estimate), SNR = 1 | low-battery Starship 100 t landings | 1541 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_dec005_placeholder_10000_snr_1_land_high | compact core, horizon line, DEC-005 30 m^2 placeholder, 10000 h (planning estimate), SNR = 1 | high-battery Starship 100 t landings | 5286 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_dec005_placeholder_10000_snr_1_f | compact core, horizon line, DEC-005 30 m^2 placeholder, 10000 h (planning estimate), SNR = 1 | sampled shell fraction | 0.004003 | 1 | calculated | sim.foreground_wedge | DEC-005 |
| wdg_hz_dec005_placeholder_10000_snr_5_nc | compact core, horizon line, DEC-005 30 m^2 placeholder, 10000 h (planning estimate), SNR = 5 | cluster threshold | 1019070 | count | calculated | sim.foreground_wedge | DEC-005 |
| wdg_hz_dec005_placeholder_10000_snr_5_land_low | compact core, horizon line, DEC-005 30 m^2 placeholder, 10000 h (planning estimate), SNR = 5 | low-battery Starship 100 t landings | 7703 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_dec005_placeholder_10000_snr_5_land_high | compact core, horizon line, DEC-005 30 m^2 placeholder, 10000 h (planning estimate), SNR = 5 | high-battery Starship 100 t landings | 26430 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_dec005_placeholder_10000_snr_5_f | compact core, horizon line, DEC-005 30 m^2 placeholder, 10000 h (planning estimate), SNR = 5 | sampled shell fraction | 0.004003 | 1 | calculated | sim.foreground_wedge | DEC-005 |
| wdg_hz_package1_fullwave_1000_snr_1_nc | compact core, horizon line, Package 1 full-wave, 1000 h (planning estimate, published), SNR = 1 | cluster threshold | 11045825 | count | calculated | sim.foreground_wedge | DEC-008 |
| wdg_hz_package1_fullwave_1000_snr_1_land_low | compact core, horizon line, Package 1 full-wave, 1000 h (planning estimate, published), SNR = 1 | low-battery Starship 100 t landings | 83491 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_package1_fullwave_1000_snr_1_land_high | compact core, horizon line, Package 1 full-wave, 1000 h (planning estimate, published), SNR = 1 | high-battery Starship 100 t landings | 286477 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_package1_fullwave_1000_snr_1_f | compact core, horizon line, Package 1 full-wave, 1000 h (planning estimate, published), SNR = 1 | sampled shell fraction | 0.004003 | 1 | calculated | sim.foreground_wedge | DEC-008 |
| wdg_hz_package1_fullwave_1000_snr_5_nc | compact core, horizon line, Package 1 full-wave, 1000 h (planning estimate, published), SNR = 5 | cluster threshold | 55229122 | count | calculated | sim.foreground_wedge | DEC-008 |
| wdg_hz_package1_fullwave_1000_snr_5_land_low | compact core, horizon line, Package 1 full-wave, 1000 h (planning estimate, published), SNR = 5 | low-battery Starship 100 t landings | 417455 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_package1_fullwave_1000_snr_5_land_high | compact core, horizon line, Package 1 full-wave, 1000 h (planning estimate, published), SNR = 5 | high-battery Starship 100 t landings | 1432383 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_package1_fullwave_1000_snr_5_f | compact core, horizon line, Package 1 full-wave, 1000 h (planning estimate, published), SNR = 5 | sampled shell fraction | 0.004003 | 1 | calculated | sim.foreground_wedge | DEC-008 |
| wdg_hz_package1_fullwave_5000_snr_1_nc | compact core, horizon line, Package 1 full-wave, 5000 h (planning estimate), SNR = 1 | cluster threshold | 2209165 | count | calculated | sim.foreground_wedge | DEC-008 |
| wdg_hz_package1_fullwave_5000_snr_1_land_low | compact core, horizon line, Package 1 full-wave, 5000 h (planning estimate), SNR = 1 | low-battery Starship 100 t landings | 16699 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_package1_fullwave_5000_snr_1_land_high | compact core, horizon line, Package 1 full-wave, 5000 h (planning estimate), SNR = 1 | high-battery Starship 100 t landings | 57296 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_package1_fullwave_5000_snr_1_f | compact core, horizon line, Package 1 full-wave, 5000 h (planning estimate), SNR = 1 | sampled shell fraction | 0.004003 | 1 | calculated | sim.foreground_wedge | DEC-008 |
| wdg_hz_package1_fullwave_5000_snr_5_nc | compact core, horizon line, Package 1 full-wave, 5000 h (planning estimate), SNR = 5 | cluster threshold | 11045825 | count | calculated | sim.foreground_wedge | DEC-008 |
| wdg_hz_package1_fullwave_5000_snr_5_land_low | compact core, horizon line, Package 1 full-wave, 5000 h (planning estimate), SNR = 5 | low-battery Starship 100 t landings | 83491 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_package1_fullwave_5000_snr_5_land_high | compact core, horizon line, Package 1 full-wave, 5000 h (planning estimate), SNR = 5 | high-battery Starship 100 t landings | 286477 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_package1_fullwave_5000_snr_5_f | compact core, horizon line, Package 1 full-wave, 5000 h (planning estimate), SNR = 5 | sampled shell fraction | 0.004003 | 1 | calculated | sim.foreground_wedge | DEC-008 |
| wdg_hz_package1_fullwave_10000_snr_1_nc | compact core, horizon line, Package 1 full-wave, 10000 h (planning estimate), SNR = 1 | cluster threshold | 1104583 | count | calculated | sim.foreground_wedge | DEC-008 |
| wdg_hz_package1_fullwave_10000_snr_1_land_low | compact core, horizon line, Package 1 full-wave, 10000 h (planning estimate), SNR = 1 | low-battery Starship 100 t landings | 8350 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_package1_fullwave_10000_snr_1_land_high | compact core, horizon line, Package 1 full-wave, 10000 h (planning estimate), SNR = 1 | high-battery Starship 100 t landings | 28648 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_package1_fullwave_10000_snr_1_f | compact core, horizon line, Package 1 full-wave, 10000 h (planning estimate), SNR = 1 | sampled shell fraction | 0.004003 | 1 | calculated | sim.foreground_wedge | DEC-008 |
| wdg_hz_package1_fullwave_10000_snr_5_nc | compact core, horizon line, Package 1 full-wave, 10000 h (planning estimate), SNR = 5 | cluster threshold | 5522913 | count | calculated | sim.foreground_wedge | DEC-008 |
| wdg_hz_package1_fullwave_10000_snr_5_land_low | compact core, horizon line, Package 1 full-wave, 10000 h (planning estimate), SNR = 5 | low-battery Starship 100 t landings | 41746 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_package1_fullwave_10000_snr_5_land_high | compact core, horizon line, Package 1 full-wave, 10000 h (planning estimate), SNR = 5 | high-battery Starship 100 t landings | 143239 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_package1_fullwave_10000_snr_5_f | compact core, horizon line, Package 1 full-wave, 10000 h (planning estimate), SNR = 5 | sampled shell fraction | 0.004003 | 1 | calculated | sim.foreground_wedge | DEC-008 |
| wdg_hz_dec008_e1_1000_snr_1_nc | compact core, horizon line, DEC-008 E1, 1000 h (planning estimate, published), SNR = 1 | cluster threshold | 28871824 | count | calculated | sim.foreground_wedge | DEC-008 |
| wdg_hz_dec008_e1_1000_snr_1_land_low | compact core, horizon line, DEC-008 E1, 1000 h (planning estimate, published), SNR = 1 | low-battery Starship 100 t landings | 218231 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_dec008_e1_1000_snr_1_land_high | compact core, horizon line, DEC-008 E1, 1000 h (planning estimate, published), SNR = 1 | high-battery Starship 100 t landings | 748799 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_dec008_e1_1000_snr_1_f | compact core, horizon line, DEC-008 E1, 1000 h (planning estimate, published), SNR = 1 | sampled shell fraction | 0.004003 | 1 | calculated | sim.foreground_wedge | DEC-008 |
| wdg_hz_dec008_e1_1000_snr_5_nc | compact core, horizon line, DEC-008 E1, 1000 h (planning estimate, published), SNR = 5 | cluster threshold | 144359120 | count | calculated | sim.foreground_wedge | DEC-008 |
| wdg_hz_dec008_e1_1000_snr_5_land_low | compact core, horizon line, DEC-008 E1, 1000 h (planning estimate, published), SNR = 5 | low-battery Starship 100 t landings | 1091152 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_dec008_e1_1000_snr_5_land_high | compact core, horizon line, DEC-008 E1, 1000 h (planning estimate, published), SNR = 5 | high-battery Starship 100 t landings | 3743995 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_dec008_e1_1000_snr_5_f | compact core, horizon line, DEC-008 E1, 1000 h (planning estimate, published), SNR = 5 | sampled shell fraction | 0.004003 | 1 | calculated | sim.foreground_wedge | DEC-008 |
| wdg_hz_dec008_e1_5000_snr_1_nc | compact core, horizon line, DEC-008 E1, 5000 h (planning estimate), SNR = 1 | cluster threshold | 5774365 | count | calculated | sim.foreground_wedge | DEC-008 |
| wdg_hz_dec008_e1_5000_snr_1_land_low | compact core, horizon line, DEC-008 E1, 5000 h (planning estimate), SNR = 1 | low-battery Starship 100 t landings | 43647 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_dec008_e1_5000_snr_1_land_high | compact core, horizon line, DEC-008 E1, 5000 h (planning estimate), SNR = 1 | high-battery Starship 100 t landings | 149760 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_dec008_e1_5000_snr_1_f | compact core, horizon line, DEC-008 E1, 5000 h (planning estimate), SNR = 1 | sampled shell fraction | 0.004003 | 1 | calculated | sim.foreground_wedge | DEC-008 |
| wdg_hz_dec008_e1_5000_snr_5_nc | compact core, horizon line, DEC-008 E1, 5000 h (planning estimate), SNR = 5 | cluster threshold | 28871824 | count | calculated | sim.foreground_wedge | DEC-008 |
| wdg_hz_dec008_e1_5000_snr_5_land_low | compact core, horizon line, DEC-008 E1, 5000 h (planning estimate), SNR = 5 | low-battery Starship 100 t landings | 218231 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_dec008_e1_5000_snr_5_land_high | compact core, horizon line, DEC-008 E1, 5000 h (planning estimate), SNR = 5 | high-battery Starship 100 t landings | 748799 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_dec008_e1_5000_snr_5_f | compact core, horizon line, DEC-008 E1, 5000 h (planning estimate), SNR = 5 | sampled shell fraction | 0.004003 | 1 | calculated | sim.foreground_wedge | DEC-008 |
| wdg_hz_dec008_e1_10000_snr_1_nc | compact core, horizon line, DEC-008 E1, 10000 h (planning estimate), SNR = 1 | cluster threshold | 2887183 | count | calculated | sim.foreground_wedge | DEC-008 |
| wdg_hz_dec008_e1_10000_snr_1_land_low | compact core, horizon line, DEC-008 E1, 10000 h (planning estimate), SNR = 1 | low-battery Starship 100 t landings | 21824 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_dec008_e1_10000_snr_1_land_high | compact core, horizon line, DEC-008 E1, 10000 h (planning estimate), SNR = 1 | high-battery Starship 100 t landings | 74880 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_dec008_e1_10000_snr_1_f | compact core, horizon line, DEC-008 E1, 10000 h (planning estimate), SNR = 1 | sampled shell fraction | 0.004003 | 1 | calculated | sim.foreground_wedge | DEC-008 |
| wdg_hz_dec008_e1_10000_snr_5_nc | compact core, horizon line, DEC-008 E1, 10000 h (planning estimate), SNR = 5 | cluster threshold | 14435912 | count | calculated | sim.foreground_wedge | DEC-008 |
| wdg_hz_dec008_e1_10000_snr_5_land_low | compact core, horizon line, DEC-008 E1, 10000 h (planning estimate), SNR = 5 | low-battery Starship 100 t landings | 109116 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_dec008_e1_10000_snr_5_land_high | compact core, horizon line, DEC-008 E1, 10000 h (planning estimate), SNR = 5 | high-battery Starship 100 t landings | 374400 | count | calculated | sim.foreground_wedge | DEC-010 |
| wdg_hz_dec008_e1_10000_snr_5_f | compact core, horizon line, DEC-008 E1, 10000 h (planning estimate), SNR = 5 | sampled shell fraction | 0.004003 | 1 | calculated | sim.foreground_wedge | DEC-008 |

## Calibration smoothing

Headline allowances are the minima of the six-point shell and window grid (half-widths 0.050000, 0.065000, 0.080000 Mpc^-1; blackman-harris and mixed windows; planning estimates). Equal allowances keep the first grid point. The nominal smoothed 17 MHz allowance is not the headline. The PR #25 review found that it depended strongly on the shell edge and window. A cost-limited smoother is retained only when the absolute signal-amplitude bias is at most 0.010000 and the super-horizon flat-signal fraction is at most 0.200000 (planning estimates). On the horizon SNR = 1 budget (planning estimate), the unsmoothed conservative allowance is 0.47x the PR #24 nominal at 27.315495 MHz and 0.77x at 5.000000 MHz (calculated ratios, shown to two decimal places). DEC-009 is unchanged. Issues #11 and #13 remain open.

| ID | Item | Quantity | Value | Unit | Class | Module | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| cs_shell_half | shell and window grid half-width | half-width | 0.050000 | Mpc^-1 | planning estimate | sim.cal_smoothing | DEC-009 |
| cs_shell_mid | shell and window grid half-width | half-width | 0.065000 | Mpc^-1 | planning estimate | sim.cal_smoothing | DEC-009 |
| cs_shell_wide | shell and window grid half-width | half-width | 0.080000 | Mpc^-1 | planning estimate | sim.cal_smoothing | DEC-009 |
| cs_window_bh | nominal delay window | window | blackman-harris | 1 | planning estimate | sim.cal_smoothing | DEC-009 |
| cs_window_mixed | mixed delay window, 0.850000 Blackman-Harris plus 0.150000 rectangular, RMS-normalized again | window | mixed | 1 | planning estimate | sim.cal_smoothing | DEC-009 |
| cs_mixed_bh_weight | mixed-window Blackman-Harris weight before the second RMS normalization | weight | 0.850000 | 1 | planning estimate | sim.cal_smoothing | DEC-009 |
| cs_mixed_rect_weight | mixed-window rectangular weight before the second RMS normalization | weight | 0.150000 | 1 | planning estimate | sim.cal_smoothing | DEC-009 |
| cs_bias_limit | cost-limited smoother, absolute signal-amplitude bias | limit | 0.010000 | 1 | planning estimate | sim.cal_smoothing | DEC-009 |
| cs_power_limit | cost-limited smoother, flat-signal power beyond the horizon | limit | 0.200000 | 1 | planning estimate | sim.cal_smoothing | DEC-009 |
| cs_hera_low | HERA low level | reference placement length | 0.004000 | m | published | sim.cal_smoothing | DEC-009 |
| cs_hera_mid | HERA fiducial level | reference placement length | 0.020000 | m | published | sim.cal_smoothing | DEC-009 |
| cs_hera_high | HERA high level | reference placement length | 0.100000 | m | published | sim.cal_smoothing | DEC-009 |
| cs_dec009_low | DEC-009 low edge | reference placement length | 0.050000 | m | planning estimate | sim.cal_smoothing | DEC-009 |
| cs_dec009_high | DEC-009 high edge | reference placement length | 0.200000 | m | planning estimate | sim.cal_smoothing | DEC-009 |
| cs_dex_horizontal | DEX location | reference placement length | 0.300000 | m | published | sim.placement_tolerance | DEC-009 |
| cs_dex_planarity | DEX planarity | reference placement length | 0.190000 | m | published | sim.placement_tolerance | DEC-009 |
| cs_head_h1_5p000000 | 5.000000 MHz, horizon SNR = 1, unsmoothed conservative minimum, headline, half-width 0.080000 Mpc^-1, blackman-harris | conservative allowance | 1.148e-8 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_head_h5_5p000000 | 5.000000 MHz, horizon SNR = 5, unsmoothed conservative minimum, headline, half-width 0.080000 Mpc^-1, blackman-harris | conservative allowance | 4.910e-9 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_head_b1_5p000000 | 5.000000 MHz, buffer SNR = 1, unsmoothed conservative minimum, headline, half-width 0.050000 Mpc^-1, blackman-harris | conservative allowance | 2.108e-8 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_head_b5_5p000000 | 5.000000 MHz, buffer SNR = 5, unsmoothed conservative minimum, headline, half-width 0.050000 Mpc^-1, blackman-harris | conservative allowance | 8.468e-9 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_head_h1_17p000000 | 17.000000 MHz, horizon SNR = 1, unsmoothed conservative minimum, headline, half-width 0.080000 Mpc^-1, blackman-harris | conservative allowance | 2.123e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_head_h5_17p000000 | 17.000000 MHz, horizon SNR = 5, unsmoothed conservative minimum, headline, half-width 0.080000 Mpc^-1, blackman-harris | conservative allowance | 9.403e-8 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_head_b1_17p000000 | 17.000000 MHz, buffer SNR = 1, unsmoothed conservative minimum, headline, half-width 0.050000 Mpc^-1, blackman-harris | conservative allowance | 7.589e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_head_b5_17p000000 | 17.000000 MHz, buffer SNR = 5, unsmoothed conservative minimum, headline, half-width 0.050000 Mpc^-1, blackman-harris | conservative allowance | 3.371e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_head_h1_27p315495 | 27.315495 MHz, horizon SNR = 1, unsmoothed conservative minimum, headline, half-width 0.080000 Mpc^-1, mixed | conservative allowance | 7.499e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_head_h5_27p315495 | 27.315495 MHz, horizon SNR = 5, unsmoothed conservative minimum, headline, half-width 0.080000 Mpc^-1, mixed | conservative allowance | 2.999e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_head_b1_27p315495 | 27.315495 MHz, buffer SNR = 1, unsmoothed conservative minimum, headline, half-width 0.050000 Mpc^-1, mixed | conservative allowance | 2.418e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_head_b5_27p315495 | 27.315495 MHz, buffer SNR = 5, unsmoothed conservative minimum, headline, half-width 0.050000 Mpc^-1, mixed | conservative allowance | 1.134e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_head_h1_50p000000 | 50.000000 MHz, horizon SNR = 1, unsmoothed conservative minimum, headline, half-width 0.065000 Mpc^-1, mixed | conservative allowance | 4.361e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_head_h5_50p000000 | 50.000000 MHz, horizon SNR = 5, unsmoothed conservative minimum, headline, half-width 0.065000 Mpc^-1, mixed | conservative allowance | 1.936e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_head_b1_50p000000 | 50.000000 MHz, buffer SNR = 1, unsmoothed conservative minimum, headline, half-width 0.065000 Mpc^-1, mixed | conservative allowance | 1.126e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_head_b5_50p000000 | 50.000000 MHz, buffer SNR = 5, unsmoothed conservative minimum, headline, half-width 0.065000 Mpc^-1, mixed | conservative allowance | 4.967e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_ratio_h1_5p000000 | 5.000000 MHz, horizon SNR = 1, conservative unsmoothed / PR #24 nominal | ratio to PR #24 nominal | 7.671e-1 | 1 | calculated | sim.cal_smoothing | DEC-009 |
| cs_ratio_h1_17p000000 | 17.000000 MHz, horizon SNR = 1, conservative unsmoothed / PR #24 nominal | ratio to PR #24 nominal | 5.596e-1 | 1 | calculated | sim.cal_smoothing | DEC-009 |
| cs_ratio_h1_27p315495 | 27.315495 MHz, horizon SNR = 1, conservative unsmoothed / PR #24 nominal | ratio to PR #24 nominal | 4.724e-1 | 1 | calculated | sim.cal_smoothing | DEC-009 |
| cs_ratio_h1_50p000000 | 50.000000 MHz, horizon SNR = 1, conservative unsmoothed / PR #24 nominal | ratio to PR #24 nominal | 6.608e-1 | 1 | calculated | sim.cal_smoothing | DEC-009 |
| cs_ach_real_5p000000 | 5.000000 MHz, horizon SNR = 1, cost-limited, method poly:1 | cost-limited allowance | 1.053e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_ach_h5_5p000000 | 5.000000 MHz, horizon SNR = 5, cost-limited, method poly:1 | cost-limited allowance | 4.704e-8 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_ach_b1_5p000000 | 5.000000 MHz, buffer SNR = 1, cost-limited, method delay:1.000000 | cost-limited allowance | 1.174e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_ach_b5_5p000000 | 5.000000 MHz, buffer SNR = 5, cost-limited, method delay:1.000000 | cost-limited allowance | 5.259e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_ach_real_17p000000 | 17.000000 MHz, horizon SNR = 1, cost-limited, method poly:1 | cost-limited allowance | 1.451e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_ach_h5_17p000000 | 17.000000 MHz, horizon SNR = 5, cost-limited, method poly:1 | cost-limited allowance | 6.353e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_ach_b1_17p000000 | 17.000000 MHz, buffer SNR = 1, cost-limited, method delay:1.000000 | cost-limited allowance | 1.216e-5 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_ach_b5_17p000000 | 17.000000 MHz, buffer SNR = 5, cost-limited, method delay:1.000000 | cost-limited allowance | 5.516e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_ach_real_27p315495 | 27.315495 MHz, horizon SNR = 1, cost-limited, method poly:1 | cost-limited allowance | 2.994e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_ach_h5_27p315495 | 27.315495 MHz, horizon SNR = 5, cost-limited, method poly:1 | cost-limited allowance | 1.373e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_ach_b1_27p315495 | 27.315495 MHz, buffer SNR = 1, cost-limited, method poly:1 | cost-limited allowance | 1.682e-5 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_ach_b5_27p315495 | 27.315495 MHz, buffer SNR = 5, cost-limited, method poly:1 | cost-limited allowance | 7.520e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_ach_real_50p000000 | 50.000000 MHz, horizon SNR = 1, cost-limited, method poly:1 | cost-limited allowance | 2.067e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_ach_h5_50p000000 | 50.000000 MHz, horizon SNR = 5, cost-limited, method poly:1 | cost-limited allowance | 1.035e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_ach_b1_50p000000 | 50.000000 MHz, buffer SNR = 1, cost-limited, method poly:1 | cost-limited allowance | 8.887e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_ach_b5_50p000000 | 50.000000 MHz, buffer SNR = 5, cost-limited, method poly:1 | cost-limited allowance | 3.500e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_span_cost_min | smallest cost-limited four-source allowance; 5.000000 MHz, horizon SNR = 5, cost-limited, method poly:1 | span endpoint | 4.704e-8 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_span_cost_max | largest cost-limited four-source allowance; 27.315495 MHz, buffer SNR = 1, cost-limited, method poly:1 | span endpoint | 1.682e-5 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_span_snr1_min | smallest cost-limited horizon or buffer SNR = 1 allowance; 5.000000 MHz, horizon SNR = 1, cost-limited, method poly:1 | span endpoint | 1.053e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_span_snr1_max | largest cost-limited horizon or buffer SNR = 1 allowance; 27.315495 MHz, buffer SNR = 1, cost-limited, method poly:1 | span endpoint | 1.682e-5 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_span_raw_min | smallest unsmoothed conservative allowance; 5.000000 MHz, horizon SNR = 5, unsmoothed conservative, method unsmoothed | span endpoint | 4.910e-9 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_span_raw_max | largest unsmoothed conservative allowance; 27.315495 MHz, buffer SNR = 1, unsmoothed conservative, method unsmoothed | span endpoint | 2.418e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_span_all_min | smallest of the cost-limited and unsmoothed conservative allowances; 5.000000 MHz, horizon SNR = 5, unsmoothed conservative, method unsmoothed | span endpoint | 4.910e-9 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_span_all_max | largest of the cost-limited and unsmoothed conservative allowances; 27.315495 MHz, buffer SNR = 1, cost-limited, method poly:1 | span endpoint | 1.682e-5 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_span_h1_ratio_min | smallest horizon SNR = 1 conservative / PR #24 ratio at 27.315495 MHz | span endpoint | 4.724e-1 | 1 | calculated | sim.cal_smoothing | DEC-009 |
| cs_span_h1_ratio_max | largest horizon SNR = 1 conservative / PR #24 ratio at 5.000000 MHz | span endpoint | 7.671e-1 | 1 | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h1_5p000000_0p050000_bh | 5.000000 MHz, horizon SNR = 1, unsmoothed, PR #24 nominal shell (half-width 0.050000 Mpc^-1, Blackman-Harris), not the headline | grid allowance | 1.496e-8 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h1_5p000000_0p050000_mx | 5.000000 MHz, horizon SNR = 1, unsmoothed, sensitivity grid point, half-width 0.050000 Mpc^-1, mixed | grid allowance | 1.521e-8 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h1_5p000000_0p065000_bh | 5.000000 MHz, horizon SNR = 1, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, blackman-harris | grid allowance | 1.311e-8 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h1_5p000000_0p065000_mx | 5.000000 MHz, horizon SNR = 1, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, mixed | grid allowance | 1.335e-8 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h1_5p000000_0p080000_bh | 5.000000 MHz, horizon SNR = 1, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, blackman-harris | grid allowance | 1.148e-8 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h1_5p000000_0p080000_mx | 5.000000 MHz, horizon SNR = 1, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, mixed | grid allowance | 1.171e-8 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h5_5p000000_0p050000_bh | 5.000000 MHz, horizon SNR = 5, unsmoothed, PR #24 nominal shell (half-width 0.050000 Mpc^-1, Blackman-Harris), not the headline | grid allowance | 6.193e-9 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h5_5p000000_0p050000_mx | 5.000000 MHz, horizon SNR = 5, unsmoothed, sensitivity grid point, half-width 0.050000 Mpc^-1, mixed | grid allowance | 6.298e-9 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h5_5p000000_0p065000_bh | 5.000000 MHz, horizon SNR = 5, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, blackman-harris | grid allowance | 5.510e-9 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h5_5p000000_0p065000_mx | 5.000000 MHz, horizon SNR = 5, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, mixed | grid allowance | 5.612e-9 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h5_5p000000_0p080000_bh | 5.000000 MHz, horizon SNR = 5, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, blackman-harris | grid allowance | 4.910e-9 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h5_5p000000_0p080000_mx | 5.000000 MHz, horizon SNR = 5, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, mixed | grid allowance | 5.005e-9 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b1_5p000000_0p050000_bh | 5.000000 MHz, buffer SNR = 1, unsmoothed, PR #24 nominal shell (half-width 0.050000 Mpc^-1, Blackman-Harris), not the headline | grid allowance | 2.108e-8 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b1_5p000000_0p050000_mx | 5.000000 MHz, buffer SNR = 1, unsmoothed, sensitivity grid point, half-width 0.050000 Mpc^-1, mixed | grid allowance | 2.142e-8 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b1_5p000000_0p065000_bh | 5.000000 MHz, buffer SNR = 1, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, blackman-harris | grid allowance | 2.108e-8 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b1_5p000000_0p065000_mx | 5.000000 MHz, buffer SNR = 1, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, mixed | grid allowance | 2.142e-8 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b1_5p000000_0p080000_bh | 5.000000 MHz, buffer SNR = 1, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, blackman-harris | grid allowance | 2.108e-8 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b1_5p000000_0p080000_mx | 5.000000 MHz, buffer SNR = 1, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, mixed | grid allowance | 2.142e-8 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b5_5p000000_0p050000_bh | 5.000000 MHz, buffer SNR = 5, unsmoothed, PR #24 nominal shell (half-width 0.050000 Mpc^-1, Blackman-Harris), not the headline | grid allowance | 8.468e-9 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b5_5p000000_0p050000_mx | 5.000000 MHz, buffer SNR = 5, unsmoothed, sensitivity grid point, half-width 0.050000 Mpc^-1, mixed | grid allowance | 8.609e-9 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b5_5p000000_0p065000_bh | 5.000000 MHz, buffer SNR = 5, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, blackman-harris | grid allowance | 8.468e-9 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b5_5p000000_0p065000_mx | 5.000000 MHz, buffer SNR = 5, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, mixed | grid allowance | 8.609e-9 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b5_5p000000_0p080000_bh | 5.000000 MHz, buffer SNR = 5, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, blackman-harris | grid allowance | 8.468e-9 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b5_5p000000_0p080000_mx | 5.000000 MHz, buffer SNR = 5, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, mixed | grid allowance | 8.609e-9 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h1_17p000000_0p050000_bh | 17.000000 MHz, horizon SNR = 1, unsmoothed, PR #24 nominal shell (half-width 0.050000 Mpc^-1, Blackman-Harris), not the headline | grid allowance | 3.795e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h1_17p000000_0p050000_mx | 17.000000 MHz, horizon SNR = 1, unsmoothed, sensitivity grid point, half-width 0.050000 Mpc^-1, mixed | grid allowance | 3.919e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h1_17p000000_0p065000_bh | 17.000000 MHz, horizon SNR = 1, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, blackman-harris | grid allowance | 2.479e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h1_17p000000_0p065000_mx | 17.000000 MHz, horizon SNR = 1, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, mixed | grid allowance | 2.560e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h1_17p000000_0p080000_bh | 17.000000 MHz, horizon SNR = 1, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, blackman-harris | grid allowance | 2.123e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h1_17p000000_0p080000_mx | 17.000000 MHz, horizon SNR = 1, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, mixed | grid allowance | 2.172e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h5_17p000000_0p050000_bh | 17.000000 MHz, horizon SNR = 5, unsmoothed, PR #24 nominal shell (half-width 0.050000 Mpc^-1, Blackman-Harris), not the headline | grid allowance | 1.701e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h5_17p000000_0p050000_mx | 17.000000 MHz, horizon SNR = 5, unsmoothed, sensitivity grid point, half-width 0.050000 Mpc^-1, mixed | grid allowance | 1.756e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h5_17p000000_0p065000_bh | 17.000000 MHz, horizon SNR = 5, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, blackman-harris | grid allowance | 1.094e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h5_17p000000_0p065000_mx | 17.000000 MHz, horizon SNR = 5, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, mixed | grid allowance | 1.131e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h5_17p000000_0p080000_bh | 17.000000 MHz, horizon SNR = 5, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, blackman-harris | grid allowance | 9.403e-8 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h5_17p000000_0p080000_mx | 17.000000 MHz, horizon SNR = 5, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, mixed | grid allowance | 9.597e-8 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b1_17p000000_0p050000_bh | 17.000000 MHz, buffer SNR = 1, unsmoothed, PR #24 nominal shell (half-width 0.050000 Mpc^-1, Blackman-Harris), not the headline | grid allowance | 7.589e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b1_17p000000_0p050000_mx | 17.000000 MHz, buffer SNR = 1, unsmoothed, sensitivity grid point, half-width 0.050000 Mpc^-1, mixed | grid allowance | 7.831e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b1_17p000000_0p065000_bh | 17.000000 MHz, buffer SNR = 1, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, blackman-harris | grid allowance | 7.589e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b1_17p000000_0p065000_mx | 17.000000 MHz, buffer SNR = 1, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, mixed | grid allowance | 7.831e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b1_17p000000_0p080000_bh | 17.000000 MHz, buffer SNR = 1, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, blackman-harris | grid allowance | 7.589e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b1_17p000000_0p080000_mx | 17.000000 MHz, buffer SNR = 1, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, mixed | grid allowance | 7.831e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b5_17p000000_0p050000_bh | 17.000000 MHz, buffer SNR = 5, unsmoothed, PR #24 nominal shell (half-width 0.050000 Mpc^-1, Blackman-Harris), not the headline | grid allowance | 3.371e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b5_17p000000_0p050000_mx | 17.000000 MHz, buffer SNR = 5, unsmoothed, sensitivity grid point, half-width 0.050000 Mpc^-1, mixed | grid allowance | 3.478e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b5_17p000000_0p065000_bh | 17.000000 MHz, buffer SNR = 5, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, blackman-harris | grid allowance | 3.371e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b5_17p000000_0p065000_mx | 17.000000 MHz, buffer SNR = 5, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, mixed | grid allowance | 3.478e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b5_17p000000_0p080000_bh | 17.000000 MHz, buffer SNR = 5, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, blackman-harris | grid allowance | 3.371e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b5_17p000000_0p080000_mx | 17.000000 MHz, buffer SNR = 5, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, mixed | grid allowance | 3.478e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h1_27p315495_0p050000_bh | 27.315495 MHz, horizon SNR = 1, unsmoothed, PR #24 nominal shell (half-width 0.050000 Mpc^-1, Blackman-Harris), not the headline | grid allowance | 1.587e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h1_27p315495_0p050000_mx | 27.315495 MHz, horizon SNR = 1, unsmoothed, sensitivity grid point, half-width 0.050000 Mpc^-1, mixed | grid allowance | 1.379e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h1_27p315495_0p065000_bh | 27.315495 MHz, horizon SNR = 1, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, blackman-harris | grid allowance | 1.172e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h1_27p315495_0p065000_mx | 27.315495 MHz, horizon SNR = 1, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, mixed | grid allowance | 1.064e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h1_27p315495_0p080000_bh | 27.315495 MHz, horizon SNR = 1, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, blackman-harris | grid allowance | 7.948e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h1_27p315495_0p080000_mx | 27.315495 MHz, horizon SNR = 1, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, mixed | grid allowance | 7.499e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h5_27p315495_0p050000_bh | 27.315495 MHz, horizon SNR = 5, unsmoothed, PR #24 nominal shell (half-width 0.050000 Mpc^-1, Blackman-Harris), not the headline | grid allowance | 6.915e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h5_27p315495_0p050000_mx | 27.315495 MHz, horizon SNR = 5, unsmoothed, sensitivity grid point, half-width 0.050000 Mpc^-1, mixed | grid allowance | 5.799e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h5_27p315495_0p065000_bh | 27.315495 MHz, horizon SNR = 5, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, blackman-harris | grid allowance | 4.745e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h5_27p315495_0p065000_mx | 27.315495 MHz, horizon SNR = 5, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, mixed | grid allowance | 4.230e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h5_27p315495_0p080000_bh | 27.315495 MHz, horizon SNR = 5, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, blackman-harris | grid allowance | 3.184e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h5_27p315495_0p080000_mx | 27.315495 MHz, horizon SNR = 5, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, mixed | grid allowance | 2.999e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b1_27p315495_0p050000_bh | 27.315495 MHz, buffer SNR = 1, unsmoothed, PR #24 nominal shell (half-width 0.050000 Mpc^-1, Blackman-Harris), not the headline | grid allowance | 3.091e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b1_27p315495_0p050000_mx | 27.315495 MHz, buffer SNR = 1, unsmoothed, sensitivity grid point, half-width 0.050000 Mpc^-1, mixed | grid allowance | 2.418e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b1_27p315495_0p065000_bh | 27.315495 MHz, buffer SNR = 1, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, blackman-harris | grid allowance | 3.091e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b1_27p315495_0p065000_mx | 27.315495 MHz, buffer SNR = 1, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, mixed | grid allowance | 2.418e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b1_27p315495_0p080000_bh | 27.315495 MHz, buffer SNR = 1, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, blackman-harris | grid allowance | 3.091e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b1_27p315495_0p080000_mx | 27.315495 MHz, buffer SNR = 1, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, mixed | grid allowance | 2.418e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b5_27p315495_0p050000_bh | 27.315495 MHz, buffer SNR = 5, unsmoothed, PR #24 nominal shell (half-width 0.050000 Mpc^-1, Blackman-Harris), not the headline | grid allowance | 1.451e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b5_27p315495_0p050000_mx | 27.315495 MHz, buffer SNR = 5, unsmoothed, sensitivity grid point, half-width 0.050000 Mpc^-1, mixed | grid allowance | 1.134e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b5_27p315495_0p065000_bh | 27.315495 MHz, buffer SNR = 5, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, blackman-harris | grid allowance | 1.451e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b5_27p315495_0p065000_mx | 27.315495 MHz, buffer SNR = 5, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, mixed | grid allowance | 1.134e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b5_27p315495_0p080000_bh | 27.315495 MHz, buffer SNR = 5, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, blackman-harris | grid allowance | 1.451e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b5_27p315495_0p080000_mx | 27.315495 MHz, buffer SNR = 5, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, mixed | grid allowance | 1.134e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h1_50p000000_0p050000_bh | 50.000000 MHz, horizon SNR = 1, unsmoothed, PR #24 nominal shell (half-width 0.050000 Mpc^-1, Blackman-Harris), not the headline | grid allowance | 6.599e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h1_50p000000_0p050000_mx | 50.000000 MHz, horizon SNR = 1, unsmoothed, sensitivity grid point, half-width 0.050000 Mpc^-1, mixed | grid allowance | 6.478e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h1_50p000000_0p065000_bh | 50.000000 MHz, horizon SNR = 1, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, blackman-harris | grid allowance | 4.552e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h1_50p000000_0p065000_mx | 50.000000 MHz, horizon SNR = 1, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, mixed | grid allowance | 4.361e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h1_50p000000_0p080000_bh | 50.000000 MHz, horizon SNR = 1, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, blackman-harris | grid allowance | 4.552e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h1_50p000000_0p080000_mx | 50.000000 MHz, horizon SNR = 1, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, mixed | grid allowance | 4.361e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h5_50p000000_0p050000_bh | 50.000000 MHz, horizon SNR = 5, unsmoothed, PR #24 nominal shell (half-width 0.050000 Mpc^-1, Blackman-Harris), not the headline | grid allowance | 2.851e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h5_50p000000_0p050000_mx | 50.000000 MHz, horizon SNR = 5, unsmoothed, sensitivity grid point, half-width 0.050000 Mpc^-1, mixed | grid allowance | 2.787e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h5_50p000000_0p065000_bh | 50.000000 MHz, horizon SNR = 5, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, blackman-harris | grid allowance | 2.013e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h5_50p000000_0p065000_mx | 50.000000 MHz, horizon SNR = 5, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, mixed | grid allowance | 1.936e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h5_50p000000_0p080000_bh | 50.000000 MHz, horizon SNR = 5, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, blackman-harris | grid allowance | 2.013e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_h5_50p000000_0p080000_mx | 50.000000 MHz, horizon SNR = 5, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, mixed | grid allowance | 1.936e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b1_50p000000_0p050000_bh | 50.000000 MHz, buffer SNR = 1, unsmoothed, PR #24 nominal shell (half-width 0.050000 Mpc^-1, Blackman-Harris), not the headline | grid allowance | 1.256e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b1_50p000000_0p050000_mx | 50.000000 MHz, buffer SNR = 1, unsmoothed, sensitivity grid point, half-width 0.050000 Mpc^-1, mixed | grid allowance | 1.235e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b1_50p000000_0p065000_bh | 50.000000 MHz, buffer SNR = 1, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, blackman-harris | grid allowance | 1.161e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b1_50p000000_0p065000_mx | 50.000000 MHz, buffer SNR = 1, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, mixed | grid allowance | 1.126e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b1_50p000000_0p080000_bh | 50.000000 MHz, buffer SNR = 1, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, blackman-harris | grid allowance | 1.161e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b1_50p000000_0p080000_mx | 50.000000 MHz, buffer SNR = 1, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, mixed | grid allowance | 1.126e-6 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b5_50p000000_0p050000_bh | 50.000000 MHz, buffer SNR = 5, unsmoothed, PR #24 nominal shell (half-width 0.050000 Mpc^-1, Blackman-Harris), not the headline | grid allowance | 5.732e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b5_50p000000_0p050000_mx | 50.000000 MHz, buffer SNR = 5, unsmoothed, sensitivity grid point, half-width 0.050000 Mpc^-1, mixed | grid allowance | 5.577e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b5_50p000000_0p065000_bh | 50.000000 MHz, buffer SNR = 5, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, blackman-harris | grid allowance | 5.203e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b5_50p000000_0p065000_mx | 50.000000 MHz, buffer SNR = 5, unsmoothed, sensitivity grid point, half-width 0.065000 Mpc^-1, mixed | grid allowance | 4.967e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b5_50p000000_0p080000_bh | 50.000000 MHz, buffer SNR = 5, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, blackman-harris | grid allowance | 5.203e-7 | m | calculated | sim.cal_smoothing | DEC-009 |
| cs_grid_b5_50p000000_0p080000_mx | 50.000000 MHz, buffer SNR = 5, unsmoothed, sensitivity grid point, half-width 0.080000 Mpc^-1, mixed | grid allowance | 4.967e-7 | m | calculated | sim.cal_smoothing | DEC-009 |

## Position calibration

Joint solution of element positions and degree-1 log-gains on the diffuse sky, from sim.position_cal (calculated). The solver treats each clock band separately. A joint multi-band Cramér-Rao bound shares the element positions and keeps a degree-1 log-gain in each band. The bands are independent, so the shared-position information is the sum of the per-band position information after those gains are marginalized (calculated). That bound is not a demonstrated solver result. At epsilon = 0 the joint solve recovers a 0.200000 m start to 3.554e-14 m through 1.845e-13 m (calculated). At 50.000000 MHz and epsilon = 0 the joint recovered RMS is 8.186e-13 m at sigma 1.000e-7 m, 8.403e-11 m at 1.000e-6 m, and 7.198e-9 m at 1.000e-5 m, against 3.554e-14 m at 0.200000 m (calculated). That elevation is an iteration-cap residual, not a stopping-tolerance residual. At epsilon = 0 the cap is 1 when sigma is at most 1.000e-5 m and 2 at 1.000e-4 m. The residual stays far below the PR #25 allowance of 2.067e-6 m at this frequency (calculated). The largest fractional sky-model error that still lets the joint horizon SNR = 1 allowance reach 0.050000 m is 5.000000 MHz 0; 17.000000 MHz 1.000e-7; 27.315495 MHz 1.000e-6; 50.000000 MHz 1.000e-6 (calculated). The stricter figure, horizon and buffer at SNR = 1 and SNR = 5, is 5.000000 MHz 0; 17.000000 MHz 1.000e-8; 27.315495 MHz 1.000e-7; 50.000000 MHz 1.000e-7 (calculated). The epsilon grid is decade-spaced (0, 1.000e-8, 1.000e-7, 1.000e-6, 1.000e-5, 1.000e-4, 0.001000, 0.010000; planning estimate), so these tolerances are resolved only to within a decade (calculated). The per-band bound meets the PR #25 allowance at 27.315495 MHz at 1000 h, 17.000000 MHz at 10000 h, 27.315495 MHz at 10000 h, 50.000000 MHz at 10000 h, and does not meet it at 5.000000 MHz at 1000 h, 17.000000 MHz at 1000 h, 50.000000 MHz at 1000 h, 5.000000 MHz at 10000 h (calculated). The shared-position bound is 1.348e-6 m at 1000 h and 4.263e-7 m at 10000 h (calculated). The joint bound changes the per-band result at 17.000000 MHz at 1000 h (does not meet per band, meets for the joint bound); 50.000000 MHz at 1000 h (does not meet per band, meets for the joint bound) (calculated). DEC-011 is accepted by N Oliver on 2026-12-31 as a reversible decision-point baseline with reliance gated. Gate 1, the shared-position multi-band solver, is demonstrated; gate 2 has a first realisation with documented limitations; gate 3 is met by N Oliver's 2027-01-01 explicit acceptance that the PR #25 conservative allowance is not met at 5 MHz on the present grid; DEC-013 is pending; and DEC-010 is not relaxed. The numerical allowance is not met. The DEC-010 placement tolerance is not relaxed until a shared-position multi-band solver is demonstrated and the sky-model sensitivity is re-quantified. DEC-009 and DEC-010 remain accepted. 5 MHz does not close.

| ID | Item | Quantity | Value | Unit | Class | Module | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| pc_rms020_5p000000 | 5.000000 MHz, joint solve, epsilon = 0, start sigma 0.200000 m | recovered position RMS | 1.845e-13 | m | calculated | sim.position_cal | DEC-011 |
| pc_eps_h1_5p000000 | 5.000000 MHz, largest epsilon with joint horizon SNR = 1 allowance at 0.050000 m; decade grid | fractional sky-model error | 0 | 1 | calculated | sim.position_cal | DEC-011 |
| pc_eps_all_5p000000 | 5.000000 MHz, largest epsilon with all four joint budgets at 0.050000 m; decade grid | fractional sky-model error | 0 | 1 | calculated | sim.position_cal | DEC-011 |
| pc_pr25_5p000000 | 5.000000 MHz, PR #25 degree-1 conservative horizon SNR = 1 | allowance | 1.053e-7 | m | calculated | sim.position_cal | DEC-011 |
| pc_hours_pr25_5p000000 | 5.000000 MHz, first grid hour whose per-band CRLB is at or below the PR #25 allowance | integration | none | h | calculated | sim.position_cal | DEC-011 |
| pc_crlb_1000_5p000000 | 5.000000 MHz, per-band Cramér-Rao bound at 1000 h | position RMS | 1.179e-5 | m | calculated | sim.position_cal | DEC-011 |
| pc_band_meets_1000_5p000000 | 5.000000 MHz, per-band bound against the PR #25 allowance at 1000 h | comparison | does not meet | text | calculated | sim.position_cal | DEC-011 |
| pc_joint_meets_1000_5p000000 | 5.000000 MHz, joint multi-band bound against the PR #25 allowance at 1000 h | comparison | does not meet | text | calculated | sim.position_cal | DEC-011 |
| pc_crlb_10000_5p000000 | 5.000000 MHz, per-band Cramér-Rao bound at 10000 h | position RMS | 3.727e-6 | m | calculated | sim.position_cal | DEC-011 |
| pc_band_meets_10000_5p000000 | 5.000000 MHz, per-band bound against the PR #25 allowance at 10000 h | comparison | does not meet | text | calculated | sim.position_cal | DEC-011 |
| pc_joint_meets_10000_5p000000 | 5.000000 MHz, joint multi-band bound against the PR #25 allowance at 10000 h | comparison | does not meet | text | calculated | sim.position_cal | DEC-011 |
| pc_rms020_17p000000 | 17.000000 MHz, joint solve, epsilon = 0, start sigma 0.200000 m | recovered position RMS | 8.412e-14 | m | calculated | sim.position_cal | DEC-011 |
| pc_eps_h1_17p000000 | 17.000000 MHz, largest epsilon with joint horizon SNR = 1 allowance at 0.050000 m; decade grid | fractional sky-model error | 1.000e-7 | 1 | calculated | sim.position_cal | DEC-011 |
| pc_eps_all_17p000000 | 17.000000 MHz, largest epsilon with all four joint budgets at 0.050000 m; decade grid | fractional sky-model error | 1.000e-8 | 1 | calculated | sim.position_cal | DEC-011 |
| pc_pr25_17p000000 | 17.000000 MHz, PR #25 degree-1 conservative horizon SNR = 1 | allowance | 1.451e-6 | m | calculated | sim.position_cal | DEC-011 |
| pc_hours_pr25_17p000000 | 17.000000 MHz, first grid hour whose per-band CRLB is at or below the PR #25 allowance | integration | 10000.000000 | h | calculated | sim.position_cal | DEC-011 |
| pc_crlb_1000_17p000000 | 17.000000 MHz, per-band Cramér-Rao bound at 1000 h | position RMS | 3.620e-6 | m | calculated | sim.position_cal | DEC-011 |
| pc_band_meets_1000_17p000000 | 17.000000 MHz, per-band bound against the PR #25 allowance at 1000 h | comparison | does not meet | text | calculated | sim.position_cal | DEC-011 |
| pc_joint_meets_1000_17p000000 | 17.000000 MHz, joint multi-band bound against the PR #25 allowance at 1000 h | comparison | meets | text | calculated | sim.position_cal | DEC-011 |
| pc_crlb_10000_17p000000 | 17.000000 MHz, per-band Cramér-Rao bound at 10000 h | position RMS | 1.145e-6 | m | calculated | sim.position_cal | DEC-011 |
| pc_band_meets_10000_17p000000 | 17.000000 MHz, per-band bound against the PR #25 allowance at 10000 h | comparison | meets | text | calculated | sim.position_cal | DEC-011 |
| pc_joint_meets_10000_17p000000 | 17.000000 MHz, joint multi-band bound against the PR #25 allowance at 10000 h | comparison | meets | text | calculated | sim.position_cal | DEC-011 |
| pc_rms020_27p315495 | 27.315495 MHz, joint solve, epsilon = 0, start sigma 0.200000 m | recovered position RMS | 7.990e-14 | m | calculated | sim.position_cal | DEC-011 |
| pc_eps_h1_27p315495 | 27.315495 MHz, largest epsilon with joint horizon SNR = 1 allowance at 0.050000 m; decade grid | fractional sky-model error | 1.000e-6 | 1 | calculated | sim.position_cal | DEC-011 |
| pc_eps_all_27p315495 | 27.315495 MHz, largest epsilon with all four joint budgets at 0.050000 m; decade grid | fractional sky-model error | 1.000e-7 | 1 | calculated | sim.position_cal | DEC-011 |
| pc_pr25_27p315495 | 27.315495 MHz, PR #25 degree-1 conservative horizon SNR = 1 | allowance | 2.994e-6 | m | calculated | sim.position_cal | DEC-011 |
| pc_hours_pr25_27p315495 | 27.315495 MHz, first grid hour whose per-band CRLB is at or below the PR #25 allowance | integration | 1000.000000 | h | calculated | sim.position_cal | DEC-011 |
| pc_crlb_1000_27p315495 | 27.315495 MHz, per-band Cramér-Rao bound at 1000 h | position RMS | 2.127e-6 | m | calculated | sim.position_cal | DEC-011 |
| pc_band_meets_1000_27p315495 | 27.315495 MHz, per-band bound against the PR #25 allowance at 1000 h | comparison | meets | text | calculated | sim.position_cal | DEC-011 |
| pc_joint_meets_1000_27p315495 | 27.315495 MHz, joint multi-band bound against the PR #25 allowance at 1000 h | comparison | meets | text | calculated | sim.position_cal | DEC-011 |
| pc_crlb_10000_27p315495 | 27.315495 MHz, per-band Cramér-Rao bound at 10000 h | position RMS | 6.727e-7 | m | calculated | sim.position_cal | DEC-011 |
| pc_band_meets_10000_27p315495 | 27.315495 MHz, per-band bound against the PR #25 allowance at 10000 h | comparison | meets | text | calculated | sim.position_cal | DEC-011 |
| pc_joint_meets_10000_27p315495 | 27.315495 MHz, joint multi-band bound against the PR #25 allowance at 10000 h | comparison | meets | text | calculated | sim.position_cal | DEC-011 |
| pc_rms020_50p000000 | 50.000000 MHz, joint solve, epsilon = 0, start sigma 0.200000 m | recovered position RMS | 3.554e-14 | m | calculated | sim.position_cal | DEC-011 |
| pc_eps_h1_50p000000 | 50.000000 MHz, largest epsilon with joint horizon SNR = 1 allowance at 0.050000 m; decade grid | fractional sky-model error | 1.000e-6 | 1 | calculated | sim.position_cal | DEC-011 |
| pc_eps_all_50p000000 | 50.000000 MHz, largest epsilon with all four joint budgets at 0.050000 m; decade grid | fractional sky-model error | 1.000e-7 | 1 | calculated | sim.position_cal | DEC-011 |
| pc_pr25_50p000000 | 50.000000 MHz, PR #25 degree-1 conservative horizon SNR = 1 | allowance | 2.067e-6 | m | calculated | sim.position_cal | DEC-011 |
| pc_hours_pr25_50p000000 | 50.000000 MHz, first grid hour whose per-band CRLB is at or below the PR #25 allowance | integration | 10000.000000 | h | calculated | sim.position_cal | DEC-011 |
| pc_crlb_1000_50p000000 | 50.000000 MHz, per-band Cramér-Rao bound at 1000 h | position RMS | 2.194e-6 | m | calculated | sim.position_cal | DEC-011 |
| pc_band_meets_1000_50p000000 | 50.000000 MHz, per-band bound against the PR #25 allowance at 1000 h | comparison | does not meet | text | calculated | sim.position_cal | DEC-011 |
| pc_joint_meets_1000_50p000000 | 50.000000 MHz, joint multi-band bound against the PR #25 allowance at 1000 h | comparison | meets | text | calculated | sim.position_cal | DEC-011 |
| pc_crlb_10000_50p000000 | 50.000000 MHz, per-band Cramér-Rao bound at 10000 h | position RMS | 6.937e-7 | m | calculated | sim.position_cal | DEC-011 |
| pc_band_meets_10000_50p000000 | 50.000000 MHz, per-band bound against the PR #25 allowance at 10000 h | comparison | meets | text | calculated | sim.position_cal | DEC-011 |
| pc_joint_meets_10000_50p000000 | 50.000000 MHz, joint multi-band bound against the PR #25 allowance at 10000 h | comparison | meets | text | calculated | sim.position_cal | DEC-011 |
| pc_joint_crlb_1000 | shared positions, degree-1 log-gain in each band, 1000 h; Cramér-Rao bound, not a solver result | position RMS | 1.348e-6 | m | calculated | sim.position_cal | DEC-011 |
| pc_joint_crlb_10000 | shared positions, degree-1 log-gain in each band, 10000 h; Cramér-Rao bound, not a solver result | position RMS | 4.263e-7 | m | calculated | sim.position_cal | DEC-011 |

## Shared-position multi-band calibration

Shared-position multi-band calibration on a diffuse Galactic sky plus a global-HI monopole, read from results/position_cal_multiband_v1.csv. sim.position_cal_multiband.evaluate_study is not re-run here. The sky has 113 diffuse pixels (calculated). It is not a HEALPix realisation of the Guzmán, Dowell, or Cong maps, it is not polarised, and it does not rotate with LST. Several parameters are planning estimates. The sky-model sweep moves the joint CRLB by a few percent (calculated). Gate 1 is demonstrated: MC/CRLB is 8.593e-1 at 1000 h and 9.469e-1 at 10000 h (calculated; 1000 h and 10000 h are planning estimates). Gate 2 has a first realisation with the limitations above. Gate 3, 5 MHz, does not meet the PR #25 allowance of 1.053e-7 m: Monte Carlo RMS 1.313e-6 m at 1000 h and 4.577e-7 m at 10000 h, joint CRLB 1.528e-6 m and 4.833e-7 m (calculated). Closing it takes 2.107e5 h on the joint CRLB or 1.556e5 h on the Monte Carlo residual (calculated extrapolations). N Oliver on 2027-01-01 accepts that shortfall as the gate 3 disposition. Gate 3 is met by that explicit acceptance. The numerical allowance is not met. Higher bands must still meet their allowances. Longer integration and a tighter sky model remain computable mitigations; neither is selected as the baseline. DEC-013 is pending. Gate 4 uses the factor 3.000000 (planning estimate) and does not fire at 1000 h and does not fire at 10000 h. At 17 MHz and 1000 h the headline position flag is meets (not robust). At 17 MHz and 27.315495 MHz the noiseless shared solve at epsilon = 2.000e-7 and sigma = 0.050000 m gives conservative horizon leakage 7.870e-1 and 5.277e-2 (calculated). The noisy Monte Carlo horizon leakage at 1000 h is 2.113e1 and 2.312e0 (calculated). The CRLB-sized prediction that refits degree-1 gains is 2.019e1 and 2.165e0 (calculated; ratios 1.047e0 and 1.068e0). Thermal noise in the gain refit, not the position residual, dominates those leakage misses. The DEC-010 placement tolerance is not relaxed. The legacy-sky joint bound in Position calibration is a Cramér-Rao bound, not a demonstrated solver result.

| ID | Item | Quantity | Value | Unit | Class | Module | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| mb_mc_rms_1000 | shared-position Monte Carlo RMS at epsilon = 0, sigma = 0.050000 m, 1000 h; 1000 h is a planning estimate | position RMS | 1.313e-6 | m | calculated | sim.position_cal_multiband | DEC-011 |
| mb_crlb_1000 | joint CRLB on the diffuse sky at 1000 h; 1000 h is a planning estimate | position RMS | 1.528e-6 | m | calculated | sim.position_cal_multiband | DEC-011 |
| mb_ratio_1000 | MC/CRLB at 1000 h; 1000 h is a planning estimate | ratio | 8.593e-1 | 1 | calculated | sim.position_cal_multiband | DEC-011 |
| mb_gate4_1000 | Gate 4 trigger at 1000 h, factor 3.000000 (planning estimate); 1000 h is a planning estimate | comparison | does not fire | text | calculated | sim.position_cal_multiband | DEC-011 |
| mb_mc_rms_10000 | shared-position Monte Carlo RMS at epsilon = 0, sigma = 0.050000 m, 10000 h; 10000 h is a planning estimate | position RMS | 4.577e-7 | m | calculated | sim.position_cal_multiband | DEC-011 |
| mb_crlb_10000 | joint CRLB on the diffuse sky at 10000 h; 10000 h is a planning estimate | position RMS | 4.833e-7 | m | calculated | sim.position_cal_multiband | DEC-011 |
| mb_ratio_10000 | MC/CRLB at 10000 h; 10000 h is a planning estimate | ratio | 9.469e-1 | 1 | calculated | sim.position_cal_multiband | DEC-011 |
| mb_gate4_10000 | Gate 4 trigger at 10000 h, factor 3.000000 (planning estimate); 10000 h is a planning estimate | comparison | does not fire | text | calculated | sim.position_cal_multiband | DEC-011 |
| mb_five_status | 5 MHz on the tested 1000 h and 10000 h grid against the PR #25 allowance; both hours are planning estimates | comparison | does not meet | text | calculated | sim.position_cal_multiband | DEC-011 |
| mb_five_allowance | 5 MHz PR #25 degree-1 conservative horizon SNR = 1 allowance | allowance | 1.053e-7 | m | calculated | sim.position_cal_multiband | DEC-011 |
| mb_five_hours_crlb | integration that puts the 5 MHz joint CRLB on the PR #25 allowance; calculated extrapolation | integration | 2.107e5 | h | calculated | sim.position_cal_multiband | DEC-011 |
| mb_five_hours_mc | integration that puts the 5 MHz Monte Carlo residual on the PR #25 allowance; calculated extrapolation | integration | 1.556e5 | h | calculated | sim.position_cal_multiband | DEC-011 |
| mb_eps_5 | 5.000000 MHz tolerable epsilon at sigma = 0.050000 m, noiseless shared solve | fractional sky-model error | 1.000e-8 | 1 | calculated | sim.position_cal_multiband | DEC-011 |
| mb_pos_5_1000 | 5.000000 MHz Monte Carlo position against the PR #25 allowance at 1000 h; 1000 h is a planning estimate | comparison | does not meet | text | calculated | sim.position_cal_multiband | DEC-011 |
| mb_leak_flag_5_1000 | 5.000000 MHz conservative horizon leakage against 1 at 1000 h; 1000 h is a planning estimate | comparison | does not meet | text | calculated | sim.position_cal_multiband | DEC-011 |
| mb_pos_5_10000 | 5.000000 MHz Monte Carlo position against the PR #25 allowance at 10000 h; 10000 h is a planning estimate | comparison | does not meet | text | calculated | sim.position_cal_multiband | DEC-011 |
| mb_leak_flag_5_10000 | 5.000000 MHz conservative horizon leakage against 1 at 10000 h; 10000 h is a planning estimate | comparison | does not meet | text | calculated | sim.position_cal_multiband | DEC-011 |
| mb_eps_17 | 17.000000 MHz tolerable epsilon at sigma = 0.050000 m, noiseless shared solve | fractional sky-model error | 2.000e-7 | 1 | calculated | sim.position_cal_multiband | DEC-011 |
| mb_pos_17_1000 | 17.000000 MHz headline position flag at 1000 h; 1000 h is a planning estimate; meets (not robust) when the CSV flag is meets | comparison | meets (not robust) | text | calculated | sim.position_cal_multiband | DEC-011 |
| mb_leak_flag_17_1000 | 17.000000 MHz conservative horizon leakage against 1 at 1000 h; 1000 h is a planning estimate | comparison | does not meet | text | calculated | sim.position_cal_multiband | DEC-011 |
| mb_pos_17_10000 | 17.000000 MHz Monte Carlo position against the PR #25 allowance at 10000 h; 10000 h is a planning estimate | comparison | meets | text | calculated | sim.position_cal_multiband | DEC-011 |
| mb_leak_flag_17_10000 | 17.000000 MHz conservative horizon leakage against 1 at 10000 h; 10000 h is a planning estimate | comparison | does not meet | text | calculated | sim.position_cal_multiband | DEC-011 |
| mb_eps_27 | 27.315495 MHz tolerable epsilon at sigma = 0.050000 m, noiseless shared solve | fractional sky-model error | 2.000e-7 | 1 | calculated | sim.position_cal_multiband | DEC-011 |
| mb_pos_27_1000 | 27.315495 MHz Monte Carlo position against the PR #25 allowance at 1000 h; 1000 h is a planning estimate | comparison | meets | text | calculated | sim.position_cal_multiband | DEC-011 |
| mb_leak_flag_27_1000 | 27.315495 MHz conservative horizon leakage against 1 at 1000 h; 1000 h is a planning estimate | comparison | does not meet | text | calculated | sim.position_cal_multiband | DEC-011 |
| mb_pos_27_10000 | 27.315495 MHz Monte Carlo position against the PR #25 allowance at 10000 h; 10000 h is a planning estimate | comparison | meets | text | calculated | sim.position_cal_multiband | DEC-011 |
| mb_leak_flag_27_10000 | 27.315495 MHz conservative horizon leakage against 1 at 10000 h; 10000 h is a planning estimate | comparison | meets | text | calculated | sim.position_cal_multiband | DEC-011 |
| mb_eps_50 | 50.000000 MHz tolerable epsilon at sigma = 0.050000 m, noiseless shared solve | fractional sky-model error | 2.000e-7 | 1 | calculated | sim.position_cal_multiband | DEC-011 |
| mb_pos_50_1000 | 50.000000 MHz Monte Carlo position against the PR #25 allowance at 1000 h; 1000 h is a planning estimate | comparison | meets | text | calculated | sim.position_cal_multiband | DEC-011 |
| mb_leak_flag_50_1000 | 50.000000 MHz conservative horizon leakage against 1 at 1000 h; 1000 h is a planning estimate | comparison | meets | text | calculated | sim.position_cal_multiband | DEC-011 |
| mb_pos_50_10000 | 50.000000 MHz Monte Carlo position against the PR #25 allowance at 10000 h; 10000 h is a planning estimate | comparison | meets | text | calculated | sim.position_cal_multiband | DEC-011 |
| mb_leak_flag_50_10000 | 50.000000 MHz conservative horizon leakage against 1 at 10000 h; 10000 h is a planning estimate | comparison | meets | text | calculated | sim.position_cal_multiband | DEC-011 |
| mb_noiseless_h_17 | 17.000000 MHz noiseless shared solve, epsilon = 2.000e-7, sigma = 0.050000 m, conservative horizon leakage | horizon leakage | 7.870e-1 | 1 | calculated | sim.position_cal_multiband | DEC-011 |
| mb_mc_h_17_1000 | 17.000000 MHz Monte Carlo conservative horizon leakage at 1000 h; 1000 h is a planning estimate | horizon leakage | 2.113e1 | 1 | calculated | sim.position_cal_multiband | DEC-011 |
| mb_pred_h_17_1000 | 17.000000 MHz CRLB-sized horizon leakage at 1000 h, degree-1 gains refit on the noisy visibilities; 1000 h is a planning estimate | horizon leakage | 2.019e1 | 1 | calculated | sim.position_cal_multiband | DEC-011 |
| mb_leak_ratio_17_1000 | 17.000000 MHz Monte Carlo horizon leakage over the CRLB-sized prediction at 1000 h; 1000 h is a planning estimate | ratio | 1.047e0 | 1 | calculated | sim.position_cal_multiband | DEC-011 |
| mb_noiseless_h_27 | 27.315495 MHz noiseless shared solve, epsilon = 2.000e-7, sigma = 0.050000 m, conservative horizon leakage | horizon leakage | 5.277e-2 | 1 | calculated | sim.position_cal_multiband | DEC-011 |
| mb_mc_h_27_1000 | 27.315495 MHz Monte Carlo conservative horizon leakage at 1000 h; 1000 h is a planning estimate | horizon leakage | 2.312e0 | 1 | calculated | sim.position_cal_multiband | DEC-011 |
| mb_pred_h_27_1000 | 27.315495 MHz CRLB-sized horizon leakage at 1000 h, degree-1 gains refit on the noisy visibilities; 1000 h is a planning estimate | horizon leakage | 2.165e0 | 1 | calculated | sim.position_cal_multiband | DEC-011 |
| mb_leak_ratio_27_1000 | 27.315495 MHz Monte Carlo horizon leakage over the CRLB-sized prediction at 1000 h; 1000 h is a planning estimate | ratio | 1.068e0 | 1 | calculated | sim.position_cal_multiband | DEC-011 |
| mb_gate4_factor | Gate 4 trigger factor | factor | 3.000000 | 1 | planning estimate | sim.position_cal_multiband | DEC-011 |
| mb_pixels | diffuse Galactic sky pixel count; not a HEALPix realisation of the Guzmán, Dowell, or Cong maps | count | 113 | 1 | calculated | sim.position_cal_multiband | DEC-011 |

## Gain-solution noise

Gain-solution noise on a per-band degree-1 refit, read from results/gain_noise_budget_v1.csv. sim.gain_noise_budget.evaluate_study is not re-run here. DEC-013 is Proposed (reversible decision point) by N Oliver on 2027-01-01. Reliance on DEC-011 requires an explicit gain-noise allocation, a named prerequisite parallel to the sky-model and multi-band-solver gates. Keep computable: cross-band slope sharing, brighter calibrators or catalogue scale, and a 64-element core. None is the baseline. Acceptance of DEC-013 would not by itself relax DEC-010 or ungate DEC-011. On P32, 17 MHz misses at 1000 h and 10,000 h (Fisher horizon leakage 2.060e1 and 2.060e0; Monte Carlo 2.210e1 and 2.079e0, calculated) and needs 2.060e4 h on the Fisher t_req (calculated). 17 MHz closes by 10,000 h with inter-band sharing at kappa = 100 (8.074e-1), point-source scale 10 (3.354e-1), or P64 (6.578e-1) (calculated). The slope prior depends on a flat true gain (checkerboard bias floor 4.114e6 at 17 MHz, calculated). Integration times, kappa, flux scales, and P64 are planning estimates. DEC-011 remains accepted with reliance gated. Gate 3 is met by N Oliver's 2027-01-01 explicit acceptance that the PR #25 conservative allowance is not met at 5 MHz on the present grid. The numerical allowance is not met. 5 MHz does not close. DEC-010 is not relaxed.

| ID | Item | Quantity | Value | Unit | Class | Module | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| gn_p32_17_1000_fisher_h | P32, 17 MHz, Fisher conservative horizon leakage at 1000 h; 1000 h is a planning estimate | horizon leakage | 2.060e1 | 1 | calculated | sim.gain_noise_budget | DEC-013 |
| gn_p32_17_1000_mc_h | P32, 17 MHz, Monte Carlo conservative horizon leakage at 1000 h; 1000 h is a planning estimate | horizon leakage | 2.210e1 | 1 | calculated | sim.gain_noise_budget | DEC-013 |
| gn_p32_17_10000_fisher_h | P32, 17 MHz, Fisher conservative horizon leakage at 10000 h; 10000 h is a planning estimate | horizon leakage | 2.060e0 | 1 | calculated | sim.gain_noise_budget | DEC-013 |
| gn_p32_17_10000_mc_h | P32, 17 MHz, Monte Carlo conservative horizon leakage at 10000 h; 10000 h is a planning estimate | horizon leakage | 2.079e0 | 1 | calculated | sim.gain_noise_budget | DEC-013 |
| gn_p32_17_1000_fisher_meets | P32, 17 MHz, Fisher horizon against 1 at 1000 h; 1000 h is a planning estimate | comparison | does not meet | text | calculated | sim.gain_noise_budget | DEC-013 |
| gn_p32_17_10000_fisher_meets | P32, 17 MHz, Fisher horizon against 1 at 10000 h; 10000 h is a planning estimate | comparison | does not meet | text | calculated | sim.gain_noise_budget | DEC-013 |
| gn_p32_17_fisher_t_req_h | P32, 17 MHz, Fisher averaging time that puts the horizon ratio on 1; calculated extrapolation; 1000 h and 10000 h are planning estimates | integration | 2.060e4 | h | calculated | sim.gain_noise_budget | DEC-013 |
| gn_p32_17_10000_share100_h | P32, 17 MHz, Fisher horizon with inter-band slope sharing at kappa = 100 (planning estimate) and 10000 h; 10000 h is a planning estimate | horizon leakage | 8.074e-1 | 1 | calculated | sim.gain_noise_budget | DEC-013 |
| gn_p32_17_10000_share100_meets | P32, 17 MHz, sharing kappa = 100 (planning estimate) against 1 at 10000 h; 10000 h is a planning estimate | comparison | meets | text | calculated | sim.gain_noise_budget | DEC-013 |
| gn_p32_17_10000_flux10_h | P32, 17 MHz, Fisher horizon at point-source scale 10 (planning estimate) and 10000 h; 10000 h is a planning estimate | horizon leakage | 3.354e-1 | 1 | calculated | sim.gain_noise_budget | DEC-013 |
| gn_p32_17_10000_flux10_meets | P32, 17 MHz, point-source scale 10 (planning estimate) against 1 at 10000 h; 10000 h is a planning estimate | comparison | meets | text | calculated | sim.gain_noise_budget | DEC-013 |
| gn_p64_17_10000_fisher_h | P64 (planning estimate of the layout), 17 MHz, Fisher conservative horizon leakage at 10000 h; 10000 h is a planning estimate | horizon leakage | 6.578e-1 | 1 | calculated | sim.gain_noise_budget | DEC-013 |
| gn_p64_17_10000_fisher_meets | P64 (planning estimate of the layout), 17 MHz, Fisher horizon against 1 at 10000 h; 10000 h is a planning estimate | comparison | meets | text | calculated | sim.gain_noise_budget | DEC-013 |
| gn_p32_17_checker_h | P32, 17 MHz, checkerboard bias floor of the slope prior toward zero | horizon leakage | 4.114e6 | 1 | calculated | sim.gain_noise_budget | DEC-013 |

## Consistency checks

Each check reads two module entry points. A failed check prevents this file from being written.

| Check | Left source | Left value | Right source | Right value | Status |
| --- | --- | --- | --- | --- | --- |
| spacing_placement_vs_pathfinder | sim.placement_tolerance.SPACING_M | 17 | sim.pathfinder_ref.SPACING_M | 17 | pass |
| spacing_placement_vs_beamformer | sim.placement_tolerance.SPACING_M | 17 | sim.beamformer_cal.SPACING_M | 17 | pass |
| shell_half_cal_vs_wedge | sim.cal_smoothing.SHELL_HALF | 0.050000 | sim.foreground_wedge.SHELL_HALF | 0.050000 | pass |
| n_chan_cal_vs_wedge | sim.cal_smoothing.N_CHAN | 21 | sim.foreground_wedge.N_CHAN | 21 | pass |
| scale_lo_cal_vs_wedge | sim.cal_smoothing.SCALE_LO_M | 1.000e-8 | sim.foreground_wedge.SCALE_LO_M | 1.000e-8 | pass |
| scale_hi_cal_vs_wedge | sim.cal_smoothing.SCALE_HI_M | 1.000e-6 | sim.foreground_wedge.SCALE_HI_M | 1.000e-6 | pass |
| budget_h1_name_cal_vs_wedge | sim.cal_smoothing | chromatic_horizon_snr1 | sim.foreground_wedge | chromatic_horizon_snr1 | pass |
| budget_h5_name_cal_vs_wedge | sim.cal_smoothing | chromatic_horizon_snr5 | sim.foreground_wedge | chromatic_horizon_snr5 | pass |
| budget_b1_name_cal_vs_wedge | sim.cal_smoothing | chromatic_buffer_snr1 | sim.foreground_wedge | chromatic_buffer_snr1 | pass |
| budget_b5_name_cal_vs_wedge | sim.cal_smoothing | chromatic_buffer_snr5 | sim.foreground_wedge | chromatic_buffer_snr5 | pass |
| k_per_mpc_wedge_vs_pathfinder | sim.foreground_wedge.K_PER_MPC | 0.100000 | sim.pathfinder_ref.K_PER_MPC | 0.100000 | pass |
| d2s_wedge_vs_pathfinder | sim.foreground_wedge.D2S_MK2 | 0.440000 | sim.pathfinder_ref.D2S_MK2 | 0.440000 | pass |
| n_real_placement_vs_beamformer | sim.placement_tolerance.N_REALIZATIONS | 16 | sim.beamformer_cal.N_REALIZATIONS | 16 | pass |
| n_real_wedge_vs_beamformer | sim.foreground_wedge.N_REALIZATIONS | 16 | sim.beamformer_cal.N_REALIZATIONS | 16 | pass |
| n_real_cal_vs_wedge | sim.cal_smoothing.N_REALIZATIONS | 16 | sim.foreground_wedge.N_REALIZATIONS | 16 | pass |
| clock_frequencies_emissions_vs_beamformer | sim.emissions_budget.study_frequencies_hz | 5.000000,17.000000,27.315495,50.000000 | sim.beamformer_cal.clock_frequencies_hz | 5.000000,17.000000,27.315495,50.000000 | pass |
| hera_low_cal_vs_wedge | sim.cal_smoothing.hera_low_cal_vs_wedge | 0.004000 | sim.foreground_wedge reference hera_low | 0.004000 | pass |
| hera_mid_cal_vs_wedge | sim.cal_smoothing.hera_mid_cal_vs_wedge | 0.020000 | sim.foreground_wedge reference hera_fiducial | 0.020000 | pass |
| hera_high_cal_vs_wedge | sim.cal_smoothing.hera_high_cal_vs_wedge | 0.100000 | sim.foreground_wedge reference hera_high | 0.100000 | pass |
| dec009_low_cal_vs_wedge | sim.cal_smoothing.dec009_low_cal_vs_wedge | 0.050000 | sim.foreground_wedge reference dec009_low | 0.050000 | pass |
| dec009_high_cal_vs_wedge | sim.cal_smoothing.dec009_high_cal_vs_wedge | 0.200000 | sim.foreground_wedge reference dec009_high | 0.200000 | pass |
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
| ic_p32_ratio_vs_pathfinder | sim.intercluster_scaling N_c=1 dec005_placeholder 1000 h D2n/D2s | 128953.939819 | sim.pathfinder_ref.P32.d2n_over_d2s | 128953.939819 | pass |
| ic_frequency_vs_pathfinder | sim.intercluster_scaling.frequency_hz | 27315495.226308 | sim.pathfinder_ref.observed_frequency_hz(Z_EVAL) | 27315495.226308 | pass |
| ic_mass_low_vs_delivery | sim.intercluster_scaling N_c=1 mass_low_kg | 755.859248 | sim.delivery_relay.mass_cases low | 755.859248 | pass |
| ic_mass_high_vs_delivery | sim.intercluster_scaling N_c=1 mass_high_kg | 2593.528421 | sim.delivery_relay.mass_cases high | 2593.528421 | pass |
| ic_landings_low_vs_delivery | sim.intercluster_scaling N_c=1 landings_low_100t | 1 | sim.delivery_relay.landing_count(low mass, 100 t) | 1 | pass |
| ic_landings_high_vs_delivery | sim.intercluster_scaling N_c=1 landings_high_100t | 1 | sim.delivery_relay.landing_count(high mass, 100 t) | 1 | pass |
| ic_threshold_mass_low_vs_delivery | sim.intercluster_scaling placeholder 1000 h SNR=1 mass_low_kg | 97471073.482105 | sim.delivery_relay.cluster_mass_kg(N_c, low, min allowance) | 97471073.482105 | pass |
| ic_threshold_landings_low_vs_delivery | sim.intercluster_scaling placeholder 1000 h SNR=1 landings_low_100t | 975 | sim.delivery_relay.landing_count(threshold mass, 100 t) | 975 | pass |
| ic_fw_aeff_vs_fullwave | sim.intercluster_scaling package1_fullwave a_eff_m2 | 10.730944 | sim.dipole_em_fullwave.baseline_point a_eff_sky_m2 | 10.730944 | pass |
| ic_fw_tsys_vs_fullwave | sim.intercluster_scaling package1_fullwave tsys_k | 24405.735411 | sim.dipole_em_fullwave._metrics T_A+T_rx at z=51 | 24405.735411 | pass |
| ic_e1_aeff_vs_dipole | sim.intercluster_scaling dec008_e1 a_eff_m2 | 5.073820 | sim.dipole_regolith.a_match_sky_lower_m2 at z=51 | 5.073820 | pass |
| ic_e1_tsys_vs_dipole | sim.intercluster_scaling dec008_e1 tsys_k | 22498.458701 | sim.dipole_regolith T_A lower + T_rx_ref at z=51 | 22498.458701 | pass |
| ic_rate_p32_vs_pathfinder | sim.intercluster_scaling N_c=1 correlator_mbit_s | 7.936000 | sim.pathfinder_ref.correlator_mbit_s(32) | 7.936000 | pass |
| ic_compact_rate_10_vs_pathfinder | sim.intercluster_scaling compact N_c=10 correlator_mbit_s | 816.640000 | sim.pathfinder_ref.correlator_mbit_s(320) | 816.640000 | pass |
| ic_compact_rate_100_vs_pathfinder | sim.intercluster_scaling compact N_c=100 correlator_mbit_s | 81894.400000 | sim.pathfinder_ref.correlator_mbit_s(3200) | 81894.400000 | pass |
| ic_compact_rate_1000_vs_pathfinder | sim.intercluster_scaling compact N_c=1000 correlator_mbit_s | 8191744 | sim.pathfinder_ref.correlator_mbit_s(32000) | 8191744 | pass |
| ic_visibility_thresholds_vs_compact | sim.intercluster_scaling coherent_visibility_stack threshold N_c, elements, landings | 128954:4126528:975:3345,644770:20632640:4874:16723,25791:825312:195:669,128954:4126528:975:3345,12896:412672:98:335,64477:2063264:488:1673,698874:22363968:5283:18126,3494369:111819808:26413:90628,139775:4472800:1057:3626,698874:22363968:5283:18126,69888:2236416:529:1813,349437:11181984:2642:9063,1826733:58455456:13808:47377,9133661:292277152:69038:236885,365347:11691104:2762:9476,1826733:58455456:13808:47377,182674:5845568:1381:4738,913367:29227744:6904:23689 | sim.intercluster_scaling full_coherent_compact_core threshold N_c, elements, landings | 128954:4126528:975:3345,644770:20632640:4874:16723,25791:825312:195:669,128954:4126528:975:3345,12896:412672:98:335,64477:2063264:488:1673,698874:22363968:5283:18126,3494369:111819808:26413:90628,139775:4472800:1057:3626,698874:22363968:5283:18126,69888:2236416:529:1813,349437:11181984:2642:9063,1826733:58455456:13808:47377,9133661:292277152:69038:236885,365347:11691104:2762:9476,1826733:58455456:13808:47377,182674:5845568:1381:4738,913367:29227744:6904:23689 | pass |
| ic_incoherent_nc_exceeds_linear | sim.intercluster_scaling incoherent threshold rows with N_c above the linear law | 18 | sim.intercluster_scaling threshold grid size | 18 | pass |
| v3a_ranks_are_1_to_13 | results/site_fom_v3.csv variant_a_rank | 1,2,3,4,5,6,7,8,9,10,11,12,13 | ranks 1 through 13 | 1,2,3,4,5,6,7,8,9,10,11,12,13 | pass |
| v3a_rank_matches_fom_sort | results/site_fom_v3.csv order by variant_a_rank | PAULI,MARE_MOSCOVIENSE,ISAEV,THOMSON_MARE_INGENII,LEIBNITZ,TSIOLKOVSKY,VON_KARMAN,VAN_DE_GRAAFF,LACUS_LUXURIAE,KOHLSCHUTTER,CROCCO,SOUTHERN_APOLLO,UNNAMED_SMALL_CRATER | results/site_fom_v3.csv order by descending variant_a_fom | PAULI,MARE_MOSCOVIENSE,ISAEV,THOMSON_MARE_INGENII,LEIBNITZ,TSIOLKOVSKY,VON_KARMAN,VAN_DE_GRAAFF,LACUS_LUXURIAE,KOHLSCHUTTER,CROCCO,SOUTHERN_APOLLO,UNNAMED_SMALL_CRATER | pass |
| v3a_top3_ids | results/site_fom_v3.csv variant A ranks 1 to 3 | PAULI,MARE_MOSCOVIENSE,ISAEV | DEC-012 variant A leading sites | PAULI,MARE_MOSCOVIENSE,ISAEV | pass |
| v3a_fom_matches_weights | sim.site_fom_v3.fom_value from DEC-003 weights and CSV components | 13 | results/site_fom_v3.csv variant_a_fom | 13 | pass |
| v3_magnetic_weight_zero | sim.site_fom_v3.baseline_weight_values magnetic | 0 | DEC-012 magnetic weight | 0 | pass |
| v3_sensitivity_baseline_magnetic_weight | results/site_fom_v3_sensitivity.csv baseline magnetic_weight | 2 | printed magnetic weight 0.000000 | 2 | pass |
| v3_old_rank_vs_adopted | results/site_fom_v3.csv old_rank | 13 | results/ranking_adopted.csv rank | 13 | pass |
| pt_spacing_limit_vs_pathfinder | sim.placement_tolerance.spacing_limit_m | 15.300000 | sim.placement_tolerance.SPACING_KEEP_FRACTION * sim.pathfinder_ref.SPACING_M | 15.300000 | pass |
| pt_frequencies_vs_clock | sim.placement_tolerance.frequencies_hz | 5.000000,17.000000,27.315495,50.000000 | sim.beamformer_cal.clock_frequencies_hz | 5.000000,17.000000,27.315495,50.000000 | pass |
| pt_phase_rms_0p05_vs_beamformer | sim.placement_tolerance unknown rms_phase_deg at 0.050000 m | 0.702684 | sim.beamformer_cal noiseless position rms_phase_deg | 0.702684 | pass |
| pt_phase_rms_0p20_vs_beamformer | sim.placement_tolerance unknown rms_phase_deg at 0.200000 m | 2.009451 | sim.beamformer_cal noiseless position rms_phase_deg | 2.009451 | pass |
| pt_phase_rms_1p00_vs_beamformer | sim.placement_tolerance unknown rms_phase_deg at 1.000000 m | 8.552867 | sim.beamformer_cal noiseless position rms_phase_deg | 8.552867 | pass |
| wdg_replace_vs_placement | sim.foreground_wedge.re_place_m | 0.576400 | sim.placement_tolerance spacing crossing | 0.576400 | pass |
| wdg_dex_horizontal_vs_placement | sim.foreground_wedge.dex_horizontal_m | 0.300000 | sim.placement_tolerance.dex_horizontal_m | 0.300000 | pass |
| wdg_dex_planarity_vs_placement | sim.foreground_wedge.dex_planarity_m | 0.190000 | sim.placement_tolerance.dex_planarity_m | 0.190000 | pass |
| wdg_signal_vs_placement | sim.foreground_wedge.signal_mK | 0.663325 | sim.placement_tolerance.signal_mK | 0.663325 | pass |
| wdg_sensitivity_vs_placement | sim.placement_tolerance snr_loss_10 sigma_m | 24.223489,5.204855,2.891363,1.636429 | sim.foreground_wedge.sensitivity_sigma | 24.223489,5.204855,2.891363,1.636429 | pass |
| wdg_none_visibility_vs_intercluster | sim.foreground_wedge line=none visibility N_c and landings | 128954:975:3345,644770:4874:16723,25791:195:669,128954:975:3345,12896:98:335,64477:488:1673,698874:5283:18126,3494369:26413:90628,139775:1057:3626,698874:5283:18126,69888:529:1813,349437:2642:9063,1826733:13808:47377,9133661:69038:236885,365347:2762:9476,1826733:13808:47377,182674:1381:4738,913367:6904:23689 | sim.intercluster_scaling visibility N_c and landings | 128954:975:3345,644770:4874:16723,25791:195:669,128954:975:3345,12896:98:335,64477:488:1673,698874:5283:18126,3494369:26413:90628,139775:1057:3626,698874:5283:18126,69888:529:1813,349437:2642:9063,1826733:13808:47377,9133661:69038:236885,365347:2762:9476,1826733:13808:47377,182674:1381:4738,913367:6904:23689 | pass |
| wdg_none_compact_vs_intercluster | sim.foreground_wedge line=none compact N_c and landings | 128954:975:3345,644770:4874:16723,25791:195:669,128954:975:3345,12896:98:335,64477:488:1673,698874:5283:18126,3494369:26413:90628,139775:1057:3626,698874:5283:18126,69888:529:1813,349437:2642:9063,1826733:13808:47377,9133661:69038:236885,365347:2762:9476,1826733:13808:47377,182674:1381:4738,913367:6904:23689 | sim.intercluster_scaling compact N_c and landings | 128954:975:3345,644770:4874:16723,25791:195:669,128954:975:3345,12896:98:335,64477:488:1673,698874:5283:18126,3494369:26413:90628,139775:1057:3626,698874:5283:18126,69888:529:1813,349437:2642:9063,1826733:13808:47377,9133661:69038:236885,365347:2762:9476,1826733:13808:47377,182674:1381:4738,913367:6904:23689 | pass |
| wdg_none_incoherent_vs_intercluster | sim.foreground_wedge line=none incoherent N_c and landings | 16629118595:125692731:431280917,415727964869:3142318270:10782022924,665164744:5027710:17251237,16629118595:125692731:431280917,166291186:1256928:4312810,4157279649:31423183:107820230,488424568593:3691802272:12667430002,12210614214807:92295056795:316685750047,19536982744:147672091:506697201,488424568593:3691802272:12667430002,4884245686:36918023:126674301,122106142149:922950568:3166857501,3336949876127:25222644244:86544743434,83423746903157:630566106096:2163618585841,133477995046:1008905770:3461789738,3336949876127:25222644244:86544743434,33369498762:252226443:865447435,834237469032:6305661061:21636185859 | sim.intercluster_scaling incoherent N_c and landings | 16629118595:125692731:431280917,415727964869:3142318270:10782022924,665164744:5027710:17251237,16629118595:125692731:431280917,166291186:1256928:4312810,4157279649:31423183:107820230,488424568593:3691802272:12667430002,12210614214807:92295056795:316685750047,19536982744:147672091:506697201,488424568593:3691802272:12667430002,4884245686:36918023:126674301,122106142149:922950568:3166857501,3336949876127:25222644244:86544743434,83423746903157:630566106096:2163618585841,133477995046:1008905770:3461789738,3336949876127:25222644244:86544743434,33369498762:252226443:865447435,834237469032:6305661061:21636185859 | pass |
| wdg_p32_ratio_vs_pathfinder | sim.foreground_wedge.p32_ratio | 128953.939819 | sim.pathfinder_ref.P32.d2n_over_d2s | 128953.939819 | pass |
| wdg_core_baselines_vs_beamformer | sim.foreground_wedge.n_core_baselines | 276 | sim.beamformer_cal.geometry.n_core_baselines | 276 | pass |
| wdg_groups_vs_beamformer | sim.foreground_wedge.n_groups | 38 | sim.beamformer_cal.geometry.n_unique_core | 38 | pass |
| wdg_frequencies_vs_clock | sim.foreground_wedge.geometry.frequency_hz | 5.000000,17.000000,27.315495,50.000000 | sim.beamformer_cal.clock_frequencies_hz | 5.000000,17.000000,27.315495,50.000000 | pass |
| wdg_compact_horizon_exceeds_intercluster | sim.foreground_wedge compact horizon rows with N_c above the no-wedge count | 18 | sim.intercluster_scaling compact threshold grid size | 18 | pass |
| cs_replace_vs_placement | sim.cal_smoothing.re_place_m | 0.576400 | sim.placement_tolerance spacing crossing | 0.576400 | pass |
| cs_dex_horizontal_vs_placement | sim.cal_smoothing.dex_horizontal_m | 0.300000 | sim.placement_tolerance.dex_horizontal_m | 0.300000 | pass |
| cs_sensitivity_50_vs_placement | sim.cal_smoothing.sensitivity_50_m | 1.636429 | sim.placement_tolerance snr_loss_10 at the last clock frequency | 1.636429 | pass |
| cs_n_core_vs_beamformer | sim.cal_smoothing.n_core | 24 | sim.beamformer_cal.geometry.n_core | 24 | pass |
| cs_nominal_unsmoothed_vs_wedge | sim.cal_smoothing unsmoothed four-source allowances | 16 | sim.foreground_wedge chromatic budgets | 16 | pass |
| cs_h1_nominal_5p000000_vs_wedge | sim.cal_smoothing unsmoothed horizon SNR=1 | 1.496e-8 | sim.foreground_wedge chromatic_horizon_snr1 | 1.496e-8 | pass |
| cs_h1_nominal_17p000000_vs_wedge | sim.cal_smoothing unsmoothed horizon SNR=1 | 3.795e-7 | sim.foreground_wedge chromatic_horizon_snr1 | 3.795e-7 | pass |
| cs_h1_nominal_27p315495_vs_wedge | sim.cal_smoothing unsmoothed horizon SNR=1 | 1.587e-6 | sim.foreground_wedge chromatic_horizon_snr1 | 1.587e-6 | pass |
| cs_h1_nominal_50p000000_vs_wedge | sim.cal_smoothing unsmoothed horizon SNR=1 | 6.599e-7 | sim.foreground_wedge chromatic_horizon_snr1 | 6.599e-7 | pass |
| cs_shell_identity_vs_nominal | sim.cal_smoothing nominal shell grid cell | 16 | sim.cal_smoothing unsmoothed budget | 16 | pass |
| cs_headline_is_grid_minimum | sim.cal_smoothing.headlines | 192 | sim.cal_smoothing first minimum of the shell and window grid | 192 | pass |
| cs_achieve_matches_headline | sim.cal_smoothing.achieve cost-limited sigma | 16 | sim.cal_smoothing headline for the selected method | 16 | pass |
| cs_allowance_below_reference | largest calculated allowance, 27.315495 MHz, buffer SNR = 1, cost-limited, method poly:1 | 1.682e-5 | shortest reference placement length, HERA low level | 0.004000 | pass |
| pc_pr25_5p000000_vs_headline | sim.position_cal verdict PR #25 degree-1 horizon SNR=1 | 1.053e-7 | sim.cal_smoothing poly:1 horizon SNR=1 headline | 1.053e-7 | pass |
| pc_crlb1000_5p000000_vs_verdict | sim.position_cal per-band CRLB at 1000 h | 1.179e-5 | sim.position_cal verdict CRLB at 1000 h | 1.179e-5 | pass |
| pc_pr25_17p000000_vs_headline | sim.position_cal verdict PR #25 degree-1 horizon SNR=1 | 1.451e-6 | sim.cal_smoothing poly:1 horizon SNR=1 headline | 1.451e-6 | pass |
| pc_crlb1000_17p000000_vs_verdict | sim.position_cal per-band CRLB at 1000 h | 3.620e-6 | sim.position_cal verdict CRLB at 1000 h | 3.620e-6 | pass |
| pc_pr25_27p315495_vs_headline | sim.position_cal verdict PR #25 degree-1 horizon SNR=1 | 2.994e-6 | sim.cal_smoothing poly:1 horizon SNR=1 headline | 2.994e-6 | pass |
| pc_crlb1000_27p315495_vs_verdict | sim.position_cal per-band CRLB at 1000 h | 2.127e-6 | sim.position_cal verdict CRLB at 1000 h | 2.127e-6 | pass |
| pc_pr25_50p000000_vs_headline | sim.position_cal verdict PR #25 degree-1 horizon SNR=1 | 2.067e-6 | sim.cal_smoothing poly:1 horizon SNR=1 headline | 2.067e-6 | pass |
| pc_crlb1000_50p000000_vs_verdict | sim.position_cal per-band CRLB at 1000 h | 2.194e-6 | sim.position_cal verdict CRLB at 1000 h | 2.194e-6 | pass |
| pc_hours_vs_thermal | sim.position_cal verdict hours under the PR #25 allowance | 4 | first thermal CRLB hour at or below that allowance | 4 | pass |
| pc_meets_flags | sim.position_cal reported meets flags | 16 | printed bound compared with the printed PR #25 allowance | 16 | pass |
| pc_joint_crlb_tighter | hours where the joint CRLB is no larger than the best per-band CRLB | 2 | hours on the joint grid | 2 | pass |
| pc_per_band_crlb_scales | per-band CRLB rows that scale as 1/sqrt(hours) from 1000 h to 10000 h | 4 | clock frequencies | 4 | pass |
| pc_joint_crlb_scales | sim.position_cal joint CRLB at 10000 h | 4.263e-7 | sim.position_cal joint CRLB at 1000 h divided by sqrt(10) | 4.263e-7 | pass |
| mb_ratio_1000_matches_printed_quotient | format_sci of results/position_cal_multiband_v1.csv five_mhz MC RMS over joint CRLB at 1000 h | 8.593e-1 | results/position_cal_multiband_v1.csv gate4 ratio at 1000 h; exact, or within 2.0e-4 relative | 8.593e-1 | pass |
| mb_gate4_1000_quiet | results/position_cal_multiband_v1.csv Gate 4 trigger at 1000 h | does not fire | ratio compared with the Gate 4 factor at 1000 h | does not fire | pass |
| mb_rms_1000_one_number | results/position_cal_multiband_v1.csv five_mhz, verdict, and five_mhz CRLB at 1000 h | 1.313e-6\|1.313e-6\|1.528e-6 | results/position_cal_multiband_v1.csv shared Monte Carlo RMS and joint CRLB at 1000 h | 1.313e-6\|1.313e-6\|1.528e-6 | pass |
| mb_ratio_10000_matches_printed_quotient | format_sci of results/position_cal_multiband_v1.csv five_mhz MC RMS over joint CRLB at 10000 h | 9.470e-1 | results/position_cal_multiband_v1.csv gate4 ratio at 10000 h; exact, or within 2.0e-4 relative | 9.469e-1 | pass |
| mb_gate4_10000_quiet | results/position_cal_multiband_v1.csv Gate 4 trigger at 10000 h | does not fire | ratio compared with the Gate 4 factor at 10000 h | does not fire | pass |
| mb_rms_10000_one_number | results/position_cal_multiband_v1.csv five_mhz, verdict, and five_mhz CRLB at 10000 h | 4.577e-7\|4.577e-7\|4.833e-7 | results/position_cal_multiband_v1.csv shared Monte Carlo RMS and joint CRLB at 10000 h | 4.577e-7\|4.577e-7\|4.833e-7 | pass |
| mb_five_mhz_verdict | results/position_cal_multiband_v1.csv five_mhz grid status | does not meet | MC RMS and joint CRLB both above the PR #25 allowance at 1000 h and 10000 h | does not meet | pass |
| mb_five_hours_crlb_outside_grid | results/position_cal_multiband_v1.csv 5 MHz crlb required hours | 2.107e5 | upper edge of the tested 1000 h and 10000 h grid | 10000 | pass |
| mb_five_hours_mc_outside_grid | results/position_cal_multiband_v1.csv 5 MHz mc required hours | 1.556e5 | upper edge of the tested 1000 h and 10000 h grid | 10000 | pass |
| mb_leak_ratio_17_1000_is_quotient | format_sci of 17.000000 MHz Monte Carlo leakage over the CRLB-sized prediction | 1.047e0 | results/position_cal_multiband_v1.csv leak_ratio at 17.000000 MHz and 1000 h | 1.047e0 | pass |
| mb_noiseless_below_mc_17 | results/position_cal_multiband_v1.csv noiseless conservative horizon leakage at 17.000000 MHz, epsilon 2.000e-7 | 0.787000 | results/position_cal_multiband_v1.csv Monte Carlo conservative horizon leakage at 17.000000 MHz and 1000 h | 21.130000 | pass |
| mb_leak_ratio_27_1000_is_quotient | format_sci of 27.315495 MHz Monte Carlo leakage over the CRLB-sized prediction | 1.068e0 | results/position_cal_multiband_v1.csv leak_ratio at 27.315495 MHz and 1000 h | 1.068e0 | pass |
| mb_noiseless_below_mc_27 | results/position_cal_multiband_v1.csv noiseless conservative horizon leakage at 27.315495 MHz, epsilon 2.000e-7 | 0.052770 | results/position_cal_multiband_v1.csv Monte Carlo conservative horizon leakage at 27.315495 MHz and 1000 h | 2.312000 | pass |
| mb_leak_ratios_near_one | results/position_cal_multiband_v1.csv 1000 h leakage ratios at 17 MHz and 27.315495 MHz | 2 | ratios within 0.1 of 1 | 2 | pass |
| mb_five_epsilon_tighter | results/position_cal_multiband_v1.csv tolerable epsilon at 5 MHz and sigma 0.050000 m | 1.000e-8 | results/position_cal_multiband_v1.csv tolerable epsilon at 17, 27.315495, and 50 MHz | 2.000e-7 | pass |
| mb_17_1000_not_robust | results/position_cal_multiband_v1.csv 17 MHz 1000 h Monte Carlo flag, joint-CRLB flag, and headline flag | meets\|does not meet\|meets (not robust) | headline condition meets, joint CRLB does not meet, flag meets (not robust) | meets\|does not meet\|meets (not robust) | pass |
| mb_pixels_exceed_legacy | results/position_cal_multiband_v1.csv diffuse pixel count | 113 | results/position_cal_multiband_v1.csv legacy pixel count | 21 | pass |
| mb_legacy_crlb_1000_vs_position | results/position_cal_multiband_v1.csv identity legacy joint CRLB at 1000 h | 1.348e-6 | sim.position_cal joint CRLB at 1000 h | 1.348e-6 | pass |
| mb_legacy_crlb_10000_vs_position | results/position_cal_multiband_v1.csv identity legacy joint CRLB at 10000 h | 4.263e-7 | sim.position_cal joint CRLB at 10000 h | 4.263e-7 | pass |
| mb_verdict_ratio_matches_gate4 | results/position_cal_multiband_v1.csv per-frequency verdict MC/CRLB | 8 | results/position_cal_multiband_v1.csv Gate 4 MC/CRLB | 8 | pass |
| gn_p32_17_t_req_is_horizon_times_1000h | format_sci of results/gain_noise_budget_v1.csv P32 17 MHz Fisher horizon at 1000 h times 1000 h | 2.060e4 | results/gain_noise_budget_v1.csv Fisher t_req_h at 1000 h | 2.060e4 | pass |
| gn_p32_17_fisher_scales_as_1_over_t | format_sci of results/gain_noise_budget_v1.csv P32 17 MHz Fisher horizon at 1000 h over 10 | 2.060e0 | results/gain_noise_budget_v1.csv P32 17 MHz Fisher horizon at 10000 h | 2.060e0 | pass |
| gn_p32_17_1000_fisher_verdict | results/gain_noise_budget_v1.csv config=P32;f=17.000000;hours=1000.000000 horizon_meets | does not meet | meets when printed horizon is at or below 1 | does not meet | pass |
| gn_p32_17_10000_fisher_verdict | results/gain_noise_budget_v1.csv config=P32;f=17.000000;hours=10000.000000 horizon_meets | does not meet | meets when printed horizon is at or below 1 | does not meet | pass |
| gn_p32_17_10000_share100_verdict | results/gain_noise_budget_v1.csv config=P32;f=17.000000;hours=10000.000000;share=1.000e2 horizon_meets | meets | meets when printed horizon is at or below 1 | meets | pass |
| gn_p32_17_10000_flux10_verdict | results/gain_noise_budget_v1.csv config=P32;f=17.000000;hours=10000.000000;points=10.000000 horizon_meets | meets | meets when printed horizon is at or below 1 | meets | pass |
| gn_p64_17_10000_fisher_verdict | results/gain_noise_budget_v1.csv config=P64;f=17.000000;hours=10000.000000 horizon_meets | meets | meets when printed horizon is at or below 1 | meets | pass |
| gn_p32_17_10000_share_flux_p64_meet | results/gain_noise_budget_v1.csv 17 MHz 10000 h sharing kappa=100, point scale 10, and P64 Fisher horizon | 3 | printed horizon at or below 1 | 3 | pass |
| gn_p32_17_10000_fisher_misses | results/gain_noise_budget_v1.csv P32 17 MHz Fisher horizon at 10000 h | 2.060e0 | horizon ratio of 1 | 1 | pass |
| gn_p32_17_checker_above_one | results/gain_noise_budget_v1.csv checkerboard bias floor at 17 MHz | 4.114e6 | horizon ratio of 1 | 1 | pass |

## 3. Decision-log index

The record is `docs/decision-log.md`. Status text is copied from that log. DEC-003 supersedes the graded RF treatment and the min-max scoring in DEC-002. The v1 ranking remains reproducible and is not the adopted ranking.

| Decision | Status | Adopted choice | Open issue |
| --- | --- | --- | --- |
| DEC-001 | Accepted | Modular, Earth-built, pathfinder-first architecture | None |
| DEC-002 | Accepted | Thirteen-site far-side set and v1 metrics | None |
| DEC-003 | Accepted (2026-12-29) | Fixed anchors and a pass/fail RF screen. Ranking of record superseded by DEC-012 Variant A. The method is otherwise unchanged. | None |
| DEC-004 | Accepted (2026-12-29) | Solar photovoltaic plus lithium-ion for the wired core. Regenerative fuel cells remain an alternative. Radioisotope heater units are contingent. Fission is excluded. | None |
| DEC-005 | Accepted (2026-12-29), decision point | P32. P16 and P64 stay computable. | [issue #4](https://github.com/PixnBits/lunar-21cm-array/issues/4) |
| DEC-006 | Accepted (2026-12-29), decision point | Free-space optical snapshots and central correlation | [issue #6](https://github.com/PixnBits/lunar-21cm-array/issues/6) |
| DEC-007 | Accepted (2026-12-29), decision point | Stricter of 15 mK and the per-element radiometer, against three RE102 levels | [issue #8](https://github.com/PixnBits/lunar-21cm-array/issues/8) |
| DEC-008 | Accepted (2026-12-29), decision point | Analytic E1 comparison. The 30 m^2 placeholder stays in the P32 reference. | [issue #10](https://github.com/PixnBits/lunar-21cm-array/issues/10) |
| DEC-009 | Accepted (2026-12-29), decision point | Redundant core calibration, sky-based absolute degeneracies, and a halo phase tie-in | [issue #11](https://github.com/PixnBits/lunar-21cm-array/issues/11) |
| DEC-010 | Accepted (2026-12-30), decision point | One Starship-class landing, a utility rover, and a high-duty store-and-forward relay | [issue #13](https://github.com/PixnBits/lunar-21cm-array/issues/13) |
| DEC-011 | Accepted (reversible decision-point baseline; reliance gated) by N Oliver on 2026-12-31 | Joint position and degree-1 log-gain calibration, positions shared across bands, layered on DEC-009. Reliance is gated. Gate 1, the shared-position multi-band solver, is demonstrated (MC/CRLB 8.593e-1 at 1000 h and 9.469e-1 at 10000 h, calculated; those hours are planning estimates). Gate 2 is a first realisation of a 113-pixel diffuse sky with the limitations in docs/position-cal-multiband-v1.md. Gate 3 is met by N Oliver's 2027-01-01 explicit acceptance that the PR #25 conservative allowance (1.053e-7 m, calculated) is not met at 5 MHz on the present grid. The numerical allowance is not met. Higher bands must still meet their allowances. DEC-013 is pending. DEC-010 is not relaxed. Issue #28 stays open. | [issue #28](https://github.com/PixnBits/lunar-21cm-array/issues/28) |
| DEC-012 | Accepted, Variant A (terrain-only access), by N Oliver on 2026-12-31 | Terrain-only access is the ranking of record. Pauli, Mare Moscoviense, and Isaev lead at 0.903041, 0.838591, and 0.825024 (calculated; ledger rows v3a_rank_1_fom, v3a_rank_2_fom, v3a_rank_3_fom). Variant B is a sensitivity case. The ~60 m pixels (one pixel 59.2253 m at the equator, calculated) do not certify a boulder-free landing. Higher-resolution local DEMs (LROC NAC stereo or equivalent) are the next product for those three sites. Issue #30 stays open. | [issue #30](https://github.com/PixnBits/lunar-21cm-array/issues/30) |
| DEC-013 | Proposed (reversible decision point) by N Oliver on 2027-01-01 | Gain-noise allocation as a DEC-011 reliance gate. Keep computable: cross-band slope sharing, brighter calibrators or catalogue scale, and a 64-element core. None is the baseline. Acceptance would not by itself relax DEC-010 or ungate DEC-011. | [issue #40](https://github.com/PixnBits/lunar-21cm-array/issues/40) |

The 15 mK limit is published. The 30 m^2 area is a planning estimate and a published placeholder. Both are applied as stated in DEC-007 and DEC-008. Computational Package 1 does not change the DEC-008 adopted choice. The DEC-005 30 m^2 placeholder is unchanged.

### Decision points awaiting acceptance

DEC-013 is Proposed (reversible decision point) by N Oliver on 2027-01-01. Reliance on DEC-011 requires an explicit gain-noise allocation; none of the computable mitigations is the baseline. The record is [issue #40](https://github.com/PixnBits/lunar-21cm-array/issues/40).

## 4. Reversible decision-point register

All six issues were open when this brief was written. Issues #28 and #30 stay open. Issue #40 stays open. This package does not close them. Computational Package 1 is complete. DEC-008 and issue #10 remain open pending Package 3 measurement. The DEC-005 30 m^2 placeholder is unchanged. Reopen a decision only when a trigger on its issue occurs. The models already compute the alternatives. Do not develop those alternatives in parallel unless a trigger fires.

### Issue #4, DEC-005

[Issue #4](https://github.com/PixnBits/lunar-21cm-array/issues/4) has no comments. P32 is the adopted layout. P16 and P64 remain the alternatives.

P32 is the smallest compared layout with at least four elements on a core axis (planning estimate for the grids; the square-grid redundancy result of Liu et al. 2010 is published and is not claimed for the 6 by 4 core). Its correlator output is 7.936 Mbit/s (calculated), below the 10 Mbit/s FARSIDE reference (planning estimate, published; DEC-005). P64 correlator output is 32.256 Mbit/s (calculated; DEC-005, not a P32 ledger row). P32 full-array resolution at z = 51 is 0.629 deg (calculated). D2n/D2s is 2.579e5 for P16, 1.290e5 for P32, and 6.448e4 for P64 (calculated; the P16 and P64 ratios are DEC-005, and the P32 ratio is also in the ledger).

Triggers on the issue favor P16 when mass or relay capacity binds below the P32 rate of 7.936 Mbit/s (calculated), or when a three-element core axis (planning estimate) is shown to be adequate. They favor P64 when mass and relay capacity cover 32.256 Mbit/s (calculated) and a resolution finer than 0.629 deg (calculated), or a larger core, is required. A requirement for Dark Ages power-spectrum detection favors none of the three.

### Issue #6, DEC-006

[Issue #6](https://github.com/PixnBits/lunar-21cm-array/issues/6) has one comment. The comment, dated in its text 2026-12-29, records an open gap: the halo-link study had not set a shielding or filtering requirement for the digitizer, processor, buffer, and link terminal, and it asked for an allowed in-band level applied to every link option. DEC-007 is that follow-up. The issue stays open.

The adopted baseline is duty-cycled raw or channelized voltage snapshots returned over free-space optical, with correlation at the core. Alternatives, still stated on the issue:

- (a) Continuous raw or reduced (2-bit, 10 MHz subband) voltages over free-space optical.
- (b) Local correlation at the halo against the core (L4), which needs every core voltage stream at the halo, or against a core beam or shared reference (L5).
- (c) An mm-wave or RF link above 25 GHz, subject to measured in-band leakage.
- (d) A tethered fiber hybrid, analog or digital, carrying voltages, power, and a clock.

L4 is not the baseline. The raw reverse broadcast is 17280.000 Mbit/s (calculated), larger than the halo raw aggregate return. The lowest capture duty in the model is 0.01 (planning estimate), which returns 7.200 Mbit/s per element and multiplies noise by 10 (calculated). Storage hardware capacity is not assessed. A clear line of sight is assumed and is not checked against site topography.

### Issue #8, DEC-007

[Issue #8](https://github.com/PixnBits/lunar-21cm-array/issues/8) has no comments. The adopted allowed temperature is the stricter of the published 15 mK limit and the per-element radiometer for 10 MHz and 1000 h (planning estimates for that bandwidth and integration). The ledger lists 15.000 mK at 5 MHz, 12.363 mK at 17 MHz, 3.778 mK at 27.315495 MHz, and 0.833 mK at 50 MHz (calculated). Alternatives on the issue:

- (a) The fixed 15 mK limit only.
- (b) The radiometer limit only.
- (c) A limit stricter than 15 mK if a later science requirement sets one.
- (d) Picket-fence clocking and flagging instead of attenuation, accepting loss of those bins. Alternative (d) receives no decibel credit.

At 17 m, one emitter, the adopted attenuation for the dipole area runs from 69.735 dB to 107.182 dB (calculated). At 500 m the same rows run from 40.365 dB to 77.812 dB (calculated). Four incoherent neighbors add 6.021 dB (calculated). After the largest published 10 MHz feedthrough insertion loss, 74 dB, the minimum four-neighbor row still needs 1.756 dB (calculated). That remainder is unmet attenuation, not spare margin. No enclosure shielding effectiveness is assumed. No project hardware has been measured. Rows at 1 m inside the near-field boundary are reference couplings, not design values.

### Issue #10, DEC-008

[Issue #10](https://github.com/PixnBits/lunar-21cm-array/issues/10) has no comments. DEC-008 adopted the analytic E1 comparison. Package 1 now supplies a full-wave calculation. That calculation is not a measurement. E1, a surface-laid 10 m tip-to-tip dipole with a high-impedance front end at eps_r = 3.00 (published), remains the analytic modeling baseline. The DEC-005 sensitivity keeps A_eff = 30 m^2 (planning estimate, published). Analytic areas are not substituted. The DEC-005 30 m^2 placeholder is unchanged. A physical measurement check of the full-wave or layered-medium sky-side effective area A_eff(f) (Package 3, impedance and beam measurement on regolith simulant) is required before reopening DEC-008 or replacing the 30 m^2 placeholder. The numerical tolerance remains undefined. Alternatives on the issue:

- (a) Replace the placeholder now with the analytic A_eff(f).
- (b) A surface-laid 5 m dipole.
- (c) A 10 m dipole elevated about 1 m (planning estimate).
- (d) A 50 ohm receiver with conjugate matching. A measured 50 ohm LNA noise temperature was not found in the sources reviewed.

For the E1 baseline the sinusoidal-model resonance is 10.302804 MHz (calculated). At 30 MHz the sky-side matched area is 2.8556 m^2 and equals the high-impedance delivered area at a radiation efficiency of 1 (calculated). The high-impedance case is sky-noise dominated at 5, 10, and 17 MHz and receiver-noise dominated from 27.315495 MHz upward (calculated). There is one transition. At 27.315495 MHz the analytic P32 rms is 64.7924 mJy and the placeholder rms is 11.040 mJy at three decimal places (calculated). No E1 row is flagged unreliable.

The baseline-regolith full-wave resonance (eps_r = 3, tan d = 0.005/3, h = 0.05 m (planning estimate), N = 25) is 13.179688 MHz (calculated). At 30 MHz (planning estimate) the sky-side effective area is 9.3988 m^2 (calculated). At 27.315495 MHz (calculated) the P32 high-Z rms is 33.2323 mJy at N = 25 and 33.6329 mJy at N = 35 (calculated). Input impedance near that antiresonance shifts by hundreds of ohms from N = 15 to N = 35 and cannot be stated as converged (calculated). Sky-side area and the P32 rms move only modestly (calculated). The two-layer series at bedrock eps_r = 7.5 spans 23.6713 mJy at 5 m (two_d5_eps7.5, planning estimate) to 54.9400 mJy at 3 m (two_d3_eps7.5, planning estimate) (calculated). The 10 m case (planning estimate) lies inside that range (calculated). These figures do not replace the placeholder.

### Issue #11, DEC-009

[Issue #11](https://github.com/PixnBits/lunar-21cm-array/issues/11) has no comments. Architecture (a) is adopted: redundant calibration of the 6 by 4 core (planning estimate), sky-based breaking of the three absolute degeneracies, and a halo tie-in that solves each of 8 halo gains from 24 core-halo visibilities (planning estimates for the layout; those counts are calculated in DEC-009). Per frequency and polarization, redundant core calibration has four real degeneracies (calculated): one log-amplitude degeneracy and three phase degeneracies (overall phase and the x and y phase tilts). The sky model fixes three of them (the overall amplitude and the x and y phase tilts); the overall phase remains a convention (published; Dillon et al. 2020). The core has 276 baselines, 38 unique groups, and a redundancy margin of 214 (calculated). The first grating condition is 17.634850 MHz (calculated). At 50 MHz (halo timing frequency; band edge, planning estimate, published) the core natural beam is 2.9368 by 4.4757 deg with a peak sidelobe of 0.0000 dB, and the full natural beam is 0.5674 by 0.5763 deg with a peak sidelobe of -0.2195 dB (calculated). The pathfinder resolution of 0.629 deg (calculated) is lambda over the maximum baseline at z = 51. It is not this synthesized FWHM.

Counts below are per frequency and per polarization (calculated). A direction-dependent parameter count was not found in the sources reviewed.

| Alternative | Real unknowns | Real degeneracies | Complex measurements |
| --- | --- | --- | --- |
| (a), adopted. Redundant core, sky absolutes, halo tie-in | 140 | 4 | 468 |
| (b) Sky-based gains for all 32 elements | 64 | 1 | 496 |
| (c) Core only, no halo phase tie-in | 124 | 4 | 276 |
| (d) (a), with a tighter placement tolerance instead of a direction-dependent calibration | 140 | 4 | 468 |

Noiseless placement phase RMS at 50 MHz is 0.702684 deg at 0.05 m, 2.009451 deg at 0.20 m, and 8.552867 deg at 1.00 m (calculated). The sigmas are planning estimates. The free-running halo clock drifts 10.8000 deg in a 60 s dump at 50 MHz (calculated). The coherence limit is 63.984 s (calculated). The correlator complex multiply-add rate is 8.928e10 per second (calculated from pathfinder parameters that are planning estimates). No compute hardware is selected.

### Issue #13, DEC-010

[Issue #13](https://github.com/PixnBits/lunar-21cm-array/issues/13) has no comments. The adopted package is Starship-class cargo for one cluster, a utility rover that deploys the core and carries the halo units to the 500 m ring (option (a); 500 m is a planning estimate), and a high-duty far-side relay with store-and-forward buffering. The carrier is optical or Ka-band, subject to ITU-R RA.479-5 and to DEC-007 at the relay terminal. Alternatives on the issue:

- (b) A lander crane or arm. Treated as core only. A reach to 500 m was not found in the sources reviewed.
- (c) A ballistic or hopper drop of the halo units. It cannot guarantee the 0.05 m to 0.20 m placement cases (planning estimates). Hopper landing accuracy was not found.
- (d) Full ISRU deposition, deferred by DEC-001.
- A single low polar orbiter, and an S-band relay, remain stated alternatives. No published contact duty for a far-side equatorial site was found in the sources reviewed for DEC-010. Geometric site contact duty is now calculated in [docs/relay-orbit-v1.md](relay-orbit-v1.md) (PR #19) and in the Relay orbit ledger. RF link margin, crater-rim terrain masking, and measured contact remain open. DEC-010 and issue #13 remain open. An S-band plan has to be read against the shielded-zone guidance before it can replace Ka-band or optical.

Delivered mass is 755.8592 kg in the low-battery, zero-allowance case and 2593.5284 kg in the high-battery, 500 kg allowance case (calculated). The zero allowance is an exclusion, not a measured mass of zero. The 500 kg allowance is an unsourced planning estimate. Fractions of the published 100 t target are 0.007559 and 0.025935, and either case is one landing (calculated). The baseline rover traverse is 5073.063379 m (calculated). It is a straight-line budget, not a surveyed route. At 0.05 m/s (planning estimate) the motion is 28.1837 h (calculated). Stops are 32.0000 h (planning estimate, published: 1 h per element applied to 32 elements, calculated from the layout). The sum is 60.1837 h (calculated). DEC-010 compares that sum with the 354 h equatorial night (published). Relay volume is 85.7088 GB per 24 h and 1264.2048 GB per 354 h (calculated). The 24 h interval is the model's day window. GB is 1e9 bytes in `sim.delivery_relay`. The published FARSIDE Gateway duty of 0.85 gives a burst of 9.336471 Mbit/s (calculated). A planning-estimate duty of 0.05 gives 158.720000 Mbit/s (calculated). No delivered mass or traverse in the study is measured. No published far-side contact duty was found in the sources reviewed for DEC-010. Geometric site contact duty at the 10 deg elevation mask (planning estimate) is calculated in the Relay orbit ledger and in [docs/relay-orbit-v1.md](relay-orbit-v1.md) (PR #19). Northern and southern L2 halos are in continuous site contact at Isaev and Mare Moscoviense (calculated duty 1.000000). Tsiolkovsky is the exception: northern duty 0.825242, maximum blackout 66.465686 h, peak running-balance buffer 237.3623 GB, and burst 9.616577 Mbit/s; southern duty 0.856893, blackout 46.919072 h, peak running-balance buffer 181.9768 GB, and burst 9.261367 Mbit/s (calculated). The comparison cases are a 12 h ELFO with southern apoapsis and one 100 km polar spacecraft (those orbit elements are planning estimates; the contact figures are calculated). At Isaev the polar joint Earth/site duty is 0.000000 (calculated). At Mare Moscoviense the same ELFO has site duty 0.054302 and joint duty 0.035671 (calculated). The peak buffer is the running-balance store-and-forward depth (calculated). The gap buffer is the correlator volume over the longest blackout (calculated). The Moon is a sphere. RF link margin, crater-rim terrain masking, and measured contact remain open. DEC-010 is unchanged. Issue #13 remains open. Starship lunar cargo performance is not demonstrated in the sources reviewed.

### Issue #28, DEC-011

[Issue #28](https://github.com/PixnBits/lunar-21cm-array/issues/28) records DEC-011. DEC-011 is accepted by N Oliver on 2026-12-31 as a reversible decision-point baseline with reliance gated. It layers a joint solve of element positions and degree-1 log-gains on DEC-009, with positions shared across the four clock bands. The shared-position figure in the Position calibration ledger is a Cramér-Rao bound of 1.348e-6 m at 1000 h and 4.263e-7 m at 10000 h on the legacy sky (calculated), not a demonstrated solver result. The later shared-position study demonstrates the solver on a diffuse sky (docs/position-cal-multiband-v1.md). Gate 1 is demonstrated: MC/CRLB is 8.593e-1 at 1000 h and 9.469e-1 at 10000 h (calculated; 1000 h and 10000 h are planning estimates). Gate 2 is a first realisation, not a HEALPix realisation of the Guzmán, Dowell, or Cong maps, not polarised, and not rotating with LST. Several parameters are planning estimates, and the sky-model sweep moves the joint CRLB by a few percent (calculated). Gate 3 is met by N Oliver's 2027-01-01 explicit acceptance that the PR #25 conservative allowance (1.053e-7 m, calculated) is not met at 5 MHz on the present grid. The numerical allowance is not met. Monte Carlo RMS is 1.313e-6 m at 1000 h and 4.577e-7 m at 10000 h against 1.053e-7 m, and closing takes 2.107e5 h on the joint CRLB or 1.556e5 h on the Monte Carlo residual (calculated extrapolations). Longer integration and a tighter sky model remain computable mitigations; neither is selected as the baseline. Higher bands must still meet their allowances. The DEC-010 placement tolerance is not relaxed until a shared-position multi-band solver is demonstrated and the sky-model sensitivity is re-quantified. 5 MHz does not close. DEC-010 is not relaxed. DEC-009 and DEC-010 stay accepted. DEC-013 is pending. Issue #28 stays open.

### Issue #40, DEC-013

[Issue #40](https://github.com/PixnBits/lunar-21cm-array/issues/40) records DEC-013. DEC-013 is Proposed (reversible decision point) by N Oliver on 2027-01-01. Reliance on DEC-011 requires an explicit gain-noise allocation, a named prerequisite parallel to the sky-model and multi-band-solver gates. Keep computable, from `sim/gain_noise_budget.py` (PR #39): cross-band slope sharing; brighter calibrators or catalogue scale; and a 64-element core. None is the baseline. Acceptance of DEC-013 would not by itself relax DEC-010 or ungate DEC-011. On P32, 17 MHz misses at 1000 h and 10,000 h (Fisher horizon leakage 2.060e1 and 2.060e0; Monte Carlo 2.210e1 and 2.079e0, calculated; `results/gain_noise_budget_v1.csv`) and needs 2.060e4 h on the Fisher t_req (calculated). 17 MHz closes by 10,000 h with inter-band sharing at kappa = 100 (8.074e-1), point-source scale 10 (3.354e-1), or P64 (6.578e-1) (calculated). Integration times, kappa, flux scales, and P64 are planning estimates. Issue #40 stays open.

## 5. 2027 Earth-analog and bench test program

The order is the work order. The year is the DEC-001 planning estimate. It is not a funded schedule. Cost and schedule for every package: not found / not yet costed. A package that uses a powered RF transmitter, a powered optical transmitter, a power rig, or moving or heating hardware does not start without Nick's explicit go. Computational Package 1 is complete. Packages 2-6 remain gated on Nick's explicit hardware go. N Oliver gave no blanket go on 2027-01-01. Packages 2 and 3 are the highest priority. Each still needs an explicit go reference that closes its open fields (binding area, referral distance, permittivity, repeat counts) and names the articles and abort conditions. Packages 4-6 stay gated until the emissions and element-area measurements exist. No package starts without that reference on file.

Hardware plans for Packages 2-6 are in [docs/test-plans/](test-plans/README.md). Each of Packages 2-6 requires N Oliver's explicit go before any hardware work. The program text names that gate as Nick's explicit go. Package 2 is powered RF. Package 3 is powered RF. Package 4 is powered RF and a powered optical transmitter. Package 5 is power rigs and heating. Package 6 is moving hardware. Acceptance for Packages 2 and 3 is the table below. Acceptance for Packages 4 and 5 is not yet defined. Package 6 acceptance is not yet defined. Costs and schedules are not found / not yet costed. Laboratory durations are TBD. The plans leave the following to the go reference, and this brief supplies no values for them: repeat counts; RF-exposure, eye-safety, battery, and machinery numeric limits; Package 2 antenna type, detector mode, conducted-fixture class, and chamber shielding; Package 3 numerical tolerance on A_eff(f), the second permittivity inside the interval named in docs/test-plans/README.md, the dielectric method, the range method, and the simulant product; Package 4 element count, path length, and demonstration duration; Package 5 test load, abort temperature, abort voltage, sample cadence, thermal profile, and vacuum; Package 6 article count, nominal coordinates, planarity definition, and whether the 500 m ring (planning estimate) is on the range. Computational Package 1 has no plan in that directory.

| Order | Work package | Go | Acceptance | Cost and schedule |
| --- | --- | --- | --- | --- |
| 1 | Full-wave electromagnetic simulation of a dipole on regolith. Computational Package 1 is complete. | Not required. The package is computational and operates no transmitter, power rig, or moving or heating hardware. | A physical measurement check of the full-wave or layered-medium sky-side effective area A_eff(f) (Package 3, impedance and beam measurement on regolith simulant) is required before reopening DEC-008 or replacing the 30 m^2 placeholder. The numerical tolerance remains undefined. The DEC-005 30 m^2 placeholder is unchanged. | not found / not yet costed |
| 2 | Shielded-chamber emissions and filter measurements | Required. Powered RF. Nick's explicit go. | A measured emission, referred to the antenna, at or below the adopted allowed temperature in the ledger (calculated). That temperature is the stricter of the published 15 mK limit and the per-element radiometer. No enclosure shielding effectiveness is assumed (DEC-007). | not found / not yet costed |
| 3 | Dipole on regolith simulant: impedance and beam | Required. Powered RF. Nick's explicit go. | A physical measurement check of the full-wave or layered-medium sky-side effective area A_eff(f) (Package 3, impedance and beam measurement on regolith simulant) is required before reopening DEC-008 or replacing the 30 m^2 placeholder. The numerical tolerance remains undefined. | not found / not yet costed |
| 4 | On-sky small-cluster calibration and an optical-link demonstration, 30 to 50 MHz | Required. Powered RF and a powered optical transmitter. Nick's explicit go. | Not yet defined. The 30 to 50 MHz span is the upper part of the 5 to 50 MHz observing band (planning estimate, published) and sits in the receiver-noise-dominated region of the E1 baseline, which begins at 27.315495 MHz (calculated). DEC-006 states that storage capacity and the science duty cycle are not yet assessed. | not found / not yet costed |
| 5 | Battery and thermal-cycle test over 354 h | Required. Power rigs and heating. Nick's explicit go. | Not yet defined. DEC-004 states that no pathfinder night-power budget is defined. The 354 h duration is the published equatorial night used for sizing. | not found / not yet costed |
| 6 | Rover placement tolerance test | Required. Moving hardware. Nick's explicit go. | Not yet defined. The 0.05 m, 0.20 m, and 1.00 m cases are planning estimates in DEC-009, not a pass/fail statistic. DEC-010 states that a hopper cannot guarantee the 0.05 to 0.20 m cases and that no measured rover placement accuracy was found. The placement-tolerance study calculates a sensitivity budget and a re-placement crossing (calculated). Chromatic leakage allowances are in the Calibration smoothing ledger (calculated). The DEC-009 0.05 to 0.20 m band remains the planning-estimate reference, not a pass/fail statistic. | not found / not yet costed |

## 6. Risk register and open gaps

A trigger reopens the named decision. It does not by itself authorize hardware. The test column says which 2027 package produces the evidence. "Does not retire" means the package does not close the risk.

PR #25 degree-1 conservative horizon SNR = 1 allowances are 1.053e-7 m at 5 MHz, 1.451e-6 m at 17 MHz, 2.994e-6 m at 27.315495 MHz, and 2.067e-6 m at 50 MHz (calculated; docs/cal-smoothing-v1.md, Conservative allowances). The 10 percent SNR-loss budgets are 24.223489 m, 5.204855 m, 2.891363 m, and 1.636429 m at 5, 17, 27.315495, and 50 MHz (calculated lengths; the 10 percent loss is a planning estimate; docs/placement-tolerance-v1.md, Summary). The spacing limit is 15.300000 m (planning estimate). The placement study's interpolation crosses that limit at 0.576400 m (calculated).

| Risk | Why it is open | Re-evaluation trigger | 2027 test |
| --- | --- | --- | --- |
| Unknown-position chromatic leakage | Chromatic leakage from an unknown core position is the lead program risk. Cost-limited allowances at SNR = 1 (planning estimate) are 1.053e-7 m to 1.682e-5 m (calculated). SNR = 5 (planning estimate) and unsmoothed cases extend the set below 1e-7 m (calculated). The largest allowance, 1.682e-5 m (calculated), is below every reference placement length, so calibration must determine the actual antenna positions, or a stronger calibration constraint is required. A joint position and degree-1 gain solve at epsilon = 0 recovers a 0.200000 m start to 3.554e-14 m through 1.845e-13 m (calculated). Sky-model fractional error and integration time are then the controlling requirements: horizon tolerances 0, 1.000e-7, 1.000e-6, and 1.000e-6, and the stricter four-budget tolerances 0, 1.000e-8, 1.000e-7, and 1.000e-7, on a decade-spaced grid (calculated). The joint multi-band Cramér-Rao bound is 1.348e-6 m at 1000 h and 4.263e-7 m at 10000 h (calculated). It is not a demonstrated solver result. It meets the PR #25 allowance at 17 MHz and 50 MHz at 1000 h; 5 MHz does not close. Sky-model fidelity is the calibration risk. DEC-011 is accepted by N Oliver on 2026-12-31 as a reversible decision-point baseline with reliance gated. The DEC-010 placement tolerance is not relaxed until a shared-position multi-band solver is demonstrated and the sky-model sensitivity is re-quantified. Gate 1 is demonstrated (MC/CRLB 8.593e-1 at 1000 h and 9.469e-1 at 10000 h, calculated; those hours are planning estimates). Gate 2 is a first realisation with the limitations in the sky-model row. Gate 3 is met by N Oliver's 2027-01-01 explicit acceptance that the PR #25 conservative allowance (1.053e-7 m, calculated) is not met at 5 MHz on the present grid. The numerical allowance is not met. At 17 MHz and 1000 h the headline position flag is meets (not robust). Horizon leakage does not meet at 5 MHz or at 17 MHz on the tested grid; at 27.315495 MHz it does not meet at 1000 h and meets at 10000 h; at 50 MHz it meets at both (calculated; docs/position-cal-multiband-v1.md, Headline). Gate 4, factor 3.000000 (planning estimate), does not fire. DEC-010 is not relaxed. Issue #28 stays open. | Reopen the DEC-011 baseline if the joint shared-position bound exceeds a PR #25 allowance at an integration this brief marks as meeting, if 5 MHz must close on that allowance, if the sky-model fractional error exceeds the decade-resolved tolerance in the Position calibration ledger (calculated), or if a demonstrated multi-band solver's residual position RMS or leakage exceeds the joint Cramér-Rao bound by more than a factor of a few under the same noise and model assumptions. | Package 6. The pass/fail statistic is not yet defined. |
| Sky-model fidelity | Gate 2 has a first realisation: 113 diffuse pixels plus a global-HI monopole, spectral index, curvature, and free-free absorption (calculated pixel count; docs/position-cal-multiband-v1.md, Sky model). It is not a HEALPix realisation of the Guzmán, Dowell, or Cong maps, it is not polarised, and it does not rotate with LST. Several parameters are planning estimates. The sky-model sweep moves the joint CRLB by a few percent (calculated). | A sky realisation that is polarised, rotates with LST, or uses the published maps, and that reports the joint-CRLB movement. Issue #28. | Does not retire. The follow-up is computational and does not authorize hardware. |
| 5 MHz shortfall | Gate 3 is met by N Oliver's 2027-01-01 explicit acceptance that the PR #25 conservative allowance (1.053e-7 m, calculated) is not met at 5 MHz on the present grid. The numerical allowance is not met. Monte Carlo RMS is 1.313e-6 m at 1000 h and 4.577e-7 m at 10000 h against that allowance (calculated; 1000 h and 10000 h are planning estimates). The diffuse-sky joint CRLB is 1.528e-6 m and 4.833e-7 m at those hours (calculated). Closing takes 2.107e5 h on the joint CRLB or 1.556e5 h on the Monte Carlo residual (calculated extrapolations). Longer integration and a tighter sky model remain computable mitigations; neither is selected as the baseline. Higher bands must still meet their allowances. 5 MHz does not close. DEC-010 is not relaxed. | A 5 MHz treatment whose residual position RMS is at or below 1.053e-7 m (calculated allowance), or a later decision that withdraws the 2027-01-01 acceptance. Issue #28. | Does not retire. |
| Gain-solution noise | At 17 MHz and 27.315495 MHz the noiseless shared solve at epsilon = 2.000e-7 and sigma = 0.050000 m (planning estimate) gives conservative horizon leakage 7.870e-1 and 5.277e-2 (calculated). The noisy Monte Carlo horizon leakage at 1000 h (planning estimate) is 2.113e1 and 2.312e0, and the CRLB-sized prediction that refits degree-1 gains on noisy visibilities is 2.019e1 and 2.165e0 (calculated; ratios 1.047e0 and 1.068e0; results/position_cal_multiband_v1.csv rows leak/conservative/horizon_shell, verdict/mc_leak/horizon_conservative, mc/leak_pred/horizon_conservative, and mc/leak_ratio/horizon). Thermal noise in the gain refit, not the position residual, dominates those leakage misses. The gain-noise budget is results/gain_noise_budget_v1.csv (PR #39). DEC-013 is Proposed by N Oliver on 2027-01-01; none of cross-band slope sharing, catalogue scale, or a 64-element core is the baseline. Acceptance of DEC-013 would not by itself relax DEC-010 or ungate DEC-011. | An accepted gain-noise allocation (DEC-013, [issue #40](https://github.com/PixnBits/lunar-21cm-array/issues/40)), or a refit whose horizon leakage at 17 MHz and 27.315495 MHz is at or below 1 on the tested grid. | Does not retire. |
| Power-spectrum detection | D2n/D2s for P32 is 1.290e5 (calculated). Dark Ages power-spectrum detection is out of scope for P32. | A requirement for that detection. Issue #4 favors none of P16, P32, or P64. | Does not retire. |
| Element area versus the placeholder | At 30 MHz (planning estimate) the E1 sky-side area is 2.8556 m^2 and the full-wave baseline-regolith sky-side area is 9.3988 m^2 (calculated). The placeholder is 30 m^2 (planning estimate, published). At 27.315495 MHz (calculated) the analytic rms is 64.7924 mJy, the full-wave N = 25 rms is 33.2323 mJy, and the N = 35 rms is 33.6329 mJy (calculated). Input impedance near that antiresonance cannot be stated as converged (calculated). The two-layer bedrock eps_r = 7.5 series spans 23.6713 mJy at two_d5_eps7.5 (5 m, planning estimate) to 54.9400 mJy at two_d3_eps7.5 (3 m, planning estimate) (calculated). The placeholder rms is 11.040 mJy (calculated). Package 1 does not close this risk. | A physical measurement check of the full-wave or layered-medium sky-side effective area A_eff(f) (Package 3, impedance and beam measurement on regolith simulant) is required before reopening DEC-008 or replacing the 30 m^2 placeholder. The numerical tolerance remains undefined. | Package 1 calculation is complete and does not close the risk. Package 3 supplies the measurement and remains gated on Nick's explicit hardware go. |
| Receiver noise above the crossover | The E1 baseline is receiver-noise dominated from 27.315495 MHz (calculated). A measured 50 ohm LNA temperature was not found. | A measured front-end noise and input impedance (issue #10). | Packages 3 and 4. The acceptance criterion is not yet defined. |
| In-band self-interference | Core-spacing attenuation is 69.735 to 107.182 dB, and the 500 m range is 40.365 to 77.812 dB (calculated). Four neighbors leave 1.756 dB unmet after 74 dB (calculated, published insertion loss). No project hardware has been measured. | A measured emission that replaces the RE102 reference levels (issue #8). | Package 2, against the adopted allowed temperature. |
| Halo snapshots and the reverse path | Duty 0.01 is a planning estimate. The return is 7.200 Mbit/s and the noise factor is 10 (calculated). The L4 reverse path is 17280.000 Mbit/s (calculated). Storage capacity and the science duty are not assessed. Line of sight is not checked against topography. | The triggers on issue #6, including a need for continuous coverage, blocked line of sight, or measured optical-terminal emissions or power. | Package 4. The acceptance criterion is not yet defined. |
| Halo clock | Drift is 10.8000 deg in 60 s at 50 MHz (calculated). The coherence limit is 63.984 s (calculated). The published 1760 s DEX interval does not meet that limit. No clock has been measured. | A measured Allan deviation different from the 1e-11 model (published input; issue #11). | Not a separate package. Package 4 can host it. The criterion is not yet defined. |
| Core grating lobe | Onset is 17.634850 MHz (calculated). At 50 MHz the core natural sidelobe is 0.0000 dB (calculated). Architectures (a) through (d) do not remove it. | A sidelobe requirement the calculated lobe does not meet (issue #11). | Does not retire. |
| Placement | Phase RMS at 50 MHz is 0.702684 deg at 0.05 m and 8.552867 deg at 1.00 m (calculated; sigmas are planning estimates). Chromatic leakage allowances are calculated in the Calibration smoothing ledger. No rover accuracy has been measured. DEC-011 is accepted by N Oliver on 2026-12-31 as a reversible decision-point baseline with reliance gated. The DEC-010 placement tolerance is not relaxed until a shared-position multi-band solver is demonstrated and the sky-model sensitivity is re-quantified. Once that baseline holds, the operational targets remain the 50 MHz sensitivity budget of 1.636429 m (calculated) and re-placement when the mean minimum nearest-neighbour spacing falls below 15.300000 m (planning estimate), which the placement study's interpolation crosses at 0.576400 m (calculated). DEC-009 and DEC-010 remain accepted. | A measured placement, in particular beyond 0.20 m (planning estimate) or the published 0.1 m HERA high case (issue #11 and issue #13). | Package 6. The pass/fail statistic is not yet defined. |
| Night power and halo power | No pathfinder night-power budget is defined (DEC-004). Specific mass is 3.327068 kg/W and the MMRTG crossover is 13.53 W (calculated). Halo power is undecided (DEC-005). | A measured per-element night power that moves battery mass across a later limit (issue #4 and issue #6). | Package 5. The criterion is not yet defined. |
| Mass rollup and relay contact | The 0 kg and 500 kg allowances are planning estimates. Relay-terminal, core-wiring, solar, electronics, and thermal masses were not found and are outside the sum. No published far-side equatorial contact duty was found in the sources reviewed for DEC-010. Geometric site contact duty is calculated in [docs/relay-orbit-v1.md](relay-orbit-v1.md) (PR #19). RF link margin, crater-rim terrain masking, and measured contact remain open. DEC-010 and issue #13 remain open. Starship lunar cargo performance is not demonstrated. No public Starship lander specification is in the sources reviewed. | A sourced mass, a public lander specification, a measured cargo capacity, a measured contact duty, an RF link margin, or crater-rim terrain masking (issue #13). | Does not retire. No package flies cargo or measures contact. |
| Site selection at lander scale | DEC-012 Variant A is the ranking of record. Pauli, Mare Moscoviense, and Isaev lead at 0.903041, 0.838591, and 0.825024 (calculated; ledger rows v3a_rank_1_fom, v3a_rank_2_fom, v3a_rank_3_fom). Variant B is a sensitivity case. Issue #30 stays open. The access term measures whether the ~60 m pixels (one pixel 59.2253 m at the equator, calculated) inside the disk are tilted and planar. It does not certify a boulder-free landing. No public lander specification is in the sources reviewed, so no Starship slope or ellipse is used. The 5, 10, and 15 deg slope-limit sweep stays a sensitivity study. The DEC-003 screen does not resolve lander-scale hazards (DEC-002). Magnetic flags and the v3 magnetic column stay at weight 0, and not_identified does not establish a weak field (DEC-003). | A public lander specification (issue #30), or a higher-resolution local DEM (LROC NAC stereo or equivalent) for Pauli, Mare Moscoviense, and Isaev. | Does not retire. |
| Many clusters treated as one cluster copied | The delivery table scales mass and element count linearly. Inter-cluster sensitivity and the compact-core correlator rate are calculated in [docs/intercluster-scaling-v1.md](intercluster-scaling-v1.md) (calculated). Inter-cluster calibration remains unmodeled. Foreground wedge and horizon-limit loss are calculated in the Foreground wedge and Calibration smoothing ledgers. Mutual coupling, topography, and inter-cluster backhaul mass remain unmodeled. | A requirement for inter-cluster calibration, or a measurement that replaces this thermal-noise law. | Does not retire. |

Programmatic gaps, stated once: the six issues remain open; issues #28, #30, and #40 stay open; costs and schedules are not found / not yet costed. Computational Package 1 is complete. Packages 2-6 remain gated on Nick's explicit hardware go.

## 7. Scaling roadmap

The Scaling table in section 2 is produced by `sim.phase1_summary` from `sim.delivery_relay.cluster_mass_kg`, `scale_rows`, `cargo_fraction`, and `landing_count`. Cluster counts of 1, 10, and 100 are the cases in that module. One is the P32 reference. Ten and one hundred are planning estimates (`SCALE_COUNTS`). Each row uses one deployer per cluster. The low case is the low battery and the minimum allowance. The high case is the high battery and the maximum allowance. The compact table below is read from that ledger. It is not a second calculation. The 100 t capacity is published.

| Step | Clusters | Elements | Margined mass, low (kg) | Margined mass, high (kg) | Fraction of 100 t, low | Fraction of 100 t, high | Landings, low | Landings, high |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P32 | 1 (planning estimate) | 32 (calculated, planning estimate) | 755.8592 (calculated) | 2593.5284 (calculated) | 0.007559 (calculated) | 0.025935 (calculated) | 1 (calculated) | 1 (calculated) |
| Ten clusters | 10 (planning estimate) | 320 (calculated, planning estimate) | 7558.5925 (calculated) | 25935.2842 (calculated) | 0.075586 (calculated) | 0.259353 (calculated) | 1 (calculated) | 1 (calculated) |
| One hundred clusters | 100 (planning estimate) | 3200 (calculated, planning estimate) | 75585.9248 (calculated) | 259352.8421 (calculated) | 0.755859 (calculated) | 2.593528 (calculated) | 1 (calculated) | 3 (calculated) |

These masses are linear copies of one cluster. They account for mass, landing count, and element headcount. Inter-cluster sensitivity and compact-core correlator rates are calculated in the Inter-cluster scaling ledger and in [docs/intercluster-scaling-v1.md](intercluster-scaling-v1.md) (calculated). On the linear law at 1000 h (planning estimate, published) and SNR = 1 (planning estimate), the cluster-count penalty versus the DEC-005 30 m^2 placeholder (planning estimate, published) is 5.42x for Package 1 and 14.17x for DEC-008 E1 (calculated). The Package 3 measurement governs which factor applies. Inter-cluster calibration remains unmodeled. Foreground wedge and horizon-limit loss are calculated in the Foreground wedge and Calibration smoothing ledgers. Mutual coupling, topography, and inter-cluster backhaul mass remain unmodeled. Copying P32 does not by itself reach the published power-spectrum concepts cited in section 1. The single-cluster P32 D2n/D2s in the ledger is unchanged (calculated). FarView-scale Dark Ages cosmology remains a later program.

Compact-core horizon avoidance on the DEC-005 placeholder is read from the Foreground wedge ledger. It is not a second calculation. The no-wedge cluster counts are the shared visibility-stack and compact-core counts in the Inter-cluster scaling ledger (calculated). The sampled shell fraction on these horizon rows is 0.004003 (calculated).

| Integration (h) | SNR | No-wedge clusters | Horizon-avoidance clusters | Landings, low | Landings, high |
| --- | --- | --- | --- | --- | --- |
| 1000 (planning estimate, published) | SNR = 1 (planning estimate) | 128954 (calculated) | 2038140 (calculated) | 15406 (calculated) | 52860 (calculated) |
| 1000 (planning estimate, published) | SNR = 5 (planning estimate) | 644770 (calculated) | 10190700 (calculated) | 77028 (calculated) | 264299 (calculated) |
| 5000 (planning estimate) | SNR = 1 (planning estimate) | 25791 (calculated) | 407628 (calculated) | 3082 (calculated) | 10572 (calculated) |
| 5000 (planning estimate) | SNR = 5 (planning estimate) | 128954 (calculated) | 2038140 (calculated) | 15406 (calculated) | 52860 (calculated) |
| 10000 (planning estimate) | SNR = 1 (planning estimate) | 12896 (calculated) | 203814 (calculated) | 1541 (calculated) | 5286 (calculated) |
| 10000 (planning estimate) | SNR = 5 (planning estimate) | 64477 (calculated) | 1019070 (calculated) | 7703 (calculated) | 26430 (calculated) |

At 1000 h (planning estimate, published) and SNR = 1 (planning estimate), the compact-core horizon-avoidance cluster-count penalty matches the no-wedge penalty: 5.42x for Package 1 and 14.17x for DEC-008 E1 (calculated). Package 1 and DEC-008 E1 horizon-avoidance cluster counts are in the Foreground wedge ledger. The Package 3 measurement governs which penalty applies. Inter-cluster calibration remains unmodeled.

At 10000 h (planning estimate) and SNR = 1 (planning estimate), with no wedge, the coherent visibility stack and the compact core give 12896 clusters on the DEC-005 30 m^2 placeholder, 69888 on Package 1 full-wave, and 182674 on DEC-008 E1 (calculated; docs/foreground-wedge-v1.md, Revised cluster thresholds; Inter-cluster scaling ledger). The range 12896 to 182674 spans those element-area baselines. The low end is the DEC-005 30 m^2 placeholder. The high end is DEC-008 E1. Compact-core horizon avoidance at the same point is 203814, 1104583, and 2887183 (calculated).

## 8. Regeneration

From the repository root:

```bash
python3 -m sim.phase1_summary
```

The command reads the simulation modules, runs the cross-module checks, and only then writes `results/phase1_summary_v1.csv` and `results/phase1_summary_v1.md`. A failed check exits nonzero and writes nothing. `--output-dir DIR` selects another directory and still writes only those two files. Site ranking v3 rows are read from `results/site_fom_v3.csv`. The old-rank check reads `results/ranking_adopted.csv`. Shared-position multi-band rows are read from `results/position_cal_multiband_v1.csv`. sim.position_cal_multiband.evaluate_study is not re-run. Gain-solution noise rows are read from `results/gain_noise_budget_v1.csv`. sim.gain_noise_budget.evaluate_study is not re-run. Other values are not copied from committed result files. The command does not use the network.

## 9. Open items

- Costs and schedules for the section 5 packages: not found / not yet costed.
- Package 1 calculation is complete. The numerical tolerance on the Package 3 A_eff(f) measurement remains undefined, as do the acceptance tolerances for packages 4, 5, and 6.
- Pathfinder night-power budget: not defined (DEC-004). Halo power: undecided (DEC-005).
- On-element storage capacity and the science duty cycle: not assessed (DEC-006).
- Geometric far-side equatorial and site contact duty is calculated in [docs/relay-orbit-v1.md](relay-orbit-v1.md) (PR #19). No published contact duty was found in the sources reviewed for DEC-010. The calculated values use a spherical Moon. RF link margin, crater-rim terrain masking, and measured contact remain open. DEC-010 and issue #13 remain open.
- Relay-terminal mass, core-wiring mass, and solar, electronics, and thermal masses: not found in the sources reviewed (DEC-010).
- Measured rover placement accuracy and hopper landing accuracy: not found (DEC-010).
- Starship lunar cargo performance: not demonstrated in the sources reviewed (DEC-010). No public Starship lander specification is in the sources reviewed.
- Direction-dependent calibration parameter count, and a measured 50 ohm LNA noise temperature: not found (DEC-009, DEC-008).
- Inter-cluster thermal-noise scaling is calculated in [docs/intercluster-scaling-v1.md](intercluster-scaling-v1.md) (calculated). On the linear law, the cluster-count penalty versus the DEC-005 30 m^2 placeholder is 5.42x for Package 1 and 14.17x for DEC-008 E1 (calculated). The Package 3 measurement governs which penalty applies. Inter-cluster calibration remains unmodeled. Foreground wedge and horizon-limit loss are calculated in the Foreground wedge and Calibration smoothing ledgers. Mutual coupling, topography, and inter-cluster backhaul mass remain unmodeled.
- Issues #4, #6, #8, #10, #11, and #13: open. DEC-011 is accepted by N Oliver on 2026-12-31 as a reversible decision-point baseline with reliance gated ([issue #28](https://github.com/PixnBits/lunar-21cm-array/issues/28)). The DEC-010 placement tolerance is not relaxed until a shared-position multi-band solver is demonstrated and the sky-model sensitivity is re-quantified. Gate 1 is demonstrated. Gate 2 is a first realisation with the limitations in Section 6. Gate 3 is met by N Oliver's 2027-01-01 explicit acceptance that the PR #25 conservative allowance (1.053e-7 m, calculated) is not met at 5 MHz on the present grid. The numerical allowance is not met. The gain-noise budget is results/gain_noise_budget_v1.csv (PR #39). DEC-013 is Proposed ([issue #40](https://github.com/PixnBits/lunar-21cm-array/issues/40)); none of the computable mitigations is the baseline. DEC-010 is not relaxed. Issue #28 stays open. DEC-012 is accepted, Variant A (terrain-only access), by N Oliver on 2026-12-31 ([issue #30](https://github.com/PixnBits/lunar-21cm-array/issues/30)). Pauli, Mare Moscoviense, and Isaev lead at 0.903041, 0.838591, and 0.825024 (calculated). Variant B is a sensitivity case. The access term does not certify a boulder-free landing at the ~60 m pixel scale (one pixel 59.2253 m at the equator, calculated). Issue #30 stays open. Issue #40 stays open.
- N Oliver approved on 2027-01-01 high-resolution terrain models for Pauli, Mare Moscoviense, and Isaev. Use existing controlled NAC DTMs if they cover the sites; otherwise the next step is new stereo pairs or processing. Variant A remains the ranking of record until new DEMs are ingested and the FoM is re-run.
- The funding target remains not yet costed. The audience is technical and program reviewers who need an auditable decision log and regeneration path, for example NASA/NIAC-style review, private-space or foundation technical diligence, or internal Phase-1 review. The proposal format is this brief's current structure. Section 10 lists the Phase-1 work items. Package costs and schedules remain not found / not yet costed.

## 10. Asks and milestones

The funding target remains not yet costed. The audience is technical and program reviewers who need an auditable decision log and regeneration path, for example NASA/NIAC-style review, private-space or foundation technical diligence, or internal Phase-1 review. The proposal format is this brief's current structure. Costs and schedules are TBD. No package cost is stated here. Where a cost was sought and not found, the text says not found / not yet costed.

What funding would buy is Phase-1 work, in three groups.

Hardware. Each of Packages 2-6 requires N Oliver's explicit go before any hardware work. Packages 2-6 remain gated on Nick's explicit hardware go. N Oliver gave no blanket go on 2027-01-01. Packages 2 and 3 are the highest priority. Each still needs an explicit go reference that closes its open fields (binding area, referral distance, permittivity, repeat counts) and names the articles and abort conditions. Packages 4-6 stay gated until the emissions and element-area measurements exist. No package starts without that reference on file. The plans are in [docs/test-plans/](test-plans/README.md). Package 2 is powered RF: shielded-chamber emissions and filter measurements, with the Section 5 acceptance. Package 3 is powered RF: dipole impedance and beam on regolith simulant, with the Section 5 acceptance. That measurement is what governs any reopening of DEC-008. Package 4 is powered RF and a powered optical transmitter. Its acceptance is not yet defined. Package 5 is power rigs and heating over the published 354 h night. Its acceptance is not yet defined. Package 6 is moving hardware: the rover placement test. Its acceptance is not yet defined. A trigger reopens a decision. It does not authorize hardware.

Computational follow-ups. These do not require the hardware go. One is sky-model fidelity beyond the first realisation in docs/position-cal-multiband-v1.md. One is a 5 MHz treatment scored against the PR #25 allowance of 1.053e-7 m (calculated); N Oliver accepted that shortfall on 2027-01-01, and that treatment is not the baseline. One is an accepted gain-noise allocation; DEC-013 is Proposed and the budget is results/gain_noise_budget_v1.csv (PR #39). None of these relaxes DEC-010.

Site products. N Oliver approved on 2027-01-01 high-resolution terrain models for Pauli, Mare Moscoviense, and Isaev, with FoMs 0.903041, 0.838591, and 0.825024 (calculated; ledger rows v3a_rank_1_fom, v3a_rank_2_fom, v3a_rank_3_fom). Use existing controlled NAC DTMs if they cover the sites; otherwise the next step is new stereo pairs or processing. Variant A remains the ranking of record until new DEMs are ingested and the FoM is re-run. The ~60 m access term does not certify a boulder-free landing.

Milestones are evidence deliverables tied to gates and decision triggers. They are not dates.

- Gate 1 stays the demonstrated shared-position solver until a later sky moves the MC/CRLB comparison (8.593e-1 at 1000 h and 9.469e-1 at 10000 h, calculated; those hours are planning estimates).
- Gate 2 is a sky realisation that states whether it uses the published maps, polarisation, and LST rotation, and that reports the joint-CRLB movement. The present 113-pixel realisation is the first. It does not close the gate.
- Gate 3 is met by N Oliver's 2027-01-01 explicit acceptance of the 5 MHz shortfall. The calculated extrapolations name 2.107e5 h on the joint CRLB and 1.556e5 h on the Monte Carlo residual. The tested grid does not meet the allowance of 1.053e-7 m (calculated). Higher bands must still meet their allowances.
- Gain noise is a budget that separates gain-refit leakage from position leakage at 17 MHz and 27.315495 MHz. The present ratios at 1000 h are 1.047e0 and 1.068e0 (calculated). DEC-013 is Proposed; none of sharing, catalogue scale, or P64 is the baseline.
- Sites are a local DEM product for Pauli, Mare Moscoviense, and Isaev at a resolution the ~60 m pixels (one pixel 59.2253 m at the equator, calculated) do not provide. N Oliver approved that product on 2027-01-01. Variant A remains the ranking of record until new DEMs are ingested and the FoM is re-run.
- Packages 2-6 produce the Section 5 acceptance evidence only after N Oliver's explicit go. Where acceptance is not yet defined, the go reference sets it before a result can be scored.

Issue #28 stays open. Issue #30 stays open. Issue #40 stays open. Issues #4, #6, #8, #10, #11, and #13: open. DEC-010 is not relaxed.
