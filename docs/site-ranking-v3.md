# Site ranking v3

DEC-012 is Accepted, Variant A (terrain-only access), by N Oliver on 2026-12-31. Variant A is the ranking of record and supersedes the DEC-003 ranking in `results/ranking_adopted.md`. Variant B is a sensitivity case. The centred disk and the 5 km diagnostic stay published comparison columns, not ranking variants. The access term measures whether the ~60 m pixels (one pixel 59.2253 m at the equator, calculated) inside the disk are tilted and planar. It does not certify a boulder-free landing. Higher-resolution local DEMs (LROC NAC stereo or equivalent) are the natural next product for the top-ranked sites Pauli, Mare Moscoviense, and Isaev. The model is `sim/site_fom_v3.py`. Tables are `results/site_fom_v3.md`, `results/site_fom_v3.csv`, and `results/site_fom_v3_sensitivity.csv`.

## Slope and roughness

The slope and roughness that enter the FoM are the 7 km values already stored in `data/candidate_sites_v1.csv`. They were calculated from SLDEM2015 global 128 px/deg windows (PDS product SLDEM2015_128_60S_60N_000_360_FLOAT, dataset LRO-L-LOLA-4-GDR-V1.0), not from placeholders. The product label, the per-site window SHA-256 values, and the Chang'e-4 check are in `data/extraction_manifest_v1.json`. Label URL: `https://pds-geosciences.wustl.edu/lro/lro-l-lola-3-rdr-v1/lrolol_1xxx/data/sldem2015/global/float_img/sldem2015_128_60s_60n_000_360_float.lbl`. This study does not recompute those two columns. Their Pearson correlation on the 13 kept sites is 0.947390 (calculated).

Those 7 km terms stay in the FoM beside the 500 m access term. Terrain therefore enters at two scales. That two-scale count is a disclosed property of this score.

## Access score

Variant A drops the latitude proxy and is the ranking of record. Variant B keeps half of that proxy and is a sensitivity case. The proxy remains computable and reproduces `results/ranking_adopted.csv`. No illumination or delta-v term is included.

The terrain score is calculated from SLDEM2015 tiles at 512 px/deg (dataset LRO-L-LOLA-4-GDR-V1.0, the same PDS release as the global product). Tiles are 30 deg in latitude by 45 deg in longitude. A site at latitude -30 is assigned to the southern tile, and a site at longitude 180 is assigned to the eastern tile. None of the 13 sites falls on those edges. The global mosaic is not downloaded. Each window covers a radius of 5500 m (calculated: the 5000 m diagnostic search plus the 500 m disk) and a one-pixel slope stencil. That cover is inside the existing 7 km array-site window. Byte ranges and SHA-256 values are in `data/extraction_manifest_v3.json`.

One pixel is 59.2253 m at the equator (calculated from a radius of 1737.4 km and 512 px/deg). The tile label MAP_SCALE used here is 0.0592252938 km/pix (published on the label). The slope baseline is two native pixels, 118.4506 m north-south (calculated). The east-west baseline is that length times cos(latitude) of the pixel. That baseline is shorter than the 500 m disk radius, so the slope is a gradient from neighbouring pixels. The scored disk has radius 500 m (assumption). It is not a published Starship ellipse. A public Starship lunar landing-slope specification was not found, and none is invented here. A 100 m disk is smaller than this slope baseline and is not used.

DEC-005 adopts P32: a 24-element 6 by 4 wired core at 17 m, plus 8 wireless halo elements on a 500 m ring (planning estimate). The maximum baseline is 1000 m (calculated). The scored search uses that 1000 m radius. Patch centers lie inside it. A 500 m disk centered on that boundary extends to 1500 m from the published coordinate (calculated). The lattice spacing is 250 m (assumption), a square grid in local east and north. There are 49 centers (calculated), including the origin. The centred disk, on the published coordinate, is kept for comparison and is always a candidate. A 5000 m search on a 500 m lattice (317 centers, calculated) is reported as a diagnostic. Both the 5 km radius and that 500 m spacing are assumptions. The diagnostic does not rank either variant. The 250 m lattice is not a subset of the 500 m lattice, so a diagnostic score can fall below the 1 km score. That happens for ISAEV and UNNAMED_SMALL_CRATER (calculated).

A pixel enters a disk when its center satisfies east^2 + north^2 <= radius^2 in the local frame (calculated test). The shared patch is the lattice center inside 1 km with the highest rounded terrain access. Variant A and variant B both use that patch. The latitude proxy is constant across the lattice, so maximising the blend would select the same center. Ties break by smaller offset, then smaller bearing, then smaller east, then smaller north. Bearing is degrees clockwise from north and is 0 at the published coordinate. Slope at a pixel is the central difference over the two-pixel baseline. Roughness is the RMS residual from a least-squares plane through the in-disk pixel elevations, divided by the pixel count N (calculated; the same N convention as the 7 km roughness).

Two scored components, equally weighted (assumption):

- Slope score = clamp((5 - mean slope) / 5, 0, 1). The 5 deg limit is an assumption. It is not the DEC-003 anchor on the 7 km mean slope, and it is not a Starship specification. The sweep also scores 10 deg (assumption) and 15 deg.
- Roughness score = clamp((20 - RMS) / 20, 0, 1). The 20 m limit is a planning estimate from Le Conte et al. 2023 (arXiv:2307.11616), low roughness described as under 20 m on a 200 m scale. The scored disk diameter is 1000 m (calculated from the 500 m assumption), so this is not that 200 m window. Applying the 20 m limit to the 1000 m disk is an assumption. The limit is not retuned.

The fraction of the disk at or below 5 deg (assumption), 10 deg (assumption), and 15 deg is reported and is not in the access score. The 15 deg figure is the same paper's rover incline (planning estimate), not a Starship specification. Terrain access is the mean of the slope score and the roughness score after each is rounded to 6 decimals (calculated). Fixed anchors for the FoM remain 0 to 1 (planning estimate, DEC-003). Both variants use the 1 km patch at 5 deg. The centred 500 m score uses the same limit and does not move the center. On the shared 1 km patch the fraction at or below 5 deg spans 0.012931 (calculated). That span is under 0.05, so the fraction would not separate these patches. It is reported and is not in the access score.

## What the access score cannot measure

SLDEM2015 at 512 px/deg does not resolve meter-scale boulders, crater rims narrower than a pixel, or a landing-leg footprint. The slope baseline is 118.5 m north-south at the equator (calculated). The score can measure whether the pixels inside the 500 m disk are tilted and whether those pixels depart from a plane. It cannot measure illumination, Earth-return delta-v, or a vehicle landing limit.

## Magnetic column

The field is sampled from JAXA/PDS product MA_GDOP_001 (dataset SLN-L-LMAG-5-MA-GRID-OPTION-V1.0). The label says the grid is the magnetic-field anomaly at 30 km altitude, with total intensity F, and that the SVM method of Tsunakawa et al. 2014 (Icarus 228, 35-53) was used. The format note `LMAG_Format_en_V01.pdf` states that X, Y, Z, and F are in nT. URLs and SHA-256 values are in the v3 manifest. Retrieved 2026-12-31.

The grid is 1 deg in latitude and 1 deg in longitude (published spacing of the file: latitude -89 to 89 on integers, longitude -179.5 to 179.5 on half-integers; 64440 rows, calculated as 179 x 360). One degree of latitude is 30.323 km (calculated). The sample footprint is that cell, which is larger than the 7 km array and the 500 m disk. On this file, F runs from 0.00 nT at (11.0 N, -8.5 E) to 24.42 nT at (-20.0 N, -123.5 E) (calculated). Every row has standard error 999.00 and n = 999. The label says 999.00 means the error could not be estimated. Those rows are kept. `b_sigma_nt` is the nearest-cell value and is not a measured uncertainty.

Site longitude is converted to [-180, 180) before sampling. `b_nt` is bilinear in F. `b_nearest_nt` is the nearest cell; a tie takes the lower latitude, then the lower longitude. Among the 13 sites, bilinear F is 0.4400 to 10.7403 nT (calculated). The qualitative flags in `data/magnetic_flags_v2.csv` stay in the table. `not_identified` does not mean a weak field, and the 1 deg cell is not the footprint those flags describe.

Both variants give the field weight 0. It is a reported column. The electron cyclotron frequency is 683.6 Hz at the grid maximum 24.42 nT and 300.6 Hz at the strongest site sample (calculated from e / (2 pi m_e)). Both lie far below the 5-50 MHz band, so this crustal field does not move the 21 cm channel. Charging, dust levitation, and swirls are surface-operations concerns. FarView section 3.2 says a site should ideally be free of magnetic anomalies (published; `docs/site-ranking-v2.md`). That preference is not used as a screen: this map's cell is larger than the array, and no cutoff on this product is adopted. Each variant's sensitivity sweep varies the magnetic weight from 0 to 0.2. The score in that sweep is clamp((24.42 - F) / 24.42, 0, 1) (calculated). 24.42 nT is the maximum of this grid, not a hazard limit and not the 8 nT figure cited for a different map in the v2 note.

This product is not the Tsunakawa et al. 2015 0.2 deg surface map and not the Ravat et al. 2020 model. Those were not used. No field value was synthesized.

## Weights and screen

The RF screen is unchanged: theta + 1e-6 deg >= 115. All 13 candidates pass (calculated). The RF weight is 0. Both variants use mean_slope_deg=0.4167, roughness_m=0.2500, access=0.3333, magnetic=0.0000 (calculated; the same 0.25/0.60, 0.15/0.60, and 0.20/0.60 split as DEC-003, with magnetic weight 0). The access weight multiplies terrain access in variant A and the 0.5/0.5 blend in variant B. Fixed anchors, worst to best, remain mean slope 5 deg to 0, roughness 6 m to 0, and access 0 to 1 (planning estimates, DEC-003).

## Variant A and variant B

Ranks use the rounded access values in `data/site_access_v3.csv` and the rounded field values in `data/magnetic_samples_v3.csv`. The two full rankings below use the DEC-003 weights and magnetic weight 0. Variant A is the ranking of record. Variant B is a sensitivity case. Each table is sorted so that ranking can be read.

Top 5, variant A (calculated): PAULI 0.903041, MARE_MOSCOVIENSE 0.838591, ISAEV 0.825024, THOMSON_MARE_INGENII 0.819425, LEIBNITZ 0.818818.

Variant A order (calculated): PAULI 0.903041, MARE_MOSCOVIENSE 0.838591, ISAEV 0.825024, THOMSON_MARE_INGENII 0.819425, LEIBNITZ 0.818818, TSIOLKOVSKY 0.812506, VON_KARMAN 0.763232, VAN_DE_GRAAFF 0.759643, LACUS_LUXURIAE 0.709637, KOHLSCHUTTER 0.659697, CROCCO 0.642449, SOUTHERN_APOLLO 0.631181, UNNAMED_SMALL_CRATER 0.255028.

Variant A rank minus latitude-proxy rank (calculated): PAULI -5, ISAEV +2, TSIOLKOVSKY +3, VON_KARMAN -3, VAN_DE_GRAAFF +1, LACUS_LUXURIAE +1, KOHLSCHUTTER +1, CROCCO -1, SOUTHERN_APOLLO +1.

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

Top 5, variant B (calculated): PAULI 0.828981, MARE_MOSCOVIENSE 0.823352, ISAEV 0.819518, TSIOLKOVSKY 0.807711, THOMSON_MARE_INGENII 0.796215.

Variant B order (calculated): PAULI 0.828981, MARE_MOSCOVIENSE 0.823352, ISAEV 0.819518, TSIOLKOVSKY 0.807711, THOMSON_MARE_INGENII 0.796215, LEIBNITZ 0.787253, VAN_DE_GRAAFF 0.749367, VON_KARMAN 0.715533, LACUS_LUXURIAE 0.713552, KOHLSCHUTTER 0.668813, SOUTHERN_APOLLO 0.598976, CROCCO 0.582608, UNNAMED_SMALL_CRATER 0.250664.

Variant B rank minus latitude-proxy rank (calculated): PAULI -5, ISAEV +2, TSIOLKOVSKY +1, THOMSON_MARE_INGENII +1, LEIBNITZ +1, VON_KARMAN -2, LACUS_LUXURIAE +1, KOHLSCHUTTER +1.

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

Foot offsets and bearings are the shared 1 km patch. Diagnostic offsets are the separate 5 km search. Both are calculated. Shared 1 km terrain access is 0.729931 to 0.954359, range 0.224428, population standard deviation 0.053103 (N=13, calculated). Variant B access input is 0.633098 to 0.822117, range 0.189019, population standard deviation 0.059918 (N=13, calculated). Centred terrain access is 0.590355 to 0.923096, range 0.332741, population standard deviation 0.075074 (N=13, calculated). 5 km diagnostic terrain access is 0.729653 to 0.971945, range 0.242292, population standard deviation 0.070859 (N=13, calculated). Centred fraction at or below 5 deg is 0.881356 to 1.000000 (calculated). 1 km-patch fraction at or below 5 deg is 0.987069 to 1.000000 (calculated). Centred mean slopes are 0.546 to 2.842 deg (calculated). 1 km-patch mean slopes are 0.302 to 2.014 deg (calculated). UNNAMED_SMALL_CRATER has a 7 km mean slope of 8.3103 deg and a centred 500 m mean slope of 2.543 deg (calculated). The landing-disk score does not reproduce the 7 km slope.

Fraction of each disk at or below 5, 10, and 15 deg (calculated). The 5 deg and 10 deg thresholds are assumptions. The 15 deg threshold is the Le Conte planning estimate. These fractions are not in the access score. Rows are sorted by site_id.

| site_id | centred_le_5 | centred_le_10 | centred_le_15 | foot_le_5 | foot_le_10 | foot_le_15 | diag5_le_5 | diag5_le_10 | diag5_le_15 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CROCCO | 0.921687 | 0.993976 | 1.000000 | 0.993865 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 |
| ISAEV | 0.995726 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 |
| KOHLSCHUTTER | 0.982684 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 0.991342 | 1.000000 | 1.000000 |
| LACUS_LUXURIAE | 0.881356 | 0.953390 | 0.991525 | 0.987069 | 1.000000 | 1.000000 | 0.979079 | 1.000000 | 1.000000 |
| LEIBNITZ | 0.942029 | 1.000000 | 1.000000 | 0.996310 | 1.000000 | 1.000000 | 0.996310 | 1.000000 | 1.000000 |
| MARE_MOSCOVIENSE | 0.980315 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 |
| PAULI | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 |
| SOUTHERN_APOLLO | 0.923841 | 0.996689 | 1.000000 | 0.989796 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 |
| THOMSON_MARE_INGENII | 0.988889 | 1.000000 | 1.000000 | 0.992620 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 |
| TSIOLKOVSKY | 0.995902 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 0.983607 | 1.000000 | 1.000000 |
| UNNAMED_SMALL_CRATER | 0.962810 | 1.000000 | 1.000000 | 0.995902 | 1.000000 | 1.000000 | 0.979920 | 1.000000 | 1.000000 |
| VAN_DE_GRAAFF | 0.991870 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 0.995984 | 1.000000 | 1.000000 |
| VON_KARMAN | 0.962848 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 |

The full column set is in `results/site_fom_v3.md`.

Spearman correlation of variant A with the latitude proxy is 0.857143 (calculated). Spearman correlation of variant B with the latitude proxy is 0.895604 (calculated). Spearman correlation of variant A with variant B is 0.972527 (calculated). Spearman correlation of variant A with the centred ranking is 0.978022 (calculated). Spearman correlation of variant B with the centred ranking is 0.983516 (calculated). Pearson correlation of the shared 1 km terrain access with the latitude proxy is -0.266923 (calculated). Pearson correlation of that access score with the 7 km mean slope is -0.211246 (calculated).

Latitude-only, with nothing else changed, is DEC-003. Order (calculated): ISAEV 0.814013, MARE_MOSCOVIENSE 0.808113, TSIOLKOVSKY 0.802917, THOMSON_MARE_INGENII 0.773004, LEIBNITZ 0.755688, PAULI 0.754921, VAN_DE_GRAAFF 0.739092, LACUS_LUXURIAE 0.717467, KOHLSCHUTTER 0.677929, VON_KARMAN 0.667833, SOUTHERN_APOLLO 0.566771, CROCCO 0.522767, UNNAMED_SMALL_CRATER 0.246300. The gap from that order to variant B is the terrain contribution while latitude stays in the score. The gap from variant B to variant A is the removal of latitude. Calling the ranker with `starship_access_score` and magnetic weight 0 reproduces `results/ranking_adopted.csv` to the printed 6 decimals.

## Slope-limit sweep

The sweep re-scores the slope term at 5, 10, and 15 deg and re-finds the 1 km patch at each limit. Roughness stays at 20 m. The fraction stays out of the score. Latitude does not depend on the patch, so variant B uses the same moved patch as variant A. The centred disk is re-scored without moving. Rank changes of variant A from 5 deg to 10 deg (10 deg rank minus 5 deg rank, calculated): THOMSON_MARE_INGENII -1, LEIBNITZ -1, ISAEV +2, SOUTHERN_APOLLO -1, CROCCO +1. The same comparison at 15 deg (calculated): THOMSON_MARE_INGENII -1, LEIBNITZ -1, ISAEV +2, SOUTHERN_APOLLO -1, CROCCO +1. Rank changes of variant B from 5 deg to 10 deg (calculated): MARE_MOSCOVIENSE -1, PAULI +1. The same comparison at 15 deg (calculated): MARE_MOSCOVIENSE -1, ISAEV -1, PAULI +2. Spearman correlation of the 10 deg ranking with the 5 deg ranking is 0.978022 for variant A and 0.994505 for variant B (calculated). At 15 deg it is 0.978022 for variant A and 0.983516 for variant B (calculated). Sites whose 10 deg patch is not the 5 deg patch: SOUTHERN_APOLLO. Sites whose 15 deg patch is not the 5 deg patch: SOUTHERN_APOLLO.

## Sensitivity

Each variant has its own weight sweep on the shared 5 deg patch. The access weight is set to 0, 0.1, 0.2, 0.3, the DEC-003 access weight, 0.4, and 0.5, and the magnetic weight to 0, 0.05, 0.1, 0.15, and 0.2 (planning-estimate knots). The remaining weight is split between slope and roughness in the DEC-003 ratio. Variant A has 35 weight scenarios and variant B has 35 (calculated). Rank counts use only those rows, separately. The threshold, centred, and latitude rows are extra and are not in the rank counts. Centred rows and the v2 row report Spearman correlation with variant A because centred uses the terrain-only formula. Spearman correlation of variant B with the latitude proxy, 0.895604, is the matching figure for variant B (calculated). Spearman correlation of the variant A weight scenarios with variant A ranges from 0.901099 to 1.000000 (calculated). For variant B the range is 0.829670 to 1.000000 (calculated). Spearman correlation is the Pearson correlation of the assigned ranks (calculated). Ties in the FoM break by site_id.

Sites that hold rank 1 in at least one variant A weight scenario: PAULI 35/35.

Sites that hold rank 1 in at least one variant B weight scenario: PAULI 22/35, ISAEV 13/35.

### Variant A weight stability

| variant | site_id | variant_rank | latitude_proxy_rank | delta_rank | rank1_count | top3_count | min_rank | max_rank | scenario_count |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | PAULI | 1 | 6 | -5 | 35 | 35 | 1 | 1 | 35 |
| A | MARE_MOSCOVIENSE | 2 | 2 | 0 | 0 | 35 | 2 | 3 | 35 |
| A | ISAEV | 3 | 1 | 2 | 0 | 24 | 2 | 6 | 35 |
| A | THOMSON_MARE_INGENII | 4 | 4 | 0 | 0 | 6 | 3 | 7 | 35 |
| A | LEIBNITZ | 5 | 5 | 0 | 0 | 0 | 4 | 5 | 35 |
| A | TSIOLKOVSKY | 6 | 3 | 3 | 0 | 5 | 3 | 6 | 35 |
| A | VON_KARMAN | 7 | 10 | -3 | 0 | 0 | 6 | 7 | 35 |
| A | VAN_DE_GRAAFF | 8 | 7 | 1 | 0 | 0 | 8 | 12 | 35 |
| A | LACUS_LUXURIAE | 9 | 8 | 1 | 0 | 0 | 8 | 9 | 35 |
| A | KOHLSCHUTTER | 10 | 9 | 1 | 0 | 0 | 9 | 10 | 35 |
| A | CROCCO | 11 | 12 | -1 | 0 | 0 | 10 | 12 | 35 |
| A | SOUTHERN_APOLLO | 12 | 11 | 1 | 0 | 0 | 11 | 12 | 35 |
| A | UNNAMED_SMALL_CRATER | 13 | 13 | 0 | 0 | 0 | 13 | 13 | 35 |

### Variant B weight stability

| variant | site_id | variant_rank | latitude_proxy_rank | delta_rank | rank1_count | top3_count | min_rank | max_rank | scenario_count |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B | PAULI | 1 | 6 | -5 | 22 | 32 | 1 | 4 | 35 |
| B | MARE_MOSCOVIENSE | 2 | 2 | 0 | 0 | 35 | 2 | 3 | 35 |
| B | ISAEV | 3 | 1 | 2 | 13 | 25 | 1 | 6 | 35 |
| B | TSIOLKOVSKY | 4 | 3 | 1 | 0 | 9 | 2 | 5 | 35 |
| B | THOMSON_MARE_INGENII | 5 | 4 | 1 | 0 | 4 | 3 | 8 | 35 |
| B | LEIBNITZ | 6 | 5 | 1 | 0 | 0 | 4 | 6 | 35 |
| B | VAN_DE_GRAAFF | 7 | 7 | 0 | 0 | 0 | 7 | 10 | 35 |
| B | VON_KARMAN | 8 | 10 | -2 | 0 | 0 | 7 | 10 | 35 |
| B | LACUS_LUXURIAE | 9 | 8 | 1 | 0 | 0 | 5 | 9 | 35 |
| B | KOHLSCHUTTER | 10 | 9 | 1 | 0 | 0 | 7 | 10 | 35 |
| B | SOUTHERN_APOLLO | 11 | 11 | 0 | 0 | 0 | 11 | 11 | 35 |
| B | CROCCO | 12 | 12 | 0 | 0 | 0 | 12 | 12 | 35 |
| B | UNNAMED_SMALL_CRATER | 13 | 13 | 0 | 0 | 0 | 13 | 13 | 35 |

The scenario table is `results/site_fom_v3_sensitivity.csv`. `is_baseline` marks the DEC-003 access weight and magnetic weight 0 at slope limit 5 deg. Each variant has one such row. That row has Spearman correlation 1 with its own variant (calculated). The variant A baseline is the ranking of record. The variant B baseline is the sensitivity case.

## Sources

- SLDEM2015 tiles and the global 128 px/deg product, PDS dataset LRO-L-LOLA-4-GDR-V1.0, NASA/PDS Geosciences Node. Tile directory `https://pds-geosciences.wustl.edu/lro/lro-l-lola-3-rdr-v1/lrolol_1xxx/data/sldem2015/tiles/float_img/`.
- SELENE LMAG grid option MA_GDOP_001, JAXA/PDS dataset SLN-L-LMAG-5-MA-GRID-OPTION-V1.0. Data `https://data.darts.isas.jaxa.jp/pub/pds3/sln-l-lmag-5-ma-grid-option-v1.0/data/MA_GDOP_001.dat`. Label `https://data.darts.isas.jaxa.jp/pub/pds3/sln-l-lmag-5-ma-grid-option-v1.0/data/MA_GDOP_001.lbl`. Unit note `https://data.darts.isas.jaxa.jp/pub/pds3/sln-l-lmag-5-ma-grid-option-v1.0/document/LMAG_Format_en_V01.pdf`.
- Le Conte et al. 2023, arXiv:2307.11616, for the 15 deg rover sentence and the under-20 m roughness sentence. Those two figures are planning estimates here and are not a Starship specification. The 5 deg and 10 deg slope limits are assumptions and are not taken from that paper. The 20 m limit is applied to a 1000 m disk; that scale mismatch is an assumption.
- DEC-005, for the P32 halo on a 500 m ring (planning estimate) and the 1000 m maximum baseline (calculated).
- Tsunakawa et al. 2014, Icarus 228, 35-53, as cited on the JAXA label for the SVM method. The DOI was not re-fetched for this note.
- Qualitative flags and the FarView section 3.2 wording: `docs/site-ranking-v2.md` and `data/magnetic_flags_v2.csv`.

## Regeneration

From the repository root, with the derived tables present:

```bash
python3 -m sim.site_fom_v3
```

To rebuild the derived tables from `data/raw/` (range requests when a window is missing):

```bash
python3 -m sim.site_fom_v3 --rebuild
```

The default command does not use the network. Outputs have no timestamps.
