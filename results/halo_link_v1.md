# Halo link calculations (v1)

Calculated quantities use `sim.halo_link`. The baseline is P32 from DEC-005: a 24-element wired core and 8 halo elements on a 500 m ring (planning estimates). P16 and P64 are included so those alternatives stay computable. The FARSIDE 10 Mbit/s figure is an Earth-return reference (planning estimate, published), not the halo link. Link-terminal power and mass are not sourced. The additive powers are parametric planning estimates, not specifications. The same additives are applied to every reduction level. Reverse core-to-halo voltages are one broadcast from the core, received by each halo element. Core-beam counts are planning choices. Snapshot volumes use a decimal gigabyte of 1e9 bytes. Storage hardware capacity is not assessed.

## Rates

Data rates (calculated). L0 is Nyquist, 4 bit, 2 pol, 45 MHz, from voltage_element_mbit_s. L1 is 2-bit requantization of that voltage. The sensitivity loss from 2-bit requantization is not quantified in this study. L2 is 4-bit voltages on a 10 MHz subband (planning estimate) instead of 45 MHz. L3 multiplies L0 by duty cycle 0.10 (planning estimate) and is a time average. The L3 peak per element remains the L0 rate. On-element buffering capacity is not assessed. L4 is local correlation of one halo element against the core: n_core * 3750 * 64 bit * 4 products / 60 s. L4h uses n_core + n_halo - 1 correlations at that element. The L4h aggregate is the unique halo-involved baseline count (halo-core plus halo-halo), not n_halo times the per-element rate. L5 is one correlation against a shared reference. Relay ratios divide by the 10 Mbit/s FARSIDE reference (planning estimate, published). That reference is Earth return, not the halo link. L3 relay ratios use the time average, not the peak.

| Config | Level | Description | Per element (Mbit/s) | Peak per element (Mbit/s) | Aggregate (Mbit/s) | Corr. per element | Unique corr. | Aggregate basis | Element / 10 Mbit/s | Aggregate / 10 Mbit/s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P16 | L0 | raw 4-bit Nyquist voltages | 720.000 | 720.000 | 2880.000 | n/a | n/a | sum of element rates | 72.0000 | 288.0000 |
| P16 | L1 | requantized 2-bit voltages | 360.000 | 360.000 | 1440.000 | n/a | n/a | sum of element rates | 36.0000 | 144.0000 |
| P16 | L2 | 4-bit voltages over a 10 MHz subband | 160.000 | 160.000 | 640.000 | n/a | n/a | sum of element rates | 16.0000 | 64.0000 |
| P16 | L3 | duty cycle 0.10, time average | 72.000 | 720.000 | 288.000 | n/a | n/a | sum of element rates | 7.2000 | 28.8000 |
| P16 | L4 | local correlation against the core | 0.192 | 0.192 | 0.768 | 12 | 48 | sum of element rates | 0.0192 | 0.0768 |
| P16 | L4h | core plus other halo; aggregate counts each baseline once | 0.240 | 0.240 | 0.864 | 15 | 54 | unique baselines | 0.0240 | 0.0864 |
| P16 | L5 | local correlation against one shared reference | 0.016 | 0.016 | 0.064 | 1 | 4 | sum of element rates | 0.0016 | 0.0064 |
| P32 | L0 | raw 4-bit Nyquist voltages | 720.000 | 720.000 | 5760.000 | n/a | n/a | sum of element rates | 72.0000 | 576.0000 |
| P32 | L1 | requantized 2-bit voltages | 360.000 | 360.000 | 2880.000 | n/a | n/a | sum of element rates | 36.0000 | 288.0000 |
| P32 | L2 | 4-bit voltages over a 10 MHz subband | 160.000 | 160.000 | 1280.000 | n/a | n/a | sum of element rates | 16.0000 | 128.0000 |
| P32 | L3 | duty cycle 0.10, time average | 72.000 | 720.000 | 576.000 | n/a | n/a | sum of element rates | 7.2000 | 57.6000 |
| P32 | L4 | local correlation against the core | 0.384 | 0.384 | 3.072 | 24 | 192 | sum of element rates | 0.0384 | 0.3072 |
| P32 | L4h | core plus other halo; aggregate counts each baseline once | 0.496 | 0.496 | 3.520 | 31 | 220 | unique baselines | 0.0496 | 0.3520 |
| P32 | L5 | local correlation against one shared reference | 0.016 | 0.016 | 0.128 | 1 | 8 | sum of element rates | 0.0016 | 0.0128 |
| P64 | L0 | raw 4-bit Nyquist voltages | 720.000 | 720.000 | 11520.000 | n/a | n/a | sum of element rates | 72.0000 | 1152.0000 |
| P64 | L1 | requantized 2-bit voltages | 360.000 | 360.000 | 5760.000 | n/a | n/a | sum of element rates | 36.0000 | 576.0000 |
| P64 | L2 | 4-bit voltages over a 10 MHz subband | 160.000 | 160.000 | 2560.000 | n/a | n/a | sum of element rates | 16.0000 | 256.0000 |
| P64 | L3 | duty cycle 0.10, time average | 72.000 | 720.000 | 1152.000 | n/a | n/a | sum of element rates | 7.2000 | 115.2000 |
| P64 | L4 | local correlation against the core | 0.768 | 0.768 | 12.288 | 48 | 768 | sum of element rates | 0.0768 | 1.2288 |
| P64 | L4h | core plus other halo; aggregate counts each baseline once | 1.008 | 1.008 | 14.208 | 63 | 888 | unique baselines | 0.1008 | 1.4208 |
| P64 | L5 | local correlation against one shared reference | 0.016 | 0.016 | 0.256 | 1 | 16 | sum of element rates | 0.0016 | 0.0256 |

## Halo power and battery mass

Halo night power and usable-basis Li-ion mass (calculated). The per-element envelope is 1.25 W (500/400) or 10.9375 W (700/64), calculated from published planning estimates. Halo element power is the envelope plus an additive term for on-element processing and the link terminal. The additive is not sourced. Tabulated additives are 0, 1, and 5 W (planning estimates, parametric, not specifications). The same additives are applied to every reduction level, because the sources reviewed do not tie an additive wattage to a level. Mass uses pathfinder_ref.li_ion_mass_kg: 354 h, 160 Wh/kg, usable fraction 0.70, discharge efficiency 0.95. Mass excludes photovoltaics, structure, thermal hardware, cabling, and deployment hardware.

| Config | Additive (W) | Elem low (W) | Halo low (W) | Mass low (kg) | Elem high (W) | Halo high (W) | Mass high (kg) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P16 | 0 | 1.25 | 5 | 16.6 | 10.9375 | 43.75 | 145.6 |
| P16 | 1 | 2.25 | 9 | 29.9 | 11.9375 | 47.75 | 158.9 |
| P16 | 5 | 6.25 | 25 | 83.2 | 15.9375 | 63.75 | 212.1 |
| P32 | 0 | 1.25 | 10 | 33.3 | 10.9375 | 87.5 | 291.1 |
| P32 | 1 | 2.25 | 18 | 59.9 | 11.9375 | 95.5 | 317.7 |
| P32 | 5 | 6.25 | 50 | 166.4 | 15.9375 | 127.5 | 424.2 |
| P64 | 0 | 1.25 | 20 | 66.5 | 10.9375 | 175 | 582.2 |
| P64 | 1 | 2.25 | 36 | 119.8 | 11.9375 | 191 | 635.5 |
| P64 | 5 | 6.25 | 100 | 332.7 | 15.9375 | 255 | 848.4 |

## P32 core comparison

P32 wired-core comparison (calculated), reused from pathfinder_ref.li_ion_mass_kg at the core envelope with no halo additive. DEC-004 covers the core. This is not a halo mass.

| Config | Core elements | P core low (W) | m core low (kg) | P core high (W) | m core high (kg) |
| --- | --- | --- | --- | --- | --- |
| P32 | 24 | 30 | 99.8 | 262.5 | 873.4 |

## Line of sight

Straight-line line of sight on a smooth sphere (calculated). Lunar radius 1738 km (published; NASA GSFC SpaceMath). Horizon distance from height h is sqrt(2*R*h + h^2). For equal terminal heights the distance is 2*sqrt(2*R*h + h^2). Listed distances are the ring radii and the diameters of P16, P32, and P64 (planning estimates), which include the 500 m and 1000 m P32 paths. Local topography, craters, and boulders are not evaluated. Terrain screening is site-dependent and remains open. No candidate site is claimed to have clear line of sight.

Equal terminal height for a path at the horizon limit (calculated).

| Straight-line distance (m) | Equal terminal height (m) | Layout paths |
| --- | --- | --- |
| 250 | 0.004495 | P16 radius |
| 500 | 0.017980 | P32 radius; P16 diameter |
| 1000 | 0.071922 | P64 radius; P32 diameter |
| 2000 | 0.287687 | P64 diameter |

Two-terminal straight-line distance at equal height (calculated).

| Terminal height (m) | Two-terminal LOS distance (m) |
| --- | --- |
| 0.1 | 1179.152 |
| 0.3 | 2042.352 |
| 0.5 | 2636.665 |
| 1.0 | 3728.807 |

## Timing

Timing (calculated, except the published inputs named here). The RF period at 50 MHz is 1/nu. Phase drift uses sigma_y = 1e-11 (planning value) in the first-order approximation 2*pi*nu*tau*sigma_y. DEX states that most available clocks have Allan variances better than 10^-11 (published). Averaging times are 1, 60, and 1760 s. 1760 s is the DEX recalibration interval (published). Coherence uses a 2% coherence-loss goal (published goal adopted by Boven 2026 for 1 s and 60 s integrations): sigma_phi = sqrt(-2 ln 0.98). The time offset is tau*sigma_y. The tau limit is the averaging time at which the first-order phase equals sigma_phi. No lunar clock product is selected.

First-order phase drift (calculated).

| Tau (s) | Phase (rad) | Phase (deg) | Time offset (ns) |
| --- | --- | --- | --- |
| 1 | 0.003142 | 0.1800 | 0.0100 |
| 60 | 0.188496 | 10.8000 | 0.6000 |
| 1760 | 5.529203 | 316.8000 | 17.6000 |

Coherence jitter (calculated).

| Quantity | Value |
| --- | --- |
| RF period (ns) | 20.0000 |
| sigma_phi (rad) | 0.201011 |
| sigma_phi (deg) | 11.5171 |
| sigma_t at 50 MHz (ns) | 0.6398 |
| Tau limit (s) | 63.984 |

## Fiber

Radial tether length and mass (calculated). LARAF states that fiber optic and power cables integrated weigh about 4 kg/km (published planning estimate; Chen et al. 2024). Length is n_halo times the ring radius, the minimum if each halo element is reached radially from the core. Route length depends on layout. Deployment hardware is excluded.

| Config | Halo elements | Radius (m) | Radial length (km) | Mass (kg) |
| --- | --- | --- | --- | --- |
| P16 | 4 | 250 | 1.000 | 4.0 |
| P32 | 8 | 500 | 4.000 | 16.0 |
| P64 | 16 | 1000 | 16.000 | 64.0 |

## Reverse core voltages

Reverse core voltages (calculated). Local correlation of one halo element against every core element requires the core voltage streams at that halo element, not only a clock. The broadcast rate is n_core times one element voltage stream. L0 uses voltage_element_mbit_s (Nyquist, 4 bit, 2 pol, 45 MHz). L1 is 2-bit requantization of that stream. The sensitivity loss from 2-bit requantization is not quantified in this study. L2 is the same stream on a 10 MHz subband (planning estimate) instead of 45 MHz. The core transmits the aggregate once. Each halo element receives that transmission. The delivery is one broadcast from the core, received by each halo element. It is not a separate unicast copy per halo element, and the rate is not multiplied by n_halo.

| Config | Level | Core elements | Halo elements | Stream (Mbit/s) | Broadcast (Mbit/s) | Delivery |
| --- | --- | --- | --- | --- | --- | --- |
| P16 | L0 | 12 | 4 | 720.000 | 8640.000 | one broadcast from the core, received by each halo element |
| P16 | L1 | 12 | 4 | 360.000 | 4320.000 | one broadcast from the core, received by each halo element |
| P16 | L2 | 12 | 4 | 160.000 | 1920.000 | one broadcast from the core, received by each halo element |
| P32 | L0 | 24 | 8 | 720.000 | 17280.000 | one broadcast from the core, received by each halo element |
| P32 | L1 | 24 | 8 | 360.000 | 8640.000 | one broadcast from the core, received by each halo element |
| P32 | L2 | 24 | 8 | 160.000 | 3840.000 | one broadcast from the core, received by each halo element |
| P64 | L0 | 48 | 16 | 720.000 | 34560.000 | one broadcast from the core, received by each halo element |
| P64 | L1 | 48 | 16 | 360.000 | 17280.000 | one broadcast from the core, received by each halo element |
| P64 | L2 | 48 | 16 | 160.000 | 7680.000 | one broadcast from the core, received by each halo element |

## Core-beam reference

Core-beam reference (calculated). The beam count is a planning choice, not a sourced design. One shared reference is one beam. One beam per halo element is n_halo beams. Each beam has the raw voltage rate of one element stream, voltage_element_mbit_s. The shared reference is one broadcast from the core, received by each halo element. Distinct beams are separate streams: the core transmit rate is the beam count times one element stream, and each halo element receives one stream. Either choice yields L5-type products, one correlation per halo element (3750 * 64 bit * 4 products / 60 s). That is not the n_core halo-core baselines.

| Config | Beam count (planning choice) | Label | Per beam (Mbit/s) | Core transmit (Mbit/s) | Received per halo (Mbit/s) | Correlations per halo element | Product per element (Mbit/s) | Product aggregate (Mbit/s) | Delivery |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P16 | 1 | one shared reference | 720.000 | 720.000 | 720.000 | 1 | 0.016 | 0.064 | one broadcast from the core, received by each halo element |
| P16 | 4 | one beam per halo element | 720.000 | 2880.000 | 720.000 | 1 | 0.016 | 0.064 | one distinct beam per halo element; each halo element receives one beam |
| P32 | 1 | one shared reference | 720.000 | 720.000 | 720.000 | 1 | 0.016 | 0.128 | one broadcast from the core, received by each halo element |
| P32 | 8 | one beam per halo element | 720.000 | 5760.000 | 720.000 | 1 | 0.016 | 0.128 | one distinct beam per halo element; each halo element receives one beam |
| P64 | 1 | one shared reference | 720.000 | 720.000 | 720.000 | 1 | 0.016 | 0.256 | one broadcast from the core, received by each halo element |
| P64 | 16 | one beam per halo element | 720.000 | 11520.000 | 720.000 | 1 | 0.016 | 0.256 | one distinct beam per halo element; each halo element receives one beam |

## Snapshot return

Snapshot return for central correlation (calculated). Each halo element stores raw or channelized voltages locally and returns them over the link during or after the night. The average return rate is the stored rate times the capture duty. Capture duties are 1.00, 0.10, and 0.01 (planning estimates), not a selected science duty cycle. L0 is the raw 4-bit Nyquist stream. Channelized 4-bit data are a critically sampled channelization of that same stream: the same bandwidth, 4 bits, and 2 polarizations. Critical sampling preserves the bit rate, so the channelized 4-bit rate equals the L0 rate. It is not the 10 MHz subband. Volume is the stored data per halo element for one 354 h equatorial night, in GB of 1e9 bytes. On-element storage capacity required is that volume unless the data are returned during the night. Storage hardware capacity is not assessed. The volume does not depend on the halo count. Duty cycling reduces integration time and raises noise by 1/sqrt(duty) (calculated relation).

| Config | Product | Duty | Stored per element (Mbit/s) | Average return per element (Mbit/s) | Aggregate average return (Mbit/s) | Volume per element (GB) | Noise factor |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P16 | L0 raw 4-bit | 1.00 | 720.000 | 720.000 | 2880.000 | 114696.000 | 1.000000 |
| P16 | L0 raw 4-bit | 0.10 | 720.000 | 72.000 | 288.000 | 11469.600 | 3.162278 |
| P16 | L0 raw 4-bit | 0.01 | 720.000 | 7.200 | 28.800 | 1146.960 | 10.000000 |
| P16 | channelized 4-bit | 1.00 | 720.000 | 720.000 | 2880.000 | 114696.000 | 1.000000 |
| P16 | channelized 4-bit | 0.10 | 720.000 | 72.000 | 288.000 | 11469.600 | 3.162278 |
| P16 | channelized 4-bit | 0.01 | 720.000 | 7.200 | 28.800 | 1146.960 | 10.000000 |
| P32 | L0 raw 4-bit | 1.00 | 720.000 | 720.000 | 5760.000 | 114696.000 | 1.000000 |
| P32 | L0 raw 4-bit | 0.10 | 720.000 | 72.000 | 576.000 | 11469.600 | 3.162278 |
| P32 | L0 raw 4-bit | 0.01 | 720.000 | 7.200 | 57.600 | 1146.960 | 10.000000 |
| P32 | channelized 4-bit | 1.00 | 720.000 | 720.000 | 5760.000 | 114696.000 | 1.000000 |
| P32 | channelized 4-bit | 0.10 | 720.000 | 72.000 | 576.000 | 11469.600 | 3.162278 |
| P32 | channelized 4-bit | 0.01 | 720.000 | 7.200 | 57.600 | 1146.960 | 10.000000 |
| P64 | L0 raw 4-bit | 1.00 | 720.000 | 720.000 | 11520.000 | 114696.000 | 1.000000 |
| P64 | L0 raw 4-bit | 0.10 | 720.000 | 72.000 | 1152.000 | 11469.600 | 3.162278 |
| P64 | L0 raw 4-bit | 0.01 | 720.000 | 7.200 | 115.200 | 1146.960 | 10.000000 |
| P64 | channelized 4-bit | 1.00 | 720.000 | 720.000 | 11520.000 | 114696.000 | 1.000000 |
| P64 | channelized 4-bit | 0.10 | 720.000 | 72.000 | 1152.000 | 11469.600 | 3.162278 |
| P64 | channelized 4-bit | 0.01 | 720.000 | 7.200 | 115.200 | 1146.960 | 10.000000 |
