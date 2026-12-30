"""Halo data-rate, night-power, line-of-sight, timing, and fiber sizing.

The P32 baseline is the DEC-005 layout in sim.pathfinder_ref. P16 and P64
stay computable from the same CONFIGURATIONS. Voltage rates, correlator
constants, per-element envelopes, and usable-basis lithium-ion mass are
imported. They are not redefined here.

Planning estimates in this module: the 10 MHz subband, the 0.10 L3 duty
cycle, the snapshot capture duties 1.0, 0.10, and 0.01, the core-beam counts,
and the parametric additive powers 0, 1, and 5 W. The additive is not a
specification and is not tied to a reduction level. Link-terminal power and
mass are not sourced. Storage hardware capacity is not assessed.
"""

from __future__ import annotations

import argparse
import csv
import io
import math
import sys
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Sequence

from sim.night_power_sizing import (
    LI_ION_SOA_WH_PER_KG,
    LUSEE_DISCHARGE_EFFICIENCY,
    LUSEE_USABLE_FRACTION,
    NIGHT_HOURS_EQUATORIAL,
    storage_mass_kg,
)
from sim.pathfinder_ref import (
    BITS_PER_VIS,
    CONFIGURATIONS,
    DUMP_S,
    FARSIDE_RELAY_MBIT_S,
    N_POL_PRODUCTS,
    NCHAN,
    RF_BAND_HZ,
    W_HIGH,
    W_LOW,
    Configuration,
    format_fixed,
    format_watts,
    li_ion_mass_kg,
    voltage_element_mbit_s,
)

# Planning estimates. Not specifications.
SUBBAND_HZ = 10.0e6
DUTY_CYCLE = 0.10
# Snapshot capture duties for central correlation. Separate from L3.
CAPTURE_DUTIES: tuple[float, ...] = (1.0, 0.10, 0.01)
PARAMETRIC_ADDITIVES_W: tuple[float, ...] = (0.0, 1.0, 5.0)
L1_BITS = 2
# Decimal gigabyte. Not 2^30.
BYTES_PER_GB = 1_000_000_000
_REVERSE_LEVELS: tuple[str, ...] = ("L0", "L1", "L2")

# Published lunar radius, NASA GSFC SpaceMath.
LUNAR_RADIUS_KM = 1738.0
LUNAR_RADIUS_M = LUNAR_RADIUS_KM * 1000.0
LOS_HEIGHTS_M: tuple[float, ...] = (0.1, 0.3, 0.5, 1.0)

# Planning value for the first-order phase model. DEX states that most
# available clocks have Allan variances better than 10^-11 (published).
ALLAN_DEVIATION = 1e-11
NU_TIMING_HZ = 50.0e6
# 1 s and 60 s match the Boven coherence intervals. 1760 s is the DEX
# recalibration interval (published).
DRIFT_TAUS_S: tuple[float, ...] = (1.0, 60.0, 1760.0)
# Published goal adopted by Boven 2026 for 1 s and 60 s integrations.
COHERENCE_RETAINED = 0.98

# Published planning estimate, Chen et al. 2024: fiber optic and power
# cables integrated, about 4 kg/km.
FIBER_KG_PER_KM = 4.0

CSV_NAME = "halo_link_v1.csv"
MD_NAME = "halo_link_v1.md"

BASIS_SUM = "sum of element rates"
BASIS_UNIQUE = "unique baselines"
DELIVERY_BROADCAST = "one broadcast from the core, received by each halo element"
DELIVERY_PER_HALO_BEAM = (
    "one distinct beam per halo element; each halo element receives one beam"
)
BEAM_SHARED = "one shared reference"
BEAM_PER_HALO = "one beam per halo element"
PRODUCT_L0 = "L0 raw 4-bit"
PRODUCT_CHANNELIZED = "channelized 4-bit"

_LEVEL_SPECS: tuple[tuple[str, str], ...] = (
    ("L0", "raw 4-bit Nyquist voltages"),
    ("L1", "requantized 2-bit voltages"),
    ("L2", "4-bit voltages over a 10 MHz subband"),
    ("L3", "duty cycle 0.10, time average"),
    ("L4", "local correlation against the core"),
    ("L4h", "core plus other halo; aggregate counts each baseline once"),
    ("L5", "local correlation against one shared reference"),
)


def _require_finite(name: str, value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite real number")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{name} must be a finite real number")
    return number


def _require_positive(name: str, value: object) -> float:
    number = _require_finite(name, value)
    if number <= 0.0:
        raise ValueError(f"{name} must be positive")
    return number


def _require_non_negative(name: str, value: object) -> float:
    number = _require_finite(name, value)
    if number < 0.0:
        raise ValueError(f"{name} must be greater than or equal to zero")
    return number


def _require_positive_int(name: str, value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be a positive integer")
    if value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value


def _require_fraction(name: str, value: object) -> float:
    """Duty cycle or retained coherence on (0, 1]."""
    number = _require_finite(name, value)
    if number <= 0.0 or number > 1.0:
        raise ValueError(f"{name} must be in the interval (0, 1]")
    return number


def _require_configuration(config: object) -> Configuration:
    if not isinstance(config, Configuration):
        raise ValueError("config must be a pathfinder Configuration")
    return config


@dataclass(frozen=True)
class CorrelationCounts:
    n_core: int
    n_halo: int
    per_element_core: int
    per_element_with_halo: int
    unique_halo_core: int
    unique_halo_halo: int
    unique_total: int
    per_element_reference: int


@dataclass(frozen=True)
class RateRow:
    config: str
    level: str
    description: str
    correlations_per_element: int | None
    per_element_mbit_s: float
    peak_per_element_mbit_s: float
    unique_correlations: int | None
    aggregate_mbit_s: float
    aggregate_basis: str


@dataclass(frozen=True)
class PowerRow:
    config: str
    n_halo: int
    additive_w: float
    element_low_w: float
    halo_low_w: float
    mass_low_kg: float
    element_high_w: float
    halo_high_w: float
    mass_high_kg: float


@dataclass(frozen=True)
class CoreRow:
    config: str
    n_core: int
    power_low_w: float
    mass_low_kg: float
    power_high_w: float
    mass_high_kg: float


@dataclass(frozen=True)
class HeightRow:
    distance_m: float
    height_m: float
    layout_paths: str


@dataclass(frozen=True)
class RangeRow:
    height_m: float
    distance_m: float


@dataclass(frozen=True)
class DriftRow:
    tau_s: float
    phase_rad: float
    phase_deg: float
    time_offset_ns: float


@dataclass(frozen=True)
class CoherenceRow:
    period_ns: float
    sigma_phi_rad: float
    sigma_phi_deg: float
    sigma_t_ns: float
    tau_limit_s: float


@dataclass(frozen=True)
class FiberRow:
    config: str
    n_halo: int
    radius_m: float
    length_km: float
    mass_kg: float


@dataclass(frozen=True)
class ReverseRow:
    config: str
    level: str
    description: str
    n_core: int
    n_halo: int
    stream_mbit_s: float
    broadcast_mbit_s: float
    delivery: str


@dataclass(frozen=True)
class BeamRow:
    config: str
    n_core: int
    n_halo: int
    beam_count: int
    label: str
    per_beam_mbit_s: float
    core_transmit_mbit_s: float
    receive_per_halo_mbit_s: float
    correlations_per_halo: int
    product_per_element_mbit_s: float
    product_aggregate_mbit_s: float
    delivery: str


@dataclass(frozen=True)
class SnapshotRow:
    config: str
    n_halo: int
    product: str
    duty: float
    stored_mbit_s: float
    average_return_mbit_s: float
    average_return_aggregate_mbit_s: float
    volume_gb: float
    noise_factor: float


@dataclass(frozen=True)
class Study:
    rates: tuple[RateRow, ...]
    power: tuple[PowerRow, ...]
    core: CoreRow
    heights: tuple[HeightRow, ...]
    ranges: tuple[RangeRow, ...]
    drifts: tuple[DriftRow, ...]
    coherence: CoherenceRow
    fiber: tuple[FiberRow, ...]
    reverse: tuple[ReverseRow, ...]
    beams: tuple[BeamRow, ...]
    snapshots: tuple[SnapshotRow, ...]
    additives_w: tuple[float, ...]


def correlation_counts(n_core: int, n_halo: int) -> CorrelationCounts:
    """Per-element and unique halo baseline counts.

    Halo-core baselines are n_halo * n_core. Halo-halo baselines are
    n_halo * (n_halo - 1) / 2. A per-element count that includes the other
    halo elements is n_core + n_halo - 1. Summing that per-element count
    over the halo double-counts halo-halo baselines.
    """
    core = _require_positive_int("n_core", n_core)
    halo = _require_positive_int("n_halo", n_halo)
    halo_core = halo * core
    halo_halo = halo * (halo - 1) // 2
    return CorrelationCounts(
        n_core=core,
        n_halo=halo,
        per_element_core=core,
        per_element_with_halo=core + halo - 1,
        unique_halo_core=halo_core,
        unique_halo_halo=halo_halo,
        unique_total=halo_core + halo_halo,
        per_element_reference=1,
    )


def correlation_mbit_s(n_correlations: int) -> float:
    """n * NCHAN * 64 bit * 4 products / 60 s, in Mbit/s (calculated)."""
    count = n_correlations if isinstance(n_correlations, int) and not isinstance(n_correlations, bool) else None
    if count is None or count < 0:
        raise ValueError("n_correlations must be an integer >= 0")
    bits_per_s = count * NCHAN * BITS_PER_VIS * N_POL_PRODUCTS / DUMP_S
    return bits_per_s / 1e6


def subband_mbit_s(bandwidth_hz: float = SUBBAND_HZ) -> float:
    """4-bit Nyquist voltages over bandwidth_hz, in Mbit/s (calculated)."""
    bandwidth = _require_positive("bandwidth_hz", bandwidth_hz)
    if bandwidth > RF_BAND_HZ:
        raise ValueError("bandwidth_hz must be at most the science bandwidth")
    return voltage_element_mbit_s(bandwidth_hz=bandwidth)


def duty_averaged_mbit_s(duty_cycle: float = DUTY_CYCLE) -> float:
    """Time-averaged L0 rate. The peak rate is unchanged (calculated)."""
    duty = _require_fraction("duty_cycle", duty_cycle)
    return voltage_element_mbit_s() * duty


def relay_ratio(rate_mbit_s: float) -> float:
    """Rate divided by the FARSIDE Earth-return reference, not the halo link."""
    rate = _require_non_negative("rate_mbit_s", rate_mbit_s)
    reference = _require_positive("relay_mbit_s", FARSIDE_RELAY_MBIT_S)
    return rate / reference


def raw_voltage_mbit_s() -> float:
    """L0: Nyquist, 4 bit, 2 pol, science bandwidth, in Mbit/s (calculated)."""
    return voltage_element_mbit_s()


def requantized_mbit_s(n_bits: int = L1_BITS) -> float:
    """L1 default is 2 bits, half of L0 when the bit depth is halved."""
    return voltage_element_mbit_s(n_bits=n_bits)


def channelized_4bit_mbit_s() -> float:
    """Critically sampled 4-bit channelization of the L0 voltage stream.

    A real Nyquist stream and a critically sampled complex channelization of
    the same bandwidth, bit depth, and polarization count carry the same bit
    rate. The result equals voltage_element_mbit_s(). It is not the 10 MHz
    subband.
    """
    return voltage_element_mbit_s()


def element_stream_mbit_s(level: str) -> float:
    """One-element voltage rate at L0, L1, or L2 (calculated)."""
    if level == "L0":
        return raw_voltage_mbit_s()
    if level == "L1":
        return requantized_mbit_s()
    if level == "L2":
        return subband_mbit_s()
    raise ValueError("level must be L0, L1, or L2")


def reverse_broadcast_mbit_s(n_core: int, stream_mbit_s: float) -> float:
    """Aggregate core voltage rate for one broadcast to the halo (calculated).

    Every halo element receives this transmission. The rate is not multiplied
    by n_halo.
    """
    core = _require_positive_int("n_core", n_core)
    stream = _require_non_negative("stream_mbit_s", stream_mbit_s)
    return core * stream


def noise_factor(duty: float) -> float:
    """1/sqrt(duty). Less integration time raises the noise by this factor."""
    duty_value = _require_fraction("duty", duty)
    return float(Decimal(1) / Decimal(str(duty_value)).sqrt())


def average_return_mbit_s(stored_mbit_s: float, duty: float) -> float:
    """Stored voltage rate times the capture duty (calculated)."""
    stored = _require_non_negative("stored_mbit_s", stored_mbit_s)
    duty_value = _require_fraction("duty", duty)
    return stored * duty_value


def snapshot_volume_gb(
    rate_mbit_s: float,
    duty: float,
    hours: float = NIGHT_HOURS_EQUATORIAL,
) -> float:
    """Stored gigabytes per element for one night, at 1e9 bytes per GB.

    The on-element capacity required is this volume unless the data are
    returned during the night. Storage hardware capacity is not assessed.
    """
    rate = _require_non_negative("rate_mbit_s", rate_mbit_s)
    duty_value = _require_fraction("duty", duty)
    duration_h = _require_positive("hours", hours)
    bits = (
        Decimal(str(rate))
        * Decimal(1_000_000)
        * Decimal(str(duration_h))
        * Decimal(3600)
        * Decimal(str(duty_value))
    )
    gigabytes = bits / Decimal(8) / Decimal(BYTES_PER_GB)
    return float(gigabytes)


def rate_rows(
    config: Configuration,
    *,
    subband_hz: float = SUBBAND_HZ,
    duty_cycle: float = DUTY_CYCLE,
) -> tuple[RateRow, ...]:
    """Per-element and aggregate rates for one pathfinder layout."""
    layout = _require_configuration(config)
    n_core = layout.nx * layout.ny
    counts = correlation_counts(n_core, layout.n_halo)
    l0 = raw_voltage_mbit_s()
    l1 = requantized_mbit_s()
    l2 = subband_mbit_s(subband_hz)
    l3 = duty_averaged_mbit_s(duty_cycle)
    l4 = correlation_mbit_s(counts.per_element_core)
    l4_aggregate = correlation_mbit_s(counts.unique_halo_core)
    l4h = correlation_mbit_s(counts.per_element_with_halo)
    l4h_aggregate = correlation_mbit_s(counts.unique_total)
    l5 = correlation_mbit_s(counts.per_element_reference)
    l5_aggregate = correlation_mbit_s(counts.n_halo)
    values = {
        "L0": (None, l0, l0, None, l0 * counts.n_halo, BASIS_SUM),
        "L1": (None, l1, l1, None, l1 * counts.n_halo, BASIS_SUM),
        "L2": (None, l2, l2, None, l2 * counts.n_halo, BASIS_SUM),
        "L3": (None, l3, l0, None, l3 * counts.n_halo, BASIS_SUM),
        "L4": (
            counts.per_element_core,
            l4,
            l4,
            counts.unique_halo_core,
            l4_aggregate,
            BASIS_SUM,
        ),
        "L4h": (
            counts.per_element_with_halo,
            l4h,
            l4h,
            counts.unique_total,
            l4h_aggregate,
            BASIS_UNIQUE,
        ),
        "L5": (
            counts.per_element_reference,
            l5,
            l5,
            counts.n_halo,
            l5_aggregate,
            BASIS_SUM,
        ),
    }
    rows: list[RateRow] = []
    for level, description in _LEVEL_SPECS:
        per_corr, per_rate, peak, unique, aggregate, basis = values[level]
        rows.append(
            RateRow(
                config=layout.name,
                level=level,
                description=description,
                correlations_per_element=per_corr,
                per_element_mbit_s=per_rate,
                peak_per_element_mbit_s=peak,
                unique_correlations=unique,
                aggregate_mbit_s=aggregate,
                aggregate_basis=basis,
            )
        )
    return tuple(rows)


def halo_element_power_w(envelope_w: float, additive_w: float) -> float:
    """Envelope plus unsourced processing and link-terminal power (calculated)."""
    return _require_non_negative("envelope_w", envelope_w) + _require_non_negative(
        "additive_w", additive_w
    )


def halo_array_power_w(n_halo: int, envelope_w: float, additive_w: float) -> float:
    """n_halo times the per-element halo power (calculated)."""
    count = _require_positive_int("n_halo", n_halo)
    return count * halo_element_power_w(envelope_w, additive_w)


def battery_mass_kg(power_w: float) -> float:
    """Usable-basis Li-ion mass via pathfinder_ref.li_ion_mass_kg.

    The same call is checked against storage_mass_kg with the night-power
    constants. A disagreement raises RuntimeError.
    """
    via_pathfinder = li_ion_mass_kg(power_w)
    via_sizing = storage_mass_kg(
        power_w,
        NIGHT_HOURS_EQUATORIAL,
        LI_ION_SOA_WH_PER_KG,
        usable_fraction=LUSEE_USABLE_FRACTION,
        discharge_efficiency=LUSEE_DISCHARGE_EFFICIENCY,
    )
    if via_pathfinder != via_sizing:
        raise RuntimeError("li_ion_mass_kg disagrees with storage_mass_kg")
    return via_pathfinder


def additive_values(selected_w: float = 0.0) -> tuple[float, ...]:
    """Parametric additives, plus selected_w when it is not already included."""
    selected = _require_non_negative("additive_w", selected_w)
    values = set(PARAMETRIC_ADDITIVES_W)
    values.add(selected)
    return tuple(sorted(values))


def power_rows(
    configs: Sequence[Configuration] = CONFIGURATIONS,
    additives_w: Sequence[float] = PARAMETRIC_ADDITIVES_W,
) -> tuple[PowerRow, ...]:
    if len(configs) == 0:
        raise ValueError("configs must include at least one layout")
    if len(additives_w) == 0:
        raise ValueError("additives_w must include at least one value")
    rows: list[PowerRow] = []
    for config in configs:
        layout = _require_configuration(config)
        n_halo = layout.n_halo
        for additive in additives_w:
            added = _require_non_negative("additive_w", additive)
            low = halo_element_power_w(W_LOW, added)
            high = halo_element_power_w(W_HIGH, added)
            low_array = n_halo * low
            high_array = n_halo * high
            rows.append(
                PowerRow(
                    config=layout.name,
                    n_halo=n_halo,
                    additive_w=added,
                    element_low_w=low,
                    halo_low_w=low_array,
                    mass_low_kg=battery_mass_kg(low_array),
                    element_high_w=high,
                    halo_high_w=high_array,
                    mass_high_kg=battery_mass_kg(high_array),
                )
            )
    return tuple(rows)


def p32_core_row() -> CoreRow:
    """Wired-core mass reused from li_ion_mass_kg. No halo additive."""
    matches = [item for item in CONFIGURATIONS if item.name == "P32"]
    if len(matches) != 1:
        raise ValueError("CONFIGURATIONS must contain exactly one P32 layout")
    config = matches[0]
    n_core = config.nx * config.ny
    low = n_core * W_LOW
    high = n_core * W_HIGH
    return CoreRow(
        config=config.name,
        n_core=n_core,
        power_low_w=low,
        mass_low_kg=battery_mass_kg(low),
        power_high_w=high,
        mass_high_kg=battery_mass_kg(high),
    )


def horizon_distance_m(height_m: float, lunar_radius_m: float = LUNAR_RADIUS_M) -> float:
    """Straight-line range to the horizon, sqrt(2*R*h + h^2), in metres."""
    height = _require_non_negative("height_m", height_m)
    radius = _require_positive("lunar_radius_m", lunar_radius_m)
    return math.sqrt(2.0 * radius * height + height * height)


def two_terminal_los_m(height_m: float, lunar_radius_m: float = LUNAR_RADIUS_M) -> float:
    """Straight-line distance between equal heights, twice the horizon range."""
    return 2.0 * horizon_distance_m(height_m, lunar_radius_m)


def equal_terminal_height_m(distance_m: float, lunar_radius_m: float = LUNAR_RADIUS_M) -> float:
    """Equal height that places a straight-line path of distance_m at the horizon."""
    distance = _require_positive("distance_m", distance_m)
    radius = _require_positive("lunar_radius_m", lunar_radius_m)
    half = distance / 2.0
    return -radius + math.sqrt(radius * radius + half * half)


def layout_paths(distance_m: float, configs: Sequence[Configuration] = CONFIGURATIONS) -> str:
    """Name the ring radii and diameters that equal distance_m."""
    distance = _require_positive("distance_m", distance_m)
    radii: list[str] = []
    diameters: list[str] = []
    for config in configs:
        layout = _require_configuration(config)
        if layout.halo_radius_m == distance:
            radii.append(f"{layout.name} radius")
        if 2.0 * layout.halo_radius_m == distance:
            diameters.append(f"{layout.name} diameter")
    labels = radii + diameters
    if not labels:
        raise ValueError(f"no layout path has length {distance_m}")
    return "; ".join(labels)


def los_distance_rows(
    configs: Sequence[Configuration] = CONFIGURATIONS,
) -> tuple[HeightRow, ...]:
    distances = sorted(
        {layout.halo_radius_m for layout in configs}
        | {2.0 * layout.halo_radius_m for layout in configs}
    )
    if not distances:
        raise ValueError("configs must include at least one layout")
    return tuple(
        HeightRow(
            distance_m=distance,
            height_m=equal_terminal_height_m(distance),
            layout_paths=layout_paths(distance, configs),
        )
        for distance in distances
    )


def los_height_rows(heights_m: Sequence[float] = LOS_HEIGHTS_M) -> tuple[RangeRow, ...]:
    if len(heights_m) == 0:
        raise ValueError("heights_m must include at least one height")
    return tuple(
        RangeRow(height_m=height, distance_m=two_terminal_los_m(height)) for height in heights_m
    )


def phase_drift_rad(
    tau_s: float,
    nu_hz: float = NU_TIMING_HZ,
    sigma_y: float = ALLAN_DEVIATION,
) -> float:
    """First-order phase 2*pi*nu*tau*sigma_y, in radians (calculated)."""
    tau = _require_positive("tau_s", tau_s)
    nu = _require_positive("nu_hz", nu_hz)
    sigma = _require_non_negative("sigma_y", sigma_y)
    return 2.0 * math.pi * nu * tau * sigma


def phase_drift_deg(
    tau_s: float,
    nu_hz: float = NU_TIMING_HZ,
    sigma_y: float = ALLAN_DEVIATION,
) -> float:
    return math.degrees(phase_drift_rad(tau_s, nu_hz, sigma_y))


def phase_time_offset_ns(tau_s: float, sigma_y: float = ALLAN_DEVIATION) -> float:
    """tau * sigma_y, in nanoseconds. Same first-order model as the phase."""
    tau = _require_positive("tau_s", tau_s)
    sigma = _require_non_negative("sigma_y", sigma_y)
    return tau * sigma * 1e9


def rf_period_ns(nu_hz: float = NU_TIMING_HZ) -> float:
    """1/nu, in nanoseconds (calculated)."""
    return 1.0 / _require_positive("nu_hz", nu_hz) * 1e9


def coherence_sigma_phi_rad(coherence_retained: float = COHERENCE_RETAINED) -> float:
    """sqrt(-2 ln retained) for a Gaussian coherence of `retained`."""
    retained = _require_fraction("coherence_retained", coherence_retained)
    if retained == 1.0:
        return 0.0
    return math.sqrt(-2.0 * math.log(retained))


def coherence_sigma_phi_deg(coherence_retained: float = COHERENCE_RETAINED) -> float:
    return math.degrees(coherence_sigma_phi_rad(coherence_retained))


def coherence_time_ns(
    nu_hz: float = NU_TIMING_HZ,
    coherence_retained: float = COHERENCE_RETAINED,
) -> float:
    """sigma_phi / (2*pi*nu), in nanoseconds (calculated)."""
    nu = _require_positive("nu_hz", nu_hz)
    return coherence_sigma_phi_rad(coherence_retained) / (2.0 * math.pi * nu) * 1e9


def coherence_tau_limit_s(
    nu_hz: float = NU_TIMING_HZ,
    sigma_y: float = ALLAN_DEVIATION,
    coherence_retained: float = COHERENCE_RETAINED,
) -> float:
    """Tau at which the first-order phase equals sigma_phi (calculated)."""
    nu = _require_positive("nu_hz", nu_hz)
    sigma = _require_positive("sigma_y", sigma_y)
    sigma_phi = coherence_sigma_phi_rad(coherence_retained)
    return sigma_phi / (2.0 * math.pi * nu * sigma)


def drift_rows(taus_s: Sequence[float] = DRIFT_TAUS_S) -> tuple[DriftRow, ...]:
    if len(taus_s) == 0:
        raise ValueError("taus_s must include at least one averaging time")
    return tuple(
        DriftRow(
            tau_s=tau,
            phase_rad=phase_drift_rad(tau),
            phase_deg=phase_drift_deg(tau),
            time_offset_ns=phase_time_offset_ns(tau),
        )
        for tau in taus_s
    )


def coherence_row() -> CoherenceRow:
    return CoherenceRow(
        period_ns=rf_period_ns(),
        sigma_phi_rad=coherence_sigma_phi_rad(),
        sigma_phi_deg=coherence_sigma_phi_deg(),
        sigma_t_ns=coherence_time_ns(),
        tau_limit_s=coherence_tau_limit_s(),
    )


def radial_length_km(n_halo: int, radius_m: float) -> float:
    """n_halo * radius, in km. Minimum if each element is reached radially."""
    count = _require_positive_int("n_halo", n_halo)
    radius = _require_positive("radius_m", radius_m)
    return count * radius / 1000.0


def fiber_mass_kg(
    n_halo: int,
    radius_m: float,
    kg_per_km: float = FIBER_KG_PER_KM,
) -> float:
    """Radial tether mass. Deployment hardware is excluded (calculated)."""
    specific = _require_positive("kg_per_km", kg_per_km)
    return radial_length_km(n_halo, radius_m) * specific


def fiber_rows(configs: Sequence[Configuration] = CONFIGURATIONS) -> tuple[FiberRow, ...]:
    if len(configs) == 0:
        raise ValueError("configs must include at least one layout")
    rows: list[FiberRow] = []
    for config in configs:
        layout = _require_configuration(config)
        length = radial_length_km(layout.n_halo, layout.halo_radius_m)
        rows.append(
            FiberRow(
                config=layout.name,
                n_halo=layout.n_halo,
                radius_m=layout.halo_radius_m,
                length_km=length,
                mass_kg=fiber_mass_kg(layout.n_halo, layout.halo_radius_m),
            )
        )
    return tuple(rows)


def _layout_counts(config: Configuration) -> tuple[Configuration, int]:
    layout = _require_configuration(config)
    return layout, layout.nx * layout.ny


def reverse_rows(config: Configuration) -> tuple[ReverseRow, ...]:
    """Core-to-halo voltage broadcast at L0, L1, and L2.

    One transmission from the core carries every core stream. Each halo
    element receives that transmission. This is not a private copy per halo
    element.
    """
    layout, n_core = _layout_counts(config)
    descriptions = dict(_LEVEL_SPECS)
    rows: list[ReverseRow] = []
    for level in _REVERSE_LEVELS:
        stream = element_stream_mbit_s(level)
        rows.append(
            ReverseRow(
                config=layout.name,
                level=level,
                description=descriptions[level],
                n_core=n_core,
                n_halo=layout.n_halo,
                stream_mbit_s=stream,
                broadcast_mbit_s=reverse_broadcast_mbit_s(n_core, stream),
                delivery=DELIVERY_BROADCAST,
            )
        )
    return tuple(rows)


def beam_rows(config: Configuration) -> tuple[BeamRow, ...]:
    """One shared reference, or one beam per halo element.

    The beam count is a planning choice. Each beam has the raw voltage rate
    of one element stream. The products are one correlation per halo element,
    the L5 rate, not the n_core halo-core baselines.
    """
    layout, n_core = _layout_counts(config)
    per_beam = raw_voltage_mbit_s()
    per_product = correlation_mbit_s(1)
    aggregate_product = correlation_mbit_s(layout.n_halo)
    choices = (
        (1, BEAM_SHARED, DELIVERY_BROADCAST),
        (layout.n_halo, BEAM_PER_HALO, DELIVERY_PER_HALO_BEAM),
    )
    rows: list[BeamRow] = []
    for count, label, delivery in choices:
        beams = _require_positive_int("beam_count", count)
        rows.append(
            BeamRow(
                config=layout.name,
                n_core=n_core,
                n_halo=layout.n_halo,
                beam_count=beams,
                label=label,
                per_beam_mbit_s=per_beam,
                core_transmit_mbit_s=beams * per_beam,
                receive_per_halo_mbit_s=per_beam,
                correlations_per_halo=1,
                product_per_element_mbit_s=per_product,
                product_aggregate_mbit_s=aggregate_product,
                delivery=delivery,
            )
        )
    return tuple(rows)


def snapshot_rows(config: Configuration) -> tuple[SnapshotRow, ...]:
    """Duty-cycled raw and channelized voltages returned for central correlation.

    The average return rate is the stored rate times the capture duty. The
    volume is per halo element for one equatorial night. Channelized 4-bit
    data are critically sampled and therefore match L0. They are not the
    10 MHz subband.
    """
    layout, _n_core = _layout_counts(config)
    products = (
        (PRODUCT_L0, raw_voltage_mbit_s()),
        (PRODUCT_CHANNELIZED, channelized_4bit_mbit_s()),
    )
    rows: list[SnapshotRow] = []
    for product, stored in products:
        for duty in CAPTURE_DUTIES:
            average = average_return_mbit_s(stored, duty)
            rows.append(
                SnapshotRow(
                    config=layout.name,
                    n_halo=layout.n_halo,
                    product=product,
                    duty=duty,
                    stored_mbit_s=stored,
                    average_return_mbit_s=average,
                    average_return_aggregate_mbit_s=average * layout.n_halo,
                    volume_gb=snapshot_volume_gb(stored, duty),
                    noise_factor=noise_factor(duty),
                )
            )
    return tuple(rows)


def evaluate_study(additive_w: float = 0.0) -> Study:
    """Full v1 calculation. Default additive is 0 W and is not a specification."""
    additives = additive_values(additive_w)
    rates: list[RateRow] = []
    reverse: list[ReverseRow] = []
    beams: list[BeamRow] = []
    snapshots: list[SnapshotRow] = []
    for config in CONFIGURATIONS:
        rates.extend(rate_rows(config))
        reverse.extend(reverse_rows(config))
        beams.extend(beam_rows(config))
        snapshots.extend(snapshot_rows(config))
    return Study(
        rates=tuple(rates),
        power=power_rows(CONFIGURATIONS, additives),
        core=p32_core_row(),
        heights=los_distance_rows(),
        ranges=los_height_rows(),
        drifts=drift_rows(),
        coherence=coherence_row(),
        fiber=fiber_rows(),
        reverse=tuple(reverse),
        beams=tuple(beams),
        snapshots=tuple(snapshots),
        additives_w=additives,
    )


def _md_row(cells: Sequence[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def _table(headers: Sequence[str], body: Sequence[Sequence[str]]) -> str:
    lines = [_md_row(headers), _md_row(["---"] * len(headers))]
    lines.extend(_md_row(row) for row in body)
    return "\n".join(lines)


def _count_cell(value: int | None) -> str:
    if value is None:
        return "n/a"
    return str(value)


def _series(values: Sequence[str]) -> str:
    if len(values) == 0:
        raise ValueError("series must include at least one value")
    if len(values) == 1:
        return values[0]
    if len(values) == 2:
        return f"{values[0]} and {values[1]}"
    return ", ".join(values[:-1]) + ", and " + values[-1]


def rates_block(study: Study) -> str:
    relay = format_fixed(FARSIDE_RELAY_MBIT_S, 0)
    subband = format_fixed(SUBBAND_HZ / 1e6, 0)
    full_band = format_fixed(RF_BAND_HZ / 1e6, 0)
    duty = format_fixed(DUTY_CYCLE, 2)
    dump = format_fixed(DUMP_S, 0)
    caption = (
        "Data rates (calculated). "
        f"L0 is Nyquist, 4 bit, 2 pol, {full_band} MHz, from voltage_element_mbit_s. "
        "L1 is 2-bit requantization of that voltage. "
        "The sensitivity loss from 2-bit requantization is not quantified in this study. "
        f"L2 is 4-bit voltages on a {subband} MHz subband (planning estimate) "
        f"instead of {full_band} MHz. "
        f"L3 multiplies L0 by duty cycle {duty} (planning estimate) and is a time average. "
        "The L3 peak per element remains the L0 rate. "
        "On-element buffering capacity is not assessed. "
        f"L4 is local correlation of one halo element against the core: "
        f"n_core * {NCHAN} * {BITS_PER_VIS} bit * {N_POL_PRODUCTS} products / {dump} s. "
        "L4h uses n_core + n_halo - 1 correlations at that element. "
        "The L4h aggregate is the unique halo-involved baseline count "
        "(halo-core plus halo-halo), not n_halo times the per-element rate. "
        "L5 is one correlation against a shared reference. "
        f"Relay ratios divide by the {relay} Mbit/s FARSIDE reference "
        "(planning estimate, published). "
        "That reference is Earth return, not the halo link. "
        "L3 relay ratios use the time average, not the peak."
    )
    headers = (
        "Config",
        "Level",
        "Description",
        "Per element (Mbit/s)",
        "Peak per element (Mbit/s)",
        "Aggregate (Mbit/s)",
        "Corr. per element",
        "Unique corr.",
        "Aggregate basis",
        f"Element / {relay} Mbit/s",
        f"Aggregate / {relay} Mbit/s",
    )
    body = [
        (
            row.config,
            row.level,
            row.description,
            format_fixed(row.per_element_mbit_s, 3),
            format_fixed(row.peak_per_element_mbit_s, 3),
            format_fixed(row.aggregate_mbit_s, 3),
            _count_cell(row.correlations_per_element),
            _count_cell(row.unique_correlations),
            row.aggregate_basis,
            format_fixed(relay_ratio(row.per_element_mbit_s), 4),
            format_fixed(relay_ratio(row.aggregate_mbit_s), 4),
        )
        for row in study.rates
    ]
    return caption + "\n\n" + _table(headers, body)


def power_block(study: Study) -> str:
    hours = format_fixed(NIGHT_HOURS_EQUATORIAL, 0)
    specific = format_fixed(LI_ION_SOA_WH_PER_KG, 0)
    usable = format_fixed(LUSEE_USABLE_FRACTION, 2)
    efficiency = format_fixed(LUSEE_DISCHARGE_EFFICIENCY, 2)
    additives = _series([format_watts(value) for value in study.additives_w])
    caption = (
        "Halo night power and usable-basis Li-ion mass (calculated). "
        f"The per-element envelope is {format_watts(W_LOW)} W (500/400) or "
        f"{format_watts(W_HIGH)} W (700/64), calculated from published planning estimates. "
        "Halo element power is the envelope plus an additive term for on-element "
        "processing and the link terminal. The additive is not sourced. "
        f"Tabulated additives are {additives} W "
        "(planning estimates, parametric, not specifications). "
        "The same additives are applied to every reduction level, because the sources "
        "reviewed do not tie an additive wattage to a level. "
        f"Mass uses pathfinder_ref.li_ion_mass_kg: {hours} h, {specific} Wh/kg, "
        f"usable fraction {usable}, discharge efficiency {efficiency}. "
        "Mass excludes photovoltaics, structure, thermal hardware, cabling, "
        "and deployment hardware."
    )
    headers = (
        "Config",
        "Additive (W)",
        "Elem low (W)",
        "Halo low (W)",
        "Mass low (kg)",
        "Elem high (W)",
        "Halo high (W)",
        "Mass high (kg)",
    )
    body = [
        (
            row.config,
            format_watts(row.additive_w),
            format_watts(row.element_low_w),
            format_watts(row.halo_low_w),
            format_fixed(row.mass_low_kg, 1),
            format_watts(row.element_high_w),
            format_watts(row.halo_high_w),
            format_fixed(row.mass_high_kg, 1),
        )
        for row in study.power
    ]
    return caption + "\n\n" + _table(headers, body)


def core_block(study: Study) -> str:
    caption = (
        "P32 wired-core comparison (calculated), reused from pathfinder_ref.li_ion_mass_kg "
        "at the core envelope with no halo additive. "
        "DEC-004 covers the core. This is not a halo mass."
    )
    headers = (
        "Config",
        "Core elements",
        "P core low (W)",
        "m core low (kg)",
        "P core high (W)",
        "m core high (kg)",
    )
    row = study.core
    body = [
        (
            row.config,
            str(row.n_core),
            format_watts(row.power_low_w),
            format_fixed(row.mass_low_kg, 1),
            format_watts(row.power_high_w),
            format_fixed(row.mass_high_kg, 1),
        )
    ]
    return caption + "\n\n" + _table(headers, body)


def los_block(study: Study) -> str:
    radius_km = format_fixed(LUNAR_RADIUS_KM, 0)
    caption = (
        "Straight-line line of sight on a smooth sphere (calculated). "
        f"Lunar radius {radius_km} km (published; NASA GSFC SpaceMath). "
        "Horizon distance from height h is sqrt(2*R*h + h^2). "
        "For equal terminal heights the distance is 2*sqrt(2*R*h + h^2). "
        "Listed distances are the ring radii and the diameters of P16, P32, and P64 "
        "(planning estimates), which include the 500 m and 1000 m P32 paths. "
        "Local topography, craters, and boulders are not evaluated. "
        "Terrain screening is site-dependent and remains open. "
        "No candidate site is claimed to have clear line of sight."
    )
    height_headers = (
        "Straight-line distance (m)",
        "Equal terminal height (m)",
        "Layout paths",
    )
    height_body = [
        (
            format_fixed(row.distance_m, 0),
            format_fixed(row.height_m, 6),
            row.layout_paths,
        )
        for row in study.heights
    ]
    range_headers = (
        "Terminal height (m)",
        "Two-terminal LOS distance (m)",
    )
    range_body = [
        (
            format_fixed(row.height_m, 1),
            format_fixed(row.distance_m, 3),
        )
        for row in study.ranges
    ]
    return (
        caption
        + "\n\n"
        + "Equal terminal height for a path at the horizon limit (calculated).\n\n"
        + _table(height_headers, height_body)
        + "\n\n"
        + "Two-terminal straight-line distance at equal height (calculated).\n\n"
        + _table(range_headers, range_body)
    )


def timing_block(study: Study) -> str:
    nu_mhz = format_fixed(NU_TIMING_HZ / 1e6, 0)
    retained = format_fixed(COHERENCE_RETAINED, 2)
    taus = _series([format_fixed(tau, 0) for tau in DRIFT_TAUS_S])
    caption = (
        "Timing (calculated, except the published inputs named here). "
        f"The RF period at {nu_mhz} MHz is 1/nu. "
        "Phase drift uses sigma_y = 1e-11 (planning value) in the first-order "
        "approximation 2*pi*nu*tau*sigma_y. "
        "DEX states that most available clocks have Allan variances better than "
        "10^-11 (published). "
        f"Averaging times are {taus} s. "
        "1760 s is the DEX recalibration interval (published). "
        f"Coherence uses a 2% coherence-loss goal (published goal adopted by Boven 2026 "
        f"for 1 s and 60 s integrations): sigma_phi = sqrt(-2 ln {retained}). "
        "The time offset is tau*sigma_y. "
        "The tau limit is the averaging time at which the first-order phase equals sigma_phi. "
        "No lunar clock product is selected."
    )
    drift_headers = (
        "Tau (s)",
        "Phase (rad)",
        "Phase (deg)",
        "Time offset (ns)",
    )
    drift_body = [
        (
            format_fixed(row.tau_s, 0),
            format_fixed(row.phase_rad, 6),
            format_fixed(row.phase_deg, 4),
            format_fixed(row.time_offset_ns, 4),
        )
        for row in study.drifts
    ]
    coherence = study.coherence
    coherence_headers = ("Quantity", "Value")
    coherence_body = (
        ("RF period (ns)", format_fixed(coherence.period_ns, 4)),
        ("sigma_phi (rad)", format_fixed(coherence.sigma_phi_rad, 6)),
        ("sigma_phi (deg)", format_fixed(coherence.sigma_phi_deg, 4)),
        (f"sigma_t at {nu_mhz} MHz (ns)", format_fixed(coherence.sigma_t_ns, 4)),
        ("Tau limit (s)", format_fixed(coherence.tau_limit_s, 3)),
    )
    return (
        caption
        + "\n\n"
        + "First-order phase drift (calculated).\n\n"
        + _table(drift_headers, drift_body)
        + "\n\n"
        + "Coherence jitter (calculated).\n\n"
        + _table(coherence_headers, coherence_body)
    )


def fiber_block(study: Study) -> str:
    specific = format_fixed(FIBER_KG_PER_KM, 0)
    caption = (
        "Radial tether length and mass (calculated). "
        f"LARAF states that fiber optic and power cables integrated weigh about "
        f"{specific} kg/km (published planning estimate; Chen et al. 2024). "
        "Length is n_halo times the ring radius, the minimum if each halo element "
        "is reached radially from the core. Route length depends on layout. "
        "Deployment hardware is excluded."
    )
    headers = (
        "Config",
        "Halo elements",
        "Radius (m)",
        "Radial length (km)",
        "Mass (kg)",
    )
    body = [
        (
            row.config,
            str(row.n_halo),
            format_fixed(row.radius_m, 0),
            format_fixed(row.length_km, 3),
            format_fixed(row.mass_kg, 1),
        )
        for row in study.fiber
    ]
    return caption + "\n\n" + _table(headers, body)


def reverse_block(study: Study) -> str:
    full_band = format_fixed(RF_BAND_HZ / 1e6, 0)
    subband = format_fixed(SUBBAND_HZ / 1e6, 0)
    caption = (
        "Reverse core voltages (calculated). "
        "Local correlation of one halo element against every core element requires "
        "the core voltage streams at that halo element, not only a clock. "
        "The broadcast rate is n_core times one element voltage stream. "
        f"L0 uses voltage_element_mbit_s (Nyquist, 4 bit, 2 pol, {full_band} MHz). "
        "L1 is 2-bit requantization of that stream. "
        "The sensitivity loss from 2-bit requantization is not quantified in this study. "
        f"L2 is the same stream on a {subband} MHz subband (planning estimate) "
        f"instead of {full_band} MHz. "
        "The core transmits the aggregate once. "
        "Each halo element receives that transmission. "
        f"The delivery is {DELIVERY_BROADCAST}. "
        "It is not a separate unicast copy per halo element, "
        "and the rate is not multiplied by n_halo."
    )
    headers = (
        "Config",
        "Level",
        "Core elements",
        "Halo elements",
        "Stream (Mbit/s)",
        "Broadcast (Mbit/s)",
        "Delivery",
    )
    body = [
        (
            row.config,
            row.level,
            str(row.n_core),
            str(row.n_halo),
            format_fixed(row.stream_mbit_s, 3),
            format_fixed(row.broadcast_mbit_s, 3),
            row.delivery,
        )
        for row in study.reverse
    ]
    return caption + "\n\n" + _table(headers, body)


def beam_block(study: Study) -> str:
    dump = format_fixed(DUMP_S, 0)
    caption = (
        "Core-beam reference (calculated). "
        "The beam count is a planning choice, not a sourced design. "
        "One shared reference is one beam. "
        "One beam per halo element is n_halo beams. "
        "Each beam has the raw voltage rate of one element stream, voltage_element_mbit_s. "
        "The shared reference is one broadcast from the core, received by each halo element. "
        "Distinct beams are separate streams: the core transmit rate is the beam count "
        "times one element stream, and each halo element receives one stream. "
        "Either choice yields L5-type products, one correlation per halo element "
        f"({NCHAN} * {BITS_PER_VIS} bit * {N_POL_PRODUCTS} products / {dump} s). "
        "That is not the n_core halo-core baselines."
    )
    headers = (
        "Config",
        "Beam count (planning choice)",
        "Label",
        "Per beam (Mbit/s)",
        "Core transmit (Mbit/s)",
        "Received per halo (Mbit/s)",
        "Correlations per halo element",
        "Product per element (Mbit/s)",
        "Product aggregate (Mbit/s)",
        "Delivery",
    )
    body = [
        (
            row.config,
            str(row.beam_count),
            row.label,
            format_fixed(row.per_beam_mbit_s, 3),
            format_fixed(row.core_transmit_mbit_s, 3),
            format_fixed(row.receive_per_halo_mbit_s, 3),
            str(row.correlations_per_halo),
            format_fixed(row.product_per_element_mbit_s, 3),
            format_fixed(row.product_aggregate_mbit_s, 3),
            row.delivery,
        )
        for row in study.beams
    ]
    return caption + "\n\n" + _table(headers, body)


def snapshot_block(study: Study) -> str:
    hours = format_fixed(NIGHT_HOURS_EQUATORIAL, 0)
    duties = _series([format_fixed(duty, 2) for duty in CAPTURE_DUTIES])
    caption = (
        "Snapshot return for central correlation (calculated). "
        "Each halo element stores raw or channelized voltages locally and returns them "
        "over the link during or after the night. "
        "The average return rate is the stored rate times the capture duty. "
        f"Capture duties are {duties} (planning estimates), not a selected science duty cycle. "
        "L0 is the raw 4-bit Nyquist stream. "
        "Channelized 4-bit data are a critically sampled channelization of that same stream: "
        "the same bandwidth, 4 bits, and 2 polarizations. "
        "Critical sampling preserves the bit rate, so the channelized 4-bit rate equals the L0 rate. "
        "It is not the 10 MHz subband. "
        f"Volume is the stored data per halo element for one {hours} h equatorial night, "
        "in GB of 1e9 bytes. "
        "On-element storage capacity required is that volume unless the data are returned "
        "during the night. "
        "Storage hardware capacity is not assessed. "
        "The volume does not depend on the halo count. "
        "Duty cycling reduces integration time and raises noise by 1/sqrt(duty) "
        "(calculated relation)."
    )
    headers = (
        "Config",
        "Product",
        "Duty",
        "Stored per element (Mbit/s)",
        "Average return per element (Mbit/s)",
        "Aggregate average return (Mbit/s)",
        "Volume per element (GB)",
        "Noise factor",
    )
    body = [
        (
            row.config,
            row.product,
            format_fixed(row.duty, 2),
            format_fixed(row.stored_mbit_s, 3),
            format_fixed(row.average_return_mbit_s, 3),
            format_fixed(row.average_return_aggregate_mbit_s, 3),
            format_fixed(row.volume_gb, 3),
            format_fixed(row.noise_factor, 6),
        )
        for row in study.snapshots
    ]
    return caption + "\n\n" + _table(headers, body)


def table_blocks(study: Study) -> tuple[str, ...]:
    return (
        rates_block(study),
        power_block(study),
        core_block(study),
        los_block(study),
        timing_block(study),
        fiber_block(study),
        reverse_block(study),
        beam_block(study),
        snapshot_block(study),
    )


def render_markdown(study: Study) -> str:
    rates, power, core, los, timing, fiber, reverse, beam, snapshot = table_blocks(study)
    relay = format_fixed(FARSIDE_RELAY_MBIT_S, 0)
    lines = [
        "# Halo link calculations (v1)",
        "",
        (
            "Calculated quantities use `sim.halo_link`. "
            "The baseline is P32 from DEC-005: a 24-element wired core and 8 halo elements "
            "on a 500 m ring (planning estimates). "
            "P16 and P64 are included so those alternatives stay computable. "
            f"The FARSIDE {relay} Mbit/s figure is an Earth-return reference "
            "(planning estimate, published), not the halo link. "
            "Link-terminal power and mass are not sourced. "
            "The additive powers are parametric planning estimates, not specifications. "
            "The same additives are applied to every reduction level. "
            "Reverse core-to-halo voltages are one broadcast from the core, "
            "received by each halo element. "
            "Core-beam counts are planning choices. "
            "Snapshot volumes use a decimal gigabyte of 1e9 bytes. "
            "Storage hardware capacity is not assessed."
        ),
        "",
        "## Rates",
        "",
        rates,
        "",
        "## Halo power and battery mass",
        "",
        power,
        "",
        "## P32 core comparison",
        "",
        core,
        "",
        "## Line of sight",
        "",
        los,
        "",
        "## Timing",
        "",
        timing,
        "",
        "## Fiber",
        "",
        fiber,
        "",
        "## Reverse core voltages",
        "",
        reverse,
        "",
        "## Core-beam reference",
        "",
        beam,
        "",
        "## Snapshot return",
        "",
        snapshot,
        "",
    ]
    return "\n".join(lines)


CSV_HEADERS: tuple[str, ...] = (
    "table",
    "config",
    "level",
    "description",
    "per_element_mbit_s",
    "peak_per_element_mbit_s",
    "aggregate_mbit_s",
    "correlations_per_element",
    "unique_correlations",
    "aggregate_basis",
    "relay_ratio_element",
    "relay_ratio_aggregate",
    "additive_w",
    "element_low_w",
    "halo_low_w",
    "mass_low_kg",
    "element_high_w",
    "halo_high_w",
    "mass_high_kg",
    "distance_m",
    "height_m",
    "layout_paths",
    "los_distance_m",
    "tau_s",
    "phase_rad",
    "phase_deg",
    "time_offset_ns",
    "quantity",
    "value",
    "n_halo",
    "n_core",
    "radius_m",
    "length_km",
    "fiber_mass_kg",
    "core_power_low_w",
    "core_mass_low_kg",
    "core_power_high_w",
    "core_mass_high_kg",
    "stream_mbit_s",
    "broadcast_mbit_s",
    "delivery",
    "beam_count",
    "beam_label",
    "core_transmit_mbit_s",
    "receive_per_halo_mbit_s",
    "product_per_element_mbit_s",
    "product_aggregate_mbit_s",
    "duty",
    "stored_mbit_s",
    "average_return_mbit_s",
    "average_return_aggregate_mbit_s",
    "volume_gb",
    "noise_factor",
    "product",
)


def _blank() -> dict[str, str]:
    return {key: "" for key in CSV_HEADERS}


def _csv_rows(study: Study) -> tuple[dict[str, str], ...]:
    rows: list[dict[str, str]] = []
    for row in study.rates:
        record = _blank()
        record.update(
            {
                "table": "rates",
                "config": row.config,
                "level": row.level,
                "description": row.description,
                "per_element_mbit_s": format_fixed(row.per_element_mbit_s, 3),
                "peak_per_element_mbit_s": format_fixed(row.peak_per_element_mbit_s, 3),
                "aggregate_mbit_s": format_fixed(row.aggregate_mbit_s, 3),
                "correlations_per_element": _count_cell(row.correlations_per_element),
                "unique_correlations": _count_cell(row.unique_correlations),
                "aggregate_basis": row.aggregate_basis,
                "relay_ratio_element": format_fixed(relay_ratio(row.per_element_mbit_s), 4),
                "relay_ratio_aggregate": format_fixed(relay_ratio(row.aggregate_mbit_s), 4),
            }
        )
        rows.append(record)
    for row in study.power:
        record = _blank()
        record.update(
            {
                "table": "power",
                "config": row.config,
                "additive_w": format_watts(row.additive_w),
                "n_halo": str(row.n_halo),
                "element_low_w": format_watts(row.element_low_w),
                "halo_low_w": format_watts(row.halo_low_w),
                "mass_low_kg": format_fixed(row.mass_low_kg, 1),
                "element_high_w": format_watts(row.element_high_w),
                "halo_high_w": format_watts(row.halo_high_w),
                "mass_high_kg": format_fixed(row.mass_high_kg, 1),
            }
        )
        rows.append(record)
    core = study.core
    record = _blank()
    record.update(
        {
            "table": "core",
            "config": core.config,
            "n_core": str(core.n_core),
            "core_power_low_w": format_watts(core.power_low_w),
            "core_mass_low_kg": format_fixed(core.mass_low_kg, 1),
            "core_power_high_w": format_watts(core.power_high_w),
            "core_mass_high_kg": format_fixed(core.mass_high_kg, 1),
        }
    )
    rows.append(record)
    for row in study.heights:
        record = _blank()
        record.update(
            {
                "table": "los_height",
                "distance_m": format_fixed(row.distance_m, 0),
                "height_m": format_fixed(row.height_m, 6),
                "layout_paths": row.layout_paths,
            }
        )
        rows.append(record)
    for row in study.ranges:
        record = _blank()
        record.update(
            {
                "table": "los_range",
                "height_m": format_fixed(row.height_m, 1),
                "los_distance_m": format_fixed(row.distance_m, 3),
            }
        )
        rows.append(record)
    for row in study.drifts:
        record = _blank()
        record.update(
            {
                "table": "phase",
                "tau_s": format_fixed(row.tau_s, 0),
                "phase_rad": format_fixed(row.phase_rad, 6),
                "phase_deg": format_fixed(row.phase_deg, 4),
                "time_offset_ns": format_fixed(row.time_offset_ns, 4),
            }
        )
        rows.append(record)
    coherence = study.coherence
    nu_mhz = format_fixed(NU_TIMING_HZ / 1e6, 0)
    for quantity, value in (
        ("rf_period_ns", format_fixed(coherence.period_ns, 4)),
        ("sigma_phi_rad", format_fixed(coherence.sigma_phi_rad, 6)),
        ("sigma_phi_deg", format_fixed(coherence.sigma_phi_deg, 4)),
        (f"sigma_t_ns_at_{nu_mhz}_MHz", format_fixed(coherence.sigma_t_ns, 4)),
        ("tau_limit_s", format_fixed(coherence.tau_limit_s, 3)),
    ):
        record = _blank()
        record.update({"table": "coherence", "quantity": quantity, "value": value})
        rows.append(record)
    for row in study.fiber:
        record = _blank()
        record.update(
            {
                "table": "fiber",
                "config": row.config,
                "n_halo": str(row.n_halo),
                "radius_m": format_fixed(row.radius_m, 0),
                "length_km": format_fixed(row.length_km, 3),
                "fiber_mass_kg": format_fixed(row.mass_kg, 1),
            }
        )
        rows.append(record)
    for row in study.reverse:
        record = _blank()
        record.update(
            {
                "table": "reverse",
                "config": row.config,
                "level": row.level,
                "description": row.description,
                "n_core": str(row.n_core),
                "n_halo": str(row.n_halo),
                "stream_mbit_s": format_fixed(row.stream_mbit_s, 3),
                "broadcast_mbit_s": format_fixed(row.broadcast_mbit_s, 3),
                "delivery": row.delivery,
            }
        )
        rows.append(record)
    for row in study.beams:
        record = _blank()
        record.update(
            {
                "table": "beam",
                "config": row.config,
                "n_core": str(row.n_core),
                "n_halo": str(row.n_halo),
                "beam_count": str(row.beam_count),
                "beam_label": row.label,
                "description": row.label,
                "per_element_mbit_s": format_fixed(row.per_beam_mbit_s, 3),
                "core_transmit_mbit_s": format_fixed(row.core_transmit_mbit_s, 3),
                "receive_per_halo_mbit_s": format_fixed(row.receive_per_halo_mbit_s, 3),
                "correlations_per_element": str(row.correlations_per_halo),
                "product_per_element_mbit_s": format_fixed(row.product_per_element_mbit_s, 3),
                "product_aggregate_mbit_s": format_fixed(row.product_aggregate_mbit_s, 3),
                "delivery": row.delivery,
            }
        )
        rows.append(record)
    for row in study.snapshots:
        record = _blank()
        record.update(
            {
                "table": "snapshot",
                "config": row.config,
                "n_halo": str(row.n_halo),
                "product": row.product,
                "duty": format_fixed(row.duty, 2),
                "stored_mbit_s": format_fixed(row.stored_mbit_s, 3),
                "average_return_mbit_s": format_fixed(row.average_return_mbit_s, 3),
                "average_return_aggregate_mbit_s": format_fixed(
                    row.average_return_aggregate_mbit_s, 3
                ),
                "volume_gb": format_fixed(row.volume_gb, 3),
                "noise_factor": format_fixed(row.noise_factor, 6),
            }
        )
        rows.append(record)
    return tuple(rows)


def render_csv(study: Study) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=CSV_HEADERS, lineterminator="\n")
    writer.writeheader()
    for row in _csv_rows(study):
        writer.writerow(row)
    return buffer.getvalue()


def write_results(output_dir: str | Path, additive_w: float = 0.0) -> tuple[Path, Path]:
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    study = evaluate_study(additive_w)
    csv_path = directory / CSV_NAME
    md_path = directory / MD_NAME
    csv_path.write_text(render_csv(study), encoding="utf-8")
    md_path.write_text(render_markdown(study), encoding="utf-8")
    return csv_path, md_path


def _parse_additive(text: str) -> float:
    try:
        value = float(text)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"additive must be a non-negative finite number of watts, got {text!r}"
        ) from exc
    if not math.isfinite(value) or value < 0.0:
        raise argparse.ArgumentTypeError(
            f"additive must be a non-negative finite number of watts, got {text!r}"
        )
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python3 -m sim.halo_link",
        description=(
            "Write halo link rate, reverse-path, beam, snapshot, power, "
            "line-of-sight, timing, and fiber tables (calculated). "
            "The default additive is 0 W and is not a specification."
        ),
    )
    parser.add_argument(
        "--output-dir",
        default="results",
        help="Directory for halo_link_v1.csv and halo_link_v1.md. Default: results.",
    )
    parser.add_argument(
        "--additive-w",
        type=_parse_additive,
        default=0.0,
        help=(
            "Extra on-element processing and link-terminal power in watts. "
            "Default: 0. Must be >= 0. "
            "The output always includes the parametric values 0, 1, and 5 W. "
            "A different non-negative value is added to that set. "
            "These values are planning estimates, not specifications, "
            "and are applied to every reduction level."
        ),
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        csv_path, md_path = write_results(args.output_dir, additive_w=args.additive_w)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    sys.stdout.write(f"{csv_path}\n{md_path}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
