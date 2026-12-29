# lunar-21cm-array

Phase-1 ground program for a modular, pathfinder-first lunar far-side 21 cm array. The science target is the redshifted 21 cm signal from the Cosmic Dark Ages (measured rest-frame HI transition). Architecture and program decisions are recorded in [`docs/decision-log.md`](docs/decision-log.md).

This repository provides a deterministic site Figure-of-Merit (FoM) ranking tool and a standard-library extract that fills the FoM input from public SLDEM2015 elevation windows. The sourced 13-site ranking is in [`results/ranking_v1.md`](results/ranking_v1.md). Methods, provenance, and limitations are in [`docs/site-candidates-v1.md`](docs/site-candidates-v1.md). Scores are relative to that candidate set (calculated). The v2 refinement is in [`docs/site-ranking-v2.md`](docs/site-ranking-v2.md). The default scorer is unchanged.

## Site FoM ranking

Run from the repository root. Runtime ranking uses the Python standard library only.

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

## Candidate ranking

Run from the repository root. The extract uses the Python standard library only. It reads cached windows under `data/raw/` when they are present and otherwise requests only the needed byte ranges.

```bash
python3 -m sim.extract_sites --cache-dir data/raw
python3 -m sim.sensitivity
```

Rewrite the default-weight ranking from `data/candidate_sites_v1.csv` without reading elevation data:

```bash
python3 -m sim.extract_sites --ranking-only
```

## Out of scope

GDAL and rasterio; dipole-on-regolith RF modeling; beam-former implementation; hardware trades; web interfaces.
