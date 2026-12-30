"""P32 cargo mass, surface placement, and far-side relay trade.

Battery mass, correlator rate, volume, and coordinates come from
sim.pathfinder_ref. The lunar-night length comes from sim.night_power_sizing.
Radial fiber length and mass come from sim.halo_link. This module does not
redefine those constants.

No mass, traverse, or contact duty in this study is measured. Planning
estimates in this module: the 20% packaging margin, the 0 kg and 500 kg
unsourced hardware allowance, traverse speeds 0.05, 0.10, and 0.25 m/s, relay
duties 0.80, 0.15, 0.10, and 0.05, the 10 t and 50 t lander cases, and one
deployer per cluster versus one shared deployer. The 0 kg allowance excludes
unsourced hardware. It is not a measured mass of zero.

The baseline traverse is the sum specified for this trade: the core round
trip, the corner-to-halo transit counted both ways, and the center-based halo
open tour. Those segments are not a surveyed route and they are not edited
into a shorter path. Straight-line distances ignore terrain.
"""

from __future__ import annotations

import argparse
import csv
import io
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from sim.halo_link import FIBER_KG_PER_KM, fiber_mass_kg, radial_length_km
from sim.night_power_sizing import NIGHT_HOURS_EQUATORIAL
from sim.pathfinder_ref import (
    CONFIGURATIONS,
    SPACING_M,
    correlator_mbit_s,
    format_fixed,
    gb_per_24h,
    grid_coordinates,
    halo_coordinates,
    li_ion_mass_kg,
)

CSV_NAME = "delivery_relay_v1.csv"
MD_NAME = "delivery_relay_v1.md"
RESULT_CALCULATED = "calculated"
RESULT_PLANNING = "planning estimate"
RESULT_PUBLISHED = "published"
NOT_FOUND = "not found in the sources reviewed"

N_CORE_X = 6
N_CORE_Y = 4
N_HALO = 8
N_ELEMENTS = 32
HALO_RADIUS_M = 500.0
BATTERY_LOW_W = 40.0
BATTERY_HIGH_W = 350.0
ANTENNA_UNIT_KG = 1.9
ROVER_REFERENCE_KG = 420.0
ROVER_ALTERNATIVE_KG = 393.4
ROVER_ARM_KG = 43.5
ALLOWANCE_CASES_KG: tuple[float, ...] = (0.0, 500.0)
MARGIN_FRACTION = 0.20
SCALE_COUNTS: tuple[int, ...] = (10, 100)
STARSHIP_CAPACITY_T = 100.0
PLANNING_SPEEDS_M_S: tuple[float, ...] = (0.05, 0.10, 0.25)
FARSIDE_IMAGE_M = 5.0
FARSIDE_CYCLE_MIN = (7.0, 3.0, 4.0)
PLACEMENT_HOURS_PER_ELEMENT = 1.0
DUTY_CASES: tuple[float, ...] = (1.00, 0.85, 0.80, 0.15, 0.10, 0.05)
OUTAGE_HOURS: tuple[float, ...] = (2.0, 12.0, 24.0, 354.0)
RELAY_PERIODS_H: tuple[float, ...] = (10.0, 24.0)
FARSIDE_LINK_MBIT_S = 8.0
DEX_RETURN_MBIT_S = 43.0
GB_BYTES = 1e9
HOURS_PER_DAY = 24.0

CSV_HEADERS: tuple[str, ...] = (
    "record",
    "item",
    "case",
    "quantity",
    "value",
    "unit",
    "result_class",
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


def _require_duty(name: str, value: object) -> float:
    """Duty cycle in (0, 1]. Zero and values above one are rejected."""
    number = _require_finite(name, value)
    if number <= 0.0 or number > 1.0:
        raise ValueError(f"{name} must be in (0, 1]")
    return number


def _require_positive_int(name: str, value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be a positive integer")
    if value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value


def _fmt_kg(value: float) -> str:
    return format_fixed(value, 4)


def _fmt_m6(value: float) -> str:
    return format_fixed(value, 6)


def _fmt_m3(value: float) -> str:
    return format_fixed(value, 3)


def _fmt_rate(value: float) -> str:
    return format_fixed(value, 6)


def _fmt_gb(value: float) -> str:
    return format_fixed(value, 4)


def _fmt_h(value: float) -> str:
    return format_fixed(value, 4)


def _fmt_frac(value: float) -> str:
    return format_fixed(value, 6)


def _fmt_speed(value: float) -> str:
    return format_fixed(value, 8)


def p32_configuration():
    matches = [item for item in CONFIGURATIONS if item.name == "P32"]
    if len(matches) != 1:
        raise ValueError("CONFIGURATIONS must contain exactly one P32 layout")
    layout = matches[0]
    if layout.nx != N_CORE_X or layout.ny != N_CORE_Y or layout.n_halo != N_HALO:
        raise RuntimeError("P32 layout does not match the 6 by 4 core and 8 halo elements")
    if SPACING_M != 17.0 or layout.halo_radius_m != HALO_RADIUS_M:
        raise RuntimeError("P32 spacing or halo radius does not match 17 m and 500 m")
    if N_ELEMENTS != layout.nx * layout.ny + layout.n_halo:
        raise RuntimeError("P32 element count is not 32")
    return layout


def battery_mass_kg(power_w: float) -> float:
    """Usable-basis Li-ion mass from pathfinder_ref.li_ion_mass_kg."""
    power = _require_positive("power_w", power_w)
    return li_ion_mass_kg(power)


def check_dec005_battery() -> tuple[float, float]:
    """Return the low and high P32 battery masses and pin the DEC-005 rounding."""
    low = battery_mass_kg(BATTERY_LOW_W)
    high = battery_mass_kg(BATTERY_HIGH_W)
    if format_fixed(low, 1) != "133.1":
        raise RuntimeError("low battery mass does not reproduce the DEC-005 value 133.1 kg")
    if format_fixed(high, 1) != "1164.5":
        raise RuntimeError("high battery mass does not reproduce the DEC-005 value 1164.5 kg")
    return low, high


def antenna_mass_kg(
    n_elements: int = N_ELEMENTS,
    unit_kg: float = ANTENNA_UNIT_KG,
) -> float:
    count = _require_positive_int("n_elements", n_elements)
    unit = _require_non_negative("unit_kg", unit_kg)
    return count * unit


def halo_fiber_length_km(
    n_halo: int = N_HALO,
    radius_m: float = HALO_RADIUS_M,
) -> float:
    """Radial fiber length via halo_link.radial_length_km."""
    return radial_length_km(n_halo, radius_m)


def halo_fiber_mass_kg(
    n_halo: int = N_HALO,
    radius_m: float = HALO_RADIUS_M,
    kg_per_km: float = FIBER_KG_PER_KM,
) -> float:
    """Radial fiber mass via halo_link.fiber_mass_kg. Core wiring is not included."""
    return fiber_mass_kg(n_halo, radius_m, kg_per_km)


def reference_subtotal_kg(battery_kg: float, allowance_kg: float) -> float:
    """Battery, antennas, radial fiber, the reference rover, and the allowance.

    The relay terminal and the core wiring are not in this sum. The alternative
    rover mass is not in this sum.
    """
    battery = _require_non_negative("battery_kg", battery_kg)
    allowance = _require_non_negative("allowance_kg", allowance_kg)
    rover = _require_non_negative("rover_kg", ROVER_REFERENCE_KG)
    return battery + antenna_mass_kg() + halo_fiber_mass_kg() + rover + allowance


def apply_margin(subtotal_kg: float, margin_fraction: float = MARGIN_FRACTION) -> tuple[float, float]:
    """Return (margin kg, total kg) for a non-negative subtotal.

    margin_fraction is a planning estimate. The kilogram results are that rate
    times the subtotal.
    """
    subtotal = _require_non_negative("subtotal_kg", subtotal_kg)
    rate = _require_non_negative("margin_fraction", margin_fraction)
    if rate > 1.0:
        raise ValueError("margin_fraction must be in [0, 1]")
    margin = rate * subtotal
    return margin, subtotal + margin


def cargo_fraction(mass_kg: float, capacity_t: float) -> float:
    """Mass divided by a lander capacity. Capacity is in metric tons (1000 kg)."""
    mass = _require_non_negative("mass_kg", mass_kg)
    capacity = _require_positive("capacity_t", capacity_t)
    return mass / (capacity * 1000.0)


def landing_count(mass_kg: float, capacity_t: float) -> int:
    """Ceil of mass / capacity. An exact multiple returns that count."""
    fraction = cargo_fraction(mass_kg, capacity_t)
    nearest = round(fraction)
    if abs(fraction - nearest) <= 1e-9:
        return int(nearest)
    return int(math.ceil(fraction - 1e-12))


def cluster_mass_kg(
    n_clusters: int,
    battery_kg: float,
    allowance_kg: float,
    deployer_mode: str,
) -> tuple[float, float, float, float]:
    """Return element subtotal, deployer mass, margin, and margined total.

    Battery, antennas, fiber, and the allowance scale linearly with the cluster
    count. Deployer mode is ``per_cluster`` (one reference rover per cluster) or
    ``shared`` (one reference rover). The margin is applied after that sum.
    """
    count = _require_positive_int("n_clusters", n_clusters)
    battery = _require_non_negative("battery_kg", battery_kg)
    allowance = _require_non_negative("allowance_kg", allowance_kg)
    if deployer_mode not in ("per_cluster", "shared"):
        raise ValueError("deployer_mode must be per_cluster or shared")
    element = battery + antenna_mass_kg() + halo_fiber_mass_kg() + allowance
    deployer = ROVER_REFERENCE_KG * (count if deployer_mode == "per_cluster" else 1)
    subtotal = count * element + deployer
    margin, total = apply_margin(subtotal)
    return subtotal, deployer, margin, total


@dataclass(frozen=True)
class Capacity:
    tonnes: float
    result_class: str
    label: str


def lander_capacities() -> tuple[Capacity, ...]:
    return (
        Capacity(10.0, RESULT_PLANNING, "planning estimate case"),
        Capacity(
            12.0,
            RESULT_PUBLISHED,
            "published NASA preliminary design requirement, SpaceNews 2024-01-22",
        ),
        Capacity(
            15.0,
            RESULT_PUBLISHED,
            "published NASA preliminary design requirement, SpaceNews 2024-01-22",
        ),
        Capacity(50.0, RESULT_PLANNING, "planning estimate case"),
        Capacity(
            STARSHIP_CAPACITY_T,
            RESULT_PUBLISHED,
            "published SpaceX target, Users Guide Rev 1.0 Table 3 and the Moon page",
        ),
    )


@dataclass(frozen=True)
class MassCase:
    battery_name: str
    power_w: float
    battery_kg: float
    allowance_kg: float
    subtotal_kg: float
    margin_kg: float
    total_kg: float


@dataclass(frozen=True)
class FractionRow:
    battery_name: str
    allowance_kg: float
    capacity_t: float
    capacity_class: str
    capacity_label: str
    fraction: float
    landings: int


@dataclass(frozen=True)
class ScaleRow:
    n_clusters: int
    battery_name: str
    allowance_kg: float
    deployer_mode: str
    subtotal_kg: float
    deployer_kg: float
    margin_kg: float
    total_kg: float
    fraction_100t: float
    landings_100t: int


def mass_cases() -> tuple[MassCase, ...]:
    low, high = check_dec005_battery()
    rows: list[MassCase] = []
    for name, power, battery in (
        ("low", BATTERY_LOW_W, low),
        ("high", BATTERY_HIGH_W, high),
    ):
        for allowance in ALLOWANCE_CASES_KG:
            subtotal = reference_subtotal_kg(battery, allowance)
            margin, total = apply_margin(subtotal)
            rows.append(
                MassCase(
                    battery_name=name,
                    power_w=power,
                    battery_kg=battery,
                    allowance_kg=allowance,
                    subtotal_kg=subtotal,
                    margin_kg=margin,
                    total_kg=total,
                )
            )
    return tuple(rows)


def fraction_rows(cases: Sequence[MassCase] | None = None) -> tuple[FractionRow, ...]:
    rows: list[FractionRow] = []
    for case in cases if cases is not None else mass_cases():
        for capacity in lander_capacities():
            rows.append(
                FractionRow(
                    battery_name=case.battery_name,
                    allowance_kg=case.allowance_kg,
                    capacity_t=capacity.tonnes,
                    capacity_class=capacity.result_class,
                    capacity_label=capacity.label,
                    fraction=cargo_fraction(case.total_kg, capacity.tonnes),
                    landings=landing_count(case.total_kg, capacity.tonnes),
                )
            )
    return tuple(rows)


def scale_rows() -> tuple[ScaleRow, ...]:
    low, high = check_dec005_battery()
    batteries = (("low", low), ("high", high))
    rows: list[ScaleRow] = []
    for count in SCALE_COUNTS:
        for name, battery in batteries:
            for allowance in ALLOWANCE_CASES_KG:
                for mode in ("per_cluster", "shared"):
                    subtotal, deployer, margin, total = cluster_mass_kg(
                        count, battery, allowance, mode
                    )
                    rows.append(
                        ScaleRow(
                            n_clusters=count,
                            battery_name=name,
                            allowance_kg=allowance,
                            deployer_mode=mode,
                            subtotal_kg=subtotal,
                            deployer_kg=deployer,
                            margin_kg=margin,
                            total_kg=total,
                            fraction_100t=cargo_fraction(total, STARSHIP_CAPACITY_T),
                            landings_100t=landing_count(total, STARSHIP_CAPACITY_T),
                        )
                    )
    return tuple(rows)


def _boustrophedon(
    coords: Sequence[tuple[float, float]],
) -> tuple[tuple[float, float], ...]:
    """Visit every node along grid rows, reversing direction each row."""
    grouped: dict[int, list[tuple[float, float]]] = {}
    for x, y in coords:
        grouped.setdefault(round(y / 1e-6), []).append((x, y))
    path: list[tuple[float, float]] = []
    for row_index, key in enumerate(sorted(grouped)):
        row = sorted(grouped[key], key=lambda point: point[0])
        if row_index % 2 == 1:
            row.reverse()
        path.extend(row)
    if len(path) != len(coords):
        raise RuntimeError("the serpentine path does not visit every core node")
    return tuple(path)


def _path_length_m(path: Sequence[tuple[float, float]]) -> float:
    total = 0.0
    for start, end in zip(path, path[1:]):
        total += math.hypot(end[0] - start[0], end[1] - start[1])
    return total


def _nearest_halo(
    point: tuple[float, float],
    halo: Sequence[tuple[float, float]],
) -> tuple[int, float]:
    best_index = 0
    best = math.hypot(halo[0][0] - point[0], halo[0][1] - point[1])
    for index, node in enumerate(halo[1:], start=1):
        distance = math.hypot(node[0] - point[0], node[1] - point[1])
        if distance < best:
            best = distance
            best_index = index
    return best_index, best


@dataclass(frozen=True)
class Traverse:
    serpentine_m: float
    corner_m: float
    core_round_trip_m: float
    core_return_along_rows_m: float
    chord_m: float
    halo_open_m: float
    halo_closed_m: float
    halo_radial_m: float
    transit_m: float
    transit_halo_index: int
    transit_halo_xy: tuple[float, float]
    end_corner_xy: tuple[float, float]
    start_corner_xy: tuple[float, float]
    baseline_m: float


def build_traverse() -> Traverse:
    """Straight-line P32 deployment distances from the lander at the origin.

    The closed halo tour is the radial out-and-back plus eight chords
    (1000 m + 8 chords). It is not the ring alone. The baseline adds the core
    round trip, twice the corner-to-nearest-halo transit, and the open tour.
    """
    p32_configuration()
    core = grid_coordinates(N_CORE_X, N_CORE_Y, SPACING_M)
    halo = halo_coordinates(N_HALO, HALO_RADIUS_M)
    path = _boustrophedon(core)
    serpentine = _path_length_m(path)
    along_formula = N_CORE_Y * (N_CORE_X - 1) * SPACING_M + (N_CORE_Y - 1) * SPACING_M
    if abs(serpentine - along_formula) > 1e-9:
        raise RuntimeError("serpentine length is not 4 x 85 m + 3 x 17 m")
    start = path[0]
    end = path[-1]
    corner_start = math.hypot(start[0], start[1])
    corner_end = math.hypot(end[0], end[1])
    if abs(corner_start - corner_end) > 1e-9:
        raise RuntimeError("serpentine endpoints are not the same distance from the lander")
    analytical_corner = math.hypot(
        (N_CORE_X - 1) / 2.0 * SPACING_M,
        (N_CORE_Y - 1) / 2.0 * SPACING_M,
    )
    if abs(corner_start - analytical_corner) > 1e-9:
        raise RuntimeError("center-to-corner distance disagrees with the grid corners")
    core_round = corner_start + serpentine + corner_end
    along_rows = corner_start + 2.0 * serpentine + corner_start
    chord = 2.0 * HALO_RADIUS_M * math.sin(math.pi / N_HALO)
    adjacent = math.hypot(halo[1][0] - halo[0][0], halo[1][1] - halo[0][1])
    if abs(adjacent - chord) > 1e-6:
        raise RuntimeError("halo chord disagrees with adjacent halo coordinates")
    halo_open = 2.0 * HALO_RADIUS_M + (N_HALO - 1) * chord
    halo_closed = 2.0 * HALO_RADIUS_M + N_HALO * chord
    halo_radial = N_HALO * 2.0 * HALO_RADIUS_M
    halo_index, transit = _nearest_halo(end, halo)
    baseline = core_round + 2.0 * transit + halo_open
    return Traverse(
        serpentine_m=serpentine,
        corner_m=corner_start,
        core_round_trip_m=core_round,
        core_return_along_rows_m=along_rows,
        chord_m=chord,
        halo_open_m=halo_open,
        halo_closed_m=halo_closed,
        halo_radial_m=halo_radial,
        transit_m=transit,
        transit_halo_index=halo_index,
        transit_halo_xy=halo[halo_index],
        end_corner_xy=end,
        start_corner_xy=start,
        baseline_m=baseline,
    )


def implied_speed_m_s(distance_m: float, minutes: float) -> float:
    """Average speed, distance / minutes, in m/s."""
    distance = _require_positive("distance_m", distance_m)
    span = _require_positive("minutes", minutes)
    return distance / (span * 60.0)


def traverse_hours(distance_m: float, speed_m_s: float) -> float:
    distance = _require_non_negative("distance_m", distance_m)
    speed = _require_positive("speed_m_s", speed_m_s)
    return distance / speed / 3600.0


def lunar_day_fraction(hours: float, lunar_hours: float = NIGHT_HOURS_EQUATORIAL) -> float:
    duration = _require_non_negative("hours", hours)
    day = _require_positive("lunar_hours", lunar_hours)
    return duration / day


def placement_stop_hours(
    n_elements: int = N_ELEMENTS,
    hours_each: float = PLACEMENT_HOURS_PER_ELEMENT,
) -> float:
    count = _require_positive_int("n_elements", n_elements)
    each = _require_non_negative("hours_each", hours_each)
    return count * each


@dataclass(frozen=True)
class SpeedCase:
    code: str
    speed_m_s: float
    result_class: str
    label: str
    used_for_timing: bool


def speed_cases() -> tuple[SpeedCase, ...]:
    rows = [
        SpeedCase("0.05", 0.05, RESULT_PLANNING, "0.05 m/s", True),
        SpeedCase("0.10", 0.10, RESULT_PLANNING, "0.10 m/s", True),
        SpeedCase("0.25", 0.25, RESULT_PLANNING, "0.25 m/s", True),
    ]
    for minutes, used in ((7.0, True), (3.0, False), (4.0, False)):
        rows.append(
            SpeedCase(
                f"farside_5m_{int(minutes)}min",
                implied_speed_m_s(FARSIDE_IMAGE_M, minutes),
                RESULT_CALCULATED,
                f"5 m / {format_fixed(minutes, 0)} min",
                used,
            )
        )
    return tuple(rows)


@dataclass(frozen=True)
class TimingRow:
    path: str
    distance_m: float
    speed_code: str
    speed_m_s: float
    speed_class: str
    hours: float
    lunar_fraction: float
    stop_hours: float
    total_hours: float
    total_lunar_fraction: float


def timing_rows(traverse: Traverse | None = None) -> tuple[TimingRow, ...]:
    geometry = traverse if traverse is not None else build_traverse()
    paths = (
        ("serpentine", geometry.serpentine_m),
        ("corner", geometry.corner_m),
        ("core_round_trip", geometry.core_round_trip_m),
        ("core_return_along_rows", geometry.core_return_along_rows_m),
        ("transit", geometry.transit_m),
        ("halo_open", geometry.halo_open_m),
        ("halo_closed", geometry.halo_closed_m),
        ("halo_radial", geometry.halo_radial_m),
        ("baseline", geometry.baseline_m),
    )
    stops = placement_stop_hours()
    rows: list[TimingRow] = []
    for speed in speed_cases():
        if not speed.used_for_timing:
            continue
        for path, distance in paths:
            hours = traverse_hours(distance, speed.speed_m_s)
            stop = stops if path == "baseline" else 0.0
            total = hours + stop
            rows.append(
                TimingRow(
                    path=path,
                    distance_m=distance,
                    speed_code=speed.code,
                    speed_m_s=speed.speed_m_s,
                    speed_class=speed.result_class,
                    hours=hours,
                    lunar_fraction=lunar_day_fraction(hours),
                    stop_hours=stop,
                    total_hours=total,
                    total_lunar_fraction=lunar_day_fraction(total),
                )
            )
    return tuple(rows)


def correlator_rate_mbit_s() -> float:
    return correlator_mbit_s(N_ELEMENTS)


def volume_gb(rate_mbit_s: float, hours: float) -> float:
    """Stored or transferred gigabytes. GB is 1e9 bytes. Hours may be zero."""
    rate = _require_positive("rate_mbit_s", rate_mbit_s)
    duration = _require_non_negative("hours", hours)
    return rate * 1e6 * duration * 3600.0 / 8.0 / GB_BYTES


def volume_24h_gb() -> float:
    direct = gb_per_24h(N_ELEMENTS)
    via_rate = volume_gb(correlator_rate_mbit_s(), HOURS_PER_DAY)
    if abs(direct - via_rate) > 1e-9:
        raise RuntimeError("gb_per_24h disagrees with the correlator rate over 24 h")
    return direct


def night_volume_gb() -> float:
    return volume_gb(correlator_rate_mbit_s(), NIGHT_HOURS_EQUATORIAL)


def night_earth_days() -> float:
    return NIGHT_HOURS_EQUATORIAL / HOURS_PER_DAY


def burst_mbit_s(continuous_mbit_s: float, duty: float) -> float:
    rate = _require_positive("continuous_mbit_s", continuous_mbit_s)
    fraction = _require_duty("duty", duty)
    return rate / fraction


def duty_multiplier(duty: float) -> float:
    fraction = _require_duty("duty", duty)
    return 1.0 / fraction


def contact_gap_h(period_h: float, duty: float) -> float:
    period = _require_positive("period_h", period_h)
    fraction = _require_duty("duty", duty)
    return (1.0 - fraction) * period


@dataclass(frozen=True)
class DutyCase:
    duty: float
    result_class: str
    label: str


def duty_cases() -> tuple[DutyCase, ...]:
    return (
        DutyCase(1.00, RESULT_CALCULATED, "continuous reference; burst equals the correlator rate"),
        DutyCase(
            0.85,
            RESULT_PUBLISHED,
            "published FARSIDE: Lunar Gateway in view 85% of the time",
        ),
        DutyCase(0.80, RESULT_PLANNING, "high-duty relay, planning estimate"),
        DutyCase(0.15, RESULT_PLANNING, "single low orbiter, planning estimate"),
        DutyCase(0.10, RESULT_PLANNING, "single low orbiter, planning estimate"),
        DutyCase(0.05, RESULT_PLANNING, "single low orbiter, planning estimate"),
    )


@dataclass(frozen=True)
class BurstRow:
    duty: float
    duty_class: str
    duty_label: str
    burst_mbit_s: float
    multiplier: float
    ratio_farside: float
    ratio_dex: float


def burst_rows() -> tuple[BurstRow, ...]:
    rate = correlator_rate_mbit_s()
    rows: list[BurstRow] = []
    for duty in duty_cases():
        burst = burst_mbit_s(rate, duty.duty)
        rows.append(
            BurstRow(
                duty=duty.duty,
                duty_class=duty.result_class,
                duty_label=duty.label,
                burst_mbit_s=burst,
                multiplier=duty_multiplier(duty.duty),
                ratio_farside=burst / FARSIDE_LINK_MBIT_S,
                ratio_dex=burst / DEX_RETURN_MBIT_S,
            )
        )
    return tuple(rows)


@dataclass(frozen=True)
class BufferRow:
    outage_h: float
    volume_gb: float


def buffer_rows() -> tuple[BufferRow, ...]:
    rate = correlator_rate_mbit_s()
    return tuple(BufferRow(hours, volume_gb(rate, hours)) for hours in OUTAGE_HOURS)


@dataclass(frozen=True)
class GapRow:
    period_h: float
    period_class: str
    duty: float
    duty_class: str
    gap_h: float
    buffer_gb: float


def gap_rows() -> tuple[GapRow, ...]:
    """Gaps at the published periods, using the duty cases as planning-estimate duties.

    The 0.85 duty remains the published FARSIDE Gateway figure. Applied to a
    10 h or 24 h period it is a sensitivity case, not a measured contact duty
    for that orbit. Contact duty for a far-side equatorial site was not found.
    """
    rate = correlator_rate_mbit_s()
    periods = (
        (10.0, RESULT_PUBLISHED),
        (24.0, RESULT_PUBLISHED),
    )
    rows: list[GapRow] = []
    for period, period_class in periods:
        for duty in duty_cases():
            gap = contact_gap_h(period, duty.duty)
            rows.append(
                GapRow(
                    period_h=period,
                    period_class=period_class,
                    duty=duty.duty,
                    duty_class=duty.result_class,
                    gap_h=gap,
                    buffer_gb=volume_gb(rate, gap),
                )
            )
    return tuple(rows)


@dataclass(frozen=True)
class Study:
    battery_low_kg: float
    battery_high_kg: float
    antenna_kg: float
    fiber_km: float
    fiber_kg: float
    cases: tuple[MassCase, ...]
    fractions: tuple[FractionRow, ...]
    scales: tuple[ScaleRow, ...]
    traverse: Traverse
    speeds: tuple[SpeedCase, ...]
    timing: tuple[TimingRow, ...]
    rate_mbit_s: float
    volume_24h_gb: float
    volume_night_gb: float
    night_days: float
    bursts: tuple[BurstRow, ...]
    buffers: tuple[BufferRow, ...]
    gaps: tuple[GapRow, ...]
    stop_hours: float


def evaluate_study() -> Study:
    low, high = check_dec005_battery()
    cases = mass_cases()
    traverse = build_traverse()
    rate = correlator_rate_mbit_s()
    if format_fixed(rate, 3) != "7.936":
        raise RuntimeError("P32 correlator rate is not 7.936 Mbit/s")
    day = volume_24h_gb()
    if format_fixed(day, 4) != "85.7088":
        raise RuntimeError("P32 24 h volume is not 85.7088 GB")
    night = night_volume_gb()
    if format_fixed(night, 4) != "1264.2048":
        raise RuntimeError("P32 354 h volume is not 1264.2048 GB")
    fiber_km = halo_fiber_length_km()
    fiber_kg = halo_fiber_mass_kg()
    if format_fixed(fiber_km, 3) != "4.000" or format_fixed(fiber_kg, 1) != "16.0":
        raise RuntimeError("radial fiber is not 4.000 km and 16.0 kg")
    return Study(
        battery_low_kg=low,
        battery_high_kg=high,
        antenna_kg=antenna_mass_kg(),
        fiber_km=fiber_km,
        fiber_kg=fiber_kg,
        cases=cases,
        fractions=fraction_rows(cases),
        scales=scale_rows(),
        traverse=traverse,
        speeds=speed_cases(),
        timing=timing_rows(traverse),
        rate_mbit_s=rate,
        volume_24h_gb=day,
        volume_night_gb=night,
        night_days=night_earth_days(),
        bursts=burst_rows(),
        buffers=buffer_rows(),
        gaps=gap_rows(),
        stop_hours=placement_stop_hours(),
    )


def _case_key(battery: str, allowance_kg: float) -> str:
    return f"battery={battery};allowance_kg={format_fixed(allowance_kg, 0)}"


def _row(
    record: str,
    item: str,
    case: str,
    quantity: str,
    value: str,
    unit: str,
    result_class: str,
) -> tuple[str, ...]:
    return (record, item, case, quantity, value, unit, result_class)


def csv_rows(study: Study) -> tuple[tuple[str, ...], ...]:
    rows: list[tuple[str, ...]] = []
    rows.append(_row(
        "input", "battery_low", "power_w=40", "mass_kg", _fmt_kg(study.battery_low_kg), "kg", RESULT_CALCULATED,
    ))
    rows.append(_row(
        "input", "battery_low_dec005", "power_w=40", "mass_kg", format_fixed(study.battery_low_kg, 1), "kg", RESULT_CALCULATED,
    ))
    rows.append(_row(
        "input", "battery_high", "power_w=350", "mass_kg", _fmt_kg(study.battery_high_kg), "kg", RESULT_CALCULATED,
    ))
    rows.append(_row(
        "input", "battery_high_dec005", "power_w=350", "mass_kg", format_fixed(study.battery_high_kg, 1), "kg", RESULT_CALCULATED,
    ))
    rows.append(_row(
        "input", "antenna_unit", "", "mass_kg", format_fixed(ANTENNA_UNIT_KG, 1), "kg", RESULT_PUBLISHED,
    ))
    rows.append(_row(
        "input", "antenna_p32", "n=32", "mass_kg", _fmt_kg(study.antenna_kg), "kg", RESULT_CALCULATED,
    ))
    rows.append(_row(
        "input", "fiber_specific", "", "mass_kg_per_km", format_fixed(FIBER_KG_PER_KM, 1), "kg/km", RESULT_PLANNING,
    ))
    rows.append(_row(
        "input", "fiber_length", "n_halo=8;radius_m=500", "length_km", format_fixed(study.fiber_km, 3), "km", RESULT_CALCULATED,
    ))
    rows.append(_row(
        "input", "fiber_mass", "n_halo=8;radius_m=500", "mass_kg", format_fixed(study.fiber_kg, 1), "kg", RESULT_CALCULATED,
    ))
    rows.append(_row(
        "input", "rover_reference", "", "mass_kg", format_fixed(ROVER_REFERENCE_KG, 1), "kg", RESULT_PUBLISHED,
    ))
    rows.append(_row(
        "input", "rover_alternative", "", "mass_kg", format_fixed(ROVER_ALTERNATIVE_KG, 1), "kg", RESULT_PUBLISHED,
    ))
    rows.append(_row(
        "input", "rover_arm_included", "", "mass_kg", format_fixed(ROVER_ARM_KG, 1), "kg", RESULT_PUBLISHED,
    ))
    rows.append(_row(
        "input", "margin_fraction", "", "fraction", format_fixed(MARGIN_FRACTION, 2), "1", RESULT_PLANNING,
    ))
    rows.append(_row(
        "input", "lunar_day", "", "hours", format_fixed(NIGHT_HOURS_EQUATORIAL, 0), "h", RESULT_PUBLISHED,
    ))
    rows.append(_row(
        "excluded", "relay_terminal", "", "mass_kg", NOT_FOUND, "kg", RESULT_PUBLISHED,
    ))
    rows.append(_row(
        "excluded", "core_wiring", "", "mass_kg", NOT_FOUND, "kg", RESULT_PUBLISHED,
    ))
    rows.append(_row(
        "excluded", "solar_power_electronics_thermal", "", "mass_kg", NOT_FOUND, "kg", RESULT_PUBLISHED,
    ))
    rows.append(_row(
        "excluded", "optical_terminal", "", "mass_kg", NOT_FOUND, "kg", RESULT_PUBLISHED,
    ))
    rows.append(_row(
        "excluded", "crane_reach", "", "reach_m", NOT_FOUND, "m", RESULT_PUBLISHED,
    ))
    rows.append(_row(
        "excluded", "hopper_landing_accuracy", "", "accuracy_m", NOT_FOUND, "m", RESULT_PUBLISHED,
    ))
    rows.append(_row(
        "excluded", "rover_placement_accuracy", "", "accuracy_m", NOT_FOUND, "m", RESULT_PUBLISHED,
    ))
    rows.append(_row(
        "excluded", "farside_site_contact_duty", "", "duty", NOT_FOUND, "1", RESULT_PUBLISHED,
    ))
    for allowance in ALLOWANCE_CASES_KG:
        rows.append(_row(
            "input",
            "allowance",
            f"allowance_kg={format_fixed(allowance, 0)}",
            "mass_kg",
            _fmt_kg(allowance),
            "kg",
            RESULT_PLANNING,
        ))
    for case in study.cases:
        key = _case_key(case.battery_name, case.allowance_kg)
        rows.append(_row("mass", "subtotal", key, "mass_kg", _fmt_kg(case.subtotal_kg), "kg", RESULT_CALCULATED))
        rows.append(_row("mass", "margin", key, "mass_kg", _fmt_kg(case.margin_kg), "kg", RESULT_CALCULATED))
        rows.append(_row("mass", "total", key, "mass_kg", _fmt_kg(case.total_kg), "kg", RESULT_CALCULATED))
    for row in study.fractions:
        key = (
            f"{_case_key(row.battery_name, row.allowance_kg)};"
            f"capacity_t={format_fixed(row.capacity_t, 0)}"
        )
        rows.append(_row("cargo", "fraction", key, "fraction", _fmt_frac(row.fraction), "1", RESULT_CALCULATED))
        rows.append(_row("cargo", "landings", key, "count", str(row.landings), "count", RESULT_CALCULATED))
        rows.append(_row(
            "cargo", "capacity_class", key, "label", row.capacity_label, "text", row.capacity_class,
        ))
    for row in study.scales:
        key = (
            f"n={row.n_clusters};{_case_key(row.battery_name, row.allowance_kg)};"
            f"deployer={row.deployer_mode}"
        )
        rows.append(_row("scale", "subtotal", key, "mass_kg", _fmt_kg(row.subtotal_kg), "kg", RESULT_CALCULATED))
        rows.append(_row("scale", "deployer", key, "mass_kg", _fmt_kg(row.deployer_kg), "kg", RESULT_CALCULATED))
        rows.append(_row("scale", "margin", key, "mass_kg", _fmt_kg(row.margin_kg), "kg", RESULT_CALCULATED))
        rows.append(_row("scale", "total", key, "mass_kg", _fmt_kg(row.total_kg), "kg", RESULT_CALCULATED))
        rows.append(_row("scale", "fraction_100t", key, "fraction", _fmt_frac(row.fraction_100t), "1", RESULT_CALCULATED))
        rows.append(_row("scale", "landings_100t", key, "count", str(row.landings_100t), "count", RESULT_CALCULATED))
    geometry = study.traverse
    for item, value, places, unit in (
        ("serpentine_m", geometry.serpentine_m, 3, "m"),
        ("corner_m", geometry.corner_m, 6, "m"),
        ("core_round_trip_m", geometry.core_round_trip_m, 6, "m"),
        ("core_return_along_rows_m", geometry.core_return_along_rows_m, 6, "m"),
        ("chord_m", geometry.chord_m, 6, "m"),
        ("halo_open_m", geometry.halo_open_m, 6, "m"),
        ("halo_closed_m", geometry.halo_closed_m, 6, "m"),
        ("halo_radial_m", geometry.halo_radial_m, 3, "m"),
        ("transit_m", geometry.transit_m, 6, "m"),
        ("baseline_m", geometry.baseline_m, 6, "m"),
    ):
        rows.append(_row(
            "geometry", item, "", "distance_m", format_fixed(value, places), unit, RESULT_CALCULATED,
        ))
    rows.append(_row(
        "geometry", "transit_halo_index", "", "index", str(geometry.transit_halo_index), "count", RESULT_CALCULATED,
    ))
    for speed in study.speeds:
        rows.append(_row(
            "speed", speed.code, "", "speed_m_s", _fmt_speed(speed.speed_m_s), "m/s", speed.result_class,
        ))
    rows.append(_row(
        "timing", "placement_stops", "n=32", "hours", _fmt_h(study.stop_hours), "h", RESULT_CALCULATED,
    ))
    for row in study.timing:
        key = f"path={row.path};speed={row.speed_code}"
        rows.append(_row("timing", "traverse", key, "hours", _fmt_h(row.hours), "h", RESULT_CALCULATED))
        rows.append(_row("timing", "lunar_fraction", key, "fraction", _fmt_frac(row.lunar_fraction), "1", RESULT_CALCULATED))
        if row.path == "baseline":
            rows.append(_row("timing", "with_stops", key, "hours", _fmt_h(row.total_hours), "h", RESULT_CALCULATED))
            rows.append(_row(
                "timing", "with_stops_lunar_fraction", key, "fraction", _fmt_frac(row.total_lunar_fraction), "1", RESULT_CALCULATED,
            ))
    rows.append(_row(
        "relay", "correlator", "n=32", "rate_mbit_s", format_fixed(study.rate_mbit_s, 3), "Mbit/s", RESULT_CALCULATED,
    ))
    rows.append(_row(
        "relay", "volume_24h", "", "volume_gb", _fmt_gb(study.volume_24h_gb), "GB", RESULT_CALCULATED,
    ))
    rows.append(_row(
        "relay", "volume_night", "hours=354", "volume_gb", _fmt_gb(study.volume_night_gb), "GB", RESULT_CALCULATED,
    ))
    rows.append(_row(
        "relay", "night_days", "", "days", format_fixed(study.night_days, 2), "d", RESULT_CALCULATED,
    ))
    for row in study.bursts:
        key = f"duty={format_fixed(row.duty, 2)}"
        rows.append(_row("relay", "burst", key, "rate_mbit_s", _fmt_rate(row.burst_mbit_s), "Mbit/s", RESULT_CALCULATED))
        rows.append(_row("relay", "multiplier", key, "factor", _fmt_rate(row.multiplier), "1", RESULT_CALCULATED))
        rows.append(_row("relay", "ratio_8mbit_s", key, "ratio", _fmt_rate(row.ratio_farside), "1", RESULT_CALCULATED))
        rows.append(_row("relay", "ratio_43mbit_s", key, "ratio", _fmt_rate(row.ratio_dex), "1", RESULT_CALCULATED))
        rows.append(_row("relay", "duty_class", key, "label", row.duty_label, "text", row.duty_class))
    for row in study.buffers:
        key = f"outage_h={format_fixed(row.outage_h, 0)}"
        rows.append(_row("relay", "buffer", key, "volume_gb", _fmt_gb(row.volume_gb), "GB", RESULT_CALCULATED))
    for row in study.gaps:
        key = f"period_h={format_fixed(row.period_h, 0)};duty={format_fixed(row.duty, 2)}"
        rows.append(_row("relay", "gap", key, "hours", _fmt_h(row.gap_h), "h", RESULT_CALCULATED))
        rows.append(_row("relay", "gap_buffer", key, "volume_gb", _fmt_gb(row.buffer_gb), "GB", RESULT_CALCULATED))
    rows.append(_row(
        "input", "farside_link", "", "rate_mbit_s", format_fixed(FARSIDE_LINK_MBIT_S, 0), "Mbit/s", RESULT_PUBLISHED,
    ))
    rows.append(_row(
        "input", "dex_return", "", "rate_mbit_s", format_fixed(DEX_RETURN_MBIT_S, 0), "Mbit/s", RESULT_PUBLISHED,
    ))
    rows.append(_row(
        "input", "dex_location_horizontal", "", "accuracy_m", format_fixed(0.30, 2), "m", RESULT_PUBLISHED,
    ))
    rows.append(_row(
        "input", "dex_location_planarity", "", "accuracy_m", format_fixed(0.19, 2), "m", RESULT_PUBLISHED,
    ))
    rows.append(_row(
        "input", "dec009_sigma_low", "", "sigma_m", format_fixed(0.05, 2), "m", RESULT_PLANNING,
    ))
    rows.append(_row(
        "input", "dec009_sigma_high", "", "sigma_m", format_fixed(0.20, 2), "m", RESULT_PLANNING,
    ))
    return tuple(rows)


def render_csv(study: Study) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(CSV_HEADERS)
    for row in csv_rows(study):
        if len(row) != len(CSV_HEADERS):
            raise RuntimeError("CSV row width does not match the header")
        writer.writerow(row)
    return buffer.getvalue()


def _md_row(cells: Sequence[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def _table(headers: Sequence[str], body: Sequence[Sequence[str]]) -> str:
    lines = [_md_row(headers), _md_row(["---"] * len(headers))]
    lines.extend(_md_row(row) for row in body)
    return "\n".join(lines)


def _deployer_label(mode: str) -> str:
    if mode == "per_cluster":
        return "1 per cluster"
    if mode == "shared":
        return "1 shared"
    raise ValueError("deployer_mode must be per_cluster or shared")


def render_markdown(study: Study) -> str:
    low = format_fixed(study.battery_low_kg, 1)
    high = format_fixed(study.battery_high_kg, 1)
    delta = ROVER_REFERENCE_KG - ROVER_ALTERNATIVE_KG
    delta_total = delta * (1.0 + MARGIN_FRACTION)
    geometry = study.traverse
    lines = [
        "# P32 cargo delivery, surface placement, and far-side relay (v1)",
        "",
        "Calculated quantities use `sim.delivery_relay`. "
        "Battery mass, the correlator rate, the 24 h volume, and the coordinates come from "
        "`sim.pathfinder_ref`. The 354 h night comes from `sim.night_power_sizing`. "
        "Radial fiber length and mass come from `sim.halo_link`. "
        "No mass, traverse time, or contact duty in this file is measured. "
        "A planning estimate is not a published result. "
        "Lander capacities are targets or requirements, not measured flight performance. "
        "Starship lunar cargo performance is not demonstrated in the sources reviewed.",
        "",
        "## Delivered mass",
        "",
        (
            "P32 lines (one cluster). The low and high battery masses are "
            f"`li_ion_mass_kg({format_fixed(BATTERY_LOW_W, 0)})` = {_fmt_kg(study.battery_low_kg)} kg and "
            f"`li_ion_mass_kg({format_fixed(BATTERY_HIGH_W, 0)})` = {_fmt_kg(study.battery_high_kg)} kg (calculated). "
            f"At one decimal place those are {low} kg and {high} kg, the DEC-005 values. "
            f"Antennas are {N_ELEMENTS} x {format_fixed(ANTENNA_UNIT_KG, 1)} kg = {format_fixed(study.antenna_kg, 1)} kg "
            "(calculated from the published DEX crossed-dipole unit mass 1.9 kg; a stand-in, the P32 antenna is not designed). "
            f"Halo radial fiber is {N_HALO} x {format_fixed(HALO_RADIUS_M, 0)} m = {format_fixed(study.fiber_km, 3)} km "
            f"x {format_fixed(FIBER_KG_PER_KM, 1)} kg/km = {format_fixed(study.fiber_kg, 1)} kg "
            "(calculated from the published planning estimate of about 4 kg/km, DEC-006). "
            "Core wiring mass: not found in the sources reviewed, and it is left out of the sum. "
            f"The reference rover is {format_fixed(ROVER_REFERENCE_KG, 0)} kg "
            "(published FARSIDE deployment rover, adopted as a stand-in). "
            f"The alternative reference is {format_fixed(ROVER_ALTERNATIVE_KG, 1)} kg "
            f"(published DEX CDF rover, including the {format_fixed(ROVER_ARM_KG, 1)} kg arm). "
            "The alternative is not in the sum. "
            "Relay-terminal mass: not found in the sources reviewed, and it is left out of the sum. "
            "Solar array, power conditioning, electronics, correlator, and thermal hardware mass: "
            "not found in the sources reviewed. They are carried as one unsourced allowance, "
            "0 kg (excluded, planning estimate, not a measured zero) or 500 kg (planning estimate, unsourced sensitivity). "
            "The structural/packaging margin is 20% of the sum of the included lines (planning estimate). "
            "The margin kilograms are that rate times the subtotal (calculated)."
        ),
        "",
        _table(
            ("Line", "Mass (kg)", "In the reference sum", "Label"),
            (
                ("Night battery, low, 40 W", _fmt_kg(study.battery_low_kg), "yes, low cases", "calculated"),
                ("Night battery, low, DEC-005 rounding", low, "shown as the one-decimal check", "calculated"),
                ("Night battery, high, 350 W", _fmt_kg(study.battery_high_kg), "yes, high cases", "calculated"),
                ("Night battery, high, DEC-005 rounding", high, "shown as the one-decimal check", "calculated"),
                ("Antenna units, 32 x 1.9 kg", _fmt_kg(study.antenna_kg), "yes", "calculated"),
                ("Halo radial fiber, 4.000 km", format_fixed(study.fiber_kg, 1), "yes", "calculated"),
                ("Rover, FARSIDE reference, stand-in", format_fixed(ROVER_REFERENCE_KG, 1), "yes", "published"),
                ("Rover, DEX alternative, including arm, stand-in", format_fixed(ROVER_ALTERNATIVE_KG, 1), "no", "published"),
                ("DEX arm, already inside 393.4 kg", format_fixed(ROVER_ARM_KG, 1), "no", "published"),
                ("Relay terminal", NOT_FOUND, "no", "not found in the sources reviewed"),
                ("Core wiring", NOT_FOUND, "no", "not found in the sources reviewed"),
                ("Solar, power, electronics, correlator, thermal", NOT_FOUND, "no; see allowance", "not found in the sources reviewed"),
                ("Allowance, excluded", _fmt_kg(0.0), "yes, as zero", "planning estimate"),
                ("Allowance, sensitivity", _fmt_kg(500.0), "yes, sensitivity cases", "planning estimate"),
            ),
        ),
        "",
        (
            f"Replacing the {format_fixed(ROVER_REFERENCE_KG, 0)} kg reference with the "
            f"{format_fixed(ROVER_ALTERNATIVE_KG, 1)} kg alternative lowers the subtotal by "
            f"{format_fixed(delta, 1)} kg and the margined total by {format_fixed(delta_total, 2)} kg (calculated). "
            "That substitution is not the reference case."
        ),
        "",
        _table(
            ("Battery", "Power (W)", "Allowance (kg)", "Subtotal (kg)", "Margin (kg)", "Total (kg)"),
            tuple(
                (
                    case.battery_name,
                    format_fixed(case.power_w, 0),
                    _fmt_kg(case.allowance_kg),
                    _fmt_kg(case.subtotal_kg),
                    _fmt_kg(case.margin_kg),
                    _fmt_kg(case.total_kg),
                )
                for case in study.cases
            ),
        ),
        "",
        (
            "Cargo fraction is the margined total divided by the lander capacity "
            "(calculated). 10 t and 50 t are planning-estimate cases. "
            "12 t and 15 t are the published NASA preliminary design requirement range for large cargo landers. "
            "100 t is the published SpaceX target: Starship Users Guide Revision 1.0, March 2020, Table 3, "
            "lunar surface 100+ t with propellant transfer, and the Moon page statement of up to 100 tons "
            "directly to the lunar surface. None of these is a measured flight performance. "
            "Landings are the ceiling of the fraction."
        ),
        "",
        _table(
            (
                "Battery",
                "Allowance (kg)",
                "Capacity (t)",
                "Capacity label",
                "Fraction",
                "Landings",
            ),
            tuple(
                (
                    row.battery_name,
                    _fmt_kg(row.allowance_kg),
                    format_fixed(row.capacity_t, 0),
                    row.capacity_label,
                    _fmt_frac(row.fraction),
                    str(row.landings),
                )
                for row in study.fractions
            ),
        ),
        "",
        "## Scaling",
        "",
        (
            "10x and 100x mean that many modular P32 clusters, not one redesigned array. "
            "Battery, antennas, radial fiber, and the allowance scale linearly (calculated). "
            "Deployers are counted as 1 per cluster (planning estimate) and, separately, as 1 shared deployer. "
            "The rover mass in both counts is the 420 kg published reference. "
            "The 20% margin is applied after that sum (planning estimate; kilogram margin calculated). "
            "The fraction and the landing count use the 100 t published target. "
            "The landing count is calculated. It is not a published flight result."
        ),
        "",
        _table(
            (
                "Clusters",
                "Battery",
                "Allowance (kg)",
                "Deployer",
                "Subtotal (kg)",
                "Margin (kg)",
                "Total (kg)",
                "Fraction of 100 t",
                "100 t landings",
            ),
            tuple(
                (
                    str(row.n_clusters),
                    row.battery_name,
                    _fmt_kg(row.allowance_kg),
                    _deployer_label(row.deployer_mode),
                    _fmt_kg(row.subtotal_kg),
                    _fmt_kg(row.margin_kg),
                    _fmt_kg(row.total_kg),
                    _fmt_frac(row.fraction_100t),
                    str(row.landings_100t),
                )
                for row in study.scales
            ),
        ),
        "",
        "## Surface placement",
        "",
        (
            "Four placement options. Alignment with the DEC-009 core placement tolerance, "
            "0.05 m to 0.20 m (planning estimate), is qualitative. "
            "Traverse speed does not determine placement accuracy. "
            "No measured rover placement accuracy was found in the sources reviewed. "
            "DEX requires location accuracy <= 30 cm and <= 19 cm deviation from planarity "
            "per antenna for the power-spectrum cases (published)."
        ),
        "",
        _table(
            (
                "Option",
                "What it does",
                "500 m ring",
                "DEC-009 0.05-0.20 m core tolerance",
                "Role",
            ),
            (
                (
                    "(a) utility rover",
                    "Deploys wired 6x4 core strips or tethers and carries the 8 halo units to the 500 m ring",
                    "yes, by driving (planning estimate)",
                    "A separate requirement. Not measured. Precedent: FARSIDE unreels tethers; DEX places sub-arrays with an arm (published)",
                    "recommended baseline",
                ),
                (
                    "(b) lander crane or arm",
                    "Places hardware from the lander",
                    "reach to 500 m: not found in the sources reviewed; treated as unable to reach the ring",
                    "Core only, and only if the arm can meet the tolerance. Reach: not found in the sources reviewed",
                    "alternative, core only",
                ),
                (
                    "(c) ballistic or hopper drop",
                    "Drops the halo units",
                    "a drop is not a placement to a tolerance",
                    "Cannot guarantee 0.05-0.20 m. Hopper landing accuracy: not found in the sources reviewed",
                    "not the baseline",
                ),
                (
                    "(d) ISRU deposition",
                    "Manufactures the array on the surface",
                    "deferred",
                    "Deferred per DEC-001. FarView ISRU manufacturing rovers (published; Polidan et al. 2024)",
                    "deferred",
                ),
            ),
        ),
        "",
        (
            "Geometry uses the lander at the core center (0, 0), "
            "`grid_coordinates(6, 4, 17.0)`, and `halo_coordinates(8, 500.0)` (planning-estimate layout, DEC-005). "
            "The core path is a boustrophedon along the grid edges: "
            f"4 x 85 m + 3 x 17 m = {_fmt_m3(geometry.serpentine_m)} m (calculated). "
            f"Center to a corner is sqrt(42.5^2 + 25.5^2) = {_fmt_m6(geometry.corner_m)} m (calculated). "
            "The core round trip is center to the start corner, along the serpentine, and straight back "
            f"from the end corner: 2 x {_fmt_m6(geometry.corner_m)} + {_fmt_m3(geometry.serpentine_m)} = "
            f"{_fmt_m6(geometry.core_round_trip_m)} m (calculated). "
            "A core-only return along the deployed rows retraces the serpentine and is "
            f"{_fmt_m6(geometry.core_return_along_rows_m)} m (calculated). It is not the baseline. "
            f"The halo chord is 2 x 500 x sin(pi/8) = {_fmt_m6(geometry.chord_m)} m (calculated). "
            "The open tour carries all 8 units: center to the first halo, 7 chords, and back from the last halo, "
            f"1000 + 7 x {_fmt_m6(geometry.chord_m)} = {_fmt_m6(geometry.halo_open_m)} m (calculated). "
            "The closed tour is the same radial out-and-back plus 8 chords, "
            f"{_fmt_m6(geometry.halo_closed_m)} m (calculated). "
            f"One-at-a-time radial round trips are 8 x 2 x 500 = {_fmt_m3(geometry.halo_radial_m)} m (calculated). "
            "The serpentine ends at a corner. The transit is the straight line from that corner to the nearest halo unit, "
            f"{_fmt_m6(geometry.transit_m)} m (calculated), and the baseline counts it in both directions. "
            "The baseline rover round trip is the core round trip plus twice that transit plus the open tour, "
            f"{_fmt_m6(geometry.baseline_m)} m (calculated). "
            "Terrain and obstacles are not modeled."
        ),
        "",
        _table(
            ("Quantity", "Distance (m)", "Label"),
            (
                ("Core serpentine", _fmt_m3(geometry.serpentine_m), "calculated"),
                ("Center to corner", _fmt_m6(geometry.corner_m), "calculated"),
                ("Core round trip", _fmt_m6(geometry.core_round_trip_m), "calculated"),
                ("Core return along deployed rows", _fmt_m6(geometry.core_return_along_rows_m), "calculated"),
                ("Halo chord", _fmt_m6(geometry.chord_m), "calculated"),
                ("Halo open tour", _fmt_m6(geometry.halo_open_m), "calculated"),
                ("Halo closed tour", _fmt_m6(geometry.halo_closed_m), "calculated"),
                ("Halo radial round trips", _fmt_m3(geometry.halo_radial_m), "calculated"),
                ("Corner to nearest halo", _fmt_m6(geometry.transit_m), "calculated"),
                ("Baseline round trip", _fmt_m6(geometry.baseline_m), "calculated"),
            ),
        ),
        "",
        (
            "FARSIDE teleoperated driving collects images every 5 m, taking about 3-4 minutes of driving "
            "plus the imaging and confirmation cycle, roughly every 7 minutes; 1 hour is allowed per antenna node; "
            "one lunar day per petal; the total rover traverse is about 45 km (published; Burns et al. 2019). "
            "The implied average speeds below are calculated from those published figures. "
            f"Placement stops are {format_fixed(PLACEMENT_HOURS_PER_ELEMENT, 0)} h x {N_ELEMENTS} elements = "
            f"{_fmt_h(study.stop_hours)} h (calculated from the published 1 h per node allowance). "
            "That allowance is for one P32. It is not scaled to 10 or 100 clusters in this study. "
            f"The lunar day used as the denominator is {format_fixed(NIGHT_HOURS_EQUATORIAL, 0)} h "
            "(published equatorial night; planning estimate for this deployment window)."
        ),
        "",
        _table(
            ("Cadence", "Speed (m/s)", "Label"),
            tuple(
                (speed.label, _fmt_speed(speed.speed_m_s), speed.result_class)
                for speed in study.speeds
            ),
        ),
        "",
        _table(
            (
                "Path",
                "Speed (m/s)",
                "Speed label",
                "Hours",
                "Fraction of 354 h",
            ),
            tuple(
                (
                    row.path,
                    _fmt_speed(row.speed_m_s),
                    row.speed_class,
                    _fmt_h(row.hours),
                    _fmt_frac(row.lunar_fraction),
                )
                for row in study.timing
            ),
        ),
        "",
        (
            "Baseline traverse plus the 32 h placement allowance (calculated). "
            "The stop time is added only to the baseline. "
            "Traverse speed still does not set placement accuracy."
        ),
        "",
        _table(
            (
                "Speed (m/s)",
                "Traverse (h)",
                "Stops (h)",
                "Total (h)",
                "Fraction of 354 h",
            ),
            tuple(
                (
                    _fmt_speed(row.speed_m_s),
                    _fmt_h(row.hours),
                    _fmt_h(row.stop_hours),
                    _fmt_h(row.total_hours),
                    _fmt_frac(row.total_lunar_fraction),
                )
                for row in study.timing
                if row.path == "baseline"
            ),
        ),
        "",
        "## Orbital relay",
        "",
        (
            f"P32 correlator output is {format_fixed(study.rate_mbit_s, 3)} Mbit/s "
            "(calculated; `correlator_mbit_s(32)`). "
            f"Volume is {_fmt_gb(study.volume_24h_gb)} GB per 24 h "
            "(calculated; `gb_per_24h(32)`; GB = 1e9 bytes) and "
            f"{_fmt_gb(study.volume_night_gb)} GB per {format_fixed(NIGHT_HOURS_EQUATORIAL, 0)} h "
            f"(calculated). {format_fixed(NIGHT_HOURS_EQUATORIAL, 0)} h = {format_fixed(study.night_days, 2)} Earth days "
            "(calculated). DEC-001 quotes about 14.77 days. "
            "Burst rate is the continuous rate divided by the contact duty cycle (calculated)."
        ),
        "",
        _table(
            (
                "Duty",
                "Duty label",
                "Burst (Mbit/s)",
                "Multiplier",
                "Burst / 8 Mbit/s",
                "Burst / 43 Mbit/s",
            ),
            tuple(
                (
                    format_fixed(row.duty, 2),
                    row.duty_label,
                    _fmt_rate(row.burst_mbit_s),
                    _fmt_rate(row.multiplier),
                    _fmt_rate(row.ratio_farside),
                    _fmt_rate(row.ratio_dex),
                )
                for row in study.bursts
            ),
        ),
        "",
        (
            "8 Mbit/s is the published FARSIDE RF link. 43 Mbit/s is the published DEX CDF Ka-band return. "
            "The ratios are calculated. Duty 0.85 is the published FARSIDE Gateway visibility, "
            "not a measured contact duty for Queqiao, Queqiao-2, Lunar Pathfinder, or a polar orbiter. "
            "Contact duty for a far-side equatorial site from Lunar Pathfinder or a polar orbiter: "
            "not found in the sources reviewed. "
            "Duties 0.80, 0.15, 0.10, and 0.05 are planning estimates. "
            "Duty 1.00 is a continuous reference, not a published contact fraction."
        ),
        "",
        (
            "Stored volume during an outage is the correlator rate times the outage (calculated). "
            "FARSIDE provides 192 GB of storage, about 3 days at its full rate (published). "
            "That statement is about the FARSIDE rate. It is not a P32 measurement."
        ),
        "",
        _table(
            ("Outage (h)", "Buffer (GB)", "Label"),
            tuple(
                (format_fixed(row.outage_h, 0), _fmt_gb(row.volume_gb), "calculated")
                for row in study.buffers
            ),
        ),
        "",
        (
            "For periodic contact with period P and duty d, the gap is (1 - d) x P (calculated). "
            "P = 10 h is the published Lunar Pathfinder period. "
            "P = 24 h is the published Queqiao-2 period. "
            "The duties applied to those periods are the cases above. "
            "Where the duty is not the published Gateway 85% figure, it is a planning estimate. "
            "Applying 0.85 to these periods is a sensitivity case, not a published duty for that orbit."
        ),
        "",
        _table(
            ("Period (h)", "Duty", "Gap (h)", "Buffer (GB)", "Label"),
            tuple(
                (
                    format_fixed(row.period_h, 0),
                    format_fixed(row.duty, 2),
                    _fmt_h(row.gap_h),
                    _fmt_gb(row.buffer_gb),
                    "calculated",
                )
                for row in study.gaps
            ),
        ),
        "",
        (
            "Architectures, not sized as hardware masses. "
            "(1) An Earth-Moon L2 halo relay (Queqiao, about 65,000 km beyond the Moon; published) "
            "or a 24 h elliptical frozen orbit (Queqiao-2; published). "
            "Lunar Pathfinder uses an elliptical lunar frozen orbit, perilune 673.4 km, apolune 7331.8 km, "
            "inclination 46.8 deg, period 10 h, store-and-forward, S-band to lunar assets and X-band to Earth (published). "
            "(2) A single low polar lunar orbiter, low contact duty (planning estimate 5-15%). "
            "(3) Carrier: Ka-band versus optical. "
            "DEX CDF states a Ka-band forward link of 8 Mbit/s and a return of 43 Mbit/s (published). "
            "FarView states that the full observatory data volume will likely require a dedicated optical link to Earth (published). "
            "ITU-R RA.479-5 (2003) recommends that radiocommunication in the shielded zone of the Moon be limited "
            "to 2000-3000 MHz, and that an alternative band at least 1 GHz wide be identified for time-coordinated "
            "operation between radio astronomy and lunar communication systems. "
            "Annex 1 states that the frequencies most acceptable to radio astronomers for transmissions on the Moon "
            "are the higher ones, the range above 25 GHz, with caveats on molecular lines. "
            "Optical links are not addressed in RA.479-5 in the text reviewed. "
            "Any RF relay transmitting during science observing must respect the shielded-zone guidance and "
            "time-coordinated windows. The DEC-007 element emissions budget applies to the relay terminal electronics."
        ),
        "",
    ]
    return "\n".join(lines) + "\n"


def prepare_output_dir(output_dir: str | Path) -> Path:
    if isinstance(output_dir, bool) or not isinstance(output_dir, (str, Path)):
        raise ValueError("output-dir must be a path")
    if isinstance(output_dir, str) and output_dir.strip() == "":
        raise ValueError("output-dir must be a non-empty path")
    directory = Path(output_dir)
    if directory.exists() and not directory.is_dir():
        raise ValueError(f"output-dir is not a directory: {directory}")
    parent = directory.parent
    if parent != directory and parent.exists() and not parent.is_dir():
        raise ValueError(f"output-dir is not a directory: {directory}")
    return directory


def write_results(output_dir: str | Path, study: Study | None = None) -> tuple[Path, Path]:
    directory = prepare_output_dir(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    if not directory.is_dir():
        raise ValueError(f"output-dir is not a directory: {directory}")
    result = study if study is not None else evaluate_study()
    csv_path = directory / CSV_NAME
    md_path = directory / MD_NAME
    csv_path.write_text(render_csv(result), encoding="utf-8", newline="\n")
    md_path.write_text(render_markdown(result), encoding="utf-8", newline="\n")
    return csv_path, md_path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python3 -m sim.delivery_relay",
        description=(
            "Write the P32 cargo, placement, and far-side relay tables. "
            "Planning estimates are labeled and are not published results."
        ),
    )
    parser.add_argument(
        "--output-dir",
        default="results",
        help="Directory for delivery_relay_v1.csv and delivery_relay_v1.md. Default: results.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        csv_path, md_path = write_results(args.output_dir)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    sys.stdout.write(f"{csv_path}\n{md_path}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
