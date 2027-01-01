# Far-side site ranking refinement (v2)

This note records the Unnamed Small Crater check, fixed scoring anchors, three RF options, and unscored magnetic flags. DEC-003 adopted option (c). The DEC-003 ranking of record was `results/ranking_adopted.md`; it was superseded on 2026-12-31 by DEC-012 Variant A; see `docs/site-ranking-v3.md`. `sim.site_fom` still defaults to min-max scoring so the v1 table stays reproducible. FoM values are calculated and are not comparable across options. Tables are `results/ranking_adopted.md`, `results/outlier_check_v2.md`, and `results/rf_options_v2.md`.

The LCRT citation arXiv:2612.11828 is the NIAC Phase II report "Lunar Crater Radio Telescope (LCRT) on the Far-Side of the Moon" (Bandyopadhyay et al., dated 4 March 2023, posted 4 December 2026; a 350 m reflector in a 1.3 km crater, published), and the citation stands.

## Outlier check

The published coordinate stays 23.5 N, 181.1 E. The rendered page of arXiv:2404.03840v1, page 34, lists Unnamed Small Crater at longitude 181.1, latitude 23.5, type Crater. The ScienceDirect typeset table was not checked. Table 2 rows increase in longitude, so longitude 178.9 still sits after Von Kármán at 177.53 and stays consistent with that order. Longitude 1.1 would be the smallest longitude in the table, and that row is not first. A lower slope at an alternate coordinate does not establish a transcription error.

The search reuses the v1 east-north grid at 250 m (planning estimate). Node slope is precomputed once. Centers lie on a 1 km lattice (planning estimate) within 30 km (planning estimate): 2821 centers (calculated). The 3 km radius is a 6 km diameter, matching the FarView core of about 6 km in section 3.2 (published).

At the published point the 7 km footprint (2453 nodes) has mean slope 8.3103 deg and roughness 9.7795 m (calculated). Those figures match `data/candidate_sites_v1.csv`. The median 7 km mean on the lattice is 8.3576 deg, and the published mean is 0.0473 deg lower, so the steepness is shared with the neighborhood. The lowest 7 km mean within 5 km is 5.7187 deg at offset 5.000 km, bearing 180.0 deg, latitude 23.33511, longitude 181.10000, with roughness 9.2267 m. The lowest within 30 km is 3.6444 deg at offset 14.866 km, bearing 250.3 deg, latitude 23.33511, longitude 180.59655, with roughness 8.2114 m. That 3.6444 deg mean is still steeper than every other candidate's 7 km mean. The next steepest candidate is Crocco at 1.4603 deg (calculated).

The 3 km footprint (441 nodes) at the published point has mean slope 7.8879 deg and roughness 8.1271 m, 0.4224 deg below the 7 km mean. The lattice median is 8.0372 deg. The lowest 3 km mean within 5 km is 3.5932 deg at offset 2.000 km, bearing 0.0 deg, latitude 23.56596, longitude 181.10000, with roughness 7.5961 m. The lowest within 30 km is 2.2726 deg at offset 9.899 km, bearing 225.0 deg, latitude 23.26915, longitude 180.84828, with roughness 6.2851 m. That 2.2726 deg mean is still above Crocco's 7 km mean of 1.4603 deg.

Center elevation is −692.3 m (calculated). Inside the 7 km footprint the elevation runs from −694.6 m to 328.9 m, a relief of 1023.5 m. The center is 2.3 m above the footprint minimum. A straight line from that minimum to the maximum over 7 km would slope 8.32 deg, close to the mean slope of 8.3103 deg. Roughness of 9.7795 m means the surface is not that single plane. Annulus means are −556.3 m (0–3 km, 441 nodes), −151.7 m (3–7 km, 2012), 187.9 m (7–12 km, 4760), and 550.0 m (12–20 km, 12868). Each annulus mean is higher than the one inside it, and the center is lower than every annulus mean, which supports a depression. The 0–3 km mean is 136.1 m above the center, so the inner disk is not a flat floor at the center elevation. These elevations do not identify a rim or a cause.

Alternate 7 km footprints, calculated and not adopted: latitude sign flip (−23.5, 181.1) slope 7.9750 deg, roughness 8.8892 m; mirror across 180 (23.5, 178.9) 13.4457 deg, 13.0931 m; both (−23.5, 178.9) 8.1606 deg, 13.9674 m; longitude offset of 180 deg (23.5, 1.1) 15.5736 deg, 15.8378 m. Two alternates are below the published slope: the latitude sign flip at 7.9750 deg, and the sign flip combined with the mirror at 8.1606 deg. Both remain far above the other twelve candidates. The mirror across 180 and the 180 deg longitude offset are steeper.

## Fixed anchors

`rank_sites` takes an optional `anchors` argument. `None` keeps min-max scoring, which is the CLI default (`--scoring minmax`). `--scoring fixed` and `--anchors-json` score `clamp((x − worst) / (best − worst), 0, 1)`. Endpoints must be finite, and worst must differ from best. Omitted JSON keys keep the defaults.

Defaults, worst to best, are planning estimates:

- Mean slope, 5 deg to 0. Le Conte et al. 2023 (arXiv:2307.11616) section 7 describe Mare Ingenii's flat floor as under 5 deg, and section 6.1 uses 5 deg increments (published). Their 15 deg rover limit applies to local slopes on a 200 m scale, not to a footprint mean. FarView states no numeric slope limit.
- Roughness, 6 m to 0. One wavelength at 50 MHz is 6.0 m (calculated from 299792458 m/s). No published roughness threshold applies at the 1 km window. Le Conte's figure of under 20 m for low roughness is on a 200 m scale (published).
- RF proxy, 0 to 1, from theta 113.2 deg (ITU-R RA.479-5, published) to 180 deg. Linear grading is a planning choice.
- Access score, 0 to 1, from absolute latitude 90 deg to 0.

## RF options

Theta is recomputed from latitude and longitude. The minimum is Pauli at 121.7970 deg (calculated), 121.8 deg to one decimal and 6.797 deg inside the 115 deg boundary. Every candidate is inside that boundary.

- (a) graded. The four fixed anchors above. DEC-001 weights unchanged.
- (b) saturating. RF score = `clamp((theta − 113.2) / (115 − 113.2), 0, 1)`. The other three criteria use the fixed anchors. Weights unchanged. Theta 115 deg is 65 deg from the anti-Earth point (FARSIDE, arXiv:1911.08649, science traceability matrix: within 65 deg of anti-Earth, required to suppress Earth RFI by −80 dB, published). It equals FarView's requirement of at least 25 deg from the limb (90 + 25 = 115, calculated).
- (c) screened. Drop sites with theta below 115 deg, set the RF weight to 0, and renormalize. The remaining weights are 0.25/0.60, 0.15/0.60, and 0.20/0.60, which round to 0.4167, 0.2500, and 0.3333.

The saturating score is 1 at every site, the screen drops nobody, and (b) and (c) give the same order. On this set the FoM of (b) equals 0.40 plus 0.60 times the FoM of (c).

| site_id | magnetic_flag | v1 | v1_fom | a | a_fom | b | b_fom | c | c_fom |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| LACUS_LUXURIAE | not_identified | 1 | 0.915040 | 1 | 0.712840 | 8 | 0.830480 | 8 | 0.717467 |
| VAN_DE_GRAAFF | near_anomalies | 2 | 0.829664 | 2 | 0.687495 | 7 | 0.843455 | 7 | 0.739092 |
| KOHLSCHUTTER | not_identified | 3 | 0.823038 | 7 | 0.630798 | 9 | 0.806758 | 9 | 0.677929 |
| ISAEV | not_identified | 4 | 0.791119 | 3 | 0.672208 | 1 | 0.888408 | 1 | 0.814013 |
| MARE_MOSCOVIENSE | basin_anomaly | 5 | 0.713471 | 5 | 0.652268 | 2 | 0.884868 | 2 | 0.808113 |
| THOMSON_MARE_INGENII | on_anomaly_group | 6 | 0.711616 | 4 | 0.652722 | 4 | 0.863803 | 4 | 0.773004 |
| LEIBNITZ | basin_anomaly | 7 | 0.686947 | 6 | 0.638973 | 5 | 0.853413 | 5 | 0.755688 |
| TSIOLKOVSKY | not_identified | 8 | 0.572729 | 8 | 0.554990 | 3 | 0.881750 | 3 | 0.802917 |
| UNNAMED_SMALL_CRATER | not_identified | 9 | 0.501118 | 12 | 0.406900 | 13 | 0.547780 | 13 | 0.246300 |
| VON_KARMAN | not_identified | 10 | 0.500244 | 9 | 0.525540 | 10 | 0.800700 | 10 | 0.667833 |
| SOUTHERN_APOLLO | not_identified | 11 | 0.467449 | 11 | 0.458663 | 11 | 0.740063 | 11 | 0.566771 |
| PAULI | not_identified | 12 | 0.416764 | 10 | 0.504433 | 6 | 0.852953 | 6 | 0.754921 |
| CROCCO | not_identified | 13 | 0.358222 | 13 | 0.392740 | 12 | 0.713660 | 12 | 0.522767 |

Top six, with FoM. v1: Lacus Luxuriae 0.915040, van de Graaff 0.829664, Kohlschütter 0.823038, Isaev 0.791119, Mare Moscoviense 0.713471, Thomson–Mare Ingenii 0.711616. Option (a): Lacus Luxuriae 0.712840, van de Graaff 0.687495, Isaev 0.672208, Thomson–Mare Ingenii 0.652722, Mare Moscoviense 0.652268, Leibnitz 0.638973. Options (b) and (c), same order: Isaev 0.888408 and 0.814013, Mare Moscoviense 0.884868 and 0.808113, Tsiolkovsky 0.881750 and 0.802917, Thomson–Mare Ingenii 0.863803 and 0.773004, Leibnitz 0.853413 and 0.755688, Pauli 0.852953 and 0.754921.

Spearman rank correlation (calculated): v1 with (a) 0.901099; v1 with (b) 0.412088; v1 with (c) 0.412088; (a) with (b) 0.626374; (b) with (c) 1.000000.

## What the shielding literature supports

Bassett et al. 2020 (arXiv:2003.03468) report RFI about 10 dB above the galaxy and a galaxy temperature of about 75,000 K at 17 MHz (published). A 15 mK RFI limit, driven by DAPPER, requires 77.0 dB, and they adopt −80 dB (published). The simulations are FDTD at 5–100 kHz and are extrapolated. Table 2 surface full widths at −80 dB are 135.7 deg at 100 kHz, 162.6 deg at 1 MHz, 172.1 deg at 10 MHz, and 175.4 deg at 100 MHz (published). Attenuation increases with frequency and with depth into the farside. The interpolation covers −90 to −50 dB, and only the −80 dB widths are tabulated. Topography is under 5 dB and libration is a few degrees. They conclude that a large portion of the farside is sufficiently shielded, and they warn that circumlunar satellites may add leakage.

Applying that formula at 5 MHz, with a galaxy temperature of 5,000 K times 10^2.5, gives 90.2 dB against the 15 mK limit (calculated here; this is not a Bassett result). No tabulated width at −90 dB is available. The same formula returns 77.0 dB at 17 MHz for a 75,000 K galaxy (calculated), which matches the published 77.0 dB figure. Bassett's 1 MHz full width of 162.6 deg corresponds to theta 98.7 deg (calculated), so 115 deg is conservative at MHz frequencies.

FARSIDE spans 100 kHz to 40 MHz, so its 65 deg criterion covers lower frequencies than the 5–50 MHz band used here. Section 4.3 (The Lunar Environment) separately limits absolute latitude and longitude offset from the anti-Earth meridian to 60 deg (published). All 13 candidates pass both limits: the largest absolute latitude is 46.9 deg and the largest longitude offset from 180 deg is 51.2 deg (calculated). Elsewhere FARSIDE describes attenuation above 100 dB on the farside as a property, not as a requirement. Le Conte et al. place the start of the −80 dB zone at ±108 deg longitude after geometry, diffraction, and libration, and their figure of merit has no RF term (published). Ashe et al. 2026 (arXiv:2607.24527) model RFI from planned lunar satellites and predict increasing contamination as that population grows (published).

None of the reviewed sources states a requirement beyond −80 dB or quantifies a benefit of deeper shielding at 5–50 MHz.

## Sensitivity

Each range covers the scenarios for that option, including the base case. Slope worst-anchors of 2, 3, 8, and 15 deg keep the best anchor at 0. 8 deg is the LARAF screen in Chen et al. 2024 (arXiv:2403.16409) section 3.7: slope under 8 deg in patches larger than 10 km by 10 km (published). 15 deg is the Le Conte rover limit (published). 2 and 3 deg are planning estimates. Roughness worst-anchors of 3, 12, and 20 m keep the best anchor at 0. 20 m is Le Conte's 200 m-scale figure (published). 3 and 12 m, and the tight pair (2.5 deg, 3 m) and the loose pair (10 deg, 12 m), are planning estimates. The access worst-anchor is the access score at absolute latitude 60 deg (FARSIDE section 4.3 (The Lunar Environment), published). Setting the access weight to 0 is a diagnostic. Saturation angles of 130, 140, and 150 deg are planning estimates with no literature basis.

Option (a), base top six. Lacus Luxuriae stays rank 1 to 3 and is first in every scenario except the tight terrain pair, where Isaev is first and Lacus Luxuriae is third. Kohlschütter enters the top three only on the loose terrain pair. Leibnitz leaves the top six (rank 7).

| site_id | base_rank | min_rank | max_rank |
| --- | --- | --- | --- |
| LACUS_LUXURIAE | 1 | 1 | 3 |
| VAN_DE_GRAAFF | 2 | 2 | 5 |
| ISAEV | 3 | 1 | 6 |
| THOMSON_MARE_INGENII | 4 | 3 | 5 |
| MARE_MOSCOVIENSE | 5 | 2 | 6 |
| LEIBNITZ | 6 | 4 | 7 |

Across the base case and all ten anchor scenarios, Isaev, Mare Moscoviense, and Tsiolkovsky hold the top three places (calculated). Their order changes: tighter terrain anchors favor Mare Moscoviense, looser ones favor Isaev. In the base case the three span 0.011 in FoM (calculated), so treat them as one leading group. The ranges below include the access_weight_0 diagnostic, which replaces that group with Pauli, Mare Moscoviense, and Thomson–Mare Ingenii and accounts for the widest excursions.

| site_id | base_rank | min_rank | max_rank |
| --- | --- | --- | --- |
| ISAEV | 1 | 1 | 6 |
| MARE_MOSCOVIENSE | 2 | 1 | 3 |
| TSIOLKOVSKY | 3 | 2 | 5 |
| THOMSON_MARE_INGENII | 4 | 3 | 5 |
| LEIBNITZ | 5 | 4 | 8 |
| PAULI | 6 | 1 | 9 |

Option (b) changes only the saturation angle. At 130 deg and at 140 deg, Isaev and Mare Moscoviense stay first and second, and Thomson–Mare Ingenii replaces Tsiolkovsky in third (Tsiolkovsky theta is 125.432253 deg, calculated). At 150 deg, van de Graaff (FoM 0.843455) and Lacus Luxuriae (FoM 0.830480) take first and second, and Isaev is third (FoM 0.822024). Across the four scenarios Tsiolkovsky ranges from rank 3 to 9 and Pauli from rank 6 to 12. Mare Moscoviense ranges from 2 to 7, Thomson–Mare Ingenii from 3 to 5, and Leibnitz from 4 to 6. Isaev ranges from 1 to 3.

## Magnetic flags

Flags are qualitative, basin-scale, and unscored. No field map was sampled at the footprints. For `basin_anomaly`, the offset from the footprint is unresolved. `not_identified` means the site is not named in the reviewed passages. It is not a measurement of zero field. Several southern sites lie in or near the South Pole–Aitken region. FarView section 3.2 says the site should ideally be free of magnetic anomalies (published).

- `on_anomaly_group`: Thomson–Mare Ingenii. Hood, Torres, Oliveira, Wieczorek & Stewart 2021, JGR Planets 126, e2020JE006667, https://doi.org/10.1029/2020JE006667, section 3: the Imbrium-antipode group centered on Mare Ingenii (group center near 165E, 30S) is the most magnetic region on the Moon, and four anomalies exceed 8 nT smoothed at 30 km altitude (published).
- `near_anomalies`: van de Graaff. The same source places anomalies near van de Graaff and Aitken on the northern edge of that group (published).
- `basin_anomaly`: Mare Moscoviense. Hood 2011, Icarus 211, 1109–1128, https://doi.org/10.1016/j.icarus.2010.08.012, reports a main anomaly near the basin center. Hood, Oliveira, Andrews-Hanna, Wieczorek & Stewart 2021, JGR Planets 126, e2020JE006668, https://doi.org/10.1029/2020JE006668, report an intrinsic internal anomaly (published).
- `basin_anomaly`: Leibnitz. The section 2 table in e2020JE006668 lists Leibnitz (179E, 38S, 245 km) with internal anomalies Yes and intrinsic origin ? (published).
- `not_identified`: Lacus Luxuriae, Kohlschütter, Isaev, Tsiolkovsky, Unnamed Small Crater, Von Kármán, Southern Apollo, Pauli, and Crocco.

The rows are in `data/magnetic_flags_v2.csv`.

## Decision

DEC-003 adopted option (c). The reviewed sources treat shielding as a threshold. The 115 deg boundary is conservative for MHz frequencies, and the nearest candidate is 6.8 deg inside it. Grading the RF proxy counts latitude again through the access score. On this set, option (b) gives the same order. Revisit the choice if a −90 dB requirement, or a stricter one, is adopted, or if cislunar emitters are modeled. The RF weight is 0 and the other weights renormalize. Under (c) the access score, a planning estimate, carries one third of the weight (calculated), and the leading group depends on it. The adopted table is `results/ranking_adopted.md`. `sim.site_fom` keeps min-max scoring so the v1 ranking stays reproducible. The published outlier coordinate stays in the candidate file.

## Reproduction

```bash
python3 -m sim.adopted_ranking
python3 -m sim.outlier_check
python3 -m sim.rf_options
.venv/bin/pytest -q
```

`sim.outlier_check` reads cached SLDEM2015 windows under `data/raw/` (gitignored) and requests any missing byte ranges. Fixed-anchor scoring is optional and is not the default:

```bash
python3 -m sim.site_fom --input data/candidate_sites_v1.csv --scoring fixed
```
