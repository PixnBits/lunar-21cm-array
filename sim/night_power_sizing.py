"""Size lunar-night energy storage and radioisotope power.

Formulas (calculated):

- Night energy delivered: E = P_night * t_night.
- Storage mass: m = E / (e * f_usable * eta_discharge),
  where e is specific energy in Wh/kg. Nameplate mass uses f_usable = 1
  and eta_discharge = 1.
- Radioisotope unit count: n = ceil(P_night / P_unit). An exact multiple
  returns that count. Zero power returns 0.
- Radioisotope mass: m = n * m_unit.

DEFAULT_LOADS_W are illustrative planning estimates. They are not a
pathfinder power budget. Photovoltaic arrays, structure, thermal hardware,
and cabling are excluded.
"""

from __future__ import annotations

import argparse
import math
import sys
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP
from typing import Sequence

# Published equatorial lunar night, NASA BRACES-TP FY24 review.
NIGHT_HOURS_EQUATORIAL = 354.0

# Published state-of-the-art packaged Li-ion battery system, BRACES-TP.
LI_ION_SOA_WH_PER_KG = 160.0

# Calculated pack basis from published LuSEE-Night figures, 7160 Wh / 50 kg
# (Saliwanchik et al., arXiv:2407.07173).
LUSEE_PACK_WH_PER_KG = 7160.0 / 50.0

# BRACES-TP states a minimum RFC system specific energy of 320 Wh/kg in
# the 10 kW equatorial comparison. It is not a demonstrated system and
# not the project target (KPP threshold 600 Wh/kg, goal 850 Wh/kg).
# The review's system scale is 2-10 kW. Applying 320 Wh/kg linearly to
# the 20-500 W illustrative loads is optimistic: balance-of-plant mass
# does not scale linearly downward.
RFC_MIN_WH_PER_KG = 320.0

# BRACES-TP reports 814 Wh/kg to date, verified by Analysis, from a
# lunar-equator URFC trade that includes round-trip efficiency and
# parasitics. The footnote does not state that this value was computed
# at exactly 10 kW. It is a kW-scale analysis result (the review's 2-10 kW
# system scale and 10 kW comparison case). Applying 814 Wh/kg linearly to
# the 20-500 W illustrative loads is optimistic: balance-of-plant mass
# does not scale linearly downward.
URFC_ANALYSIS_WH_PER_KG = 814.0

# Published LuSEE-Night concept of operations keeps at least 30% state of
# charge, so the usable fraction is 0.70 (Saliwanchik et al., arXiv:2407.07173).
LUSEE_USABLE_FRACTION = 0.70

# Published LuSEE-Night model assumption (Saliwanchik et al., arXiv:2407.07173).
LUSEE_DISCHARGE_EFFICIENCY = 0.95

# Published MMRTG electric power, NASA MMRTG fact sheet.
# Beginning of life, and end of design life (17 years).
MMRTG_BOL_W = 110.0
MMRTG_EOL_W = 72.0

# Published MMRTG mass, about 45 kg, NASA MMRTG fact sheet.
MMRTG_MASS_KG = 45.0

# Illustrative planning estimates spanning published reference night loads.
# Not a pathfinder power budget.
DEFAULT_LOADS_W = (20.0, 50.0, 100.0, 500.0)


def _finite_float(name: str, value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite real number")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{name} must be a finite real number")
    return number


def _require_positive(name: str, value: object) -> float:
    number = _finite_float(name, value)
    if number <= 0.0:
        raise ValueError(f"{name} must be positive")
    return number


def _require_non_negative(name: str, value: object) -> float:
    number = _finite_float(name, value)
    if number < 0.0:
        raise ValueError(f"{name} must be greater than or equal to zero")
    return number


def _require_unit_interval(name: str, value: object) -> float:
    number = _finite_float(name, value)
    if number <= 0.0 or number > 1.0:
        raise ValueError(f"{name} must be in the interval (0, 1]")
    return number


def night_energy_wh(power_w: float, night_hours: float) -> float:
    """Return night energy E = P_night * t_night, in Wh (calculated)."""
    power = _require_positive("power_w", power_w)
    hours = _require_positive("night_hours", night_hours)
    return power * hours


def storage_mass_kg(
    power_w: float,
    night_hours: float,
    specific_energy_wh_per_kg: float,
    usable_fraction: float = 1.0,
    discharge_efficiency: float = 1.0,
) -> float:
    """Return storage mass E / (e * f_usable * eta_discharge), in kg (calculated)."""
    energy = night_energy_wh(power_w, night_hours)
    specific = _require_positive("specific_energy_wh_per_kg", specific_energy_wh_per_kg)
    usable = _require_unit_interval("usable_fraction", usable_fraction)
    efficiency = _require_unit_interval("discharge_efficiency", discharge_efficiency)
    return energy / (specific * usable * efficiency)


def rtg_count(power_w: float, unit_power_w: float) -> int:
    """Return ceil(P_night / P_unit). Exact multiples return that count.

    Zero power returns 0. Negative power raises ValueError.
    """
    power = _require_non_negative("power_w", power_w)
    unit = _require_positive("unit_power_w", unit_power_w)
    if power == 0.0:
        return 0
    quotient = Decimal(str(power)) / Decimal(str(unit))
    return int(quotient.to_integral_value(rounding=ROUND_CEILING))


def rtg_mass_kg(power_w: float, unit_power_w: float, unit_mass_kg: float) -> float:
    """Return radioisotope mass n * m_unit, in kg (calculated)."""
    count = rtg_count(power_w, unit_power_w)
    mass = _require_positive("unit_mass_kg", unit_mass_kg)
    return count * mass


def _quantize(value: float, places: int) -> Decimal:
    quantum = Decimal(1).scaleb(-places)
    return Decimal(str(value)).quantize(quantum, rounding=ROUND_HALF_UP)


def _format_hours(hours: float) -> str:
    rounded = _quantize(hours, 1)
    if rounded == rounded.to_integral_value():
        return f"{int(rounded):,}"
    return f"{rounded:,.1f}"


def _format_specific(value: float) -> str:
    rounded = _quantize(value, 1)
    if rounded == rounded.to_integral_value():
        return str(int(rounded))
    return f"{rounded:.1f}"


def _format_load(power_w: float) -> str:
    rounded = _quantize(power_w, 1)
    if rounded == rounded.to_integral_value():
        return f"{int(rounded):,} W"
    return f"{rounded:,.1f} W"


def _format_wh(energy_wh: float) -> str:
    return f"{int(_quantize(energy_wh, 0)):,} Wh"


def _format_kg(mass_kg: float, *, whole_if_integral: bool) -> str:
    rounded = _quantize(mass_kg, 1)
    if whole_if_integral and rounded == rounded.to_integral_value():
        return f"{int(rounded):,} kg"
    return f"{rounded:,.1f} kg"


def _markdown_row(cells: Sequence[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def _sizing_cells(
    power_w: float,
    night_hours: float,
    usable_fraction: float,
    discharge_efficiency: float,
) -> tuple[str, ...]:
    energy = night_energy_wh(power_w, night_hours)
    li_ion_nameplate = storage_mass_kg(power_w, night_hours, LI_ION_SOA_WH_PER_KG)
    li_ion_usable = storage_mass_kg(
        power_w,
        night_hours,
        LI_ION_SOA_WH_PER_KG,
        usable_fraction=usable_fraction,
        discharge_efficiency=discharge_efficiency,
    )
    lusee_nameplate = storage_mass_kg(power_w, night_hours, LUSEE_PACK_WH_PER_KG)
    rfc_nameplate = storage_mass_kg(power_w, night_hours, RFC_MIN_WH_PER_KG)
    urfc_nameplate = storage_mass_kg(power_w, night_hours, URFC_ANALYSIS_WH_PER_KG)
    bol_count = rtg_count(power_w, MMRTG_BOL_W)
    eol_count = rtg_count(power_w, MMRTG_EOL_W)
    bol_mass = rtg_mass_kg(power_w, MMRTG_BOL_W, MMRTG_MASS_KG)
    eol_mass = rtg_mass_kg(power_w, MMRTG_EOL_W, MMRTG_MASS_KG)
    rtg = (
        f"{bol_count} / {_format_kg(bol_mass, whole_if_integral=True)}; "
        f"{eol_count} / {_format_kg(eol_mass, whole_if_integral=True)}"
    )
    return (
        _format_load(power_w),
        _format_wh(energy),
        _format_kg(li_ion_nameplate, whole_if_integral=False),
        _format_kg(li_ion_usable, whole_if_integral=False),
        _format_kg(lusee_nameplate, whole_if_integral=False),
        _format_kg(rfc_nameplate, whole_if_integral=False),
        _format_kg(urfc_nameplate, whole_if_integral=False),
        rtg,
    )


def format_markdown_table(
    loads_w: Sequence[float] = DEFAULT_LOADS_W,
    night_hours: float = NIGHT_HOURS_EQUATORIAL,
    usable_fraction: float = LUSEE_USABLE_FRACTION,
    discharge_efficiency: float = LUSEE_DISCHARGE_EFFICIENCY,
) -> str:
    """Return the Section 4 sizing table as Markdown.

    Masses are rounded half away from zero to 1 decimal place (calculated).
    Night energy is rounded the same way to 0 decimal places (calculated).
    """
    hours = _require_positive("night_hours", night_hours)
    usable = _require_unit_interval("usable_fraction", usable_fraction)
    efficiency = _require_unit_interval("discharge_efficiency", discharge_efficiency)
    if len(loads_w) == 0:
        raise ValueError("loads must include at least one night load")
    powers = tuple(_require_positive("power_w", load) for load in loads_w)

    li_ion = _format_specific(LI_ION_SOA_WH_PER_KG)
    headers = (
        "Night load (planning estimate)",
        f"Night energy, {_format_hours(hours)} h (calculated)",
        f"Li-ion {li_ion} Wh/kg, nameplate (calculated)",
        f"Li-ion {li_ion} Wh/kg, usable basis (calculated)",
        (
            "LuSEE-Night pack "
            f"{_format_specific(LUSEE_PACK_WH_PER_KG)} Wh/kg, nameplate (calculated)"
        ),
        f"RFC {_format_specific(RFC_MIN_WH_PER_KG)} Wh/kg, nameplate (calculated)",
        f"URFC {_format_specific(URFC_ANALYSIS_WH_PER_KG)} Wh/kg, nameplate (calculated)",
        "MMRTG units / mass, BOL; EOL (calculated)",
    )
    lines = [
        _markdown_row(headers),
        _markdown_row(("---",) * len(headers)),
    ]
    for power in powers:
        lines.append(_markdown_row(_sizing_cells(power, hours, usable, efficiency)))
    return "\n".join(lines)


def _parse_positive(text: str) -> float:
    try:
        value = float(text)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"value must be a positive finite number, got {text!r}"
        ) from exc
    if not math.isfinite(value) or value <= 0.0:
        raise argparse.ArgumentTypeError(
            f"value must be a positive finite number, got {text!r}"
        )
    return value


def _parse_unit_interval(text: str) -> float:
    try:
        value = float(text)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"value must be a finite number in (0, 1], got {text!r}"
        ) from exc
    if not math.isfinite(value) or value <= 0.0 or value > 1.0:
        raise argparse.ArgumentTypeError(f"value must be in (0, 1], got {text!r}")
    return value


def _parse_loads(text: str) -> tuple[float, ...]:
    parts = [part.strip() for part in text.split(",")]
    if not parts or any(part == "" for part in parts):
        raise argparse.ArgumentTypeError(
            "loads must be comma-separated positive watts, for example 20,50,100,500"
        )
    loads: list[float] = []
    for part in parts:
        try:
            value = float(part)
        except ValueError as exc:
            raise argparse.ArgumentTypeError(
                f"each load must be a positive number of watts, got {part!r}"
            ) from exc
        if not math.isfinite(value) or value <= 0.0:
            raise argparse.ArgumentTypeError(
                f"each load must be positive watts, got {part!r}"
            )
        loads.append(value)
    return tuple(loads)


def build_parser() -> argparse.ArgumentParser:
    night_default = _format_hours(NIGHT_HOURS_EQUATORIAL)
    loads_default = ",".join(
        str(int(load)) if float(load).is_integer() else format(load, ".6g")
        for load in DEFAULT_LOADS_W
    )
    usable_default = f"{LUSEE_USABLE_FRACTION:.2f}"
    discharge_default = f"{LUSEE_DISCHARGE_EFFICIENCY:.2f}"
    parser = argparse.ArgumentParser(
        prog="python3 -m sim.night_power_sizing",
        description=(
            "Print lunar-night storage mass and MMRTG count (calculated). "
            "Default loads are illustrative planning estimates, not a "
            "pathfinder power budget."
        ),
    )
    parser.add_argument(
        "--night-hours",
        type=_parse_positive,
        default=NIGHT_HOURS_EQUATORIAL,
        help=(
            "Night duration in hours. "
            f"Default: {night_default} (published equatorial lunar night, BRACES-TP). "
            "Must be positive."
        ),
    )
    parser.add_argument(
        "--loads",
        type=_parse_loads,
        default=DEFAULT_LOADS_W,
        metavar="WATTS",
        help=(
            "Comma-separated night loads in watts. "
            f"Default: {loads_default} (illustrative planning estimates). "
            "Each value must be positive."
        ),
    )
    parser.add_argument(
        "--usable-fraction",
        type=_parse_unit_interval,
        default=LUSEE_USABLE_FRACTION,
        help=(
            "Usable fraction of nameplate storage capacity, in (0, 1]. "
            f"Default: {usable_default} (published LuSEE-Night concept of operations: "
            "30%% minimum state of charge). "
            "Applies only to the usable-basis column."
        ),
    )
    parser.add_argument(
        "--discharge-efficiency",
        type=_parse_unit_interval,
        default=LUSEE_DISCHARGE_EFFICIENCY,
        help=(
            "Discharge efficiency, in (0, 1]. "
            f"Default: {discharge_default} (published LuSEE-Night model assumption). "
            "Applies only to the usable-basis column."
        ),
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        table = format_markdown_table(
            args.loads,
            night_hours=args.night_hours,
            usable_fraction=args.usable_fraction,
            discharge_efficiency=args.discharge_efficiency,
        )
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    sys.stdout.write(table)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
