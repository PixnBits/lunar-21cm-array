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
