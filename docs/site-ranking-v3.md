# Site ranking v3 (proposed)

DEC-012 proposes this ranking and is not accepted. DEC-003 in `results/ranking_adopted.md` remains the ranking of record. The model is `sim/site_fom_v3.py`. Tables are `results/site_fom_v3.md`, `results/site_fom_v3.csv`, and `results/site_fom_v3_sensitivity.csv`.

## Slope and roughness

The slope and roughness that enter the FoM are the 7 km values already stored in `data/candidate_sites_v1.csv`. They were calculated from SLDEM2015 global 128 px/deg windows (PDS product SLDEM2015_128_60S_60N_000_360_FLOAT, dataset LRO-L-LOLA-4-GDR-V1.0), not from placeholders. The product label, the per-site window SHA-256 values, and the Chang'e-4 check are in `data/extraction_manifest_v1.json`. Label URL: `https://pds-geosciences.wustl.edu/lro/lro-l-lola-3-rdr-v1/lrolol_1xxx/data/sldem2015/global/float_img/sldem2015_128_60s_60n_000_360_float.lbl`. This study does not recompute those two columns. Their Pearson correlation on the 13 kept sites is 0.947390 (calculated).

## Access score

The latitude proxy `1 - |lat| / 90` is not used in the proposed score. No latitude, illumination, or delta-v term is included, because no source for such a term was applied here. The proxy remains an alternative and is checked against the DEC-003 table.

The score is calculated from SLDEM2015 tiles at 512 px/deg (dataset LRO-L-LOLA-4-GDR-V1.0, the same PDS release as the global product). Tiles are 30 deg in latitude by 45 deg in longitude. A site at latitude -30 is assigned to the southern tile, and a site at longitude 180 is assigned to the eastern tile. None of the 13 sites falls on those edges. The global mosaic is not downloaded. Each window is the set of rows and columns that cover a 500 m disk plus a one-pixel slope stencil. The 500 m disk is a diagnostic and is not in the FoM. Byte ranges and SHA-256 values are in `data/extraction_manifest_v3.json`.

One pixel is 59.2253 m at the equator (calculated from a radius of 1737.4 km and 512 px/deg). The tile label MAP_SCALE used here is 0.0592252938 km/pix (published on the label). The slope baseline is two native pixels, 118.4506 m north-south (calculated). The east-west baseline is that length times cos(latitude) of the pixel. The landing disk has radius 100 m (assumption). That radius is not a published Starship ellipse. A public Starship lunar landing-slope specification was not found, and none is invented here.

A pixel enters the disk when its center satisfies east^2 + north^2 <= (100 m)^2 in the local frame (calculated test). Slope at that pixel is the central difference over the two-pixel baseline. Roughness is the RMS residual from a least-squares plane through the in-disk pixel elevations, divided by the pixel count N (calculated; the same N convention as the 7 km roughness).

Three components, equally weighted (assumption):

- Slope score = clamp((15 - mean slope) / 15, 0, 1). The 15 deg limit is a planning estimate from Le Conte et al. 2023 (arXiv:2307.11616): a safe rover incline, not a Starship specification, and not the 7 km footprint mean.
- Fraction score = fraction of in-disk slopes that are <= 15 deg (calculated; the limit is the same planning estimate).
- Roughness score = clamp((20 - RMS) / 20, 0, 1). The 20 m limit is a planning estimate from the same paper's description of low roughness as under 20 m on a 200 m scale. The disk diameter is 200 m (calculated from the 100 m assumption). The pixels are about 59 m, so this is not that 200 m roughness window.

The access score is the mean of the three components after each is rounded to 6 decimals (calculated). Fixed anchors for the FoM remain 0 to 1 (planning estimate, DEC-003).

## What the access score cannot measure

SLDEM2015 at 512 px/deg does not resolve meter-scale boulders, crater rims narrower than a pixel, or a landing-leg footprint. The slope baseline is 118.5 m north-south at the equator (calculated), coarser than the 100 m disk, so the slope term is a gradient across neighboring pixels rather than a slope measured inside the disk. The score can measure whether the ~59 m pixels inside the disk are tilted and whether those pixels depart from a plane. It cannot measure illumination, Earth-return delta-v, or a vehicle landing limit.

## Magnetic column

The field is sampled from JAXA/PDS product MA_GDOP_001 (dataset SLN-L-LMAG-5-MA-GRID-OPTION-V1.0). The label says the grid is the magnetic-field anomaly at 30 km altitude, with total intensity F, and that the SVM method of Tsunakawa et al. 2014 (Icarus 228, 35-53) was used. The format note `LMAG_Format_en_V01.pdf` states that X, Y, Z, and F are in nT. URLs and SHA-256 values are in the v3 manifest. Retrieved 2026-12-31.

The grid is 1 deg in latitude and 1 deg in longitude (published spacing of the file: latitude -89 to 89 on integers, longitude -179.5 to 179.5 on half-integers; 64440 rows, calculated as 179 x 360). One degree of latitude is 30.323 km (calculated). The sample footprint is that cell, which is larger than the 7 km array and the 100 m disk. On this file, F runs from 0.00 nT at (11.0 N, -8.5 E) to 24.42 nT at (-20.0 N, -123.5 E) (calculated). Every row has standard error 999.00 and n = 999. The label says 999.00 means the error could not be estimated. Those rows are kept. `b_sigma_nt` is the nearest-cell value and is not a measured uncertainty.

Site longitude is converted to [-180, 180) before sampling. `b_nt` is bilinear in F. `b_nearest_nt` is the nearest cell; a tie takes the lower latitude, then the lower longitude. Among the 13 sites, bilinear F is 0.4400 to 10.7403 nT (calculated). The qualitative flags in `data/magnetic_flags_v2.csv` stay in the table. `not_identified` does not mean a weak field, and the 1 deg cell is not the footprint those flags describe.

The proposed baseline gives the field weight 0. It is a reported column. The electron cyclotron frequency is 683.6 Hz at the grid maximum 24.42 nT and 300.6 Hz at the strongest site sample (calculated from e / (2 pi m_e)). Both lie far below the 5-50 MHz band, so this crustal field does not move the 21 cm channel. Charging, dust levitation, and swirls are surface-operations concerns. FarView section 3.2 says a site should ideally be free of magnetic anomalies (published; `docs/site-ranking-v2.md`). That preference is not used as a screen: this map's cell is larger than the array, and no cutoff on this product is adopted. The sensitivity sweep still varies the magnetic weight from 0 to 0.2. The score in that sweep is clamp((24.42 - F) / 24.42, 0, 1) (calculated). 24.42 nT is the maximum of this grid, not a hazard limit and not the 8 nT figure cited for a different map in the v2 note.

This product is not the Tsunakawa et al. 2015 0.2 deg surface map and not the Ravat et al. 2020 model. Those were not used. No field value was synthesized.

## Weights and screen

The RF screen is unchanged: theta + 1e-6 deg >= 115. All 13 candidates pass (calculated). The RF weight is 0. The proposed baseline weights are mean_slope_deg=0.4167, roughness_m=0.2500, terrain_access=0.3333, magnetic=0.0000 (calculated; the same 0.25/0.60, 0.15/0.60, and 0.20/0.60 split as DEC-003, with magnetic weight 0). Fixed anchors, worst to best, remain mean slope 5 deg to 0, roughness 6 m to 0, and access 0 to 1 (planning estimates, DEC-003).

## Ranking

Ranks use the rounded terrain-access values in `data/site_access_v3.csv` and the rounded field values in `data/magnetic_samples_v3.csv`. Proposed order (calculated): PAULI 0.914890, MARE_MOSCOVIENSE 0.888167, THOMSON_MARE_INGENII 0.880173, TSIOLKOVSKY 0.871651, ISAEV 0.855870, LEIBNITZ 0.848041, VON_KARMAN 0.822474, VAN_DE_GRAAFF 0.811517, LACUS_LUXURIAE 0.767478, KOHLSCHUTTER 0.701922, SOUTHERN_APOLLO 0.690741, CROCCO 0.681994, UNNAMED_SMALL_CRATER 0.310350.

Rank changes relative to the latitude proxy (calculated): PAULI -5, THOMSON_MARE_INGENII -1, TSIOLKOVSKY +1, ISAEV +4, LEIBNITZ +1, VON_KARMAN -3, VAN_DE_GRAAFF +1, LACUS_LUXURIAE +1, KOHLSCHUTTER +1.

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

Spearman correlation with the latitude-proxy ranking is 0.846154 (calculated). Pearson correlation of terrain access with the latitude proxy is -0.262361 (calculated). Pearson correlation of terrain access with the 7 km mean slope is -0.105770 (calculated). That correlation is weak, so the 100 m score is not a second copy of the 7 km slope. Rank changes relative to DEC-003 come from leaving latitude out of the access score. In-disk mean slopes are 0.336 to 3.340 deg (calculated). Terrain access is 0.879260 to 0.989908 (calculated). Every in-disk slope is at or below 15 deg, so the fraction component is 1 at every site (calculated). UNNAMED_SMALL_CRATER has a 7 km mean slope of 8.3103 deg and a 100 m mean slope of 2.271 deg (calculated). The landing-disk score does not reproduce the 7 km slope.

## Sensitivity

The sweep sets the access weight to 0, 0.1, 0.2, 0.3, the DEC-003 access weight, 0.4, and 0.5, and the magnetic weight to 0, 0.05, 0.1, 0.15, and 0.2 (planning-estimate knots). The remaining weight is split between slope and roughness in the DEC-003 ratio. There are 35 scenarios (calculated). Spearman correlation with the baseline ranges from 0.890110 to 1.000000 (calculated). Spearman correlation is the Pearson correlation of the assigned ranks (calculated). Ties in the FoM break by site_id.

Sites that hold rank 1 in at least one scenario: PAULI 35/35.

| site_id | baseline_rank | latitude_proxy_rank | delta_rank | rank1_count | top3_count | min_rank | max_rank | scenario_count |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PAULI | 1 | 6 | -5 | 35 | 35 | 1 | 1 | 35 |
| MARE_MOSCOVIENSE | 2 | 2 | 0 | 0 | 35 | 2 | 3 | 35 |
| THOMSON_MARE_INGENII | 3 | 4 | -1 | 0 | 13 | 3 | 6 | 35 |
| TSIOLKOVSKY | 4 | 3 | 1 | 0 | 22 | 2 | 5 | 35 |
| ISAEV | 5 | 1 | 4 | 0 | 0 | 4 | 6 | 35 |
| LEIBNITZ | 6 | 5 | 1 | 0 | 0 | 4 | 7 | 35 |
| VON_KARMAN | 7 | 10 | -3 | 0 | 0 | 5 | 7 | 35 |
| VAN_DE_GRAAFF | 8 | 7 | 1 | 0 | 0 | 8 | 12 | 35 |
| LACUS_LUXURIAE | 9 | 8 | 1 | 0 | 0 | 8 | 9 | 35 |
| KOHLSCHUTTER | 10 | 9 | 1 | 0 | 0 | 9 | 10 | 35 |
| SOUTHERN_APOLLO | 11 | 11 | 0 | 0 | 0 | 10 | 12 | 35 |
| CROCCO | 12 | 12 | 0 | 0 | 0 | 11 | 12 | 35 |
| UNNAMED_SMALL_CRATER | 13 | 13 | 0 | 0 | 0 | 13 | 13 | 35 |

The scenario table is `results/site_fom_v3_sensitivity.csv`. `is_baseline` marks access weight = 0.20/0.60 and magnetic weight = 0. That row has Spearman correlation 1 with the proposed ranking (calculated).

## Latitude-proxy alternative

Calling the ranker with `starship_access_score` and magnetic weight 0 reproduces `results/ranking_adopted.csv` to the printed 6 decimals. That path is what `old_fom` and `old_rank` record.

## Sources

- SLDEM2015 tiles and the global 128 px/deg product, PDS dataset LRO-L-LOLA-4-GDR-V1.0, NASA/PDS Geosciences Node. Tile directory `https://pds-geosciences.wustl.edu/lro/lro-l-lola-3-rdr-v1/lrolol_1xxx/data/sldem2015/tiles/float_img/`.
- SELENE LMAG grid option MA_GDOP_001, JAXA/PDS dataset SLN-L-LMAG-5-MA-GRID-OPTION-V1.0. Data `https://data.darts.isas.jaxa.jp/pub/pds3/sln-l-lmag-5-ma-grid-option-v1.0/data/MA_GDOP_001.dat`. Label `https://data.darts.isas.jaxa.jp/pub/pds3/sln-l-lmag-5-ma-grid-option-v1.0/data/MA_GDOP_001.lbl`. Unit note `https://data.darts.isas.jaxa.jp/pub/pds3/sln-l-lmag-5-ma-grid-option-v1.0/document/LMAG_Format_en_V01.pdf`.
- Le Conte et al. 2023, arXiv:2307.11616, for the 15 deg rover sentence and the under-20 m roughness sentence. Both limits are planning estimates here and are not a Starship specification.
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
