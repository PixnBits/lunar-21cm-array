"""Element self-interference emissions and shielding budget.

Reference levels are published limits, not measurements of project hardware.
Calculated outputs use the formulas in this module. The pathfinder reference
supplies the sky-temperature law, A_eff, spacing, channel width, and the
integration times.
"""

from __future__ import annotations

import argparse
import csv
import io
import math
import sys
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Sequence

from sim.pathfinder_ref import (
    A_EFF_M2,
    B_PS_HZ,
    BAND_HI_MHZ,
    BAND_LO_MHZ,
    CONFIGURATIONS,
    DUMP_S,
    GLOBAL_B_HZ,
    KB_J_PER_K,
    NCHAN,
    SPACING_M,
    T_INT_S,
    Z_EVAL,
    Configuration,
    format_fixed,
    grid_coordinates,
    halo_coordinates,
    max_baseline_m,
    observed_frequency_hz,
    radiometer_noise_mk,
    system_temperature_k,
    wavelength_m,
)

# 15 mK. Published; Bassett et al. 2020, driven by DAPPER.
T_LIMIT_K = 15e-3
# Published approximate galaxy temperature and the stated offset of RFI above it.
BASSETT_GALAXY_K = 75_000.0
BASSETT_RFI_ABOVE_DB = 10.0

# Free-space impedance used for this budget.
ETA0_OHM = 376.730313668
DIPOLE_DIRECTIVITY = 1.64

# RE102 is measured at 1 m from the test-setup boundary (MIL-STD-461G 5.18.3.3).
RE102_DISTANCE_M = 1.0
# Planning estimate. The element's own electronics separation is not defined.
OWN_DISTANCE_M = 1.0
# Planning estimate: four orthogonal neighbors on a rectangular grid.
N_NEIGHBORS = 4

# Table II 6 dB bandwidths. At exactly 30 MHz the 100 kHz row is used.
RE102_BW_EDGE_HZ = 30.0e6
RE102_BW_LOW_HZ = 10.0e3
RE102_BW_HIGH_HZ = 100.0e3
RE102_FLAT_LO_HZ = 2.0e6
RE102_FLAT_HI_HZ = 100.0e6

CHANNEL_HZ = (BAND_HI_MHZ - BAND_LO_MHZ) * 1e6 / NCHAN

AREA_DIPOLE = "dipole_1p64"
AREA_PLANNING = "planning_30m2"
SUM_INCOHERENT = "incoherent"
SUM_COHERENT = "coherent"
ROLE_UPPER = "upper_bound_style"
ROLE_REFERENCE = "reference_coupling"
ROLE_NEAR = "reference_near_field"

CSV_NAME = "emissions_budget_v1.csv"
MD_NAME = "emissions_budget_v1.md"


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


def _require_positive_int(name: str, value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be a positive integer")
    if value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value


def _require_bool(name: str, value: object) -> bool:
    if not isinstance(value, bool):
        raise ValueError(f"{name} must be a bool")
    return value


def format_sig(value: float, digits: int = 6) -> str:
    """Scientific notation with a fixed number of significant figures."""
    count = _require_positive_int("digits", digits)
    number = _require_finite("value", value)
    if number == 0.0:
        return "0"
    sign = "-" if number < 0.0 else ""
    magnitude = abs(number)
    exponent = math.floor(math.log10(magnitude))
    mantissa = Decimal(str(magnitude)).scaleb(-exponent)
    quantum = Decimal(1).scaleb(-(count - 1))
    mantissa = mantissa.quantize(quantum, rounding=ROUND_HALF_UP)
    if mantissa >= Decimal(10):
        mantissa = (mantissa / Decimal(10)).quantize(quantum, rounding=ROUND_HALF_UP)
        exponent += 1
    if mantissa < Decimal(1):
        mantissa = (mantissa * Decimal(10)).quantize(quantum, rounding=ROUND_HALF_UP)
        exponent -= 1
    text = f"{mantissa:.{count - 1}f}"
    return f"{sign}{text}e{exponent}"


def format_db(value: float) -> str:
    return format_fixed(value, 3)


def format_mhz(nu_hz: float) -> str:
    return format_fixed(nu_hz / 1e6, 6)


def format_mk(temperature_k: float) -> str:
    return format_fixed(temperature_k * 1000.0, 3)


@dataclass(frozen=True)
class Integration:
    name: str
    bandwidth_hz: float
    integration_s: float
    chosen: bool

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or self.name.strip() == "":
            raise ValueError("name must be a non-empty string")
        _require_positive("bandwidth_hz", self.bandwidth_hz)
        _require_positive("integration_s", self.integration_s)
        _require_bool("chosen", self.chosen)


# B and t are planning estimates taken from the pathfinder reference.
# The chosen case is the 10 MHz, 1000 h integration used for that reference.
INTEGRATIONS: tuple[Integration, ...] = (
    Integration("10MHz_1000h", B_PS_HZ, T_INT_S, True),
    Integration("12kHz_1000h", CHANNEL_HZ, T_INT_S, False),
    Integration("12kHz_60s", CHANNEL_HZ, DUMP_S, False),
    Integration("1MHz_1000h", GLOBAL_B_HZ, T_INT_S, False),
)


@dataclass(frozen=True)
class EmitterLevel:
    name: str
    limit_dbuv_m: float

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or self.name.strip() == "":
            raise ValueError("name must be a non-empty string")
        _require_finite("limit_dbuv_m", self.limit_dbuv_m)


# Figure RE102-3, flat from 2 MHz to 100 MHz. Published, MIL-STD-461G.
EMITTERS: tuple[EmitterLevel, ...] = (
    EmitterLevel("fixed_wing_external_helicopter", 24.0),
    EmitterLevel("fixed_wing_internal_under_25m", 34.0),
    EmitterLevel("fixed_wing_internal_25m_or_more", 44.0),
)


@dataclass(frozen=True)
class Feedthrough:
    capacitance_nF: float
    il_1mhz_db: float
    il_10mhz_db: float
    il_100mhz_db: float

    def __post_init__(self) -> None:
        _require_positive("capacitance_nF", self.capacitance_nF)
        _require_finite("il_1mhz_db", self.il_1mhz_db)
        _require_finite("il_10mhz_db", self.il_10mhz_db)
        _require_finite("il_100mhz_db", self.il_100mhz_db)


# Minimum insertion loss, DC single-line feedthrough series. Published.
# The margin uses the 10 MHz column. 1 MHz is below 5 MHz and 100 MHz is above 50 MHz.
FEEDTHROUGHS: tuple[Feedthrough, ...] = (
    Feedthrough(10.0, 4.0, 21.0, 41.0),
    Feedthrough(47.0, 15.0, 34.0, 53.0),
    Feedthrough(100.0, 21.0, 40.0, 60.0),
    Feedthrough(470.0, 33.0, 52.0, 75.0),
    Feedthrough(1000.0, 40.0, 60.0, 80.0),
    Feedthrough(4700.0, 54.0, 74.0, 80.0),
)


@dataclass(frozen=True)
class DistanceCase:
    meters: float
    role: str

    def __post_init__(self) -> None:
        _require_positive("meters", self.meters)
        if not isinstance(self.role, str) or self.role.strip() == "":
            raise ValueError("role must be a non-empty string")


@dataclass(frozen=True)
class IntegrationLevel:
    integration: Integration
    temperature_k: float
    array_temperature_k: float


@dataclass(frozen=True)
class SpectrumPoint:
    nu_hz: float
    tsky_k: float
    lambda_m: float
    near_boundary_m: float
    criterion1_k: float
    sky_ratio_db: float
    levels: tuple[IntegrationLevel, ...]
    adopted_k: float
    binding: str
    b_meas_hz: float

    @property
    def chosen(self) -> IntegrationLevel:
        chosen = [level for level in self.levels if level.integration.chosen]
        if len(chosen) != 1:
            raise RuntimeError("exactly one integration must be chosen")
        return chosen[0]


@dataclass(frozen=True)
class BudgetRow:
    spectrum: SpectrumPoint
    emitter: EmitterLevel
    distance: DistanceCase
    near_field: bool
    e_1m_v_per_m: float
    e_v_per_m: float
    flux_w_m2: float
    area_name: str
    area_m2: float
    t_single_k: float
    n_emitters: int
    sum_mode: str
    sum_factor_db: float
    t_emitter_k: float
    coupling_role: str
    a_req_adopted_db: float
    a_req_criterion1_db: float
    a_req_by_integration_db: tuple[float, ...]
    remain_db: tuple[float, ...]


@dataclass(frozen=True)
class Study:
    bassett_db: float
    spectrum: tuple[SpectrumPoint, ...]
    rows: tuple[BudgetRow, ...]
    distances: tuple[DistanceCase, ...]
    emitter_counts: tuple[int, ...]
    array_n: int
    n_core: int
    b_max_m: float


def sky_temperature_k(nu_hz: float) -> float:
    """Tsky = 5000 K * (nu/50 MHz)^-2.5. Sky noise only."""
    return system_temperature_k(nu_hz)


def study_frequencies_hz() -> tuple[float, ...]:
    """5, 17, the z = 51 pathfinder frequency, and 50 MHz."""
    return (5.0e6, 17.0e6, observed_frequency_hz(Z_EVAL), 50.0e6)


def temperature_ratio_db(numerator_k: float, denominator_k: float) -> float:
    numerator = _require_positive("numerator_k", numerator_k)
    denominator = _require_positive("denominator_k", denominator_k)
    return 10.0 * math.log10(numerator / denominator)


def bassett_ratio_db(
    galaxy_k: float = BASSETT_GALAXY_K,
    above_db: float = BASSETT_RFI_ABOVE_DB,
    t_limit_k: float = T_LIMIT_K,
) -> float:
    """10 log10(T_galaxy * 10^(offset/10) / 15 mK). The published check is 77.0 dB."""
    galaxy = _require_positive("galaxy_k", galaxy_k)
    offset = _require_finite("above_db", above_db)
    limit = _require_positive("t_limit_k", t_limit_k)
    t_rfi = galaxy * 10.0 ** (offset / 10.0)
    return temperature_ratio_db(t_rfi, limit)


def criterion1_temperature_k(t_limit_k: float = T_LIMIT_K) -> float:
    return _require_positive("t_limit_k", t_limit_k)


def criterion2_temperature_k(
    tsky_k: float,
    bandwidth_hz: float,
    integration_s: float,
    n_elements: int = 1,
) -> float:
    """Tsky / sqrt(N B t), in kelvin. Per element when N = 1."""
    return (
        radiometer_noise_mk(tsky_k, n_elements, bandwidth_hz, integration_s) / 1000.0
    )


def adopted_temperature_k(criterion1_k: float, criterion2_k: float) -> float:
    """Stricter allowed temperature: the smaller of the two criteria."""
    first = _require_positive("criterion1_k", criterion1_k)
    second = _require_positive("criterion2_k", criterion2_k)
    return min(first, second)


def binding_name(criterion1_k: float, criterion2_k: float) -> str:
    first = _require_positive("criterion1_k", criterion1_k)
    second = _require_positive("criterion2_k", criterion2_k)
    if first < second:
        return "criterion_1"
    if second < first:
        return "criterion_2"
    return "equal"


def field_v_per_m(limit_dbuv_m: float) -> float:
    """E = 10^((L - 120) / 20), with L in dBµV/m."""
    limit = _require_finite("limit_dbuv_m", limit_dbuv_m)
    return 10.0 ** ((limit - 120.0) / 20.0)


def field_at_distance_v_per_m(e_1m_v_per_m: float, distance_m: float) -> float:
    """Far-field scaling E(d) = E(1 m) * 1 m / d. Not valid in the near field."""
    field = _require_finite("e_1m_v_per_m", e_1m_v_per_m)
    if field < 0.0:
        raise ValueError("e_1m_v_per_m must be >= 0")
    distance = _require_positive("distance_m", distance_m)
    return field * RE102_DISTANCE_M / distance


def near_field_boundary_m(nu_hz: float) -> float:
    """lambda / (2 pi)."""
    return wavelength_m(nu_hz) / (2.0 * math.pi)


def is_near_field(distance_m: float, nu_hz: float) -> bool:
    """True when d < lambda / (2 pi). Equality is not flagged."""
    distance = _require_positive("distance_m", distance_m)
    return distance < near_field_boundary_m(nu_hz)


def power_flux_w_m2(e_v_per_m: float, eta_ohm: float = ETA0_OHM) -> float:
    field = _require_finite("e_v_per_m", e_v_per_m)
    if field < 0.0:
        raise ValueError("e_v_per_m must be >= 0")
    eta = _require_positive("eta_ohm", eta_ohm)
    return field * field / eta


def dipole_collecting_area_m2(
    nu_hz: float,
    directivity: float = DIPOLE_DIRECTIVITY,
) -> float:
    """A = D lambda^2 / (4 pi). D = 1.64 is the directivity used for this budget."""
    gain = _require_positive("directivity", directivity)
    wave = wavelength_m(nu_hz)
    return gain * wave * wave / (4.0 * math.pi)


def received_power_w(flux_w_m2: float, area_m2: float) -> float:
    flux = _require_finite("flux_w_m2", flux_w_m2)
    if flux < 0.0:
        raise ValueError("flux_w_m2 must be >= 0")
    area = _require_positive("area_m2", area_m2)
    return flux * area


def equivalent_temperature_k(power_w: float, bandwidth_hz: float) -> float:
    """T = P / (k B). B is the bandwidth the power is referred to."""
    power = _require_finite("power_w", power_w)
    if power < 0.0:
        raise ValueError("power_w must be >= 0")
    bandwidth = _require_positive("bandwidth_hz", bandwidth_hz)
    return power / (KB_J_PER_K * bandwidth)


def require_re102_flat_band(nu_hz: float) -> float:
    """The three carried limits are the flat Figure RE102-3 levels from 2 to 100 MHz."""
    nu = _require_positive("nu_hz", nu_hz)
    if nu < RE102_FLAT_LO_HZ or nu > RE102_FLAT_HI_HZ:
        raise ValueError(
            "RE102 levels used here are the flat values from 2 MHz to 100 MHz"
        )
    return nu


def re102_bandwidth_hz(nu_hz: float) -> float:
    """MIL-STD-461G Table II 6 dB bandwidth.

    150 kHz-10 MHz and 10 MHz-30 MHz are both 10 kHz. 30 MHz-1 GHz is 100 kHz.
    The shared endpoint at 30 MHz is assigned to the 100 kHz row. Exactly 150 kHz
    is rejected: the adjacent Table II row has a different bandwidth.
    """
    nu = _require_positive("nu_hz", nu_hz)
    if 150.0e3 < nu < RE102_BW_EDGE_HZ:
        return RE102_BW_LOW_HZ
    if RE102_BW_EDGE_HZ <= nu <= 1.0e9:
        return RE102_BW_HIGH_HZ
    raise ValueError(
        "nu_hz is outside the Table II ranges applied here "
        "(above 150 kHz through 1 GHz)"
    )


def sum_factor(n_emitters: int, coherent: bool) -> float:
    """Incoherent temperatures add as N. Coherent fields add as N^2 in power."""
    count = _require_positive_int("n_emitters", n_emitters)
    mode = _require_bool("coherent", coherent)
    if mode:
        return float(count * count)
    return float(count)


def sum_factor_db(n_emitters: int, coherent: bool) -> float:
    count = _require_positive_int("n_emitters", n_emitters)
    mode = _require_bool("coherent", coherent)
    return (20.0 if mode else 10.0) * math.log10(count)


def summed_temperature_k(t_single_k: float, n_emitters: int, coherent: bool) -> float:
    base = _require_positive("t_single_k", t_single_k)
    return base * sum_factor(n_emitters, coherent)


def attenuation_db(t_emitter_k: float, t_allowed_k: float) -> float:
    """A_req = 10 log10(T_emitter / T_allowed). Negative means margin."""
    return temperature_ratio_db(t_emitter_k, t_allowed_k)


def remaining_enclosure_db(a_req_db: float, insertion_loss_db: float) -> float:
    """Enclosure attenuation still required after the filter, floored at zero."""
    required = _require_finite("a_req_db", a_req_db)
    loss = _require_finite("insertion_loss_db", insertion_loss_db)
    return max(0.0, required - loss)


def radiometer_time_ratio(t_numerator_s: float, t_denominator_s: float) -> float:
    """T(t_num) / T(t_den) = sqrt(t_den / t_num) at fixed bandwidth and sky."""
    numerator = _require_positive("t_numerator_s", t_numerator_s)
    denominator = _require_positive("t_denominator_s", t_denominator_s)
    return math.sqrt(denominator / numerator)


def p32_configuration() -> Configuration:
    matches = [item for item in CONFIGURATIONS if item.name == "P32"]
    if len(matches) != 1:
        raise RuntimeError("P32 configuration is not unique")
    return matches[0]


def layout_counts() -> tuple[int, int, int]:
    """n_core, n_total, array N used for the optional radiometer column."""
    config = p32_configuration()
    n_core = config.nx * config.ny
    n_total = n_core + config.n_halo
    return n_core, n_total, n_total


def emitter_counts() -> tuple[int, ...]:
    """N = 1, 4 neighbors, other core elements, and all other P32 elements."""
    n_core, n_total, _array_n = layout_counts()
    return (1, N_NEIGHBORS, n_core - 1, n_total - 1)


def distance_cases() -> tuple[DistanceCase, ...]:
    config = p32_configuration()
    core = grid_coordinates(config.nx, config.ny, SPACING_M)
    halo = halo_coordinates(config.n_halo, config.halo_radius_m)
    b_max = max_baseline_m(core + halo)
    return (
        DistanceCase(OWN_DISTANCE_M, "own_electronics"),
        DistanceCase(SPACING_M, "core_spacing"),
        DistanceCase(config.halo_radius_m, "halo_radius"),
        DistanceCase(b_max, "p32_max_baseline"),
    )


def collecting_areas(nu_hz: float) -> tuple[tuple[str, float], ...]:
    return (
        (AREA_DIPOLE, dipole_collecting_area_m2(nu_hz)),
        (AREA_PLANNING, A_EFF_M2),
    )


def coupling_role(area_name: str, near_field: bool) -> str:
    """Upper-bound-style only for the dipole formula outside the near field.

    That case assumes co-polar incidence at the peak of a directivity-1.64
    pattern. The 30 m^2 area is a planning estimate, not a demonstrated maximum.
    Near-field rows keep the 1/d field and are reference couplings only.
    """
    if not isinstance(area_name, str) or area_name.strip() == "":
        raise ValueError("area_name must be a non-empty string")
    flagged = _require_bool("near_field", near_field)
    if flagged:
        return ROLE_NEAR
    if area_name == AREA_DIPOLE:
        return ROLE_UPPER
    return ROLE_REFERENCE


def _chosen_integration() -> Integration:
    chosen = [item for item in INTEGRATIONS if item.chosen]
    if len(chosen) != 1:
        raise RuntimeError("exactly one integration must be chosen")
    return chosen[0]


def _spectrum_point(nu_hz: float, t_limit_k: float, array_n: int) -> SpectrumPoint:
    require_re102_flat_band(nu_hz)
    tsky = sky_temperature_k(nu_hz)
    criterion1 = criterion1_temperature_k(t_limit_k)
    levels: list[IntegrationLevel] = []
    for integration in INTEGRATIONS:
        levels.append(
            IntegrationLevel(
                integration=integration,
                temperature_k=criterion2_temperature_k(
                    tsky,
                    integration.bandwidth_hz,
                    integration.integration_s,
                    1,
                ),
                array_temperature_k=criterion2_temperature_k(
                    tsky,
                    integration.bandwidth_hz,
                    integration.integration_s,
                    array_n,
                ),
            )
        )
    chosen = next(level for level in levels if level.integration.chosen)
    adopted = adopted_temperature_k(criterion1, chosen.temperature_k)
    return SpectrumPoint(
        nu_hz=nu_hz,
        tsky_k=tsky,
        lambda_m=wavelength_m(nu_hz),
        near_boundary_m=near_field_boundary_m(nu_hz),
        criterion1_k=criterion1,
        sky_ratio_db=temperature_ratio_db(tsky, criterion1),
        levels=tuple(levels),
        adopted_k=adopted,
        binding=binding_name(criterion1, chosen.temperature_k),
        b_meas_hz=re102_bandwidth_hz(nu_hz),
    )


def _budget_row(
    point: SpectrumPoint,
    emitter: EmitterLevel,
    distance: DistanceCase,
    area_name: str,
    area_m2: float,
    n_emitters: int,
    coherent: bool,
) -> BudgetRow:
    e_1m = field_v_per_m(emitter.limit_dbuv_m)
    near = is_near_field(distance.meters, point.nu_hz)
    e_d = field_at_distance_v_per_m(e_1m, distance.meters)
    flux = power_flux_w_m2(e_d)
    power = received_power_w(flux, area_m2)
    t_single = equivalent_temperature_k(power, point.b_meas_hz)
    t_emitter = summed_temperature_k(t_single, n_emitters, coherent)
    by_integration = tuple(
        attenuation_db(t_emitter, level.temperature_k) for level in point.levels
    )
    a_adopted = attenuation_db(t_emitter, point.adopted_k)
    return BudgetRow(
        spectrum=point,
        emitter=emitter,
        distance=distance,
        near_field=near,
        e_1m_v_per_m=e_1m,
        e_v_per_m=e_d,
        flux_w_m2=flux,
        area_name=area_name,
        area_m2=area_m2,
        t_single_k=t_single,
        n_emitters=n_emitters,
        sum_mode=SUM_COHERENT if coherent else SUM_INCOHERENT,
        sum_factor_db=sum_factor_db(n_emitters, coherent),
        t_emitter_k=t_emitter,
        coupling_role=coupling_role(area_name, near),
        a_req_adopted_db=a_adopted,
        a_req_criterion1_db=attenuation_db(t_emitter, point.criterion1_k),
        a_req_by_integration_db=by_integration,
        remain_db=tuple(
            remaining_enclosure_db(a_adopted, item.il_10mhz_db) for item in FEEDTHROUGHS
        ),
    )


def evaluate_study(t_limit_k: float = T_LIMIT_K) -> Study:
    limit = _require_positive("t_limit_k", t_limit_k)
    _chosen_integration()
    n_core, _n_total, array_n = layout_counts()
    distances = distance_cases()
    counts = emitter_counts()
    spectrum = tuple(
        _spectrum_point(nu_hz, limit, array_n) for nu_hz in study_frequencies_hz()
    )
    rows: list[BudgetRow] = []
    for point in spectrum:
        for emitter in EMITTERS:
            for distance in distances:
                for area_name, area_m2 in collecting_areas(point.nu_hz):
                    for count in counts:
                        for coherent in (False, True):
                            rows.append(
                                _budget_row(
                                    point,
                                    emitter,
                                    distance,
                                    area_name,
                                    area_m2,
                                    count,
                                    coherent,
                                )
                            )
    return Study(
        bassett_db=bassett_ratio_db(),
        spectrum=spectrum,
        rows=tuple(rows),
        distances=distances,
        emitter_counts=counts,
        array_n=array_n,
        n_core=n_core,
        b_max_m=distances[-1].meters,
    )


def _level(point: SpectrumPoint, name: str) -> IntegrationLevel:
    for level in point.levels:
        if level.integration.name == name:
            return level
    raise KeyError(name)


def _md_row(cells: Sequence[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def _table(headers: Sequence[str], body: Sequence[Sequence[str]]) -> str:
    lines = [_md_row(headers), _md_row(["---"] * len(headers))]
    lines.extend(_md_row(row) for row in body)
    return "\n".join(lines)


def _block(caption: str, headers: Sequence[str], body: Sequence[Sequence[str]]) -> str:
    return caption + "\n\n" + _table(headers, body)


def _yes_no(flag: bool) -> str:
    return "yes" if flag else "no"


def _index(rows: Sequence[BudgetRow]) -> dict[tuple[object, ...], BudgetRow]:
    return {
        (
            row.spectrum.nu_hz,
            row.emitter.name,
            row.distance.role,
            row.area_name,
            row.n_emitters,
            row.sum_mode,
        ): row
        for row in rows
    }


def bassett_table(study: Study) -> str:
    ratio = study.bassett_db
    body = [
        (
            format_fixed(BASSETT_GALAXY_K, 0),
            format_fixed(BASSETT_RFI_ABOVE_DB, 0),
            format_mk(T_LIMIT_K),
            format_db(ratio),
            format_fixed(ratio, 1),
        )
    ]
    caption = (
        "Bassett check at 17 MHz (calculated from published inputs). "
        "Galaxy about 75,000 K, RFI about 10 dB above the galaxy, limit 15 mK. "
        "The ratio rounds half up to 77.0 dB at one decimal place, "
        "which is the published figure. This row does not use the sky-temperature law."
    )
    return _block(
        caption,
        (
            "Galaxy (K)",
            "RFI above galaxy (dB)",
            "Limit (mK)",
            "Ratio (dB)",
            "Ratio at 1 decimal (dB)",
        ),
        body,
    )


def allowed_table(study: Study) -> str:
    headers = (
        "nu (MHz)",
        "Tsky (K)",
        "Criterion 1 (mK)",
        "Sky ratio (dB)",
        "C2 10 MHz 1000 h (mK)",
        "C2 12 kHz 1000 h (mK)",
        "C2 12 kHz 60 s (mK)",
        "C2 1 MHz 1000 h (mK)",
        "Array C2 chosen (mK)",
        "Adopted (mK)",
        "Binding",
    )
    body = []
    for point in study.spectrum:
        body.append(
            (
                format_mhz(point.nu_hz),
                format_sig(point.tsky_k),
                format_mk(point.criterion1_k),
                format_db(point.sky_ratio_db),
                format_mk(_level(point, "10MHz_1000h").temperature_k),
                format_mk(_level(point, "12kHz_1000h").temperature_k),
                format_mk(_level(point, "12kHz_60s").temperature_k),
                format_mk(_level(point, "1MHz_1000h").temperature_k),
                format_mk(_level(point, "10MHz_1000h").array_temperature_k),
                format_mk(point.adopted_k),
                point.binding,
            )
        )
    caption = (
        "Allowed antenna temperature per element (calculated). "
        "Tsky = 5000 K * (nu/50 MHz)^-2.5 (planning estimate, published; "
        "Polidan et al. 2024 eq. 2). Sky noise only. One polarization. "
        "Criterion 1 is 15 mK (published). "
        "Sky ratio is 10 log10(Tsky / 15 mK) and does not add Bassett's 10 dB offset. "
        "Criterion 2 is Tsky / sqrt(B t) for one element. "
        "B and t are planning estimates from the pathfinder reference. "
        f"The chosen case is 10 MHz and 1000 h. Array C2 uses N = {study.array_n} "
        "and is not the adopted level. "
        "Adopted is the smaller of Criterion 1 and the chosen Criterion 2 case."
    )
    return _block(caption, headers, body)


def scaling_table(study: Study) -> str:
    short = DUMP_S
    long = T_INT_S
    ratio = radiometer_time_ratio(short, long)
    point = study.spectrum[0]
    t_short = _level(point, "12kHz_60s").temperature_k
    t_long = _level(point, "12kHz_1000h").temperature_k
    body = [
        (
            format_fixed(short, 0),
            format_fixed(long, 0),
            format_sig(ratio),
            format_sig(t_short / t_long),
        )
    ]
    caption = (
        "Criterion 2 scales as 1/sqrt(t) at fixed bandwidth (calculated). "
        "The identity is sqrt(1000 h / 60 s). "
        "The last column is the 12 kHz temperature ratio at the first study frequency. "
        "A persistent narrowband tone does not shrink as 1/sqrt(t). "
        "Lengthening the integration lowers the radiometer temperature and tightens "
        "Criterion 2 relative to that tone."
    )
    return _block(
        caption,
        ("t short (s)", "t long (s)", "sqrt(t long / t short)", "T(60 s) / T(1000 h)"),
        body,
    )


def near_field_table(study: Study) -> str:
    headers = (
        "nu (MHz)",
        "lambda (m)",
        "lambda at 2 decimals (m)",
        "lambda/(2 pi) (m)",
        "distance (m)",
        "role",
        "near field",
    )
    seen: set[tuple[float, str]] = set()
    body = []
    for row in study.rows:
        key = (row.spectrum.nu_hz, row.distance.role)
        if key in seen:
            continue
        seen.add(key)
        body.append(
            (
                format_mhz(row.spectrum.nu_hz),
                format_sig(row.spectrum.lambda_m),
                format_fixed(row.spectrum.lambda_m, 2),
                format_sig(row.spectrum.near_boundary_m),
                format_fixed(row.distance.meters, 3),
                row.distance.role,
                _yes_no(row.near_field),
            )
        )
    caption = (
        "Near-field flag (calculated). Flagged when d < lambda/(2 pi). "
        "The 1/d field is still reported on flagged rows. No near-field correction is applied. "
        "1 m is a planning estimate for an element's own electronics; the separation is not defined. "
        "17 m is the core spacing (planning estimate). "
        "500 m is the P32 halo radius (planning estimate). "
        f"The maximum baseline is {format_fixed(study.b_max_m, 3)} m (calculated)."
    )
    return _block(caption, headers, body)


def field_table(study: Study) -> str:
    headers = ("Emitter", "Limit (dBµV/m)", "E at 1 m (V/m)")
    body = [
        (emitter.name, format_fixed(emitter.limit_dbuv_m, 0), format_sig(field_v_per_m(emitter.limit_dbuv_m)))
        for emitter in EMITTERS
    ]
    caption = (
        "RE102 reference field at 1 m (calculated from the published limits). "
        "Figure RE102-3 is flat at these three levels from 2 MHz to 100 MHz. "
        "The caption covers aircraft and space systems. The curve labels name aircraft categories. "
        "Which curve a space procurement would apply is not established here. "
        "These are reference levels, not measurements of project hardware."
    )
    return _block(caption, headers, body)


def coupling_table(study: Study) -> str:
    headers = (
        "nu (MHz)",
        "Limit (dBµV/m)",
        "Distance (m)",
        "Role",
        "Near field",
        "Area",
        "Area (m^2)",
        "Coupling",
        "T emitter (K)",
        "T allowed (K)",
        "A_req adopted (dB)",
        "A_req C1 (dB)",
        "A_req 10 MHz 1000 h (dB)",
        "A_req 12 kHz 1000 h (dB)",
        "A_req 12 kHz 60 s (dB)",
        "A_req 1 MHz 1000 h (dB)",
    )
    body = []
    for row in study.rows:
        if row.n_emitters != 1 or row.sum_mode != SUM_INCOHERENT:
            continue
        body.append(
            (
                format_mhz(row.spectrum.nu_hz),
                format_fixed(row.emitter.limit_dbuv_m, 0),
                format_fixed(row.distance.meters, 3),
                row.distance.role,
                _yes_no(row.near_field),
                row.area_name,
                format_fixed(row.area_m2, 3),
                row.coupling_role,
                format_sig(row.t_emitter_k),
                format_sig(row.spectrum.adopted_k),
                format_db(row.a_req_adopted_db),
                format_db(row.a_req_criterion1_db),
                format_db(row.a_req_by_integration_db[0]),
                format_db(row.a_req_by_integration_db[1]),
                format_db(row.a_req_by_integration_db[2]),
                format_db(row.a_req_by_integration_db[3]),
            )
        )
    caption = (
        "Single-emitter coupling and required attenuation (calculated). N = 1. "
        "T = P / (k B_meas), with B_meas the RE102 Table II bandwidth at that frequency "
        "(10 kHz below 30 MHz, 100 kHz from 30 MHz through 1 GHz; the 30 MHz endpoint "
        "uses 100 kHz). The limit is interpreted as the field inside that measurement "
        "bandwidth. For a narrowband tone inside the bandwidth, this temperature is the "
        "tone referred to B_meas. For broadband emission, the bandwidth matters. "
        "Polarization and direction averaging are ignored. "
        "dipole_1p64 outside the near field is an upper-bound-style coupling under "
        "co-polar peak-direction assumptions. It is not a bound if directivity exceeds "
        "1.64, if a reflection adds in phase, or if the equipment exceeds the RE102 level. "
        "planning_30m2 is a reference coupling: 30 m^2 is a planning estimate, not a "
        "demonstrated maximum. Near-field rows are reference couplings; the 1/d law is not valid there. "
        "A negative A_req is margin. "
        "Adopted A_req uses the stricter allowed temperature. "
        "The Criterion 2 columns use that criterion alone."
    )
    return _block(caption, headers, body)


def n_factor_table(study: Study) -> str:
    headers = ("N", "Incoherent (dB)", "Coherent upper bound (dB)")
    body = [
        (
            str(count),
            format_db(sum_factor_db(count, False)),
            format_db(sum_factor_db(count, True)),
        )
        for count in study.emitter_counts
    ]
    caption = (
        "Summation factors (calculated). Incoherent temperatures add as N, +10 log10(N). "
        "Coherent addition is +20 log10(N) and is an upper bound, not the adopted sum. "
        "At fixed distance, A_req(N) = A_req(1) + that factor. "
        "Every emitter in the sum is placed at the same distance. "
        "This is not a sum over the P32 coordinates. "
        "N = 1 is the element's own electronics. "
        "N = 4 is a planning estimate for the nearest core neighbors. "
        f"N = {study.n_core - 1} is the other core elements (calculated). "
        f"N = {study.array_n - 1} is every other P32 element (calculated)."
    )
    return _block(caption, headers, body)


def n_slice_table(study: Study) -> str:
    counts = study.emitter_counts
    headers = (
        "nu (MHz)",
        "Limit (dBµV/m)",
        "Area",
        "Near field",
        f"A_req N={counts[0]} (dB)",
        f"A_req N={counts[1]} (dB)",
        f"A_req N={counts[2]} (dB)",
        f"A_req N={counts[3]} (dB)",
        f"Coherent N={counts[1]} (dB)",
        f"Coherent N={counts[2]} (dB)",
        f"Coherent N={counts[3]} (dB)",
    )
    index = _index(study.rows)
    body = []
    for point in study.spectrum:
        for emitter in EMITTERS:
            for area_name, _area in collecting_areas(point.nu_hz):
                def cell(count: int, mode: str) -> BudgetRow:
                    return index[
                        (point.nu_hz, emitter.name, "core_spacing", area_name, count, mode)
                    ]

                own = cell(counts[0], SUM_INCOHERENT)
                body.append(
                    (
                        format_mhz(point.nu_hz),
                        format_fixed(emitter.limit_dbuv_m, 0),
                        area_name,
                        _yes_no(own.near_field),
                        format_db(own.a_req_adopted_db),
                        format_db(cell(counts[1], SUM_INCOHERENT).a_req_adopted_db),
                        format_db(cell(counts[2], SUM_INCOHERENT).a_req_adopted_db),
                        format_db(cell(counts[3], SUM_INCOHERENT).a_req_adopted_db),
                        format_db(cell(counts[1], SUM_COHERENT).a_req_adopted_db),
                        format_db(cell(counts[2], SUM_COHERENT).a_req_adopted_db),
                        format_db(cell(counts[3], SUM_COHERENT).a_req_adopted_db),
                    )
                )
    caption = (
        "Adopted A_req versus N at core spacing (calculated). "
        "Incoherent columns are the primary sum. Coherent columns are an upper bound. "
        "Same-distance placement, not the P32 layout. "
        "A_req versus distance, frequency, and emitter level for N = 1 is the coupling table. "
        "A_req versus integration time is the Criterion 2 columns of that table: "
        "longer t lowers the radiometer temperature as 1/sqrt(t) and raises A_req "
        "when Criterion 2 is binding."
    )
    return _block(caption, headers, body)


def filter_table() -> str:
    headers = (
        "Capacitance (nF)",
        "IL at 1 MHz (dB)",
        "IL at 10 MHz (dB)",
        "IL at 100 MHz (dB)",
    )
    body = [
        (
            format_fixed(item.capacitance_nF, 0),
            format_fixed(item.il_1mhz_db, 0),
            format_fixed(item.il_10mhz_db, 0),
            format_fixed(item.il_100mhz_db, 0),
        )
        for item in FEEDTHROUGHS
    ]
    caption = (
        "Feedthrough minimum insertion loss (published; Spectrum Control DC single-line "
        "feedthrough series, approved for release February 2025). "
        "The datasheet heading says db. "
        "The margin below uses the 10 MHz column at every study frequency. "
        "1 MHz is below the science band and 100 MHz is above it. "
        "No value is interpolated to 5, 17, 27.3, or 50 MHz. "
        "The PDF prints 'Optimum performance with proper installation' on the Pi-series tables. "
        "The DC table header carries an asterisk; that footnote sentence is not printed on the "
        "DC page in the copy reviewed. No installation credit is added."
    )
    return _block(caption, headers, body)


def remainder_table(study: Study) -> str:
    headers = (
        "nu (MHz)",
        "Limit (dBµV/m)",
        "Distance (m)",
        "Role",
        "Area",
        "Near field",
        "A_req (dB)",
        "Remain 10 nF (dB)",
        "Remain 47 nF (dB)",
        "Remain 100 nF (dB)",
        "Remain 470 nF (dB)",
        "Remain 1000 nF (dB)",
        "Remain 4700 nF (dB)",
    )
    body = []
    for row in study.rows:
        if row.n_emitters != 1 or row.sum_mode != SUM_INCOHERENT:
            continue
        body.append(
            (
                format_mhz(row.spectrum.nu_hz),
                format_fixed(row.emitter.limit_dbuv_m, 0),
                format_fixed(row.distance.meters, 3),
                row.distance.role,
                row.area_name,
                _yes_no(row.near_field),
                format_db(row.a_req_adopted_db),
                *(format_db(value) for value in row.remain_db),
            )
        )
    caption = (
        "Enclosure attenuation still required after one feedthrough (calculated). "
        "N = 1. Remainder = max(0, A_req - IL at 10 MHz). "
        "For incoherent N at the same distance, use A_req(N) = A_req(1) + 10 log10(N) "
        "before the floor. Coherent addition uses 20 log10(N) before the floor. "
        "Element-enclosure shielding effectiveness at 5-50 MHz: not found in the sources reviewed. "
        "The 100 dB figure in Zhu et al. 2020 is a test-chamber specification, not an element enclosure. "
        "No enclosure attenuation is assumed."
    )
    return _block(caption, headers, body)


def table_blocks(study: Study) -> tuple[str, ...]:
    return (
        bassett_table(study),
        allowed_table(study),
        scaling_table(study),
        near_field_table(study),
        field_table(study),
        coupling_table(study),
        n_factor_table(study),
        n_slice_table(study),
        filter_table(),
        remainder_table(study),
    )


def render_markdown(study: Study) -> str:
    ratio_60 = radiometer_time_ratio(DUMP_S, T_INT_S)
    assumptions = "\n".join(
        [
            "# Element emissions and shielding budget (v1)",
            "",
            "Calculated quantities use `sim.emissions_budget`. "
            "The decision record is `docs/emissions-budget-v1.md`.",
            "",
            "## Assumptions",
            "",
            (
                "Frequencies are 5 MHz, 17 MHz, the z = 51 pathfinder frequency, and 50 MHz. "
                "Tsky = 5000 K * (nu/50 MHz)^-2.5 (planning estimate, published; "
                "Polidan et al. 2024 eq. 2, via `system_temperature_k`). "
                "Sky noise only. One polarization."
            ),
            "",
            (
                "Criterion 1 is 15 mK at the antenna (published; Bassett et al. 2020, driven by DAPPER). "
                "The sky ratio is 10 log10(Tsky / 15 mK). "
                "Bassett's own 77.0 dB check adds the published approximate 10 dB by which RFI "
                "lies above a 75,000 K galaxy. That offset is not added to the sky ratio."
            ),
            "",
            (
                "Criterion 2 is Tsky / sqrt(B t) for one element. "
                "The pairs are 10 MHz and 1000 h, 12 kHz and 1000 h, 12 kHz and 60 s, "
                "and 1 MHz and 1000 h. B and t are planning estimates from the pathfinder reference. "
                "The chosen case is 10 MHz and 1000 h. "
                "The adopted allowed temperature is the smaller of Criterion 1 and that chosen case. "
                f"The optional array radiometer uses N = {study.array_n} and is not adopted. "
                "A persistent tone does not average down, so a longer integration tightens "
                "Criterion 2 relative to the tone. "
                f"At fixed bandwidth, T(60 s) / T(1000 h) = {format_sig(ratio_60)} (calculated)."
            ),
            "",
            (
                "Emitter levels are the flat Figure RE102-3 values from 2 MHz to 100 MHz: "
                "24, 34, and 44 dBµV/m (published, MIL-STD-461G). "
                "The figure caption covers space systems. The curve labels name aircraft categories. "
                "Which curve a space procurement would apply is not established here. "
                "All three are carried. They are not measurements of project hardware. "
                "E = 10^((L - 120) / 20). "
                "RE102 places the antenna 1 m from the test-setup boundary "
                "(published, MIL-STD-461G 5.18.3.3). "
                "E(d) = E(1 m) * 1 m / d. "
                "Rows with d < lambda/(2 pi) are flagged. The scaling is still shown. "
                "No near-field correction is applied."
            ),
            "",
            (
                "S = E^2 / eta0 with eta0 = 376.730313668 ohm. "
                "P = S * A. The dipole area is 1.64 lambda^2 / (4 pi) (calculated). "
                "The other area is A_eff = 30 m^2 (planning estimate, published in the pathfinder reference). "
                "T = P / (k B_meas). "
                "B_meas is the Table II bandwidth (published, MIL-STD-461G): "
                "10 kHz on both rows from 150 kHz to 30 MHz, and 100 kHz from 30 MHz through 1 GHz. "
                "The shared endpoint at 30 MHz is assigned to the 100 kHz row. "
                "Exactly 150 kHz is outside the rows used here. "
                "The limit is read as the field inside B_meas."
            ),
            "",
            (
                "Incoherent emitters at one distance add as +10 log10(N). "
                "Coherent addition, +20 log10(N), is an upper bound. "
                "CISPR 32 / EN 55032 Class B numeric radiated limit: "
                "not found in the sources reviewed. "
                "Element-enclosure shielding effectiveness at 5-50 MHz: "
                "not found in the sources reviewed."
            ),
            "",
            "## Tables",
            "",
        ]
    )
    blocks = "\n\n".join(table_blocks(study))
    return assumptions + blocks + "\n"


CSV_HEADERS: tuple[str, ...] = (
    "nu_mhz",
    "tsky_k",
    "lambda_m",
    "near_field_boundary_m",
    "criterion1_k",
    "sky_ratio_db",
    "c2_10MHz_1000h_k",
    "c2_12kHz_1000h_k",
    "c2_12kHz_60s_k",
    "c2_1MHz_1000h_k",
    "array_n",
    "c2_array_10MHz_1000h_k",
    "adopted_k",
    "binding",
    "b_meas_hz",
    "emitter",
    "limit_dbuv_m",
    "e_1m_v_per_m",
    "distance_m",
    "distance_role",
    "near_field",
    "e_v_per_m",
    "s_w_per_m2",
    "area",
    "area_m2",
    "t_single_k",
    "n_emitters",
    "sum_mode",
    "sum_factor_db",
    "t_emitter_k",
    "coupling_role",
    "a_req_adopted_db",
    "a_req_criterion1_db",
    "a_req_10MHz_1000h_db",
    "a_req_12kHz_1000h_db",
    "a_req_12kHz_60s_db",
    "a_req_1MHz_1000h_db",
    "remain_10nF_db",
    "remain_47nF_db",
    "remain_100nF_db",
    "remain_470nF_db",
    "remain_1000nF_db",
    "remain_4700nF_db",
)


def csv_cells(row: BudgetRow, array_n: int) -> tuple[str, ...]:
    point = row.spectrum
    return (
        format_mhz(point.nu_hz),
        format_sig(point.tsky_k),
        format_sig(point.lambda_m),
        format_sig(point.near_boundary_m),
        format_sig(point.criterion1_k),
        format_db(point.sky_ratio_db),
        format_sig(_level(point, "10MHz_1000h").temperature_k),
        format_sig(_level(point, "12kHz_1000h").temperature_k),
        format_sig(_level(point, "12kHz_60s").temperature_k),
        format_sig(_level(point, "1MHz_1000h").temperature_k),
        str(array_n),
        format_sig(_level(point, "10MHz_1000h").array_temperature_k),
        format_sig(point.adopted_k),
        point.binding,
        str(int(point.b_meas_hz)),
        row.emitter.name,
        format_fixed(row.emitter.limit_dbuv_m, 0),
        format_sig(row.e_1m_v_per_m),
        format_fixed(row.distance.meters, 3),
        row.distance.role,
        _yes_no(row.near_field),
        format_sig(row.e_v_per_m),
        format_sig(row.flux_w_m2),
        row.area_name,
        format_fixed(row.area_m2, 3),
        format_sig(row.t_single_k),
        str(row.n_emitters),
        row.sum_mode,
        format_db(row.sum_factor_db),
        format_sig(row.t_emitter_k),
        row.coupling_role,
        format_db(row.a_req_adopted_db),
        format_db(row.a_req_criterion1_db),
        format_db(row.a_req_by_integration_db[0]),
        format_db(row.a_req_by_integration_db[1]),
        format_db(row.a_req_by_integration_db[2]),
        format_db(row.a_req_by_integration_db[3]),
        *(format_db(value) for value in row.remain_db),
    )


def render_csv(study: Study) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(CSV_HEADERS)
    for row in study.rows:
        writer.writerow(csv_cells(row, study.array_n))
    return buffer.getvalue()


def write_results(output_dir: str | Path, t_limit_k: float = T_LIMIT_K) -> tuple[Path, Path]:
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    study = evaluate_study(t_limit_k)
    csv_path = directory / CSV_NAME
    md_path = directory / MD_NAME
    csv_path.write_text(render_csv(study), encoding="utf-8")
    md_path.write_text(render_markdown(study), encoding="utf-8")
    return csv_path, md_path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python3 -m sim.emissions_budget",
        description="Write the element emissions and shielding budget (calculated).",
    )
    parser.add_argument(
        "--output-dir",
        default="results",
        help="Directory for emissions_budget_v1.csv and emissions_budget_v1.md. Default: results.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    csv_path, md_path = write_results(args.output_dir)
    sys.stdout.write(f"{csv_path}\n{md_path}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
