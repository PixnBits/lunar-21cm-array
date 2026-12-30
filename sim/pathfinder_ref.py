"""Reference layouts P16, P32, and P64 for the Phase-1 pathfinder.

Planning estimates: the three layouts, the 75/25 core/halo split, s = 17 m,
A_eff = 30 m^2, B = 10 MHz, t = 1000 h, the 1 MHz global-signal band, and
the per-element powers derived below. nu21 is measured. Tsys is the FV24
eq. 2 sky-noise model. Calculated outputs use the formulas in this module.

The halo ring is equally spaced and starts at angle 0. It is a sizing
placeholder, not an optimized layout. Sensitivity is one polarization.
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

from sim.night_power_sizing import (
    LI_ION_SOA_WH_PER_KG,
    LUSEE_DISCHARGE_EFFICIENCY,
    LUSEE_USABLE_FRACTION,
    NIGHT_HOURS_EQUATORIAL,
    storage_mass_kg,
)

C_M_S = 299792458.0
KB_J_PER_K = 1.380649e-23
NU21_MHZ = 1420.405751768  # measured

Z_EVAL = 51.0
A_EFF_M2 = 30.0
SPACING_M = 17.0
BAND_LO_MHZ = 5.0
BAND_HI_MHZ = 50.0
B_PS_HZ = 10.0e6
T_INT_S = 1000.0 * 3600.0
K_PER_MPC = 0.1
D2S_MK2 = 0.44
H0_KM_S_MPC = 67.66
OMEGA_M_H2 = 0.1424
DISTANCE_STEPS = 20000

GLOBAL_NU_MHZ = 16.3
GLOBAL_B_HZ = 1.0e6
ABSORPTION_MK = 40.2

NCHAN = 3750  # 45 MHz / 12 kHz
BITS_PER_VIS = 64
N_POL_PRODUCTS = 4
DUMP_S = 60.0
VOLTAGE_BITS = 4
VOLTAGE_POLS = 2
RF_BAND_HZ = (BAND_HI_MHZ - BAND_LO_MHZ) * 1e6

# 500 W / 400 dipoles (FV24); 0.7 kW / 64 elements (DEX Table 5).
W_LOW = 500.0 / 400.0
W_HIGH = 700.0 / 64.0

# Planning estimate, published (FS19). Comparison only.
FARSIDE_RELAY_MBIT_S = 10.0

CSV_NAME = "pathfinder_ref_v1.csv"
MD_NAME = "pathfinder_ref_v1.md"
BASELINE_TOL_M = 1e-6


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


@dataclass(frozen=True)
class Configuration:
    name: str
    nx: int
    ny: int
    n_halo: int
    halo_radius_m: float

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or self.name.strip() == "":
            raise ValueError("name must be a non-empty string")
        _require_positive_int("nx", self.nx)
        _require_positive_int("ny", self.ny)
        _require_positive_int("n_halo", self.n_halo)
        _require_positive("halo_radius_m", self.halo_radius_m)


CONFIGURATIONS: tuple[Configuration, ...] = (
    Configuration("P16", 4, 3, 4, 250.0),
    Configuration("P32", 6, 4, 8, 500.0),
    Configuration("P64", 8, 6, 16, 1000.0),
)


@dataclass(frozen=True)
class Shared:
    nu_mhz: float
    wavelength_m: float
    tsys_k: float
    tsys_global_k: float
    omega_m: float
    dc_mpc: float
    ddc_mpc: float
    b_perp_m: float
    sigma_1_mk: float


@dataclass(frozen=True)
class Row:
    config: Configuration
    n_core: int
    n_total: int
    n_baselines: int
    b_max_core_m: float
    b_max_full_m: float
    n_unique_core: int
    redundancy_margin: int
    theta_core_deg: float
    theta_full_deg: float
    a_coll_full_m2: float
    a_coll_core_m2: float
    a_core_m2: float
    ds_mjy: float
    d2n_mk2: float
    d2n_over_d2s: float
    sigma_n_mk: float
    rate_mbit_s: float
    gb_per_24h: float
    narrowband_khz: float
    voltage_element_mbit_s: float
    voltage_halo_mbit_s: float
    power_core_low_w: float
    power_halo_low_w: float
    power_total_low_w: float
    power_core_high_w: float
    power_halo_high_w: float
    power_total_high_w: float
    mass_core_low_kg: float
    mass_total_low_kg: float
    mass_core_high_kg: float
    mass_total_high_kg: float


def format_fixed(value: float, places: int) -> str:
    """Round half away from zero and render with a fixed number of decimals."""
    if places < 0:
        raise ValueError("places must be >= 0")
    quantum = Decimal(1).scaleb(-places)
    number = Decimal(str(value)).quantize(quantum, rounding=ROUND_HALF_UP)
    if places == 0:
        return str(int(number))
    return f"{number:.{places}f}"


def format_sci(value: float) -> str:
    """Four significant figures with a plain exponent, for example 1.290e5."""
    number = _require_finite("value", value)
    if number == 0.0:
        return "0"
    sign = "-" if number < 0.0 else ""
    magnitude = abs(number)
    exponent = math.floor(math.log10(magnitude))
    mantissa = Decimal(str(magnitude)).scaleb(-exponent)
    mantissa = mantissa.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
    if mantissa >= Decimal("10"):
        mantissa = (mantissa / Decimal(10)).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
        exponent += 1
    if mantissa < Decimal("1"):
        mantissa = (mantissa * Decimal(10)).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
        exponent -= 1
    return f"{sign}{mantissa}e{exponent}"


def format_watts(value: float) -> str:
    number = Decimal(str(value)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    text = f"{number:.4f}"
    return text.rstrip("0").rstrip(".")


def observed_frequency_hz(z: float, nu21_mhz: float = NU21_MHZ) -> float:
    redshift = _require_finite("z", z)
    rest = _require_positive("nu21_mhz", nu21_mhz)
    if redshift <= -1.0:
        raise ValueError("z must be greater than -1")
    return rest * 1e6 / (1.0 + redshift)


def wavelength_m(nu_hz: float) -> float:
    return C_M_S / _require_positive("nu_hz", nu_hz)


def system_temperature_k(nu_hz: float) -> float:
    """Tsys = 5000 K * (nu/50 MHz)^-2.5. Sky noise only."""
    nu_mhz = _require_positive("nu_hz", nu_hz) / 1e6
    return 5000.0 * (nu_mhz / 50.0) ** -2.5


def omega_matter(h0_km_s_mpc: float = H0_KM_S_MPC, omega_m_h2: float = OMEGA_M_H2) -> float:
    h0 = _require_positive("h0_km_s_mpc", h0_km_s_mpc)
    omh2 = _require_finite("omega_m_h2", omega_m_h2)
    if omh2 < 0.0:
        raise ValueError("omega_m_h2 must be >= 0")
    return omh2 / (h0 / 100.0) ** 2


def e_of_z(z: float, omega_m: float) -> float:
    redshift = _require_finite("z", z)
    matter = _require_finite("omega_m", omega_m)
    if redshift <= -1.0:
        raise ValueError("z must be greater than -1")
    inside = matter * (1.0 + redshift) ** 3 + (1.0 - matter)
    if inside < 0.0:
        raise ValueError("E(z) is not real for these inputs")
    return math.sqrt(inside)


def hubble_distance_mpc(h0_km_s_mpc: float = H0_KM_S_MPC) -> float:
    return (C_M_S / 1000.0) / _require_positive("h0_km_s_mpc", h0_km_s_mpc)


def comoving_distance_mpc(
    z: float,
    h0_km_s_mpc: float = H0_KM_S_MPC,
    omega_m: float | None = None,
    steps: int = DISTANCE_STEPS,
) -> float:
    """Dc = (c/H0) * integral_0^z dz/E, midpoint rule."""
    redshift = _require_positive("z", z)
    n_steps = _require_positive_int("steps", steps)
    matter = omega_matter() if omega_m is None else _require_finite("omega_m", omega_m)
    dz = redshift / n_steps
    total = 0.0
    for index in range(n_steps):
        total += dz / e_of_z((index + 0.5) * dz, matter)
    return hubble_distance_mpc(h0_km_s_mpc) * total


def comoving_depth_mpc(
    z: float,
    bandwidth_hz: float,
    nu_hz: float,
    h0_km_s_mpc: float = H0_KM_S_MPC,
    omega_m: float | None = None,
) -> float:
    """dDc = (c/H0) * (1+z) / E(z) * (B/nu)."""
    redshift = _require_positive("z", z)
    bandwidth = _require_positive("bandwidth_hz", bandwidth_hz)
    nu = _require_positive("nu_hz", nu_hz)
    matter = omega_matter() if omega_m is None else _require_finite("omega_m", omega_m)
    return (
        hubble_distance_mpc(h0_km_s_mpc)
        * (1.0 + redshift)
        / e_of_z(redshift, matter)
        * (bandwidth / nu)
    )


def grid_coordinates(
    nx: int, ny: int, spacing_m: float
) -> tuple[tuple[float, float], ...]:
    """Rectangular grid centered on the origin. x varies fastest."""
    n_x = _require_positive_int("nx", nx)
    n_y = _require_positive_int("ny", ny)
    spacing = _require_positive("spacing_m", spacing_m)
    coords: list[tuple[float, float]] = []
    for j in range(n_y):
        y = (j - (n_y - 1) / 2.0) * spacing
        for i in range(n_x):
            x = (i - (n_x - 1) / 2.0) * spacing
            coords.append((x, y))
    return tuple(coords)


def halo_coordinates(n_halo: int, radius_m: float) -> tuple[tuple[float, float], ...]:
    """Equally spaced ring, first element at angle 0."""
    count = _require_positive_int("n_halo", n_halo)
    radius = _require_positive("radius_m", radius_m)
    coords: list[tuple[float, float]] = []
    for k in range(count):
        angle = 2.0 * math.pi * k / count
        coords.append((radius * math.cos(angle), radius * math.sin(angle)))
    return tuple(coords)


def _as_points(
    coordinates: Sequence[tuple[float, float]],
) -> tuple[tuple[float, float], ...]:
    points: list[tuple[float, float]] = []
    for index, pair in enumerate(coordinates):
        if len(pair) != 2:
            raise ValueError(f"coordinate {index} must be an (x, y) pair")
        points.append((_require_finite("x", pair[0]), _require_finite("y", pair[1])))
    return tuple(points)


def max_baseline_m(coordinates: Sequence[tuple[float, float]]) -> float:
    points = _as_points(coordinates)
    if len(points) < 2:
        raise ValueError("max baseline needs at least two coordinates")
    best = 0.0
    for i in range(len(points)):
        x1, y1 = points[i]
        for j in range(i + 1, len(points)):
            best = max(best, math.hypot(x1 - points[j][0], y1 - points[j][1]))
    if best <= 0.0:
        raise ValueError("max baseline must be positive")
    return best


def unique_baseline_count(
    coordinates: Sequence[tuple[float, float]],
    tol_m: float = BASELINE_TOL_M,
) -> int:
    """Count unique core vectors, treating b and -b as identical."""
    tol = _require_positive("tol_m", tol_m)
    points = _as_points(coordinates)
    keys: set[tuple[int, int]] = set()
    for i in range(len(points)):
        x1, y1 = points[i]
        for j in range(i + 1, len(points)):
            dx = x1 - points[j][0]
            dy = y1 - points[j][1]
            if dx < -tol or (abs(dx) <= tol and dy < -tol):
                dx = -dx
                dy = -dy
            keys.add((round(dx / tol), round(dy / tol)))
    return len(keys)


def redundancy_margin(n_core: int, n_unique: int) -> int:
    """N(N-1)/2 - (N + U). Excess complex visibilities over complex unknowns."""
    count = _require_positive_int("n_core", n_core)
    unique = n_unique if isinstance(n_unique, int) and not isinstance(n_unique, bool) else None
    if unique is None or unique < 0:
        raise ValueError("n_unique must be an integer >= 0")
    return count * (count - 1) // 2 - (count + unique)


def angular_resolution_deg(wavelength: float, baseline_m: float) -> float:
    """lambda/b in degrees. This is not arcsin(lambda/b)."""
    return math.degrees(
        _require_positive("wavelength_m", wavelength) / _require_positive("baseline_m", baseline_m)
    )


def point_source_rms_mjy(
    tsys_k: float,
    a_eff_m2: float,
    n_total: int,
    bandwidth_hz: float,
    integration_s: float,
) -> float:
    """dS = 2 kB Tsys / (A_eff * sqrt(N(N-1) B t)), in mJy."""
    tsys = _require_positive("tsys_k", tsys_k)
    a_eff = _require_positive("a_eff_m2", a_eff_m2)
    count = _require_positive_int("n_total", n_total)
    if count < 2:
        raise ValueError("n_total must be at least 2")
    bandwidth = _require_positive("bandwidth_hz", bandwidth_hz)
    time = _require_positive("integration_s", integration_s)
    denom = a_eff * math.sqrt(count * (count - 1) * bandwidth * time)
    return 2.0 * KB_J_PER_K * tsys / denom * 1e29


def power_spectrum_noise_mk2(
    tsys_k: float,
    bandwidth_hz: float,
    integration_s: float,
    a_eff_m2: float,
    n_core: int,
    spacing_m: float,
    wavelength: float,
    dc_mpc: float,
    ddc_mpc: float,
    k_per_mpc: float = K_PER_MPC,
) -> float:
    """Core-only D2n from K15 eq. 5.1, converted from K^2 to mK^2.

    Acore = Ncore * s^2, Acoll = Ncore * A_eff, Omega = lambda^2 / A_eff.
    """
    tsys = _require_positive("tsys_k", tsys_k)
    bandwidth = _require_positive("bandwidth_hz", bandwidth_hz)
    time = _require_positive("integration_s", integration_s)
    a_eff = _require_positive("a_eff_m2", a_eff_m2)
    n_ant = _require_positive_int("n_core", n_core)
    spacing = _require_positive("spacing_m", spacing_m)
    wave = _require_positive("wavelength_m", wavelength)
    dc = _require_positive("dc_mpc", dc_mpc)
    ddc = _require_positive("ddc_mpc", ddc_mpc)
    k_mode = _require_positive("k_per_mpc", k_per_mpc)
    omega = wave**2 / a_eff
    a_core = n_ant * spacing**2
    a_coll = n_ant * a_eff
    geometric = (2.0 / math.pi) * (k_mode**1.5) * math.sqrt(dc**2 * ddc * omega)
    thermal = tsys**2 / (bandwidth * time)
    area_factor = (a_core * a_eff) / (a_coll**2)
    return geometric * thermal * area_factor * 1e6


def perpendicular_baseline_m(k_per_mpc: float, dc_mpc: float, wavelength: float) -> float:
    """b_perp = k * Dc * lambda / (2 pi), in metres."""
    return (
        _require_positive("k_per_mpc", k_per_mpc)
        * _require_positive("dc_mpc", dc_mpc)
        * _require_positive("wavelength_m", wavelength)
        / (2.0 * math.pi)
    )


def radiometer_noise_mk(
    tsys_k: float,
    n_elements: int,
    bandwidth_hz: float,
    integration_s: float,
) -> float:
    """Tsys / sqrt(N B t), in mK."""
    tsys = _require_positive("tsys_k", tsys_k)
    count = _require_positive_int("n_elements", n_elements)
    bandwidth = _require_positive("bandwidth_hz", bandwidth_hz)
    time = _require_positive("integration_s", integration_s)
    return tsys / math.sqrt(count * bandwidth * time) * 1000.0


def correlator_mbit_s(n_total: int) -> float:
    """N(N-1)/2 * nchan * 64 bits * 4 products / 60 s, in Mbit/s.

    Autocorrelations and overhead are excluded.
    """
    count = _require_positive_int("n_total", n_total)
    if count < 2:
        raise ValueError("n_total must be at least 2")
    n_bl = count * (count - 1) // 2
    bits_per_s = n_bl * NCHAN * BITS_PER_VIS * N_POL_PRODUCTS / DUMP_S
    return bits_per_s / 1e6


def gb_per_24h(n_total: int) -> float:
    """Correlator bytes over 24 h, divided by 1e9."""
    count = _require_positive_int("n_total", n_total)
    if count < 2:
        raise ValueError("n_total must be at least 2")
    n_bl = count * (count - 1) // 2
    bits_per_s = n_bl * NCHAN * BITS_PER_VIS * N_POL_PRODUCTS / DUMP_S
    return bits_per_s * 86400.0 / 8.0 / 1e9


def narrowband_khz(b_max_m: float) -> float:
    """c / (2 pi b_max), in kHz."""
    return C_M_S / (2.0 * math.pi * _require_positive("b_max_m", b_max_m)) / 1e3


def voltage_element_mbit_s(
    bandwidth_hz: float = RF_BAND_HZ,
    n_bits: int = VOLTAGE_BITS,
    n_pol: int = VOLTAGE_POLS,
) -> float:
    """2 * B * n_bits * n_pol, Nyquist, in Mbit/s."""
    bandwidth = _require_positive("bandwidth_hz", bandwidth_hz)
    bits = _require_positive_int("n_bits", n_bits)
    pols = _require_positive_int("n_pol", n_pol)
    return 2.0 * bandwidth * bits * pols / 1e6


def li_ion_mass_kg(power_w: float) -> float:
    """Usable-basis Li-ion mass for a continuous equatorial night."""
    return storage_mass_kg(
        power_w,
        NIGHT_HOURS_EQUATORIAL,
        LI_ION_SOA_WH_PER_KG,
        usable_fraction=LUSEE_USABLE_FRACTION,
        discharge_efficiency=LUSEE_DISCHARGE_EFFICIENCY,
    )


def shared_evaluation(
    z: float = Z_EVAL,
    bandwidth_hz: float = B_PS_HZ,
    integration_s: float = T_INT_S,
) -> Shared:
    nu_hz = observed_frequency_hz(z)
    wave = wavelength_m(nu_hz)
    matter = omega_matter()
    dc = comoving_distance_mpc(z, omega_m=matter)
    ddc = comoving_depth_mpc(z, bandwidth_hz, nu_hz, omega_m=matter)
    tsys_global = system_temperature_k(GLOBAL_NU_MHZ * 1e6)
    return Shared(
        nu_mhz=nu_hz / 1e6,
        wavelength_m=wave,
        tsys_k=system_temperature_k(nu_hz),
        tsys_global_k=tsys_global,
        omega_m=matter,
        dc_mpc=dc,
        ddc_mpc=ddc,
        b_perp_m=perpendicular_baseline_m(K_PER_MPC, dc, wave),
        sigma_1_mk=radiometer_noise_mk(tsys_global, 1, GLOBAL_B_HZ, integration_s),
    )


def evaluate_configuration(
    config: Configuration,
    shared: Shared | None = None,
    spacing_m: float = SPACING_M,
    a_eff_m2: float = A_EFF_M2,
    bandwidth_hz: float = B_PS_HZ,
    integration_s: float = T_INT_S,
) -> Row:
    sky = shared if shared is not None else shared_evaluation()
    spacing = _require_positive("spacing_m", spacing_m)
    a_eff = _require_positive("a_eff_m2", a_eff_m2)
    core = grid_coordinates(config.nx, config.ny, spacing)
    halo = halo_coordinates(config.n_halo, config.halo_radius_m)
    n_core = len(core)
    n_total = n_core + len(halo)
    if n_total < 2:
        raise ValueError("the array needs at least two elements")
    b_core = max_baseline_m(core) if n_core >= 2 else None
    if b_core is None:
        raise ValueError("the core needs at least two elements")
    b_full = max_baseline_m(core + halo)
    n_unique = unique_baseline_count(core)
    d2n = power_spectrum_noise_mk2(
        sky.tsys_k,
        bandwidth_hz,
        integration_s,
        a_eff,
        n_core,
        spacing,
        sky.wavelength_m,
        sky.dc_mpc,
        sky.ddc_mpc,
    )
    signal = _require_positive("D2S_MK2", D2S_MK2)
    per_halo = voltage_element_mbit_s()
    low_core = n_core * W_LOW
    low_halo = config.n_halo * W_LOW
    high_core = n_core * W_HIGH
    high_halo = config.n_halo * W_HIGH
    return Row(
        config=config,
        n_core=n_core,
        n_total=n_total,
        n_baselines=n_total * (n_total - 1) // 2,
        b_max_core_m=b_core,
        b_max_full_m=b_full,
        n_unique_core=n_unique,
        redundancy_margin=redundancy_margin(n_core, n_unique),
        theta_core_deg=angular_resolution_deg(sky.wavelength_m, b_core),
        theta_full_deg=angular_resolution_deg(sky.wavelength_m, b_full),
        a_coll_full_m2=n_total * a_eff,
        a_coll_core_m2=n_core * a_eff,
        a_core_m2=n_core * spacing**2,
        ds_mjy=point_source_rms_mjy(sky.tsys_k, a_eff, n_total, bandwidth_hz, integration_s),
        d2n_mk2=d2n,
        d2n_over_d2s=d2n / signal,
        sigma_n_mk=radiometer_noise_mk(sky.tsys_global_k, n_total, GLOBAL_B_HZ, integration_s),
        rate_mbit_s=correlator_mbit_s(n_total),
        gb_per_24h=gb_per_24h(n_total),
        narrowband_khz=narrowband_khz(b_full),
        voltage_element_mbit_s=per_halo,
        voltage_halo_mbit_s=per_halo * config.n_halo,
        power_core_low_w=low_core,
        power_halo_low_w=low_halo,
        power_total_low_w=low_core + low_halo,
        power_core_high_w=high_core,
        power_halo_high_w=high_halo,
        power_total_high_w=high_core + high_halo,
        mass_core_low_kg=li_ion_mass_kg(low_core),
        mass_total_low_kg=li_ion_mass_kg(low_core + low_halo),
        mass_core_high_kg=li_ion_mass_kg(high_core),
        mass_total_high_kg=li_ion_mass_kg(high_core + high_halo),
    )


def evaluate_reference() -> tuple[Shared, tuple[Row, ...]]:
    sky = shared_evaluation()
    return sky, tuple(evaluate_configuration(config, sky) for config in CONFIGURATIONS)


def _md_row(cells: Sequence[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def _table(headers: Sequence[str], body: Sequence[Sequence[str]]) -> str:
    lines = [_md_row(headers), _md_row(["---"] * len(headers))]
    lines.extend(_md_row(row) for row in body)
    return "\n".join(lines)


def geometry_table(rows: Sequence[Row]) -> str:
    headers = (
        "Config",
        "Core",
        "Halo",
        "Radius (m)",
        "N",
        "Baselines",
        "U",
        "Margin",
        "b core (m)",
        "b full (m)",
        "Res core (deg)",
        "Res full (deg)",
    )
    body = [
        (
            row.config.name,
            f"{row.config.nx}x{row.config.ny}",
            str(row.config.n_halo),
            format_fixed(row.config.halo_radius_m, 0),
            str(row.n_total),
            str(row.n_baselines),
            str(row.n_unique_core),
            str(row.redundancy_margin),
            format_fixed(row.b_max_core_m, 3),
            format_fixed(row.b_max_full_m, 3),
            format_fixed(row.theta_core_deg, 3),
            format_fixed(row.theta_full_deg, 3),
        )
        for row in rows
    ]
    caption = (
        "Geometry (calculated). Resolution is lambda/b_max in degrees. "
        "Core shape, halo count, and radius are planning estimates. "
        "U identifies b with -b. Margin = Ncore(Ncore-1)/2 - (Ncore + U)."
    )
    return caption + "\n\n" + _table(headers, body)


def sensitivity_table(rows: Sequence[Row]) -> str:
    headers = (
        "Config",
        "A full (m^2)",
        "A_coll core (m^2)",
        "A_core footprint (m^2)",
        "dS (mJy)",
        "D2n (mK^2)",
        "D2n/D2s",
        "sigma_N (mK)",
    )
    body = [
        (
            row.config.name,
            format_fixed(row.a_coll_full_m2, 0),
            format_fixed(row.a_coll_core_m2, 0),
            format_fixed(row.a_core_m2, 0),
            format_fixed(row.ds_mjy, 3),
            format_sci(row.d2n_mk2),
            format_sci(row.d2n_over_d2s),
            format_fixed(row.sigma_n_mk, 3),
        )
        for row in rows
    ]
    caption = (
        "Sensitivity (calculated). dS is the full-array rms in mJy. "
        "D2n is core-only noise at k = 0.1 Mpc^-1. "
        "D2s = 0.44 mK^2 (calculated, published). "
        "sigma_N is the N-element autocorrelation noise at 16.3 MHz. "
        "Uniform uv coverage is assumed. Foregrounds, sample variance, "
        "and calibration errors are ignored."
    )
    return caption + "\n\n" + _table(headers, body)


def data_table(rows: Sequence[Row]) -> str:
    headers = (
        "Config",
        "Correlator (Mbit/s)",
        "GB per 24 h",
        "Narrowband (kHz)",
        "Voltage/halo (Mbit/s)",
        "Halo aggregate (Mbit/s)",
    )
    body = [
        (
            row.config.name,
            format_fixed(row.rate_mbit_s, 3),
            format_fixed(row.gb_per_24h, 4),
            format_fixed(row.narrowband_khz, 3),
            format_fixed(row.voltage_element_mbit_s, 0),
            format_fixed(row.voltage_halo_mbit_s, 0),
        )
        for row in rows
    ]
    caption = (
        "Data rates (calculated). Correlator output excludes autocorrelations and overhead. "
        "GB uses 1e9 bytes. Narrowband scale is c/(2 pi b_max). "
        "Voltage is Nyquist, 4 bits, two polarizations, per halo element. "
        "FARSIDE relay yardstick: 10 Mbit/s (planning estimate, published)."
    )
    return caption + "\n\n" + _table(headers, body)


def power_table(rows: Sequence[Row]) -> str:
    headers = (
        "Config",
        "P core low (W)",
        "P halo low (W)",
        "P total low (W)",
        "P core high (W)",
        "P halo high (W)",
        "P total high (W)",
        "m core low (kg)",
        "m total low (kg)",
        "m core high (kg)",
        "m total high (kg)",
    )
    body = [
        (
            row.config.name,
            format_watts(row.power_core_low_w),
            format_watts(row.power_halo_low_w),
            format_watts(row.power_total_low_w),
            format_watts(row.power_core_high_w),
            format_watts(row.power_halo_high_w),
            format_watts(row.power_total_high_w),
            format_fixed(row.mass_core_low_kg, 1),
            format_fixed(row.mass_total_low_kg, 1),
            format_fixed(row.mass_core_high_kg, 1),
            format_fixed(row.mass_total_high_kg, 1),
        )
        for row in rows
    ]
    caption = (
        "Continuous-night power and usable-basis Li-ion mass (calculated). "
        "Low 1.25 W/element; high 10.9375 W/element. "
        "Mass uses 354 h, 160 Wh/kg, usable fraction 0.70, discharge efficiency 0.95. "
        "Mass excludes PV, structure, thermal hardware, and cabling. "
        "No separate power allowance is made for halo links or local digitizers. "
        "Halo mass is comparative. DEC-004 covers the core; halo power is undecided."
    )
    return caption + "\n\n" + _table(headers, body)


def table_blocks(rows: Sequence[Row]) -> tuple[str, str, str, str]:
    return (
        geometry_table(rows),
        sensitivity_table(rows),
        data_table(rows),
        power_table(rows),
    )


def render_markdown(shared: Shared, rows: Sequence[Row]) -> str:
    geometry, sensitivity, data, power = table_blocks(rows)
    assumptions = "\n".join(
        [
            "# Pathfinder reference configurations (v1)",
            "",
            "Calculated quantities use `sim.pathfinder_ref`. "
            "Planning-estimate inputs are the three layouts, s = 17 m, "
            "A_eff = 30 m^2 per element per polarization, B = 10 MHz, t = 1000 h, "
            "the global-signal bandwidth of 1 MHz, and the two per-element powers.",
            "",
            "## Shared assumptions",
            "",
            (
                f"z = {format_fixed(Z_EVAL, 0)} (planning estimate). "
                f"nu21 = {NU21_MHZ} MHz (measured). "
                f"nu = {format_fixed(shared.nu_mhz, 6)} MHz (calculated). "
                f"lambda = {format_fixed(shared.wavelength_m, 4)} m (calculated). "
                "Tsys = 5000 K * (nu/50 MHz)^-2.5 (planning estimate, published, "
                "Polidan et al. 2024 eq. 2; also Burns et al. 2019). "
                f"At this frequency Tsys = {format_fixed(shared.tsys_k, 1)} K (calculated). "
                "Sky noise only. One polarization."
            ),
            "",
            (
                f"Flat LCDM, H0 = {H0_KM_S_MPC} km/s/Mpc and Omega_m h^2 = {OMEGA_M_H2} "
                "(measured, published, Mondal and Barkana 2023). "
                f"Omega_m = {format_fixed(shared.omega_m, 6)} (calculated). "
                f"Dc = {format_fixed(shared.dc_mpc, 2)} Mpc "
                f"(calculated, midpoint rule, {DISTANCE_STEPS} steps). "
                f"dDc = {format_fixed(shared.ddc_mpc, 2)} Mpc for B = 10 MHz (calculated). "
                f"b_perp = {format_fixed(shared.b_perp_m, 1)} m at k = 0.1 Mpc^-1 (calculated). "
                "D2s = 0.44 mK^2 (calculated, published, Mondal and Barkana 2023)."
            ),
            "",
            (
                "Global-signal trial at 16.3 MHz, B = 1 MHz (planning estimate), t = 1000 h. "
                f"Tsys = {format_fixed(shared.tsys_global_k, 1)} K (calculated). "
                f"N = 1 radiometer noise = {format_fixed(shared.sigma_1_mk, 3)} mK (calculated). "
                "Absorption depth = 40.2 mK (calculated, published, Mondal and Barkana 2023)."
            ),
            "",
            (
                "The core is much shorter than b_perp, so it samples k = 0.1 Mpc^-1 "
                "mainly along the line of sight. Treat D2n as an order-of-magnitude estimate. "
                "The halo ring is a sizing placeholder. "
                "A_eff is uncertain: Burns et al. 2026 use lambda^2/(4 pi), 32 m^2 at 15 MHz and "
                "4.4 m^2 at 40 MHz (calculated, published), against the constant 30 m^2 used here."
            ),
            "",
            "## Geometry",
            "",
            geometry,
            "",
            "## Sensitivity",
            "",
            sensitivity,
            "",
            "## Data",
            "",
            data,
            "",
            "## Power",
            "",
            power,
            "",
        ]
    )
    return assumptions


CSV_HEADERS: tuple[str, ...] = (
    "config",
    "nx",
    "ny",
    "n_halo",
    "halo_radius_m",
    "n_core",
    "n_total",
    "n_baselines",
    "n_unique_core",
    "redundancy_margin",
    "b_max_core_m",
    "b_max_full_m",
    "theta_core_deg",
    "theta_full_deg",
    "a_coll_full_m2",
    "a_coll_core_m2",
    "a_core_m2",
    "ds_mjy",
    "d2n_mk2",
    "d2n_over_d2s",
    "sigma_n_mk",
    "rate_mbit_s",
    "gb_per_24h",
    "narrowband_khz",
    "voltage_element_mbit_s",
    "voltage_halo_mbit_s",
    "power_core_low_w",
    "power_halo_low_w",
    "power_total_low_w",
    "power_core_high_w",
    "power_halo_high_w",
    "power_total_high_w",
    "mass_core_low_kg",
    "mass_total_low_kg",
    "mass_core_high_kg",
    "mass_total_high_kg",
    "nu_mhz",
    "lambda_m",
    "tsys_k",
    "tsys_global_k",
    "omega_m",
    "dc_mpc",
    "ddc_mpc",
    "b_perp_m",
    "sigma_1_mk",
)


def csv_cells(shared: Shared, row: Row) -> tuple[str, ...]:
    return (
        row.config.name,
        str(row.config.nx),
        str(row.config.ny),
        str(row.config.n_halo),
        format_fixed(row.config.halo_radius_m, 0),
        str(row.n_core),
        str(row.n_total),
        str(row.n_baselines),
        str(row.n_unique_core),
        str(row.redundancy_margin),
        format_fixed(row.b_max_core_m, 3),
        format_fixed(row.b_max_full_m, 3),
        format_fixed(row.theta_core_deg, 3),
        format_fixed(row.theta_full_deg, 3),
        format_fixed(row.a_coll_full_m2, 0),
        format_fixed(row.a_coll_core_m2, 0),
        format_fixed(row.a_core_m2, 0),
        format_fixed(row.ds_mjy, 3),
        format_sci(row.d2n_mk2),
        format_sci(row.d2n_over_d2s),
        format_fixed(row.sigma_n_mk, 3),
        format_fixed(row.rate_mbit_s, 3),
        format_fixed(row.gb_per_24h, 4),
        format_fixed(row.narrowband_khz, 3),
        format_fixed(row.voltage_element_mbit_s, 0),
        format_fixed(row.voltage_halo_mbit_s, 0),
        format_watts(row.power_core_low_w),
        format_watts(row.power_halo_low_w),
        format_watts(row.power_total_low_w),
        format_watts(row.power_core_high_w),
        format_watts(row.power_halo_high_w),
        format_watts(row.power_total_high_w),
        format_fixed(row.mass_core_low_kg, 1),
        format_fixed(row.mass_total_low_kg, 1),
        format_fixed(row.mass_core_high_kg, 1),
        format_fixed(row.mass_total_high_kg, 1),
        format_fixed(shared.nu_mhz, 6),
        format_fixed(shared.wavelength_m, 4),
        format_fixed(shared.tsys_k, 1),
        format_fixed(shared.tsys_global_k, 1),
        format_fixed(shared.omega_m, 6),
        format_fixed(shared.dc_mpc, 2),
        format_fixed(shared.ddc_mpc, 2),
        format_fixed(shared.b_perp_m, 1),
        format_fixed(shared.sigma_1_mk, 3),
    )


def render_csv(shared: Shared, rows: Sequence[Row]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(CSV_HEADERS)
    for row in rows:
        writer.writerow(csv_cells(shared, row))
    return buffer.getvalue()


def write_results(output_dir: str | Path) -> tuple[Path, Path]:
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    shared, rows = evaluate_reference()
    csv_path = directory / CSV_NAME
    md_path = directory / MD_NAME
    csv_path.write_text(render_csv(shared, rows), encoding="utf-8")
    md_path.write_text(render_markdown(shared, rows), encoding="utf-8")
    return csv_path, md_path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python3 -m sim.pathfinder_ref",
        description="Write the pathfinder reference tables (calculated).",
    )
    parser.add_argument(
        "--output-dir",
        default="results",
        help="Directory for pathfinder_ref_v1.csv and pathfinder_ref_v1.md. Default: results.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    csv_path, md_path = write_results(args.output_dir)
    sys.stdout.write(f"{csv_path}\n{md_path}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
