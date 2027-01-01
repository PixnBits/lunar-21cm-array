# lunar-21cm-array

Phase-1 ground program for a modular, pathfinder-first lunar far-side 21 cm array. The science target is the redshifted 21 cm signal from the Cosmic Dark Ages (measured rest-frame HI transition). Architecture and program decisions are recorded in [`docs/decision-log.md`](docs/decision-log.md).

The funding brief is [`docs/phase1-program-v1.md`](docs/phase1-program-v1.md). It gathers DEC-001 through DEC-010 and records DEC-011 (accepted 2026-12-31, reliance gated) and DEC-012 (accepted 2026-12-31, Variant A). Regenerate its ledger with `python3 -m sim.phase1_summary`.

DEC-003 in [`results/ranking_adopted.md`](results/ranking_adopted.md) (accepted 2026-12-29) keeps a site when theta from the sub-Earth point satisfies theta + 1e-6 deg >= 115, and it scores slope, roughness, and access on fixed anchors. DEC-012 supersedes that ranking of record. The method (RF screen, fixed anchors, and weights) is otherwise unchanged. The v1 min-max ranking in [`results/ranking_v1.md`](results/ranking_v1.md) is retained for reproducibility. The decision record is [`docs/site-ranking-v2.md`](docs/site-ranking-v2.md). Candidate provenance is [`docs/site-candidates-v1.md`](docs/site-candidates-v1.md).

The ranking of record is Variant A of the terrain-access study [`results/site_fom_v3.md`](results/site_fom_v3.md) (DEC-012, accepted 2026-12-31, Variant A). Variant B (0.5 latitude proxy plus 0.5 terrain access) stays a sensitivity case. Both use the best 500 m patch inside the DEC-005 1 km maximum baseline on SLDEM2015 at 512 px/deg. The centred 500 m disk stays for comparison, and a 5 km search is reported as a diagnostic. The access term measures whether the ~60 m pixels (one pixel 59.2253 m at the equator, calculated) inside the disk are tilted and planar. It does not certify a boulder-free landing. A 30 km magnetic sample is reported at weight 0. DEC-003 in [`results/ranking_adopted.md`](results/ranking_adopted.md) remains computable and is the superseded ranking. Regenerate with `python3 -m sim.site_fom_v3`.

The lunar-night power trade study is [`docs/night-power-trade-v1.md`](docs/night-power-trade-v1.md) (DEC-004 accepted, 2026-12-29).

The pathfinder reference design is [`docs/pathfinder-reference-v1.md`](docs/pathfinder-reference-v1.md) (DEC-005 Accepted (2026-12-29), decision point). It compares 16-, 32-, and 64-element layouts and adopts P32, a 24-element wired core on a 6 by 4 grid at 17 m plus 8 wireless halo elements (planning estimates), as the Phase-1 reference. P16 and P64 remain computable alternatives, recorded in [issue #4](https://github.com/PixnBits/lunar-21cm-array/issues/4). Dark Ages power-spectrum detection is out of scope. Regenerate the tables with `python3 -m sim.pathfinder_ref`.

The halo data-link trade is [`docs/halo-link-v1.md`](docs/halo-link-v1.md) (DEC-006 Accepted (2026-12-29), decision point). For the P32 halo it adopts a free-space optical link that returns duty-cycled raw or channelized voltage snapshots to the wired core, with correlation performed centrally at the core. The alternatives stay computable. Regenerate the tables with `python3 -m sim.halo_link`.

The element self-interference emissions and shielding budget is [`docs/emissions-budget-v1.md`](docs/emissions-budget-v1.md) (DEC-007 Accepted (2026-12-29), decision point). The allowed emission at each antenna is the stricter of 15 mK and the per-element radiometer, and the enclosure-plus-filter attenuation is computed against the MIL-STD-461G RE102 reference levels. The requirement applies to every element and every link option. Regenerate the tables with `python3 -m sim.emissions_budget`.

The dipole-on-regolith comparison is [`docs/dipole-regolith-v1.md`](docs/dipole-regolith-v1.md) (DEC-008 Accepted (2026-12-29), decision point). It adopts an analytic model of a surface-laid 10 m tip-to-tip dipole with a high-impedance front end as the Phase-1 element comparison, and it keeps the constant 30 m^2 placeholder in the DEC-005 P32 reference. Analytic areas are not substituted for that placeholder. Regenerate the tables with `python3 -m sim.dipole_regolith`.

The full-wave dipole on regolith is [`docs/dipole-em-fullwave-v1.md`](docs/dipole-em-fullwave-v1.md) (Package 1, computational). It is a rooftop Galerkin thin-wire model with a Sommerfeld ground for a homogeneous regolith and for regolith over bedrock, from 5 to 50 MHz. It does not replace the DEC-005 30 m^2 placeholder. Regenerate the tables with `python3 -m sim.dipole_em_fullwave`.

The P32 beamformer and redundant-calibration study is [`docs/beamformer-cal-v1.md`](docs/beamformer-cal-v1.md) (DEC-009 Accepted (2026-12-29), decision point). It adopts redundant calibration of the 24-element core, sky-based breaking of the absolute degeneracies, and a halo phase tie-in. The core has 276 baselines, 38 unique groups, and a redundancy margin of 214 (calculated). The first grating lobe of the 17 m grid enters the visible hemisphere at 17.634850 MHz (calculated). At 50 MHz the core natural beam is 2.9368 by 4.4757 deg with a 0.0000 dB grating lobe, and the full array is 0.5674 by 0.5763 deg with a peak sidelobe of -0.2195 dB (calculated). Regenerate the tables with `python3 -m sim.beamformer_cal`.

The Starship cargo, surface placement, and far-side orbital relay trade is [`docs/delivery-relay-v1.md`](docs/delivery-relay-v1.md) (DEC-010 Accepted (2026-12-30), decision point). It adopts Starship-class cargo delivery of one P32 cluster, a utility rover that deploys the wired core and carries the 8 halo units to the 500 m ring, and a high-duty far-side relay with store-and-forward buffering. The low-battery, zero-allowance delivered mass is 755.8592 kg and the high-battery, 500 kg allowance mass is 2593.5284 kg (calculated). The baseline rover traverse budget is 5073.063379 m (calculated). Regenerate the tables with `python3 -m sim.delivery_relay`.

The far-side relay contact-duty study is [`docs/relay-orbit-v1.md`](docs/relay-orbit-v1.md). It calculates contact duty, blackout, store-and-forward buffer, and burst rate for an Earth-Moon L2 halo, elliptical frozen orbits, and low polar orbiters at the three DEC-003 sites and an equatorial far-side reference. It supports DEC-010 and does not change that decision. Issue #13 remains open. Regenerate the tables with `python3 -m sim.relay_orbit`.

The inter-cluster 21 cm power-spectrum scaling study is [`docs/intercluster-scaling-v1.md`](docs/intercluster-scaling-v1.md). It scales the core-only power-spectrum noise of one P32 cluster as an incoherent spectral average, a coherent visibility stack, or one compact coherent core. One cluster at 1000 h on the DEC-005 placeholder remains D2n/D2s = 1.290e5 (calculated). The study does not change DEC-005, DEC-008, or DEC-010, and it leaves issues #4, #10, and #13 open. Regenerate the tables with `python3 -m sim.intercluster_scaling`.

The P32 placement-tolerance budget is [`docs/placement-tolerance-v1.md`](docs/placement-tolerance-v1.md). It calculates how known and unknown element position offsets, height, dipole orientation, and halo-ring errors affect redundant calibration and a first-order 21 cm power-spectrum error budget. It informs DEC-009 and DEC-010. The study does not change DEC-005 through DEC-010, and it leaves issues #11 and #13 open. Regenerate the tables with `python3 -m sim.placement_tolerance`.

The foreground-wedge study is [`docs/foreground-wedge-v1.md`](docs/foreground-wedge-v1.md). It calculates the P32 foreground wedge, the fraction of k = 0.1 Mpc^-1 modes that survive horizon and buffer cuts, the revised coherent-stack and compact-core cluster thresholds, and a chromatic calibration leakage tolerance that replaces the no-avoidance leakage proxy. It does not change DEC-001 through DEC-010 and closes no issue. Regenerate the tables with `python3 -m sim.foreground_wedge`.

The calibration-smoothing study is [`docs/cal-smoothing-v1.md`](docs/cal-smoothing-v1.md). It calculates whether delay-domain and low-order polynomial smoothing of the per-channel redundant gains, or a first-order sky-model calibration, relaxes the chromatic leakage tolerance on unknown placement error. It does not change DEC-001 through DEC-010 and closes no issue. Regenerate the tables with `python3 -m sim.cal_smoothing`.

## Adopted ranking (DEC-003)

Run from the repository root. The command uses the Python standard library only.

```bash
python3 -m sim.adopted_ranking
```

A site is kept when theta + 1e-6 deg >= 115 (calculated). Fixed anchors, worst to best, are planning estimates: mean slope 5 deg to 0, roughness 6 m to 0, access score 0 to 1. The RF weight is 0. The remaining weights renormalize to 0.4167, 0.2500, and 0.3333 (calculated). The access estimate carries one third of that weight. Magnetic flags are copied onto the table and are not scored. `not_identified` does not establish a weak field. Inputs are `data/candidate_sites_v1.csv` and `data/magnetic_flags_v2.csv`.

## Site FoM v3 (DEC-012)

Accepted, Variant A (terrain-only access), by N Oliver on 2026-12-31. Variant A is the ranking of record. Variant B is a sensitivity case. The access term measures whether the ~60 m pixels (one pixel 59.2253 m at the equator, calculated) inside the disk are tilted and planar. It does not certify a boulder-free landing. No public Starship slope or ellipse is used. DEC-003 remains the superseded ranking. The default command does not use the network.

```bash
python3 -m sim.site_fom_v3
```

`python3 -m sim.site_fom_v3 --rebuild` reads cached SLDEM2015 tiles and the JAXA magnetic grid under `data/raw/` and rewrites the derived tables. It compares every cached or downloaded SLDEM window and label to `data/extraction_manifest_v3.json` and stops if a SHA-256 differs. Pass `--accept-new-data` with `--rebuild` to record the new hashes. The JAXA grid and the Chang'e-4 reference stay pinned to their checked SHA-256.

## Legacy site FoM (min-max)

Retained so the v1 ranking stays reproducible. This is not the adopted ranking. Run from the repository root. Runtime ranking uses the Python standard library only.

```bash
python3 -m sim.site_fom --input data/sample_sites_placeholder.csv
```

Optional CSV export:

```bash
python3 -m sim.site_fom --input data/sample_sites_placeholder.csv --output-csv ranked.csv
```

Weight overrides (CLI flags and/or a JSON object; flags take precedence over the file; unspecified keys keep defaults; then all four weights are normalized to sum 1.00, calculated):

```bash
python3 -m sim.site_fom --input data/sample_sites_placeholder.csv \
  --weights-json weights.json \
  --weight-rf-quiet-proxy 0.50
```

JSON keys match the scored column names: `rf_quiet_proxy`, `mean_slope_deg`, `roughness_m`, `starship_access_score`.

### Input columns

| Column | Role |
| --- | --- |
| `site_id` | Stable identifier; lexicographic ascending tie-break |
| `lat_deg`, `lon_deg` | Coordinates in degrees; carried through, not scored |
| `mean_slope_deg` | Mean slope; lower scores higher |
| `roughness_m` | Roughness length scale; lower scores higher |
| `rf_quiet_proxy` | Unitless 0–1; higher is quieter and scores higher |
| `starship_access_score` | Unitless 0–1; higher scores higher |

`data/sample_sites_placeholder.csv` is fabricated test input. It is not measured LRO/LOLA data. See [`data/README.md`](data/README.md).

### Scoring (calculated)

1. Min-max normalize each scored criterion across the candidate set onto [0, 1]. If a criterion is constant, every candidate receives 1.0 on that criterion (calculated; no discrimination).
2. Invert slope and roughness so lower raw values yield higher normalized scores.
3. Form the FoM as the weighted sum of normalized scores. Default weights are planning estimates (science-first): `rf_quiet_proxy` 0.40, `mean_slope_deg` 0.25, `roughness_m` 0.15, `starship_access_score` 0.20. After any override, weights are scaled to sum 1.00 (calculated).
4. Rank by FoM descending. Equal FoM values break ties by `site_id` ascending (lexicographic).

Stdout is a ranked Markdown table. `--output-csv` writes the same rank order.

### Tests

```bash
pytest -q && python3 -m sim.site_fom --input data/sample_sites_placeholder.csv
```

`pytest` is a development dependency. If it is not installed globally, use a local virtualenv (gitignored; do not modify system Python):

```bash
python3 -m venv .venv
.venv/bin/pip install pytest
.venv/bin/pytest -q && python3 -m sim.site_fom --input data/sample_sites_placeholder.csv
```

If `python3 -m venv` cannot bootstrap pip (`ensurepip` missing), create the same gitignored `.venv` with `uv venv .venv` and `uv pip install --python .venv/bin/python pytest`.

## Legacy candidate extract (v1)

Retained for reproducibility. Run from the repository root. The extract uses the Python standard library only. It reads cached windows under `data/raw/` when they are present and otherwise requests only the needed byte ranges.

```bash
python3 -m sim.extract_sites --cache-dir data/raw
python3 -m sim.sensitivity
```

Rewrite the default-weight ranking from `data/candidate_sites_v1.csv` without reading elevation data:

```bash
python3 -m sim.extract_sites --ranking-only
```

## Out of scope

GDAL and rasterio; hardware trades; web interfaces.
