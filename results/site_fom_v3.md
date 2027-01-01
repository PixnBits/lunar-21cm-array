# Site ranking v3 (DEC-012)

DEC-012 is Accepted, Variant A (terrain-only access), by N Oliver on 2026-12-31. Variant A is the ranking of record and supersedes the DEC-003 ranking. Variant B is a sensitivity case. The centred disk and the 5 km diagnostic stay comparison columns. The access term measures whether the ~60 m pixels (one pixel 59.2253 m at the equator, calculated) inside the disk are tilted and planar. It does not certify a boulder-free landing. Higher-resolution local DEMs (LROC NAC stereo or equivalent) are the natural next product for the top-ranked sites Pauli, Mare Moscoviense, and Isaev. A site is kept when theta + 1e-6 deg >= 115 (calculated). Slope and roughness are the 7 km SLDEM2015 values in `data/candidate_sites_v1.csv` (calculated). Both variants use the same 1 km best patch. The patch is chosen by the terrain access score because the latitude proxy does not change across the lattice. The 1 km radius is the DEC-005 maximum baseline (calculated). The disk radius is 500 m (assumption) and the lattice spacing is 250 m (assumption). `centred_fom` is the 500 m disk on the published coordinate. `old_fom` is the latitude proxy with nothing else changed. The 5 km search is a diagnostic column and is not a rank. Weights are mean_slope_deg=0.4167, roughness_m=0.2500, access=0.3333, magnetic=0.0000 (calculated). The magnetic sample is reported and has weight 0. Screened out: none.

FoM values are calculated. `variant_a_delta_rank` is variant A rank minus the latitude-proxy rank. `variant_b_delta_rank` is variant B rank minus that same rank. Variant B access = 0.5 * latitude proxy + 0.5 * terrain access of the shared patch (the 0.5 split is an assumption). `b_nt` is the bilinear total intensity at 30 km (calculated from the JAXA grid). `magnetic_score` is clamp((24.42 - b_nt) / 24.42, 0, 1) (calculated) and is not in either FoM.

Top 5, variant A (calculated): PAULI 0.903041, MARE_MOSCOVIENSE 0.838591, ISAEV 0.825024, THOMSON_MARE_INGENII 0.819425, LEIBNITZ 0.818818. Top 5, variant B (calculated): PAULI 0.828981, MARE_MOSCOVIENSE 0.823352, ISAEV 0.819518, TSIOLKOVSKY 0.807711, THOMSON_MARE_INGENII 0.796215.

Shared 1 km terrain access is 0.729931 to 0.954359, range 0.224428, population standard deviation 0.053103 (N=13, calculated). Variant B access input is 0.633098 to 0.822117, range 0.189019, population standard deviation 0.059918 (N=13, calculated). Centred terrain access is 0.590355 to 0.923096, range 0.332741, population standard deviation 0.075074 (N=13, calculated). 5 km diagnostic terrain access is 0.729653 to 0.971945, range 0.242292, population standard deviation 0.070859 (N=13, calculated).

## Variant A

Terrain-only access on the shared 1 km patch. Sorted by variant A rank.

| rank | site_id | fom | old_rank | old_fom | centred_rank | centred_fom | foot_offset_m | foot_bearing_deg | diag5_offset_m | diag5_bearing_deg |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | PAULI | 0.903041 | 6 | 0.754921 | 1 | 0.892620 | 790.57 | 341.57 | 4949.75 | 135.00 |
| 2 | MARE_MOSCOVIENSE | 0.838591 | 2 | 0.808113 | 2 | 0.827125 | 901.39 | 326.31 | 3500.00 | 180.00 |
| 3 | ISAEV | 0.825024 | 1 | 0.814013 | 4 | 0.806284 | 901.39 | 326.31 | 707.11 | 315.00 |
| 4 | THOMSON_MARE_INGENII | 0.819425 | 4 | 0.773004 | 3 | 0.806967 | 500.00 | 270.00 | 3605.55 | 326.31 |
| 5 | LEIBNITZ | 0.818818 | 5 | 0.755688 | 6 | 0.787218 | 707.11 | 135.00 | 707.11 | 135.00 |
| 6 | TSIOLKOVSKY | 0.812506 | 3 | 0.802917 | 5 | 0.798889 | 750.00 | 0.00 | 2061.55 | 284.04 |
| 7 | VON_KARMAN | 0.763232 | 10 | 0.667833 | 8 | 0.739374 | 1000.00 | 90.00 | 4123.11 | 165.96 |
| 8 | VAN_DE_GRAAFF | 0.759643 | 7 | 0.739092 | 7 | 0.747928 | 250.00 | 270.00 | 3905.12 | 219.81 |
| 9 | LACUS_LUXURIAE | 0.709637 | 8 | 0.717467 | 9 | 0.651652 | 500.00 | 90.00 | 5000.00 | 36.87 |
| 10 | KOHLSCHUTTER | 0.659697 | 9 | 0.677929 | 10 | 0.640560 | 707.11 | 135.00 | 2500.00 | 143.13 |
| 11 | CROCCO | 0.642449 | 12 | 0.522767 | 12 | 0.597921 | 790.57 | 18.43 | 5000.00 | 216.87 |
| 12 | SOUTHERN_APOLLO | 0.631181 | 11 | 0.566771 | 11 | 0.613745 | 901.39 | 303.69 | 2121.32 | 225.00 |
| 13 | UNNAMED_SMALL_CRATER | 0.255028 | 13 | 0.246300 | 13 | 0.213123 | 901.39 | 56.31 | 1118.03 | 63.43 |

## Variant B

Half the latitude proxy and half the same patch's terrain access. Sorted by variant B rank. Offsets match variant A because the patch is shared.

| rank | site_id | fom | old_rank | old_fom | centred_rank | centred_fom | foot_offset_m | foot_bearing_deg | diag5_offset_m | diag5_bearing_deg |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | PAULI | 0.828981 | 6 | 0.754921 | 1 | 0.892620 | 790.57 | 341.57 | 4949.75 | 135.00 |
| 2 | MARE_MOSCOVIENSE | 0.823352 | 2 | 0.808113 | 2 | 0.827125 | 901.39 | 326.31 | 3500.00 | 180.00 |
| 3 | ISAEV | 0.819518 | 1 | 0.814013 | 4 | 0.806284 | 901.39 | 326.31 | 707.11 | 315.00 |
| 4 | TSIOLKOVSKY | 0.807711 | 3 | 0.802917 | 5 | 0.798889 | 750.00 | 0.00 | 2061.55 | 284.04 |
| 5 | THOMSON_MARE_INGENII | 0.796215 | 4 | 0.773004 | 3 | 0.806967 | 500.00 | 270.00 | 3605.55 | 326.31 |
| 6 | LEIBNITZ | 0.787253 | 5 | 0.755688 | 6 | 0.787218 | 707.11 | 135.00 | 707.11 | 135.00 |
| 7 | VAN_DE_GRAAFF | 0.749367 | 7 | 0.739092 | 7 | 0.747928 | 250.00 | 270.00 | 3905.12 | 219.81 |
| 8 | VON_KARMAN | 0.715533 | 10 | 0.667833 | 8 | 0.739374 | 1000.00 | 90.00 | 4123.11 | 165.96 |
| 9 | LACUS_LUXURIAE | 0.713552 | 8 | 0.717467 | 9 | 0.651652 | 500.00 | 90.00 | 5000.00 | 36.87 |
| 10 | KOHLSCHUTTER | 0.668813 | 9 | 0.677929 | 10 | 0.640560 | 707.11 | 135.00 | 2500.00 | 143.13 |
| 11 | SOUTHERN_APOLLO | 0.598976 | 11 | 0.566771 | 11 | 0.613745 | 901.39 | 303.69 | 2121.32 | 225.00 |
| 12 | CROCCO | 0.582608 | 12 | 0.522767 | 12 | 0.597921 | 790.57 | 18.43 | 5000.00 | 216.87 |
| 13 | UNNAMED_SMALL_CRATER | 0.250664 | 13 | 0.246300 | 13 | 0.213123 | 901.39 | 56.31 | 1118.03 | 63.43 |

The column dump below is sorted by `site_id`.

| site_id | variant_a_rank | variant_a_fom | variant_a_delta_rank | variant_b_rank | variant_b_fom | variant_b_delta_rank | old_rank | old_fom | centred_rank | centred_fom | lat_deg | lon_deg | theta_deg | mean_slope_deg | roughness_m | starship_access_score | terrain_access_score | variant_b_access_score | centred_access_score | diag5_access_score | foot_offset_m | foot_bearing_deg | foot_east_m | foot_north_m | diag5_offset_m | diag5_bearing_deg | diag5_east_m | diag5_north_m | centred_frac_le_5 | centred_frac_le_10 | centred_frac_le_15 | foot_frac_le_5 | foot_frac_le_10 | foot_frac_le_15 | diag5_frac_le_5 | diag5_frac_le_10 | diag5_frac_le_15 | magnetic_flag | b_nt | magnetic_score |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CROCCO | 11 | 0.642449 | -1 | 12 | 0.582608 | 0 | 12 | 0.522767 | 12 | 0.597921 | -46.9 | 150.3 | 126.406709 | 1.4603 | 4.3642 | 0.4789 | 0.837948 | 0.658424 | 0.704364 | 0.940422 | 790.57 | 18.43 | 250.00 | 750.00 | 5000.00 | 216.87 | -3000.00 | -4000.00 | 0.921687 | 0.993976 | 1.000000 | 0.993865 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | not_identified | 3.9290 | 0.839107 |
| ISAEV | 3 | 0.825024 | 2 | 3 | 0.819518 | 2 | 1 | 0.814013 | 4 | 0.806284 | -17.5 | 147.9 | 143.892673 | 0.6279 | 1.6527 | 0.8056 | 0.838634 | 0.822117 | 0.782415 | 0.828306 | 901.39 | 326.31 | -500.00 | 750.00 | 707.11 | 315.00 | -500.00 | 500.00 | 0.995726 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | not_identified | 1.0170 | 0.958354 |
| KOHLSCHUTTER | 10 | 0.659697 | 1 | 10 | 0.668813 | 1 | 9 | 0.677929 | 10 | 0.640560 | 13.8 | 153.8 | 150.616876 | 1.4426 | 3.6181 | 0.8467 | 0.792003 | 0.819352 | 0.734592 | 0.792497 | 707.11 | 135.00 | 500.00 | -500.00 | 2500.00 | 143.13 | 1500.00 | -2000.00 | 0.982684 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 0.991342 | 1.000000 | 1.000000 | not_identified | 1.5216 | 0.937690 |
| LACUS_LUXURIAE | 9 | 0.709637 | 1 | 9 | 0.713552 | 1 | 8 | 0.717467 | 9 | 0.651652 | 19.1 | 175.3 | 160.351202 | 0.9152 | 3.2528 | 0.7878 | 0.764311 | 0.776056 | 0.590355 | 0.778922 | 500.00 | 90.00 | 500.00 | 0.00 | 5000.00 | 36.87 | 3000.00 | 4000.00 | 0.881356 | 0.953390 | 0.991525 | 0.987069 | 1.000000 | 1.000000 | 0.979079 | 1.000000 | 1.000000 | not_identified | 0.9896 | 0.959476 |
| LEIBNITZ | 5 | 0.818818 | 0 | 6 | 0.787253 | 1 | 5 | 0.755688 | 6 | 0.787218 | -35.8 | 179.1 | 144.190201 | 0.4636 | 1.7539 | 0.6022 | 0.791592 | 0.696896 | 0.696790 | 0.791592 | 707.11 | 135.00 | 500.00 | -500.00 | 707.11 | 135.00 | 500.00 | -500.00 | 0.942029 | 1.000000 | 1.000000 | 0.996310 | 1.000000 | 1.000000 | 0.996310 | 1.000000 | 1.000000 | basin_anomaly | 2.6280 | 0.892383 |
| MARE_MOSCOVIENSE | 2 | 0.838591 | 0 | 2 | 0.823352 | 0 | 2 | 0.808113 | 2 | 0.827125 | 27.7 | 151.6 | 141.154054 | 0.3528 | 1.4373 | 0.6922 | 0.783635 | 0.737918 | 0.749236 | 0.793841 | 901.39 | 326.31 | -500.00 | 750.00 | 3500.00 | 180.00 | 0.00 | -3500.00 | 0.980315 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | basin_anomaly | 0.9924 | 0.959361 |
| PAULI | 1 | 0.903041 | -5 | 1 | 0.828981 | -5 | 6 | 0.754921 | 1 | 0.892620 | -44.1 | 137.2 | 121.796961 | 0.3575 | 1.2469 | 0.5100 | 0.954359 | 0.732179 | 0.923096 | 0.971945 | 790.57 | 341.57 | -250.00 | 750.00 | 4949.75 | 135.00 | 3500.00 | -3500.00 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | not_identified | 1.5419 | 0.936859 |
| SOUTHERN_APOLLO | 12 | 0.631181 | 1 | 11 | 0.598976 | 0 | 11 | 0.566771 | 11 | 0.613745 | -41.7 | 204 | 133.007017 | 1.1640 | 4.3631 | 0.5367 | 0.729931 | 0.633315 | 0.677623 | 0.791095 | 901.39 | 303.69 | -750.00 | 500.00 | 2121.32 | 225.00 | -1500.00 | -1500.00 | 0.923841 | 0.996689 | 1.000000 | 0.989796 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | not_identified | 0.6710 | 0.972523 |
| THOMSON_MARE_INGENII | 4 | 0.819425 | 0 | 5 | 0.796215 | 1 | 4 | 0.773004 | 3 | 0.806967 | -33.2 | 167.4 | 144.747098 | 0.4344 | 1.6279 | 0.6311 | 0.770363 | 0.700732 | 0.732989 | 0.810979 | 500.00 | 270.00 | -500.00 | 0.00 | 3605.55 | 326.31 | -2000.00 | 3000.00 | 0.988889 | 1.000000 | 1.000000 | 0.992620 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | on_anomaly_group | 4.3182 | 0.823170 |
| TSIOLKOVSKY | 6 | 0.812506 | 3 | 4 | 0.807711 | 1 | 3 | 0.802917 | 5 | 0.798889 | -22.3 | 128.8 | 125.432253 | 0.4580 | 1.8316 | 0.7522 | 0.780968 | 0.766584 | 0.740118 | 0.783889 | 750.00 | 0.00 | 0.00 | 750.00 | 2061.55 | 284.04 | -2000.00 | 500.00 | 0.995902 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 0.983607 | 1.000000 | 1.000000 | not_identified | 0.8895 | 0.963575 |
| UNNAMED_SMALL_CRATER | 13 | 0.255028 | 0 | 13 | 0.250664 | 0 | 13 | 0.246300 | 13 | 0.213123 | 23.5 | 181.1 | 156.475728 | 8.3103 | 9.7795 | 0.7389 | 0.765085 | 0.751993 | 0.639368 | 0.729653 | 901.39 | 56.31 | 750.00 | 500.00 | 1118.03 | 63.43 | 1000.00 | 500.00 | 0.962810 | 1.000000 | 1.000000 | 0.995902 | 1.000000 | 1.000000 | 0.979920 | 1.000000 | 1.000000 | not_identified | 0.4400 | 0.981982 |
| VAN_DE_GRAAFF | 8 | 0.759643 | 1 | 7 | 0.749367 | 0 | 7 | 0.739092 | 7 | 0.747928 | -25.3 | 173.6 | 153.954838 | 0.8258 | 2.3614 | 0.7189 | 0.780555 | 0.749727 | 0.745410 | 0.806328 | 250.00 | 270.00 | -250.00 | 0.00 | 3905.12 | 219.81 | -2500.00 | -3000.00 | 0.991870 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 0.995984 | 1.000000 | 1.000000 | near_anomalies | 10.7403 | 0.560184 |
| VON_KARMAN | 7 | 0.763232 | -3 | 8 | 0.715533 | -2 | 10 | 0.667833 | 8 | 0.739374 | -45.9 | 177.53 | 134.048437 | 0.6754 | 2.5412 | 0.4900 | 0.776196 | 0.633098 | 0.704622 | 0.937621 | 1000.00 | 90.00 | 1000.00 | 0.00 | 4123.11 | 165.96 | 1000.00 | -4000.00 | 0.962848 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | not_identified | 1.0596 | 0.956609 |

Spearman correlation of variant A with the latitude proxy is 0.857143 (calculated). Spearman correlation of variant B with the latitude proxy is 0.895604 (calculated). Spearman correlation of variant A with variant B is 0.972527 (calculated). Spearman correlation of variant A with the centred ranking is 0.978022 (calculated). Spearman correlation of variant B with the centred ranking is 0.983516 (calculated). Pearson correlation of the shared 1 km terrain access with the latitude proxy is -0.266923 (calculated). Pearson correlation of that access score with the 7 km mean slope is -0.211246 (calculated).
