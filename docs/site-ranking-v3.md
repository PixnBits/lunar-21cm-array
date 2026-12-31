# Site ranking v3 (proposed)

DEC-012 proposes this ranking and is not accepted. DEC-003 in `results/ranking_adopted.md` remains the ranking of record. The model is `sim/site_fom_v3.py`. Tables are `results/site_fom_v3.md`, `results/site_fom_v3.csv`, and `results/site_fom_v3_sensitivity.csv`.

## Slope and roughness

The slope and roughness that enter the FoM are the 7 km values already stored in `data/candidate_sites_v1.csv`. They were calculated from SLDEM2015 global 128 px/deg windows (PDS product SLDEM2015_128_60S_60N_000_360_FLOAT, dataset LRO-L-LOLA-4-GDR-V1.0), not from placeholders. The product label, the per-site window SHA-256 values, and the Chang'e-4 check are in `data/extraction_manifest_v1.json`. Label URL: `https://pds-geosciences.wustl.edu/lro/lro-l-lola-3-rdr-v1/lrolol_1xxx/data/sldem2015/global/float_img/sldem2015_128_60s_60n_000_360_float.lbl`. This study does not recompute those two columns. Their Pearson correlation on the 13 kept sites is 0.947390 (calculated).

## Access score

Removing the latitude proxy `1 - |lat| / 90` from the adopted score is a change in its own right. The proposed headline does that and also replaces the proxy with terrain. The proxy remains computable. The sensitivity table keeps a blend, access = 0.5 * latitude proxy + 0.5 * terrain access (the split is an assumption), so the two changes can be told apart. No illumination or delta-v term is included.

The terrain score is calculated from SLDEM2015 tiles at 512 px/deg (dataset LRO-L-LOLA-4-GDR-V1.0, the same PDS release as the global product). Tiles are 30 deg in latitude by 45 deg in longitude. A site at latitude -30 is assigned to the southern tile, and a site at longitude 180 is assigned to the eastern tile. None of the 13 sites falls on those edges. The global mosaic is not downloaded. Each window covers a radius of 5500 m (calculated: the 5000 m search plus the 500 m disk) and a one-pixel slope stencil. That cover is inside the existing 7 km array-site window. Byte ranges and SHA-256 values are in `data/extraction_manifest_v3.json`.

One pixel is 59.2253 m at the equator (calculated from a radius of 1737.4 km and 512 px/deg). The tile label MAP_SCALE used here is 0.0592252938 km/pix (published on the label). The slope baseline is two native pixels, 118.4506 m north-south (calculated). The east-west baseline is that length times cos(latitude) of the pixel. That baseline is shorter than the 500 m disk radius, so the slope is a gradient from neighbouring pixels. The scored disk has radius 500 m (assumption). It is not a published Starship ellipse. A public Starship lunar landing-slope specification was not found, and none is invented here. A 100 m disk is smaller than this slope baseline and is not used.

A pixel enters a disk when its center satisfies east^2 + north^2 <= radius^2 in the local frame (calculated test). The headline is the lattice center inside the search with the highest rounded access. The centred disk, on the published coordinate, is kept for comparison and is always a candidate. The search radius is 5000 m (assumption). The lattice spacing is 500 m (assumption), a square grid in local east and north. There are 317 centers (calculated), including the origin. Ties break by smaller offset, then smaller bearing, then smaller east, then smaller north. Bearing is degrees clockwise from north and is 0 at the published coordinate. Slope at a pixel is the central difference over the two-pixel baseline. Roughness is the RMS residual from a least-squares plane through the in-disk pixel elevations, divided by the pixel count N (calculated; the same N convention as the 7 km roughness).

Three components, equally weighted (assumption):

- Slope score = clamp((5 - mean slope) / 5, 0, 1). The 5 deg limit is an assumption. It is not the DEC-003 anchor on the 7 km mean slope, and it is not a Starship specification. It is used because a 15 deg fraction does not separate these sites at this pixel scale.
- Fraction score = fraction of in-disk slopes at or below that same limit (calculated). The tables also report the fraction at or below 10 deg (assumption) and 15 deg.
- Roughness score = clamp((20 - RMS) / 20, 0, 1). The 20 m limit is a planning estimate from Le Conte et al. 2023 (arXiv:2307.11616), low roughness described as under 20 m on a 200 m scale. The scored disk diameter is 1000 m (calculated from the 500 m assumption), so this is not that 200 m window. The limit is not retuned.

The 15 deg figure in the fraction table is the same paper's rover incline (planning estimate), not a Starship specification. The access score is the mean of the three components after each is rounded to 6 decimals (calculated). Fixed anchors for the FoM remain 0 to 1 (planning estimate, DEC-003). The headline uses the best patch at 5 deg. The centred 500 m score uses the same limit and does not move the center.

## What the access score cannot measure

SLDEM2015 at 512 px/deg does not resolve meter-scale boulders, crater rims narrower than a pixel, or a landing-leg footprint. The slope baseline is 118.5 m north-south at the equator (calculated). The score can measure whether the pixels inside the 500 m disk are tilted and whether those pixels depart from a plane. It cannot measure illumination, Earth-return delta-v, or a vehicle landing limit. The 7 km slope and roughness remain in the FoM beside this landing-scale term, so terrain enters twice, at two scales.

## Magnetic column

The field is sampled from JAXA/PDS product MA_GDOP_001 (dataset SLN-L-LMAG-5-MA-GRID-OPTION-V1.0). The label says the grid is the magnetic-field anomaly at 30 km altitude, with total intensity F, and that the SVM method of Tsunakawa et al. 2014 (Icarus 228, 35-53) was used. The format note `LMAG_Format_en_V01.pdf` states that X, Y, Z, and F are in nT. URLs and SHA-256 values are in the v3 manifest. Retrieved 2026-12-31.

The grid is 1 deg in latitude and 1 deg in longitude (published spacing of the file: latitude -89 to 89 on integers, longitude -179.5 to 179.5 on half-integers; 64440 rows, calculated as 179 x 360). One degree of latitude is 30.323 km (calculated). The sample footprint is that cell, which is larger than the 7 km array and the 500 m disk. On this file, F runs from 0.00 nT at (11.0 N, -8.5 E) to 24.42 nT at (-20.0 N, -123.5 E) (calculated). Every row has standard error 999.00 and n = 999. The label says 999.00 means the error could not be estimated. Those rows are kept. `b_sigma_nt` is the nearest-cell value and is not a measured uncertainty.

Site longitude is converted to [-180, 180) before sampling. `b_nt` is bilinear in F. `b_nearest_nt` is the nearest cell; a tie takes the lower latitude, then the lower longitude. Among the 13 sites, bilinear F is 0.4400 to 10.7403 nT (calculated). The qualitative flags in `data/magnetic_flags_v2.csv` stay in the table. `not_identified` does not mean a weak field, and the 1 deg cell is not the footprint those flags describe.

The proposed baseline gives the field weight 0. It is a reported column. The electron cyclotron frequency is 683.6 Hz at the grid maximum 24.42 nT and 300.6 Hz at the strongest site sample (calculated from e / (2 pi m_e)). Both lie far below the 5-50 MHz band, so this crustal field does not move the 21 cm channel. Charging, dust levitation, and swirls are surface-operations concerns. FarView section 3.2 says a site should ideally be free of magnetic anomalies (published; `docs/site-ranking-v2.md`). That preference is not used as a screen: this map's cell is larger than the array, and no cutoff on this product is adopted. The sensitivity sweep still varies the magnetic weight from 0 to 0.2. The score in that sweep is clamp((24.42 - F) / 24.42, 0, 1) (calculated). 24.42 nT is the maximum of this grid, not a hazard limit and not the 8 nT figure cited for a different map in the v2 note.

This product is not the Tsunakawa et al. 2015 0.2 deg surface map and not the Ravat et al. 2020 model. Those were not used. No field value was synthesized.

## Weights and screen

The RF screen is unchanged: theta + 1e-6 deg >= 115. All 13 candidates pass (calculated). The RF weight is 0. The proposed baseline weights are mean_slope_deg=0.4167, roughness_m=0.2500, terrain_access=0.3333, magnetic=0.0000 (calculated; the same 0.25/0.60, 0.15/0.60, and 0.20/0.60 split as DEC-003, with magnetic weight 0). Fixed anchors, worst to best, remain mean slope 5 deg to 0, roughness 6 m to 0, and access 0 to 1 (planning estimates, DEC-003).

## Ranking

Ranks use the rounded access values in `data/site_access_v3.csv` and the rounded field values in `data/magnetic_samples_v3.csv`. The headline order is the best 500 m patch at 5 deg. Proposed order (calculated): PAULI 0.912020, MARE_MOSCOVIENSE 0.864900, THOMSON_MARE_INGENII 0.853966, LEIBNITZ 0.841565, ISAEV 0.840658, TSIOLKOVSKY 0.836444, VON_KARMAN 0.823971, VAN_DE_GRAAFF 0.789307, LACUS_LUXURIAE 0.736747, CROCCO 0.683227, KOHLSCHUTTER 0.682808, SOUTHERN_APOLLO 0.674781, UNNAMED_SMALL_CRATER 0.271025.

Best-patch rank minus latitude-proxy rank (calculated): PAULI -5, THOMSON_MARE_INGENII -1, LEIBNITZ -1, ISAEV +4, TSIOLKOVSKY +3, VON_KARMAN -3, VAN_DE_GRAAFF +1, LACUS_LUXURIAE +1, CROCCO -2, KOHLSCHUTTER +2, SOUTHERN_APOLLO +1.

Best-patch terrain access is 0.813075 to 0.981297, range 0.168222, population standard deviation 0.048600 (N=13, calculated). Centred terrain access is 0.687355 to 0.948731, range 0.261376, population standard deviation 0.059257 (N=13, calculated). Centred fraction at or below 5 deg is 0.881356 to 1.000000 (calculated). Centred fraction at or below 10 deg is 0.953390 to 1.000000 (calculated). Centred fraction at or below 15 deg is 0.991525 to 1.000000 (calculated). Best-patch fraction at or below 5 deg is 0.979079 to 1.000000 (calculated). Best-patch fraction at or below 10 deg is 1 at every site (calculated). Best-patch fraction at or below 15 deg is 1 at every site (calculated). Centred mean slopes are 0.546 to 2.842 deg (calculated). Best-patch mean slopes are 0.219 to 2.109 deg (calculated). UNNAMED_SMALL_CRATER has a 7 km mean slope of 8.3103 deg and a centred 500 m mean slope of 2.543 deg (calculated). The landing-disk score does not reproduce the 7 km slope. The best-patch fraction at 5 deg spans less than 0.05, so that component is nearly saturated. Separation among those patches comes from the mean-slope term at the same 5 deg assumption (calculated).

Comparison of ranks. `old` is the latitude proxy with nothing else changed. `centred` is the 500 m disk on the published coordinate at 5 deg. `best` is the headline. `best10` and `best15` re-find the patch at those limits. `blend` keeps latitude beside terrain. FoM values are calculated.

| site_id | old_rank | old_fom | centred_rank | centred_fom | best_rank | best_fom | best10_rank | best15_rank | blend_rank | blend_fom | offset_m | bearing_deg |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PAULI | 6 | 0.754921 | 1 | 0.901165 | 1 | 0.912020 | 1 | 1 | 2 | 0.833470 | 4949.75 | 135.00 |
| MARE_MOSCOVIENSE | 2 | 0.808113 | 2 | 0.852800 | 2 | 0.864900 | 2 | 2 | 1 | 0.836506 | 3500.00 | 180.00 |
| THOMSON_MARE_INGENII | 4 | 0.773004 | 3 | 0.835400 | 3 | 0.853966 | 3 | 3 | 5 | 0.813485 | 3605.55 | 326.31 |
| LEIBNITZ | 5 | 0.755688 | 6 | 0.814466 | 4 | 0.841565 | 4 | 4 | 6 | 0.798626 | 707.11 | 135.00 |
| ISAEV | 1 | 0.814013 | 4 | 0.829985 | 5 | 0.840658 | 6 | 6 | 3 | 0.827335 | 707.11 | 315.00 |
| TSIOLKOVSKY | 3 | 0.802917 | 5 | 0.827310 | 6 | 0.836444 | 5 | 5 | 4 | 0.819680 | 3640.05 | 285.95 |
| VON_KARMAN | 10 | 0.667833 | 8 | 0.768066 | 7 | 0.823971 | 7 | 7 | 8 | 0.745902 | 4123.11 | 165.96 |
| VAN_DE_GRAAFF | 7 | 0.739092 | 7 | 0.775313 | 8 | 0.789307 | 8 | 8 | 7 | 0.764200 | 3905.12 | 219.81 |
| LACUS_LUXURIAE | 8 | 0.717467 | 9 | 0.683985 | 9 | 0.736747 | 9 | 9 | 9 | 0.727107 | 5000.00 | 36.87 |
| CROCCO | 12 | 0.522767 | 12 | 0.622068 | 10 | 0.683227 | 12 | 12 | 12 | 0.602997 | 5000.00 | 216.87 |
| KOHLSCHUTTER | 9 | 0.677929 | 10 | 0.668126 | 11 | 0.682808 | 10 | 10 | 10 | 0.680368 | 707.11 | 135.00 |
| SOUTHERN_APOLLO | 11 | 0.566771 | 11 | 0.641103 | 12 | 0.674781 | 11 | 11 | 11 | 0.620776 | 2121.32 | 225.00 |
| UNNAMED_SMALL_CRATER | 13 | 0.246300 | 13 | 0.249061 | 13 | 0.271025 | 13 | 13 | 13 | 0.258663 | 1118.03 | 63.43 |

Fraction of each disk at or below 5, 10, and 15 deg (calculated). The 5 deg and 10 deg thresholds are assumptions. The 15 deg threshold is the Le Conte planning estimate.

| site_id | centred_le_5 | centred_le_10 | centred_le_15 | best_le_5 | best_le_10 | best_le_15 |
| --- | --- | --- | --- | --- | --- | --- |
| PAULI | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 |
| MARE_MOSCOVIENSE | 0.980315 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 |
| THOMSON_MARE_INGENII | 0.988889 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 |
| LEIBNITZ | 0.942029 | 1.000000 | 1.000000 | 0.996310 | 1.000000 | 1.000000 |
| ISAEV | 0.995726 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 |
| TSIOLKOVSKY | 0.995902 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 |
| VON_KARMAN | 0.962848 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 |
| VAN_DE_GRAAFF | 0.991870 | 1.000000 | 1.000000 | 0.995984 | 1.000000 | 1.000000 |
| LACUS_LUXURIAE | 0.881356 | 0.953390 | 0.991525 | 0.979079 | 1.000000 | 1.000000 |
| CROCCO | 0.921687 | 0.993976 | 1.000000 | 1.000000 | 1.000000 | 1.000000 |
| KOHLSCHUTTER | 0.982684 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 |
| SOUTHERN_APOLLO | 0.923841 | 0.996689 | 1.000000 | 1.000000 | 1.000000 | 1.000000 |
| UNNAMED_SMALL_CRATER | 0.962810 | 1.000000 | 1.000000 | 0.979920 | 1.000000 | 1.000000 |

The full column set is in `results/site_fom_v3.md`.

Spearman correlation of the best-patch ranking with the latitude proxy is 0.802198 (calculated). Spearman correlation of the best-patch ranking with the centred ranking is 0.961538 (calculated). Pearson correlation of best-patch terrain access with the latitude proxy is -0.715910 (calculated). Pearson correlation of that access score with the 7 km mean slope is -0.407865 (calculated).

## Latitude removal and terrain

Three rankings use the DEC-003 weights and magnetic weight 0. Only the access input changes.

- Latitude proxy only. This is DEC-003. Nothing else is changed. Order (calculated): ISAEV 0.814013, MARE_MOSCOVIENSE 0.808113, TSIOLKOVSKY 0.802917, THOMSON_MARE_INGENII 0.773004, LEIBNITZ 0.755688, PAULI 0.754921, VAN_DE_GRAAFF 0.739092, LACUS_LUXURIAE 0.717467, KOHLSCHUTTER 0.677929, VON_KARMAN 0.667833, SOUTHERN_APOLLO 0.566771, CROCCO 0.522767, UNNAMED_SMALL_CRATER 0.246300.
- Terrain only. The latitude proxy is replaced by the best-patch access score. This is the proposed headline. Rank changes versus the latitude proxy (calculated): PAULI -5, THOMSON_MARE_INGENII -1, LEIBNITZ -1, ISAEV +4, TSIOLKOVSKY +3, VON_KARMAN -3, VAN_DE_GRAAFF +1, LACUS_LUXURIAE +1, CROCCO -2, KOHLSCHUTTER +2, SOUTHERN_APOLLO +1.
- Blend. Access = 0.5 * latitude proxy + 0.5 * best-patch terrain access (assumption). Order (calculated): MARE_MOSCOVIENSE 0.836506, PAULI 0.833470, ISAEV 0.827335, TSIOLKOVSKY 0.819680, THOMSON_MARE_INGENII 0.813485, LEIBNITZ 0.798626, VAN_DE_GRAAFF 0.764200, VON_KARMAN 0.745902, LACUS_LUXURIAE 0.727107, KOHLSCHUTTER 0.680368, SOUTHERN_APOLLO 0.620776, CROCCO 0.602997, UNNAMED_SMALL_CRATER 0.258663. Spearman correlation with the latitude proxy is 0.917582 and with the terrain ranking is 0.928571 (calculated). Rank changes of the blend versus the latitude proxy (calculated): MARE_MOSCOVIENSE -1, PAULI -4, ISAEV +2, TSIOLKOVSKY +1, THOMSON_MARE_INGENII +1, LEIBNITZ +1, VON_KARMAN -2, LACUS_LUXURIAE +1, KOHLSCHUTTER +1. Rank changes of the blend versus the terrain ranking (calculated): MARE_MOSCOVIENSE -1, PAULI +1, ISAEV -2, TSIOLKOVSKY -2, THOMSON_MARE_INGENII +2, LEIBNITZ +2, VAN_DE_GRAAFF -1, VON_KARMAN +1, KOHLSCHUTTER -1, SOUTHERN_APOLLO -1, CROCCO +2.

The gap between the latitude-only ranking and the blend is the part of the re-rank that terrain produces while latitude is still in the score. The gap between the blend and the terrain-only ranking is the part that comes from removing latitude. Calling the ranker with `starship_access_score` and magnetic weight 0 reproduces `results/ranking_adopted.csv` to the printed 6 decimals. That path is what `old_fom` and `old_rank` record.

## Slope-limit sweep

The sweep scores the same three components at 5, 10, and 15 deg. Roughness stays at 20 m. At each limit the best patch is searched again, so the center can move. The centred disk is re-scored without moving. Rank changes from the 5 deg best patch to the 10 deg best patch (10 deg rank minus 5 deg rank, calculated): TSIOLKOVSKY -1, ISAEV +1, KOHLSCHUTTER -1, SOUTHERN_APOLLO -1, CROCCO +2. The same comparison at 15 deg (calculated): TSIOLKOVSKY -1, ISAEV +1, KOHLSCHUTTER -1, SOUTHERN_APOLLO -1, CROCCO +2. Spearman correlation of the 10 deg best-patch ranking with the headline is 0.978022 (calculated). At 15 deg it is 0.978022 (calculated). Sites whose 10 deg patch is not the 5 deg patch: TSIOLKOVSKY. Sites whose 15 deg patch is not the 5 deg patch: none.

## Sensitivity

The weight sweep uses the 5 deg best-patch access. It sets the access weight to 0, 0.1, 0.2, 0.3, the DEC-003 access weight, 0.4, and 0.5, and the magnetic weight to 0, 0.05, 0.1, 0.15, and 0.2 (planning-estimate knots). The remaining weight is split between slope and roughness in the DEC-003 ratio. There are 35 weight scenarios (calculated). Rank counts in the stability table use only those rows. The threshold, centred, blend, and latitude rows are extra and are not in the rank counts. Spearman correlation of the weight scenarios with the baseline ranges from 0.807692 to 1.000000 (calculated). Spearman correlation is the Pearson correlation of the assigned ranks (calculated). Ties in the FoM break by site_id.

Sites that hold rank 1 in at least one weight scenario: PAULI 35/35.

| site_id | baseline_rank | latitude_proxy_rank | delta_rank | rank1_count | top3_count | min_rank | max_rank | scenario_count |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PAULI | 1 | 6 | -5 | 35 | 35 | 1 | 1 | 35 |
| MARE_MOSCOVIENSE | 2 | 2 | 0 | 0 | 35 | 2 | 3 | 35 |
| THOMSON_MARE_INGENII | 3 | 4 | -1 | 0 | 16 | 3 | 7 | 35 |
| LEIBNITZ | 4 | 5 | -1 | 0 | 0 | 4 | 7 | 35 |
| ISAEV | 5 | 1 | 4 | 0 | 7 | 3 | 6 | 35 |
| TSIOLKOVSKY | 6 | 3 | 3 | 0 | 6 | 3 | 7 | 35 |
| VON_KARMAN | 7 | 10 | -3 | 0 | 6 | 2 | 7 | 35 |
| VAN_DE_GRAAFF | 8 | 7 | 1 | 0 | 0 | 8 | 12 | 35 |
| LACUS_LUXURIAE | 9 | 8 | 1 | 0 | 0 | 8 | 9 | 35 |
| CROCCO | 10 | 12 | -2 | 0 | 0 | 9 | 12 | 35 |
| KOHLSCHUTTER | 11 | 9 | 2 | 0 | 0 | 10 | 12 | 35 |
| SOUTHERN_APOLLO | 12 | 11 | 1 | 0 | 0 | 9 | 12 | 35 |
| UNNAMED_SMALL_CRATER | 13 | 13 | 0 | 0 | 0 | 13 | 13 | 35 |

The scenario table is `results/site_fom_v3_sensitivity.csv`. `is_baseline` marks terrain access, slope limit 5 deg, access weight 0.20/0.60, and magnetic weight 0. Exactly one row is the baseline. That row has Spearman correlation 1 with the proposed ranking (calculated).

## Sources

- SLDEM2015 tiles and the global 128 px/deg product, PDS dataset LRO-L-LOLA-4-GDR-V1.0, NASA/PDS Geosciences Node. Tile directory `https://pds-geosciences.wustl.edu/lro/lro-l-lola-3-rdr-v1/lrolol_1xxx/data/sldem2015/tiles/float_img/`.
- SELENE LMAG grid option MA_GDOP_001, JAXA/PDS dataset SLN-L-LMAG-5-MA-GRID-OPTION-V1.0. Data `https://data.darts.isas.jaxa.jp/pub/pds3/sln-l-lmag-5-ma-grid-option-v1.0/data/MA_GDOP_001.dat`. Label `https://data.darts.isas.jaxa.jp/pub/pds3/sln-l-lmag-5-ma-grid-option-v1.0/data/MA_GDOP_001.lbl`. Unit note `https://data.darts.isas.jaxa.jp/pub/pds3/sln-l-lmag-5-ma-grid-option-v1.0/document/LMAG_Format_en_V01.pdf`.
- Le Conte et al. 2023, arXiv:2307.11616, for the 15 deg rover sentence and the under-20 m roughness sentence. Those two figures are planning estimates here and are not a Starship specification. The 5 deg and 10 deg slope limits are assumptions and are not taken from that paper.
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
