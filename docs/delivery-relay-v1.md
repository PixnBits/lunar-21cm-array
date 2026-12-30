# Starship cargo delivery, surface placement, and far-side orbital relay, v1

- **Date:** 2026-12-30
- **Status:** DEC-010 Accepted (2026-12-30), decision point ([issue #13](https://github.com/PixnBits/lunar-21cm-array/issues/13))
- **Model:** `sim/delivery_relay.py` (`python3 -m sim.delivery_relay`)
- **Layout:** P32, DEC-005. Fiber specific mass: DEC-006. Placement tolerance: DEC-009. Emissions: DEC-007.

Quantitative statements are labeled measured, calculated, planning estimate, or published. "Published" means a cited source states the value. Where a figure is absent from the sources in Section 2, the text says so. Every calculated number comes from `sim/delivery_relay.py` or from the pathfinder, night-power, and halo-link helpers it calls. None of them is a measurement of a lander, a rover, or a relay. A planning estimate is not a published result. No mass, traverse, or contact duty in this study is measured.

Regenerate the tables with `python3 -m sim.delivery_relay`. The same blocks are written to `results/delivery_relay_v1.md`. The full grid is `results/delivery_relay_v1.csv`. Each CSV row has a `result_class`. Gigabyte values in the tables are rounded half away from zero to 4 decimal places. GB means 1e9 bytes.

## 1. Scope

This study fixes a Phase-1 delivery, placement, and far-side data-relay baseline for one P32 cluster and reports how that baseline scales to 10 and 100 clusters. P32 is a 24-element wired core on a 6 by 4 grid at 17 m plus 8 wireless halo elements on a 500 m ring (planning estimates, DEC-005). The lander is placed at the core center. The correlator output is the DEC-005 rate for 32 elements. The study does not redesign the array, does not replace DEC-006's optical halo link, and does not select a flight vehicle.

Starship lunar cargo performance is not demonstrated in the sources reviewed. The lander capacities below are targets or requirements, not measured flight performance. The published price claim on the SpaceX Moon page is cited and is not turned into a P32 cost.

## 2. Sources

SpaceX, Starship Users Guide, Revision 1.0, March 2020, https://web.mit.edu/2.70/Reading%20Materials/SpaceX%20%20Starship_users_guide_v1.pdf. Table 3 lists the lunar-surface payload as N/A for a single launch and 100+ t with propellant transfer (published). The payload dynamic envelope is 8 m in diameter, with an extended volume up to 22 m in height (published). A stowed volume for P32 was not found in the sources reviewed, so this study does not check the package against that envelope.

SpaceX, Moon page, https://www.spacex.com/humanspaceflight/moon. Starship cargo flights to the lunar surface start no earlier than 2028, at $100 million per metric ton (published price claim). The page states up to 100 tons directly to the lunar surface (published). Both figures are targets or commercial claims, not measured flight performance.

SpaceNews, 2024-01-22, "Blue Origin and SpaceX start work on cargo versions of crewed lunar landers". NASA preliminary design requirements include delivering 12 to 15 metric tons to the lunar surface (published). The earliest use named there is Artemis 7, no earlier than the early 2030s (published). Argonaut is about two metric tons (published).

Burns et al. 2019, FARSIDE, arXiv:1907.05407. The concept deploys 128 nodes on 8 tethers with a rover (published). The base station is 590 kg and the rover is 420 kg (published). The Earth link is 8 Mbps, with Lunar Gateway in view 85% of the time (published). Storage is 192 GB, about 3 days at the FARSIDE full rate (published). Teleoperated driving collects images every 5 m, taking about 3-4 minutes of driving plus the imaging and confirmation cycle, roughly every 7 minutes; 1 hour is allowed per antenna node; one lunar day is allowed per petal; the total rover traverse is about 45 km (published). The lander mass constraint is about 3000 kg (published).

Polidan et al. 2024, FarView, arXiv:2404.03840. FarView uses ISRU manufacturing rovers (published). The industrial equipment is about 5000 kg excluding rovers and communication hardware (published). The build takes 4-8 years (published). The full observatory data volume will likely require a dedicated optical link to Earth (published).

Burns et al. 2026, FarView science and array architecture, arXiv:2601.16170. Simple dipoles are deployed with teleoperated rovers (published). A single lander such as Blue Moon can deliver metric tons (published). No numeric Blue Moon capacity was used here.

Brinkerink et al. 2025, DEX, arXiv:2504.03418. The Argonaut notional payload is 1800 kg including the CPE, in a volume of diameter 4 m by 2 m (published). A rover deploys sub-arrays with a robotic arm (published). Table 2 lists the rover at 420 kg with a 160 kg payload (published). Table 3 lists 393.4 kg including a 43.5 kg arm (published). The crossed-dipole unit mass is 1.9 kg (published). Location accuracy for the power-spectrum cases is <= 30 cm and <= 19 cm deviation from planarity per antenna (published). Relay options named there include Gateway, Lunar Pathfinder, and LCNS (published). The Ka-band link is 8 Mbps forward and 43 Mbps return (published).

LuSEE-Night was delivered to the lunar far side by Firefly Blue Ghost Mission 2 with Lunar Pathfinder (published, ESA Lunar Pathfinder page). The instrument mass is 128 kg including a 50 kg battery (published; Saliwanchik et al. 2024, arXiv:2407.07173). LuSEE-Night stays on its lander. It does not demonstrate rover deployment.

Queqiao flies an Earth-Moon L2 halo orbit about 65,000 km beyond the Moon (published, Planetary Society). Queqiao-2 uses a highly elliptical frozen orbit with a 24 h period (published, Queqiao-2 system design paper abstract, journal26.magtechjournal.com abstract11590). A secondary source, Wikipedia, gives 300 km by 8600 km and 54.8 deg inclination. That orbit size is labeled secondary and is not used in the mass or buffer arithmetic.

Lunar Pathfinder uses an elliptical lunar frozen orbit with perilune 673.4 km, apolune 7331.8 km, inclination 46.8 deg, and a period of 10 h, store-and-forward, S-band to lunar assets and X-band to Earth (published, ESA/Moonlight slides). Moonlight is a scalable five-satellite solution, one communications satellite and four navigation satellites, on highly elliptical orbits (published, ESA Moonlight page). Contact duty for a far-side equatorial site from Lunar Pathfinder or a polar orbiter: not found in the sources reviewed.

ITU-R RA.479-5 (05/2003), https://www.itu.int/rec/R-REC-RA.479/. The recommendation and the shielded-zone statement used in Section 7 are taken from that text.

The pathfinder battery, correlator, and coordinates are taken from `sim/pathfinder_ref.py` and DEC-005. The 354 h night is `night_power_sizing.NIGHT_HOURS_EQUATORIAL`. The radial fiber helper is `sim/halo_link.py`, using the published planning estimate of about 4 kg/km (DEC-006; Chen et al. 2024, as cited there).

## 3. Method and assumptions

The battery line calls `li_ion_mass_kg` at 40 W and at 350 W. Those powers are the DEC-005 P32 totals (calculated there). This study checks that the returned masses round to 133.1 kg and 1164.5 kg. The rollup then uses the unrounded return values. Antenna mass is 32 times the published 1.9 kg DEX crossed-dipole unit mass. That unit is a stand-in. The P32 antenna has not been designed. Halo radial fiber is 8 times 500 m, passed through `radial_length_km` and `fiber_mass_kg`. Core wiring is not inside that 16.0 kg, and deployment hardware is not inside it either. The reference rover is the published 420 kg FARSIDE rover, adopted as a stand-in. The published DEX 393.4 kg rover, which already includes the 43.5 kg arm, is shown and is not in the sum. DEX Table 2 also lists 420 kg and a 160 kg payload (published). The 160 kg figure is not added on top of the reference rover and is not the P32 antenna mass.

Relay-terminal mass was not found in the sources reviewed and is left out of the sum. The published FARSIDE base station mass of 590 kg is not adopted as that missing term. Solar array, power conditioning, electronics, correlator, and thermal hardware masses were not found in the sources reviewed. They are carried as one unsourced allowance with two cases: 0 kg, which means those items are excluded, and 500 kg, an unsourced sensitivity case. The 0 kg case is a planning estimate. It is not a measured mass of zero. The structural and packaging margin is 20% of the sum of battery, antennas, radial fiber, the reference rover, and the allowance (planning estimate). The kilogram margin is that rate times the subtotal (calculated).

Scaling treats 10 and 100 as counts of modular P32 clusters. Battery, antennas, fiber, and the allowance scale linearly. Deployers are counted once per cluster (planning estimate) and, separately, as one shared deployer. The 420 kg reference is the deployer mass in both counts. The margin is applied after that sum. Landings are the ceiling of mass divided by capacity. An exact multiple would return that count. Capacity is in metric tons of 1000 kg.

Surface distances are straight lines on the DEC-005 coordinates: `grid_coordinates(6, 4, 17.0)` and `halo_coordinates(8, 500.0)`, with the lander at (0, 0). The core path is a boustrophedon along the grid edges. The baseline rover round trip is the core round trip, plus the corner-to-nearest-halo transit counted in both directions, plus the center-based halo open tour. Those segments both return to the lander. The sum is the specified budget. It is not edited into a shorter route. Terrain and obstacles are not modeled. A core-only return that retraces the deployed rows is reported and is not the baseline. Traverse time is distance divided by speed. Speeds 0.05, 0.10, and 0.25 m/s are planning estimates. The 5 m / 7 min, 5 m / 3 min, and 5 m / 4 min speeds are calculated from the published FARSIDE cadence. Only the 7 min speed is added as a timing row. Placement stops are 1 h times 32 elements, from the published allowance of 1 h per node, and they are added only to the baseline. The 354 h denominator is the published equatorial night, used here as a planning-estimate deployment window. Traverse speed does not determine placement accuracy.

The relay burst rate is the continuous correlator rate divided by the duty cycle. Duty 1.00 is a continuous reference, not a published contact fraction. Duty 0.85 is the published FARSIDE Gateway visibility. Duties 0.80, 0.15, 0.10, and 0.05 are planning estimates. Stored volume is rate times time. For a periodic contact of period P and duty d, the gap is (1 - d) times P. The 10 h and 24 h periods are published orbit periods. Applying the duty list to those periods, including the published 0.85 figure, does not create a measured contact duty for Lunar Pathfinder or Queqiao-2.

## 4. Delivered mass and cargo fraction

The included lines, the four reference totals, and the cargo fractions are the generated tables. Low battery, allowance excluded, totals 755.8592 kg (calculated). High battery with the 500 kg allowance totals 2593.5284 kg (calculated). Replacing 420 kg with 393.4 kg lowers a reference total by 31.92 kg (calculated) and is not the adopted rover.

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

| Battery | Power (W) | Allowance (kg) | Subtotal (kg) | Margin (kg) | Total (kg) |
| --- | --- | --- | --- | --- | --- |
| low | 40 | 0.0000 | 629.8827 | 125.9765 | 755.8592 |
| low | 40 | 500.0000 | 1129.8827 | 225.9765 | 1355.8592 |
| high | 350 | 0.0000 | 1661.2737 | 332.2547 | 1993.5284 |
| high | 350 | 500.0000 | 2161.2737 | 432.2547 | 2593.5284 |

One landing of 10 t, 12 t, 15 t, 50 t, or 100 t covers every reference total below (calculated). That statement is only as complete as the sum. The missing relay terminal, core wiring, and the hardware represented by the allowance are not in it. The published Argonaut scale of about 2 t and the DEX 1800 kg notional payload sit above 755.8592 kg and below 2593.5284 kg. This study does not claim that P32 fits either vehicle. The FARSIDE lander constraint of about 3000 kg (published) is above 2593.5284 kg and is a different mission's constraint.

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

## 5. Scaling

Ten clusters at the low battery and the excluded allowance, with one deployer per cluster, total 7558.5925 kg, a fraction 0.075586 of 100 t, and 1 landing (calculated). One hundred clusters at the high battery and the 500 kg allowance, with one deployer per cluster, total 259352.8421 kg, a fraction 2.593528 of 100 t, and 3 landings (calculated). Sharing one deployer lowers that case to 209456.8421 kg and still 3 landings (calculated). The 100 t figure remains a published target, not a measured delivery.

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

## 6. Surface placement

Option (a), a small utility rover, is the recommended baseline. It deploys the wired core along strips or tethers and carries the eight halo units to the 500 m ring. The precedents are the FARSIDE rover unreeling Kapton tethers (published; Burns et al. 2019) and the DEX CDF rover placing sub-arrays with a robotic arm (published; Brinkerink et al. 2025). Option (b), a lander-mounted crane or arm, is limited to the core. A reach to 500 m was not found in the sources reviewed, so (b) is treated as unable to place the ring. Option (c), a ballistic or hopper drop of the halo units, cannot guarantee the DEC-009 0.05-0.20 m core placement tolerance (planning estimate). Hopper landing accuracy was not found in the sources reviewed. Option (d), full ISRU deposition, is deferred per DEC-001. FarView's ISRU manufacturing rovers are the published precedent (Polidan et al. 2024).

No measured rover placement accuracy was found in the sources reviewed. The DEX requirements, <= 30 cm and <= 19 cm from planarity (published), are requirements. They are not a measured placement of this rover. Meeting DEC-009 is a separate requirement from the traverse speed.

| Option | What it does | 500 m ring | DEC-009 0.05-0.20 m core tolerance | Role |
| --- | --- | --- | --- | --- |
| (a) utility rover | Deploys wired 6x4 core strips or tethers and carries the 8 halo units to the 500 m ring | yes, by driving (planning estimate) | A separate requirement. Not measured. Precedent: FARSIDE unreels tethers; DEX places sub-arrays with an arm (published) | recommended baseline |
| (b) lander crane or arm | Places hardware from the lander | reach to 500 m: not found in the sources reviewed; treated as unable to reach the ring | Core only, and only if the arm can meet the tolerance. Reach: not found in the sources reviewed | alternative, core only |
| (c) ballistic or hopper drop | Drops the halo units | a drop is not a placement to a tolerance | Cannot guarantee 0.05-0.20 m. Hopper landing accuracy: not found in the sources reviewed | not the baseline |
| (d) ISRU deposition | Manufactures the array on the surface | deferred | Deferred per DEC-001. FarView ISRU manufacturing rovers (published; Polidan et al. 2024) | deferred |

The serpentine is 4 x 85 m + 3 x 17 m = 391.000 m (calculated). The center-to-corner distance is sqrt(42.5^2 + 25.5^2) = 49.563091 m (calculated). The core round trip is 2 x 49.563091 + 391.000 = 490.126182 m (calculated). The halo chord is 2 x 500 x sin(pi/8) = 382.683432 m (calculated). The open tour is 1000 + 7 x 382.683432 = 3678.784027 m (calculated). The closed tour, the radial out-and-back plus 8 chords, is 4061.467459 m (calculated). One-at-a-time radial round trips are 8 x 2 x 500 = 8000.000 m (calculated). The transit from the serpentine's end corner to the nearest halo unit is 452.076585 m (calculated). The baseline, core round trip + 2 x transit + open tour, is 5073.063379 m (calculated). The core-only return along the deployed rows is 881.126182 m (calculated) and is not added into the baseline.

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

The FARSIDE implied speeds are 0.01190476 m/s from 5 m / 7 min, 0.02777778 m/s from 5 m / 3 min, and 0.02083333 m/s from 5 m / 4 min (calculated from published figures). The timing row uses 5 m / 7 min. At 0.05 m/s the baseline traverse is 28.1837 h (calculated), a fraction 0.079615 of 354 h. Adding 32 h of placement stops makes 60.1837 h, a fraction 0.170010 of 354 h (calculated). At the 5 m / 7 min speed the same total is 150.3715 h, a fraction 0.424778 of 354 h (calculated). All four baseline totals for one P32 sit inside one 354 h window. The published FARSIDE traverse of about 45 km is a different array. The 32 h allowance is for one cluster of 32 elements and is not scaled here.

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

| Speed (m/s) | Traverse (h) | Stops (h) | Total (h) | Fraction of 354 h |
| --- | --- | --- | --- | --- |
| 0.05000000 | 28.1837 | 32.0000 | 60.1837 | 0.170010 |
| 0.10000000 | 14.0918 | 32.0000 | 46.0918 | 0.130203 |
| 0.25000000 | 5.6367 | 32.0000 | 37.6367 | 0.106318 |
| 0.01190476 | 118.3715 | 32.0000 | 150.3715 | 0.424778 |

## 7. Orbital data relay

P32 correlator output is 7.936 Mbit/s (calculated; `correlator_mbit_s(32)`). The volume is 85.7088 GB per 24 h (calculated; `gb_per_24h(32)`) and 1264.2048 GB per 354 h (calculated). 354 h is 14.75 Earth days (calculated). DEC-001 quotes about 14.77 days. The two statements are left side by side. A duty of 0.05 multiplies the rate by 20 and produces 158.720000 Mbit/s (calculated). A duty of 0.15 multiplies it by 6.666667 (calculated). The published 8 Mbit/s FARSIDE link and the published 43 Mbit/s DEX return are the comparison rates. At duty 0.85 the burst is 9.336471 Mbit/s, 1.167059 times 8 Mbit/s (calculated). At duty 0.05 the burst is 19.840000 times 8 Mbit/s and 3.691163 times 43 Mbit/s (calculated). A high-duty relay stays near the published Ka-band and FARSIDE rates. A 5% duty does not.

| Duty | Duty label | Burst (Mbit/s) | Multiplier | Burst / 8 Mbit/s | Burst / 43 Mbit/s |
| --- | --- | --- | --- | --- | --- |
| 1.00 | continuous reference; burst equals the correlator rate | 7.936000 | 1.000000 | 0.992000 | 0.184558 |
| 0.85 | published FARSIDE: Lunar Gateway in view 85% of the time | 9.336471 | 1.176471 | 1.167059 | 0.217127 |
| 0.80 | high-duty relay, planning estimate | 9.920000 | 1.250000 | 1.240000 | 0.230698 |
| 0.15 | single low orbiter, planning estimate | 52.906667 | 6.666667 | 6.613333 | 1.230388 |
| 0.10 | single low orbiter, planning estimate | 79.360000 | 10.000000 | 9.920000 | 1.845581 |
| 0.05 | single low orbiter, planning estimate | 158.720000 | 20.000000 | 19.840000 | 3.691163 |

Outage buffers at the correlator rate are 7.1424 GB in 2 h, 42.8544 GB in 12 h, 85.7088 GB in 24 h, and 1264.2048 GB in 354 h (calculated). FARSIDE's 192 GB, about 3 days at the FARSIDE full rate (published), is a statement about that mission. It is not a P32 measurement. A 354 h outage is the no-contact night. A high-duty relay does not have to store that whole night if the gaps stay short. The gap table applies planning-estimate duties, and the published 0.85 figure as a sensitivity case, to the published 10 h and 24 h periods. It is not a measured far-side contact duty.

| Outage (h) | Buffer (GB) | Label |
| --- | --- | --- |
| 2 | 7.1424 | calculated |
| 12 | 42.8544 | calculated |
| 24 | 85.7088 | calculated |
| 354 | 1264.2048 | calculated |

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

Three relay architectures are compared, and none is given a terminal mass. (1) An Earth-Moon L2 halo relay, Queqiao, about 65,000 km beyond the Moon (published), or a 24 h elliptical frozen orbit, Queqiao-2 (published). Lunar Pathfinder's published orbit is the 10 h elliptical frozen orbit above, with store-and-forward, S-band toward lunar assets, and X-band toward Earth. (2) A single low polar lunar orbiter, with a planning-estimate contact duty of 5-15%. (3) The carrier: Ka-band versus optical. DEX publishes an 8 Mbps forward Ka-band link and a 43 Mbps return. FarView states that the full observatory data volume will likely require a dedicated optical link to Earth (published).

ITU-R RA.479-5 (2003) recommends that radiocommunication in the shielded zone of the Moon be limited to 2000-3000 MHz, and that an alternative band at least 1 GHz wide be identified for time-coordinated operation between radio astronomy and lunar communication systems. Annex 1 states that the frequencies most acceptable to radio astronomers for transmissions on the Moon are the higher ones, the range above 25 GHz, with caveats on molecular lines. Optical links are not addressed in RA.479-5 in the text reviewed. Any RF relay transmitting during science observing must respect the shielded-zone guidance and time-coordinated windows. The DEC-007 element emissions budget applies to the relay terminal electronics. An S-band lunar service, if it uses the 2-3 GHz range, falls in the band RA.479-5 recommends limiting. This study did not check a specific Pathfinder channel frequency against that band. S-band remains an alternative, not the baseline.

## 8. Comparison and recommendation

The reference P32 totals, 755.8592 kg to 2593.5284 kg (calculated), are a small fraction of the 12-15 t published NASA range and of the 100 t published SpaceX target. One landing of any of those capacities covers one cluster in this sum (calculated). The sum omits the unsourced hardware. The 500 kg allowance is the sensitivity case for that omission, not a design mass. At 100 clusters the high-battery, 500 kg, per-cluster-deployer case needs 3 landings of the 100 t target (calculated). Sharing the deployer does not bring that case down to 2.

Option (a) is the only placement option that both reaches the 500 m ring on a stated method and can be given the DEC-009 tolerance as a requirement. (b) stops at the core. (c) does not guarantee the tolerance. (d) is deferred. The baseline distance, 5073.063379 m, is far below the published FARSIDE traverse of about 45 km, and with stops it still fits inside 354 h at every speed in the timing table (calculated). That fit is not a measurement of driving on the regolith.

On the relay, duty 0.80 and the published 0.85 case keep the burst between 9.336471 Mbit/s and 9.920000 Mbit/s (calculated), next to the published 8 Mbit/s and well under the published 43 Mbit/s. Duty 0.05 does not. The recommended carrier is therefore a high-duty far-side relay, Earth-Moon L2 or an elliptical frozen orbit, with store-and-forward buffering sized from the gap table, using optical or Ka-band. Optical is the carrier FarView associates with a full observatory, and RA.479-5 does not address it. Ka-band sits in the "above 25 GHz" range Annex 1 calls most acceptable, with the molecular-line caveats. A single low polar orbiter and an S-band relay stay as alternatives.

The decision is reversible. Re-evaluation triggers, to be recorded in [issue #13](https://github.com/PixnBits/lunar-21cm-array/issues/13): a sourced mass for the solar array, power conditioning, electronics, correlator, thermal hardware, relay terminal, or core wiring that moves a total across a lander capacity; a measured lunar cargo delivery; a measured rover placement against the DEC-009 0.05-0.20 m tolerance; a sourced crane reach or hopper landing accuracy; a sourced contact duty for a far-side equatorial site; a sourced optical-terminal mass or power; a terrain route that invalidates the straight-line budget.

## 9. Gaps

- P32 solar-array, power-conditioning, electronics, correlator, and thermal masses: not found in the sources reviewed. The 500 kg allowance is an unsourced planning estimate.
- Relay-terminal mass and core-wiring mass: not found in the sources reviewed. Both are left out of the sum.
- Optical relay terminal mass and power: not found in the sources reviewed.
- Relay contact duty for a far-side equatorial site, including Lunar Pathfinder and a polar orbiter: not found in the sources reviewed.
- Rover placement accuracy: not measured in the sources reviewed.
- Lander crane or arm reach to 500 m: not found in the sources reviewed.
- Hopper landing accuracy: not found in the sources reviewed.
- Starship lunar cargo performance is not demonstrated in the sources reviewed. The 100 t, 12-15 t, 10 t, and 50 t figures are targets, requirements, or planning-estimate cases.
- Terrain and obstacle routing are not modeled.
- P32 stowed volume: not found in the sources reviewed, so the published 8 m by 22 m envelope was not applied.

## 10. Decision

Adopt Starship-class cargo delivery of one P32 cluster, option (a) for placement, and a high-duty far-side relay with store-and-forward buffering. The carrier is optical or Ka-band, subject to RA.479-5 and DEC-007. The decision is reversible. Alternatives (b), (c), and (d), a single low polar orbiter, and an S-band relay remain stated. The record is DEC-010. Real hardware, deployment trials, transmitters, and RF emission tests require Nick's explicit go. This study operates none of them.

## 11. References

- SpaceX, Starship Users Guide, Revision 1.0, March 2020. https://web.mit.edu/2.70/Reading%20Materials/SpaceX%20%20Starship_users_guide_v1.pdf
- SpaceX Moon page. https://www.spacex.com/humanspaceflight/moon
- SpaceNews, 2024-01-22, "Blue Origin and SpaceX start work on cargo versions of crewed lunar landers".
- Burns et al. 2019, FARSIDE. https://arxiv.org/abs/1907.05407
- Polidan et al. 2024, FarView. https://arxiv.org/abs/2404.03840
- Burns et al. 2026, FarView science and array architecture. https://arxiv.org/abs/2601.16170
- Brinkerink et al. 2025, DEX. https://arxiv.org/abs/2504.03418
- Saliwanchik et al. 2024, LuSEE-Night. https://arxiv.org/abs/2407.07173
- ITU-R RA.479-5 (05/2003). https://www.itu.int/rec/R-REC-RA.479/
- Queqiao-2 system design paper abstract, journal26.magtechjournal.com abstract11590. The 300 km by 8600 km, 54.8 deg description is a secondary Wikipedia figure and is labeled as such in Section 2.
- This repository: `docs/pathfinder-reference-v1.md` (DEC-005), `docs/halo-link-v1.md` (DEC-006), `docs/emissions-budget-v1.md` (DEC-007), `docs/beamformer-cal-v1.md` (DEC-009).
