# RF scoring options (v2)

Four rankings of `data/candidate_sites_v1.csv`. v1 is min-max normalization with the DEC-001 weights (calculated). Option (a) scores the same four columns on fixed anchors (calculated). Option (b) replaces the RF score with clamp((theta - 113.2) / (115.0 - 113.2), 0, 1) and keeps the other fixed anchors and the DEC-001 weights (calculated). Option (c) drops sites with theta below 115.0 deg, sets the RF weight to 0, and renormalizes (calculated). Theta is recomputed from latitude and longitude (calculated). Option (a) uses the four-decimal values stored in the candidate CSV. FoM values are not comparable across options, or across sensitivity scenarios.

Normalized weights for v1, (a), and (b): rf_quiet_proxy=0.400000, mean_slope_deg=0.250000, roughness_m=0.150000, starship_access_score=0.200000 (calculated). Normalized weights for (c): rf_quiet_proxy=0.000000, mean_slope_deg=0.416667, roughness_m=0.250000, starship_access_score=0.333333 (calculated). Those (c) weights are 0.25/0.60, 0.15/0.60, and 0.20/0.60, which round to 0.4167, 0.2500, and 0.3333 at four decimal places.

The minimum theta is PAULI at 121.7970 deg (calculated), 121.8 deg to one decimal place. Every candidate is inside the 115 deg boundary, the saturating score is 1 at every site, and the screen drops nobody. Options (b) and (c) give the same order.

On this set the FoM of (b) equals 0.40 plus 0.60 times the FoM of (c) (calculated). The orders match because every saturating score is 1, which adds the same constant to every site.

Magnetic flags are qualitative and are not in the FoM. FarView section 3.2 says the site should ideally be free of magnetic anomalies (published).

## Side-by-side ranks

| site_id | magnetic_flag | theta_deg | v1 | v1_fom | a | a_fom | b | b_fom | c | c_fom |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| LACUS_LUXURIAE | not_identified | 160.351202 | 1 | 0.915040 | 1 | 0.712840 | 8 | 0.830480 | 8 | 0.717467 |
| VAN_DE_GRAAFF | near_anomalies | 153.954838 | 2 | 0.829664 | 2 | 0.687495 | 7 | 0.843455 | 7 | 0.739092 |
| KOHLSCHUTTER | not_identified | 150.616876 | 3 | 0.823038 | 7 | 0.630798 | 9 | 0.806758 | 9 | 0.677929 |
| ISAEV | not_identified | 143.892673 | 4 | 0.791119 | 3 | 0.672208 | 1 | 0.888408 | 1 | 0.814013 |
| MARE_MOSCOVIENSE | basin_anomaly | 141.154054 | 5 | 0.713471 | 5 | 0.652268 | 2 | 0.884868 | 2 | 0.808113 |
| THOMSON_MARE_INGENII | on_anomaly_group | 144.747098 | 6 | 0.711616 | 4 | 0.652722 | 4 | 0.863803 | 4 | 0.773004 |
| LEIBNITZ | basin_anomaly | 144.190201 | 7 | 0.686947 | 6 | 0.638973 | 5 | 0.853413 | 5 | 0.755688 |
| TSIOLKOVSKY | not_identified | 125.432253 | 8 | 0.572729 | 8 | 0.554990 | 3 | 0.881750 | 3 | 0.802917 |
| UNNAMED_SMALL_CRATER | not_identified | 156.475728 | 9 | 0.501118 | 12 | 0.406900 | 13 | 0.547780 | 13 | 0.246300 |
| VON_KARMAN | not_identified | 134.048437 | 10 | 0.500244 | 9 | 0.525540 | 10 | 0.800700 | 10 | 0.667833 |
| SOUTHERN_APOLLO | not_identified | 133.007017 | 11 | 0.467449 | 11 | 0.458663 | 11 | 0.740063 | 11 | 0.566771 |
| PAULI | not_identified | 121.796961 | 12 | 0.416764 | 10 | 0.504433 | 6 | 0.852953 | 6 | 0.754921 |
| CROCCO | not_identified | 126.406709 | 13 | 0.358222 | 13 | 0.392740 | 12 | 0.713660 | 12 | 0.522767 |

Ranks and FoM values are calculated. Theta is calculated. The flag is unscored.

## Spearman rank correlation

| left | right | spearman | n_common |
| --- | --- | --- | --- |
| v1 | graded | 0.901099 | 13 |
| v1 | saturating | 0.412088 | 13 |
| v1 | screened | 0.412088 | 13 |
| graded | saturating | 0.626374 | 13 |
| graded | screened | 0.626374 | 13 |
| saturating | screened | 1.000000 | 13 |

Spearman correlation is the Pearson correlation of rank positions on the common sites (calculated). It is reused from `sim.sensitivity`.

## Sensitivity of option (a)

Each scenario keeps fixed anchors. A named worst-anchor replaces only that end of the default pair. Base weights: rf_quiet_proxy=0.400000, mean_slope_deg=0.250000, roughness_m=0.150000, starship_access_score=0.200000.

This set has 12 scenarios, including the base. The rank range covers every scenario in the set (calculated).

LACUS_LUXURIAE ranges from rank 1 to rank 3. Sites in the base top 6 that move: LACUS_LUXURIAE 1 to 3; VAN_DE_GRAAFF 2 to 5; ISAEV 1 to 6; THOMSON_MARE_INGENII 3 to 5; MARE_MOSCOVIENSE 2 to 6; LEIBNITZ 4 to 7.

| scenario | top 3 |
| --- | --- |
| base | 1. LACUS_LUXURIAE (FoM 0.712840), 2. VAN_DE_GRAAFF (FoM 0.687495), 3. ISAEV (FoM 0.672208) |
| slope_worst_2deg | 1. LACUS_LUXURIAE (FoM 0.644200), 2. MARE_MOSCOVIENSE (FoM 0.625807), 3. VAN_DE_GRAAFF (FoM 0.625560) |
| slope_worst_3deg | 1. LACUS_LUXURIAE (FoM 0.682333), 2. VAN_DE_GRAAFF (FoM 0.659968), 3. ISAEV (FoM 0.651278) |
| slope_worst_8deg | 1. LACUS_LUXURIAE (FoM 0.730000), 2. VAN_DE_GRAAFF (FoM 0.702979), 3. ISAEV (FoM 0.683981) |
| slope_worst_15deg | 1. LACUS_LUXURIAE (FoM 0.743347), 2. VAN_DE_GRAAFF (FoM 0.715022), 3. ISAEV (FoM 0.693137) |
| roughness_worst_3m | 1. LACUS_LUXURIAE (FoM 0.644160), 2. ISAEV (FoM 0.630890), 3. VAN_DE_GRAAFF (FoM 0.628460) |
| roughness_worst_12m | 1. LACUS_LUXURIAE (FoM 0.753500), 2. VAN_DE_GRAAFF (FoM 0.717013), 3. ISAEV (FoM 0.692866) |
| roughness_worst_20m | 1. LACUS_LUXURIAE (FoM 0.769764), 2. VAN_DE_GRAAFF (FoM 0.728819), 3. ISAEV (FoM 0.701130) |
| terrain_tight_2.5deg_3m | 1. ISAEV (FoM 0.599495), 2. MARE_MOSCOVIENSE (FoM 0.598695), 3. LACUS_LUXURIAE (FoM 0.598400) |
| terrain_loose_10deg_12m | 1. LACUS_LUXURIAE (FoM 0.776380), 2. VAN_DE_GRAAFF (FoM 0.737658), 3. KOHLSCHUTTER (FoM 0.712089) |
| access_worst_lat60 | 1. LACUS_LUXURIAE (FoM 0.691620), 2. VAN_DE_GRAAFF (FoM 0.659385), 3. ISAEV (FoM 0.652767) |
| access_weight_0 | 1. LACUS_LUXURIAE (FoM 0.694100), 2. VAN_DE_GRAAFF (FoM 0.679644), 3. THOMSON_MARE_INGENII (FoM 0.658128) |

| site_id | base_rank | min_rank | max_rank |
| --- | --- | --- | --- |
| LACUS_LUXURIAE | 1 | 1 | 3 |
| VAN_DE_GRAAFF | 2 | 2 | 5 |
| ISAEV | 3 | 1 | 6 |
| THOMSON_MARE_INGENII | 4 | 3 | 5 |
| MARE_MOSCOVIENSE | 5 | 2 | 6 |
| LEIBNITZ | 6 | 4 | 7 |

## Sensitivity of option (c)

Each scenario keeps the screen and the RF weight at 0. Base weights: rf_quiet_proxy=0.000000, mean_slope_deg=0.416667, roughness_m=0.250000, starship_access_score=0.333333. `access_weight_0` also sets the access weight to 0 before renormalization.

This set has 12 scenarios, including the base. The rank range covers every scenario in the set (calculated).

ISAEV ranges from rank 1 to rank 6. Sites in the base top 6 that move: ISAEV 1 to 6; MARE_MOSCOVIENSE 1 to 3; TSIOLKOVSKY 2 to 5; THOMSON_MARE_INGENII 3 to 5; LEIBNITZ 4 to 8; PAULI 1 to 9.

| scenario | top 3 |
| --- | --- |
| base | 1. ISAEV (FoM 0.814013), 2. MARE_MOSCOVIENSE (FoM 0.808113), 3. TSIOLKOVSKY (FoM 0.802917) |
| slope_worst_2deg | 1. MARE_MOSCOVIENSE (FoM 0.764012), 2. TSIOLKOVSKY (FoM 0.745667), 3. ISAEV (FoM 0.735525) |
| slope_worst_3deg | 1. MARE_MOSCOVIENSE (FoM 0.788512), 2. ISAEV (FoM 0.779129), 3. TSIOLKOVSKY (FoM 0.777472) |
| slope_worst_8deg | 1. ISAEV (FoM 0.833634), 2. MARE_MOSCOVIENSE (FoM 0.819138), 3. TSIOLKOVSKY (FoM 0.817229) |
| slope_worst_15deg | 1. ISAEV (FoM 0.848896), 2. TSIOLKOVSKY (FoM 0.828361), 3. MARE_MOSCOVIENSE (FoM 0.827713) |
| roughness_worst_3m | 1. MARE_MOSCOVIENSE (FoM 0.748225), 2. ISAEV (FoM 0.745150), 3. TSIOLKOVSKY (FoM 0.726600) |
| roughness_worst_12m | 1. ISAEV (FoM 0.848444), 2. TSIOLKOVSKY (FoM 0.841075), 3. MARE_MOSCOVIENSE (FoM 0.838056) |
| roughness_worst_20m | 1. ISAEV (FoM 0.862216), 2. TSIOLKOVSKY (FoM 0.856338), 3. MARE_MOSCOVIENSE (FoM 0.850034) |
| terrain_tight_2.5deg_3m | 1. MARE_MOSCOVIENSE (FoM 0.718825), 2. ISAEV (FoM 0.692825), 3. TSIOLKOVSKY (FoM 0.688433) |
| terrain_loose_10deg_12m | 1. ISAEV (FoM 0.874606), 2. TSIOLKOVSKY (FoM 0.860158), 3. MARE_MOSCOVIENSE (FoM 0.852756) |
| access_worst_lat60 | 1. ISAEV (FoM 0.781613), 2. TSIOLKOVSKY (FoM 0.761617), 3. MARE_MOSCOVIENSE (FoM 0.756812) |
| access_weight_0 | 1. PAULI (FoM 0.877381), 2. MARE_MOSCOVIENSE (FoM 0.866069), 3. THOMSON_MARE_INGENII (FoM 0.843956) |

| site_id | base_rank | min_rank | max_rank |
| --- | --- | --- | --- |
| ISAEV | 1 | 1 | 6 |
| MARE_MOSCOVIENSE | 2 | 1 | 3 |
| TSIOLKOVSKY | 3 | 2 | 5 |
| THOMSON_MARE_INGENII | 4 | 3 | 5 |
| LEIBNITZ | 5 | 4 | 8 |
| PAULI | 6 | 1 | 9 |

## Sensitivity of option (b)

Only the saturation theta changes. The other anchors and the DEC-001 weights stay in place. 130, 140, and 150 deg are planning estimates.

This set has 4 scenarios, including the base. The rank range covers every scenario in the set (calculated).

ISAEV ranges from rank 1 to rank 3. Sites in the base top 6 that move: ISAEV 1 to 3; MARE_MOSCOVIENSE 2 to 7; TSIOLKOVSKY 3 to 9; THOMSON_MARE_INGENII 3 to 5; LEIBNITZ 4 to 6; PAULI 6 to 12.

| scenario | top 3 |
| --- | --- |
| base_theta_115 | 1. ISAEV (FoM 0.888408), 2. MARE_MOSCOVIENSE (FoM 0.884868), 3. TSIOLKOVSKY (FoM 0.881750) |
| saturation_theta_130 | 1. ISAEV (FoM 0.888408), 2. MARE_MOSCOVIENSE (FoM 0.884868), 3. THOMSON_MARE_INGENII (FoM 0.863803) |
| saturation_theta_140 | 1. ISAEV (FoM 0.888408), 2. MARE_MOSCOVIENSE (FoM 0.884868), 3. THOMSON_MARE_INGENII (FoM 0.863803) |
| saturation_theta_150 | 1. VAN_DE_GRAAFF (FoM 0.843455), 2. LACUS_LUXURIAE (FoM 0.830480), 3. ISAEV (FoM 0.822024) |

| site_id | base_rank | min_rank | max_rank |
| --- | --- | --- | --- |
| ISAEV | 1 | 1 | 3 |
| MARE_MOSCOVIENSE | 2 | 2 | 7 |
| TSIOLKOVSKY | 3 | 3 | 9 |
| THOMSON_MARE_INGENII | 4 | 3 | 5 |
| LEIBNITZ | 5 | 4 | 6 |
| PAULI | 6 | 6 | 12 |

## Anchors and the literature behind the options

Default fixed anchors, worst to best, are planning estimates. Mean slope runs from 5 deg to 0. Roughness runs from 6 m to 0. One wavelength at 50 MHz is 6.0 m (calculated from 299792458 m/s). The RF proxy runs from 0 to 1, which is theta 113.2 deg (ITU-R RA.479-5, published) to 180 deg. The access score runs from 0 to 1, which is absolute latitude 90 deg to 0. Linear grading of the RF proxy is a planning choice.

Le Conte et al. 2023 (arXiv:2307.11616) section 7 describe Mare Ingenii's flat floor as under 5 deg, and section 6.1 uses 5 deg increments (published). Their 15 deg rover limit applies to local slopes on a 200 m scale, not to a footprint mean (published). FarView states no numeric slope limit. No published roughness threshold applies at the 1 km window. Le Conte's figure of under 20 m for low roughness is on a 200 m scale (published).

Sensitivity moves one anchor at a time unless a row says both. Slope worst-anchors of 2, 3, 8, and 15 deg keep the best anchor at 0. 8 deg is the LARAF screen in Chen et al. 2024 (arXiv:2403.16409) section 3.7: slope under 8 deg in patches larger than 10 km by 10 km (published). 15 deg is the Le Conte rover limit (published). 2 and 3 deg are planning estimates. Roughness worst-anchors of 3, 12, and 20 m keep the best anchor at 0. 20 m is Le Conte's 200 m-scale figure (published). 3 and 12 m are planning estimates. The tight pair is 2.5 deg and 3 m. The loose pair is 10 deg and 12 m. Both pairs are planning estimates. The access worst-anchor is the access score at absolute latitude 60 deg (FARSIDE section 4.3 (The Lunar Environment), published). Setting the access weight to 0 is a diagnostic. Saturation angles of 130, 140, and 150 deg are planning estimates with no literature basis.

Bassett et al. 2020 (arXiv:2003.03468) report RFI about 10 dB above the galaxy and a galaxy temperature of about 75,000 K at 17 MHz (published). A 15 mK RFI limit, driven by DAPPER, requires 77.0 dB, and they adopt -80 dB (published). The simulations are FDTD at 5-100 kHz and are extrapolated (published). Table 2 surface full widths at -80 dB are 135.7 deg at 100 kHz, 162.6 deg at 1 MHz, 172.1 deg at 10 MHz, and 175.4 deg at 100 MHz (published). Attenuation increases with frequency and with depth into the farside (published). The interpolation covers -90 to -50 dB, and only the -80 dB widths are tabulated (published). Topography is under 5 dB and libration is a few degrees (published). They conclude that a large portion of the farside is sufficiently shielded, and they warn that circumlunar satellites may add leakage (published).

Applying that formula at 5 MHz, with a galaxy temperature of 5,000 K times 10^2.5, gives 90.2 dB against the 15 mK limit (calculated here; this is not a Bassett result). No tabulated width at -90 dB is available. The same formula returns 77.0 dB at 17 MHz for a 75,000 K galaxy (calculated), which matches the published 77.0 dB figure.

FARSIDE (arXiv:1911.08649) requires a site within 65 deg of the anti-Earth point to suppress Earth RFI by -80 dB (published, science traceability matrix). That requirement is theta 115 deg. It equals FarView's requirement of at least 25 deg from the limb (published criteria; 90 + 25 = 180 - 65, calculated). Section 4.3 (The Lunar Environment) separately limits absolute latitude and longitude offset from the anti-Earth meridian to 60 deg (published). All 13 candidates pass both limits (calculated): the largest absolute latitude is 46.9 deg and the largest longitude offset from 180 deg is 51.2 deg. Elsewhere FARSIDE describes attenuation above 100 dB on the farside as a property of the farside, not as a requirement (published). FARSIDE spans 100 kHz to 40 MHz, so its criterion covers lower frequencies than the 5-50 MHz band used here.

Le Conte et al. place the start of the -80 dB zone at +/-108 deg longitude after geometry, diffraction, and libration (published). Their figure of merit has no RF term (published).

Ashe et al. 2026 (arXiv:2607.24527) model RFI from planned lunar satellites and predict increasing contamination as that population grows (published).

None of the reviewed sources states a requirement beyond -80 dB or quantifies a benefit of deeper shielding at 5-50 MHz. The nearest candidate in this set is 6.797 deg inside the 115 deg boundary (6.8 deg to one decimal, calculated). Bassett's published 1 MHz full width of 162.6 deg corresponds to theta 98.7 deg (calculated), so 115 deg is conservative at MHz frequencies.

## Recommendation

Use option (c). The reviewed sources treat shielding as a threshold. The 115 deg boundary is conservative for MHz frequencies, and the nearest candidate is inside it. Grading the RF proxy counts latitude again through the access score. On this set, option (b) gives the same order as option (c). Revisit the choice if a -90 dB requirement, or a stricter one, is adopted, or if cislunar emitters are modeled. Option (c) sets the locked 0.40 RF weight to zero before renormalization. That changes how the DEC-001 weight is applied and needs a decision. Until that decision is accepted, `sim.site_fom` keeps min-max scoring and the DEC-001 weights.

## Magnetic flags

Flags are qualitative and basin-scale. No field map was sampled at the footprints. For `basin_anomaly`, the offset from the footprint is unresolved. `not_identified` means the site is not named in the reviewed passages. It is not a measurement of zero field. Several southern sites lie in or near the South Pole-Aitken region.

- `on_anomaly_group`: THOMSON_MARE_INGENII.
- `near_anomalies`: VAN_DE_GRAAFF.
- `basin_anomaly`: MARE_MOSCOVIENSE, LEIBNITZ.
- `not_identified`: LACUS_LUXURIAE, KOHLSCHUTTER, ISAEV, TSIOLKOVSKY, UNNAMED_SMALL_CRATER, VON_KARMAN, SOUTHERN_APOLLO, PAULI, CROCCO.

Sources are in `data/magnetic_flags_v2.csv`. Hood, Torres, Oliveira, Wieczorek & Stewart 2021, JGR Planets 126, e2020JE006667, https://doi.org/10.1029/2020JE006667, section 3, describe the Imbrium-antipode group. Hood 2011, Icarus 211, 1109-1128, https://doi.org/10.1016/j.icarus.2010.08.012, and Hood, Oliveira, Andrews-Hanna, Wieczorek & Stewart 2021, JGR Planets 126, e2020JE006668, https://doi.org/10.1029/2020JE006668, are the Moscoviense and Leibnitz sources.

## Reproduction

```bash
python3 -m sim.rf_options
```
