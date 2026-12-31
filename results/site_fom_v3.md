# Proposed site ranking (v3, DEC-012)

This ranking is proposed. DEC-003 remains the accepted ranking. A site is kept when theta + 1e-6 deg >= 115 (calculated). Slope and roughness are the 7 km SLDEM2015 values in `data/candidate_sites_v1.csv` (calculated). The access score is the 100 m terrain score (assumption for the radius; planning estimates for the 15 deg and 20 m limits). Latitude is not in that score. Weights are mean_slope_deg=0.4167, roughness_m=0.2500, terrain_access=0.3333, magnetic=0.0000 (calculated). The magnetic sample is reported and has weight 0 in this table. Screened out: none.

`new_fom` and `old_fom` are calculated. `old_fom` uses the latitude proxy and the same weights. `delta_rank` is new rank minus old rank (calculated). `b_nt` is the bilinear total intensity at 30 km (calculated from the JAXA grid). `magnetic_score` is clamp((24.42 - b_nt) / 24.42, 0, 1) (calculated) and is not in `new_fom`.

| new_rank | site_id | new_fom | old_rank | old_fom | delta_rank | lat_deg | lon_deg | theta_deg | mean_slope_deg | roughness_m | starship_access_score | ellipse_pixel_count | ellipse_mean_slope_deg | ellipse_frac_le_limit | ellipse_roughness_m | terrain_access_score | magnetic_flag | b_nt | magnetic_score |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | PAULI | 0.914890 | 6 | 0.754921 | -5 | -44.1 | 137.2 | 121.796961 | 0.3575 | 1.2469 | 0.5100 | 13 | 0.335973 | 1.000000 | 0.157545 | 0.989908 | not_identified | 1.5419 | 0.936859 |
| 2 | MARE_MOSCOVIENSE | 0.888167 | 2 | 0.808113 | 0 | 27.7 | 151.6 | 141.154054 | 0.3528 | 1.4373 | 0.6922 | 10 | 2.018245 | 1.000000 | 1.367238 | 0.932363 | basin_anomaly | 0.9924 | 0.959361 |
| 3 | THOMSON_MARE_INGENII | 0.880173 | 4 | 0.773004 | -1 | -33.2 | 167.4 | 144.747098 | 0.4344 | 1.6279 | 0.6311 | 11 | 1.544835 | 1.000000 | 0.783928 | 0.952605 | on_anomaly_group | 4.3182 | 0.823170 |
| 4 | TSIOLKOVSKY | 0.871651 | 3 | 0.802917 | 1 | -22.3 | 128.8 | 125.432253 | 0.4580 | 1.8316 | 0.7522 | 9 | 1.473616 | 1.000000 | 0.530937 | 0.958404 | not_identified | 0.8895 | 0.963575 |
| 5 | ISAEV | 0.855870 | 1 | 0.814013 | 4 | -17.5 | 147.9 | 143.892673 | 0.6279 | 1.6527 | 0.8056 | 10 | 1.963419 | 1.000000 | 1.511724 | 0.931173 | not_identified | 1.0170 | 0.958354 |
| 6 | LEIBNITZ | 0.848041 | 5 | 0.755688 | 1 | -35.8 | 179.1 | 144.190201 | 0.4636 | 1.7539 | 0.6022 | 11 | 3.340342 | 1.000000 | 2.790600 | 0.879260 | basin_anomaly | 2.6280 | 0.892383 |
| 7 | VON_KARMAN | 0.822474 | 10 | 0.667833 | -3 | -45.9 | 177.53 | 134.048437 | 0.6754 | 2.5412 | 0.4900 | 13 | 1.498101 | 1.000000 | 0.767160 | 0.953923 | not_identified | 1.0596 | 0.956609 |
| 8 | VAN_DE_GRAAFF | 0.811517 | 7 | 0.739092 | 1 | -25.3 | 173.6 | 153.954838 | 0.8258 | 2.3614 | 0.7189 | 10 | 1.738755 | 1.000000 | 1.511104 | 0.936176 | near_anomalies | 10.7403 | 0.560184 |
| 9 | LACUS_LUXURIAE | 0.767478 | 8 | 0.717467 | 1 | 19.1 | 175.3 | 160.351202 | 0.9152 | 3.2528 | 0.7878 | 9 | 2.071023 | 1.000000 | 0.968603 | 0.937834 | not_identified | 0.9896 | 0.959476 |
| 10 | KOHLSCHUTTER | 0.701922 | 9 | 0.677929 | 1 | 13.8 | 153.8 | 150.616876 | 1.4426 | 3.6181 | 0.8467 | 9 | 2.438886 | 1.000000 | 1.627496 | 0.918678 | not_identified | 1.5216 | 0.937690 |
| 11 | SOUTHERN_APOLLO | 0.690741 | 11 | 0.566771 | 0 | -41.7 | 204 | 133.007017 | 1.1640 | 4.3631 | 0.5367 | 12 | 2.865432 | 1.000000 | 1.662805 | 0.908610 | not_identified | 0.6710 | 0.972523 |
| 12 | CROCCO | 0.681994 | 12 | 0.522767 | 0 | -46.9 | 150.3 | 126.406709 | 1.4603 | 4.3642 | 0.4789 | 13 | 1.856801 | 1.000000 | 0.129309 | 0.956583 | not_identified | 3.9290 | 0.839107 |
| 13 | UNNAMED_SMALL_CRATER | 0.310350 | 13 | 0.246300 | 0 | 23.5 | 181.1 | 156.475728 | 8.3103 | 9.7795 | 0.7389 | 12 | 2.270752 | 1.000000 | 1.109397 | 0.931049 | not_identified | 0.4400 | 0.981982 |

Spearman correlation of this ranking with the latitude-proxy ranking is 0.846154 (calculated). Pearson correlation of the terrain access score with the latitude proxy is -0.262361 (calculated). Pearson correlation of the terrain access score with the 7 km mean slope is -0.105770 (calculated).
