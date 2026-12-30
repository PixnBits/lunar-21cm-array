# Far-side relay contact duty (v1)

This study calculates far-side contact duty, blackout, store-and-forward buffer, and burst rate for northern and southern Earth-Moon L2 halos, 12 h and 24 h elliptical frozen orbits, and low polar orbiters. It supplies the contact duty that [`docs/delivery-relay-v1.md`](delivery-relay-v1.md) records as not found in the sources reviewed. DEC-010 remains the adopted decision. Issue #13 remains open ([PixnBits/lunar-21cm-array#13](https://github.com/PixnBits/lunar-21cm-array/issues/13)). No contact duty in this file is measured.

The adopted decision is unchanged: Starship-class cargo delivery of one P32 cluster, a utility rover, and a high-duty far-side relay with store-and-forward buffering. The numbers below are the calculated contact fractions that decision was missing.

## Geometry and constants

The Moon is a sphere of radius 1738.0 km (published, `sim.halo_link`, NASA GSFC SpaceMath). The Moon-fixed frame has its origin at the lunar center, +X toward the mean sub-Earth point (longitude 0), +Y toward east (longitude 90), and +Z toward north. Longitude 180 is the anti-Earth direction. Sites are fixed in the Earth-Moon rotating frame. Libration is ignored.

Elevation is the angle of the site-to-spacecraft vector above the local horizontal. A site is in contact when the elevation is at least the mask. On the sphere, a non-negative mask is also an unblocked line of sight. The baseline mask is 10 deg. The 5 deg and 20 deg masks are the sensitivity cases. All three masks are planning estimates.

Published constants, cited by name: lunar GM 4902.800066 km^3/s^2 and terrestrial GM 398600.435436 km^3/s^2 (Folkner et al., JPL IPN Progress Report 42-196, 2014, DE430); sidereal month 27.321661 d and mean Earth-Moon distance 384400 km (NASA GSFC lunar fact sheet). The sidereal month is 655.719864 h (calculated). The equatorial night is 354 h (published, `sim.night_power_sizing`). The P32 correlator rate is 7.936000 Mbit/s (calculated, `sim.delivery_relay`). One GB is 1e9 bytes (calculated).

The Earth-Moon mass parameter is mu = GM_Moon / (GM_Earth + GM_Moon) = 0.012150584270 (calculated). The collinear L2 point solves the circular restricted three-body quintic

gamma^5 + (3 - mu) gamma^4 + (3 - 2 mu) gamma^3 - mu gamma^2 - 2 mu gamma - mu = 0

for the Moon-centered distance in units of the mean Earth-Moon distance. The distance used here is 64514.9070 km from the lunar center (calculated). Queqiao's published halo, about 65,000 km beyond the Moon, is a separate figure in [`docs/delivery-relay-v1.md`](delivery-relay-v1.md).

The halo is the linear CR3BP model about that point, applied at finite amplitude as a planning model. The linear period is 14.668199 d and kappa is 2.912604 (both calculated). Planning amplitudes are A_x = 12000 km (radial, positive toward Earth from L2) and A_z = 20000 km (out of plane). A_y = kappa A_x = 34951.2496 km (calculated). In the rotating frame, x = -r_L2 + A_x cos theta, y = A_y sin theta, and z = +A_z cos theta or z = -A_z cos theta. The northern halo uses the positive sign. Theta is zero at the epoch. Earth is fixed at (+384400, 0, 0) km.

The elliptical cases are two-body Keplerian. Eccentricity 0.65 and the periods 12 h and 24 h are planning estimates. The 24 h period is the published Queqiao-2 period class; these elements are a trade case, not a reconstructed Queqiao-2 state. Inclination is the classical critical inclination, acos(1/sqrt(5)) = 63.434949 deg (calculated). Treating that angle as a lunar frozen inclination is a planning estimate. Argument of periapsis 90 deg places apoapsis in the southern hemisphere, and 270 deg places it in the northern hemisphere (planning estimates). The node and the initial mean anomaly are zero. Orbits are propagated in an inertial frame that matches the Moon-fixed frame at the epoch, and the sites rotate at the sidereal rate, so one sidereal month carries the orbit plane across the surface. The 12 h semi-major axis is 6142.5775 km, with periapsis radius 2149.9021 km (altitude 411.9021 km) and apoapsis radius 10135.2529 km (altitude 8397.2529 km). The 24 h semi-major axis is 9750.7340 km, with periapsis radius 3412.7569 km (altitude 1674.7569 km) and apoapsis radius 16088.7112 km (altitude 14350.7112 km). Those radii and altitudes are calculated. Both periapses clear the surface.

The polar cases are circular, at altitudes 100 km and 500 km (planning estimates), inclination 90 deg, in one inertial plane. Mean anomalies are 0 for one spacecraft, 0 and 180 deg for two, and 0, 120, and 240 deg for three. A site is in contact when any spacecraft is. The periods are 1.964145 h and 2.639037 h (calculated).

The coarse step is 60 s (planning estimate). Halo and ELFO mask crossings are bisected to 0.0100 s. Circular polar contact uses the central-angle test u ≥ R cos(gamma_max), where u is the spacecraft position dotted with the rotating site and divided by the orbital radius. |du/dt| is bounded by the sum of the orbital angular rate and the site's rotational rate. Crossings are resolved to the same 0.0100 s. The longest blackout treats the sidereal month as a circle, so a gap that crosses the endpoint is one gap. The spacecraft state does not repeat at that endpoint. The CSV also stores a 354 h linear prefix from this epoch. That prefix is calculated, it is not wrapped, and it is not repeated in the tables below.

The gap buffer is the correlator volume over the longest circular blackout. The peak buffer is the peak-to-peak depth of a running balance that fills continuously at 7.936000 Mbit/s and drains, during site contact only, at the burst rate 7.936000/D. The balance is shifted so its minimum is zero. Joint duty requires the same spacecraft to see the site and to keep a clear line of sight to Earth. The burst uses the site-contact duty.

| Item | Value | Unit | Label |
| --- | --- | --- | --- |
| Lunar GM | 4902.800066 | km^3/s^2 | published, DE430 |
| Terrestrial GM | 398600.435436 | km^3/s^2 | published, DE430 |
| Mean Earth-Moon distance | 384400 | km | published |
| Sidereal period | 27.321661 | d | published |
| Sidereal period | 655.719864 | h | calculated |
| Lunar radius | 1738.0 | km | published |
| Equatorial night | 354 | h | published |
| P32 correlator rate | 7.936000 | Mbit/s | calculated |
| Mass parameter mu | 0.012150584270 | 1 | calculated |
| L2 distance from the Moon | 64514.9070 | km | calculated |
| Linear halo period | 14.668199 | d | calculated |
| Halo kappa | 2.912604 | 1 | calculated |
| Halo A_y | 34951.2496 | km | calculated |
| Critical inclination | 63.434949 | deg | calculated |
| FARSIDE Gateway duty | 0.85 | 1 | published |
| Burst at duty 0.85 | 9.336471 | Mbit/s | calculated |
| Low duty | 0.05 | 1 | planning estimate |
| Burst at duty 0.05 | 158.720000 | Mbit/s | calculated |

| Site | ID | Latitude (deg) | Longitude (deg) | Role | Label |
| --- | --- | --- | --- | --- | --- |
| Isaev | ISAEV | -17.5000 | 147.9000 | adopted rank 1 | published catalog coordinate |
| Mare Moscoviense | MARE_MOSCOVIENSE | 27.7000 | 151.6000 | adopted rank 2 | published catalog coordinate |
| Tsiolkovsky | TSIOLKOVSKY | -22.3000 | 128.8000 | adopted rank 3 | published catalog coordinate |
| Equatorial 180 | EQUATORIAL_180 | 0.0000 | 180.0000 | planning reference point | planning estimate |

## Baseline at 10 deg

Duty D is the fraction of the sidereal month with site contact (calculated). Joint D is the fraction on which the same spacecraft also sees Earth (calculated). The published FARSIDE Gateway duty of 0.85 produces a burst of 9.336471 Mbit/s (Burns et al. 2019, cited in [`docs/delivery-relay-v1.md`](delivery-relay-v1.md); burst calculated). The planning-estimate low duty of 0.05 produces 158.720000 Mbit/s (calculated). Both comparisons use `sim.delivery_relay.burst_mbit_s`.

| Site | Orbit | D | Joint D | Continuous | Blackout (h) | Gap buffer (GB) | Peak buffer (GB) | Burst (Mbit/s) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Isaev | L2 halo, northern | 1.000000 | 1.000000 | yes | 0.000000 | 0.0000 | 0.0000 | 7.936000 |
| Mare Moscoviense | L2 halo, northern | 1.000000 | 1.000000 | yes | 0.000000 | 0.0000 | 0.0000 | 7.936000 |
| Tsiolkovsky | L2 halo, northern | 0.825242 | 0.825242 | no | 66.465686 | 237.3623 | 237.3623 | 9.616577 |
| Equatorial 180 | L2 halo, northern | 1.000000 | 1.000000 | yes | 0.000000 | 0.0000 | 0.0000 | 7.936000 |
| Isaev | L2 halo, southern | 1.000000 | 1.000000 | yes | 0.000000 | 0.0000 | 0.0000 | 7.936000 |
| Mare Moscoviense | L2 halo, southern | 1.000000 | 1.000000 | yes | 0.000000 | 0.0000 | 0.0000 | 7.936000 |
| Tsiolkovsky | L2 halo, southern | 0.856893 | 0.856893 | no | 46.919072 | 167.5574 | 181.9768 | 9.261367 |
| Equatorial 180 | L2 halo, southern | 1.000000 | 1.000000 | yes | 0.000000 | 0.0000 | 0.0000 | 7.936000 |
| Isaev | ELFO 12 h, apoapsis south | 0.378072 | 0.364237 | no | 145.567077 | 519.8491 | 704.2714 | 20.990712 |
| Mare Moscoviense | ELFO 12 h, apoapsis south | 0.054302 | 0.035671 | no | 165.438981 | 590.8157 | 593.8880 | 146.145082 |
| Tsiolkovsky | ELFO 12 h, apoapsis south | 0.404155 | 0.396450 | no | 141.511687 | 505.3665 | 676.9605 | 19.636035 |
| Equatorial 180 | ELFO 12 h, apoapsis south | 0.262801 | 0.241664 | no | 144.949710 | 517.6444 | 778.8153 | 30.197742 |
| Isaev | ELFO 12 h, apoapsis north | 0.086036 | 0.069603 | no | 132.456282 | 473.0279 | 587.7144 | 92.240402 |
| Mare Moscoviense | ELFO 12 h, apoapsis north | 0.432443 | 0.420868 | no | 145.729202 | 520.4281 | 633.6736 | 18.351548 |
| Tsiolkovsky | ELFO 12 h, apoapsis north | 0.067937 | 0.059695 | no | 159.788200 | 570.6356 | 570.6356 | 116.814329 |
| Equatorial 180 | ELFO 12 h, apoapsis north | 0.257354 | 0.237778 | no | 156.786141 | 559.9147 | 800.2721 | 30.836848 |
| Isaev | ELFO 24 h, apoapsis south | 0.428064 | 0.418542 | no | 145.489537 | 519.5722 | 647.8219 | 18.539265 |
| Mare Moscoviense | ELFO 24 h, apoapsis south | 0.097541 | 0.088019 | no | 136.953936 | 489.0899 | 489.0899 | 81.360642 |
| Tsiolkovsky | ELFO 24 h, apoapsis south | 0.456791 | 0.449832 | no | 122.243497 | 436.5560 | 596.5703 | 17.373358 |
| Equatorial 180 | ELFO 24 h, apoapsis south | 0.322299 | 0.312776 | no | 120.757651 | 431.2497 | 745.5611 | 24.623127 |
| Isaev | ELFO 24 h, apoapsis north | 0.139165 | 0.131777 | no | 85.219999 | 304.3377 | 484.0123 | 57.026012 |
| Mare Moscoviense | ELFO 24 h, apoapsis north | 0.477112 | 0.470037 | no | 100.108525 | 357.5076 | 558.7751 | 16.633394 |
| Tsiolkovsky | ELFO 24 h, apoapsis north | 0.113605 | 0.107985 | no | 111.486869 | 398.1419 | 415.8388 | 69.856089 |
| Equatorial 180 | ELFO 24 h, apoapsis north | 0.311180 | 0.303792 | no | 97.056472 | 346.6081 | 757.3700 | 25.502919 |
| Isaev | Polar 100 km, 1 sat | 0.006590 | 0.000000 | no | 287.590056 | 1027.0416 | 1027.0416 | 1204.337980 |
| Mare Moscoviense | Polar 100 km, 1 sat | 0.007089 | 0.000000 | no | 284.082385 | 1014.5150 | 1014.5150 | 1119.504305 |
| Tsiolkovsky | Polar 100 km, 1 sat | 0.006784 | 0.000000 | no | 285.684599 | 1020.2368 | 1022.5824 | 1169.866305 |
| Equatorial 180 | Polar 100 km, 1 sat | 0.006322 | 0.000000 | no | 287.720566 | 1027.5077 | 1029.8935 | 1255.260605 |
| Isaev | Polar 100 km, 2 sat | 0.013181 | 0.000000 | no | 285.643481 | 1020.0900 | 1020.0900 | 602.078393 |
| Mare Moscoviense | Polar 100 km, 2 sat | 0.014213 | 0.000000 | no | 282.135907 | 1007.5637 | 1007.5637 | 558.367766 |
| Tsiolkovsky | Polar 100 km, 2 sat | 0.013568 | 0.000000 | no | 284.710807 | 1016.7592 | 1016.7592 | 584.917625 |
| Equatorial 180 | Polar 100 km, 2 sat | 0.012529 | 0.000000 | no | 287.717027 | 1027.4950 | 1029.3043 | 633.422176 |
| Isaev | Polar 100 km, 3 sat | 0.019760 | 0.000000 | no | 285.559652 | 1019.7906 | 1019.7906 | 401.618588 |
| Mare Moscoviense | Polar 100 km, 3 sat | 0.021322 | 0.000000 | no | 281.490754 | 1005.2598 | 1005.5513 | 372.196677 |
| Tsiolkovsky | Polar 100 km, 3 sat | 0.020374 | 0.000000 | no | 284.197190 | 1014.9250 | 1014.9250 | 389.517141 |
| Equatorial 180 | Polar 100 km, 3 sat | 0.018874 | 0.000000 | no | 287.072447 | 1025.1931 | 1026.7516 | 420.471853 |
| Isaev | Polar 500 km, 1 sat | 0.046901 | 0.011705 | no | 214.691007 | 766.7045 | 770.6909 | 169.207542 |
| Mare Moscoviense | Polar 500 km, 1 sat | 0.051021 | 0.016723 | no | 203.976737 | 728.4417 | 741.6751 | 155.543776 |
| Tsiolkovsky | Polar 500 km, 1 sat | 0.048399 | 0.030559 | no | 211.320844 | 754.6690 | 758.4822 | 163.971684 |
| Equatorial 180 | Polar 500 km, 1 sat | 0.044384 | 0.000000 | no | 220.287844 | 786.6919 | 795.1033 | 178.803452 |
| Isaev | Polar 500 km, 2 sat | 0.093626 | 0.023255 | no | 213.900486 | 763.8814 | 768.3203 | 84.762590 |
| Mare Moscoviense | Polar 500 km, 2 sat | 0.101657 | 0.033486 | no | 202.687845 | 723.8388 | 732.5730 | 78.066105 |
| Tsiolkovsky | Polar 500 km, 2 sat | 0.096787 | 0.060963 | no | 210.023623 | 750.0364 | 753.9977 | 81.994790 |
| Equatorial 180 | Polar 500 km, 2 sat | 0.088911 | 0.000000 | no | 218.992277 | 782.0652 | 788.6160 | 89.257654 |
| Isaev | Polar 500 km, 3 sat | 0.140499 | 0.034926 | no | 213.053092 | 760.8552 | 766.0152 | 56.484293 |
| Mare Moscoviense | Polar 500 km, 3 sat | 0.152660 | 0.050236 | no | 203.113529 | 725.3590 | 732.7443 | 51.984848 |
| Tsiolkovsky | Polar 500 km, 3 sat | 0.145215 | 0.091472 | no | 209.594300 | 748.5032 | 752.2312 | 54.650008 |
| Equatorial 180 | Polar 500 km, 3 sat | 0.133415 | 0.000000 | no | 219.410462 | 783.5586 | 786.6013 | 59.483681 |

| Duty | Meaning | Burst (Mbit/s) | Label |
| --- | --- | --- | --- |
| 0.85 | published FARSIDE Gateway visibility | 9.336471 | burst calculated |
| 0.05 | planning-estimate low duty | 158.720000 | burst calculated |

The northern and southern halos are in continuous contact at Isaev, Mare Moscoviense, and the equatorial reference (calculated duty 1.000000, burst 7.936000 Mbit/s, both buffers 0.0000 GB). That burst is below the 9.336471 Mbit/s Gateway reference. Earth line of sight from either halo is continuous, and the minimum Earth margin is 14926.1876 km (calculated). Tsiolkovsky is the exception at 10 deg. Its minimum elevation is 5.6411 deg on the northern halo and 8.1606 deg on the southern halo (calculated), so the 10 deg mask opens a blackout. Northern duty is 0.825242, the blackout is 66.465686 h, and the peak buffer is 237.3623 GB. Southern duty is 0.856893, the blackout is 46.919072 h, and the peak buffer is 181.9768 GB. The southern burst, 9.261367 Mbit/s, is below 9.336471 Mbit/s. The northern burst, 9.616577 Mbit/s, is above it. At the 5 deg mask both Tsiolkovsky halo duties are 1.000000 (calculated).

ELFO duty follows the apoapsis hemisphere. Isaev on the 12 h southern-apoapsis orbit has duty 0.378072 and burst 20.990712 Mbit/s. Mare Moscoviense on that orbit has duty 0.054302 and burst 146.145082 Mbit/s, next to the 158.720000 Mbit/s low-duty reference. The same site on the 12 h northern-apoapsis orbit has duty 0.432443 and burst 18.351548 Mbit/s. The highest ELFO duty in the baseline is Mare Moscoviense on the 24 h northern-apoapsis orbit, 0.477112, with burst 16.633394 Mbit/s. Baseline ELFO blackouts run from 85.219999 h to 165.438981 h, and peak buffers run from 415.8388 GB to 800.2721 GB (calculated). Where the peak buffer exceeds the gap buffer, the running balance is deeper than the single longest gap. The buffer sized for flight is the peak.

One polar plane does not close the multi-day gap. At 100 km and 10 deg, Isaev's duty is 0.006590, 0.013181, and 0.019760 for one, two, and three satellites. The longest blackout stays between 285.559652 h and 287.590056 h, and the peak buffer stays between 1019.7906 GB and 1027.0416 GB. The bursts are 1204.337980, 602.078393, and 401.618588 Mbit/s, all above the 158.720000 Mbit/s reference. Joint duty is 0.000000 on every 100 km row: the spacecraft sees the far-side site while the Earth line of sight is blocked, so the site-contact burst cannot be radiated to Earth on that pass. At 500 km the three adopted sites have joint duty above zero, and the equatorial reference remains at joint duty 0.000000. Three satellites at 500 km give Isaev duty 0.140499, blackout 213.053092 h, peak buffer 766.0152 GB, and burst 56.484293 Mbit/s. That burst lies between the two references. Adding satellites in the same plane raises duty nearly in proportion to the count and leaves a blackout of several days.

For two antipodal polar satellites, the calculated minimum of the best elevation is the same at all four sites: -43.3982 deg at 100 km and -37.8324 deg at 500 km. The nearer spacecraft reaches a 90 deg central angle.

## Elevation mask, slant range, and Earth line of sight

| Site | Orbit | D at 5 deg | D at 10 deg | D at 20 deg |
| --- | --- | --- | --- | --- |
| Isaev | L2 halo, northern | 1.000000 | 1.000000 | 1.000000 |
| Isaev | L2 halo, southern | 1.000000 | 1.000000 | 1.000000 |
| Isaev | ELFO 12 h, apoapsis south | 0.420412 | 0.378072 | 0.294299 |
| Isaev | ELFO 12 h, apoapsis north | 0.123545 | 0.086036 | 0.043976 |
| Isaev | ELFO 24 h, apoapsis south | 0.474929 | 0.428064 | 0.342574 |
| Isaev | ELFO 24 h, apoapsis north | 0.184870 | 0.139165 | 0.076577 |
| Isaev | Polar 100 km, 1 sat | 0.010874 | 0.006590 | 0.002713 |
| Isaev | Polar 100 km, 2 sat | 0.021743 | 0.013181 | 0.005427 |
| Isaev | Polar 100 km, 3 sat | 0.032668 | 0.019760 | 0.008144 |
| Isaev | Polar 500 km, 1 sat | 0.060975 | 0.046901 | 0.027520 |
| Isaev | Polar 500 km, 2 sat | 0.122303 | 0.093626 | 0.054923 |
| Isaev | Polar 500 km, 3 sat | 0.183291 | 0.140499 | 0.082376 |
| Mare Moscoviense | L2 halo, northern | 1.000000 | 1.000000 | 1.000000 |
| Mare Moscoviense | L2 halo, southern | 1.000000 | 1.000000 | 1.000000 |
| Mare Moscoviense | ELFO 12 h, apoapsis south | 0.075330 | 0.054302 | 0.028532 |
| Mare Moscoviense | ELFO 12 h, apoapsis north | 0.478633 | 0.432443 | 0.349742 |
| Mare Moscoviense | ELFO 24 h, apoapsis south | 0.125579 | 0.097541 | 0.059142 |
| Mare Moscoviense | ELFO 24 h, apoapsis north | 0.527160 | 0.477112 | 0.388529 |
| Mare Moscoviense | Polar 100 km, 1 sat | 0.011774 | 0.007089 | 0.002924 |
| Mare Moscoviense | Polar 100 km, 2 sat | 0.023498 | 0.014213 | 0.005851 |
| Mare Moscoviense | Polar 100 km, 3 sat | 0.035250 | 0.021322 | 0.008787 |
| Mare Moscoviense | Polar 500 km, 1 sat | 0.066769 | 0.051021 | 0.029657 |
| Mare Moscoviense | Polar 500 km, 2 sat | 0.132996 | 0.101657 | 0.059324 |
| Mare Moscoviense | Polar 500 km, 3 sat | 0.199801 | 0.152660 | 0.089059 |
| Tsiolkovsky | L2 halo, northern | 1.000000 | 0.825242 | 0.688097 |
| Tsiolkovsky | L2 halo, southern | 1.000000 | 0.856893 | 0.650332 |
| Tsiolkovsky | ELFO 12 h, apoapsis south | 0.448497 | 0.404155 | 0.321411 |
| Tsiolkovsky | ELFO 12 h, apoapsis north | 0.094701 | 0.067937 | 0.035597 |
| Tsiolkovsky | ELFO 24 h, apoapsis south | 0.501322 | 0.456791 | 0.364721 |
| Tsiolkovsky | ELFO 24 h, apoapsis north | 0.147701 | 0.113605 | 0.066258 |
| Tsiolkovsky | Polar 100 km, 1 sat | 0.011243 | 0.006784 | 0.002799 |
| Tsiolkovsky | Polar 100 km, 2 sat | 0.022485 | 0.013568 | 0.005599 |
| Tsiolkovsky | Polar 100 km, 3 sat | 0.033705 | 0.020374 | 0.008406 |
| Tsiolkovsky | Polar 500 km, 1 sat | 0.063313 | 0.048399 | 0.028320 |
| Tsiolkovsky | Polar 500 km, 2 sat | 0.126588 | 0.096787 | 0.056697 |
| Tsiolkovsky | Polar 500 km, 3 sat | 0.189804 | 0.145215 | 0.085029 |
| Equatorial 180 | L2 halo, northern | 1.000000 | 1.000000 | 1.000000 |
| Equatorial 180 | L2 halo, southern | 1.000000 | 1.000000 | 1.000000 |
| Equatorial 180 | ELFO 12 h, apoapsis south | 0.311969 | 0.262801 | 0.129773 |
| Equatorial 180 | ELFO 12 h, apoapsis north | 0.306428 | 0.257354 | 0.126390 |
| Equatorial 180 | ELFO 24 h, apoapsis south | 0.370063 | 0.322299 | 0.205971 |
| Equatorial 180 | ELFO 24 h, apoapsis north | 0.358351 | 0.311180 | 0.197757 |
| Equatorial 180 | Polar 100 km, 1 sat | 0.010429 | 0.006322 | 0.002611 |
| Equatorial 180 | Polar 100 km, 2 sat | 0.020712 | 0.012529 | 0.005156 |
| Equatorial 180 | Polar 100 km, 3 sat | 0.031162 | 0.018874 | 0.007803 |
| Equatorial 180 | Polar 500 km, 1 sat | 0.057911 | 0.044384 | 0.026004 |
| Equatorial 180 | Polar 500 km, 2 sat | 0.115948 | 0.088911 | 0.052139 |
| Equatorial 180 | Polar 500 km, 3 sat | 0.174022 | 0.133415 | 0.078310 |

| Site | Orbit | Minimum elevation (deg) | Slant min (km) | Slant max (km) |
| --- | --- | --- | --- | --- |
| Isaev | L2 halo, northern | 24.3388 | 55078.1052 | 77668.6797 |
| Mare Moscoviense | L2 halo, northern | 27.2372 | 54643.3851 | 78031.0453 |
| Tsiolkovsky | L2 halo, northern | 5.6411 | 55498.1476 | 78076.3436 |
| Equatorial 180 | L2 halo, northern | 60.2079 | 54573.7509 | 77405.3346 |
| Isaev | L2 halo, southern | 26.7319 | 54697.3231 | 77926.7795 |
| Mare Moscoviense | L2 halo, southern | 23.4559 | 55231.5210 | 77628.6364 |
| Tsiolkovsky | L2 halo, southern | 8.1606 | 55020.9888 | 78394.0839 |
| Equatorial 180 | L2 halo, southern | 60.2079 | 54573.7509 | 77405.3346 |
| Isaev | ELFO 12 h, apoapsis south | -89.2238 | 1784.6888 | 9686.5351 |
| Mare Moscoviense | ELFO 12 h, apoapsis south | -89.5489 | 803.2914 | 5682.1635 |
| Tsiolkovsky | ELFO 12 h, apoapsis south | -89.1422 | 1915.1357 | 9686.4420 |
| Equatorial 180 | ELFO 12 h, apoapsis south | -88.9596 | 1344.7142 | 9687.7734 |
| Isaev | ELFO 12 h, apoapsis north | -89.6236 | 983.0498 | 7543.2145 |
| Mare Moscoviense | ELFO 12 h, apoapsis north | -89.9174 | 2068.1762 | 9683.4518 |
| Tsiolkovsky | ELFO 12 h, apoapsis north | -88.4213 | 893.0469 | 6628.6859 |
| Equatorial 180 | ELFO 12 h, apoapsis north | -89.7666 | 1345.7551 | 9686.1429 |
| Isaev | ELFO 24 h, apoapsis south | -88.6661 | 3220.3876 | 15695.5162 |
| Mare Moscoviense | ELFO 24 h, apoapsis south | -89.0042 | 2114.5963 | 10846.9186 |
| Tsiolkovsky | ELFO 24 h, apoapsis south | -88.6152 | 3361.6062 | 15683.0465 |
| Equatorial 180 | ELFO 24 h, apoapsis south | -86.5292 | 2741.7215 | 15683.8989 |
| Isaev | ELFO 24 h, apoapsis north | -89.6826 | 2320.2243 | 13605.0514 |
| Mare Moscoviense | ELFO 24 h, apoapsis north | -89.9882 | 3530.2197 | 15688.1433 |
| Tsiolkovsky | ELFO 24 h, apoapsis north | -87.7838 | 2220.1199 | 12271.2230 |
| Equatorial 180 | ELFO 24 h, apoapsis north | -89.4665 | 2737.1899 | 15694.7184 |
| Isaev | Polar 100 km, 1 sat | -89.8737 | 100.2470 | 368.0380 |
| Mare Moscoviense | Polar 100 km, 1 sat | -89.8440 | 100.0331 | 368.0380 |
| Tsiolkovsky | Polar 100 km, 1 sat | -89.9818 | 100.0324 | 368.0380 |
| Equatorial 180 | Polar 100 km, 1 sat | -90.0000 | 100.0340 | 368.0380 |
| Isaev | Polar 100 km, 2 sat | -43.3982 | 100.2470 | 368.0380 |
| Mare Moscoviense | Polar 100 km, 2 sat | -43.3982 | 100.0331 | 368.0380 |
| Tsiolkovsky | Polar 100 km, 2 sat | -43.3982 | 100.0061 | 368.0380 |
| Equatorial 180 | Polar 100 km, 2 sat | -43.3982 | 100.0000 | 368.0380 |
| Isaev | Polar 100 km, 3 sat | -38.8126 | 100.0269 | 368.0380 |
| Mare Moscoviense | Polar 100 km, 3 sat | -36.2508 | 100.0331 | 368.0380 |
| Tsiolkovsky | Polar 100 km, 3 sat | -37.5908 | 100.0324 | 368.0380 |
| Equatorial 180 | Polar 100 km, 3 sat | -43.3982 | 100.0008 | 368.0380 |
| Isaev | Polar 500 km, 1 sat | -89.9522 | 500.3500 | 1140.1023 |
| Mare Moscoviense | Polar 500 km, 1 sat | -89.8128 | 500.0621 | 1140.1023 |
| Tsiolkovsky | Polar 500 km, 1 sat | -89.8985 | 500.1069 | 1140.1023 |
| Equatorial 180 | Polar 500 km, 1 sat | -90.0000 | 500.1370 | 1140.1023 |
| Isaev | Polar 500 km, 2 sat | -37.8324 | 500.0086 | 1140.1023 |
| Mare Moscoviense | Polar 500 km, 2 sat | -37.8324 | 500.0621 | 1140.1023 |
| Tsiolkovsky | Polar 500 km, 2 sat | -37.8324 | 500.0385 | 1140.1023 |
| Equatorial 180 | Polar 500 km, 2 sat | -37.8324 | 500.0000 | 1140.1023 |
| Isaev | Polar 500 km, 3 sat | -32.3515 | 500.0082 | 1140.1023 |
| Mare Moscoviense | Polar 500 km, 3 sat | -29.2264 | 500.0167 | 1140.1023 |
| Tsiolkovsky | Polar 500 km, 3 sat | -30.8672 | 500.0022 | 1140.1023 |
| Equatorial 180 | Polar 500 km, 3 sat | -37.8324 | 500.0242 | 1140.1023 |

| Orbit | Earth-LOS duty | Continuous | Minimum margin (km) |
| --- | --- | --- | --- |
| L2 halo, northern | 1.000000 | yes | 14926.1876 |
| L2 halo, southern | 1.000000 | yes | 14926.1876 |
| ELFO 12 h, apoapsis south | 0.976126 | no | -1716.6385 |
| ELFO 12 h, apoapsis north | 0.977584 | no | -1643.4719 |
| ELFO 24 h, apoapsis south | 0.990478 | no | -1670.1803 |
| ELFO 24 h, apoapsis north | 0.992612 | no | -1290.7140 |
| Polar 100 km, 1 sat | 0.730074 | no | -1735.3309 |
| Polar 100 km, 2 sat | 1.000000 | yes | -1738.0000 |
| Polar 100 km, 3 sat | 1.000000 | yes | -1737.6003 |
| Polar 500 km, 1 sat | 0.867908 | no | -1724.7941 |
| Polar 500 km, 2 sat | 1.000000 | yes | -1738.0000 |
| Polar 500 km, 3 sat | 1.000000 | yes | -1732.4508 |

Duty at 5 deg is at least the duty at 10 deg, which is at least the duty at 20 deg, for every site and orbit in the sensitivity table (calculated). Slant range during 10 deg contact is given in the slant table. Halo slants stay between 54573.7509 km and 78394.0839 km. The 100 km polar slants run from 100.0000 km to 368.0380 km, and the 500 km polar slants run from 500.0000 km to 1140.1023 km (calculated).

## Sanity checks

| Check | Status | Metric | Unit | Meaning |
| --- | --- | --- | --- | --- |
| kepler_residual | pass | 8.882e-16 | rad | max |E - e sin E - M| on the fixed grid |
| horizon_gamma | pass | 0 | rad | gamma_max(0 deg) minus acos(R / r_orb) |
| l2_axis_elevation | pass | 6.302e-7 | deg | max |numeric elevation - axial closed form| |
| l2_axis_earth_block | pass | -1738.0000 | km | on-axis L2 is occulted; a 20000 km offset is clear |
| spherical_cap | pass | 1.323e-8 | 1 | max |fixed-Moon duty - spherical cap|; tolerance 1e-4 |
| mask_monotonicity | pass | 0 | count | D(5 deg) >= D(10 deg) >= D(20 deg) |
| constellation_monotonicity | pass | 0 | count | D(3 sat) >= D(2 sat) >= D(1 sat) for polar cases |

All seven checks passed (calculated). The Kepler residual on the fixed grid is 8.882e-16 rad. The fixed-Moon spherical-cap duty agrees with the analytical cap to 1.323e-8, inside the 1e-4 tolerance. The on-axis L2 Earth margin is -1738.0000 km. A 20000 km offset from that axis is clear.

## Limitations

The halo is an analytical linear model at the planning amplitudes above. It is not a differentially corrected halo, and it is not a Queqiao state. The elliptical orbits are two-body Keplerian. The propagation omits third-body perturbations, lunar gravity harmonics, and station-keeping. Libration is ignored. Local crater-rim terrain is not masked. The study has no RF link margin and no data-rate calculation beyond the duty-scaled P32 burst. A graze shorter than the 0.0100 s edge tolerance can be missed. Same-plane polar phasing cannot fill the longitude gap left by the sidereal rotation.

Regenerate the tables with `python3 -m sim.relay_orbit`.
