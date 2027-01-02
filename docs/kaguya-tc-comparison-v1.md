# Kaguya TC terrain-access comparison v1

This comparison scores PAULI, MARE_MOSCOVIENSE, and ISAEV on Kaguya Terrain Camera DTM tiles (published dataset SLN-L-TC-5-DTM-MAP-V2.0, host data.darts.isas.jaxa.jp). The three sites are the top of the DEC-012 Variant A ranking of record. DEC-012 Variant A ranking of record is unchanged. The recorded Variant A results remain PAULI rank 1 FoM 0.903041, MARE_MOSCOVIENSE rank 2 FoM 0.838591, ISAEV rank 3 FoM 0.825024 (calculated, results/site_fom_v3.csv). This file does not rewrite that ranking, data/site_access_v3.csv, results/site_fom_v3.csv, or docs/decision-log.md.

## Product and registration

Each tile is a simple-cylindrical map of 12288 by 12288 samples at 4096 px/deg (published). A_AXIS_RADIUS is 1737.4 km (published). SAMPLE_TYPE is MSB_INTEGER, SAMPLE_BITS is 16, SCALING_FACTOR is 1, and OFFSET is 0 (published). DUMMY is -9999, VALID_MINIMUM is -9989, and VALID_MAXIMUM is 32766 (published). The image object is 301989888 bytes (calculated from 12288 x 12288 x 2; a download is kept only when the measured length equals that count). The 0-indexed registration is lat = (LINE_PROJECTION_OFFSET - row) / 4096 and lon = (col - SAMPLE_PROJECTION_OFFSET) / 4096, with row = line - 1 and col = sample - 1. Corner and image-center coordinates must agree to within 5e-7 deg (calculated tolerance).

PAULI uses DTM_MAP_02_S42E135S45E138SC (published product; label https://data.darts.isas.jaxa.jp/pub/pds3/sln-l-tc-5-dtm-map-v2.0/lon135/data/DTM_MAP_02_S42E135S45E138SC.lbl; image https://data.darts.isas.jaxa.jp/pub/pds3/sln-l-tc-5-dtm-map-v2.0/lon135/data/DTM_MAP_02_S42E135S45E138SC.img). Label SHA-256 is fcd3008bc96d2aff2a7d6b2c054c1a3cfa481817f401a9abf48d3fbce6572e25 and image SHA-256 is b6bfaf2e8e11e7f452db982cdd6a041b97c8515eb80662cb2acfe7db23c999ea (calculated). The label records PRODUCT_CREATION_TIME 2009-11-17T17:28:58 (published), tile elevation minimum -3762 m and maximum 2042 m (published), and QA_PERCENT_DUMMY_PIXEL 0.002526 with QA_PERCENT_GOOD_PIXEL 99.997474 (published, full tile). The largest absolute residual between the registration formula and the label UPPER_LEFT, UPPER_RIGHT, LOWER_LEFT, LOWER_RIGHT, and IMAGE_CENTER coordinates is 0.000000140625 deg (calculated). LINE_PROJECTION_OFFSET is -172032.000000 and SAMPLE_PROJECTION_OFFSET is -552960.000000 (published).

MARE_MOSCOVIENSE uses DTM_MAP_02_N30E150N27E153SC (published product; label https://data.darts.isas.jaxa.jp/pub/pds3/sln-l-tc-5-dtm-map-v2.0/lon150/data/DTM_MAP_02_N30E150N27E153SC.lbl; image https://data.darts.isas.jaxa.jp/pub/pds3/sln-l-tc-5-dtm-map-v2.0/lon150/data/DTM_MAP_02_N30E150N27E153SC.img). Label SHA-256 is 49ed19b73f55c2869b88478e5c8c4dfd836367eef6077471779f6afc6920aeca and image SHA-256 is c9e554e919f828d332d8a7fd8a885f9e5156e60ec814f7d934f5f3806a1ed1e7 (calculated). The label records PRODUCT_CREATION_TIME 2009-10-29T03:28:23 (published), tile elevation minimum -5645 m and maximum 778 m (published), and QA_PERCENT_DUMMY_PIXEL 0.395824 with QA_PERCENT_GOOD_PIXEL 99.604176 (published, full tile). The largest absolute residual between the registration formula and the label UPPER_LEFT, UPPER_RIGHT, LOWER_LEFT, LOWER_RIGHT, and IMAGE_CENTER coordinates is 0.000000140625 deg (calculated). LINE_PROJECTION_OFFSET is 122880.000000 and SAMPLE_PROJECTION_OFFSET is -614400.000000 (published).

ISAEV uses DTM_MAP_02_S15E147S18E150SC (published product; label https://data.darts.isas.jaxa.jp/pub/pds3/sln-l-tc-5-dtm-map-v2.0/lon147/data/DTM_MAP_02_S15E147S18E150SC.lbl; image https://data.darts.isas.jaxa.jp/pub/pds3/sln-l-tc-5-dtm-map-v2.0/lon147/data/DTM_MAP_02_S15E147S18E150SC.img). Label SHA-256 is 408b421f9e39c92b0c20872b3c1817f3c0f30e3d1b5338738754345220a19dd5 and image SHA-256 is d8f7241f5945ffdaec4f4e17e524e88035b73394551e9ac148da7f2f3d4a4123 (calculated). The label records PRODUCT_CREATION_TIME 2009-10-28T09:41:29 (published), tile elevation minimum -2352 m and maximum 6667 m (published), and QA_PERCENT_DUMMY_PIXEL 1.698642 with QA_PERCENT_GOOD_PIXEL 98.301358 (published, full tile). The largest absolute residual between the registration formula and the label UPPER_LEFT, UPPER_RIGHT, LOWER_LEFT, LOWER_RIGHT, and IMAGE_CENTER coordinates is 0.000000140625 deg (calculated). LINE_PROJECTION_OFFSET is -61440.000000 and SAMPLE_PROJECTION_OFFSET is -602112.000000 (published).

## Ground scale and the slope baseline

One pixel is 7.403162 m at the equator: published (MAP_SCALE; equals the value calculated from 1737.4 km and 4096 px/deg). The north-south central-difference baseline is 14.806323 m (calculated, two native pixels). The SLDEM2015 v3 north-south baseline at 512 px/deg is 118.4506 m (calculated, data/site_access_v3.csv). The resolution ratio 4096/512 is 8 (calculated). Before either baseline is rounded for display, the Kaguya north-south baseline is one eighth of the 512 px/deg baseline (calculated). The east-west baseline is the north-south baseline times cos(latitude) of the pixel (calculated). A slope over this shorter baseline responds to shorter topographic wavelengths than the 512 px/deg slope. The two mean slopes are different measurements even at the same disk center.

Coordinates in the table are published. East-west baselines are calculated. Window gap counts and gap fractions are calculated from the extracted rectangle.

| site_id | lat_deg | lon_deg | kaguya_ew_baseline_m | sldem_ew_baseline_m | window_gap_count | window_gap_fraction | window_pixels |
| --- | --- | --- | --- | --- | --- | --- | --- |
| PAULI | -44.1 | 137.2 | 10.632810 | 85.0625 | 0 | 0.000000 | 230928 |
| MARE_MOSCOVIENSE | 27.7 | 151.6 | 13.109424 | 104.8754 | 0 | 0.000000 | 187220 |
| ISAEV | -17.5 | 147.9 | 14.121042 | 112.9683 | 0 | 0.000000 | 173789 |

## Access definition

The scored disk has radius 500 m (assumption). Centers lie inside 1000 m of the published coordinate (calculated, the DEC-005 maximum baseline) on a square lattice of spacing 250 m (assumption). The lattice has 49 centers, including the origin (calculated). The extracted window covers radius 1500 m, the search plus the disk (calculated), together with every scored disk and one extra pixel for the slope stencil (calculated). Ties break by higher rounded terrain access at the 5 deg limit, then smaller offset, then smaller bearing, then smaller east, then smaller north. Bearing is degrees clockwise from north.

Slope score = clamp((limit - mean slope) / limit, 0, 1). The 5 deg limit is an assumption and is the limit inside terrain access. The 10 deg limit is an assumption and is reported only. The 15 deg limit is a planning estimate (Le Conte et al. 2023, arXiv:2307.11616, rover incline) and is reported only. Roughness score = clamp((20 - RMS) / 20, 0, 1). The 20 m limit is a planning estimate from the same paper, described there for a 200 m scale and applied here to the 1000 m disk diameter (assumption). Terrain access is the mean of the slope score and the roughness score after each is rounded to 6 decimals (calculated). The plane RMS divides by N, the same convention as sim/site_fom_v3.py (calculated). Slope fractions do not enter the access score. Every 5 deg slope score in this comparison is 0.000000 (calculated). Every reported mean slope is at least the 5 deg assumption, so the slope term is clamped to 0 and the 5 deg terrain access equals half of the roughness score (calculated). The zero 5 deg slope score, and so the lower Kaguya access, is largely an effect of the finer baseline (calculated).

## Gaps

A stored sample is a gap when it equals DUMMY or lies outside the published valid range. DUMMY is outside that range on this product, so every dummy sample is a gap. The slope at a pixel is computed only when that pixel and its four cardinal neighbours are valid. Roughness uses every valid elevation whose pixel center lies in the disk, including a valid pixel whose stencil is incomplete. The label QA percentages describe the full 3 deg tile (published). The window and disk counts below are calculated on the extracted samples and can differ from the tile percentage. Extracted-window gap counts are PAULI 0 of 230928 (fraction 0.000000); MARE_MOSCOVIENSE 0 of 187220 (fraction 0.000000); ISAEV 0 of 173789 (fraction 0.000000) (calculated). A zero local fraction leaves the published full-tile QA percentage unchanged.

For PAULI, the centred 500 m disk contains 19950 pixels (calculated), of which 0 are gaps (calculated, gap fraction 0.000000) and 0 equal DUMMY (calculated). 19950 pixels have a valid slope stencil (calculated). Mean slope is 8.070248 deg (calculated), RMS roughness is 4.453703 m (calculated), and terrain access is 0.388657 at the 5 deg assumption, 0.485145 at the 10 deg assumption, and 0.619649 at the 15 deg planning estimate (calculated).

The Kaguya-selected disk for PAULI is centered 750.00 m east and 250.00 m north of the published coordinate (calculated; offset 790.57 m, bearing 71.57 deg). It contains 19962 pixels, 0 gaps, and 19962 valid slopes (calculated). Mean slope is 6.958905 deg and RMS roughness is 3.393049 m (calculated). Terrain access is 0.415174 (calculated, 5 deg assumption). The SLDEM2015 v3 selected center is -250.00 m east and 750.00 m north (calculated, data/site_access_v3.csv). The best-disk shift is 1000.00 m east and -500.00 m north, 1118.03 m apart (calculated, Kaguya minus SLDEM). At the two selected centers, Kaguya minus SLDEM is 6.656588 deg in mean slope, 2.776672 m in roughness, and -0.539185 in terrain access (calculated).

At the SLDEM2015 v3 center, the Kaguya disk for PAULI has mean slope 9.099755 deg, roughness 6.106520 m, and terrain access 0.347337 (calculated). Kaguya minus SLDEM at that shared center is 8.797438 deg, 5.490143 m, and -0.607022 in access (calculated). The centred-disk differences are 7.524261 deg, 3.561476 m, and -0.534439 in access (calculated). The centred disk has gap fraction 0.000000, the selected disk 0.000000, and the shared-center disk 0.000000 (calculated). The extracted window has 0 gap samples out of 230928 (calculated, gap fraction 0.000000), of which 0 equal DUMMY (calculated).

For MARE_MOSCOVIENSE, the centred 500 m disk contains 16187 pixels (calculated), of which 0 are gaps (calculated, gap fraction 0.000000) and 0 equal DUMMY (calculated). 16187 pixels have a valid slope stencil (calculated). Mean slope is 8.419986 deg (calculated), RMS roughness is 3.797743 m (calculated), and terrain access is 0.405056 at the 5 deg assumption, 0.484057 at the 10 deg assumption, and 0.624390 at the 15 deg planning estimate (calculated).

The Kaguya-selected disk for MARE_MOSCOVIENSE is centered 500.00 m east and -250.00 m north of the published coordinate (calculated; offset 559.02 m, bearing 116.57 deg). It contains 16190 pixels, 0 gaps, and 16190 valid slopes (calculated). Mean slope is 7.996466 deg and RMS roughness is 3.561055 m (calculated). Terrain access is 0.410973 (calculated, 5 deg assumption). The SLDEM2015 v3 selected center is -500.00 m east and 750.00 m north (calculated, data/site_access_v3.csv). The best-disk shift is 1000.00 m east and -1000.00 m north, 1414.21 m apart (calculated, Kaguya minus SLDEM). At the two selected centers, Kaguya minus SLDEM is 6.311126 deg in mean slope, 1.647840 m in roughness, and -0.372662 in terrain access (calculated).

At the SLDEM2015 v3 center, the Kaguya disk for MARE_MOSCOVIENSE has mean slope 8.312726 deg, roughness 3.565660 m, and terrain access 0.410859 (calculated). Kaguya minus SLDEM at that shared center is 6.627386 deg, 1.652445 m, and -0.372776 in access (calculated). The centred-disk differences are 6.538702 deg, 1.292332 m, and -0.344180 in access (calculated). The centred disk has gap fraction 0.000000, the selected disk 0.000000, and the shared-center disk 0.000000 (calculated). The extracted window has 0 gap samples out of 187220 (calculated, gap fraction 0.000000), of which 0 equal DUMMY (calculated).

For ISAEV, the centred 500 m disk contains 15034 pixels (calculated), of which 0 are gaps (calculated, gap fraction 0.000000) and 0 equal DUMMY (calculated). 15034 pixels have a valid slope stencil (calculated). Mean slope is 8.375369 deg (calculated), RMS roughness is 3.938241 m (calculated), and terrain access is 0.401544 at the 5 deg assumption, 0.482776 at the 10 deg assumption, and 0.622365 at the 15 deg planning estimate (calculated).

The Kaguya-selected disk for ISAEV is centered -250.00 m east and 750.00 m north of the published coordinate (calculated; offset 790.57 m, bearing 341.57 deg). It contains 15028 pixels, 0 gaps, and 15028 valid slopes (calculated). Mean slope is 6.703879 deg and RMS roughness is 2.994270 m (calculated). Terrain access is 0.425143 (calculated, 5 deg assumption). The SLDEM2015 v3 selected center is -500.00 m east and 750.00 m north (calculated, data/site_access_v3.csv). The best-disk shift is 250.00 m east and 0.00 m north, 250.00 m apart (calculated, Kaguya minus SLDEM). At the two selected centers, Kaguya minus SLDEM is 5.470655 deg in mean slope, 1.472545 m in roughness, and -0.413491 in terrain access (calculated).

At the SLDEM2015 v3 center, the Kaguya disk for ISAEV has mean slope 6.626457 deg, roughness 2.995681 m, and terrain access 0.425108 (calculated). Kaguya minus SLDEM at that shared center is 5.393233 deg, 1.473956 m, and -0.413526 in access (calculated). The centred-disk differences are 6.757483 deg, 1.706369 m, and -0.380871 in access (calculated). The centred disk has gap fraction 0.000000, the selected disk 0.000000, and the shared-center disk 0.000000 (calculated). The extracted window has 0 gap samples out of 173789 (calculated, gap fraction 0.000000), of which 0 equal DUMMY (calculated).

## Centred disk

Every number in this table is calculated. Access at 5 deg uses an assumption, access at 10 deg uses an assumption, and access at 15 deg uses a planning estimate.

| site_id | east_m | north_m | offset_m | pixels | gaps | gap_fraction | valid_slopes | mean_slope_deg | roughness_m | access_5 | access_10 | access_15 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PAULI | 0.00 | 0.00 | 0.00 | 19950 | 0 | 0.000000 | 19950 | 8.070248 | 4.453703 | 0.388657 | 0.485145 | 0.619649 |
| MARE_MOSCOVIENSE | 0.00 | 0.00 | 0.00 | 16187 | 0 | 0.000000 | 16187 | 8.419986 | 3.797743 | 0.405056 | 0.484057 | 0.624390 |
| ISAEV | 0.00 | 0.00 | 0.00 | 15034 | 0 | 0.000000 | 15034 | 8.375369 | 3.938241 | 0.401544 | 0.482776 | 0.622365 |

## Kaguya-selected disk

The selected center maximises rounded terrain access at the 5 deg assumption inside the 1 km lattice. Every number in this table is calculated.

| site_id | east_m | north_m | offset_m | pixels | gaps | gap_fraction | valid_slopes | mean_slope_deg | roughness_m | access_5 | access_10 | access_15 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PAULI | 750.00 | 250.00 | 790.57 | 19962 | 0 | 0.000000 | 19962 | 6.958905 | 3.393049 | 0.415174 | 0.567229 | 0.683210 |
| MARE_MOSCOVIENSE | 500.00 | -250.00 | 559.02 | 16190 | 0 | 0.000000 | 16190 | 7.996466 | 3.561055 | 0.410973 | 0.511150 | 0.644424 |
| ISAEV | -250.00 | 750.00 | 790.57 | 15028 | 0 | 0.000000 | 15028 | 6.703879 | 2.994270 | 0.425143 | 0.589949 | 0.701680 |

## Disk at the SLDEM2015 v3 center

This disk uses the Kaguya elevations at the SLDEM2015 v3 selected center from data/site_access_v3.csv. Every number in this table is calculated.

| site_id | east_m | north_m | offset_m | pixels | gaps | gap_fraction | valid_slopes | mean_slope_deg | roughness_m | access_5 | access_10 | access_15 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PAULI | -250.00 | 750.00 | 790.57 | 19942 | 0 | 0.000000 | 19942 | 9.099755 | 6.106520 | 0.347337 | 0.392350 | 0.544012 |
| MARE_MOSCOVIENSE | -500.00 | 750.00 | 901.39 | 16183 | 0 | 0.000000 | 16183 | 8.312726 | 3.565660 | 0.410859 | 0.495222 | 0.633768 |
| ISAEV | -500.00 | 750.00 | 901.39 | 15027 | 0 | 0.000000 | 15027 | 6.626457 | 2.995681 | 0.425108 | 0.593785 | 0.704226 |

## Slope distribution

Percentiles are Hyndman-Fan type 7 on the valid-slope sample, with h = (n - 1) q (calculated). Fractions use that same valid-slope count as the denominator (calculated). The central-difference slope of a 2 m north-south elevation change and a 0 m east-west change is 7.692804 deg on the 14.806323 m baseline (calculated). 3 of the 9 reported medians equal that value (calculated). Elevations in this product are integer meters (published, SCALING_FACTOR 1 and OFFSET 0). Every number in this table is calculated.

| site_id | disk | p50_deg | p90_deg | p95_deg | p99_deg | max_deg | frac_le_5 | frac_le_10 | frac_le_15 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PAULI | centred | 6.605195 | 15.755335 | 18.221345 | 24.072247 | 37.708009 | 0.233534 | 0.685163 | 0.873033 |
| PAULI | best | 6.604089 | 13.034925 | 15.454750 | 21.132306 | 39.507693 | 0.284591 | 0.780333 | 0.933273 |
| PAULI | at_sldem | 7.692804 | 16.172715 | 19.151510 | 24.846241 | 34.289930 | 0.193912 | 0.606910 | 0.824541 |
| MARE_MOSCOVIENSE | centred | 8.673620 | 14.882195 | 17.354707 | 23.357411 | 36.418970 | 0.257243 | 0.702910 | 0.904615 |
| MARE_MOSCOVIENSE | best | 7.692804 | 14.879601 | 17.351573 | 22.171647 | 36.418970 | 0.287276 | 0.738110 | 0.915256 |
| MARE_MOSCOVIENSE | at_sldem | 7.692804 | 15.117844 | 17.358269 | 22.194158 | 44.946552 | 0.277822 | 0.705679 | 0.894890 |
| ISAEV | centred | 8.060751 | 16.234955 | 18.967208 | 24.022546 | 35.304970 | 0.264600 | 0.683517 | 0.874684 |
| ISAEV | best | 5.588785 | 12.565480 | 15.813013 | 22.059379 | 30.417776 | 0.364520 | 0.804432 | 0.939114 |
| ISAEV | at_sldem | 5.588757 | 12.565317 | 15.604035 | 21.376564 | 30.417776 | 0.373528 | 0.804086 | 0.939642 |

## Comparison with SLDEM2015 v3

Deltas are Kaguya minus SLDEM2015 v3 (calculated). The best-disk shift is the Kaguya selected center minus the SLDEM selected center (calculated). The same-center deltas evaluate both products at the SLDEM center, so the shift is separated from the product difference. The centred deltas compare the two disks on the published coordinate. SLDEM slopes use a north-south baseline of 118.4506 m (calculated). Kaguya slopes use 14.806323 m (calculated). A positive slope delta means the Kaguya mean is steeper on its own baseline. Variant A figures of merit are left as recorded. DEC-012 Variant A ranking of record is unchanged.

Every number in this table is calculated.

| site_id | sldem_east_m | sldem_north_m | kaguya_east_m | kaguya_north_m | shift_east_m | shift_north_m | shift_distance_m | delta_best_slope_deg | delta_best_rough_m | delta_best_access | delta_same_center_slope_deg | delta_same_center_rough_m | delta_same_center_access | delta_centred_slope_deg | delta_centred_rough_m | delta_centred_access |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PAULI | -250.00 | 750.00 | 750.00 | 250.00 | 1000.00 | -500.00 | 1118.03 | 6.656588 | 2.776672 | -0.539185 | 8.797438 | 5.490143 | -0.607022 | 7.524261 | 3.561476 | -0.534439 |
| MARE_MOSCOVIENSE | -500.00 | 750.00 | 500.00 | -250.00 | 1000.00 | -1000.00 | 1414.21 | 6.311126 | 1.647840 | -0.372662 | 6.627386 | 1.652445 | -0.372776 | 6.538702 | 1.292332 | -0.344180 |
| ISAEV | -500.00 | 750.00 | -250.00 | 750.00 | 250.00 | 0.00 | 250.00 | 5.470655 | 1.472545 | -0.413491 | 5.393233 | 1.473956 | -0.413526 | 6.757483 | 1.706369 | -0.380871 |

## What this comparison does not change

DEC-012 Variant A ranking of record is unchanged. Variant A remains the ranking of record: PAULI rank 1 FoM 0.903041, MARE_MOSCOVIENSE rank 2 FoM 0.838591, ISAEV rank 3 FoM 0.825024 (calculated, results/site_fom_v3.csv). The Kaguya access term is a second measurement of terrain inside the same 500 m disk definition. It is kept beside the SLDEM2015 v3 access term. The 14.806323 m baseline does not resolve a boulder, a landing leg, or the 17 m core spacing (planning estimate, DEC-005). Where the gap fraction is nonzero, the mean slope and the plane omit those samples.

## Reproduction

Offline regeneration reads data/kaguya_tc_access_v1.csv, data/kaguya_tc_manifest_v1.json, data/site_access_v3.csv, and results/site_fom_v3.csv. It does not open the network or the tile cache. The command is `python3 -m sim.kaguya_tc_comparison --write-doc`. Tiles retrieved on 2027-01-01 remain in the external cache (recorded retrieval date; default cache /mnt/common/projects/lunar-21cm-array-data/kaguya-tc). A fresh extraction uses `--fetch --accept-new-data` and refuses a cache directory inside this repository.
