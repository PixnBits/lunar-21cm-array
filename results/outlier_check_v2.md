# Unnamed Small Crater outlier check (v2)

The published coordinate is 23.5 N, 181.1 E (FarView Table 2). It is not changed. The rendered page of arXiv:2404.03840v1, page 34, lists Unnamed Small Crater at longitude 181.1, latitude 23.5, type Crater. The ScienceDirect typeset table was not checked: an automated fetch returned only front matter.

Table 2 rows increase in longitude. Longitude 178.9 would still sit after Von Kármán at 177.53 and would stay consistent with that order. Longitude 1.1 would be the smallest longitude in the table, and the row is not first. A lower slope at an alternate coordinate does not establish a transcription error.

The search grid is the v1 east-north grid at 250 m (planning estimate). Node slope is the v1 central difference on a 500 m baseline, precomputed once. Centers are a 1 km lattice (planning estimate) within 30 km (planning estimate). The lattice has 2821 centers (calculated). The reported center is the lowest mean slope, then the smaller offset, then the smaller east index, then the smaller north index. Bearing is degrees clockwise from north and is undefined at the origin. Roughness is the v1 5 by 5 planar residual, recomputed only at the reported centers. The 3 km radius is a 6 km diameter (calculated), matching the FarView core diameter of about 6 km in section 3.2 (published).

The SLDEM2015 window is rows 4510-4833, columns 23004-23357. SHA-256 `518fbab010e36eed4223b99b5cf38aaf65ee1e78a2124e5e3da062d6cc6c40cd`.

## 7 km footprint

The published coordinate has mean slope 8.3103 deg and roughness 9.7795 m on 2453 nodes (calculated). Those figures match `data/candidate_sites_v1.csv`. The median footprint mean slope on the 30 km lattice is 8.3576 deg (calculated; 2821 centers).

The lowest 7 km mean slope within 5 km is 5.7187 deg at offset 5.000 km, bearing 180.0 deg, latitude 23.33511 deg, longitude 181.10000 deg (calculated). Roughness recomputed there is 9.2267 m (calculated).

The lowest 7 km mean slope within 30 km is 3.6444 deg at offset 14.866 km, bearing 250.3 deg, latitude 23.33511 deg, longitude 180.59655 deg (calculated). Roughness recomputed there is 8.2114 m (calculated).

The published 7 km mean is 0.0473 deg lower than the lattice median (calculated).

## 3 km footprint

The published coordinate has mean slope 7.8879 deg and roughness 8.1271 m on 441 nodes (calculated). The median footprint mean slope on the 30 km lattice is 8.0372 deg (calculated; 2821 centers).

The lowest 3 km mean slope within 5 km is 3.5932 deg at offset 2.000 km, bearing 0.0 deg, latitude 23.56596 deg, longitude 181.10000 deg (calculated). Roughness recomputed there is 7.5961 m (calculated).

The lowest 3 km mean slope within 30 km is 2.2726 deg at offset 9.899 km, bearing 225.0 deg, latitude 23.26915 deg, longitude 180.84828 deg (calculated). Roughness recomputed there is 6.2851 m (calculated).

The 3 km mean at the published coordinate is 7.8879 deg, 0.4224 deg below the 7 km mean (calculated).

## Elevation at the published coordinate

Center elevation is -692.3 m (calculated). Inside the 7 km footprint the elevation runs from -694.6 m to 328.9 m, a relief of 1023.5 m (calculated). The center is 2.3 m above the footprint minimum (calculated). A straight line from that minimum to the maximum over 7 km would slope 8.32 deg (calculated).

| annulus_km | mean_elevation_m | n_nodes |
| --- | --- | --- |
| 0-3 | -556.3 | 441 |
| 3-7 | -151.7 | 2012 |
| 7-12 | 187.9 | 4760 |
| 12-20 | 550.0 | 12868 |

Annulus means are calculated. The first bin includes its outer edge. Later bins exclude the inner edge.

The center is lower than the mean elevation of every annulus, which supports a depression at the published coordinate.

Each annulus mean is higher than the annulus inside it, which supports a depression that rises outward through these bins.

The 0-3 km mean is 136.1 m above the center (calculated), so the inner disk is not a flat floor at the center elevation.

The 0-3 km mean elevation is lower than the 12-20 km mean, which supports a broad low in the 0-3 km annulus relative to the 12-20 km annulus.

## Alternate coordinates, 7 km footprint

Each alternate is the published numbers with one sign or reflection changed. The footprint is centered on that coordinate. No lattice search is run.

| name | lat_deg | lon_deg | mean_slope_deg | roughness_m |
| --- | --- | --- | --- | --- |
| published | 23.5 | 181.1 | 8.3103 | 9.7795 |
| latitude_sign_flip | -23.5 | 181.1 | 7.9750 | 8.8892 |
| mirror_across_180 | 23.5 | 178.9 | 13.4457 | 13.0931 |
| latitude_sign_and_mirror | -23.5 | 178.9 | 8.1606 | 13.9674 |
| longitude_offset_180 | 23.5 | 1.1 | 15.5736 | 15.8378 |

Slopes and roughness values in this table are calculated.

Every alternate in the table is calculated at a 7 km footprint. Lower than the published footprint: latitude_sign_flip, latitude_sign_and_mirror. Higher than the published footprint: mirror_across_180, longitude_offset_180. A lower slope at an alternate coordinate does not establish a transcription error.
