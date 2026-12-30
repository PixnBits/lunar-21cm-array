# Far-side candidate sites (v1)

DEC-003 accepted option (c). The adopted ranking is [../results/ranking_adopted.md](../results/ranking_adopted.md). The v2 note is [site-ranking-v2.md](site-ranking-v2.md).

This note records the sourced 13-site ranking for the Phase-1 site Figure of Merit. Coordinates are published. Slope, roughness, the RF proxy, and FoM are calculated. `starship_access_score` is a planning estimate. Scores are relative to this set.

The ranking table is `results/ranking_v1.md`. The sensitivity table is `results/sensitivity_v1.md`. The extract manifest is `data/extraction_manifest_v1.json`.

## Selection

The coordinate source is Polidan et al. (2024), FarView, Advances in Space Research 74, 528–546, https://doi.org/10.1016/j.asr.2024.04.008. Coordinates are transcribed from Table 2 of https://arxiv.org/abs/2404.03840 (v1, page 34). Longitude is degrees east, 0–360.

The set is every Table 2 site that meets all FarView criteria other than surface aluminum abundance. Aluminum is a FarView ISRU constraint. DEC-001 uses Earth-built units. The set is the 8 First Tier sites plus the 5 Second Tier sites whose only shortfall is lower-than-desired aluminum (published). Three Second Tier sites with higher-than-desired crater abundance are excluded (published): the unnamed crater southeast of Von Kármán, Daedalus, and Engelhardt B.

Published spellings are kept in the source table, including Kohlschütter and Von Kármán. Prose in this note uses "Mare Moscoviense" for `MARE_MOSCOVIENSE`.

| site_id | source_name | tier | lat_deg | lon_deg |
| --- | --- | --- | --- | --- |
| PAULI | Pauli | 1 | -44.1 | 137.2 |
| ISAEV | Isaev | 1 | -17.5 | 147.9 |
| CROCCO | Crocco | 1 | -46.9 | 150.3 |
| KOHLSCHUTTER | Kohlschütter | 1 | 13.8 | 153.8 |
| VAN_DE_GRAAFF | van de Graaff | 1 | -25.3 | 173.6 |
| LACUS_LUXURIAE | Lacus Luxuriae | 1 | 19.1 | 175.3 |
| VON_KARMAN | Von Kármán | 1 | -45.9 | 177.53 |
| UNNAMED_SMALL_CRATER | Unnamed Small Crater | 1 | 23.5 | 181.1 |
| TSIOLKOVSKY | Tsiolkovsky | 2 | -22.3 | 128.8 |
| MARE_MOSCOVIENSE | Mare Muscoviense | 2 | 27.7 | 151.6 |
| THOMSON_MARE_INGENII | Thomson/Mare Ingenii | 2 | -33.2 | 167.4 |
| LEIBNITZ | Leibnitz | 2 | -35.8 | 179.1 |
| SOUTHERN_APOLLO | Southern Apollo | 2 | -41.7 | 204.0 |

Coordinates in the table are published. Tier is the FarView tier (published).

## Elevation product

Both terrain metrics come from one product: `SLDEM2015_128_60S_60N_000_360_FLOAT`, version V2.0, dataset `LRO-L-LOLA-4-GDR-V1.0`.

Image: https://pds-geosciences.wustl.edu/lro/lro-l-lola-3-rdr-v1/lrolol_1xxx/data/sldem2015/global/float_img/sldem2015_128_60s_60n_000_360_float.img

Label: the same name with `.lbl`.

Reference: Barker et al. (2016), "A new lunar digital elevation model from the Lunar Orbiter Laser Altimeter and SELENE Terrain Camera", Icarus 273, 346–355, https://doi.org/10.1016/j.icarus.2015.07.039. The model combines LOLA altimetry with Kaguya SELENE Terrain Camera data.

The image is 15360 lines by 46080 samples, little-endian float32, and 2,831,155,200 bytes (product label). Samples are kilometers of height relative to a radius of 1737.4 km (product label). Elevation in meters is that relative height times 1000. The label `OFFSET` of 1737.4 km (product label) is the reference radius used for planetary radius. The terrain metrics use relative height.

The grid is simple cylindrical and pixel-registered, at 128 pixels per degree, from 60°S to 60°N and 0° to 360°E (product label). A pixel center at 0-based row `r` and column `c` is

```
lat = 60 − (r + 0.5) / 128
lon = (c + 0.5) / 128
```

`MAP_SCALE` is 0.236901 km/pixel (product label), which is 236.9 m/pixel at the equator (calculated). The product description states a resolution of ~60 meters at the equator (product label). That figure disagrees with `MAP_SCALE`. This work uses `MAP_SCALE`.

The full image is not downloaded. `sim.extract_sites` requests only the rows and columns needed around each site, covering the 10 km check radius (planning estimate), the slope and roughness stencil, and a one-pixel margin. Each request is an HTTP Range request and must return status 206. Windows are cached under `data/raw/`. The 13 site windows plus the Chang'e-4 window total 532,720 bytes (calculated).

This product was chosen because one gap-free grid supplies both metrics at a fixed baseline, at the same 128 pixels per degree (product label) FarView used for its DEM simulation. The LDSM_16/LDRM_16 pair was examined first and had coverage gaps, as low as 39 of 53 pixels (calculated) in a 7 km footprint (planning estimate). The product choice was changed before any ranking was computed.

## Terrain method

The method is the same at every site.

A local east-north grid is centered on the published coordinate with a spacing of 250 m (planning estimate). Node `(x, y)` in meters maps to

```
lat = lat0 + degrees(y / R)
lon = lon0 + degrees(x / (R * cos(lat0)))
```

with `R = 1,737,400` m (product label, expressed in meters). Elevation in meters is bilinear interpolation between pixel centers.

The footprint is the set of nodes with `hypot(x, y) <= 7000` m (planning estimate). The 7 km radius is a 14 km diameter (calculated), matching the outer diameter drawn in FarView Figure 5 (planning estimate). FarView section 3.2 describes the array as extending out to 14 km from the center (published). The same metrics are also computed at 5 km and 10 km (planning-estimate radii) and stored in `data/footprint_check_v1.csv`.

Node counts are identical at every site because the grid is metric: 1,257 nodes at 5 km, 2,453 nodes at 7 km, and 5,025 nodes at 10 km (calculated).

`mean_slope_deg` at a footprint node is the central difference

```
gx = (z(x + 250) − z(x − 250)) / 500
gy = (z(y + 250) − z(y − 250)) / 500
slope = degrees(atan(hypot(gx, gy)))
```

The baseline is 500 m (planning estimate). The site value is the unweighted mean over the footprint nodes.

`roughness_m` at a footprint node is the RMS of the 25 residuals after a least-squares plane is removed from the centered 5 by 5 node window. The window spans 1000 m (planning estimate). The RMS divides by 25. The site value is the unweighted mean over the footprint nodes. Le Conte, Elvis, and Gläser (2023), section 4.3, https://doi.org/10.1093/rasti/rzad022 and https://arxiv.org/abs/2307.11616, define roughness as the RMS deviation from a fitted plane and describe roving-window analysis as an alternative. The 250 m spacing and the 5 by 5 window are planning estimates.

Any non-finite sample, or any sample outside the label range of −8.717 km to 10.778 km (product label), aborts the extract.

### Chang'e-4 check

The extract samples SLDEM2015 at the Chang'e-4 lander, 45.4561°S, 177.5885°E (published), and requires the elevation to lie within 100 m (planning estimate) of the published −5927 m (https://www.lroc.asu.edu/images/1100). The sampled elevation is −5926.74 m (calculated). The difference from −5927 m is 0.26 m (calculated). The value is recorded in the manifest.

The lander is 13.52 km from the published Von Kármán coordinate (calculated; the haversine at R = 1737.4 km is 13.517 km before rounding to 0.01 km). That distance is outside the 10 km site window (planning estimate), so the check uses its own window. The proximity is context for the elevation check. It is not a scored term.

## RF proxy

`theta` is the great-circle angle from the mean sub-Earth point:

```
theta = degrees(acos(cos(lat) * cos(lon)))
```

```
rf_quiet_proxy = clamp((theta − 113.2) / (180 − 113.2), 0, 1)
```

113.2 degrees is 90 + 23.2, the Shielded Zone of the Moon boundary in ITU-R RA.479-5 (published), https://www.itu.int/rec/R-REC-RA.479/. An extract aborts if any candidate has theta at or below 113.2 degrees.

On this set every site is inside the zone (calculated). The minimum is Pauli at 121.7970 degrees, proxy 0.1287 (calculated). The maximum is Lacus Luxuriae at 160.3512 degrees, proxy 0.7059 (calculated).

Bassett et al. (2020), https://doi.org/10.1016/j.asr.2020.05.050 and https://arxiv.org/abs/2003.03468, report simulations up to 100 kHz and an extrapolated −80 dB quiet-region full width at the surface of 172.1 ± 0.6 degrees at 10 MHz and 135.7 degrees at 100 kHz (calculated in that source). Libration shifts the region by a few degrees, and topographic effects are on the order of a few dB (reported in that source). FarView requires sites at least 25 degrees from the limb (published). FARSIDE (Burns et al. 2019, https://arxiv.org/abs/1911.08649) requires a location within 65 degrees of the anti-Earth point for −80 dB (published). Every site in this set lies inside that 65 degree cap: the angular distance from the anti-Earth point, 180 − theta, runs from 19.649 degrees at Lacus Luxuriae to 58.203 degrees at Pauli (calculated).

## Access score

```
starship_access_score = 1 − |lat_deg| / 90
```

This is a planning estimate. It is not a SpaceX specification. No public Starship far-side landing or site-access specification was found on https://www.spacex.com/humanspaceflight/moon (checked 2026-12-29) or in the Starship Users Guide, Revision 1.0 (2020), https://web.mit.edu/2.70/Reading%20Materials/SpaceX%20%20Starship_users_guide_v1.pdf.

The rationale follows Garn et al. (2008), "NASA's Planned Return to the Moon: Global Access and Anytime Return Requirement Implications on the Lunar Orbit Insertion Burns", https://ntrs.nasa.gov/api/citations/20080034478/downloads/20080034478.pdf: equatorial regions are easier for direct transfers into low lunar orbit, and sites off the equator and the poles drift from the initial orbit plane. That analysis is a crewed architecture with return constraints. A different staging orbit could reverse the preference.

Latitude also enters the RF proxy, so the two scores move together. Their Pearson correlation on the 13 four-decimal values in `data/candidate_sites_v1.csv` is 0.6665 (calculated; the manifest stores 0.6664635416).

## Ranking

Default weights are the DEC-001 planning estimates: RF proxy 0.40, mean slope 0.25, roughness 0.15, access 0.20. FoM is the min-max weighted sum from `sim.site_fom` (calculated). Lower slope and lower roughness score higher.

Coordinates below are published. Slope, roughness, RF proxy, and FoM are calculated. The access score is a planning estimate.

| rank | site_id | fom | lat_deg | lon_deg | mean_slope_deg | roughness_m | rf_quiet_proxy | starship_access_score |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | LACUS_LUXURIAE | 0.915040 | 19.1 | 175.3 | 0.9152 | 3.2528 | 0.7059 | 0.7878 |
| 2 | VAN_DE_GRAAFF | 0.829664 | -25.3 | 173.6 | 0.8258 | 2.3614 | 0.6101 | 0.7189 |
| 3 | KOHLSCHUTTER | 0.823038 | 13.8 | 153.8 | 1.4426 | 3.6181 | 0.5601 | 0.8467 |
| 4 | ISAEV | 0.791119 | -17.5 | 147.9 | 0.6279 | 1.6527 | 0.4595 | 0.8056 |
| 5 | MARE_MOSCOVIENSE | 0.713471 | 27.7 | 151.6 | 0.3528 | 1.4373 | 0.4185 | 0.6922 |
| 6 | THOMSON_MARE_INGENII | 0.711616 | -33.2 | 167.4 | 0.4344 | 1.6279 | 0.4723 | 0.6311 |
| 7 | LEIBNITZ | 0.686947 | -35.8 | 179.1 | 0.4636 | 1.7539 | 0.4639 | 0.6022 |
| 8 | TSIOLKOVSKY | 0.572729 | -22.3 | 128.8 | 0.4580 | 1.8316 | 0.1831 | 0.7522 |
| 9 | UNNAMED_SMALL_CRATER | 0.501118 | 23.5 | 181.1 | 8.3103 | 9.7795 | 0.6478 | 0.7389 |
| 10 | VON_KARMAN | 0.500244 | -45.9 | 177.53 | 0.6754 | 2.5412 | 0.3121 | 0.4900 |
| 11 | SOUTHERN_APOLLO | 0.467449 | -41.7 | 204.0 | 1.1640 | 4.3631 | 0.2965 | 0.5367 |
| 12 | PAULI | 0.416764 | -44.1 | 137.2 | 0.3575 | 1.2469 | 0.1287 | 0.5100 |
| 13 | CROCCO | 0.358222 | -46.9 | 150.3 | 1.4603 | 4.3642 | 0.1977 | 0.4789 |

Lacus Luxuriae ranks first (calculated). It has the highest RF proxy in the set and moderate terrain. Pauli has the lowest roughness, 1.2469 m (calculated), and a mean slope of 0.3575 degrees (calculated), and it ranks 12th (calculated) because its RF proxy is the lowest in the set. Mare Moscoviense has the lowest mean slope, 0.3528 degrees (calculated). Unnamed Small Crater has the steepest footprint, 8.3103 degrees and 9.7795 m (calculated), and ranks 9th (calculated).

Slope and roughness are strongly correlated: Pearson r between `mean_slope_deg` and `roughness_m` is 0.9474 (calculated; the manifest stores 0.9473897677).

## Sensitivity

Each scenario is ranked again with `sim.site_fom`. A stated +0.10 or −0.10 is applied to the default weight before the four weights are renormalized. FoM values are min-max normalized inside each scenario (calculated) and are not comparable across scenarios. Spearman correlation is the Pearson correlation of rank positions on the sites present in both that scenario and the baseline (calculated). `first_tier_only` ranks eight sites (calculated), and `exclude_terrain_outlier` ranks twelve (calculated), so those ranks sit on a shorter list than the 13-site scenarios. The rank range for a site uses every scenario that includes it (calculated).

Shifts of ±0.10 leave Lacus Luxuriae in rank 1 (calculated). The lowest Spearman correlation among those eight scenarios is 0.961538, for `rf_quiet_proxy_minus_0.10` (calculated).

Setting the RF weight to zero moves the top of the list to Isaev, Tsiolkovsky, and Kohlschütter (calculated). Lacus Luxuriae falls to rank 4 (calculated). Spearman correlation with the baseline is 0.730769 (calculated). Inverting the access score, a planning-estimate stress test, gives the lowest correlation in the suite, 0.659341 (calculated). Lacus Luxuriae stays first, and Leibnitz rises to third (calculated). Equal weights keep Lacus Luxuriae first and place Isaev second (Spearman 0.917582, calculated).

The 5 km footprint keeps Lacus Luxuriae first and exchanges van de Graaff and Kohlschütter (Spearman 0.983516, calculated). The 10 km footprint keeps the first two places and places Isaev third (Spearman 0.994505, calculated). On the eight First Tier sites alone, the order matches their baseline order (Spearman 1, calculated).

`exclude_terrain_outlier` keeps the default weights and drops Unnamed Small Crater. It is a post hoc diagnostic: that site's mean slope, 8.31 degrees (calculated), is far above the other twelve, which reach at most 1.46 degrees (calculated), so min-max normalization compresses terrain differences among them. The cause of the high slope has not been investigated. On the remaining twelve sites the top three are Lacus Luxuriae, Isaev, and Mare Moscoviense (FoM 0.744498, 0.725270, and 0.707657, calculated). Spearman correlation with the baseline on the twelve common sites is 0.874126 (calculated). Kohlschütter moves from rank 3 to rank 7 (calculated).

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

Ranks in this table are calculated. `n_scenarios` counts the scenarios that include the site.

## Limitations

The RF proxy is a linear function of angle. It is not an attenuation in dB. It has no frequency dependence, and it does not include libration, topography, the lunar ionosphere, or emitters in cislunar space, at Sun-Earth L2, or on the surface. ITU-R RA.479-5 notes those emitters. Every candidate lies well inside the 10 MHz quiet region reported by Bassett et al., so min-max normalization amplifies differences that may be physically small.

The access score is a planning estimate, not a SpaceX specification. The Garn et al. analysis is a crewed architecture with return constraints. A different staging orbit could reverse the latitude preference. The access score and the RF proxy are correlated, as reported above.

The footprint is fixed at the published coordinate. There is no local search for a smoother patch. Published coordinates are mostly given to 0.1 degree, about 3 km on this radius (calculated: 0.1 × π/180 × 1737.4 km). The candidate list inherits the FarView screen. This ranking does not assess magnetic anomalies, subsurface structure, the local horizon, or the galactic foreground.

The Chang'e-4 lander proximity to `VON_KARMAN` is recorded for context and is not scored.

The 500 m slope baseline and the 1 km roughness window (planning estimates) do not resolve lander-scale hazards. Slope and roughness are strongly correlated; the Pearson correlation on this set is 0.9474 (calculated). The elevation product blends stereo-derived topography with altimetry, and resampling smooths terrain.

## Sources not used for coordinates

These sources were considered and are not the coordinate list:

- Le Conte, Elvis, and Gläser (2023), https://doi.org/10.1093/rasti/rzad022 and https://arxiv.org/abs/2307.11616, tabulate eight large sites for a 200 km baseline interferometer (published), at feature centers, and two of them (Tsiolkovsky, Daedalus) each contain a mountainous feature on the crater floor. Section 4.3 of that paper is used for the roughness definition above.
- FARSIDE (Burns et al. 2019, https://arxiv.org/abs/1911.08649) gives a regional constraint, not a site list.
- LuSEE-Night (Bale et al. 2023, https://arxiv.org/abs/2301.10345) is a single-lander pathfinder with a 100 m landing ellipse (published).
- LCRT (Bandyopadhyay et al., https://arxiv.org/abs/2612.11828) places a dish in a 1.3 km crater (published).
- A 2025 FarView abstract, https://baas.aas.org/pub/2025n2i461p02, mentions 17 candidate sites (published) and does not list them.

## Reproduction

From the repository root:

```bash
python3 -m sim.extract_sites --cache-dir data/raw
python3 -m sim.sensitivity
python3 -m sim.extract_sites --ranking-only
.venv/bin/pytest -q
```

The first command uses the network only for windows that are not already cached, and it requires HTTP 206 on each range request. `--ranking-only` and `sim.sensitivity` read the CSV outputs only. The tests are offline.
