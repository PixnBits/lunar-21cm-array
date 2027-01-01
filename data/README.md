# Data

## `sample_sites_placeholder.csv`

Five synthetic rows (`PLACEHOLDER_SITE_A` through `PLACEHOLDER_SITE_E`) used as fixtures for the site Figure-of-Merit ranking tool and its tests.

These rows are fabricated test inputs. They are not measured products and not proposed landing sites. FoM values computed from this file are relative ranks among the five rows (calculated).

## `candidate_sources_v1.csv`

The 13 FarView Table 2 sites selected for the v1 ranking. Coordinates are published. Every row cites Polidan et al. (2024) and the arXiv table used for transcription. Selection, spellings, and exclusions are in [`docs/site-candidates-v1.md`](../docs/site-candidates-v1.md).

## `candidate_sites_v1.csv`

FoM input for those sites. `lat_deg` and `lon_deg` are the published coordinates. `mean_slope_deg`, `roughness_m`, and `rf_quiet_proxy` are calculated. `starship_access_score` is a planning estimate. The adopted ranking reads this file.

## `footprint_check_v1.csv`

The same columns at footprint radii of 5 km and 10 km. The radii are planning estimates. The slope and roughness values are calculated. `sim.sensitivity` uses this file for the footprint scenarios.

## `extraction_manifest_v1.json`

Product identity, extraction parameters, the Chang'e-4 elevation check, per-site window bounds and SHA-256, and the two Pearson correlations. The file has no timestamps.

Elevation windows downloaded by `sim.extract_sites` are cached under `data/raw/` and are not part of the source tree. The full SLDEM2015 image is not stored.

## `magnetic_flags_v2.csv`

Unscored qualitative flags for the same 13 sites. A flag is a published basin-scale description, not a field sampled on the footprint. The adopted ranking copies `magnetic_flag` and does not score it. `not_identified` does not establish a weak field. The v2 note is [`docs/site-ranking-v2.md`](../docs/site-ranking-v2.md).

## `site_access_v3.csv`

Terrain access for the same 13 sites, calculated from SLDEM2015 512 px/deg windows. Variant A and variant B share the best 500 m patch inside 1 km, the DEC-005 maximum baseline (calculated), on a 250 m lattice (assumption). The 500 m disk and the 5 deg slope limit are assumptions. The 10 deg sweep limit is an assumption. The 15 deg slope figure and the 20 m roughness limit are planning estimates, not a Starship specification. The 20 m limit is applied to the 1000 m disk; that scale mismatch is an assumption. Fractions at 5, 10, and 15 deg are reported and are not in the score. The centred 500 m disk is kept for comparison. A 5 km search on a 500 m lattice is a reported diagnostic (both assumptions) and is not ranked. That 250 m lattice is not a subset of the 500 m lattice, so the diagnostic score can fall below the 1 km score. DEC-012 accepts Variant A (terrain-only access) as the ranking of record. Variant B stays a sensitivity case. The access term measures whether the ~60 m pixels (one pixel 59.2253 m at the equator, calculated) inside the disk are tilted and planar. It does not certify a boulder-free landing. The note is [`docs/site-ranking-v3.md`](../docs/site-ranking-v3.md).

## `magnetic_samples_v3.csv`

Bilinear total intensity from JAXA/PDS product MA_GDOP_001 at each candidate. The grid is at 30 km altitude. `b_sigma_nt` is 999.00 where the label says the error was not estimated. The ranking of record reports the column at weight 0 and does not score it.

## `extraction_manifest_v3.json`

PDS tile identity, the Chang'e-4 elevation check, the byte ranges and SHA-256 of each 512 px/deg window, and the JAXA magnetic product URL and SHA-256. The windows and the magnetic grid stay in `data/raw/` and are not part of the source tree. The file has no timestamps other than the retrieval date of this study.
