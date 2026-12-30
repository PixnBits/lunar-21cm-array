# Far-side candidate ranking (v1)

Sites and coordinates are the FarView Table 2 selection in `data/candidate_sources_v1.csv` (published). `lat_deg` and `lon_deg` are published. `mean_slope_deg`, `roughness_m`, `rf_quiet_proxy`, and `fom` are calculated. `starship_access_score` is a planning estimate.

Normalized weights (calculated; defaults are planning estimates): rf_quiet_proxy=0.400000, mean_slope_deg=0.250000, roughness_m=0.150000, starship_access_score=0.200000

| rank | site_id              | fom      | lat_deg  | lon_deg  | mean_slope_deg | roughness_m | rf_quiet_proxy | starship_access_score |
| ---- | -------------------- | -------- | -------- | -------- | -------------- | ----------- | -------------- | --------------------- |
| 1    | LACUS_LUXURIAE       | 0.915040 | 19.1000  | 175.3000 | 0.9152         | 3.2528      | 0.7059         | 0.7878                |
| 2    | VAN_DE_GRAAFF        | 0.829664 | -25.3000 | 173.6000 | 0.8258         | 2.3614      | 0.6101         | 0.7189                |
| 3    | KOHLSCHUTTER         | 0.823038 | 13.8000  | 153.8000 | 1.4426         | 3.6181      | 0.5601         | 0.8467                |
| 4    | ISAEV                | 0.791119 | -17.5000 | 147.9000 | 0.6279         | 1.6527      | 0.4595         | 0.8056                |
| 5    | MARE_MOSCOVIENSE     | 0.713471 | 27.7000  | 151.6000 | 0.3528         | 1.4373      | 0.4185         | 0.6922                |
| 6    | THOMSON_MARE_INGENII | 0.711616 | -33.2000 | 167.4000 | 0.4344         | 1.6279      | 0.4723         | 0.6311                |
| 7    | LEIBNITZ             | 0.686947 | -35.8000 | 179.1000 | 0.4636         | 1.7539      | 0.4639         | 0.6022                |
| 8    | TSIOLKOVSKY          | 0.572729 | -22.3000 | 128.8000 | 0.4580         | 1.8316      | 0.1831         | 0.7522                |
| 9    | UNNAMED_SMALL_CRATER | 0.501118 | 23.5000  | 181.1000 | 8.3103         | 9.7795      | 0.6478         | 0.7389                |
| 10   | VON_KARMAN           | 0.500244 | -45.9000 | 177.5300 | 0.6754         | 2.5412      | 0.3121         | 0.4900                |
| 11   | SOUTHERN_APOLLO      | 0.467449 | -41.7000 | 204.0000 | 1.1640         | 4.3631      | 0.2965         | 0.5367                |
| 12   | PAULI                | 0.416764 | -44.1000 | 137.2000 | 0.3575         | 1.2469      | 0.1287         | 0.5100                |
| 13   | CROCCO               | 0.358222 | -46.9000 | 150.3000 | 1.4603         | 4.3642      | 0.1977         | 0.4789                |
