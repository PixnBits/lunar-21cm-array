"""Analytic dipole-on-regolith comparison model, 5-50 MHz.

Impedance is the induced-EMF thin-dipole formula (Balanis) with a sinusoidal
current in a real effective medium. Nothing in this module is a full-wave
or layered-medium electromagnetic simulation, and nothing is a measurement.
Plane-wave attenuation in the regolith is context for loss. It is not a
near-field radiation efficiency. The 30 m^2 pathfinder placeholder is an
input to the comparison and is not replaced.
"""

from __future__ import annotations

import argparse
import csv
import io
import math
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Sequence

from sim.pathfinder_ref import (
    A_EFF_M2,
    B_PS_HZ,
    C_M_S,
    CONFIGURATIONS,
    KB_J_PER_K,
    NU21_MHZ,
    T_INT_S,
    Z_EVAL,
    format_fixed,
    format_sci,
    observed_frequency_hz,
    point_source_rms_mjy,
    system_temperature_k,
)

# Same free-space impedance as sim.emissions_budget.ETA0_OHM.
ETA0_OHM = 376.730313668
EULER = 0.5772156649015328606

# Switch Si/Ci from the power series to the asymptotic expansion.
# At x = 16 the two agree to about 1e-7, tighter than the ohm rounding below.
_SPECIAL_SPLIT = 16.0
SIN_HALF_UNRELIABLE = 0.1
N_THETA = 8192

# FARSIDE quotes eps_r = 3 + 0.005j (Burns et al. 2019). Read here as
# eps'' = 0.005, so tan d = eps'' / eps' = 0.005 / 3.
TAN_D_FARSIDE = 0.005 / 3.0
TAN_D_CHANGE4 = 0.004
TAN_D_CHANGE6 = 0.010
TAN_D_BASELINE = TAN_D_FARSIDE

# Published permittivity cases used as real eps_r inputs.
EPS_SURFACE = 2.05
EPS_FARSIDE = 3.0
EPS_CHANGE4_UPPER = 3.85
EPS_R_CASES: tuple[float, ...] = (EPS_SURFACE, EPS_FARSIDE, EPS_CHANGE4_UPPER)

# Planning estimate. Rotermund et al. 2026 simulate 1 mm wide PEC strips.
WIRE_RADIUS_M = 1.0e-3
WIRE_RADII_M: tuple[float, ...] = (0.5e-3, 1.0e-3, 2.0e-3)

# Published assumptions from Rotermund et al. 2026: Rout and CB are the
# STEREO/WAVES values they quote after Zaslavsky et al. 2011; the noise
# floor is their JFET figure; T_moon is their night value.
ROUT_OHM = 1.0e6
CB_F = 35.0e-12
VN_V_PER_SQRT_HZ = 3.0e-9
T_MOON_K = 100.0
R_LOAD_OHM = 50.0
T_RX_PLANNING_K: tuple[float, ...] = (100.0, 300.0, 1000.0)

# ITU-R P.2170-0 (09/2025) Annex C. Depth is positive downward. The
# recommendation prints minus signs in eq. (C-4) and says the minus sign
# on the depth axis is not shown.
ITU_DENSITY_SCALE = 1.890
ITU_DENSITY_NUM_M = 0.0169
ITU_DENSITY_DEN_M = 0.0290
ITU_EPS_BASE = 1.919
ITU_TAN_A1 = 0.0272
ITU_TAN_A2 = 0.2967
ITU_TAN_B1 = 0.027
ITU_TAN_B2 = 3.058
# Figures 6 and 7 illustrate TiO2 = 4% and FeO = 15%. Not a far-side site value.
ITU_EXAMPLE_TIO2_PERCENT = 4.0
ITU_EXAMPLE_FEO_PERCENT = 15.0
ITU_DEPTHS_M: tuple[float, ...] = (0.0, 0.1, 0.5, 1.0)

FRONT_HIGH_Z = "high_z"
FRONT_50_DIRECT = "50ohm_direct"
FRONT_50_TUNED = "50ohm_tuned"
PLACEMENT_SURFACE = "surface"
PLACEMENT_ELEVATED = "elevated"
FLAG_OK = "ok"
FLAG_UNRELIABLE = "sinusoidal_model_unreliable"
RESULT_CLASS = "calculated"
NA = "na"

CSV_NAME = "dipole_regolith_v1.csv"
MD_NAME = "dipole_regolith_v1.md"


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


def _require_eps_r(value: object) -> float:
    number = _require_finite("eps_r", value)
    if number < 1.0:
        raise ValueError("eps_r must be >= 1")
    return number


def _require_tan_d(value: object) -> float:
    number = _require_finite("tan_d", value)
    if number < 0.0:
        raise ValueError("tan_d must be >= 0")
    return number


def p32_element_count() -> int:
    """P32 element count from the pathfinder configuration."""
    for config in CONFIGURATIONS:
        if config.name == "P32":
            return config.nx * config.ny + config.n_halo
    raise ValueError("P32 configuration is missing")


def study_frequencies_hz() -> tuple[float, ...]:
    """5, 10, 17, z = 51, 30, 40, and 50 MHz. z = 51 uses the pathfinder helper."""
    return (
        5.0e6,
        10.0e6,
        17.0e6,
        observed_frequency_hz(Z_EVAL),
        30.0e6,
        40.0e6,
        50.0e6,
    )


FREQUENCIES_HZ = study_frequencies_hz()


def si(x: float) -> float:
    """Sine integral Si(x) = integral_0^x sin(t)/t dt."""
    value = _require_finite("x", x)
    if value == 0.0:
        return 0.0
    magnitude = _si_positive(abs(value))
    return math.copysign(magnitude, value)


def ci(x: float) -> float:
    """Cosine integral Ci(x) for x > 0."""
    value = _require_finite("x", x)
    if value <= 0.0:
        raise ValueError("x must be positive for Ci")
    return _ci_positive(value)


def _si_positive(x: float) -> float:
    if x < _SPECIAL_SPLIT:
        return _si_series(x)
    f_aux, g_aux = _fg_asymptotic(x)
    return math.pi / 2.0 - f_aux * math.cos(x) - g_aux * math.sin(x)


def _ci_positive(x: float) -> float:
    if x < _SPECIAL_SPLIT:
        return _ci_series(x)
    f_aux, g_aux = _fg_asymptotic(x)
    return f_aux * math.sin(x) - g_aux * math.cos(x)


def _si_series(x: float) -> float:
    term = x
    terms = [term]
    n = 0
    for _ in range(200):
        n += 1
        term *= -x * x * (2 * n - 1) / (2 * n * (2 * n + 1) ** 2)
        terms.append(term)
        if abs(term) < 1e-18 * max(1.0, abs(terms[0])):
            break
    return math.fsum(terms)


def _ci_series(x: float) -> float:
    term = -x * x / 4.0
    terms = [EULER + math.log(x), term]
    n = 1
    for _ in range(200):
        n += 1
        term *= -x * x * (n - 1) / (2.0 * n * n * (2 * n - 1))
        terms.append(term)
        if abs(term) < 1e-18:
            break
    return math.fsum(terms)


def _fg_asymptotic(x: float) -> tuple[float, float]:
    """Auxiliary f and g in the large-x expansion of Si and Ci."""
    inv2 = 1.0 / (x * x)
    f_terms = [1.0 / x]
    while len(f_terms) < 60:
        k = len(f_terms)
        nxt = -f_terms[-1] * (2 * k) * (2 * k - 1) * inv2
        if abs(nxt) > abs(f_terms[-1]):
            break
        f_terms.append(nxt)
    g_terms = [inv2]
    while len(g_terms) < 60:
        k = len(g_terms)
        nxt = -g_terms[-1] * (2 * k + 1) * (2 * k) * inv2
        if abs(nxt) > abs(g_terms[-1]):
            break
        g_terms.append(nxt)
    return math.fsum(f_terms), math.fsum(g_terms)


def regolith_density_g_cm3(depth_m: float) -> float:
    """ITU-R P.2170-0 eq. (C-4) with depth positive, in g/cm^3."""
    depth = _require_finite("depth_m", depth_m)
    if depth < 0.0:
        raise ValueError("depth_m must be >= 0")
    return ITU_DENSITY_SCALE * (ITU_DENSITY_NUM_M + depth) / (ITU_DENSITY_DEN_M + depth)


def regolith_eps_real(density_g_cm3: float) -> float:
    """ITU-R P.2170-0 eq. (C-6): eps' = 1.919^rho, rho in g/cm^3."""
    density = _require_positive("density_g_cm3", density_g_cm3)
    return ITU_EPS_BASE**density


def regolith_loss_tangent(
    frequency_hz: float,
    density_g_cm3: float,
    s_percent: float,
) -> float:
    """ITU-R P.2170-0 eq. (C-7). S = %TiO2 + %FeO. Frequency is in Hz."""
    freq = _require_positive("frequency_hz", frequency_hz)
    density = _require_positive("density_g_cm3", density_g_cm3)
    mineral = _require_finite("s_percent", s_percent)
    if mineral < 0.0:
        raise ValueError("s_percent must be >= 0")
    f_ghz = freq / 1.0e9
    exponent = (ITU_TAN_A1 * f_ghz + ITU_TAN_A2) * density + ITU_TAN_B1 * mineral - ITU_TAN_B2
    return 10.0**exponent


def effective_permittivity(eps_r: float, placement: str) -> float:
    """Interface eps_eff. Surface: (1+eps_r)/2. Elevated: 1."""
    eps = _require_eps_r(eps_r)
    if placement == PLACEMENT_SURFACE:
        return 0.5 * (1.0 + eps)
    if placement == PLACEMENT_ELEVATED:
        return 1.0
    raise ValueError("placement must be 'surface' or 'elevated'")


def refractive_index(eps_eff: float) -> float:
    value = _require_finite("eps_eff", eps_eff)
    if value < 1.0:
        raise ValueError("eps_eff must be >= 1")
    return math.sqrt(value)


def wavelength_eff_m(frequency_hz: float, n_eff: float) -> float:
    freq = _require_positive("frequency_hz", frequency_hz)
    index = _require_finite("n_eff", n_eff)
    if index <= 0.0:
        raise ValueError("n_eff must be positive")
    return C_M_S / freq / index


def sky_fraction(eps_r: float) -> float:
    """F_sky = 1 / (1 + eps_r^(3/2)). Published power partition, applied here."""
    eps = _require_eps_r(eps_r)
    return 1.0 / (1.0 + eps**1.5)


def power_attenuation_length_m(frequency_hz: float, eps_r: float, tan_d: float) -> float:
    """Plane-wave power attenuation length 1/(2 alpha), in metres.

    alpha = (2 pi f/c) * sqrt(eps_r/2) * sqrt(sqrt(1+tan^2 d) - 1).
    A lossless medium returns inf. This is not a dipole radiation efficiency.
    """
    freq = _require_positive("frequency_hz", frequency_hz)
    eps = _require_eps_r(eps_r)
    loss = _require_tan_d(tan_d)
    if loss == 0.0:
        return math.inf
    root = math.sqrt(math.sqrt(1.0 + loss * loss) - 1.0)
    alpha = (2.0 * math.pi * freq / C_M_S) * math.sqrt(eps / 2.0) * root
    return 1.0 / (2.0 * alpha)


@dataclass(frozen=True)
class FeedImpedance:
    r_ohm: float
    x_ohm: float
    sin_half: float

    @property
    def unreliable(self) -> bool:
        return abs(self.sin_half) < SIN_HALF_UNRELIABLE


def dipole_impedance(
    frequency_hz: float,
    length_m: float,
    radius_m: float,
    eps_eff: float,
) -> FeedImpedance:
    """Feed impedance of a thin center-fed dipole. Induced EMF, sinusoidal current.

    k and eta use eps_eff. Resistance and reactance are referred to the feed
    current by dividing by sin^2(k L/2). The braces are the induced-EMF
    integrals for a sinusoidal current (Balanis), including Ci(2 k a^2 / L).
    """
    freq = _require_positive("frequency_hz", frequency_hz)
    length = _require_positive("length_m", length_m)
    radius = _require_positive("radius_m", radius_m)
    index = refractive_index(eps_eff)
    k = 2.0 * math.pi * freq / C_M_S * index
    eta = ETA0_OHM / index
    kl = k * length
    s = math.sin(0.5 * kl)
    brace_r = (
        EULER
        + math.log(kl)
        - ci(kl)
        + 0.5 * math.sin(kl) * (si(2.0 * kl) - 2.0 * si(kl))
        + 0.5
        * math.cos(kl)
        * (EULER + math.log(0.5 * kl) + ci(2.0 * kl) - 2.0 * ci(kl))
    )
    brace_x = (
        2.0 * si(kl)
        + math.cos(kl) * (2.0 * si(kl) - si(2.0 * kl))
        - math.sin(kl) * (2.0 * ci(kl) - ci(2.0 * kl) - ci(2.0 * k * radius * radius / length))
    )
    r_m = (eta / (2.0 * math.pi)) * brace_r
    x_m = (eta / (4.0 * math.pi)) * brace_x
    if r_m < 0.0:
        if r_m > -1.0e-9:
            r_m = 0.0
        else:
            raise ValueError("induced-EMF resistance is negative")
    if abs(s) < 1.0e-12:
        return FeedImpedance(math.inf, math.inf, s)
    return FeedImpedance(r_m / (s * s), x_m / (s * s), s)


def mismatch_efficiency(r_a: float, x_a: float, r_l: float, x_l: float) -> float:
    """Power mismatch eta_m = 4 R_A R_L / ((R_A+R_L)^2 + (X_A+X_L)^2)."""
    resistance = _require_finite("r_a", r_a)
    reactance = _require_finite("x_a", x_a)
    load_r = _require_finite("r_l", r_l)
    load_x = _require_finite("x_l", x_l)
    if resistance < 0.0:
        raise ValueError("r_a must be >= 0")
    if load_r <= 0.0:
        raise ValueError("r_l must be positive")
    if math.isinf(resistance):
        return 0.0
    numerator = 4.0 * resistance * load_r
    denominator = (resistance + load_r) ** 2 + (reactance + load_x) ** 2
    if denominator == 0.0:
        raise ValueError("mismatch denominator is zero")
    eta = numerator / denominator
    if eta < 0.0:
        if eta > -1.0e-12:
            return 0.0
        raise ValueError("mismatch efficiency is negative")
    if eta > 1.0:
        if eta < 1.0 + 1.0e-9:
            return 1.0
        raise ValueError("mismatch efficiency exceeds 1")
    return eta


def receiver_impedance(frequency_hz: float) -> complex:
    """Zrec = 1 / (1/Rout + j omega CB)."""
    freq = _require_positive("frequency_hz", frequency_hz)
    omega = 2.0 * math.pi * freq
    return 1.0 / (1.0 / ROUT_OHM + 1j * omega * CB_F)


def divider_power_factor(z_antenna: complex, z_receiver: complex) -> float:
    """|Zrec / (Zrec + Z_A)|^2. Not a power-match efficiency."""
    if not isinstance(z_antenna, complex) or not isinstance(z_receiver, complex):
        raise ValueError("impedances must be complex")
    denominator = z_receiver + z_antenna
    if denominator == 0:
        raise ValueError("voltage divider denominator is zero")
    return abs(z_receiver / denominator) ** 2


def referred_receiver_temperature_k(r_ohm: float, divider: float) -> float:
    """T_rx_ref = v_n^2 / (4 kB R_A) / |Zrec/(Zrec+Z_A)|^2."""
    resistance = _require_finite("r_ohm", r_ohm)
    factor = _require_finite("divider", divider)
    if resistance <= 0.0:
        raise ValueError("r_ohm must be positive")
    if factor <= 0.0:
        raise ValueError("divider must be positive")
    return VN_V_PER_SQRT_HZ**2 / (4.0 * KB_J_PER_K * resistance * factor)


def _power_pattern(theta: float, beta: float) -> float:
    if theta <= 0.0 or theta >= math.pi:
        return 0.0
    cosine = math.cos(theta)
    numerator = -2.0 * math.sin(0.5 * beta * (cosine + 1.0)) * math.sin(0.5 * beta * (cosine - 1.0))
    return (numerator / math.sin(theta)) ** 2


@lru_cache(maxsize=None)
def sinusoidal_directivity(beta: float) -> float:
    """Directivity of a sinusoidal dipole. Free-space pattern form at electrical length beta = k L/2."""
    electrical = _require_finite("beta", beta)
    if electrical <= 0.0:
        raise ValueError("beta must be positive")
    n_steps = N_THETA
    step = math.pi / n_steps
    total = _power_pattern(0.0, electrical) * math.sin(0.0)
    total += _power_pattern(math.pi, electrical) * math.sin(math.pi)
    fmax = 0.0
    for index in range(1, n_steps):
        theta = index * step
        pattern = _power_pattern(theta, electrical)
        weight = 4.0 if index % 2 else 2.0
        total += weight * pattern * math.sin(theta)
        if pattern > fmax:
            fmax = pattern
    integral = total * step / 3.0
    if fmax <= 0.0 or integral <= 0.0:
        raise ValueError("directivity pattern integral is not positive")
    return 2.0 * fmax / integral


@lru_cache(maxsize=None)
def _resonance(length_m: float, radius_m: float, eps_eff: float) -> tuple[float, float, float]:
    """First X=0 crossing from below, plus R and X at that frequency."""
    length = _require_positive("length_m", length_m)
    radius = _require_positive("radius_m", radius_m)
    f_lo = 0.5e6
    f_hi = 80.0e6
    n_steps = 4000
    previous_f: float | None = None
    previous_x: float | None = None
    for index_step in range(n_steps + 1):
        freq = f_lo + (f_hi - f_lo) * index_step / n_steps
        impedance = dipole_impedance(freq, length, radius, eps_eff)
        if abs(impedance.sin_half) < 1.0e-8 or not math.isfinite(impedance.x_ohm):
            previous_f = None
            previous_x = None
            continue
        if previous_x is not None and previous_f is not None and previous_x < 0.0 <= impedance.x_ohm:
            lo = previous_f
            hi = freq
            for _ in range(80):
                mid = 0.5 * (lo + hi)
                mid_x = dipole_impedance(mid, length, radius, eps_eff).x_ohm
                if mid_x >= 0.0:
                    hi = mid
                else:
                    lo = mid
            found = 0.5 * (lo + hi)
            at = dipole_impedance(found, length, radius, eps_eff)
            return found, at.r_ohm, at.x_ohm
        previous_f = freq
        previous_x = impedance.x_ohm
    raise ValueError("resonance frequency not found")


def resonance_hz(length_m: float, radius_m: float, eps_eff: float) -> float:
    """Lowest frequency at which feed reactance crosses zero from negative."""
    return _resonance(length_m, radius_m, eps_eff)[0]


def ideal_halfwave_hz(length_m: float, n_eff: float) -> float:
    length = _require_positive("length_m", length_m)
    index = _require_finite("n_eff", n_eff)
    if index <= 0.0:
        raise ValueError("n_eff must be positive")
    return C_M_S / (2.0 * length * index)


@dataclass(frozen=True)
class ElementOption:
    option_id: str
    length_m: float
    height_m: float
    placement: str
    front_ends: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.option_id not in {"E1", "E2", "E3", "E4"}:
            raise ValueError("option_id is not a study option")
        _require_positive("length_m", self.length_m)
        height = _require_finite("height_m", self.height_m)
        if height < 0.0:
            raise ValueError("height_m must be >= 0")
        if self.placement not in {PLACEMENT_SURFACE, PLACEMENT_ELEVATED}:
            raise ValueError("placement must be 'surface' or 'elevated'")
        if not self.front_ends:
            raise ValueError("front_ends must not be empty")


# E3 height is a planning estimate. Rotermund et al. find that at 1 m the
# feed impedance is insensitive to eps_r, so E3 uses free-space k and eta.
OPTIONS: tuple[ElementOption, ...] = (
    ElementOption("E1", 10.0, 0.0, PLACEMENT_SURFACE, (FRONT_HIGH_Z,)),
    ElementOption(
        "E2",
        5.0,
        0.0,
        PLACEMENT_SURFACE,
        (FRONT_HIGH_Z, FRONT_50_DIRECT, FRONT_50_TUNED),
    ),
    ElementOption(
        "E3",
        10.0,
        1.0,
        PLACEMENT_ELEVATED,
        (FRONT_HIGH_Z, FRONT_50_DIRECT, FRONT_50_TUNED),
    ),
    ElementOption("E4", 10.0, 0.0, PLACEMENT_SURFACE, (FRONT_50_DIRECT, FRONT_50_TUNED)),
)


def require_option(option_id: str) -> ElementOption:
    if not isinstance(option_id, str):
        raise ValueError("option must be a string")
    for option in OPTIONS:
        if option.option_id == option_id:
            return option
    raise ValueError("option must be one of E1, E2, E3, E4")


def _match_model(front_end: str) -> str:
    if front_end == FRONT_HIGH_Z:
        return "voltage_divider"
    if front_end == FRONT_50_DIRECT:
        return "direct_50ohm"
    if front_end == FRONT_50_TUNED:
        return "conjugate_50ohm"
    raise ValueError("front_end must be high_z, 50ohm_direct, or 50ohm_tuned")


def _geometries() -> tuple[ElementOption, ...]:
    """E1, E2, and E3. E4 repeats the E1 geometry with a 50 ohm front end."""
    return tuple(option for option in OPTIONS if option.option_id != "E4")


@dataclass(frozen=True)
class PerformanceRow:
    option_id: str
    front_end: str
    match_model: str
    length_m: float
    height_m: float
    placement: str
    eps_r: float
    eps_eff: float
    n_eff: float
    frequency_hz: float
    lambda0_m: float
    lambda_eff_m: float
    radius_m: float
    r_ohm: float
    x_ohm: float
    sin_half: float
    model_flag: str
    f_res_hz: float
    f_half_ideal_hz: float
    f_half_fs_hz: float
    r_at_resonance_ohm: float
    eta_m: float | None
    divider_power: float | None
    f_sky_lower: float
    f_sky_upper: float
    directivity: float
    a_em_fs_m2: float
    a_match_sky_lower_m2: float
    a_match_sky_upper_m2: float
    eta_rad_upper: float
    eta_rad_lower: float
    a_del_eta1_lower_m2: float
    a_del_eta1_upper_m2: float
    a_del_eta_rad_lower_m2: float
    l_att_baseline_m: float
    l_att_004_m: float
    l_att_010_m: float
    t_sky_k: float
    t_a_lower_k: float
    t_a_upper_k: float
    v_ratio_lower: float | None
    v_ratio_upper: float | None
    t_rx_ref_k: float | None
    sky_noise_dominated: str
    ratio_ta_over_trxref_lower: float | None
    ratio_ta_over_trxref_upper: float | None
    ratio_tsky_transfer_eta1: float | None
    ta_eta_m_lower_k: float | None
    ta_eta_m_upper_k: float | None
    above_trx100: str
    above_trx300: str
    above_trx1000: str
    ds_placeholder_mjy: float
    ds_highz_eta1_lower_mjy: float | None
    ds_highz_eta1_upper_mjy: float | None
    ds_highz_eta_lower_mjy: float | None
    ds_trx100_lower_mjy: float | None
    ds_trx300_lower_mjy: float | None
    ds_trx1000_lower_mjy: float | None
    ds_trx100_upper_mjy: float | None
    ds_trx300_upper_mjy: float | None
    ds_trx1000_upper_mjy: float | None
    ratio_tsky_etam_trx100: float | None
    ratio_tsky_etam_trx300: float | None
    ratio_tsky_etam_trx1000: float | None


def _finite(name: str, value: float) -> float:
    if not math.isfinite(value):
        raise ValueError(f"{name} is not finite")
    return value


def _yes_bound(lower: float, upper: float, threshold: float) -> str:
    low_yes = lower > threshold
    high_yes = upper > threshold
    if low_yes and high_yes:
        return "yes"
    if not low_yes and not high_yes:
        return "no"
    return "bounds_differ"


def build_row(
    option: ElementOption,
    front_end: str,
    eps_r: float,
    frequency_hz: float,
    radius_m: float = WIRE_RADIUS_M,
) -> PerformanceRow:
    """One analytic row. Invalid option/front-end pairs raise ValueError."""
    if front_end not in option.front_ends:
        raise ValueError(f"{option.option_id} does not include front end {front_end}")
    eps = _require_eps_r(eps_r)
    freq = _require_positive("frequency_hz", frequency_hz)
    radius = _require_positive("radius_m", radius_m)
    eps_eff = effective_permittivity(eps, option.placement)
    n_eff = refractive_index(eps_eff)
    lam0 = C_M_S / freq
    lam_eff = lam0 / n_eff
    impedance = dipole_impedance(freq, option.length_m, radius, eps_eff)
    _finite("r_ohm", impedance.r_ohm)
    _finite("x_ohm", impedance.x_ohm)
    beta = math.pi * option.length_m / lam_eff
    directivity = sinusoidal_directivity(beta)
    a_em = directivity * lam0 * lam0 / (4.0 * math.pi)
    f_lower = sky_fraction(eps)
    f_upper = f_lower if option.placement == PLACEMENT_SURFACE else 1.0
    a_match_lower = a_em * f_lower
    a_match_upper = a_em * f_upper
    eta_rad_upper = 1.0
    eta_rad_lower = f_lower
    t_sky = system_temperature_k(freq)
    t_lower = f_lower * t_sky + (1.0 - f_lower) * T_MOON_K
    t_upper = f_upper * t_sky + (1.0 - f_upper) * T_MOON_K
    found_hz, r_res, _x_res = _resonance(option.length_m, radius, eps_eff)
    f_half = ideal_halfwave_hz(option.length_m, n_eff)
    f_free = ideal_halfwave_hz(option.length_m, 1.0)
    l_base = power_attenuation_length_m(freq, eps, TAN_D_BASELINE)
    l_004 = power_attenuation_length_m(freq, eps, TAN_D_CHANGE4)
    l_010 = power_attenuation_length_m(freq, eps, TAN_D_CHANGE6)
    count = p32_element_count()
    ds_placeholder = point_source_rms_mjy(t_sky, A_EFF_M2, count, B_PS_HZ, T_INT_S)

    eta_m: float | None = None
    divider: float | None = None
    if front_end == FRONT_HIGH_Z:
        divider = divider_power_factor(
            complex(impedance.r_ohm, impedance.x_ohm),
            receiver_impedance(freq),
        )
        transfer = 1.0
    else:
        x_load = 0.0 if front_end == FRONT_50_DIRECT else -impedance.x_ohm
        eta_m = mismatch_efficiency(impedance.r_ohm, impedance.x_ohm, R_LOAD_OHM, x_load)
        transfer = eta_m

    def delivered(area_match: float, eta_rad: float) -> float:
        if front_end == FRONT_HIGH_Z:
            return area_match * eta_rad
        assert eta_m is not None
        return area_match * eta_m * eta_rad

    v_lo = v_hi = t_rx_ref = None
    ratio_ta_lo = ratio_ta_hi = ratio_transfer = None
    ta_eta_lo = ta_eta_hi = None
    above_100 = above_300 = above_1000 = NA
    ds_hz_lo = ds_hz_hi = ds_hz_pessim = None
    ds_100_lo = ds_300_lo = ds_1000_lo = None
    ds_100_hi = ds_300_hi = ds_1000_hi = None
    ratio_100 = ratio_300 = ratio_1000 = None
    dominated = NA

    if front_end == FRONT_HIGH_Z:
        assert divider is not None
        t_rx_ref = referred_receiver_temperature_k(impedance.r_ohm, divider)
        v_scale = 4.0 * KB_J_PER_K * impedance.r_ohm * divider / VN_V_PER_SQRT_HZ**2
        v_lo = v_scale * t_lower
        v_hi = v_scale * t_upper
        ratio_ta_lo = t_lower / t_rx_ref
        ratio_ta_hi = t_upper / t_rx_ref
        ratio_transfer = t_sky * eta_rad_upper * divider / t_rx_ref
        dominated = _yes_bound(t_lower, t_upper, t_rx_ref)

        def ds_high(t_ant: float, area_match: float, eta_rad: float) -> float:
            assert t_rx_ref is not None
            return point_source_rms_mjy(
                t_ant + t_rx_ref,
                area_match * eta_rad,
                count,
                B_PS_HZ,
                T_INT_S,
            )

        ds_hz_lo = ds_high(t_lower, a_match_lower, eta_rad_upper)
        ds_hz_hi = ds_high(t_upper, a_match_upper, eta_rad_upper)
        ds_hz_pessim = ds_high(t_lower, a_match_lower, eta_rad_lower)
    else:
        assert eta_m is not None
        ta_eta_lo = t_lower * eta_m
        ta_eta_hi = t_upper * eta_m
        above_100 = _yes_bound(ta_eta_lo, ta_eta_hi, T_RX_PLANNING_K[0])
        above_300 = _yes_bound(ta_eta_lo, ta_eta_hi, T_RX_PLANNING_K[1])
        above_1000 = _yes_bound(ta_eta_lo, ta_eta_hi, T_RX_PLANNING_K[2])
        ratio_100 = t_sky * eta_rad_upper * eta_m / T_RX_PLANNING_K[0]
        ratio_300 = t_sky * eta_rad_upper * eta_m / T_RX_PLANNING_K[1]
        ratio_1000 = t_sky * eta_rad_upper * eta_m / T_RX_PLANNING_K[2]

        def ds_ohm(t_ant: float, area_match: float, eta_rad: float, t_rx: float) -> float:
            assert eta_m is not None
            return point_source_rms_mjy(
                t_ant + t_rx / eta_m,
                area_match * eta_rad,
                count,
                B_PS_HZ,
                T_INT_S,
            )

        ds_100_lo = ds_ohm(t_lower, a_match_lower, eta_rad_upper, T_RX_PLANNING_K[0])
        ds_300_lo = ds_ohm(t_lower, a_match_lower, eta_rad_upper, T_RX_PLANNING_K[1])
        ds_1000_lo = ds_ohm(t_lower, a_match_lower, eta_rad_upper, T_RX_PLANNING_K[2])
        ds_100_hi = ds_ohm(t_upper, a_match_upper, eta_rad_upper, T_RX_PLANNING_K[0])
        ds_300_hi = ds_ohm(t_upper, a_match_upper, eta_rad_upper, T_RX_PLANNING_K[1])
        ds_1000_hi = ds_ohm(t_upper, a_match_upper, eta_rad_upper, T_RX_PLANNING_K[2])

    flag = FLAG_UNRELIABLE if impedance.unreliable else FLAG_OK
    return PerformanceRow(
        option_id=option.option_id,
        front_end=front_end,
        match_model=_match_model(front_end),
        length_m=option.length_m,
        height_m=option.height_m,
        placement=option.placement,
        eps_r=eps,
        eps_eff=eps_eff,
        n_eff=n_eff,
        frequency_hz=freq,
        lambda0_m=lam0,
        lambda_eff_m=lam_eff,
        radius_m=radius,
        r_ohm=impedance.r_ohm,
        x_ohm=impedance.x_ohm,
        sin_half=impedance.sin_half,
        model_flag=flag,
        f_res_hz=found_hz,
        f_half_ideal_hz=f_half,
        f_half_fs_hz=f_free,
        r_at_resonance_ohm=r_res,
        eta_m=eta_m,
        divider_power=divider,
        f_sky_lower=f_lower,
        f_sky_upper=f_upper,
        directivity=directivity,
        a_em_fs_m2=a_em,
        a_match_sky_lower_m2=a_match_lower,
        a_match_sky_upper_m2=a_match_upper,
        eta_rad_upper=eta_rad_upper,
        eta_rad_lower=eta_rad_lower,
        a_del_eta1_lower_m2=delivered(a_match_lower, eta_rad_upper),
        a_del_eta1_upper_m2=delivered(a_match_upper, eta_rad_upper),
        a_del_eta_rad_lower_m2=delivered(a_match_lower, eta_rad_lower),
        l_att_baseline_m=l_base,
        l_att_004_m=l_004,
        l_att_010_m=l_010,
        t_sky_k=t_sky,
        t_a_lower_k=t_lower,
        t_a_upper_k=t_upper,
        v_ratio_lower=v_lo,
        v_ratio_upper=v_hi,
        t_rx_ref_k=t_rx_ref,
        sky_noise_dominated=dominated,
        ratio_ta_over_trxref_lower=ratio_ta_lo,
        ratio_ta_over_trxref_upper=ratio_ta_hi,
        ratio_tsky_transfer_eta1=ratio_transfer,
        ta_eta_m_lower_k=ta_eta_lo,
        ta_eta_m_upper_k=ta_eta_hi,
        above_trx100=above_100,
        above_trx300=above_300,
        above_trx1000=above_1000,
        ds_placeholder_mjy=ds_placeholder,
        ds_highz_eta1_lower_mjy=ds_hz_lo,
        ds_highz_eta1_upper_mjy=ds_hz_hi,
        ds_highz_eta_lower_mjy=ds_hz_pessim,
        ds_trx100_lower_mjy=ds_100_lo,
        ds_trx300_lower_mjy=ds_300_lo,
        ds_trx1000_lower_mjy=ds_1000_lo,
        ds_trx100_upper_mjy=ds_100_hi,
        ds_trx300_upper_mjy=ds_300_hi,
        ds_trx1000_upper_mjy=ds_1000_hi,
        ratio_tsky_etam_trx100=ratio_100,
        ratio_tsky_etam_trx300=ratio_300,
        ratio_tsky_etam_trx1000=ratio_1000,
    )


def evaluate_study(radius_m: float = WIRE_RADIUS_M) -> tuple[PerformanceRow, ...]:
    """Rows ordered by option, front end, eps_r, then frequency."""
    radius = _require_positive("radius_m", radius_m)
    rows: list[PerformanceRow] = []
    for option in OPTIONS:
        for front in option.front_ends:
            for eps in EPS_R_CASES:
                for freq in FREQUENCIES_HZ:
                    rows.append(build_row(option, front, eps, freq, radius))
    return tuple(rows)


def _fmt_opt(value: float | None, formatter) -> str:
    if value is None:
        return NA
    if isinstance(value, float) and math.isinf(value):
        return "inf"
    return formatter(value)


def _fmt_ohm(value: float) -> str:
    return format_fixed(value, 4)


def _fmt_mhz(frequency_hz: float) -> str:
    return format_fixed(frequency_hz / 1.0e6, 6)


def _fmt_area(value: float) -> str:
    return format_fixed(value, 4)


def _fmt_dim(value: float) -> str:
    return format_fixed(value, 6)


def _fmt_k(value: float) -> str:
    return format_fixed(value, 3)


def _fmt_mjy(value: float) -> str:
    return format_fixed(value, 4)


def _fmt_ratio(value: float) -> str:
    return format_fixed(value, 4)


def _fmt_len_m(value: float) -> str:
    return format_fixed(value, 3)


def _fmt_att(value: float) -> str:
    return _fmt_opt(value, lambda number: format_fixed(number, 3))


def _ratio(model: float | None, placeholder: float) -> float | None:
    if model is None:
        return None
    return model / placeholder


CSV_HEADERS: tuple[str, ...] = (
    "option",
    "front_end",
    "match_model",
    "length_m",
    "height_m",
    "placement",
    "eps_r",
    "eps_eff",
    "n_eff",
    "frequency_mhz",
    "lambda0_m",
    "lambda_eff_m",
    "wire_radius_mm",
    "r_ohm",
    "x_ohm",
    "abs_sin_kl_over_2",
    "model_flag",
    "f_res_mhz",
    "f_half_ideal_mhz",
    "f_half_freespace_mhz",
    "shift_ideal_vs_fs_mhz",
    "shift_res_vs_fs_mhz",
    "r_at_resonance_ohm",
    "eta_m",
    "divider_power",
    "f_sky_lower",
    "f_sky_upper",
    "directivity",
    "a_em_fs_m2",
    "a_match_sky_lower_m2",
    "a_match_sky_upper_m2",
    "eta_rad_upper",
    "eta_rad_lower",
    "a_del_eta1_lower_m2",
    "a_del_eta1_upper_m2",
    "a_del_eta_rad_lower_m2",
    "a_placeholder_m2",
    "l_att_baseline_m",
    "l_att_tand_0p004_m",
    "l_att_tand_0p010_m",
    "t_sky_k",
    "t_moon_k",
    "t_a_lower_k",
    "t_a_upper_k",
    "v_out_over_vn_sq_lower",
    "v_out_over_vn_sq_upper",
    "t_rx_ref_k",
    "sky_noise_dominated",
    "ratio_ta_over_trxref_lower",
    "ratio_ta_over_trxref_upper",
    "ratio_tsky_transfer_eta1",
    "ta_eta_m_lower_k",
    "ta_eta_m_upper_k",
    "above_trx100",
    "above_trx300",
    "above_trx1000",
    "ds_placeholder_mjy",
    "ds_highz_eta1_lower_mjy",
    "ds_highz_eta1_upper_mjy",
    "ds_ratio_highz_eta1_lower",
    "ds_ratio_highz_eta1_upper",
    "ds_highz_eta_lower_mjy",
    "ds_ratio_highz_eta_lower",
    "ds_trx100_lower_mjy",
    "ds_trx300_lower_mjy",
    "ds_trx1000_lower_mjy",
    "ds_trx100_upper_mjy",
    "ds_trx300_upper_mjy",
    "ds_trx1000_upper_mjy",
    "ratio_tsky_etam_trx100",
    "ratio_tsky_etam_trx300",
    "ratio_tsky_etam_trx1000",
    "result_class",
)


def csv_cells(row: PerformanceRow) -> tuple[str, ...]:
    placeholder = row.ds_placeholder_mjy
    return (
        row.option_id,
        row.front_end,
        row.match_model,
        _fmt_len_m(row.length_m),
        _fmt_len_m(row.height_m),
        row.placement,
        format_fixed(row.eps_r, 2),
        _fmt_dim(row.eps_eff),
        _fmt_dim(row.n_eff),
        _fmt_mhz(row.frequency_hz),
        format_fixed(row.lambda0_m, 4),
        format_fixed(row.lambda_eff_m, 4),
        _fmt_len_m(row.radius_m * 1.0e3),
        _fmt_ohm(row.r_ohm),
        _fmt_ohm(row.x_ohm),
        _fmt_dim(abs(row.sin_half)),
        row.model_flag,
        _fmt_mhz(row.f_res_hz),
        _fmt_mhz(row.f_half_ideal_hz),
        _fmt_mhz(row.f_half_fs_hz),
        _fmt_mhz(row.f_half_ideal_hz - row.f_half_fs_hz),
        _fmt_mhz(row.f_res_hz - row.f_half_fs_hz),
        _fmt_ohm(row.r_at_resonance_ohm),
        _fmt_opt(row.eta_m, _fmt_dim),
        _fmt_opt(row.divider_power, _fmt_dim),
        _fmt_dim(row.f_sky_lower),
        _fmt_dim(row.f_sky_upper),
        _fmt_dim(row.directivity),
        _fmt_area(row.a_em_fs_m2),
        _fmt_area(row.a_match_sky_lower_m2),
        _fmt_area(row.a_match_sky_upper_m2),
        _fmt_dim(row.eta_rad_upper),
        _fmt_dim(row.eta_rad_lower),
        _fmt_area(row.a_del_eta1_lower_m2),
        _fmt_area(row.a_del_eta1_upper_m2),
        _fmt_area(row.a_del_eta_rad_lower_m2),
        _fmt_area(A_EFF_M2),
        _fmt_att(row.l_att_baseline_m),
        _fmt_att(row.l_att_004_m),
        _fmt_att(row.l_att_010_m),
        _fmt_k(row.t_sky_k),
        _fmt_k(T_MOON_K),
        _fmt_k(row.t_a_lower_k),
        _fmt_k(row.t_a_upper_k),
        _fmt_opt(row.v_ratio_lower, format_sci),
        _fmt_opt(row.v_ratio_upper, format_sci),
        _fmt_opt(row.t_rx_ref_k, _fmt_k),
        row.sky_noise_dominated,
        _fmt_opt(row.ratio_ta_over_trxref_lower, format_sci),
        _fmt_opt(row.ratio_ta_over_trxref_upper, format_sci),
        _fmt_opt(row.ratio_tsky_transfer_eta1, format_sci),
        _fmt_opt(row.ta_eta_m_lower_k, _fmt_k),
        _fmt_opt(row.ta_eta_m_upper_k, _fmt_k),
        row.above_trx100,
        row.above_trx300,
        row.above_trx1000,
        _fmt_mjy(placeholder),
        _fmt_opt(row.ds_highz_eta1_lower_mjy, _fmt_mjy),
        _fmt_opt(row.ds_highz_eta1_upper_mjy, _fmt_mjy),
        _fmt_opt(_ratio(row.ds_highz_eta1_lower_mjy, placeholder), _fmt_ratio),
        _fmt_opt(_ratio(row.ds_highz_eta1_upper_mjy, placeholder), _fmt_ratio),
        _fmt_opt(row.ds_highz_eta_lower_mjy, _fmt_mjy),
        _fmt_opt(_ratio(row.ds_highz_eta_lower_mjy, placeholder), _fmt_ratio),
        _fmt_opt(row.ds_trx100_lower_mjy, _fmt_mjy),
        _fmt_opt(row.ds_trx300_lower_mjy, _fmt_mjy),
        _fmt_opt(row.ds_trx1000_lower_mjy, _fmt_mjy),
        _fmt_opt(row.ds_trx100_upper_mjy, _fmt_mjy),
        _fmt_opt(row.ds_trx300_upper_mjy, _fmt_mjy),
        _fmt_opt(row.ds_trx1000_upper_mjy, _fmt_mjy),
        _fmt_opt(row.ratio_tsky_etam_trx100, format_sci),
        _fmt_opt(row.ratio_tsky_etam_trx300, format_sci),
        _fmt_opt(row.ratio_tsky_etam_trx1000, format_sci),
        RESULT_CLASS,
    )


def render_csv(rows: Sequence[PerformanceRow]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(CSV_HEADERS)
    for row in rows:
        writer.writerow(csv_cells(row))
    return buffer.getvalue()


def _md_row(cells: Sequence[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def _table(headers: Sequence[str], body: Sequence[Sequence[str]]) -> str:
    lines = [_md_row(headers), _md_row(["---"] * len(headers))]
    lines.extend(_md_row(row) for row in body)
    return "\n".join(lines)


def _block(title: str, caption: str, headers: Sequence[str], body: Sequence[Sequence[str]]) -> str:
    return f"## {title}\n\n{caption}\n\n{_table(headers, body)}\n"


def _itu_table() -> str:
    mineral = ITU_EXAMPLE_TIO2_PERCENT + ITU_EXAMPLE_FEO_PERCENT
    headers = ["depth_m", "rho_g_cm3", "eps_real"] + [
        f"tan_d_{_fmt_mhz(freq)}" for freq in FREQUENCIES_HZ
    ]
    body = []
    for depth in ITU_DEPTHS_M:
        density = regolith_density_g_cm3(depth)
        eps = regolith_eps_real(density)
        cells = [
            _fmt_len_m(depth),
            format_fixed(density, 4),
            format_fixed(eps, 4),
        ]
        for freq in FREQUENCIES_HZ:
            cells.append(
                _fmt_dim(regolith_loss_tangent(freq, density, mineral))
            )
        body.append(tuple(cells))
    caption = (
        "ITU-R P.2170-0 Annex C regolith properties (calculated from the published relations). "
        "Depth is positive in metres. Density uses the positive-depth form of eq. (C-4). "
        "eps' = 1.919^rho (eq. C-6), independent of frequency and temperature from 1 MHz to 37 GHz (published). "
        "tan d uses eq. (C-7) at S = 19, the sum of the TiO2 = 4% and FeO = 15% values in Figures 6 and 7 "
        "(published example). That composition is not a far-side site measurement. "
        "A far-side value of S: not found in the sources reviewed. "
        "Column frequencies are the study frequencies in MHz."
    )
    return _block("Regolith properties from ITU-R P.2170-0", caption, headers, body)


def _published_table() -> str:
    headers = ("Quantity", "Value", "Source", "Label")
    body = (
        (
            "Surface density, Hayne profile",
            "1.10 g/cm3",
            "Dasgupta 2026, citing Hayne et al.",
            "published",
        ),
        (
            "Deep density, Hayne profile",
            "1.80 g/cm3",
            "Dasgupta 2026, citing Hayne et al.",
            "published",
        ),
        (
            "eps' at 1.10 and 1.80 g/cm3",
            "2.05 and 3.23",
            "Dasgupta 2026",
            "published",
        ),
        (
            "ChaSTE mean, upper 10 cm",
            "1.94 g/cm3, eps' about 3.5",
            "Dasgupta 2026",
            "published",
        ),
        (
            "Hayne profile, same 10 cm",
            "1.43 g/cm3, eps' about 2.5",
            "Dasgupta 2026",
            "published",
        ),
        (
            "Chang'E-4 regolith, 500 MHz",
            "eps' 2.64-3.85, tan d 0.0032-0.0044",
            "Dasgupta 2026",
            "published",
        ),
        (
            "Chang'E-4 upper 30 cm",
            "2.35 +/- 0.20 and 2.78 +/- 0.01",
            "Dasgupta 2026, two analyses",
            "published",
        ),
        (
            "Chang'E-6",
            "eps' 2.22 +/- 0.72, tan d 0.010 +/- 0.002",
            "Dasgupta 2026",
            "published",
        ),
        (
            "FARSIDE half-space",
            "3 + 0.005j",
            "Burns et al. 2019, citing Carrier, Olhoeft and Mendell 1991",
            "published",
        ),
        (
            "tan d read from 3 + 0.005j",
            "0.005/3 = 0.001667",
            "This study. eps'' = 0.005.",
            "calculated from the published complex value",
        ),
        (
            "Loss tangent below 0.2 GHz",
            "not fixed by sample measurements",
            "Dasgupta 2026",
            "published",
        ),
        (
            "ROLSES-1 regolith permittivity",
            "not found in the sources reviewed",
            "Hibbard et al. 2025",
            "not found in the sources reviewed",
        ),
    )
    caption = (
        "Published regolith values used as inputs or context. "
        "Olhoeft and Strangway 1975 and the Lunar Sourcebook primary tables were not reviewed directly. "
        "They are cited only as cited by ITU-R P.2170-0, FARSIDE, and Dasgupta. "
        "Saliwanchik et al. 2024 was not reviewed for this study."
    )
    return _block("Published far-side and sample values", caption, headers, body)


def _interface_table() -> str:
    headers = (
        "placement",
        "eps_r",
        "eps_eff",
        "n_eff",
        "F_sky_lower",
        "F_sky_upper",
        "f_half_10m_MHz",
        "f_half_5m_MHz",
        "shift_10m_vs_fs_MHz",
    )
    body = []
    for placement in (PLACEMENT_SURFACE, PLACEMENT_ELEVATED):
        for eps in EPS_R_CASES:
            eps_eff = effective_permittivity(eps, placement)
            n_eff = refractive_index(eps_eff)
            f_lo = sky_fraction(eps)
            f_hi = f_lo if placement == PLACEMENT_SURFACE else 1.0
            f10 = ideal_halfwave_hz(10.0, n_eff)
            f5 = ideal_halfwave_hz(5.0, n_eff)
            f10_fs = ideal_halfwave_hz(10.0, 1.0)
            body.append(
                (
                    placement,
                    format_fixed(eps, 2),
                    _fmt_dim(eps_eff),
                    _fmt_dim(n_eff),
                    _fmt_dim(f_lo),
                    _fmt_dim(f_hi),
                    _fmt_mhz(f10),
                    _fmt_mhz(f5),
                    _fmt_mhz(f10 - f10_fs),
                )
            )
    caption = (
        "Interface shortening (calculated). Surface eps_eff = (1 + eps_r) / 2. "
        "Elevated eps_eff = 1, a free-space wavelength approximation. "
        "n_eff = sqrt(eps_eff). Ideal half-wave frequency is c / (2 L n_eff). "
        "The shift is that frequency minus the free-space ideal c / (2 L), for L = 10 m. "
        "eps_r inputs are published values used as cases: 2.05 (Dasgupta surface), "
        "3.00 (FARSIDE nominal, baseline), 3.85 (upper Chang'E-4 regolith range). "
        "F_sky_lower = 1 / (1 + eps_r^1.5), the published eps_r^(3/2) power partition applied as an analytic approximation. "
        "For the elevated case, F_sky from a 1 m height: not found in the sources reviewed. "
        "The bracket is the surface value and 1. "
        "Accuracy of F_sky for a horizontal dipole on regolith requires full-wave verification."
    )
    return _block("Interface permittivity and sky fraction", caption, headers, body)


def _resonance_table(rows: Sequence[PerformanceRow]) -> str:
    headers = (
        "geometry",
        "eps_r",
        "f_res_MHz",
        "f_half_ideal_MHz",
        "f_half_fs_MHz",
        "shift_ideal_MHz",
        "shift_res_MHz",
        "R_at_res_ohm",
    )
    seen: set[tuple[str, str]] = set()
    body = []
    for row in rows:
        if row.front_end not in {FRONT_HIGH_Z, FRONT_50_DIRECT}:
            continue
        if row.option_id == "E4":
            continue
        key = (row.option_id, format_fixed(row.eps_r, 2))
        if key in seen:
            continue
        if row.frequency_hz != FREQUENCIES_HZ[0]:
            continue
        seen.add(key)
        geometry = f"{row.option_id} L={_fmt_len_m(row.length_m)} m {row.placement}"
        body.append(
            (
                geometry,
                format_fixed(row.eps_r, 2),
                _fmt_mhz(row.f_res_hz),
                _fmt_mhz(row.f_half_ideal_hz),
                _fmt_mhz(row.f_half_fs_hz),
                _fmt_mhz(row.f_half_ideal_hz - row.f_half_fs_hz),
                _fmt_mhz(row.f_res_hz - row.f_half_fs_hz),
                _fmt_ohm(row.r_at_resonance_ohm),
            )
        )
    caption = (
        "First feed-reactance zero, scanned from below and refined by bisection (calculated). "
        "Wire radius is 1 mm (planning estimate). "
        "f_half_ideal = c / (2 L n_eff). f_half_fs = c / (2 L). "
        "shift_ideal is f_half_ideal - f_half_fs. shift_res is f_res - f_half_fs. "
        "E4 uses the E1 geometry. Elevated resonance does not depend on eps_r in this approximation. "
        "This zero is the sinusoidal-model resonance. It is not a measured resonance and not a full-wave resonance."
    )
    return _block("Resonance shift", caption, headers, body)


def _performance_table(rows: Sequence[PerformanceRow]) -> str:
    headers = (
        "option",
        "front_end",
        "eps_r",
        "f_MHz",
        "R_ohm",
        "X_ohm",
        "flag",
        "eta_m",
        "divider",
        "F_lo",
        "F_hi",
        "D",
        "A_match_lo",
        "A_match_hi",
        "A_del_eta1_lo",
        "A_del_eta1_hi",
        "A_del_rad_lo",
        "A_30",
    )
    body = [
        (
            row.option_id,
            row.front_end,
            format_fixed(row.eps_r, 2),
            _fmt_mhz(row.frequency_hz),
            _fmt_ohm(row.r_ohm),
            _fmt_ohm(row.x_ohm),
            row.model_flag,
            _fmt_opt(row.eta_m, _fmt_dim),
            _fmt_opt(row.divider_power, _fmt_dim),
            _fmt_dim(row.f_sky_lower),
            _fmt_dim(row.f_sky_upper),
            _fmt_dim(row.directivity),
            _fmt_area(row.a_match_sky_lower_m2),
            _fmt_area(row.a_match_sky_upper_m2),
            _fmt_area(row.a_del_eta1_lower_m2),
            _fmt_area(row.a_del_eta1_upper_m2),
            _fmt_area(row.a_del_eta_rad_lower_m2),
            _fmt_area(A_EFF_M2),
        )
        for row in rows
    ]
    caption = (
        "Impedance, mismatch, sky fraction, and effective area (calculated analytic approximation; not a full-wave result). "
        "Areas are m^2. A_match = D lambda0^2 / (4 pi) times F_sky. "
        "D is the sinusoidal free-space pattern at beta = k_eff L/2, integrated numerically. "
        "For a 50 ohm front end, A_del = A_match * eta_m * eta_rad. "
        "For the high-impedance front end, A_del = A_match * eta_rad. "
        "The voltage divider scales signal and sky noise together, so it is not applied to A_del. "
        "eta_m is the power-match efficiency. It is na for the high-impedance front end, which is not characterized by power-match efficiency. "
        "Its figure of merit is the voltage division and the amplifier voltage noise. "
        "A_del_eta1 uses eta_rad = 1 (lossless upper bound). "
        "A_del_rad_lo uses eta_rad = F_sky_lower (pessimistic lower bound: power launched into the regolith is absorbed). "
        "On a surface row the two F_sky bounds are equal, so the two eta_rad = 1 areas are equal. "
        "The lower-bound area multiplies by F_sky twice because F_sky is inside both A_match and eta_rad, by the definitions above. "
        "A_30 = 30 m^2 is the pathfinder placeholder (planning estimate, published) and is not replaced by these areas. "
        "Rows with flag sinusoidal_model_unreliable have |sin(k L/2)| < 0.1. They are not design values. "
        "Wire radius is 1 mm (planning estimate). Baseline tan d does not enter this table."
    )
    return _block("Impedance, mismatch, and effective area", caption, headers, body)


def _flagged_table(rows: Sequence[PerformanceRow]) -> str:
    headers = ("option", "front_end", "eps_r", "f_MHz", "abs_sin", "R_ohm", "X_ohm")
    body = [
        (
            row.option_id,
            row.front_end,
            format_fixed(row.eps_r, 2),
            _fmt_mhz(row.frequency_hz),
            _fmt_dim(abs(row.sin_half)),
            _fmt_ohm(row.r_ohm),
            _fmt_ohm(row.x_ohm),
        )
        for row in rows
        if row.model_flag == FLAG_UNRELIABLE
    ]
    caption = (
        "Rows flagged sinusoidal_model_unreliable (calculated). "
        "The feed current of the assumed sinusoid is near zero, so the feed impedance is not a design value. "
        "These rows remain in the CSV. They are omitted from design comparisons in the study note."
    )
    return _block("Unreliable sinusoidal-model rows", caption, headers, body)


def _loss_table(rows: Sequence[PerformanceRow]) -> str:
    headers = (
        "eps_r",
        "f_MHz",
        "F_sky",
        "eta_rad_upper",
        "eta_rad_lower",
        "L_att_baseline_m",
        "L_att_0p004_m",
        "L_att_0p010_m",
    )
    seen: set[tuple[str, str]] = set()
    body = []
    for row in rows:
        if row.option_id != "E1":
            continue
        key = (format_fixed(row.eps_r, 2), _fmt_mhz(row.frequency_hz))
        if key in seen:
            continue
        seen.add(key)
        body.append(
            (
                format_fixed(row.eps_r, 2),
                _fmt_mhz(row.frequency_hz),
                _fmt_dim(row.f_sky_lower),
                _fmt_dim(row.eta_rad_upper),
                _fmt_dim(row.eta_rad_lower),
                _fmt_att(row.l_att_baseline_m),
                _fmt_att(row.l_att_004_m),
                _fmt_att(row.l_att_010_m),
            )
        )
    caption = (
        "Radiation-efficiency bounds and plane-wave power attenuation length (calculated). "
        "eta_rad_upper = 1. eta_rad_lower = F_sky. "
        "Neither bound depends on tan d in this analytic treatment. "
        "L_att = 1 / (2 alpha) for a plane wave in the regolith. "
        "Baseline tan d is 0.005/3. The other columns use 0.004 (Chang'E-4) and 0.010 (Chang'E-6), both published. "
        "A near-field dielectric-loss efficiency for a dipole on lossy regolith: not computed here. "
        "L_att is context. It is not eta_rad."
    )
    return _block("Radiation-efficiency bounds and attenuation length", caption, headers, body)


def _sky_table(rows: Sequence[PerformanceRow]) -> str:
    headers = (
        "option",
        "eps_r",
        "f_MHz",
        "flag",
        "T_A_lo_K",
        "T_A_hi_K",
        "T_rx_ref_K",
        "T_A/T_rx_lo",
        "T_A/T_rx_hi",
        "(Vout/vn)^2_lo",
        "dominated",
        "Tsky*div/T_rx",
    )
    body = [
        (
            row.option_id,
            format_fixed(row.eps_r, 2),
            _fmt_mhz(row.frequency_hz),
            row.model_flag,
            _fmt_k(row.t_a_lower_k),
            _fmt_k(row.t_a_upper_k),
            _fmt_opt(row.t_rx_ref_k, _fmt_k),
            _fmt_opt(row.ratio_ta_over_trxref_lower, format_sci),
            _fmt_opt(row.ratio_ta_over_trxref_upper, format_sci),
            _fmt_opt(row.v_ratio_lower, format_sci),
            row.sky_noise_dominated,
            _fmt_opt(row.ratio_tsky_transfer_eta1, format_sci),
        )
        for row in rows
        if row.front_end == FRONT_HIGH_Z
    ]
    caption = (
        "High-impedance sky-noise dominance (calculated). "
        "T_A = F_sky T_sky + (1 - F_sky) T_moon. T_sky is system_temperature_k (FV24 law, planning estimate, published). "
        "T_moon = 100 K (published assumption, Rotermund et al. 2026). "
        "V_oc^2/Hz = 4 kB T_A R_A. V_out^2 = V_oc^2 |Zrec/(Zrec+Z_A)|^2. "
        "v_n = 3 nV/sqrt(Hz) (published assumption, Rotermund et al. 2026). "
        "T_rx_ref = v_n^2 / (4 kB R_A) / |divider|^2, referred to the antenna terminals. "
        "Sky-noise dominated means T_A > T_rx_ref. bounds_differ means the elevated F_sky bracket straddles the threshold. "
        "Tsky*div/T_rx is T_sky * eta_rad * |divider|^2 / T_rx_ref at eta_rad = 1. "
        "The divider is in that numerator and already inside T_rx_ref. "
        "The dominance test used for the study is T_A / T_rx_ref. "
        "A 50 ohm LNA noise temperature: not found in the sources reviewed. It is not in this table."
    )
    return _block("Sky-noise dominance, high-Z front end", caption, headers, body)


def _ohm_table(rows: Sequence[PerformanceRow]) -> str:
    headers = (
        "option",
        "front_end",
        "eps_r",
        "f_MHz",
        "flag",
        "eta_m",
        "TA*eta_m_lo_K",
        "TA*eta_m_hi_K",
        ">100K",
        ">300K",
        ">1000K",
        "dS_100_lo",
        "dS_300_lo",
        "dS_1000_lo",
        "Tsky*eta_m/300K",
    )
    body = [
        (
            row.option_id,
            row.front_end,
            format_fixed(row.eps_r, 2),
            _fmt_mhz(row.frequency_hz),
            row.model_flag,
            _fmt_opt(row.eta_m, _fmt_dim),
            _fmt_opt(row.ta_eta_m_lower_k, _fmt_k),
            _fmt_opt(row.ta_eta_m_upper_k, _fmt_k),
            row.above_trx100,
            row.above_trx300,
            row.above_trx1000,
            _fmt_opt(row.ds_trx100_lower_mjy, _fmt_mjy),
            _fmt_opt(row.ds_trx300_lower_mjy, _fmt_mjy),
            _fmt_opt(row.ds_trx1000_lower_mjy, _fmt_mjy),
            _fmt_opt(row.ratio_tsky_etam_trx300, format_sci),
        )
        for row in rows
        if row.front_end != FRONT_HIGH_Z
    ]
    caption = (
        "50 ohm comparison (calculated). "
        "eta_m = 4 R_A R_L / ((R_A+R_L)^2 + (X_A+X_L)^2) with R_L = 50 ohm. "
        "Direct rows use X_L = 0. Tuned rows use X_L = -X_A (conjugate reactance, planning case). "
        "T_A eta_m is compared with T_rx = 100 K, 300 K, and 1000 K (planning estimates). "
        "A measured 50 ohm LNA noise temperature: not found in the sources reviewed. "
        "dS uses T_sys = T_A + T_rx/eta_m and A_sky = A_match * eta_rad with eta_rad = 1 and F_sky_lower. "
        "N = 32, B = 10 MHz, t = 1000 h. "
        "Tsky*eta_m/300K is T_sky * eta_rad * eta_m / 300 K at eta_rad = 1. "
        "Flagged rows are not design values."
    )
    return _block("50 ohm receiver comparison", caption, headers, body)


def _ds_table(rows: Sequence[PerformanceRow]) -> str:
    headers = (
        "option",
        "front_end",
        "eps_r",
        "f_MHz",
        "flag",
        "dS_placeholder",
        "dS_highz_eta1_lo",
        "dS_highz_eta1_hi",
        "ratio_lo",
        "ratio_hi",
        "dS_highz_pessim",
        "ratio_pessim",
        "dS_50_300_lo",
        "ratio_50_300_lo",
    )
    body = []
    for row in rows:
        placeholder = row.ds_placeholder_mjy
        ratio_50 = _ratio(row.ds_trx300_lower_mjy, placeholder)
        body.append(
            (
                row.option_id,
                row.front_end,
                format_fixed(row.eps_r, 2),
                _fmt_mhz(row.frequency_hz),
                row.model_flag,
                _fmt_mjy(placeholder),
                _fmt_opt(row.ds_highz_eta1_lower_mjy, _fmt_mjy),
                _fmt_opt(row.ds_highz_eta1_upper_mjy, _fmt_mjy),
                _fmt_opt(_ratio(row.ds_highz_eta1_lower_mjy, placeholder), _fmt_ratio),
                _fmt_opt(_ratio(row.ds_highz_eta1_upper_mjy, placeholder), _fmt_ratio),
                _fmt_opt(row.ds_highz_eta_lower_mjy, _fmt_mjy),
                _fmt_opt(_ratio(row.ds_highz_eta_lower_mjy, placeholder), _fmt_ratio),
                _fmt_opt(row.ds_trx300_lower_mjy, _fmt_mjy),
                _fmt_opt(ratio_50, _fmt_ratio),
            )
        )
    caption = (
        "P32 point-source rms (calculated). "
        "dS = 2 kB T_sys / (A_sky sqrt(N (N-1) B t)), N = 32, B = 10 MHz, t = 1000 h, in mJy. "
        "The placeholder uses A_eff = 30 m^2 and T_sys = T_sky. "
        "At 27.315495 MHz that placeholder is 11.040 mJy at three decimal places. "
        "High-Z rows use T_sys = T_A + T_rx_ref and A_sky = A_match * eta_rad. "
        "dS_highz_eta1 uses eta_rad = 1. dS_highz_pessim uses eta_rad = F_sky_lower. "
        "50 ohm rows leave the high-Z columns na. dS_50_300_lo uses T_rx = 300 K (planning estimate), eta_rad = 1, and F_sky_lower. "
        "ratio is dS_model / dS_placeholder. "
        "These analytic sensitivities are not substituted for the DEC-005 placeholder. "
        "Flagged rows are not design values."
    )
    return _block("P32 sensitivity against the 30 m^2 placeholder", caption, headers, body)


def _eps_sensitivity_table(rows: Sequence[PerformanceRow]) -> str:
    headers = (
        "option",
        "front_end",
        "eps_r",
        "f_MHz",
        "flag",
        "R_ohm",
        "X_ohm",
        "A_del_eta1_lo",
        "dS_highz_or_300",
        "ratio_to_placeholder",
    )
    target = observed_frequency_hz(Z_EVAL)
    body = []
    for row in rows:
        if row.frequency_hz != target:
            continue
        if row.front_end == FRONT_HIGH_Z:
            model = row.ds_highz_eta1_lower_mjy
        elif row.front_end == FRONT_50_TUNED:
            model = row.ds_trx300_lower_mjy
        else:
            continue
        body.append(
            (
                row.option_id,
                row.front_end,
                format_fixed(row.eps_r, 2),
                _fmt_mhz(row.frequency_hz),
                row.model_flag,
                _fmt_ohm(row.r_ohm),
                _fmt_ohm(row.x_ohm),
                _fmt_area(row.a_del_eta1_lower_m2),
                _fmt_opt(model, _fmt_mjy),
                _fmt_opt(_ratio(model, row.ds_placeholder_mjy), _fmt_ratio),
            )
        )
    caption = (
        "Sensitivity to eps_r at z = 51 (calculated). "
        "High-Z rows and the conjugate-tuned 50 ohm rows are shown. "
        "dS for high-Z uses eta_rad = 1 and T_rx_ref. "
        "dS for the tuned 50 ohm rows uses T_rx = 300 K (planning estimate) and eta_rad = 1. "
        "The three eps_r values are the published cases 2.05, 3.00, and 3.85. "
        "Elevated impedance does not change with eps_r in this model. F_sky and T_A do. "
        "Flagged rows are not design values."
    )
    return _block("Sensitivity to regolith permittivity", caption, headers, body)


def _length_lna_table(rows: Sequence[PerformanceRow]) -> str:
    headers = (
        "option",
        "front_end",
        "length_m",
        "height_m",
        "f_MHz",
        "flag",
        "R_ohm",
        "X_ohm",
        "A_del_eta1",
        "dS_mjy",
        "ratio",
    )
    wanted = {5.0e6, observed_frequency_hz(Z_EVAL), 30.0e6, 50.0e6}
    body = []
    for row in rows:
        if abs(row.eps_r - EPS_FARSIDE) > 1.0e-12:
            continue
        if row.frequency_hz not in wanted:
            continue
        if row.front_end == FRONT_50_DIRECT:
            continue
        if row.front_end == FRONT_HIGH_Z:
            model = row.ds_highz_eta1_lower_mjy
        else:
            model = row.ds_trx300_lower_mjy
        body.append(
            (
                row.option_id,
                row.front_end,
                _fmt_len_m(row.length_m),
                _fmt_len_m(row.height_m),
                _fmt_mhz(row.frequency_hz),
                row.model_flag,
                _fmt_ohm(row.r_ohm),
                _fmt_ohm(row.x_ohm),
                _fmt_area(row.a_del_eta1_lower_m2),
                _fmt_opt(model, _fmt_mjy),
                _fmt_opt(_ratio(model, row.ds_placeholder_mjy), _fmt_ratio),
            )
        )
    caption = (
        "Sensitivity to length, height, and front end at eps_r = 3.00 (calculated). "
        "E1 is the 10 m surface high-Z baseline. E2 is the 5 m surface dipole. "
        "E3 is the 10 m dipole at 1 m (planning estimate). E4 is the 10 m surface dipole into 50 ohm, conjugate tuned, with T_rx = 300 K (planning estimate). "
        "Direct 50 ohm rows are in the 50 ohm table. "
        "High-Z dS uses eta_rad = 1. "
        "For E3, F_sky_lower is the surface value; the upper bracket is in the area table. "
        "The 30 MHz elevated rows are flagged and are not design values. "
        "eta_rad bounds do not depend on tan d. Length and front end do not change L_att."
    )
    return _block("Sensitivity to length, height, and LNA", caption, headers, body)


def _radius_tables() -> str:
    res_headers = ("geometry", "eps_r", "radius_mm", "f_res_MHz", "R_ohm", "X_ohm")
    res_body = []
    x_headers = ["geometry", "eps_r", "f_MHz"] + [f"X_{_fmt_len_m(radius * 1.0e3)}mm" for radius in WIRE_RADII_M]
    x_body = []
    for option in _geometries():
        for eps in EPS_R_CASES:
            eps_eff = effective_permittivity(eps, option.placement)
            geometry = f"{option.option_id} {option.placement} {_fmt_len_m(option.length_m)} m"
            for radius in WIRE_RADII_M:
                found, r_res, x_res = _resonance(option.length_m, radius, eps_eff)
                res_body.append(
                    (
                        geometry,
                        format_fixed(eps, 2),
                        _fmt_len_m(radius * 1.0e3),
                        _fmt_mhz(found),
                        _fmt_ohm(r_res),
                        _fmt_ohm(x_res),
                    )
                )
            if abs(eps - EPS_FARSIDE) > 1.0e-12:
                continue
            for freq in FREQUENCIES_HZ:
                cells = [geometry, format_fixed(eps, 2), _fmt_mhz(freq)]
                for radius in WIRE_RADII_M:
                    impedance = dipole_impedance(freq, option.length_m, radius, eps_eff)
                    cells.append(_fmt_ohm(impedance.x_ohm))
                x_body.append(tuple(cells))
    res_caption = (
        "Resonance versus wire radius (calculated). Radii 0.5 mm, 1 mm, and 2 mm are planning estimates. "
        "The induced-EMF resistance formula used here does not depend on radius. "
        "Reactance and the X = 0 frequency do. "
        "E4 shares the E1 geometry. This is not a full-wave thickness correction."
    )
    x_caption = (
        "Feed reactance versus wire radius at eps_r = 3.00 (calculated, planning radii). "
        "Resistance is unchanged across the three radii in this formula. "
        "A cell near antiresonance, where |sin(k L/2)| < 0.1, is not a design value. "
        "The 10 m elevated geometry is near one wavelength at 30 MHz."
    )
    return (
        _block("Sensitivity of resonance to wire radius", res_caption, res_headers, res_body)
        + "\n"
        + _block("Sensitivity of reactance to wire radius", x_caption, x_headers, x_body)
    )


def render_markdown(rows: Sequence[PerformanceRow]) -> str:
    n_flag = sum(1 for row in rows if row.model_flag == FLAG_UNRELIABLE)
    nu = observed_frequency_hz(Z_EVAL)
    t_sky = system_temperature_k(nu)
    ds = point_source_rms_mjy(t_sky, A_EFF_M2, p32_element_count(), B_PS_HZ, T_INT_S)
    preamble = "\n".join(
        [
            "# Dipole on regolith, analytic model (v1)",
            "",
            "Calculated quantities use `sim.dipole_regolith`. "
            "They are analytic approximations. They are not full-wave electromagnetic simulations and not measurements. "
            "The result class on every CSV row is `calculated`.",
            "",
            (
                f"nu21 = {NU21_MHZ} MHz (measured). z = {format_fixed(Z_EVAL, 0)} (planning estimate). "
                f"The z = 51 frequency is {_fmt_mhz(nu)} MHz (calculated). "
                f"P32 has {p32_element_count()} elements (calculated from the pathfinder configuration). "
                f"Placeholder dS at that frequency is {_fmt_mjy(ds)} mJy, which is "
                f"{format_fixed(ds, 3)} mJy at three decimal places (calculated). "
                f"Flagged rows in this grid: {n_flag} (calculated)."
            ),
            "",
            "Limits of the calculation. "
            "The current is sinusoidal. The surface dipole uses eps_eff = (1 + eps_r) / 2 and eta = eta0 / n_eff. "
            "The elevated dipole uses free-space wavelength and eta0. "
            "Loss tangent does not enter the impedance. "
            "F_sky is the published power-partition formula applied as an approximation. "
            "eta_rad is bounded by 1 and by F_sky, not computed from a loss integral. "
            "Rows with |sin(k L/2)| < 0.1 are marked sinusoidal_model_unreliable and are not design values. "
            "Analytic areas are not a substitute for the 30 m^2 placeholder.",
            "",
            _itu_table(),
            _published_table(),
            _interface_table(),
            _resonance_table(rows),
            _performance_table(rows),
            _flagged_table(rows),
            _loss_table(rows),
            _sky_table(rows),
            _ohm_table(rows),
            _ds_table(rows),
            _eps_sensitivity_table(rows),
            _length_lna_table(rows),
            _radius_tables(),
        ]
    )
    return preamble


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


def write_results(output_dir: str | Path) -> tuple[Path, Path]:
    directory = prepare_output_dir(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    if not directory.is_dir():
        raise ValueError(f"output-dir is not a directory: {directory}")
    rows = evaluate_study()
    csv_path = directory / CSV_NAME
    md_path = directory / MD_NAME
    csv_path.write_text(render_csv(rows), encoding="utf-8", newline="\n")
    md_path.write_text(render_markdown(rows), encoding="utf-8", newline="\n")
    return csv_path, md_path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python3 -m sim.dipole_regolith",
        description=(
            "Write the analytic dipole-on-regolith tables (calculated). "
            "These tables are not full-wave electromagnetic simulations."
        ),
    )
    parser.add_argument(
        "--output-dir",
        default="results",
        help="Directory for dipole_regolith_v1.csv and dipole_regolith_v1.md. Default: results.",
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
