# Weight and footprint sensitivity (v1)

Each scenario is ranked with `sim.site_fom` (calculated). Default weights are the DEC-001 planning estimates. A stated +0.10 or −0.10 is applied to that default before the four weights are renormalized to sum 1 (calculated). `equal_weights` sets each weight to 0.25 before renormalization (calculated). A weight set to 0 leaves the other defaults in place before renormalization (calculated). `inverted_access` replaces `starship_access_score` with 1 minus the score (calculated) and is a planning-estimate stress test, not a SpaceX specification. `first_tier_only` ranks the First Tier sites. `footprint_radius_5km` and `footprint_radius_10km` replace slope and roughness with the calculated metrics at the 5 km and 10 km planning-estimate radii in `data/footprint_check_v1.csv`. `exclude_terrain_outlier` drops UNNAMED_SMALL_CRATER and reranks the remaining sites at the default weights (calculated). It is a post hoc diagnostic: that site's mean slope (8.31 deg, calculated) is far above the other 12 (at most 1.46 deg, calculated), so min-max normalization compresses terrain differences among them. The cause of the high slope has not been investigated.

FoM values are min-max normalized inside each scenario (calculated) and are not comparable across scenarios. Spearman rank correlation is the Pearson correlation of rank positions over the sites present in both the scenario and the baseline (calculated). The rank range for a site uses every scenario that includes that site (calculated). `first_tier_only` ranks eight sites, and `exclude_terrain_outlier` ranks twelve, so those ranks are on a shorter list than the 13-site scenarios.

## Scenarios

### baseline

Normalized weights (calculated): rf_quiet_proxy=0.400000, mean_slope_deg=0.250000, roughness_m=0.150000, starship_access_score=0.200000.

Top 3: 1. LACUS_LUXURIAE (FoM 0.915040), 2. VAN_DE_GRAAFF (FoM 0.829664), 3. KOHLSCHUTTER (FoM 0.823038).

Spearman rank correlation with baseline: 1.000000 (calculated; 13 common sites).

### rf_quiet_proxy_plus_0.10

Normalized weights (calculated): rf_quiet_proxy=0.454545, mean_slope_deg=0.227273, roughness_m=0.136364, starship_access_score=0.181818.

Top 3: 1. LACUS_LUXURIAE (FoM 0.922764), 2. VAN_DE_GRAAFF (FoM 0.830060), 3. KOHLSCHUTTER (FoM 0.816162).

Spearman rank correlation with baseline: 0.989011 (calculated; 13 common sites).

### rf_quiet_proxy_minus_0.10

Normalized weights (calculated): rf_quiet_proxy=0.333333, mean_slope_deg=0.277778, roughness_m=0.166667, starship_access_score=0.222222.

Top 3: 1. LACUS_LUXURIAE (FoM 0.905600), 2. KOHLSCHUTTER (FoM 0.831442), 3. VAN_DE_GRAAFF (FoM 0.829179).

Spearman rank correlation with baseline: 0.961538 (calculated; 13 common sites).

### mean_slope_deg_plus_0.10

Normalized weights (calculated): rf_quiet_proxy=0.363636, mean_slope_deg=0.318182, roughness_m=0.136364, starship_access_score=0.181818.

Top 3: 1. LACUS_LUXURIAE (FoM 0.916338), 2. VAN_DE_GRAAFF (FoM 0.839745), 3. KOHLSCHUTTER (FoM 0.826675).

Spearman rank correlation with baseline: 0.967033 (calculated; 13 common sites).

### mean_slope_deg_minus_0.10

Normalized weights (calculated): rf_quiet_proxy=0.444444, mean_slope_deg=0.166667, roughness_m=0.166667, starship_access_score=0.222222.

Top 3: 1. LACUS_LUXURIAE (FoM 0.913453), 2. KOHLSCHUTTER (FoM 0.818592), 3. VAN_DE_GRAAFF (FoM 0.817342).

Spearman rank correlation with baseline: 0.989011 (calculated; 13 common sites).

### roughness_m_plus_0.10

Normalized weights (calculated): rf_quiet_proxy=0.363636, mean_slope_deg=0.227273, roughness_m=0.227273, starship_access_score=0.181818.

Top 3: 1. LACUS_LUXURIAE (FoM 0.901392), 2. VAN_DE_GRAAFF (FoM 0.833274), 3. KOHLSCHUTTER (FoM 0.813861).

Spearman rank correlation with baseline: 0.967033 (calculated; 13 common sites).

### roughness_m_minus_0.10

Normalized weights (calculated): rf_quiet_proxy=0.444444, mean_slope_deg=0.277778, roughness_m=0.055556, starship_access_score=0.222222.

Top 3: 1. LACUS_LUXURIAE (FoM 0.931721), 2. KOHLSCHUTTER (FoM 0.834253), 3. VAN_DE_GRAAFF (FoM 0.825250).

Spearman rank correlation with baseline: 0.983516 (calculated; 13 common sites).

### starship_access_score_plus_0.10

Normalized weights (calculated): rf_quiet_proxy=0.363636, mean_slope_deg=0.227273, roughness_m=0.136364, starship_access_score=0.272727.

Top 3: 1. LACUS_LUXURIAE (FoM 0.908205), 2. KOHLSCHUTTER (FoM 0.839125), 3. VAN_DE_GRAAFF (FoM 0.813560).

Spearman rank correlation with baseline: 0.994505 (calculated; 13 common sites).

### starship_access_score_minus_0.10

Normalized weights (calculated): rf_quiet_proxy=0.444444, mean_slope_deg=0.277778, roughness_m=0.166667, starship_access_score=0.111111.

Top 3: 1. LACUS_LUXURIAE (FoM 0.923393), 2. VAN_DE_GRAAFF (FoM 0.849345), 3. KOHLSCHUTTER (FoM 0.803375).

Spearman rank correlation with baseline: 0.978022 (calculated; 13 common sites).

### equal_weights

Normalized weights (calculated): rf_quiet_proxy=0.250000, mean_slope_deg=0.250000, roughness_m=0.250000, starship_access_score=0.250000.

Top 3: 1. LACUS_LUXURIAE (FoM 0.883524), 2. ISAEV (FoM 0.844809), 3. KOHLSCHUTTER (FoM 0.833137).

Spearman rank correlation with baseline: 0.917582 (calculated; 13 common sites).

### rf_quiet_proxy_zero

Normalized weights (calculated): rf_quiet_proxy=0.000000, mean_slope_deg=0.416667, roughness_m=0.250000, starship_access_score=0.333333.

Top 3: 1. ISAEV (FoM 0.936457), 2. TSIOLKOVSKY (FoM 0.891716), 3. KOHLSCHUTTER (FoM 0.873462).

Spearman rank correlation with baseline: 0.730769 (calculated; 13 common sites).

### mean_slope_deg_zero

Normalized weights (calculated): rf_quiet_proxy=0.533333, mean_slope_deg=0.000000, roughness_m=0.200000, starship_access_score=0.266667.

Top 3: 1. LACUS_LUXURIAE (FoM 0.910278), 2. KOHLSCHUTTER (FoM 0.809701), 3. VAN_DE_GRAAFF (FoM 0.792698).

Spearman rank correlation with baseline: 0.934066 (calculated; 13 common sites).

### roughness_m_zero

Normalized weights (calculated): rf_quiet_proxy=0.470588, mean_slope_deg=0.294118, roughness_m=0.000000, starship_access_score=0.235294.

Top 3: 1. LACUS_LUXURIAE (FoM 0.941533), 2. KOHLSCHUTTER (FoM 0.840850), 3. VAN_DE_GRAAFF (FoM 0.822654).

Spearman rank correlation with baseline: 0.983516 (calculated; 13 common sites).

### starship_access_score_zero

Normalized weights (calculated): rf_quiet_proxy=0.500000, mean_slope_deg=0.312500, roughness_m=0.187500, starship_access_score=0.000000.

Top 3: 1. LACUS_LUXURIAE (FoM 0.933835), 2. VAN_DE_GRAAFF (FoM 0.873947), 3. THOMSON_MARE_INGENII (FoM 0.786067).

Spearman rank correlation with baseline: 0.879121 (calculated; 13 common sites).

### inverted_access

Normalized weights (calculated): rf_quiet_proxy=0.400000, mean_slope_deg=0.250000, roughness_m=0.150000, starship_access_score=0.200000.

Top 3: 1. LACUS_LUXURIAE (FoM 0.779096), 2. VAN_DE_GRAAFF (FoM 0.768652), 3. LEIBNITZ (FoM 0.752853).

Spearman rank correlation with baseline: 0.659341 (calculated; 13 common sites).

### first_tier_only

Normalized weights (calculated): rf_quiet_proxy=0.400000, mean_slope_deg=0.250000, roughness_m=0.150000, starship_access_score=0.200000.

Top 3: 1. LACUS_LUXURIAE (FoM 0.915177), 2. VAN_DE_GRAAFF (FoM 0.829803), 3. KOHLSCHUTTER (FoM 0.823165).

Spearman rank correlation with baseline: 1.000000 (calculated; 8 common sites).

### footprint_radius_5km

Normalized weights (calculated): rf_quiet_proxy=0.400000, mean_slope_deg=0.250000, roughness_m=0.150000, starship_access_score=0.200000.

Top 3: 1. LACUS_LUXURIAE (FoM 0.936849), 2. KOHLSCHUTTER (FoM 0.850207), 3. VAN_DE_GRAAFF (FoM 0.848513).

Spearman rank correlation with baseline: 0.983516 (calculated; 13 common sites).

### footprint_radius_10km

Normalized weights (calculated): rf_quiet_proxy=0.400000, mean_slope_deg=0.250000, roughness_m=0.150000, starship_access_score=0.200000.

Top 3: 1. LACUS_LUXURIAE (FoM 0.891682), 2. VAN_DE_GRAAFF (FoM 0.809666), 3. ISAEV (FoM 0.778606).

Spearman rank correlation with baseline: 0.994505 (calculated; 13 common sites).

### exclude_terrain_outlier

Normalized weights (calculated): rf_quiet_proxy=0.400000, mean_slope_deg=0.250000, roughness_m=0.150000, starship_access_score=0.200000.

Top 3: 1. LACUS_LUXURIAE (FoM 0.744498), 2. ISAEV (FoM 0.725270), 3. MARE_MOSCOVIENSE (FoM 0.707657).

Spearman rank correlation with baseline: 0.874126 (calculated; 12 common sites).

## Rank range by site

| site_id | baseline_rank | min_rank | median_rank | max_rank | n_scenarios |
| --- | --- | --- | --- | --- | --- |
| LACUS_LUXURIAE | 1 | 1 | 1 | 4 | 19 |
| VAN_DE_GRAAFF | 2 | 2 | 3 | 6 | 19 |
| KOHLSCHUTTER | 3 | 2 | 3 | 8 | 19 |
| ISAEV | 4 | 1 | 4 | 7 | 19 |
| MARE_MOSCOVIENSE | 5 | 3 | 5 | 7 | 18 |
| THOMSON_MARE_INGENII | 6 | 3 | 6 | 7 | 18 |
| LEIBNITZ | 7 | 3 | 7 | 8 | 18 |
| TSIOLKOVSKY | 8 | 2 | 8 | 12 | 18 |
| UNNAMED_SMALL_CRATER | 9 | 5 | 9.5 | 13 | 18 |
| VON_KARMAN | 10 | 5 | 10 | 10 | 19 |
| SOUTHERN_APOLLO | 11 | 9 | 11 | 11 | 18 |
| PAULI | 12 | 7 | 12 | 12 | 19 |
| CROCCO | 13 | 8 | 13 | 13 | 19 |
