# Pathfinder reference design, v1

- **Date:** 2026-12-29
- **Status:** DEC-005 Accepted (2026-12-29), decision point ([issue #4](https://github.com/PixnBits/lunar-21cm-array/issues/4))
- **Model:** `sim/pathfinder_ref.py` (`python3 -m sim.pathfinder_ref`)

## 1. Objectives

Detecting the Dark Ages 21 cm power spectrum is out of reach for a pathfinder of tens of elements.

Published scales: a minimum of 50,000 dipoles, 100,000 baselined, and 0.3 km^2 in the core for 3 sigma at z~30 over about five years (calculated, published; Polidan et al. 2024); about 2.5 km^2 and 82,944 dipoles for above 10 sigma at z = 30 over about five years (calculated, published; Smith and Pober 2025); S/N about 10 at z = 30 and S/N below 1 at z = 50 from 1 km^2 over about five years (calculated, published; Koopmans et al. 2019); order 5 km^2 (planning estimate, published; Burns et al. 2019). Brinkerink et al. 2025 (DEX) find that the 4 by 4 ESA Concurrent Design Facility (CDF) system can address only the global signal, place a cosmologically interesting power spectrum at of order 1000 antennas, and place z~50 at of order 10^6 (planning estimate, published).

Realistic objectives:

1. Demonstrate sky-noise-limited interferometry and characterize antenna-regolith coupling and subsurface reflections. Precedent: the six-element PRIME concept, 0.1-20 MHz, 200 m maximum baseline (planning estimates, published; Burns et al. 2021).
2. Measure self-generated interference and instrument systematics. LuSEE-Night (Bale et al. 2023) observes 0.1-50 MHz to establish feasibility, quantify systematics, and constrain a non-smooth monopole at 10^-3 of the foregrounds (planning estimates, published; Saliwanchik et al. 2024). Chang'e-4 ground tests found intense lander EMI (Zhu et al. 2020). ROLSES-1 antennas deployed non-ideally, and its galactic-spectrum analysis used five minutes of waveforms from the least noisy antenna (measured, published; Hibbard et al. 2025).
3. Validate redundant calibration on the core and absolute calibration with astronomical sources or an orbiting beacon (Burns et al. 2019; Liu et al. 2010).
4. Map low-frequency foregrounds at coarse resolution and test foreground removal (Burns et al. 2019).
5. Record transients, including Jovian bursts with peak flux density 10^7 Jy (measured, published) and, in daytime, solar Type II and III bursts (Burns et al. 2021).
6. Validate lunar-night thermal and power operation and the wireless halo link. Precedents: PRIME deployment and thermal validation (Burns et al. 2021) and cross-correlation between separated elements in the 2 by 2 PRE-DEX concept (Brinkerink et al. 2025).

The global signal is thermally accessible but calibration-limited. Few-antenna success needs long-term stability or extremely accurate calibration (Brinkerink et al. 2025). Treat it as a stretch objective.

## 2. Reference parameters

Each layout is 75% wired core and 25% wireless halo (planning estimate), between the roughly equal core-halo split of Polidan et al. 2024 (planning estimate, published) and the Burns et al. 2026 layout of about 83,000 core plus about 20,000 halo elements (planning estimate, published). The 17 m pitch, not 11.5 m, keeps the first grid less packed (planning choice). A rectangular grid provides repeated baselines for redundant calibration. Liu et al. 2010 leave four degeneracies (overall gain, overall phase, and two phase tilts) to external data, and solve an extended redundancy fit on s by s grids for s at least 4 (calculated, published). That square-grid result is not claimed for 6 by 4. P32 is the smallest compared layout with at least four elements on each core axis. The halo ring, equally spaced from angle 0, is a sizing placeholder, not an optimized layout (planning estimate). An alternate A_eff, lambda^2/(4 pi), is 32 m^2 at 15 MHz and 4.4 m^2 at 40 MHz (calculated, published; Burns et al. 2026), so 30 m^2 is uncertain.

| Parameter | Value | Basis | Label |
| --- | --- | --- | --- |
| Layouts | P16 4x3+4, 250 m; P32 6x4+8, 500 m; P64 8x6+16, 1000 m | This study; length is ring radius | planning estimate |
| Element | Crossed 10 m dipoles, dual pol; one pol in the sums | Smith and Pober 2025 | planning estimate, published |
| A_eff | 30 m^2 per element per pol | Smith and Pober 2025; ~30 m^2 at 30 MHz, Polidan et al. 2024 | planning estimate, published |
| Band, spacing | 5-50 MHz; 17 m, not 11.5 m | Polidan et al. 2024; Smith and Pober 2025 | planning estimate |
| B, t | 10 MHz; 1000 h | Koopmans et al. 2019; Mondal and Barkana 2023 | planning estimate, published |
| z, k, D2s | 51; 0.1 Mpc^-1; 0.44 mK^2 | Mondal and Barkana 2023 for D2s | z, k planning estimates; D2s calculated, published |
| Absorption | 40.2 mK at 16.3 MHz | Mondal and Barkana 2023 | calculated, published |
| LCDM | H0 67.66 km/s/Mpc; Omega_m h^2 0.1424 | Mondal and Barkana 2023 | measured, published |
| nu21 | 1420.405751768 MHz | Hyperfine rest frequency | measured |
| Global trial | 16.3 MHz; B 1 MHz; 1000 h | This study | planning estimate |
| w | 1.25 W (500/400); 10.9375 W (700/64) | Polidan et al. 2024; DEX Table 5, 0.7 kW for 8x8 | calculated from planning estimates, published |
| Correlator | 3750 chan, 64 bit, 4 products, 60 s | 12 kHz, DEX Table 1; Polidan et al. 2024 sec. 3.6 | planning estimate, published |
| Halo samples | Nyquist, 4 bit, 2 pol, 45 MHz | 4 bits after Brinkerink et al. 2025; 45 MHz bandwidth this study | planning estimate, published |
| Relay | 10 Mbit/s | Burns et al. 2019 | planning estimate, published |

## 3. Method and results

At z = 51 (planning estimate), nu21 = 1420.405751768 MHz (measured) gives nu = 27.315495 MHz and lambda = 10.9752 m (calculated). Tsys = 5000 K (nu/50 MHz)^-2.5 (planning estimate, published; Polidan et al. 2024 eq. 2, also Burns et al. 2019) is 22665.9 K here and 82399.8 K at 16.3 MHz (calculated). Sky noise only. Dc uses the midpoint rule, 20000 steps, and E(z) = sqrt(Omega_m(1+z)^3+1-Omega_m). dDc = (c/H0)(1+z)/E(z) times B/nu. The perpendicular baseline is b_perp = k Dc lambda / (2 pi). Results: Dc = 12227.08 Mpc, dDc = 403.32 Mpc, b_perp = 2135.8 m (calculated). Cores lie far inside b_perp, so k = 0.1 Mpc^-1 is sampled mainly along the line of sight.

U is the number of unique core baseline vectors, with b and -b identified. Core margin = Ncore(Ncore-1)/2 - (Ncore + U) and does not cancel the four degeneracies. The point-source rms is dS = 2 kB Tsys / (A_eff sqrt(N(N-1) B t)) (Polidan et al. 2024 eq. 1). The core-only power-spectrum thermal noise (Koopmans et al. 2015 eq. 5.1), with A_core = N_core s^2, is D2n = (2/pi) k^1.5 sqrt(Dc^2 dDc Omega) (Tsys^2/(B t)) (A_core A_eff / A_coll^2), where Omega = lambda^2/A_eff. D2n is that noise. D2n/D2s is its ratio to D2s = 0.44 mK^2. Uniform uv coverage is assumed. Foregrounds, sample variance, and calibration errors are ignored. Treat D2n as an order-of-magnitude estimate. The correlator rate is N(N-1)/2 * 3750 * 64 * 4 / 60 s. Global noise is Tsys/sqrt(N B t) at B = 1 MHz (planning estimate): 43.428 mK for N = 1 (calculated), above the 40.2 mK depth, and below that depth for every array in the sensitivity table (calculated).

Polidan et al. 2024 describe their per-antenna power estimate as considerably uncertain, with data processing and heaters only notionally included. Context from published planning-estimate loads: FARSIDE (311 W peak night science load, 128 nodes) gives 311/128 = 2.43 W (Burns et al. 2019), and LARAF (620 W, 240 antennas) gives 620/240 = 2.58 W (Chen et al. 2024). The day-only DEX 4 by 4 CDF is 0.25 kW/16 = 15.6 W maximum, with about 225 W for night survival (planning estimates, published; 15.6 W calculated). Thus 10.9375 W is not a strict upper bound at 16 elements, and the P16 high total is below about 225 W and below 0.25 kW (calculated). Mass excludes photovoltaics, structure, thermal hardware, and cabling, with no separate allowance for halo links or local digitizers. Halo mass is a comparison only.

Geometry (calculated). Resolution is lambda/b_max in degrees. Core shape, halo count, and radius are planning estimates. U identifies b with -b. Margin = Ncore(Ncore-1)/2 - (Ncore + U).

| Config | Core | Halo | Radius (m) | N | Baselines | U | Margin | b core (m) | b full (m) | Res core (deg) | Res full (deg) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P16 | 4x3 | 4 | 250 | 16 | 120 | 17 | 37 | 61.294 | 500.000 | 10.259 | 1.258 |
| P32 | 6x4 | 8 | 500 | 32 | 496 | 38 | 214 | 99.126 | 1000.000 | 6.344 | 0.629 |
| P64 | 8x6 | 16 | 1000 | 64 | 2016 | 82 | 998 | 146.240 | 2000.000 | 4.300 | 0.314 |

Sensitivity (calculated). dS is the full-array rms in mJy. D2n is core-only noise at k = 0.1 Mpc^-1. D2s = 0.44 mK^2 (calculated, published). sigma_N is the N-element autocorrelation noise at 16.3 MHz. Uniform uv coverage is assumed. Foregrounds, sample variance, and calibration errors are ignored.

| Config | A full (m^2) | A_coll core (m^2) | A_core footprint (m^2) | dS (mJy) | D2n (mK^2) | D2n/D2s | sigma_N (mK) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P16 | 480 | 360 | 3468 | 22.444 | 1.135e5 | 2.579e5 | 10.857 |
| P32 | 960 | 720 | 6936 | 11.040 | 5.674e4 | 1.290e5 | 7.677 |
| P64 | 1920 | 1440 | 13872 | 5.476 | 2.837e4 | 6.448e4 | 5.429 |

Data rates (calculated). Correlator output excludes autocorrelations and overhead. GB uses 1e9 bytes. Narrowband scale is c/(2 pi b_max). Voltage is Nyquist, 4 bits, two polarizations, per halo element. FARSIDE relay yardstick: 10 Mbit/s (planning estimate, published).

| Config | Correlator (Mbit/s) | GB per 24 h | Narrowband (kHz) | Voltage/halo (Mbit/s) | Halo aggregate (Mbit/s) |
| --- | --- | --- | --- | --- | --- |
| P16 | 1.920 | 20.7360 | 95.427 | 720 | 2880 |
| P32 | 7.936 | 85.7088 | 47.713 | 720 | 5760 |
| P64 | 32.256 | 348.3648 | 23.857 | 720 | 11520 |

Continuous-night power and usable-basis Li-ion mass (calculated). Low 1.25 W/element; high 10.9375 W/element. Mass uses 354 h, 160 Wh/kg, usable fraction 0.70, discharge efficiency 0.95. Mass excludes PV, structure, thermal hardware, and cabling. No separate power allowance is made for halo links or local digitizers. Halo mass is comparative. DEC-004 covers the core; halo power is undecided.

| Config | P core low (W) | P halo low (W) | P total low (W) | P core high (W) | P halo high (W) | P total high (W) | m core low (kg) | m total low (kg) | m core high (kg) | m total high (kg) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P16 | 15 | 5 | 20 | 131.25 | 43.75 | 175 | 49.9 | 66.5 | 436.7 | 582.2 |
| P32 | 30 | 10 | 40 | 262.5 | 87.5 | 350 | 99.8 | 133.1 | 873.4 | 1164.5 |
| P64 | 60 | 20 | 80 | 525 | 175 | 700 | 199.6 | 266.2 | 1746.7 | 2328.9 |

## 4. Findings and recommendation

P32 is the reference. It is the smallest compared layout with at least four elements on each core axis. The core redundancy margin is 214 (calculated). The maximum baseline is 1000 m (calculated).

The uncompressed correlator output is 7.936 Mbit/s for P32 and 32.256 Mbit/s for P64 (calculated). The P64 rate is 4.065 times the P32 rate (calculated). P32 lies below the 10 Mbit/s FARSIDE reference (planning estimate, published). P64 lies above it. Streaming raw halo voltages would need 720 Mbit/s per element and 5760 Mbit/s in aggregate for P32 (calculated), so the halo link and any on-element reduction are a primary design risk. The comparison assumes 10 Mbit/s continuously available; if night data are returned only by day, the sustainable rate is lower.

P64 point-source rms is 0.496 times the P32 rms (calculated). Unrounded night power and lithium-ion mass scale by a factor of 2.000 (calculated).

D2n/D2s is 2.579e5 for P16, 1.290e5 for P32, and 6.448e4 for P64 (calculated). No configuration approaches power-spectrum detection.

At 1.25 W per element, P32 draws 30 W in the core and 40 W in total (calculated). At 10.9375 W per element, P32 draws 262.5 W in the core and 350 W in total (calculated). Usable-basis lithium-ion mass is 99.8 kg for the core and 133.1 kg in total on the low case, and 873.4 kg for the core and 1164.5 kg in total on the high case (calculated). DEC-004 covers the core. Halo power is undecided, and the halo mass is only a comparison.

P32 autocorrelation noise is 7.677 mK (calculated), below the 40.2 mK absorption depth (calculated, published). The global signal stays a stretch objective because calibration sets the limit.

## 5. Earth analog

On-sky tests at 30-50 MHz (planning estimate) are end-to-end correlation, redundant calibration, imaging, wireless-link synchronization, and deployment. DEX includes 30-45 MHz for cross-reference with Earth-based telescopes (planning estimate, published; Brinkerink et al. 2025). Koopmans et al. 2019 cite OVRO-LWA at 30-88 MHz and NenuFAR at 10-85 MHz (measured, published operating bands). Below 30 MHz, ionosphere and RFI make Dark Ages observing near impossible (Brinkerink et al. 2025). Reflection is complete below 10-30 MHz (measured, published; Zhu et al. 2020), though the cutoff can fall to 10-20 MHz on rare nights (measured, published; Polidan et al. 2024). Limit 5-30 MHz work to injected-signal, conducted, and chamber tests (planning estimate). Zhu et al. 2020 used injected tones from 1.8 to 38 MHz in a semi-anechoic chamber (measured, published). The bench covers receiver noise, emissions, and the DEC-004 power tests. Terrestrial soil differs from regolith, and the RF environment is far noisier (Burns et al. 2019). Any transmitting test requires authorization.

## 6. Open items

Measured per-element power, halo power and the link, A_eff versus frequency, an optimized halo layout, duty cycling, and relay capacity remain open. The 1000 h integration (planning estimate) exceeds one 354 h lunar night (planning estimate, published) and therefore accumulates over several nights.

## 7. References

- Bale et al. 2023, LuSEE Night. https://arxiv.org/abs/2301.10345
- Brinkerink et al. 2025, The Dark Ages Explorer (DEX). https://arxiv.org/abs/2504.03418
- Burns et al. 2019, FARSIDE. https://arxiv.org/abs/1911.08649
- Burns et al. 2021, Low Radio Frequency Observations from the Moon Enabled by NASA Landed Payload Missions. https://arxiv.org/abs/2102.02331
- Burns et al. 2026, The FarView Low Frequency Radio Array on the Moon's Far Side. https://arxiv.org/abs/2601.16170
- Chen et al. 2024, Large-scale Array for Radio Astronomy on the Farside. https://arxiv.org/abs/2403.16409
- Hibbard et al. 2025, Results from NASA's First Radio Telescope on the Moon (ROLSES-1). https://arxiv.org/abs/2503.09842
- Koopmans et al. 2015, The Cosmic Dawn and Epoch of Reionization with the Square Kilometre Array. https://arxiv.org/abs/1505.07568
- Koopmans et al. 2019, Peering into the Dark (Ages) with Low-Frequency Space Interferometers. https://arxiv.org/abs/1908.04296
- Liu et al. 2010, Precision Calibration of Radio Interferometers Using Redundant Baselines. https://arxiv.org/abs/1001.5268
- Mondal and Barkana 2023, Prospects for precision cosmology with the 21 cm signal from the dark ages. https://arxiv.org/abs/2305.08593
- Polidan et al. 2024, FarView. https://arxiv.org/abs/2404.03840
- Saliwanchik et al. 2024, LuSEE-Night power. https://arxiv.org/abs/2407.07173
- Smith and Pober 2025, Detecting the 21 cm Signal from the Cosmic Dark Ages. https://arxiv.org/abs/2504.08965
- Zhu et al. 2020, Ground Experiments and Performance Evaluation of the Low-Frequency Radio Spectrometer Onboard the Lander of Chang'e-4. https://arxiv.org/abs/2012.04347
