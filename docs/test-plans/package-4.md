# Package 4. On-sky small-cluster calibration and an optical-link demonstration, 30 to 50 MHz

Status: plan only. No hardware has been operated. This package requires N Oliver's explicit go before any hardware work.

Sources for the quantities below: `docs/phase1-program-v1.md` Sections 5 and 6; `docs/halo-link-v1.md` Sections 3, 4, 6, and 7; `docs/beamformer-cal-v1.md` Sections 7, 9, and 11; `docs/decision-log.md` DEC-006 and DEC-009. The program text names this hardware gate as Nick's explicit go (`docs/phase1-program-v1.md` Section 5). This plan states that gate as N Oliver's explicit go.

## Objective and decision link

Demonstrate, on the Earth sky from 30 to 50 MHz (planning estimate, published), a small-cluster calibration and a free-space optical return of the kind DEC-006 adopts for the P32 halo: channelized or raw voltage snapshots, correlated at a core. The same setup can host the halo-clock measurement named in the risk register.

The package produces evidence for DEC-006 and [issue #6](https://github.com/PixnBits/lunar-21cm-array/issues/6), for the halo-clock row under DEC-009 and [issue #11](https://github.com/PixnBits/lunar-21cm-array/issues/11), and for the risk-register rows "Halo snapshots and the reverse path", "Halo clock", and "Receiver noise above the crossover" (`docs/phase1-program-v1.md` Section 6). `docs/halo-link-v1.md` Section 6 and `docs/beamformer-cal-v1.md` Section 11 list the ground measurements this package can host. The core grating lobe is in the same band and is not retired by any package (`docs/phase1-program-v1.md` Section 6).

This package does not by itself change any decision. Storage capacity and the science duty cycle are not assessed (DEC-006). The acceptance criterion is not yet defined.

## Quantities and acceptance criteria

`docs/phase1-program-v1.md` Section 5 states the acceptance as not yet defined. The 30 to 50 MHz span is the upper part of the 5 to 50 MHz observing band (planning estimate, published) and sits in the receiver-noise-dominated region of the E1 baseline, which begins at 27.315495 MHz (calculated). The rows below are comparison references. They are not adopted pass/fail criteria.

| Quantity | Unit | Acceptance criterion | Source file and value | Label |
| --- | --- | --- | --- | --- |
| Package acceptance | — | Not yet defined. | `docs/phase1-program-v1.md` Section 5. | TBD. N Oliver defines the criterion from the delivered results named below. |
| Demonstration band | MHz | The package span is 30 to 50. Not a pass/fail limit. | `docs/phase1-program-v1.md` Section 5. | planning estimate, published, for the parent 5–50 MHz band |
| Receiver-noise crossover of the E1 baseline | MHz | Comparison reference. Receiver-noise acceptance is not yet defined. | `docs/phase1-program-v1.md` Section 6; `docs/dipole-em-fullwave-v1.md` Section 1: 27.315495. | calculated |
| First-order phase drift at 50 MHz over 60 s | deg | Comparison reference for the clock measurement. Not a pass/fail limit. | `docs/halo-link-v1.md` Section 4.5; `docs/beamformer-cal-v1.md` Section 9: 10.8000. Model input sigma_y = 1e-11. | calculated; sigma_y is a planning value. DEX states that most available clocks have Allan variances better than 10^−11 (published) |
| Coherence jitter for a 2% coherence loss | deg | Comparison reference. Not a pass/fail limit. | `docs/halo-link-v1.md` Section 4.5: 11.5171. | calculated |
| Coherence-limit averaging time at 50 MHz | s | Comparison reference. The 60 s dump lies inside it. The published 1760 s DEX interval does not, under this model. | `docs/halo-link-v1.md` Section 4.5: 63.984. The 1760 s interval is published. Phase at 1760 s is 316.8000 deg (calculated). | calculated, except the 1760 s interval |
| Averaged coherence and residual phase at 60 s and 50 MHz | 1, deg | Comparison references. Not pass/fail limits. | `docs/beamformer-cal-v1.md` Section 7: coherence 0.99852022, residual 5.4000. | calculated |
| L0 voltage rate per halo element | Mbit/s | Comparison reference. A supported link rate was not found. | `docs/halo-link-v1.md` Section 4.1: 720.000. | calculated |
| Average return at capture duties 1.00, 0.10, and 0.01 | Mbit/s | Comparison references. The duties are not a selected science duty cycle. | `docs/halo-link-v1.md` Section 4.9: 720.000, 72.000, and 7.200 per element. | calculated; duties are planning estimates |
| Stored volume per halo element for one 354 h night at those duties | GB | Comparison references for the unassessed storage requirement. GB is 1e9 bytes. Not a capacity this demonstration must fill. | `docs/halo-link-v1.md` Section 4.9: 114696.000, 11469.600, and 1146.960. | calculated |
| Noise factor 1/sqrt(duty) at those duties | 1 | Comparison reference. Not a pass/fail limit. | `docs/halo-link-v1.md` Section 4.9: 1.000000, 3.162278, and 10.000000. | calculated |
| On-element storage capacity and science duty cycle | GB, 1 | Not assessed. Do not adopt a duty cycle in this package. | `docs/decision-log.md` DEC-006; `docs/halo-link-v1.md` Section 7. | TBD. A measurement or a decision that names storage capacity and the science duty cycle resolves this cell. |
| Optical-terminal power, mass, and supported data rate | W, kg, Mbit/s | Not criteria. No values were found. Record the as-built values if the hardware reports them. | `docs/halo-link-v1.md` Section 7: not found in the sources reviewed. | TBD. Record as-built power, mass, and data rate if the hardware reports them. |
| Equal terminal height for a smooth-sphere path | m | Comparison reference for a line-of-sight check. Not a mast specification. | `docs/halo-link-v1.md` Section 4.4 and Section 5: 0.017980 at 500 m; 0.071922 at 1000 m. Sphere radius 1738 km is published (NASA GSFC SpaceMath, as cited there). | calculated |
| Terminal emissions in 5–50 MHz | mK | Unmeasured. If this demonstration records them, the temperature comparison is the Package 2 method. This package's acceptance stays not yet defined. | `docs/halo-link-v1.md` Section 5 and Section 7. | TBD. Record the spectrum in this demonstration if the go reference includes it. This package's acceptance stays TBD. |
| Element count of the small cluster | count | TBD. The reference layout is P32: 24 core elements and 8 halo elements. | `docs/phase1-program-v1.md` Section 2; DEC-005. The demonstration count is not stated. | TBD; layout is a planning estimate |
| Core grating onset and 50 MHz core natural sidelobe | MHz, dB | Context only. The risk register says this risk does not retire. | `docs/phase1-program-v1.md` Section 6: onset 17.634850; sidelobe 0.0000 at 50 MHz. | calculated |
| Repeat count and demonstration duration | count, h | TBD. | Not stated in the program. | TBD |

N Oliver can define the criterion from three delivered results: a measured clock phase or Allan deviation at 50 MHz on averaging times that include 60 s, 63.984 s, and the published 1760 s interval; a recorded optical transfer of a snapshot or test pattern, with the achieved rate and the as-built terminal emissions in 5–50 MHz; and a small-cluster data set from 30 to 50 MHz with the capture duty and the stored volume written down. A measured front-end noise in this band is the same receiver-noise evidence Package 3 can supply (issue #10). None of those results is a pass/fail limit until N Oliver sets one.

## Setup and equipment class

A small cluster of dipole receivers and a correlator or an equivalent recorder at a core. A free-space optical transmitter and receiver for the halo return. A spectrum receiver or the cluster's own spectrometers for 30 to 50 MHz (planning estimate, published). A phase or Allan-deviation measurement between a core reference and a halo node. An optical power meter, class only, if the facility has one; the repository states no optical power. A terrain mock-up is optional and is used only if the go reference calls for the line-of-sight check in `docs/halo-link-v1.md` Section 6, item 4.

The element count, the path length, and whether the path is the 500 m planning-estimate halo radius are TBD in the go reference. Do not assume the Earth path equals 500 m. No part number, vendor, wavelength, or price is selected. Optical-terminal wavelength and power were not found in the sources reviewed.

A software check of channelization and of central correlation, with no transmitter powered, is the first proposed item in `docs/halo-link-v1.md` Section 6. It may be prepared before hardware is powered. It is not the package, and it does not authorize the transmitter.

## Procedure

1. Confirm two authorizations in the go reference: powered RF, and a powered optical transmitter. The optical transmitter stays off until the go reference also names the eye-safety controls in "Safety and regulatory constraints". If those controls are still unconfirmed, do not enable the optical transmitter. The RF portion may proceed only if the go reference separates the two authorizations. If it does not, both stay off.

Eye-safety controls for the optical transmitter: to be confirmed.
2. Pre-test checks, transmitters off. Record the element count, the surveyed spacing, the optical path length, and the terminal heights. Record the clock identity as marked on the hardware. No lunar clock product is selected in the repository (`docs/halo-link-v1.md` Section 4.5).
3. Run the software check of channelization and central correlation on recorded or synthetic voltages if that check is available. It uses no transmitter. Record the software identity and version. Absence of the check does not block later steps that the go reference has separately authorized, and it does not complete the package.
4. Calibrate the receivers across 30 to 50 MHz (planning estimate, published) and calibrate the phase-measurement setup at 50 MHz (planning estimate, published). Record calibration identifiers and dates. Calibrate the optical power meter if one is used. If no power meter is available, record optical power as not measured.
5. Clock measurement, RF reference only, optical transmitter still off unless step 1 released it. Measure phase, or Allan deviation, of the halo node against the core reference at 50 MHz. Include averaging times of 60 s, of the 63.984 s coherence limit, and of the published 1760 s DEX interval. Store the measured phase at each averaging time. The comparison values are 10.8000 deg at 60 s and 316.8000 deg at 1760 s (calculated). The criterion remains not yet defined.
6. Optical demonstration, only after step 1. Terminate the beam, clear the path, then enable the transmitter. Transfer a known test pattern or a voltage snapshot from the halo terminal to the core terminal. Record the path length, the pointing method, the achieved rate, the capture duty actually used, the bytes stored, and any loss of lock. Do not adopt 1.00, 0.10, or 0.01 as the science duty. If a terrain mock-up is in the go reference, repeat the transfer with that mock-up and record whether the path was clear. The smooth-sphere heights are comparison references, not required mast heights.
7. On-sky collection from 30 to 50 MHz with the cluster as authorized. Record raw or channelized voltages and the products the correlator forms. This is a terrestrial sky. Record the RFI environment as observed. Do not describe the data as a lunar Dark Ages measurement. If the element count is below the P32 core of 24 (planning estimate, DEC-005), record that the DEC-009 redundant-calibration counts are not reproduced by this cluster.
8. If the go reference includes terminal emissions, record a 5–50 MHz spectrum of the operating optical terminal by the Package 2 geometry, or record that the spectrum was taken in a different geometry and mark the referral TBD. The temperature criterion for that spectrum is Package 2's. It is not a new acceptance for this package.
9. Repeats and duration are the values in the go reference. If they are absent, perform one clock run, one optical transfer, and one on-sky collection, and label the repeat count and the duration TBD.
10. Shutdown. Disable the optical transmitter and terminate the aperture. Unpower the RF front ends. Confirm the beam path is safe. Copy the data products and write checksums before leaving the site.

## Safety and regulatory constraints

Two hazards are specific to this package. The first is radio-frequency exposure and terrestrial emission from receivers that are also transmitters or from calibration sources, outdoors if the collection is on-sky. An RF-exposure limit for this test, and an authorization to transmit at the test site: to be confirmed.
Numeric limits are TBD. The demonstration band is 30 to 50 MHz (planning estimate, published).
ITU-R RA.479-5, as cited in `docs/halo-link-v1.md` Section 3, recommends constraints on active transmissions in the lunar shielded zone, including avoidance of active use below 300 MHz there (published). That recommendation is the lunar frame. It is not an Earth license, and this plan does not quote an exposure number from it.

The second hazard is the optical transmitter. A laser or optical eye-safety standard applicable to the terminal: to be confirmed.
Classification, wavelength, power, and exposure limit are TBD. The repository does not state a terminal power or a wavelength (`docs/halo-link-v1.md` Section 7). No numeric eye-safety limit is stated here.

Controls: the optical transmitter remains off until the go reference names the standard to be confirmed and the controls that apply; the beam is enclosed, baffled, or terminated before enable; nobody looks along the beam; the path is clear before enable; RF calibration sources are off except during the recorded sweeps; outdoor transmission waits on the authorization named in the go reference. Electrical lockout applies before connectors are changed.

## Data products and file formats

Files are test products. This plan does not write them into `data/` or `results/`. The directory is the one named in the go reference, or TBD if unnamed.

`package4_clock.csv`. Columns: `utc_start`, `frequency_MHz`, `tau_s`, `phase_deg`, `allan_deviation`, `allan_deviation_unit`, `repeat_index`.

`package4_optical.csv`. Columns: `utc_start`, `path_length_m`, `terminal_height_tx_m`, `terminal_height_rx_m`, `achieved_rate_Mbit_s`, `duty`, `bytes_stored`, `pattern_id`, `lock` (yes or no), `mockup` (yes or no), `optical_power_W` (blank if not measured), `wavelength_m` (blank if not measured).

`package4_onsky.csv`, or a binary voltage file plus a sidecar if the recorder does not emit CSV. The sidecar `package4_onsky.json` states the format, the element count, the frequency limits in MHz, the sample rate, the bit depth, the polarization count, and the capture duty. CSV, when used, has columns `utc_start`, `element_id`, `frequency_MHz`, `visibility_or_voltage_real`, `visibility_or_voltage_imag`, `quantity` (`voltage` or `visibility`).

`package4_rfi.csv`. Columns: `utc_start`, `frequency_MHz`, `notes`. Free text in `notes` describes the observed terrestrial RFI. No numeric RFI mask is adopted.

`package4_terminal_emissions.csv`. Same columns as `package2_radiated.csv` when that measurement is in scope. Omit the file when it is not.

`package4_metadata.json`. Fields: `package`, `go_reference`, `operator`, `date`, `site`, `element_count`, `instruments`, `rf_authorization` (or `TBD`), `repeat_count` (or `TBD`), `duration_h` (or `TBD`), `software_identity`, `checksums`.

`eye_safety_standard`: to be confirmed.

Checksums are SHA-256, hex-encoded, in the metadata and in `package4_manifest.sha256`.

## Analysis

Compare the clock series with `sim.halo_link` (`python3 -m sim.halo_link`) and with the clock table in `sim.beamformer_cal` (`python3 -m sim.beamformer_cal`). The comparison quantities are the 10.8000 deg drift at 60 s, the 11.5171 deg jitter, the 63.984 s limit, and the 316.8000 deg drift at 1760 s, all at 50 MHz. A measured Allan deviation that differs from the 1e-11 model is the issue #11 trigger condition. It is not, by itself, a pass or fail, because the criterion is not yet defined.

Compare achieved rate, duty, stored bytes, and noise factor with the Section 4.9 snapshot table. Do not select a science duty. Compare any in-band terminal spectrum by the Package 2 referral, using `sim.emissions_budget`.

`analysis/package_4_cluster.py` would read these files and write the comparison. TBD. Not implemented. This plan does not add it. No compute hardware is selected (`docs/beamformer-cal-v1.md` Section 9).

## Go/no-go gate

This package requires N Oliver's explicit go before any hardware work. The gate is owned by N Oliver.

Entry. The go reference is recorded and states whether RF and the optical transmitter are separately authorized. Eye-safety controls are named before the optical transmitter is enabled. The Section 5 work order places Package 3 before this package. A further technical hold for the Package 3 beam is not stated beyond that order and is TBD. `docs/beamformer-cal-v1.md` Section 11 names a measured dipole beam as one input that would support DEC-009; that beam is a Package 3 product. The element count may be TBD at entry; the on-sky step then waits until the go reference sets it.

Exit. The clock file covers 60 s, 63.984 s, and 1760 s at 50 MHz (calculated; the 1760 s interval is published; 50 MHz is a planning estimate, published), or a recorded gap says which averaging time was not taken. The optical file exists if the transmitter was authorized, and it records rate, duty, bytes, and path length. The on-sky file covers 30 to 50 MHz for the authorized element count. N Oliver records whether these data are enough to define an acceptance criterion. That record does not change DEC-006 or DEC-009. Storage capacity and the science duty cycle remain not assessed.

## Cost and schedule

not found / not yet costed (`docs/phase1-program-v1.md` Section 5).

No demonstration duration is stated in the repository. It is TBD until a schedule is costed. The 60 s dump, the 63.984 s coherence limit (calculated), and the 1760 s DEX interval (published) are averaging times for the clock comparison. They are not a costed schedule. The 354 h night used for the snapshot-volume reference is the published equatorial night (`docs/halo-link-v1.md` Section 4.9). It is not the length of this demonstration.
