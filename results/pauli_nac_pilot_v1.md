# Pauli NAC stereo pilot v1

DEC-012 Variant A ranking of record is unchanged. Variant A rank 1 is PAULI with FoM 0.903041 (calculated, results/site_fom_v3.csv). Full-area coverage, counting off-raster grid locations as uncovered, is 100.00% inside 500 m and 100.00% inside 1,000 m (calculated). Inside 1,500 m it is 99.59% (calculated). Posted-pixel coverage inside 1,500 m is 99.83% (calculated). The NAC-selected 500 m disk is -500.00 m east and 250.00 m north (calculated). NAC minus SLDEM mean slope is 3.357789 deg at the centre and 2.513171 deg at the SLDEM centre (calculated). The full numeric table is results/pauli_nac_pilot_v1.csv. The narrative is docs/pauli-nac-pilot-v1.md.

| disk | east_m | north_m | mean_slope_deg | p50_deg | p90_deg | p95_deg | p99_deg | max_deg | frac_le_5 | frac_le_10 | frac_le_15 | roughness_m | access_5 | access_10 | access_15 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| centred | 0.00 | 0.00 | 3.903776 | 1.744224 | 10.156999 | 17.171619 | 29.395128 | 52.154283 | 0.806333 | 0.898571 | 0.937034 | 4.722552 | 0.491559 | 0.686747 | 0.751810 |
| nac_best | -500.00 | 250.00 | 1.510211 | 1.102541 | 3.146380 | 4.120476 | 6.622311 | 21.148649 | 0.973149 | 0.997628 | 0.999507 | 0.996167 | 0.824075 | 0.899586 | 0.924756 |
| sldem_best | -250.00 | 750.00 | 2.815488 | 1.557670 | 7.130104 | 10.156882 | 15.470781 | 48.875362 | 0.839450 | 0.948124 | 0.988241 | 3.810187 | 0.623196 | 0.763971 | 0.810896 |
| kaguya_best | 750.00 | 250.00 | 1.990372 | 1.275712 | 4.101788 | 5.764639 | 11.623334 | 46.274584 | 0.932104 | 0.986077 | 0.993927 | 1.241438 | 0.769927 | 0.869445 | 0.902618 |

Every number in this table is calculated from the aligned DEM at the measured 3.0 m/px posting.

| disk | count | rms_m | p99_abs_m | max_abs_m | frac_gt_0_5_m | frac_gt_1_0_m |
| --- | --- | --- | --- | --- | --- | --- |
| centred | 87253 | 0.070279 | 0.289388 | 1.431424 | 0.001685 | 0.000069 |
| nac_best | 87258 | 0.030981 | 0.121202 | 0.675347 | 0.000034 | 0.000000 |
| sldem_best | 87144 | 0.055696 | 0.202210 | 1.643121 | 0.000975 | 0.000138 |
| kaguya_best | 87266 | 0.041201 | 0.158854 | 1.431424 | 0.000241 | 0.000023 |

Every number in this table is calculated. The residual is the center elevation minus the mean of the 3 by 3 window, a 9 m high-pass (calculated) on the measured 3.0 m posting.

The original driver records stage 1 610 s, stage 2 61 s, stage 3 54 s, stage 4 238 s, stage 5 13 s, stage 6 16 s, stage 7 16 s, total 1008 s (measured). Stages 6 and 7 of that run were superseded. The first pc_align used the LOLA CSV as the reference and the stereo point cloud as the source with max-displacement 500 m (measured). It produced a 1223.278 m translation and a maximum displacement of 2067.5172 m, 2067.5 m at one decimal place (measured). That maximum exceeded max-displacement (measured). The median error over 100,000 sampled source points worsened from 63.8665 m to 78.6238 m, 63.87 m to 78.62 m at two decimal places (measured). The corrected pc_align log birth is 2027-01-01 17:16:43.544247445 -0700 and its last modification is 2027-01-01 17:17:07.700458524 -0700 (measured). The difference is 24.156211079 s, 24.2 s at one decimal place (calculated). The corrected point2dem log birth is 2027-01-01 17:17:08.046461548 -0700 and the intersection-error file's last modification is 2027-01-01 17:17:25.722616004 -0700 (measured). The difference is 17.676154456 s, 17.7 s at one decimal place (calculated). The original 1008 s total is not the runtime of the corrected DEM.

DEC-012 Variant A ranking of record is unchanged.
