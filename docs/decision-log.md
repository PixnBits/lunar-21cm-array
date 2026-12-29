# Decision Log

Sequential record of accepted program and architecture decisions. Quantitative statements are labeled measured, calculated, or planning estimate.

## DEC-001: Modular, Pathfinder-First Architecture and Phase-1 Ground Program
- **Date:** 2026-12-28
- **Status:** Accepted
- **Context:** Observing the redshifted 21 cm (measured rest-frame HI transition) signal from the Cosmic Dark Ages—to constrain early-universe physics relevant to the Hubble tension—requires retiring three primary engineering risks before megarray commitment: instrument systematics and calibration fidelity, far-side RF self-interference, and thermal/electrical survival across the 14-Earth-day lunar night (measured; synodic half-period ~14.77 Earth days).
- **Decision:** Adopt a modular, Earth-built, pathfinder-first architecture targeting a FarView-style megarray via staged deployment rather than an initial ~500,000-probe dispersal (planning estimate, reference concept) or full ISRU manufacturing in Phase 1.
  - **Array topology:** Hybrid wired or tightly controlled core paired with a wireless halo. Once the minimum baseline is met, total collecting area takes priority over denser packing.
  - **Pathfinder scale:** Deploy a pathfinder cluster of tens of elements (planning estimate) first to characterize systematics and calibration prior to scaling.
  - **Logistics and comms assumptions:** Starship cargo delivery available 2028+ (planning estimate); orbital relay provides data return.
  - **Phase-1 ground program (2027, planning estimate):** Produce (1) a far-side site Figure-of-Merit (FoM) ranking from public LRO/LOLA data, (2) validated dipole-on-regolith RF and self-interference models, (3) beam-former prototype, calibration tools, and data pipeline stubs, (4) wired-core versus wireless comms protocol selection, (5) hardware trades for antennas, lunar-night power storage, and placement mechanisms, and (6) an Earth-analog or simulation-testable pathfinder design backed by a funding-ready decision log.
  - **Default site-FoM weights (planning estimates, science-first; sum = 1.00, calculated):** `rf_quiet_proxy` 0.40, `mean_slope_deg` 0.25, `roughness_m` 0.15, `starship_access_score` 0.20.
- **Consequences:** Concentrates Phase-1 capital and engineering effort on geometry control, verifiable ground milestones, and auditable trade studies suitable for external funding review, while deferring ISRU and ultra-high-count dispersal to post-pathfinder phases.
