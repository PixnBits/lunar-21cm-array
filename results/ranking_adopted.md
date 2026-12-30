# Adopted site ranking (DEC-003)

A site is kept when theta, the great-circle angle in degrees from the mean sub-Earth point, satisfies theta + 1e-6 deg >= 115 (calculated). Slope, roughness, and the access score use fixed anchors, worst to best: mean slope 5 deg to 0, roughness 6 m to 0, access score 0 to 1 (planning estimates). The RF weight is 0. The remaining weights are mean_slope_deg=0.4167, roughness_m=0.2500, starship_access_score=0.3333 (calculated; 0.25/0.60, 0.15/0.60, and 0.20/0.60).

lat_deg and lon_deg are taken from the input. theta_deg, mean_slope_deg, roughness_m, and fom are calculated. starship_access_score is a planning estimate. magnetic_flag is qualitative and is not scored.

The access estimate carries one third of the weight (calculated). Magnetic flags are qualitative and unscored, and not_identified does not establish a weak field.

Screened out: none.

| rank | site_id | fom | lat_deg | lon_deg | theta_deg | mean_slope_deg | roughness_m | starship_access_score | magnetic_flag |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | ISAEV | 0.814013 | -17.5 | 147.9 | 143.892673 | 0.6279 | 1.6527 | 0.8056 | not_identified |
| 2 | MARE_MOSCOVIENSE | 0.808113 | 27.7 | 151.6 | 141.154054 | 0.3528 | 1.4373 | 0.6922 | basin_anomaly |
| 3 | TSIOLKOVSKY | 0.802917 | -22.3 | 128.8 | 125.432253 | 0.4580 | 1.8316 | 0.7522 | not_identified |
| 4 | THOMSON_MARE_INGENII | 0.773004 | -33.2 | 167.4 | 144.747098 | 0.4344 | 1.6279 | 0.6311 | on_anomaly_group |
| 5 | LEIBNITZ | 0.755688 | -35.8 | 179.1 | 144.190201 | 0.4636 | 1.7539 | 0.6022 | basin_anomaly |
| 6 | PAULI | 0.754921 | -44.1 | 137.2 | 121.796961 | 0.3575 | 1.2469 | 0.5100 | not_identified |
| 7 | VAN_DE_GRAAFF | 0.739092 | -25.3 | 173.6 | 153.954838 | 0.8258 | 2.3614 | 0.7189 | near_anomalies |
| 8 | LACUS_LUXURIAE | 0.717467 | 19.1 | 175.3 | 160.351202 | 0.9152 | 3.2528 | 0.7878 | not_identified |
| 9 | KOHLSCHUTTER | 0.677929 | 13.8 | 153.8 | 150.616876 | 1.4426 | 3.6181 | 0.8467 | not_identified |
| 10 | VON_KARMAN | 0.667833 | -45.9 | 177.53 | 134.048437 | 0.6754 | 2.5412 | 0.4900 | not_identified |
| 11 | SOUTHERN_APOLLO | 0.566771 | -41.7 | 204 | 133.007017 | 1.1640 | 4.3631 | 0.5367 | not_identified |
| 12 | CROCCO | 0.522767 | -46.9 | 150.3 | 126.406709 | 1.4603 | 4.3642 | 0.4789 | not_identified |
| 13 | UNNAMED_SMALL_CRATER | 0.246300 | 23.5 | 181.1 | 156.475728 | 8.3103 | 9.7795 | 0.7389 | not_identified |
