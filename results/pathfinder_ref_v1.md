# Pathfinder reference configurations (v1)

Calculated quantities use `sim.pathfinder_ref`. Planning-estimate inputs are the three layouts, s = 17 m, A_eff = 30 m^2 per element per polarization, B = 10 MHz, t = 1000 h, the global-signal bandwidth of 1 MHz, and the two per-element powers.

## Shared assumptions

z = 51 (planning estimate). nu21 = 1420.405751768 MHz (measured). nu = 27.315495 MHz (calculated). lambda = 10.9752 m (calculated). Tsys = 5000 K * (nu/50 MHz)^-2.5 (planning estimate, published, Polidan et al. 2024 eq. 2; also Burns et al. 2019). At this frequency Tsys = 22665.9 K (calculated). Sky noise only. One polarization.

Flat LCDM, H0 = 67.66 km/s/Mpc and Omega_m h^2 = 0.1424 (measured, published, Mondal and Barkana 2023). Omega_m = 0.311061 (calculated). Dc = 12227.08 Mpc (calculated, midpoint rule, 20000 steps). dDc = 403.32 Mpc for B = 10 MHz (calculated). b_perp = 2135.8 m at k = 0.1 Mpc^-1 (calculated). D2s = 0.44 mK^2 (calculated, published, Mondal and Barkana 2023).

Global-signal trial at 16.3 MHz, B = 1 MHz (planning estimate), t = 1000 h. Tsys = 82399.8 K (calculated). N = 1 radiometer noise = 43.428 mK (calculated). Absorption depth = 40.2 mK (calculated, published, Mondal and Barkana 2023).

The core is much shorter than b_perp, so it samples k = 0.1 Mpc^-1 mainly along the line of sight. Treat D2n as an order-of-magnitude estimate. The halo ring is a sizing placeholder. A_eff is uncertain: Burns et al. 2026 use lambda^2/(4 pi), 32 m^2 at 15 MHz and 4.4 m^2 at 40 MHz (calculated, published), against the constant 30 m^2 used here.

## Geometry

Geometry (calculated). Resolution is lambda/b_max in degrees. Core shape, halo count, and radius are planning estimates. U identifies b with -b. Margin = Ncore(Ncore-1)/2 - (Ncore + U).

| Config | Core | Halo | Radius (m) | N | Baselines | U | Margin | b core (m) | b full (m) | Res core (deg) | Res full (deg) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P16 | 4x3 | 4 | 250 | 16 | 120 | 17 | 37 | 61.294 | 500.000 | 10.259 | 1.258 |
| P32 | 6x4 | 8 | 500 | 32 | 496 | 38 | 214 | 99.126 | 1000.000 | 6.344 | 0.629 |
| P64 | 8x6 | 16 | 1000 | 64 | 2016 | 82 | 998 | 146.240 | 2000.000 | 4.300 | 0.314 |

## Sensitivity

Sensitivity (calculated). dS is the full-array rms in mJy. D2n is core-only noise at k = 0.1 Mpc^-1. D2s = 0.44 mK^2 (calculated, published). sigma_N is the N-element autocorrelation noise at 16.3 MHz. Uniform uv coverage is assumed. Foregrounds, sample variance, and calibration errors are ignored.

| Config | A full (m^2) | A_coll core (m^2) | A_core footprint (m^2) | dS (mJy) | D2n (mK^2) | D2n/D2s | sigma_N (mK) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P16 | 480 | 360 | 3468 | 22.444 | 1.135e5 | 2.579e5 | 10.857 |
| P32 | 960 | 720 | 6936 | 11.040 | 5.674e4 | 1.290e5 | 7.677 |
| P64 | 1920 | 1440 | 13872 | 5.476 | 2.837e4 | 6.448e4 | 5.429 |

## Data

Data rates (calculated). Correlator output excludes autocorrelations and overhead. GB uses 1e9 bytes. Narrowband scale is c/(2 pi b_max). Voltage is Nyquist, 4 bits, two polarizations, per halo element. FARSIDE relay yardstick: 10 Mbit/s (planning estimate, published).

| Config | Correlator (Mbit/s) | GB per 24 h | Narrowband (kHz) | Voltage/halo (Mbit/s) | Halo aggregate (Mbit/s) |
| --- | --- | --- | --- | --- | --- |
| P16 | 1.920 | 20.7360 | 95.427 | 720 | 2880 |
| P32 | 7.936 | 85.7088 | 47.713 | 720 | 5760 |
| P64 | 32.256 | 348.3648 | 23.857 | 720 | 11520 |

## Power

Continuous-night power and usable-basis Li-ion mass (calculated). Low 1.25 W/element; high 10.9375 W/element. Mass uses 354 h, 160 Wh/kg, usable fraction 0.70, discharge efficiency 0.95. Mass excludes PV, structure, thermal hardware, and cabling. No separate power allowance is made for halo links or local digitizers. Halo mass is comparative. DEC-004 covers the core; halo power is undecided.

| Config | P core low (W) | P halo low (W) | P total low (W) | P core high (W) | P halo high (W) | P total high (W) | m core low (kg) | m total low (kg) | m core high (kg) | m total high (kg) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P16 | 15 | 5 | 20 | 131.25 | 43.75 | 175 | 49.9 | 66.5 | 436.7 | 582.2 |
| P32 | 30 | 10 | 40 | 262.5 | 87.5 | 350 | 99.8 | 133.1 | 873.4 | 1164.5 |
| P64 | 60 | 20 | 80 | 525 | 175 | 700 | 199.6 | 266.2 | 1746.7 | 2328.9 |
