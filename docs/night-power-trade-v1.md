# Lunar-Night Power Trade Study, v1

- **Date:** 2026-12-29
- **Status:** Draft for review. No decision recorded.
- **Scope:** Night-power options for a modular, Earth-built pathfinder of tens of dipole elements (planning estimate) on the lunar far side at mid or low latitudes. Starship cargo delivery is assumed available from 2028 (planning estimate). The 2027 Phase-1 ground program (planning estimate) includes power-system tests.
- **Conventions:** Every quantity is labeled measured, calculated, or planning estimate. "Published" marks a value stated by the cited source. No pathfinder power budget is defined here; the loads in Section 4 are illustrative planning estimates.

## 1. Published night-power figures from reference concepts

| Concept | Architecture and night-power choice | Published figures | Source |
| --- | --- | --- | --- |
| FarView (ISRU-built, 100,000 dipoles, published) | In-situ silicon solar arrays for lunar day; night energy storage required, batteries including in-situ manufactured batteries and regenerative fuel cells named as candidates. Subarrays individually powered. | About 1 W per dipole antenna (published planning estimate, "considerable uncertainty"; data acquisition, processing, and heaters only notionally included). A 400-dipole subarray needs about 500 W (published), i.e. an energy storage system supplying at least 400-500 W continuously for 14 days of darkness (published). Night operation preferred to eliminate solar interference (published). | Polidan et al., FarView, arXiv:2404.03840, Sec. 3.4: https://arxiv.org/abs/2404.03840 |
| FARSIDE (128 nodes, tethered, published) | Base station powered by a pair of enhanced MMRTG (eMMRTG) units; science tether distributes power to nodes in series at constant current. Each node kept warm through the night by one radioisotope heater unit (RHU) with a reverse-operation thermal switch. Rover solar powered, hibernates at night, with four RHUs. | Pair of eMMRTGs, end-of-mission power 271 W, 30% contingency over normal requirements (published). Peak load 311 W for science at night (published), buffered by a 60 Ah battery (two 30 Ah units) discharging to approximately 60% during night science (published). Base-station bus boosted to about 300 V, constant current about 20 mA AC (published). Per-node power consumption: not found. | Burns et al., FARSIDE Probe Study Report, arXiv:1911.08649, Secs. 3, 4.5.1, 4.6.1, 5: https://arxiv.org/abs/1911.08649 |
| LuSEE-Night (single instrument, 2023 description) | Solar arrays plus battery; lander required to cease operations before first nightfall. | Battery about 40 kg (published, approximate). DC-DC converters operate at fixed, crystal-controlled switching frequencies so that digital signal processing can mask power-supply noise (published). | Bale et al., LuSEE 'Night', arXiv:2301.10345: https://arxiv.org/abs/2301.10345 |
| LuSEE-Night (2024 power paper) | Photovoltaic array plus lithium-ion battery; spectrometer duty-cycled at night to preserve battery margin. | Lithium-ion battery, nominal capacity 7160 Wh, mass 50 kg (published); instrument total mass 128 kg (published); lunar night 328 h (published, site-specific). Battery specific energy 143.2 Wh/kg (calculated: 7160 Wh / 50 kg, pack basis). Battery temperature maintained between about -5 °C and 30 °C (published). Charge and discharge efficiencies 95% (published model assumption); 10% load uncertainty margin (published). Minimum safe state of charge 8% (published, described as aggressive); concept of operations minimum 30% (published). Continuous night operation not possible within the battery allocation (published). | Saliwanchik et al., LuSEE-Night power requirements and power generation strategy, arXiv:2407.07173: https://arxiv.org/abs/2407.07173 |

LuSEE-Night night loads, core instrument (published component values, arXiv:2407.07173): power distribution unit 0.1 W, picket-fence power supply 6 W, digital control board 2 W, spectrometer 9.25 W, preamplifiers 0.86 W. Sum 18.21 W (calculated), excluding battery heaters. Average power available from the full 7160 Wh over 328 h is 21.8 W (calculated); with a 30% minimum state of charge it is 15.3 W (calculated), consistent with the published need to duty-cycle.

## 2. Options

| Option | Specific energy or specific power (basis) | Maturity | EMI / RF considerations | Regulatory and availability constraints |
| --- | --- | --- | --- | --- | --- |
| Solar photovoltaic plus lithium-ion battery | 160 Wh/kg, state-of-the-art packaged Li-ion battery system (published; NASA BRACES-TP review, https://ntrs.nasa.gov/api/citations/20240010714/downloads/BRACES-TP_FY24%20GCD%20APR.pdf). 143.2 Wh/kg, LuSEE-Night flight battery (calculated, pack basis; arXiv:2407.07173). | Flight design for lunar-night far-side radio astronomy (LuSEE-Night). | Converter switching noise; LuSEE-Night uses fixed crystal-controlled switching frequencies and disables its maximum power point tracker and communications during observations (published, arXiv:2301.10345 and arXiv:2407.07173). Battery heating at night draws stored energy or requires RHUs. | None specific identified. |
| Regenerative (reversible) fuel cell plus solar | Minimum RFC system specific energy at least 320 Wh/kg; unitized reversible fuel cell analysis 814 Wh/kg including round-trip efficiency and parasitics; round-trip efficiency 55.9% (published; stack test, 10-cell stack at 250 bar). No state-of-the-art RFC system exists (published). Same source. | Breadboard. NASA Glenn breadboard RFC operated autonomously for over 550 h in open-loop laboratory tests; further work planned to reach TRL 6 (published): https://ntrs.nasa.gov/citations/20260002731. Thermal management, including a kW-scale thermal switch, identified as a development need (published): https://ntrs.nasa.gov/citations/20230011212. | Pumps, valves, and power conversion are potential conducted-emission sources; measured RFC emission data not found. | None specific identified. |
| Radioisotope power (MMRTG) with solar for day | 110 W electric at beginning of life, 72 W at end of design life (17 years), mass about 45 kg, beginning-of-life specific power 2.8 W/kg (published): NASA MMRTG fact sheet, https://www.nasa.gov/wp-content/uploads/2023/12/mmrtg-factsheet-updated-5-18-20.pdf. RHU outputs about 1 W of heat (published): https://science.nasa.gov/planetary-science/programs/radioisotope-power-systems/thermal-radioisotope-heater-units/ | Flight heritage (MMRTG on Curiosity and Perseverance). eMMRTG baselined by FARSIDE but described there as promising better efficiency, not flown. | Thermoelectric conversion has no switching; waste heat can replace electric heaters. RHUs "reduce potential electromagnetic interference that might be generated by electrical heating systems" (published, NASA RHU page). Power-conditioning emissions still apply. Measured MMRTG radio-emission data in the 21 cm band: not found. | Pu-238 supply: DOE target of 1.5 kg per year of heat source plutonium oxide by 2026 (published); one MMRTG contains 4.8 kg of plutonium dioxide fuel (published, MMRTG fact sheet). DOE, https://www.energy.gov/ne/articles/us-department-energy-completes-major-shipment-plutonium-238-nasa-missions. Launch authorization under NSPM-20 (2019), which covers RTGs, RHUs, and fission reactors: https://www.presidency.ucsb.edu/documents/national-security-presidential-memorandum-the-launch-spacecraft-containing-space-nuclear |
| Fission surface power | 40 kWe deployable concept, total carried basic mass 7446 kg, 10,046 kg with growth allowance and margin (published): Oleson et al., https://ntrs.nasa.gov/citations/20220004670. Specific power 5.37 W/kg basic, 3.98 W/kg with allowances (calculated). Concept places the reactor at least 1 km from users with transmission at ±2800 VDC (published). | Not flown. NASA Lunar Reactor-1: 20 kWe, launch-ready by 2030, operate at least five years (published, 23 Nov 2026): https://www.nasa.gov/directorates/rtmd/nasa-seeks-partners-to-design-first-nuclear-reactor-for-the-moon/. August 2025 directive set a minimum 100 kWe and readiness to launch by Q1 FY30 (published): https://www.nasa.gov/wp-content/uploads/2025/08/nasa-fsp-directive-aug42.pdf | Reactor, power conversion, and high-voltage transmission emissions: not found. Separation distance and cabling add deployment complexity. | NSPM-20 launch authorization; LR-1 must meet DOE safety standards (published). Scale (tens of kWe) far exceeds pathfinder needs. |

## 3. Sizing method

Implemented in `sim/night_power_sizing.py`.

- Night energy delivered: `E = P_night × t_night`.
- Storage mass, nameplate basis: `m = E / e`, where `e` is specific energy. This matches the BRACES-TP comparison, in which 10 kW × 354 h / 160 Wh/kg = 22,125 kg, consistent with its published "22,000 kg" (calculated).
- Storage mass, usable-fraction basis: `m = E / (e × f_usable × η_discharge)`.
- MMRTG count: `n = ceil(P_night / P_unit)`, `m = n × 45 kg`, evaluated at beginning of life (110 W) and end of design life (72 W).

Assumptions:
- `t_night` = 354 h, equatorial lunar night (published, BRACES-TP). LuSEE-Night uses 328 h at its site (published); night duration varies with site.
- `f_usable` = 0.70, from the LuSEE-Night concept-of-operations minimum state of charge of 30% (published).
- `η_discharge` = 0.95 (published LuSEE-Night model assumption).
- Loads are continuous over the night. Photovoltaic array, structure, thermal hardware, and cabling mass are excluded. RFC specific energies are treated as delivered-energy basis per the BRACES-TP definition.

## 4. Parametric sizing (illustrative loads, not a pathfinder budget)

Night loads are planning estimates chosen to span the published range: 20 W (order of the LuSEE-Night night load), 50 W, 100 W, and 500 W (order of one FarView 400-dipole subarray).

| Night load (planning estimate) | Night energy, 354 h (calculated) | Li-ion 160 Wh/kg, nameplate (calculated) | Li-ion 160 Wh/kg, usable basis (calculated) | LuSEE-Night pack 143.2 Wh/kg, nameplate (calculated) | RFC 320 Wh/kg, nameplate (calculated) | URFC 814 Wh/kg, nameplate (calculated) | MMRTG units / mass, BOL; EOL (calculated) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 20 W | 7,080 Wh | 44.3 kg | 66.5 kg | 49.4 kg | 22.1 kg | 8.7 kg | 1 / 45 kg; 1 / 45 kg |
| 50 W | 17,700 Wh | 110.6 kg | 166.4 kg | 123.6 kg | 55.3 kg | 21.7 kg | 1 / 45 kg; 1 / 45 kg |
| 100 W | 35,400 Wh | 221.3 kg | 332.7 kg | 247.2 kg | 110.6 kg | 43.5 kg | 1 / 45 kg; 2 / 90 kg |
| 500 W | 177,000 Wh | 1,106.3 kg | 1,663.5 kg | 1,236.0 kg | 553.1 kg | 217.4 kg | 5 / 225 kg; 7 / 315 kg |

Fission surface power is not tabulated by load: the smallest published concept located is 20 kWe (LR-1), and the 40 kWe concept carries 7,446 kg basic mass (published).

## 5. Findings

1. Battery storage mass scales linearly with night load and night duration. On the usable-fraction basis, lithium-ion storage is about 3.3 kg per watt of continuous night load over 354 h (calculated: 354 / (160 × 0.70 × 0.95)).
2. Regenerative fuel cells offer roughly half the storage mass of lithium-ion at the published minimum RFC specific energy, and less at the URFC analysis value, but no flight RFC system exists (published).
3. Radioisotope power has the lowest generator mass at loads above roughly 100 W on this basis (calculated from the table), but availability is limited by Pu-238 production, allocation to NASA missions, and launch authorization.
4. Fission surface power is sized for tens of kilowatts and is not launch-ready before 2030 (published target), later than the assumed 2028+ cargo window for a pathfinder (planning estimate).
5. All options require power conditioning whose emissions must be controlled in the science band. Published lunar radio designs address this with fixed switching frequencies, linear regulation at the antenna node, synchronized converters, and disabling chargers and transmitters during observation (LuSEE-Night, FARSIDE).

## 6. Recommendation

- **Pathfinder baseline (proposed):** solar photovoltaic generation with lithium-ion battery storage for the wired core, sized on the usable-fraction basis with measured heater loads included. It is the only option with a flight design for lunar-night far-side radio astronomy (LuSEE-Night). Wireless halo elements, if individually powered, would each carry local storage; halo power architecture is not assessed here.
- **Retain as alternatives:** regenerative fuel cells, if measured pathfinder night energy makes battery mass a delivery constraint and RFC flight maturity advances; RHUs for thermal survival, subject to Pu-238 availability, to reduce night electrical heater load.
- **Not recommended for the pathfinder:** fission surface power, on scale, schedule, and deployment grounds.
- **2027 ground test (proposed measurements):**
  1. Night-equivalent electrical load of a representative dipole receiver chain, including power conditioning, data handling, and heaters, versus temperature over a simulated lunar-night thermal profile (measured, W).
  2. Battery usable capacity, charge and discharge efficiency, and self-heating requirement at the planned battery temperature limits (measured).
  3. Conducted and radiated emissions of candidate chargers, converters, and battery-management electronics across the science band, with fixed-frequency versus free-running switching compared (measured).
  4. Energy and emissions during recharge, and recharge duration relative to the lunar day (measured).
  5. If RFC hardware is accessible, round-trip efficiency and parasitic loads at representative power (measured). No transmitting or powered RF hardware is to be operated without explicit authorization.

## 7. Open items

- Pathfinder night power budget, including heater loads: not defined.
- Per-node power for FARSIDE and measured radio emissions of MMRTG and RFC systems in the science band: not found.
- Halo-element power architecture (local storage versus other supply): not assessed.
