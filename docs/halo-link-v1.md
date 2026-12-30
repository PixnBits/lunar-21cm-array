# Halo data link, v1

- **Date:** 2026-12-29
- **Status:** DEC-006 Accepted (2026-12-29), decision point ([issue #6](https://github.com/PixnBits/lunar-21cm-array/issues/6))
- **Model:** `sim/halo_link.py` (`python3 -m sim.halo_link`)
- **Baseline:** P32, DEC-005. Halo power was left open there. DEC-004 covers the wired core.

Quantitative statements are labeled measured, calculated, or planning estimate. "Published" means a cited source states the value. Where a figure is absent from the sources listed in Section 8, the text says so.

## 1. Scope and baseline

This study selects the on-element data reduction and the link baseline for the P32 wireless halo. It does not select a landing site, a clock product, a terminal, or a halo power budget. Power-spectrum detection remains out of scope, as in the pathfinder reference.

P32 is a 24-element wired 6 by 4 core at 17 m plus 8 wireless halo elements on a 500 m ring radius (planning estimates; DEC-005), over 5-50 MHz (planning estimate, published). The maximum baseline of that layout is 1000 m (calculated in the pathfinder reference). Solar photovoltaic generation plus lithium-ion storage is the core baseline (DEC-004). Halo power is undecided. The six pathfinder objectives in `docs/pathfinder-reference-v1.md` are the science frame, in particular objective 2 (self-interference) and objective 6 (lunar-night survival and the wireless halo link).

Raw halo voltages are Nyquist samples, 4 bit, 2 polarizations, over 45 MHz. That product is 720.000 Mbit/s per element and 5760.000 Mbit/s for eight elements (calculated; `voltage_element_mbit_s`). Link radios must not contaminate 5-50 MHz.

The FARSIDE comparison used below is the 10 Mbit/s return link (planning estimate, published; Burns et al. 2019). It is an Earth-return yardstick, not the halo link. P16 and P64 remain computable in the same model.

## 2. On-element reduction options

Four return reductions are sized in Section 4.1. Channelization into the pathfinder channel set (3750 channels, 64 bit visibilities, 4 polarization products, 60 s dumps; planning estimate, published) is the step that makes correlation definite, at the halo or at the core. A critically sampled 4-bit channelization of the full 45 MHz band does not, by itself, reduce the voltage rate below L0 (calculated; Section 4.9). The reverse core-to-halo path, the core-beam reference, and the snapshot volumes are Sections 4.7 to 4.9. The relay ratios use the Earth-return reference above.

Redundant calibration lives on the wired core, where the grid repeats baselines. The halo ring is a sizing placeholder, not a redundant grid (pathfinder reference). Halo baselines are not redundant. Raw snapshots are the interference diagnostic, following the PRE-DEX choice to record time-domain voltages as a diagnostic mode (published; Brinkerink et al. 2025).

### 2.1 Channelize and requantize

Requantization from 4 bits to 2 bits is level L1. For P32 the per-element rate is 360.000 Mbit/s and the eight-element aggregate is 2880.000 Mbit/s (calculated), half of L0. The sensitivity loss from 2-bit requantization is not quantified in this study.

The core still receives voltages, so it can form visibilities and keep redundant calibration on the wired grid. Halo baselines stay non-redundant.

Full-band voltages still carry the samples used for interferometry (objective 1), foreground mapping (objective 4), and voltage-domain transients (objective 5), subject to the unquantified quantization loss. Fewer bits do not remove self-interference (objective 2). Core calibration (objective 3) is unchanged in method because the voltages are still available at the core. The wireless demonstration (objective 6) still has to carry 360.000 Mbit/s per element (calculated).

The halo ADC clock has to meet the Section 4 phase budget, or the core has to calibrate the residual. A distributed reference or periodic calibration is the same timing problem as for raw voltages.

### 2.2 Subband selection

Level L2 keeps 4-bit voltages and limits the bandwidth to 10 MHz (planning estimate) instead of 45 MHz. The rate scales by 10/45. For P32 that is 160.000 Mbit/s per element and 1280.000 Mbit/s aggregate (calculated). This study does not select which 10 MHz, and it does not assess retuning.

Voltages inside the subband can still be correlated at the core. Redundant calibration of the core is unchanged inside that slice.

A single 10 MHz slice does not cover 5-50 MHz. Objectives 1 and 4 are then limited to the slice. The 16.3 MHz global-signal trial in the pathfinder reference falls in the slice only if the slice is placed there. Objective 5 misses transients outside the slice. Objective 2 can be served inside the slice and does not, by that fact, measure the rest of 5-50 MHz. Objective 3 is limited in bandwidth and unchanged in method. Objective 6 becomes a lower-rate link test and remains a link test.

The sample clock on the subband has the same traceability requirement as L0.

### 2.3 Duty-cycled or snapshot capture

Level L3 multiplies L0 by a duty cycle of 0.10 (planning estimate) and reports the time average. For P32 the average is 72.000 Mbit/s per element and 576.000 Mbit/s aggregate (calculated). The peak rate remains 720.000 Mbit/s per element unless the samples are buffered and read out more slowly. Buffering capacity is not assessed. If the link has to carry the peak, L3 does not reduce the link requirement.

LuSEE-Night duty-cycles the spectrometer at night to preserve battery margin (published; Saliwanchik et al. 2024). That is a power precedent. It is not a published duty cycle for a halo link. PRE-DEX records time-domain voltages as a diagnostic (published; Brinkerink et al. 2025). The adopted baseline uses scheduled raw or channelized voltage snapshots for interferometry, interference diagnostics, and calibration checks. The capture duties 1.00, 0.10, and 0.01 in Section 4.9 are planning estimates, not a selected science duty cycle.

Snapshots returned to the core can be correlated there. Redundant calibration remains a property of the core grid. The average return rate is the stored rate times the capture duty (calculated). Duty 1.00 does not reduce that rate. On-element storage capacity required is the night volume in Section 4.9 unless the data are returned during the night. Storage hardware capacity is not assessed.

Continuous interferometry and foreground mapping (objectives 1 and 4) see only the captured fraction of the night. Duty cycling reduces integration time and raises noise by 1/sqrt(duty) (calculated relation; Section 4.9). Objective 2 uses the snapshot as the interference diagnostic. Objective 3 can use a snapshot as a check and cannot use it as a substitute for the redundant core fit. Objective 5 is served when the on-window covers the burst. Burst durations are not assessed. Objective 6 can be demonstrated by returning a snapshot to the core. Samples taken while the receiver is on have the same clock requirement as L0, and a snapshot needs a time tag. Correlation of the returned voltages is performed at the core, so halo-core and halo-halo baselines can both be formed when the snapshots contain the voltages.

### 2.4 Local correlation with the core or a shared reference

Level L4 correlates each halo element with the 24 core elements: 24 * 3750 * 64 bit * 4 products / 60 s. For P32 that is 0.384 Mbit/s per element and 3.072 Mbit/s aggregate over 192 halo-core baselines (calculated). The ratio of the L0 rate to this L4 rate is 1875 (calculated). Divided by the 10 Mbit/s Earth-return reference, the L4 per-element rate is 0.0384 (calculated).

If that element also forms correlations against the other seven halo elements, the count is 31 and the rate is 0.496 Mbit/s (calculated). The unique halo-involved set is 220 baselines, 192 halo-core plus 28 halo-halo, at 3.520 Mbit/s if each baseline is carried once (calculated). Eight times 0.496 Mbit/s double-counts the halo-halo baselines. Forming those products at one halo element requires the other halo signals there, which is a further exchange.

Level L5 correlates the halo element with one shared reference: 0.016 Mbit/s per element and 0.128 Mbit/s for eight elements (calculated). L5 does not form the 24 halo-core baselines.

L4 is not the baseline. Forming it at the halo requires the core voltage streams at the halo, not only a clock. Section 4.7 models that delivery as one broadcast from the core, received by each halo element. The rate is n_core times one element stream and is not multiplied by the halo count. For P32 the raw broadcast is 17280.000 Mbit/s, the 2-bit broadcast is 8640.000 Mbit/s, and the 10 MHz subband broadcast is 3840.000 Mbit/s (calculated). The raw broadcast is larger than the 5760.000 Mbit/s halo L0 aggregate return and larger than the 3.072 Mbit/s L4 aggregate return (calculated). The 2-bit and subband broadcasts remain larger than the halo returns at the same reduction (calculated). The 10 MHz reverse broadcast is smaller than the full-band halo L0 aggregate. It does not cover 5-50 MHz, and it does not make L4 the baseline. A core beam, Section 4.8, has the voltage rate of one element stream, 720.000 Mbit/s raw (calculated). The beam count is a planning choice. The products are the L5 rate, one correlation per halo element, not the 24 halo-core baselines.

Burns et al. 2026, Sec. 8, state that cross-correlation architectures incur data rates 20-40 times higher than beamforming, EPIC, or FFT-correlator approaches (published). That factor compares those classes. It is not the L0-to-L4 ratio of 1875.

L4 fixes the halo-core products before downlink. A later reprocessing of those baselines needs the stored snapshots. Redundant calibration stays on the core. The halo baselines used by L4 are not redundant.

Objective 1 can use halo-core visibilities formed at the core from returned voltages, without a reverse voltage path. Under L4 the same objective needs the core streams at the halo. The 28 halo-halo baselines, which include the separations out to the 1000 m ring diameter (calculated in the pathfinder reference), can be formed at the core from returned voltages. Under L4 they are absent unless the halo elements exchange data. Objective 2: an on-element correlator would itself be electronics at the halo. The snapshot diagnostic remains the check. Objective 3 is unchanged on the core. Objective 4 keeps the halo spacings when the voltages return to the core. Under L4 alone it drops the halo-halo spacings. Objective 5: the visibility dump is 60 s (planning estimate, published correlator parameters) once the voltages are correlated. Whether that cadence resolves Jovian or solar bursts is not assessed. Objective 6 is a test of the wireless return. A tether does not, by itself, close that objective.

Local correlation requires the core voltage streams, or one beam or shared reference, at the halo, inside the Section 4 phase budget. The voltage rates are calculated in Sections 4.7 and 4.8. A clock transfer does not carry those voltages. Brinkerink et al. 2025 list coax, fibre, RF, and free-space optical as transport options, and they note that a centrally supplied clock needs a stable transport network (published). Boven 2026 finds White Rabbit on single-mode fiber suitable for distributing time, frequency, and data in a radio interferometer (published). A lunar performance figure for free-space optical clock transfer is not found in the sources reviewed. No lunar clock product is selected. Supported data rates for a core-to-halo broadcast are not found in the sources reviewed.

The on-element processing power that L4 or snapshot buffering would require is not sourced. Section 4 therefore applies the same parametric additives to every level.

## 3. Link options at 500 m

The design path for P32 is the ring radius, 500 m (planning estimate). The far halo-to-halo path is the 1000 m diameter (calculated from that radius). Both are smooth-sphere geometry in Section 4. Local topography, craters, and boulders are not evaluated. Terrain screening is site-dependent and remains open. No candidate site is claimed to have clear line of sight.

Polidan et al. 2024, Sec. 3.6, treat communications between subarrays as wireless in the preliminary design, and treat both wireless and deposited-wire links as feasible inside a subarray. They state that establishing a wireless system in the radio-quiet region of the lunar far side is problematic, that a wireless system could use frequencies that do not affect FarView science, that RFI to other radio science at other frequencies must be avoided, and that the surface-communications analysis will also explore optical communications.

Recommendation ITU-R RA.479-5 is the regulatory frame for active transmissions in the shielded zone. IAU Resolution B16, as recorded there, recommends that radiocommunication in the shielded zone be limited to 2000-3000 MHz, with an alternative band at least 1 GHz wide identified for time-coordinated operation. Use of the range below 300 MHz by active services in the shielded zone should be avoided entirely. The frequencies described as most acceptable to radio astronomers for transmissions on the Moon are those above 25 GHz. Frequencies below 2 GHz should remain accessible to radio astronomy. A carrier placed under that guidance can still put energy into 5-50 MHz through harmonics, local-oscillator leakage, or broadband noise from the link electronics. That leakage is not measured in this study.

Zemba 2024 is cited only as evidence that lunar-surface networking for exploration has used bands such as 2 GHz (4G LTE), with Wi-Fi ranges of order 100-300 m and a desired EVA range of 2 km (published). It is not a far-side science design.

| Option | Precedent | LOS / topography | Data rate supported | Power per element | Mass | Maturity | In-band emission or harmonics |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Free-space optical | Polidan et al. 2024, Sec. 3.6, include optical communications in the surface analysis. Brinkerink et al. 2025 list free-space optical as a transport option. | Required. Smooth-sphere heights are in Section 4. Topography is not evaluated. No candidate site is claimed clear. | Not found in the sources reviewed. The adopted return is a duty-cycled raw or channelized voltage snapshot from each halo element to the core. For P32 the L0 average return per element is 720.000, 72.000, and 7.200 Mbit/s at capture duties 1.00, 0.10, and 0.01 (calculated; duties are planning estimates). Critically sampled channelized 4-bit data have the same rates (calculated). Duty 1.00 does not reduce the rate below L0. | Not found in the sources reviewed. | Not found in the sources reviewed. | Named in study designs. No lunar flight demonstration is stated in the sources reviewed. | An optical carrier is not an RF carrier in or near 5-50 MHz. Emissions from the terminal electronics in 5-50 MHz are not measured in the sources reviewed. |
| mm-wave or RF above 25 GHz | ITU-R RA.479-5: avoid active use below 300 MHz in the shielded zone; IAU coordination band 2000-3000 MHz; above 25 GHz is the range described as most acceptable; frequencies below 2 GHz should remain accessible to radio astronomy. The DEX CDF baseline sends hub-to-base-station data by current wireless technology (published; Brinkerink et al. 2025). Zemba 2024 is exploration context, not a far-side science design. Polidan et al. 2024: wireless use in the quiet region is problematic, and RFI to other radio science must be avoided. | Not evaluated. Diffraction is not quantified. No candidate site is claimed clear. | Not found in the sources reviewed. | Not found in the sources reviewed. | Not found in the sources reviewed. | Not qualified in the sources reviewed as a far-side science link. | A carrier outside 5-50 MHz does not rule out harmonics, local-oscillator leakage, or broadband noise in 5-50 MHz. Not measured here. |
| Tethered fiber, analog RFoF or digital | FARSIDE: each node preamplifier drives a laser diode into fiber; digitization is at the base station; about 50 km of fiber (published; Burns et al. 2019). Because the raw data ride on fiber, FARSIDE states that this path has no ingress. LARAF adopts wired transport, converts RF to optical, has the station provide clock synchronization, and allows RF chokes where the cable couples to the antenna (published; Chen et al. 2024). DEX lists fibre. Mena et al. 2013 demonstrate analog RFoF for CHIME; gain and phase vary with transmitter and fiber temperature from -25 C to 45 C (measured, published). Lunar-night qualification of that link is not established by Mena et al. 2013. Boven 2026 uses White Rabbit on single-mode fiber for interferometer time, frequency, and data. | No radio horizon. Route length depends on layout and terrain. The radial minimum is in Section 4. | A digital capacity for the fiber is not found in the sources reviewed. FARSIDE carries the node signal on fiber. Its array rate of about 6 Mbps and its 10 Mbps return are Earth return (published; Burns et al. 2019), not a fiber specification. | Not found in the sources reviewed. The tether can also deliver power (FARSIDE; LARAF; Burns et al. 2021). The watts are not found. | P32 radial minimum 16.0 kg over 4.000 km (calculated from the published planning estimate of about 4 kg/km). Deployment hardware is excluded. | Study architectures and terrestrial astronomy links. Lunar-night thermal qualification of RFoF is not established by Mena et al. 2013. | Fiber transport avoids the radiated ingress path FARSIDE identifies. An integrated power conductor can still couple to the antenna; LARAF identifies RF chokes (published). Driver emissions in 5-50 MHz are not measured here. |
| Copper or power tether | FARSIDE distributes power on the science tether. The signal path described there is the optical fiber, not a copper RF line (published; Burns et al. 2019). Burns et al. 2021: tethers provide communications, data relay, and power; PRIME-type concepts use a tether to the lander for power, communications, and data. LARAF: power may share the cable. DEX lists coax as a transport option. | No radio horizon. Coupling and the as-routed length are not evaluated beyond the integrated-cable mass. | Not found in the sources reviewed. | Not found in the sources reviewed. | Copper-only mass is not found in the sources reviewed. The 4 kg/km figure is fiber and power cable integrated, and it is applied in the fiber row. | Study architectures. The sources reviewed do not describe this tether as flown. | LARAF states that cables may need RF chokes against cable-antenna interaction (published). Power-conversion noise is a separate source. LuSEE-Night shields the electronics, clocks them to a picket-fence supply, and uses fixed crystal-controlled converter frequencies so the processor can mask supply noise (published; Bale et al. 2023; Saliwanchik et al. 2024). Those practices are not a measurement of a halo tether. |

## 4. Calculated rates, halo night power, and battery mass

The tables in this section are the output of `sim.halo_link` and match `results/halo_link_v1.md`. Line of sight, timing, fiber, the reverse core-voltage broadcast, the core-beam reference, and snapshot return are part of that output and are included here so the study and the generated file stay the same.

### 4.1 Rates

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

### 4.2 Halo night power and battery mass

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

### 4.3 P32 core comparison

P32 wired-core comparison (calculated), reused from pathfinder_ref.li_ion_mass_kg at the core envelope with no halo additive. DEC-004 covers the core. This is not a halo mass.

| Config | Core elements | P core low (W) | m core low (kg) | P core high (W) | m core high (kg) |
| --- | --- | --- | --- | --- | --- |
| P32 | 24 | 30 | 99.8 | 262.5 | 873.4 |

### 4.4 Line of sight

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

### 4.5 Timing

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

### 4.6 Fiber

Radial tether length and mass (calculated). LARAF states that fiber optic and power cables integrated weigh about 4 kg/km (published planning estimate; Chen et al. 2024). Length is n_halo times the ring radius, the minimum if each halo element is reached radially from the core. Route length depends on layout. Deployment hardware is excluded.

| Config | Halo elements | Radius (m) | Radial length (km) | Mass (kg) |
| --- | --- | --- | --- | --- |
| P16 | 4 | 250 | 1.000 | 4.0 |
| P32 | 8 | 500 | 4.000 | 16.0 |
| P64 | 16 | 1000 | 16.000 | 64.0 |

### 4.7 Reverse core voltages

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

### 4.8 Core-beam reference

Core-beam reference (calculated). The beam count is a planning choice, not a sourced design. One shared reference is one beam. One beam per halo element is n_halo beams. Each beam has the raw voltage rate of one element stream, voltage_element_mbit_s. The shared reference is one broadcast from the core, received by each halo element. Distinct beams are separate streams: the core transmit rate is the beam count times one element stream, and each halo element receives one stream. Either choice yields L5-type products, one correlation per halo element (3750 * 64 bit * 4 products / 60 s). That is not the n_core halo-core baselines.

| Config | Beam count (planning choice) | Label | Per beam (Mbit/s) | Core transmit (Mbit/s) | Received per halo (Mbit/s) | Correlations per halo element | Product per element (Mbit/s) | Product aggregate (Mbit/s) | Delivery |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P16 | 1 | one shared reference | 720.000 | 720.000 | 720.000 | 1 | 0.016 | 0.064 | one broadcast from the core, received by each halo element |
| P16 | 4 | one beam per halo element | 720.000 | 2880.000 | 720.000 | 1 | 0.016 | 0.064 | one distinct beam per halo element; each halo element receives one beam |
| P32 | 1 | one shared reference | 720.000 | 720.000 | 720.000 | 1 | 0.016 | 0.128 | one broadcast from the core, received by each halo element |
| P32 | 8 | one beam per halo element | 720.000 | 5760.000 | 720.000 | 1 | 0.016 | 0.128 | one distinct beam per halo element; each halo element receives one beam |
| P64 | 1 | one shared reference | 720.000 | 720.000 | 720.000 | 1 | 0.016 | 0.256 | one broadcast from the core, received by each halo element |
| P64 | 16 | one beam per halo element | 720.000 | 11520.000 | 720.000 | 1 | 0.016 | 0.256 | one distinct beam per halo element; each halo element receives one beam |

### 4.9 Snapshot return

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

## 5. Findings and recommendation

P32 raw voltages are 720.000 Mbit/s per element and 5760.000 Mbit/s aggregate (calculated). L4, correlation against the 24 core elements, returns 0.384 Mbit/s per element and 3.072 Mbit/s aggregate (calculated). The ratio of those per-element return rates is 1875 (calculated). Against the 10 Mbit/s Earth-return reference, the L4 per-element ratio is 0.0384 (calculated). The reference is Earth return, not the halo link. The halo-halo-inclusive count is 31 correlations per element at 0.496 Mbit/s, and 220 unique baselines at 3.520 Mbit/s (calculated). One shared reference, L5, is 0.016 Mbit/s per element (calculated). Those return rates do not include the core voltages that L4 requires at the halo. Supported link rates are not found in the sources reviewed.

Forming L4 at the halo requires the core voltage streams there, not only a clock. The reverse path is one broadcast from the core, received by each halo element. The rate is n_core times one element stream and is not multiplied by the halo count. For P32 the raw broadcast is 17280.000 Mbit/s, the 2-bit broadcast is 8640.000 Mbit/s, and the 10 MHz subband broadcast is 3840.000 Mbit/s (calculated). The raw reverse broadcast is larger than the halo L0 aggregate return of 5760.000 Mbit/s and larger than the L4 aggregate return of 3.072 Mbit/s (calculated). The same ordering holds at the matching reduction: the 2-bit reverse broadcast of 8640.000 Mbit/s is larger than the halo L1 aggregate of 2880.000 Mbit/s, and the subband reverse broadcast of 3840.000 Mbit/s is larger than the halo L2 aggregate of 1280.000 Mbit/s (calculated). P16 and P64 raw broadcasts are 8640.000 Mbit/s and 34560.000 Mbit/s (calculated). The 10 MHz reverse broadcast is smaller than the full-band halo L0 aggregate of 5760.000 Mbit/s (calculated). It covers 10 MHz rather than 45 MHz, and it does not make L4 the baseline.

A core beam has the raw voltage rate of one element stream, 720.000 Mbit/s (calculated). The beam count is a planning choice. One shared reference is one broadcast at that rate, received by each halo element. One beam per halo element is 8 beams for P32: the core transmits 5760.000 Mbit/s and each halo element receives 720.000 Mbit/s (calculated). Either choice yields one correlation per halo element, 0.016 Mbit/s, not the 24 halo-core baselines (calculated).

Snapshot return for central correlation stores raw or channelized voltages on the element and returns them at the stored rate times the capture duty (calculated). Duties 1.00, 0.10, and 0.01 are planning estimates. For an L0 stream the per-element averages are 720.000, 72.000, and 7.200 Mbit/s (calculated). Critically sampled channelized 4-bit data use the same 4-bit, 2-polarization, 45 MHz stream, so the rate equals L0 (calculated). That product is not the 10 MHz subband. Stored volume per halo element for one 354 h night is 114696.000 GB, 11469.600 GB, and 1146.960 GB at those duties (calculated; GB is 1e9 bytes). On-element storage capacity required is that volume unless the data are returned during the night. Storage hardware capacity is not assessed. Duty cycling reduces integration time and raises noise by 1/sqrt(duty): the factors are 1.000000, 3.162278, and 10.000000 (calculated). Duty 1.00 does not reduce the average return below the stored rate.

At an additive of 0 W, which is not a measured processor or terminal load, the eight halo elements draw 10 W on the low envelope and 87.5 W on the high envelope, and the usable-basis lithium-ion masses are 33.3 kg and 291.1 kg (calculated). The same parametric additives, 0, 1, and 5 W, apply at every reduction level because the sources do not tie a wattage to a level. The P32 core comparison, with no halo additive, is 99.8 kg on the low envelope and 873.4 kg on the high envelope (calculated; reused from `pathfinder_ref.li_ion_mass_kg`). DEC-004 covers that core mass. It is not a halo result.

On a smooth sphere of radius 1738 km (published; NASA GSFC SpaceMath), the equal terminal height for a 500 m straight-line path is 0.017980 m, and for 1000 m it is 0.071922 m (calculated). A smooth sphere therefore sets a low mast height. Any local obstacle of that order can occult the path. Topography, craters, and boulders are not evaluated. No candidate site is claimed to have clear line of sight.

The RF period at 50 MHz is 20.0000 ns (calculated). With sigma_y = 1e-11 (planning value; DEX states that most available clocks have Allan variances better than 10^-11, published), the first-order phase is 0.1800 deg at 1 s, 10.8000 deg at 60 s, and 316.8000 deg at 1760 s (calculated). The Gaussian jitter for a 2% coherence loss is 11.5171 deg, or 0.6398 ns at 50 MHz (calculated). The 1 s and 60 s drifts lie inside that jitter. The 1760 s drift lies outside it. The averaging time at which the first-order phase equals the jitter is 63.984 s (calculated). At 50 MHz this timing tolerance is loose compared with centimetre-wavelength interferometry, because a fixed phase tolerance corresponds to a time tolerance that scales as 1/nu (calculated). A distributed reference, fiber or an optical or RF clock transfer, or periodic calibration inside that 63.984 s limit, can meet the 1 s and 60 s goals. The published DEX recalibration interval of 1760 s does not, under this first-order model, keep a 1e-11 clock inside the 2% goal for the whole interval. No lunar clock product is selected. The phase model is a first-order approximation.

Radial tethers to eight halo elements at 500 m are 4.000 km and 16.0 kg at the published planning estimate of about 4 kg/km (calculated). Deployment hardware is excluded. The cable mass is smaller than the additive-0 halo battery masses above. Mass is not the reason to prefer a tether. Power delivery and clock distribution are. The tether does not, by itself, close the wireless-link objective.

### Recommendation

Adopt for the P32 halo a free-space optical link that returns halo data to the wired core, with correlation performed centrally at the core. On each halo element, channelize, and capture scheduled raw or channelized voltage snapshots (duty-cycled capture, buffered on the element and read out at a lower average rate when the capture duty is below 1) for interferometry, interference diagnostics, and calibration checks. The decision is reversible. The choice keeps the wireless DEC-001 topology and is the transport against which pathfinder objective 6 can be closed. An optical carrier emits no radio-frequency carrier in or near 5-50 MHz. A tether remains available when power or a clock has to share the path, and it does not itself demonstrate the wireless link.

Retain as alternatives, computable in `sim/halo_link.py`: (a) continuous raw or reduced (2-bit, subband) halo voltages returned for central correlation over free-space optical; (b) local correlation at the halo against the core (L4), which needs the core voltage streams delivered to the halo, or local correlation against a core beam or shared reference (L5), which yields one product per halo element; (c) an mm-wave or RF link above 25 GHz, subject to measured in-band leakage; (d) a tethered fiber hybrid, analog or digital, which can carry raw voltages, power, and a clock.

L4 is not the baseline because of the reverse path. The P32 raw reverse broadcast is 17280.000 Mbit/s (calculated), against an L4 aggregate return of 3.072 Mbit/s and a halo L0 aggregate return of 5760.000 Mbit/s (calculated). A core beam does not restore the 24 halo-core baselines. It yields the L5 product of 0.016 Mbit/s per element (calculated).

Key assumption: the snapshot duty cycle and on-element buffering are acceptable for the pathfinder objectives, in particular continuous interferometry, foreground mapping, and transients. Storage capacity and the science duty cycle are not yet assessed. Duty 1.00 leaves the average return at the stored rate, 720.000 Mbit/s per element, and stores 114696.000 GB per halo element in one 354 h night (calculated). A duty below 1 raises the noise by the factors above and reduces integration time. Neither the on-element processing power nor the optical terminal power is sourced. The additives in Section 4 are a sensitivity range, not that budget.

Line of sight is a dependency of the free-space return. A clear line of sight on the halo paths is required. The smooth-sphere heights are calculated. Site topography has not been checked.

Under central correlation, halo-halo baselines can be formed at the core when the returned snapshots contain the voltages. Under the L4 alternative they are dropped unless the halo elements exchange data. Reprocessing uses the returned voltages. The 60 s drift of 10.8000 deg lies inside the 11.5171 deg jitter; the 1760 s drift of 316.8000 deg lies outside it, so the timing condition is a distributed reference or calibration inside 63.984 s. That timing limit does not, by itself, select the architecture. Terminal emissions in 5-50 MHz are unmeasured.

The calculated reverse path is larger than the halo return at the same reduction, which is why L4 is not the baseline. The 10 MHz reverse broadcast of 3840.000 Mbit/s is the case that falls below the full-band halo L0 aggregate, and it is not a full-band L4 feed. The snapshot baseline depends on the duty-cycle assumption above. Re-evaluation triggers belong in the decision-point issue ([issue #6](https://github.com/PixnBits/lunar-21cm-array/issues/6)).

## 6. 2027 ground program tests

Proposed. These tests are not results of this study.

1. Software demonstration of on-element channelization and of central correlation of returned raw or channelized voltage snapshots, including duty-cycled capture (proposed). Local correlation against delivered core voltages remains an alternative demonstration, not the baseline.
2. Conducted and radiated emissions of candidate digitizers, processors, and optical terminals across 5-50 MHz, in a shielded chamber (proposed).
3. Clock-distribution phase stability between a core reference and a halo node over the candidate transport (proposed).
4. Line-of-sight and pointing checks on a terrain mock-up or in a simulation (proposed).

Any test that operates an optical or RF transmitter, or powered link hardware, requires Nick's explicit go. This study operates no real RF transmitter and no powered link hardware.

## 7. Open items

- On-element processing power, optical-terminal power, and optical-terminal mass: not found in the sources reviewed.
- Sensitivity loss from 2-bit requantization: not quantified in this study.
- Storage hardware capacity for the snapshot volumes in Section 4.9, and the readout schedule that would turn a capture peak into the average return: not assessed. The calculated volume is the capacity required unless data are returned during the night.
- Which 10 MHz is used for L2, and whether the subband is retuned: not selected.
- Line of sight against site topography: open. No candidate site is claimed clear.
- In-band leakage of an RF link, and emissions of optical-terminal electronics in 5-50 MHz: not measured.
- Lunar-night thermal qualification of analog RFoF: not established by Mena et al. 2013.
- Halo-halo baselines can be formed at the core from returned voltages. The L4 alternative drops them unless the halo elements exchange data.
- Science duty cycle for snapshot capture: not selected. Duties 1.00, 0.10, and 0.01 are planning estimates. Noise scales as 1/sqrt(duty).
- Supported data rate of a core-to-halo voltage broadcast: not found in the sources reviewed.
- Clock implementation. No lunar clock product is selected. Under the first-order model, a 1e-11 clock over 1760 s exceeds the 2% coherence jitter.
- The additive power is not tied to a reduction level.
- Visibility dumps of 60 s versus the duration of the transients in objective 5: not assessed.
- Deployment hardware is excluded from the 16.0 kg fiber mass.
- Supported data rate, in Mbit/s, of each link option: not found in the sources reviewed.
- Re-evaluation triggers: decision-point issue ([issue #6](https://github.com/PixnBits/lunar-21cm-array/issues/6)).

## 8. References

- Bale et al. 2023, LuSEE-Night. https://arxiv.org/abs/2301.10345
- Boven 2026, White Rabbit in radio interferometry, Experimental Astronomy 61, 3. https://pmc.ncbi.nlm.nih.gov/articles/PMC12764694/
- Brinkerink et al. 2025, The Dark Ages Explorer (DEX). https://arxiv.org/abs/2504.03418
- Burns et al. 2019, FARSIDE. https://arxiv.org/abs/1911.08649
- Burns et al. 2021, Low Radio Frequency Observations from the Moon Enabled by NASA Landed Payload Missions. https://arxiv.org/abs/2102.02331
- Burns et al. 2026, The FarView Low Frequency Radio Array on the Moon's Far Side. https://arxiv.org/abs/2601.16170
- Chen et al. 2024, Large-scale Array for Radio Astronomy on the Farside (LARAF). https://arxiv.org/abs/2403.16409
- Recommendation ITU-R RA.479-5. https://www.itu.int/rec/R-REC-RA.479/
- Mena et al. 2013, A Radio-Frequency-over-Fiber link for large-array radio astronomy applications. https://arxiv.org/abs/1308.5481
- NASA GSFC SpaceMath. https://science.gsfc.nasa.gov/attic/spacemath.gsfc.nasa.gov/weekly/3Page19.pdf
- Polidan et al. 2024, FarView. https://arxiv.org/abs/2404.03840
- Saliwanchik et al. 2024, LuSEE-Night power requirements and power generation strategy. https://arxiv.org/abs/2407.07173
- Zemba 2024, NASA Lunar Surface Communications Architecture, NTRS 20240008640. https://ntrs.nasa.gov/citations/20240008640
