# Kaguya TC comparison v1

DEC-012 Variant A ranking of record is unchanged. Variant A figures of merit remain PAULI 0.903041, MARE_MOSCOVIENSE 0.838591, ISAEV 0.825024 (calculated, results/site_fom_v3.csv). Kaguya north-south slope baseline is 14.806323 m (calculated). SLDEM2015 v3 north-south slope baseline is 118.4506 m (calculated). The resolution ratio 4096/512 is 8 (calculated). Deltas below are Kaguya minus SLDEM (calculated). The full numeric table is results/kaguya_tc_comparison_v1.csv. The narrative is docs/kaguya-tc-comparison-v1.md.

Coordinates are published. The other numbers in this table are calculated.

| site_id | lat_deg | lon_deg | kaguya_ew_baseline_m | sldem_ew_baseline_m | window_gap_count | window_gap_fraction | window_pixels |
| --- | --- | --- | --- | --- | --- | --- | --- |
| PAULI | -44.1 | 137.2 | 10.632810 | 85.0625 | 0 | 0.000000 | 230928 |
| MARE_MOSCOVIENSE | 27.7 | 151.6 | 13.109424 | 104.8754 | 0 | 0.000000 | 187220 |
| ISAEV | -17.5 | 147.9 | 14.121042 | 112.9683 | 0 | 0.000000 | 173789 |

Every number in this table is calculated. The 5 deg access limit is an assumption. The 15 deg limit is a planning estimate. Every 5 deg slope score in this comparison is 0.000000 (calculated). Every reported mean slope is at least the 5 deg assumption, so the slope term is clamped to 0 and the 5 deg terrain access equals half of the roughness score (calculated). The zero 5 deg slope score, and so the lower Kaguya access, is largely an effect of the finer baseline (calculated).

| site_id | east_m | north_m | offset_m | pixels | gaps | gap_fraction | valid_slopes | mean_slope_deg | roughness_m | access_5 | access_10 | access_15 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PAULI | 0.00 | 0.00 | 0.00 | 19950 | 0 | 0.000000 | 19950 | 8.070248 | 4.453703 | 0.388657 | 0.485145 | 0.619649 |
| MARE_MOSCOVIENSE | 0.00 | 0.00 | 0.00 | 16187 | 0 | 0.000000 | 16187 | 8.419986 | 3.797743 | 0.405056 | 0.484057 | 0.624390 |
| ISAEV | 0.00 | 0.00 | 0.00 | 15034 | 0 | 0.000000 | 15034 | 8.375369 | 3.938241 | 0.401544 | 0.482776 | 0.622365 |

Every number in this table is calculated.

| site_id | east_m | north_m | offset_m | pixels | gaps | gap_fraction | valid_slopes | mean_slope_deg | roughness_m | access_5 | access_10 | access_15 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PAULI | 750.00 | 250.00 | 790.57 | 19962 | 0 | 0.000000 | 19962 | 6.958905 | 3.393049 | 0.415174 | 0.567229 | 0.683210 |
| MARE_MOSCOVIENSE | 500.00 | -250.00 | 559.02 | 16190 | 0 | 0.000000 | 16190 | 7.996466 | 3.561055 | 0.410973 | 0.511150 | 0.644424 |
| ISAEV | -250.00 | 750.00 | 790.57 | 15028 | 0 | 0.000000 | 15028 | 6.703879 | 2.994270 | 0.425143 | 0.589949 | 0.701680 |

Every number in this table is calculated.

| site_id | east_m | north_m | offset_m | pixels | gaps | gap_fraction | valid_slopes | mean_slope_deg | roughness_m | access_5 | access_10 | access_15 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PAULI | -250.00 | 750.00 | 790.57 | 19942 | 0 | 0.000000 | 19942 | 9.099755 | 6.106520 | 0.347337 | 0.392350 | 0.544012 |
| MARE_MOSCOVIENSE | -500.00 | 750.00 | 901.39 | 16183 | 0 | 0.000000 | 16183 | 8.312726 | 3.565660 | 0.410859 | 0.495222 | 0.633768 |
| ISAEV | -500.00 | 750.00 | 901.39 | 15027 | 0 | 0.000000 | 15027 | 6.626457 | 2.995681 | 0.425108 | 0.593785 | 0.704226 |

Percentiles are Hyndman-Fan type 7 (calculated). The central-difference slope of a 2 m north-south elevation change and a 0 m east-west change is 7.692804 deg on the 14.806323 m baseline (calculated). 3 of the 9 reported medians equal that value (calculated). Elevations in this product are integer meters (published, SCALING_FACTOR 1 and OFFSET 0). Every number in this table is calculated.

| site_id | disk | p50_deg | p90_deg | p95_deg | p99_deg | max_deg | frac_le_5 | frac_le_10 | frac_le_15 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PAULI | centred | 6.605195 | 15.755335 | 18.221345 | 24.072247 | 37.708009 | 0.233534 | 0.685163 | 0.873033 |
| PAULI | best | 6.604089 | 13.034925 | 15.454750 | 21.132306 | 39.507693 | 0.284591 | 0.780333 | 0.933273 |
| PAULI | at_sldem | 7.692804 | 16.172715 | 19.151510 | 24.846241 | 34.289930 | 0.193912 | 0.606910 | 0.824541 |
| MARE_MOSCOVIENSE | centred | 8.673620 | 14.882195 | 17.354707 | 23.357411 | 36.418970 | 0.257243 | 0.702910 | 0.904615 |
| MARE_MOSCOVIENSE | best | 7.692804 | 14.879601 | 17.351573 | 22.171647 | 36.418970 | 0.287276 | 0.738110 | 0.915256 |
| MARE_MOSCOVIENSE | at_sldem | 7.692804 | 15.117844 | 17.358269 | 22.194158 | 44.946552 | 0.277822 | 0.705679 | 0.894890 |
| ISAEV | centred | 8.060751 | 16.234955 | 18.967208 | 24.022546 | 35.304970 | 0.264600 | 0.683517 | 0.874684 |
| ISAEV | best | 5.588785 | 12.565480 | 15.813013 | 22.059379 | 30.417776 | 0.364520 | 0.804432 | 0.939114 |
| ISAEV | at_sldem | 5.588757 | 12.565317 | 15.604035 | 21.376564 | 30.417776 | 0.373528 | 0.804086 | 0.939642 |

Every number in this table is calculated. Shift is Kaguya best center minus SLDEM best center.

| site_id | sldem_east_m | sldem_north_m | kaguya_east_m | kaguya_north_m | shift_east_m | shift_north_m | shift_distance_m | delta_best_slope_deg | delta_best_rough_m | delta_best_access | delta_same_center_slope_deg | delta_same_center_rough_m | delta_same_center_access | delta_centred_slope_deg | delta_centred_rough_m | delta_centred_access |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PAULI | -250.00 | 750.00 | 750.00 | 250.00 | 1000.00 | -500.00 | 1118.03 | 6.656588 | 2.776672 | -0.539185 | 8.797438 | 5.490143 | -0.607022 | 7.524261 | 3.561476 | -0.534439 |
| MARE_MOSCOVIENSE | -500.00 | 750.00 | 500.00 | -250.00 | 1000.00 | -1000.00 | 1414.21 | 6.311126 | 1.647840 | -0.372662 | 6.627386 | 1.652445 | -0.372776 | 6.538702 | 1.292332 | -0.344180 |
| ISAEV | -500.00 | 750.00 | -250.00 | 750.00 | 250.00 | 0.00 | 250.00 | 5.470655 | 1.472545 | -0.413491 | 5.393233 | 1.473956 | -0.413526 | 6.757483 | 1.706369 | -0.380871 |

DEC-012 Variant A ranking of record is unchanged.
