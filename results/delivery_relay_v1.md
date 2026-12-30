# P32 cargo delivery, surface placement, and far-side relay (v1)

Calculated quantities use `sim.delivery_relay`. Battery mass, the correlator rate, the 24 h volume, and the coordinates come from `sim.pathfinder_ref`. The 354 h night comes from `sim.night_power_sizing`. Radial fiber length and mass come from `sim.halo_link`. No mass, traverse time, or contact duty in this file is measured. A planning estimate is not a published result. Lander capacities are targets or requirements, not measured flight performance. Starship lunar cargo performance is not demonstrated in the sources reviewed.

## Delivered mass

P32 lines (one cluster). The low and high battery masses are `li_ion_mass_kg(40)` = 133.0827 kg and `li_ion_mass_kg(350)` = 1164.4737 kg (calculated). At one decimal place those are 133.1 kg and 1164.5 kg, the DEC-005 values. Antennas are 32 x 1.9 kg = 60.8 kg (calculated from the published DEX crossed-dipole unit mass 1.9 kg; a stand-in, the P32 antenna is not designed). Halo radial fiber is 8 x 500 m = 4.000 km x 4.0 kg/km = 16.0 kg (calculated from the published planning estimate of about 4 kg/km, DEC-006). Core wiring mass: not found in the sources reviewed, and it is left out of the sum. The reference rover is 420 kg (published FARSIDE deployment rover, adopted as a stand-in). The alternative reference is 393.4 kg (published DEX CDF rover, including the 43.5 kg arm). The alternative is not in the sum. Relay-terminal mass: not found in the sources reviewed, and it is left out of the sum. Solar array, power conditioning, electronics, correlator, and thermal hardware mass: not found in the sources reviewed. They are carried as one unsourced allowance, 0 kg (excluded, planning estimate, not a measured zero) or 500 kg (planning estimate, unsourced sensitivity). The structural/packaging margin is 20% of the sum of the included lines (planning estimate). The margin kilograms are that rate times the subtotal (calculated).

| Line | Mass (kg) | In the reference sum | Label |
| --- | --- | --- | --- |
| Night battery, low, 40 W | 133.0827 | yes, low cases | calculated |
| Night battery, low, DEC-005 rounding | 133.1 | shown as the one-decimal check | calculated |
| Night battery, high, 350 W | 1164.4737 | yes, high cases | calculated |
| Night battery, high, DEC-005 rounding | 1164.5 | shown as the one-decimal check | calculated |
| Antenna units, 32 x 1.9 kg | 60.8000 | yes | calculated |
| Halo radial fiber, 4.000 km | 16.0 | yes | calculated |
| Rover, FARSIDE reference, stand-in | 420.0 | yes | published |
| Rover, DEX alternative, including arm, stand-in | 393.4 | no | published |
| DEX arm, already inside 393.4 kg | 43.5 | no | published |
| Relay terminal | not found in the sources reviewed | no | not found in the sources reviewed |
| Core wiring | not found in the sources reviewed | no | not found in the sources reviewed |
| Solar, power, electronics, correlator, thermal | not found in the sources reviewed | no; see allowance | not found in the sources reviewed |
| Allowance, excluded | 0.0000 | yes, as zero | planning estimate |
| Allowance, sensitivity | 500.0000 | yes, sensitivity cases | planning estimate |

Replacing the 420 kg reference with the 393.4 kg alternative lowers the subtotal by 26.6 kg and the margined total by 31.92 kg (calculated). That substitution is not the reference case.

| Battery | Power (W) | Allowance (kg) | Subtotal (kg) | Margin (kg) | Total (kg) |
| --- | --- | --- | --- | --- | --- |
| low | 40 | 0.0000 | 629.8827 | 125.9765 | 755.8592 |
| low | 40 | 500.0000 | 1129.8827 | 225.9765 | 1355.8592 |
| high | 350 | 0.0000 | 1661.2737 | 332.2547 | 1993.5284 |
| high | 350 | 500.0000 | 2161.2737 | 432.2547 | 2593.5284 |

Cargo fraction is the margined total divided by the lander capacity (calculated). 10 t and 50 t are planning-estimate cases. 12 t and 15 t are the published NASA preliminary design requirement range for large cargo landers. 100 t is the published SpaceX target: Starship Users Guide Revision 1.0, March 2020, Table 3, lunar surface 100+ t with propellant transfer, and the Moon page statement of up to 100 tons directly to the lunar surface. None of these is a measured flight performance. Landings are the ceiling of the fraction.

| Battery | Allowance (kg) | Capacity (t) | Capacity label | Fraction | Landings |
| --- | --- | --- | --- | --- | --- |
| low | 0.0000 | 10 | planning estimate case | 0.075586 | 1 |
| low | 0.0000 | 12 | published NASA preliminary design requirement, SpaceNews 2024-01-22 | 0.062988 | 1 |
| low | 0.0000 | 15 | published NASA preliminary design requirement, SpaceNews 2024-01-22 | 0.050391 | 1 |
| low | 0.0000 | 50 | planning estimate case | 0.015117 | 1 |
| low | 0.0000 | 100 | published SpaceX target, Users Guide Rev 1.0 Table 3 and the Moon page | 0.007559 | 1 |
| low | 500.0000 | 10 | planning estimate case | 0.135586 | 1 |
| low | 500.0000 | 12 | published NASA preliminary design requirement, SpaceNews 2024-01-22 | 0.112988 | 1 |
| low | 500.0000 | 15 | published NASA preliminary design requirement, SpaceNews 2024-01-22 | 0.090391 | 1 |
| low | 500.0000 | 50 | planning estimate case | 0.027117 | 1 |
| low | 500.0000 | 100 | published SpaceX target, Users Guide Rev 1.0 Table 3 and the Moon page | 0.013559 | 1 |
| high | 0.0000 | 10 | planning estimate case | 0.199353 | 1 |
| high | 0.0000 | 12 | published NASA preliminary design requirement, SpaceNews 2024-01-22 | 0.166127 | 1 |
| high | 0.0000 | 15 | published NASA preliminary design requirement, SpaceNews 2024-01-22 | 0.132902 | 1 |
| high | 0.0000 | 50 | planning estimate case | 0.039871 | 1 |
| high | 0.0000 | 100 | published SpaceX target, Users Guide Rev 1.0 Table 3 and the Moon page | 0.019935 | 1 |
| high | 500.0000 | 10 | planning estimate case | 0.259353 | 1 |
| high | 500.0000 | 12 | published NASA preliminary design requirement, SpaceNews 2024-01-22 | 0.216127 | 1 |
| high | 500.0000 | 15 | published NASA preliminary design requirement, SpaceNews 2024-01-22 | 0.172902 | 1 |
| high | 500.0000 | 50 | planning estimate case | 0.051871 | 1 |
| high | 500.0000 | 100 | published SpaceX target, Users Guide Rev 1.0 Table 3 and the Moon page | 0.025935 | 1 |

## Scaling

10x and 100x mean that many modular P32 clusters, not one redesigned array. Battery, antennas, radial fiber, and the allowance scale linearly (calculated). Deployers are counted as 1 per cluster (planning estimate) and, separately, as 1 shared deployer. The rover mass in both counts is the 420 kg published reference. The 20% margin is applied after that sum (planning estimate; kilogram margin calculated). The fraction and the landing count use the 100 t published target. The landing count is calculated. It is not a published flight result.

| Clusters | Battery | Allowance (kg) | Deployer | Subtotal (kg) | Margin (kg) | Total (kg) | Fraction of 100 t | 100 t landings |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 10 | low | 0.0000 | 1 per cluster | 6298.8271 | 1259.7654 | 7558.5925 | 0.075586 | 1 |
| 10 | low | 0.0000 | 1 shared | 2518.8271 | 503.7654 | 3022.5925 | 0.030226 | 1 |
| 10 | low | 500.0000 | 1 per cluster | 11298.8271 | 2259.7654 | 13558.5925 | 0.135586 | 1 |
| 10 | low | 500.0000 | 1 shared | 7518.8271 | 1503.7654 | 9022.5925 | 0.090226 | 1 |
| 10 | high | 0.0000 | 1 per cluster | 16612.7368 | 3322.5474 | 19935.2842 | 0.199353 | 1 |
| 10 | high | 0.0000 | 1 shared | 12832.7368 | 2566.5474 | 15399.2842 | 0.153993 | 1 |
| 10 | high | 500.0000 | 1 per cluster | 21612.7368 | 4322.5474 | 25935.2842 | 0.259353 | 1 |
| 10 | high | 500.0000 | 1 shared | 17832.7368 | 3566.5474 | 21399.2842 | 0.213993 | 1 |
| 100 | low | 0.0000 | 1 per cluster | 62988.2707 | 12597.6541 | 75585.9248 | 0.755859 | 1 |
| 100 | low | 0.0000 | 1 shared | 21408.2707 | 4281.6541 | 25689.9248 | 0.256899 | 1 |
| 100 | low | 500.0000 | 1 per cluster | 112988.2707 | 22597.6541 | 135585.9248 | 1.355859 | 2 |
| 100 | low | 500.0000 | 1 shared | 71408.2707 | 14281.6541 | 85689.9248 | 0.856899 | 1 |
| 100 | high | 0.0000 | 1 per cluster | 166127.3684 | 33225.4737 | 199352.8421 | 1.993528 | 2 |
| 100 | high | 0.0000 | 1 shared | 124547.3684 | 24909.4737 | 149456.8421 | 1.494568 | 2 |
| 100 | high | 500.0000 | 1 per cluster | 216127.3684 | 43225.4737 | 259352.8421 | 2.593528 | 3 |
| 100 | high | 500.0000 | 1 shared | 174547.3684 | 34909.4737 | 209456.8421 | 2.094568 | 3 |

## Surface placement

Four placement options. Alignment with the DEC-009 core placement tolerance, 0.05 m to 0.20 m (planning estimate), is qualitative. Traverse speed does not determine placement accuracy. No measured rover placement accuracy was found in the sources reviewed. DEX requires location accuracy <= 30 cm and <= 19 cm deviation from planarity per antenna for the power-spectrum cases (published).

| Option | What it does | 500 m ring | DEC-009 0.05-0.20 m core tolerance | Role |
| --- | --- | --- | --- | --- |
| (a) utility rover | Deploys wired 6x4 core strips or tethers and carries the 8 halo units to the 500 m ring | yes, by driving (planning estimate) | A separate requirement. Not measured. Precedent: FARSIDE unreels tethers; DEX places sub-arrays with an arm (published) | recommended baseline |
| (b) lander crane or arm | Places hardware from the lander | reach to 500 m: not found in the sources reviewed; treated as unable to reach the ring | Core only, and only if the arm can meet the tolerance. Reach: not found in the sources reviewed | alternative, core only |
| (c) ballistic or hopper drop | Drops the halo units | a drop is not a placement to a tolerance | Cannot guarantee 0.05-0.20 m. Hopper landing accuracy: not found in the sources reviewed | not the baseline |
| (d) ISRU deposition | Manufactures the array on the surface | deferred | Deferred per DEC-001. FarView ISRU manufacturing rovers (published; Polidan et al. 2024) | deferred |

Geometry uses the lander at the core center (0, 0), `grid_coordinates(6, 4, 17.0)`, and `halo_coordinates(8, 500.0)` (planning-estimate layout, DEC-005). The core path is a boustrophedon along the grid edges: 4 x 85 m + 3 x 17 m = 391.000 m (calculated). Center to a corner is sqrt(42.5^2 + 25.5^2) = 49.563091 m (calculated). The core round trip is center to the start corner, along the serpentine, and straight back from the end corner: 2 x 49.563091 + 391.000 = 490.126182 m (calculated). A core-only return along the deployed rows retraces the serpentine and is 881.126182 m (calculated). It is not the baseline. The halo chord is 2 x 500 x sin(pi/8) = 382.683432 m (calculated). The open tour carries all 8 units: center to the first halo, 7 chords, and back from the last halo, 1000 + 7 x 382.683432 = 3678.784027 m (calculated). The closed tour is the same radial out-and-back plus 8 chords, 4061.467459 m (calculated). One-at-a-time radial round trips are 8 x 2 x 500 = 8000.000 m (calculated). The serpentine ends at a corner. The transit is the straight line from that corner to the nearest halo unit, 452.076585 m (calculated), and the baseline counts it in both directions. The baseline rover round trip is the core round trip plus twice that transit plus the open tour, 5073.063379 m (calculated). Terrain and obstacles are not modeled.

| Quantity | Distance (m) | Label |
| --- | --- | --- |
| Core serpentine | 391.000 | calculated |
| Center to corner | 49.563091 | calculated |
| Core round trip | 490.126182 | calculated |
| Core return along deployed rows | 881.126182 | calculated |
| Halo chord | 382.683432 | calculated |
| Halo open tour | 3678.784027 | calculated |
| Halo closed tour | 4061.467459 | calculated |
| Halo radial round trips | 8000.000 | calculated |
| Corner to nearest halo | 452.076585 | calculated |
| Baseline round trip | 5073.063379 | calculated |

FARSIDE teleoperated driving collects images every 5 m, taking about 3-4 minutes of driving plus the imaging and confirmation cycle, roughly every 7 minutes; 1 hour is allowed per antenna node; one lunar day per petal; the total rover traverse is about 45 km (published; Burns et al. 2019). The implied average speeds below are calculated from those published figures. Placement stops are 1 h x 32 elements = 32.0000 h (calculated from the published 1 h per node allowance). That allowance is for one P32. It is not scaled to 10 or 100 clusters in this study. The lunar day used as the denominator is 354 h (published equatorial night; planning estimate for this deployment window).

| Cadence | Speed (m/s) | Label |
| --- | --- | --- |
| 0.05 m/s | 0.05000000 | planning estimate |
| 0.10 m/s | 0.10000000 | planning estimate |
| 0.25 m/s | 0.25000000 | planning estimate |
| 5 m / 7 min | 0.01190476 | calculated |
| 5 m / 3 min | 0.02777778 | calculated |
| 5 m / 4 min | 0.02083333 | calculated |

| Path | Speed (m/s) | Speed label | Hours | Fraction of 354 h |
| --- | --- | --- | --- | --- |
| serpentine | 0.05000000 | planning estimate | 2.1722 | 0.006136 |
| corner | 0.05000000 | planning estimate | 0.2754 | 0.000778 |
| core_round_trip | 0.05000000 | planning estimate | 2.7229 | 0.007692 |
| core_return_along_rows | 0.05000000 | planning estimate | 4.8951 | 0.013828 |
| transit | 0.05000000 | planning estimate | 2.5115 | 0.007095 |
| halo_open | 0.05000000 | planning estimate | 20.4377 | 0.057734 |
| halo_closed | 0.05000000 | planning estimate | 22.5637 | 0.063739 |
| halo_radial | 0.05000000 | planning estimate | 44.4444 | 0.125549 |
| baseline | 0.05000000 | planning estimate | 28.1837 | 0.079615 |
| serpentine | 0.10000000 | planning estimate | 1.0861 | 0.003068 |
| corner | 0.10000000 | planning estimate | 0.1377 | 0.000389 |
| core_round_trip | 0.10000000 | planning estimate | 1.3615 | 0.003846 |
| core_return_along_rows | 0.10000000 | planning estimate | 2.4476 | 0.006914 |
| transit | 0.10000000 | planning estimate | 1.2558 | 0.003547 |
| halo_open | 0.10000000 | planning estimate | 10.2188 | 0.028867 |
| halo_closed | 0.10000000 | planning estimate | 11.2819 | 0.031870 |
| halo_radial | 0.10000000 | planning estimate | 22.2222 | 0.062775 |
| baseline | 0.10000000 | planning estimate | 14.0918 | 0.039807 |
| serpentine | 0.25000000 | planning estimate | 0.4344 | 0.001227 |
| corner | 0.25000000 | planning estimate | 0.0551 | 0.000156 |
| core_round_trip | 0.25000000 | planning estimate | 0.5446 | 0.001538 |
| core_return_along_rows | 0.25000000 | planning estimate | 0.9790 | 0.002766 |
| transit | 0.25000000 | planning estimate | 0.5023 | 0.001419 |
| halo_open | 0.25000000 | planning estimate | 4.0875 | 0.011547 |
| halo_closed | 0.25000000 | planning estimate | 4.5127 | 0.012748 |
| halo_radial | 0.25000000 | planning estimate | 8.8889 | 0.025110 |
| baseline | 0.25000000 | planning estimate | 5.6367 | 0.015923 |
| serpentine | 0.01190476 | calculated | 9.1233 | 0.025772 |
| corner | 0.01190476 | calculated | 1.1565 | 0.003267 |
| core_round_trip | 0.01190476 | calculated | 11.4363 | 0.032306 |
| core_return_along_rows | 0.01190476 | calculated | 20.5596 | 0.058078 |
| transit | 0.01190476 | calculated | 10.5485 | 0.029798 |
| halo_open | 0.01190476 | calculated | 85.8383 | 0.242481 |
| halo_closed | 0.01190476 | calculated | 94.7676 | 0.267705 |
| halo_radial | 0.01190476 | calculated | 186.6667 | 0.527307 |
| baseline | 0.01190476 | calculated | 118.3715 | 0.334383 |

Baseline traverse plus the 32 h placement allowance (calculated). The stop time is added only to the baseline. Traverse speed still does not set placement accuracy.

| Speed (m/s) | Traverse (h) | Stops (h) | Total (h) | Fraction of 354 h |
| --- | --- | --- | --- | --- |
| 0.05000000 | 28.1837 | 32.0000 | 60.1837 | 0.170010 |
| 0.10000000 | 14.0918 | 32.0000 | 46.0918 | 0.130203 |
| 0.25000000 | 5.6367 | 32.0000 | 37.6367 | 0.106318 |
| 0.01190476 | 118.3715 | 32.0000 | 150.3715 | 0.424778 |

## Orbital relay

P32 correlator output is 7.936 Mbit/s (calculated; `correlator_mbit_s(32)`). Volume is 85.7088 GB per 24 h (calculated; `gb_per_24h(32)`; GB = 1e9 bytes) and 1264.2048 GB per 354 h (calculated). 354 h = 14.75 Earth days (calculated). DEC-001 quotes about 14.77 days. Burst rate is the continuous rate divided by the contact duty cycle (calculated).

| Duty | Duty label | Burst (Mbit/s) | Multiplier | Burst / 8 Mbit/s | Burst / 43 Mbit/s |
| --- | --- | --- | --- | --- | --- |
| 1.00 | continuous reference; burst equals the correlator rate | 7.936000 | 1.000000 | 0.992000 | 0.184558 |
| 0.85 | published FARSIDE: Lunar Gateway in view 85% of the time | 9.336471 | 1.176471 | 1.167059 | 0.217127 |
| 0.80 | high-duty relay, planning estimate | 9.920000 | 1.250000 | 1.240000 | 0.230698 |
| 0.15 | single low orbiter, planning estimate | 52.906667 | 6.666667 | 6.613333 | 1.230388 |
| 0.10 | single low orbiter, planning estimate | 79.360000 | 10.000000 | 9.920000 | 1.845581 |
| 0.05 | single low orbiter, planning estimate | 158.720000 | 20.000000 | 19.840000 | 3.691163 |

8 Mbit/s is the published FARSIDE RF link. 43 Mbit/s is the published DEX CDF Ka-band return. The ratios are calculated. Duty 0.85 is the published FARSIDE Gateway visibility, not a measured contact duty for Queqiao, Queqiao-2, Lunar Pathfinder, or a polar orbiter. Contact duty for a far-side equatorial site from Lunar Pathfinder or a polar orbiter: not found in the sources reviewed. Duties 0.80, 0.15, 0.10, and 0.05 are planning estimates. Duty 1.00 is a continuous reference, not a published contact fraction.

Stored volume during an outage is the correlator rate times the outage (calculated). FARSIDE provides 192 GB of storage, about 3 days at its full rate (published). That statement is about the FARSIDE rate. It is not a P32 measurement.

| Outage (h) | Buffer (GB) | Label |
| --- | --- | --- |
| 2 | 7.1424 | calculated |
| 12 | 42.8544 | calculated |
| 24 | 85.7088 | calculated |
| 354 | 1264.2048 | calculated |

For periodic contact with period P and duty d, the gap is (1 - d) x P (calculated). P = 10 h is the published Lunar Pathfinder period. P = 24 h is the published Queqiao-2 period. The duties applied to those periods are the cases above. Where the duty is not the published Gateway 85% figure, it is a planning estimate. Applying 0.85 to these periods is a sensitivity case, not a published duty for that orbit.

| Period (h) | Duty | Gap (h) | Buffer (GB) | Label |
| --- | --- | --- | --- | --- |
| 10 | 1.00 | 0.0000 | 0.0000 | calculated |
| 10 | 0.85 | 1.5000 | 5.3568 | calculated |
| 10 | 0.80 | 2.0000 | 7.1424 | calculated |
| 10 | 0.15 | 8.5000 | 30.3552 | calculated |
| 10 | 0.10 | 9.0000 | 32.1408 | calculated |
| 10 | 0.05 | 9.5000 | 33.9264 | calculated |
| 24 | 1.00 | 0.0000 | 0.0000 | calculated |
| 24 | 0.85 | 3.6000 | 12.8563 | calculated |
| 24 | 0.80 | 4.8000 | 17.1418 | calculated |
| 24 | 0.15 | 20.4000 | 72.8525 | calculated |
| 24 | 0.10 | 21.6000 | 77.1379 | calculated |
| 24 | 0.05 | 22.8000 | 81.4234 | calculated |

Architectures, not sized as hardware masses. (1) An Earth-Moon L2 halo relay (Queqiao, about 65,000 km beyond the Moon; published) or a 24 h elliptical frozen orbit (Queqiao-2; published). Lunar Pathfinder uses an elliptical lunar frozen orbit, perilune 673.4 km, apolune 7331.8 km, inclination 46.8 deg, period 10 h, store-and-forward, S-band to lunar assets and X-band to Earth (published). (2) A single low polar lunar orbiter, low contact duty (planning estimate 5-15%). (3) Carrier: Ka-band versus optical. DEX CDF states a Ka-band forward link of 8 Mbit/s and a return of 43 Mbit/s (published). FarView states that the full observatory data volume will likely require a dedicated optical link to Earth (published). ITU-R RA.479-5 (2003) recommends that radiocommunication in the shielded zone of the Moon be limited to 2000-3000 MHz, and that an alternative band at least 1 GHz wide be identified for time-coordinated operation between radio astronomy and lunar communication systems. Annex 1 states that the frequencies most acceptable to radio astronomers for transmissions on the Moon are the higher ones, the range above 25 GHz, with caveats on molecular lines. Optical links are not addressed in RA.479-5 in the text reviewed. Any RF relay transmitting during science observing must respect the shielded-zone guidance and time-coordinated windows. The DEC-007 element emissions budget applies to the relay terminal electronics.

