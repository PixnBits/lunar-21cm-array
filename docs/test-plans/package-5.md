# Package 5. Battery and thermal-cycle test over 354 h

Status: plan only. No hardware has been operated. This package requires N Oliver's explicit go before any hardware work.

Sources for the quantities below: `docs/phase1-program-v1.md` Sections 5 and 6 and the Night power ledger; `docs/night-power-trade-v1.md` Sections 1, 3, 4, 5, and 6; `docs/decision-log.md` DEC-004 and DEC-005. The program text names this hardware gate as Nick's explicit go (`docs/phase1-program-v1.md` Section 5). This plan states that gate as N Oliver's explicit go.

## Objective and decision link

Run a battery and thermal-cycle test whose powered night-equivalent interval is the published 354 h equatorial night used for sizing. Measure electrical load versus temperature, usable capacity, charge and discharge behavior, self-heating, and recharge. Record conducted and radiated emissions of the power electronics on that run so they can be read with the Package 2 results.

The package produces evidence for DEC-004 and for the risk-register row "Night power and halo power" (`docs/phase1-program-v1.md` Section 6). The proposed measurements are the five items in `docs/night-power-trade-v1.md` Section 6. The trigger is a measured per-element night power that moves battery mass across a later limit (issue #4 and issue #6). No such limit is defined.

This package does not by itself change any decision. It does not define the pathfinder night-power budget. DEC-004 states that no pathfinder night-power budget is defined. Halo power remains undecided (DEC-005). Radioisotope hardware is outside this package: DEC-004 keeps radioisotope heater units as a contingent alternative and excludes fission for the pathfinder. This plan does not heat with a radioisotope source and does not call for plutonium hardware.

## Quantities and acceptance criteria

`docs/phase1-program-v1.md` Section 5 states the acceptance as not yet defined. The rows below are comparison references or open inputs. They are not adopted pass/fail criteria. The 20 W, 50 W, 100 W, and 500 W loads in `docs/night-power-trade-v1.md` Section 4 are illustrative planning estimates, not a pathfinder budget and not the load for this test.

| Quantity | Unit | Acceptance criterion | Source file and value | Label |
| --- | --- | --- | --- | --- |
| Package acceptance | — | Not yet defined. | `docs/phase1-program-v1.md` Section 5. | TBD. N Oliver defines the criterion from the measured energy, power, capacity, and temperature record. |
| Powered night-equivalent interval | h | The interval under test is this published night. It is not a pass/fail result. | `docs/phase1-program-v1.md` Section 5; `docs/night-power-trade-v1.md` Section 3: 354. Equatorial lunar night, BRACES-TP, as cited there. | published |
| LuSEE-Night duration at its site | h | Comparison reference for a different site. Not the interval of this test. | `docs/night-power-trade-v1.md` Section 1: 328. | published |
| Usable-basis lithium-ion specific mass | kg/W | Comparison reference for a later mass limit. Not a pass/fail limit. | `docs/phase1-program-v1.md` Night power ledger: 3.327068, from 160 Wh/kg, usable fraction 0.70, discharge efficiency 0.95. | calculated |
| MMRTG crossover on the usable basis | W | Comparison reference. This package does not test an MMRTG. | `docs/phase1-program-v1.md` Night power ledger; `docs/night-power-trade-v1.md` Section 5: 13.53. | calculated |
| Nameplate lithium-ion crossover | W | Comparison reference. Not a pass/fail limit. | `docs/night-power-trade-v1.md` Section 5: 20.34. | calculated |
| Sizing inputs | Wh/kg, 1, 1 | Comparison inputs of the specific-mass formula. Not measured properties of the article and not pass/fail limits. | `docs/night-power-trade-v1.md` Section 3: 160 Wh/kg (published); usable fraction 0.70, from the LuSEE-Night 30% minimum state of charge (published); discharge efficiency 0.95 (published model assumption). Effective specific energy 106.4 Wh/kg (calculated). | published, except 106.4 Wh/kg calculated |
| Pathfinder night-power budget, including heaters | W | Not defined. The test load is TBD until the go reference names a load for the run. Naming a load does not adopt a pathfinder budget. | `docs/decision-log.md` DEC-004; `docs/night-power-trade-v1.md` Section 7. | TBD. The go reference names the test load. That naming does not adopt a pathfinder budget. |
| P32 total night-power envelopes and usable-basis battery mass | W, kg | Comparison references from the pathfinder model. Not the acceptance load. | `docs/phase1-program-v1.md` Pathfinder ledger: 40 W and 133.1 kg on the low envelope; 350 W and 1164.5 kg on the high envelope. | calculated |
| LuSEE-Night battery temperature window | °C | Published window for that battery. Not the abort limit for this article. | `docs/night-power-trade-v1.md` Section 1: about −5 to 30. | published |
| Abort temperature, abort voltage, and chamber profile | °C, V, °C(t) | TBD. N Oliver writes them in the go reference before the 354 h run starts. | Not stated for the pathfinder. `docs/night-power-trade-v1.md` Section 6, item 2, calls for a measurement at the planned battery temperature limits. Those limits are not defined. | TBD |
| Vacuum required | — | TBD. Section 5 names a thermal cycle. It does not state a vacuum environment. | `docs/phase1-program-v1.md` Section 5. | TBD |
| Recharge duration relative to the lunar day | h | Measure the recharge duration. The lunar-day denominator is TBD. The repository states 354 h as the night, not as that denominator. | `docs/night-power-trade-v1.md` Section 6, item 4. | TBD |
| RFC round-trip efficiency | % | Not a criterion. Measure it only if the go reference names accessible RFC hardware. | `docs/night-power-trade-v1.md` Section 2: 55.9% (published), from a 10-cell stack test at 250 bar. | published |
| Emissions of chargers, converters, and battery management | mK | The temperature comparison, when it is made, is the Package 2 acceptance. This package's own acceptance remains not yet defined. | `docs/night-power-trade-v1.md` Section 6, item 3; `docs/emissions-budget-v1.md` Section 8. | TBD. The temperature comparison is the Package 2 acceptance. This package's acceptance is TBD until N Oliver defines it. |
| Repeat count | count | TBD. | Not stated in the program. | TBD |

N Oliver can define the criterion from a measured energy and a measured mean power over the 354 h interval, a measured usable capacity and discharge efficiency, the heater energy included in that interval, and the battery temperature record. Those measurements are what the risk register says would move battery mass against a later limit. The limit itself is not defined. The specific mass 3.327068 kg/W (calculated) is the conversion from a measured continuous power to a comparison mass. It is not the criterion.

## Setup and equipment class

Battery cycler. Thermal chamber. The chamber is a thermal-vacuum chamber only if the go reference sets vacuum to yes. Programmable electrical load. Voltage, current, and temperature instrumentation. A shielded-chamber emissions setup of the Package 2 class, used for the charger, converter, and battery-management measurement during or beside the run. Heater power is included in the load measurement when heaters are part of the article.

The article is a lithium-ion battery and the power electronics named in the go reference, consistent with the DEC-004 baseline of solar photovoltaic generation plus lithium-ion storage. The photovoltaic array itself is not given a mass or an electrical specification in the night-power sizing assumptions (`docs/night-power-trade-v1.md` Section 3 excludes photovoltaic array, structure, thermal hardware, and cabling mass). Do not add an unstated array. No part number, vendor, cell format, or price is selected.

## Procedure

1. Confirm the go reference. It must name the article, the test load in watts, the abort temperature, the abort voltage, whether vacuum is used, and the charge and discharge cutoff method. If the load or either abort limit is absent, do not start the 354 h powered run. Those fields are TBD until N Oliver writes them. Naming them does not create the DEC-004 budget.
2. Pre-test checks, cycler disconnected. Inspect the article. Record the nameplate capacity and mass as printed on the article. Those printed values are article data, not program requirements. Confirm overcharge and over-discharge cutoffs operate at the abort limits in the go reference. Confirm the chamber abort removes load power.
3. Calibrate the voltage, current, power, and temperature instruments. Record calibration identifiers and dates. Record the location of each temperature sensor on the article.
4. Capacity and efficiency, before the long interval. Charge and discharge at the named load. Record usable capacity, charge energy, discharge energy, and the self-heating temperature rise. The sizing assumptions 0.70 and 0.95 are comparison inputs. They are not the pass limits for this discharge.
5. Emissions of the charger, converter, and battery-management electronics, with fixed-frequency switching and with free-running switching if the article can do both (`docs/night-power-trade-v1.md` Section 6, item 3). The science band for that measurement is 5 MHz to 50 MHz (planning estimate, published). Use the Package 2 procedure and file columns. If Package 2 results for the same articles already exist, record the pointer to those files and do not repeat the sweeps unless the go reference asks for a repeat at temperature. Switching frequencies are recorded as implemented. No project clock frequency is adopted.
6. Thermal cycle. Apply the named load for 354 h (published). The temperature-versus-time profile is the one in the go reference. If the profile is still TBD, do not substitute the LuSEE-Night window and do not start this step. Record chamber temperature, article temperature, bus voltage, current, and power on a cadence the go reference names. If that cadence is absent, it is TBD and step 6 waits. If vacuum is yes, pump down only under the facility procedure named in the go reference, then run the same electrical interval.
7. Recharge after the interval. Record recharge energy, recharge duration, and emissions during recharge (`docs/night-power-trade-v1.md` Section 6, item 4). Leave the ratio of that duration to the lunar day as TBD until a cited day length is named.
8. RFC hardware is measured only if the go reference names an accessible article. Record round-trip efficiency and parasitic loads at the power the go reference names. The published 55.9% figure is a comparison from a different stack. It is not the criterion. If no RFC article is named, skip this step.
9. Repeats. One 354 h interval is the package interval. Further intervals are TBD unless the go reference sets a count. A repeat is another full interval, not a shorter substitute.
10. Shutdown. Remove the load. Bring the battery to the storage state named in the go reference. If that state is unnamed, leave the storage state TBD and do not invent a state of charge; isolate the terminals and record the open-circuit voltage. Return the chamber to ambient, and to atmosphere if it was under vacuum. Copy the data products and write checksums before the article is moved.

## Safety and regulatory constraints

The hazards are battery thermal runaway, overcharge, over-discharge, electrical shock, and the chamber environment. If vacuum is used, add vacuum hazards: implosion of viewports, trapped volumes, and inability to open the chamber quickly. If the chamber uses a cryogen or a refrigerant, that fluid is a contact and asphyxiation hazard. The fluid is TBD until the facility is named.

A battery-safety standard covering thermal runaway and overcharge for the cells under test: to be confirmed.
Numeric limits from any such standard are TBD. The repository does not cite one. NSPM-20, cited in `docs/night-power-trade-v1.md` Section 2, is the launch-authorization memorandum for space nuclear systems. It is not a laboratory battery standard, and this package uses no radioisotope hardware.

The LuSEE-Night window of about −5 °C to 30 °C and the published 8% and 30% state-of-charge figures (`docs/night-power-trade-v1.md` Section 1) describe that mission. They are not the abort limits for this article.

Controls: cutoffs tested in step 2 before the long run; continuous temperature and voltage watch against the abort values in the go reference; load removal on abort; a fire-containment method as the facility specifies, class only, unnamed here; lockout before terminals are handled; no personnel inside a closed thermal or vacuum chamber; chamber opening only after the facility's return-to-ambient procedure. Emissions sweeps follow the Package 2 controls.

## Data products and file formats

Files are test products. This plan does not write them into `data/` or `results/`. The directory is the one named in the go reference, or TBD if unnamed.

`package5_capacity.csv`. Columns: `utc_start`, `utc_end`, `direction` (`charge` or `discharge`), `energy_Wh`, `capacity_Ah`, `mean_power_W`, `temperature_rise_C`, `repeat_index`.

`package5_timeseries.csv`. Columns: `utc`, `elapsed_h`, `chamber_temperature_C`, `article_temperature_C`, `voltage_V`, `current_A`, `power_W`, `heater_power_W`, `vacuum` (yes or no), `pressure_Pa` (blank if not under vacuum).

`package5_recharge.csv`. Columns: `utc_start`, `utc_end`, `duration_h`, `energy_Wh`, `mean_power_W`.

`package5_emissions_radiated.csv` and `package5_emissions_conducted.csv`. Same columns as the Package 2 radiated and conducted files, plus `switching` (`fixed` or `free_running`) and `article_temperature_C`.

`package5_rfc.csv`. Present only if step 8 runs. Columns: `utc_start`, `power_W`, `round_trip_efficiency`, `parasitic_power_W`.

`package5_metadata.json`. Fields: `package`, `go_reference`, `operator`, `date`, `facility`, `instruments`, `test_load_W`, `abort_temperature_C`, `abort_voltage_V`, `profile`, `vacuum`, `repeat_count` (or `TBD`), `package2_pointer` (or `none`), `checksums`. The load and abort fields are copies of the go reference. They are test conditions, not a pathfinder budget.

Checksums are SHA-256, hex-encoded, in the metadata and in `package5_manifest.sha256`.

## Analysis

Compare a continuous power inferred from the 354 h energy with `sim.night_power_sizing` (`python3 -m sim.night_power_sizing`). The specific mass 3.327068 kg/W (calculated) and the 13.53 W crossover (calculated) are the comparison figures in the Phase-1 night-power ledger. State the comparison mass as calculated from the measured power by that model. Do not describe it as a measured battery mass unless the article was weighed, and do not adopt it as the pathfinder budget.

Emissions files are referred with `sim.emissions_budget`, by the Package 2 rules. Fixed-frequency and free-running cases are reported separately.

`analysis/package_5_night_power.py` would read these CSVs and write the energy, specific-mass comparison, and emissions referral. TBD. Not implemented. This plan does not add it.

## Go/no-go gate

This package requires N Oliver's explicit go before any hardware work. The gate is owned by N Oliver.

Entry. The go reference is recorded and contains the test load, both abort limits, the thermal profile, and the vacuum choice. Instrument calibration is recorded. Package 2 results are not an electrical prerequisite for the 354 h run (published equatorial night). They are the comparison input for the emissions item. The Section 5 work order places Package 2, and the intervening packages, before this package. If Package 2 files do not yet exist, the emissions item stays open and is not scored as a failure of the battery interval.

Exit. The timeseries covers 354 h (published) at the named load, or the file ends at an abort and the abort record says which limit tripped. Capacity, recharge, and metadata exist. Emissions files exist or point at Package 2 files for the same articles. N Oliver records whether the measured energy is enough to define an acceptance criterion and whether it moves the later mass limit named in the risk register. No such limit is defined today. The record does not change DEC-004 and does not decide halo power.

## Cost and schedule

not found / not yet costed (`docs/phase1-program-v1.md` Section 5).

The 354 h figure is the published equatorial night used for sizing (`docs/phase1-program-v1.md` Section 5; `docs/night-power-trade-v1.md` Section 3). It is the powered interval inside the test, not a costed laboratory schedule. Elapsed time for setup, recharge, thermal transitions, and any repeat is TBD until a schedule is costed. The 328 h LuSEE-Night figure is a published duration at a different site. It is not a schedule for this package.
