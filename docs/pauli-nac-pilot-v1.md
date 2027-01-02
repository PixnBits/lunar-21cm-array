# Pauli LROC NAC stereo DEM pilot v1

This note records a LROC NAC stereo DEM of Pauli at the measured 3.0 m/px posting. Pauli is the rank 1 site of the DEC-012 Variant A ranking of record (calculated, results/site_fom_v3.csv). DEC-012 Variant A ranking of record is unchanged. Variant A rank 1 remains PAULI with FoM 0.903041 (calculated, results/site_fom_v3.csv). The aligned DEM is stored outside this repository at /mnt/common/projects/lunar-21cm-array-data/pauli-nac/run1/dem_aligned/pauli_nac_3m_aligned-DEM.tif (measured path). Its SHA-256 is be9b67d5ca50f70ec161973745868853b9195166161c8d3fef6291c4f796efc8 (calculated) and its size is 2,846,499 bytes (measured).

## Pipeline and pinned software

The stereo run used NASA Ames Stereo Pipeline 3.8.0 (Build ID 25b02489d, build date 2026-12-19, Vision Workbench 3.8.0, build 127ef791; measured, point2dem --version). ISIS is the conda package 2026.12.07 (ngt3.8.0_linux_64_1; measured). The ISIS version file in that environment reads 10.0.0 with release date 2026-12-16 (measured). GDAL is 3.12.2 and Python is 3.13.18 (measured). Numpy 2.5.5 computed the percentiles in the ASP environment (measured). The reproducible commands are scripts/pauli_nac_stereo_pipeline.sh. They run in the isolated micromamba environment asp and read ISISDATA from the external isisdata directory.

Stage 1 mosaics M1431899466LE with M1431899466RE, and M1431913497LE with M1431913497RE, using lronac2mosaic.py --spiceinit-options="web=yes" -t 16. Stage 2 is bundle_adjust --datum D_MOON --threads 16. Stage 3 mapprojects each cube once, after the coarse DEM, at 1.0 m/px with 16 threads, into a stereographic window of plus or minus 2,500 m about the published coordinate, using ldem_128ppd_Mar2011_clon180_radius_pad.cub as the prior. Stage 4 is parallel_stereo with asp_mgm, alignment-method none, 8 processes, 2 threads per process, and 16 threads for the single-process stages. Stage 5 grids the unaligned point cloud at 3.0 m/px with an intersection-error image and an orthoimage. Stage 6 runs pc_align with max-displacement 100 m. The dense stereo point cloud is the reference and the sparse LOLA RDR CSV is the source. Stage 7 grids the transformed reference cloud at 3.0 m/px with an intersection-error image. The 1.0 m map scale, the plus or minus 2,500 m window, the thread counts, the 3.0 m posting, and the 100 m displacement are the parameters of the commands that produced these products (measured).

The original driver records stage 1 610 s, stage 2 61 s, stage 3 54 s, stage 4 238 s, stage 5 13 s, stage 6 16 s, stage 7 16 s, total 1008 s (measured). Stages 6 and 7 of that run were superseded. The corrected pc_align log birth is 2027-01-01 17:16:43.544247445 -0700 and its last modification is 2027-01-01 17:17:07.700458524 -0700 (measured). The difference is 24.156211079 s, 24.2 s at one decimal place (calculated). The corrected point2dem log birth is 2027-01-01 17:17:08.046461548 -0700 and the intersection-error file's last modification is 2027-01-01 17:17:25.722616004 -0700 (measured). The difference is 17.676154456 s, 17.7 s at one decimal place (calculated). The original 1008 s total is not the runtime of the corrected DEM.

Stages 1 through 5 of the corrected DEM are that original driver run (measured). Stages 6 and 7 were rerun. Their durations are the differences of the measured file timestamps above, not a second copy of the superseded 16 s and 16 s stages.

## Stereo pair

The pair is one left/right observation on orbit 61514 and one left/right observation on orbit 61516 (published, EDR labels). Dataset LRO-L-LROC-2-EDR-V1.0, product version v1.8, crosstrack summing 1 (published). Each EDR is 264,467,400 bytes, equal to RECORD_BYTES times FILE_RECORDS (calculated from the label; measured file length matches). Archive URLs are the LROC PDS paths under volume LROLRC_0054C, ESM5, day 2023055. The manifest records those URLs, the redirect targets, and the SHA-256 of each file.

| product_id | frame | orbit | start_time | bytes |
| --- | --- | --- | --- | --- |
| M1431899466LE | LEFT | 61514 | 2023-02-24T17:36:38.705 | 264467400 |
| M1431899466RE | RIGHT | 61514 | 2023-02-24T17:36:38.705 | 264467400 |
| M1431913497LE | LEFT | 61516 | 2023-02-24T21:30:29.683 | 264467400 |
| M1431913497RE | RIGHT | 61516 | 2023-02-24T21:30:29.683 | 264467400 |

Orbit, frame, start time, and byte count in this table are published in the EDR label or measured on the local file.

The LOLA source is an Orbital Data Explorer RDR CSV with 6,425 rows (measured) and SHA-256 c180ea3b1b89d786ef998201cf868084f346466dc983638e8467de995fc2a35f (calculated). PDS Geosciences Node Orbital Data Explorer LOLA RDR topography CSV (ORBITAL DATA EXPLORER). The label names the source table LolaRDR_-44N-44N_137E137E_20270101T171518065_topo_csv.csv and records PRODUCT_CREATION_TIME 2027-01-01T17:15:44.504. The label limits the points to shot quality flag 0. The source-table filename contains the token -44N-44N_137E137E, the ODE query box as the tool recorded it (measured, LOLA label). Longitude in the file runs from 137.0500360 deg to 137.3334519 deg, and latitude runs from -44.1999324 deg to -44.0000041 deg (measured). The mapproject prior ldem_128ppd_Mar2011_clon180_radius_pad.cub is 2,141,164,162 bytes with SHA-256 8cec6c47db55adcf12841848862863e0420c3d85697cb8d0311c3a8b32ee6058 (measured size, calculated hash).

## DEM grid

The aligned raster is 1067 by 1596 pixels (measured). The upper-left corner is -1738.500000 m east and 2365.500000 m north, and the posting is 3.000000 m in east and -3.000000 m in row (measured). Nodata is -1000000.000000 (measured). The projection is stereographic about latitude -44.100000 deg and longitude 137.200000 deg on a sphere of radius 1737400.0 m (measured). Pixel centres are the samples used below. East and north are the stereographic axes, so the slope baseline is the same in both directions.

| file | bytes | sha256 |
| --- | --- | --- |
| LOLA-aligned 3.0 m/px DEM | 2846499 | be9b67d5ca50f70ec161973745868853b9195166161c8d3fef6291c4f796efc8 |
| LOLA-aligned intersection error | 2247717 | 919a28191b6929b796c1d6b669923390ab294ba21ecdf7477ad2ac28a9d1c37e |
| unaligned 3.0 m/px DEM | 2849594 | 4022ba29f3b01e528d79492c8131836890488d1d02fc212c53934c0926aa3385 |
| unaligned 3.0 m/px orthoimage | 7050097 | aa495f5831bfefa1f3b8d506a64d293961b89c50977e6c2db4b83a97c6b72c89 |

Byte counts in this table are measured. SHA-256 values are calculated. The files are not in the git tree.

## Coverage, adjustment, alignment, and intersection error

Full-area coverage counts every off-raster grid location as uncovered. It is the valid-elevation count divided by the posted-pixel count plus the off-raster count (calculated). Inside 500 m it is 87,253 of 87,253, 100.00% (calculated). Inside 1,000 m it is 349,109 of 349,113. The fraction 0.99998854 is 100.00% at two decimal places (calculated). Inside 1,500 m it is 782,149 of 785,349, 99.59% (calculated). Inside 2,000 m it is 1,238,610 of 1,396,269, 88.71% (calculated). Over the whole raster it is 1,684,283 of 1,702,932, 98.90% (calculated). These full-area percentages are the coverage figures for the pilot.

Posted-pixel coverage uses only pixels whose centres lie on the raster. Inside 500 m the off-raster count is 0, and inside 1,000 m it is 0, so posted-pixel coverage matches the full-area figures there (calculated). Inside 1,500 m posted-pixel coverage is 782,149 of 783,504, 99.83% (calculated). Inside 2,000 m it is 99.45% (calculated). The off-raster counts are 1,845 inside 1,500 m and 150,778 inside 2,000 m (calculated). The easternmost pixel centre is 1461.0 m (calculated), so the eastern part of the 1,500 m circle lies outside the raster (calculated). The mapproject window was plus or minus 2,500 m (measured command). That crop covers at least 1,500 m around the site centre (calculated).

Bundle adjustment triangulated 3,144 control points (measured). The final outlier pass removed 0 observations with reprojection error above 5 px and demoted 0 points (measured). An earlier pass removed 30 observations and demoted 15 points (measured). Each camera then has 3,129 observations in the final residual table (measured).

pc_align kept 2,633 overlapping LOLA points (measured) out of 6,425 CSV rows (measured). Before alignment the 16th, 50th, and 84th percentiles of the smallest errors are 0.760855 m, 2.08519 m, and 5.03889 m (measured). After alignment they are 0.640397 m, 1.57916 m, and 4.51394 m (measured). The means of the smallest 25%, 50%, 75%, and 100% are 0.670337 m, 1.13021 m, 1.64498 m, and 6.85854 m before alignment, and 0.560883 m, 0.872398 m, 1.29563 m, and 7.52902 m after alignment (measured). At two decimal places the medians move from 2.09 m to 1.58 m (calculated from the measured log values). The North-East-Down translation is -6.6300139 m, -19.067449 m, 0.42317924 m, with magnitude 20.191676 m (measured). That magnitude is 20.19 m at two decimal places (calculated).

Over all valid pixels the intersection-error mean is 1.208252 m, the median is 1.201172 m, and the 99th percentile is 2.277344 m, on 1,684,283 pixels (calculated, Hyndman-Fan type 7). Inside 1,500 m the mean is 1.301538 m, the median is 1.314453 m, the 90th percentile is 2.093750 m, the 95th is 2.198242 m, the 99th is 2.305664 m, and the maximum is 3.448242 m (calculated). At two decimal places the 1,500 m mean, median, and 99th percentile are 1.30 m, 1.31 m, and 2.31 m (calculated). Inside 500 m the mean is 1.262710 m, the median is 1.382812 m, and the 99th percentile is 1.720703 m (calculated).

## Slope and planarity

The scored disk has radius 500 m (assumption). Centres lie inside 1,000 m of the published coordinate (calculated, the DEC-005 maximum baseline) on a square lattice of spacing 250 m (assumption). The lattice has 49 centres, including the origin (calculated). The NAC-selected centre maximises terrain access at the 5 deg limit. Ties keep the earlier lattice centre: smaller offset, then smaller bearing, then smaller east, then smaller north. Bearing is degrees clockwise from north. Slope is a central difference over two postings. On this stereographic grid that baseline is 6.0 m east and the same distance north (calculated). The SLDEM2015 v3 north-south baseline in data/site_access_v3.csv is 118.4506 m, and the east-west baseline at Pauli is 85.0625 m (calculated). Half of the north-south baseline is 59.2253 m at the equator (calculated), the 512 px/deg posting of tile sldem2015_512_60s_30s_135_180_float.

Slope score = clamp((limit - mean slope) / limit, 0, 1). The 5 deg limit is an assumption and is the limit inside terrain access. The 10 deg limit is an assumption and is reported only. The 15 deg limit is a planning estimate (Le Conte et al. 2023, arXiv:2307.11616, rover incline) and is reported only. Roughness score = clamp((20 - RMS) / 20, 0, 1). The 20 m limit is a planning estimate from the same paper, described there for a 200 m scale and applied here to the 1,000 m disk diameter (assumption). Terrain access is the mean of the slope score and the roughness score after each is rounded to 6 decimals (calculated). The plane RMS divides by N, the same convention as sim/site_fom_v3.py (calculated). Slope fractions do not enter the access score. The 3x3 high-pass residual is the center elevation minus the mean of the 3 by 3 window, including the center (calculated). The window is 9.0 m (calculated) on a 3.0 m grid (measured).

The centred disk is 0.00 m east and 0.00 m north of the published coordinate (offset 0.00 m, bearing 0.00 deg, calculated). All 87,253 posted centres have a valid elevation and a valid slope (calculated). Mean slope is 3.903776 deg and the median is 1.744224 deg (calculated). Plane-fit RMS roughness is 4.722552 m (calculated). Terrain access is 0.491559 at the 5 deg assumption, 0.686747 at the 10 deg assumption, and 0.751810 at the 15 deg planning estimate (calculated).

The NAC-selected disk is -500.00 m east and 250.00 m north of the published coordinate (offset 559.02 m, bearing 296.57 deg, calculated). All 87,258 posted centres have a valid elevation and a valid slope (calculated). Mean slope is 1.510211 deg and the median is 1.102541 deg (calculated). Plane-fit RMS roughness is 0.996167 m (calculated). Terrain access is 0.824075 at the 5 deg assumption, 0.899586 at the 10 deg assumption, and 0.924756 at the 15 deg planning estimate (calculated).

The disk at the SLDEM2015 v3 selected centre is -250.00 m east and 750.00 m north of the published coordinate (offset 790.57 m, bearing 341.57 deg, calculated). Of 87,266 posted centres, 87,216 have a valid elevation and 87,169 have a valid slope (calculated). Mean slope is 2.815488 deg and the median is 1.557670 deg (calculated). Plane-fit RMS roughness is 3.810187 m (calculated). Terrain access is 0.623196 at the 5 deg assumption, 0.763971 at the 10 deg assumption, and 0.810896 at the 15 deg planning estimate (calculated).

The disk at the Kaguya TC v1 selected centre is 750.00 m east and 250.00 m north of the published coordinate (offset 790.57 m, bearing 71.57 deg, calculated). All 87,266 posted centres have a valid elevation and a valid slope (calculated). Mean slope is 1.990372 deg and the median is 1.275712 deg (calculated). Plane-fit RMS roughness is 1.241438 m (calculated). Terrain access is 0.769927 at the 5 deg assumption, 0.869445 at the 10 deg assumption, and 0.902618 at the 15 deg planning estimate (calculated).

| disk | east_m | north_m | mean_slope_deg | p50_deg | p90_deg | p95_deg | p99_deg | max_deg | frac_le_5 | frac_le_10 | frac_le_15 | roughness_m | access_5 | access_10 | access_15 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| centred | 0.00 | 0.00 | 3.903776 | 1.744224 | 10.156999 | 17.171619 | 29.395128 | 52.154283 | 0.806333 | 0.898571 | 0.937034 | 4.722552 | 0.491559 | 0.686747 | 0.751810 |
| nac_best | -500.00 | 250.00 | 1.510211 | 1.102541 | 3.146380 | 4.120476 | 6.622311 | 21.148649 | 0.973149 | 0.997628 | 0.999507 | 0.996167 | 0.824075 | 0.899586 | 0.924756 |
| sldem_best | -250.00 | 750.00 | 2.815488 | 1.557670 | 7.130104 | 10.156882 | 15.470781 | 48.875362 | 0.839450 | 0.948124 | 0.988241 | 3.810187 | 0.623196 | 0.763971 | 0.810896 |
| kaguya_best | 750.00 | 250.00 | 1.990372 | 1.275712 | 4.101788 | 5.764639 | 11.623334 | 46.274584 | 0.932104 | 0.986077 | 0.993927 | 1.241438 | 0.769927 | 0.869445 | 0.902618 |

Every number in this table is calculated. Percentiles are Hyndman-Fan type 7.

At the same centre, SLDEM2015 v3 records mean slope 0.545987 deg, RMS roughness 0.892227 m, and terrain access 0.923096 on 312 pixels (calculated, data/site_access_v3.csv). NAC minus SLDEM at that centre is 3.357789 deg in mean slope, 3.830325 m in roughness, and -0.431537 in 5 deg terrain access (calculated).

At the SLDEM-selected centre, -250.00 m east and 750.00 m north, SLDEM2015 v3 records mean slope 0.302317 deg, RMS roughness 0.616377 m, and terrain access 0.954359 on 312 pixels (calculated, data/site_access_v3.csv). That access is the Variant A terrain term. NAC minus SLDEM at that centre is 2.513171 deg in mean slope, 3.193810 m in roughness, and -0.331163 in 5 deg terrain access (calculated). The NAC-selected centre lies -250.00 m east and -500.00 m north of the SLDEM-selected centre, 559.02 m apart (calculated). data/site_access_v3.csv does not score the NAC-selected centre or the Kaguya-selected centre, so those two NAC disks are reported without an SLDEM twin.

The Kaguya figures are a historical snapshot from the separate Kaguya TC study at /mnt/common/projects/lunar-21cm-array-wt-kaguya-tc/results/kaguya_tc_comparison_v1.csv (calculated in that study; this pilot only reads the table). The product is DTM_MAP_02_S42E135S45E138SC (published). At 750.00 m east and 250.00 m north, Kaguya records mean slope 6.958905 deg, RMS roughness 3.393049 m, and terrain access 0.415174 on 19,962 pixels (calculated). Its 5 deg slope score there is 0.000000 and its roughness score is 0.830348 (calculated). The mean slope is above the 5 deg assumption, so the slope score is zero and terrain access is half the roughness score after 6-decimal rounding (calculated). NAC at the same centre has mean slope 1.990372 deg, RMS roughness 1.241438 m, and terrain access 0.769927 (calculated). NAC minus Kaguya is -4.968533 deg in mean slope, -2.151611 m in roughness, and 0.354753 in 5 deg terrain access (calculated). The NAC slope baseline is 6.0 m on both stereographic axes (calculated). The Kaguya north-south baseline is 14.806323 m and the east-west baseline is 10.632810 m (calculated). At one decimal place the NAC baseline is 6.0 m and the Kaguya north-south baseline is 14.8 m (calculated). The Kaguya equatorial pixel is 7.403162 m (calculated), against the measured NAC posting of 3.0 m.

DEC-012 Variant A ranking of record is unchanged. The NAC access term is a second measurement inside the same 500 m disk definition. It stays beside the SLDEM2015 v3 access term. Variant A remains rank 1 PAULI, FoM 0.903041 (calculated, results/site_fom_v3.csv). This pilot does not rewrite results/site_fom_v3.csv, data/site_access_v3.csv, or docs/decision-log.md.

## Boulder-scale roughness and the resolution limit

The 3x3 residual is a high-pass of the posted elevations. It is a decameter-to-sub-decameter micro-topography proxy: the window is 9 m (calculated) and the posting is 3.0 m (measured). On the centred disk the RMS is 0.070279 m, the 99th percentile of the absolute residual is 0.289388 m, the maximum absolute residual is 1.431424 m, the fraction above 0.5 m is 0.001685, and the fraction above 1.0 m is 0.000069 (calculated). On the NAC-selected disk the RMS is 0.030981 m, the 99th percentile of the absolute residual is 0.121202 m, the maximum absolute residual is 0.675347 m, the fraction above 0.5 m is 0.000034, and the fraction above 1.0 m is 0.000000 (calculated).

| disk | count | rms_m | p99_abs_m | max_abs_m | frac_gt_0_5_m | frac_gt_1_0_m |
| --- | --- | --- | --- | --- | --- | --- |
| centred | 87253 | 0.070279 | 0.289388 | 1.431424 | 0.001685 | 0.000069 |
| nac_best | 87258 | 0.030981 | 0.121202 | 0.675347 | 0.000034 | 0.000000 |
| sldem_best | 87144 | 0.055696 | 0.202210 | 1.643121 | 0.000975 | 0.000138 |
| kaguya_best | 87266 | 0.041201 | 0.158854 | 1.431424 | 0.000241 | 0.000023 |

Every number in this table is calculated.

A 3.0 m/px stereo DEM (measured posting) with an intersection-error mean of 1.301538 m inside 1,500 m (1.30 m at two decimal places, calculated) cannot resolve individual 0.5–2.0 m landing-leg boulders (planning estimate). The high-pass residuals above are smoothness of the 9 m window (calculated). Intersection error is a ray-intersection discrepancy, not a direct measure of vertical accuracy. Meter-scale boulder certification requires NAC orthoimage shadow and albedo boulder counts at the camera ground sample distance, about 0.5–1.0 m/px (planning estimate) for a NAC digital raster graph, or a higher-resolution stereo or shape-from-shading model. Published NAC sampling is 0.5 m/px from a 50 km altitude (Robinson et al. 2010, Space Sci. Rev. 150, 81–124). The stage-5 orthoimage from this pilot is posted at 3.0 m/px on the DEM grid (measured).

## Caveats

The pilot uses one stereo pair, orbits 61514 and 61516 (published). The DEM posting is 3.0 m (measured) against the published 0.5 m/px NAC sampling from a 50 km altitude. LOLA control inside the match radius is 2,633 shots out of 6,425 quality-flag-0 rows (measured), sparse relative to the 3 m grid. The 1,500 m disk has 1,845 unposted grid locations on the eastern side of the raster (calculated). This pilot has no thermal model and no shadowing model. DEC-012 Variant A ranking of record is unchanged.

The mean LOLA residual over all 2,633 points increased from 6.85854 m to 7.52902 m after alignment, while the median decreased from 2.08519 m to 1.57916 m (measured). These LOLA residuals are in-sample. They are not an independent validation. The North-East-Down translation is the translation reported for the LOLA source. The stereo reference received the inverse transform (measured).

Intersection error is a ray-intersection discrepancy, not a direct measure of vertical accuracy.

The original driver log records 720 PROJ invalid-latitude messages and 7 GdalIO reprojection-failed messages (measured). Stages 3 and 4 still recorded completion times, so those messages did not stop the run (measured). Mosaicking the first observation, M1431899466 LE with RE, found no matching interest points and defaulted to a large search range, then completed (measured). The log records 2 such fallbacks, one for each observation, including M1431913497 (measured). spiceinit was invoked with web=yes 4 times (measured). A future run depends on the NASA SPICE web service.

## Regeneration

Offline regeneration reads data/pauli_nac_pilot_v1.csv, data/pauli_nac_manifest_v1.json, data/site_access_v3.csv, and results/site_fom_v3.csv. It does not open the network or the external DEM. The command is `python3 -m sim.pauli_nac_pilot --write-doc`. A fresh measurement from the GeoTIFFs uses the ASP environment and `python3 scripts/extract_pauli_nac_metrics.py`. That helper is not part of the offline regeneration.
