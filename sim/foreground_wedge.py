"""Foreground wedge and chromatic-calibration leakage for the P32 array.

The study does not change an adopted decision and it does not close an issue.

Wedge slopes use the delay mapping of Datta, Bowman and Carilli 2010,
Morales et al. 2012, Parsons et al. 2012, and Pober et al. 2014. H0 is kept
in the slope. Repo k is Mpc^-1. The Pober et al. 2014 Table 2 buffer of
0.1 h Mpc^-1 is converted with h = H0/100.

Noise on the spherically averaged power spectrum is scaled by 1/sqrt(f),
where f is the fraction of modes the layout samples on the |k| shell that
sit outside the wedge. The full-shell fraction is reported and is not the
factor applied to D2n.

Chromatic leakage uses the placement-tolerance redundant-calibration
residuals on the same draws. The normal matrix does not depend on the
right-hand side pivot path, so each solve is a matrix-vector product with
the particular solution from solve_normal. The delay transform is then
applied to every core baseline.
"""

from __future__ import annotations

import argparse
import csv
import io
import math
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from sim.beamformer_cal import (
    N_REALIZATIONS,
    RESULT_CALCULATED,
    RESULT_PLANNING,
    RESULT_PUBLISHED,
    SKY_SOURCES,
    _align_phases,
    _draw_gains,
    _perturb,
    _project,
    antenna_bases,
    build_core_system,
    clock_frequencies_hz,
    make_rng,
    p32_configuration,
    sky_visibility,
    solve_gains,
    solve_normal,
)
from sim.dipole_regolith import _power_pattern, require_option
from sim.intercluster_scaling import (
    ANALYTIC_E1,
    COMPACT,
    FULLWAVE,
    INCOHERENT,
    INTEGRATION_H,
    PLACEHOLDER,
    THRESHOLDS,
    VISIBILITY,
    _cargo,
    _element_baselines,
    _integration_s,
    _noise,
    _require_anchors,
    _scaled_noise,
    _threshold_count,
)
from sim.pathfinder_ref import (
    BASELINE_TOL_M,
    A_EFF_M2,
    B_PS_HZ,
    BAND_HI_MHZ,
    BAND_LO_MHZ,
    C_M_S,
    D2S_MK2,
    H0_KM_S_MPC,
    K_PER_MPC,
    NU21_MHZ,
    SPACING_M,
    T_INT_S,
    Z_EVAL,
    comoving_distance_mpc,
    e_of_z,
    evaluate_reference,
    format_fixed,
    format_sci,
    grid_coordinates,
    halo_coordinates,
    hubble_distance_mpc,
    max_baseline_m,
    observed_frequency_hz,
    omega_matter,
    perpendicular_baseline_m,
    system_temperature_k,
    wavelength_m,
)
from sim.delivery_relay import check_dec005_battery
from sim.placement_tolerance import (
    _budget_from_points,
    _dex_metres,
    _freq_tag,
    _leakage,
    _signal_mK,
    _sigma_tag,
)

CSV_NAME = "foreground_wedge_v1.csv"
MD_NAME = "foreground_wedge_v1.md"
DOC_NAME = "foreground-wedge-v1.md"

# Published Pober et al. 2014 Table 2 buffer, in h Mpc^-1.
POBER_BUFFER_H = 0.1
# 4-term Blackman-Harris coefficients used as the delay taper.
BH_COEFFS = (0.35875, 0.48829, 0.14128, 0.01168)
N_CHAN = 21
# Shell half-width for the k = K_PER_MPC comparison. Planning estimate.
SHELL_HALF = 0.5 * K_PER_MPC
K_GRID = (
    0.5 * K_PER_MPC,
    K_PER_MPC,
    2.0 * K_PER_MPC,
    5.0 * K_PER_MPC,
    10.0 * K_PER_MPC,
)
SIGMA_GRID = (
    1.0e-10,
    1.0e-9,
    3.0e-9,
    1.0e-8,
    3.0e-8,
    1.0e-7,
    3.0e-7,
    1.0e-6,
    3.0e-6,
    1.0e-5,
)
# Off-zenith control. Direction cosines are fixed; flux is 1.
SKY_ONE: tuple[tuple[float, float, float], ...] = ((0.3, 0.2, 1.0),)
SKY_FOUR = "four"
SKY_ONE_NAME = "one"
SKY_MANY_NAME = "many"
# Diagnostic delay bin used for the high-delay fraction. Planning estimate of "fast".
HIGH_DELAY_BIN = 4
DIAG_SIGMA_M = 1.0e-6
# Convergence grid. Fewer realizations than the budget, stated on the diagnostic row.
CONV_N_REAL = 4
CONV_CHANNELS = (11, 21, 41)
SCALE_LO_M = 1.0e-8
SCALE_HI_M = 1.0e-6
SCALE_FACTOR = (SCALE_HI_M / SCALE_LO_M) ** 2
LINE_PRIMARY = "primary_beam"
LINE_HORIZON = "horizon"
LINE_MODERATE = "moderate"
LINE_PESSIMISTIC = "pessimistic"
WEDGE_LINES = (LINE_PRIMARY, LINE_HORIZON, LINE_MODERATE, LINE_PESSIMISTIC)
LINE_NONE = "none"
BUDGET_H1 = "chromatic_horizon_snr1"
BUDGET_H5 = "chromatic_horizon_snr5"
BUDGET_B1 = "chromatic_buffer_snr1"
BUDGET_B5 = "chromatic_buffer_snr5"

CSV_HEADERS = (
    "record",
    "item",
    "case",
    "quantity",
    "value",
    "unit",
    "result_class",
)

ROOT = Path(__file__).resolve().parents[1]
PLACEMENT_CSV = ROOT / "results" / "placement_tolerance_v1.csv"

# Coherent no-wedge counts at 10000 h, SNR = 1, from intercluster_scaling.
_LOCK_10000_SNR1 = {
    PLACEHOLDER: 12896,
    FULLWAVE: 69888,
    ANALYTIC_E1: 182674,
}
_LOCK_PLACEHOLDER_SNR5 = 64477


def _hubble_h() -> float:
    return H0_KM_S_MPC / 100.0


def buffer_mpc_inv() -> float:
    """0.1 h Mpc^-1 converted to Mpc^-1. Repo k is Mpc^-1."""
    return POBER_BUFFER_H * _hubble_h()


def wedge_slope(dc_mpc: float, z: float, sin_theta: float, omega_m: float | None = None) -> float:
    """k_parallel / k_perp = Dc * H0 * E(z) * sin(theta) / (c * (1+z)).

    H0/c = 1/D_H with D_H = hubble_distance_mpc(). The product H0/c is in
    Mpc^-1, Dc is in Mpc, and the slope is dimensionless. The shorthand
    Dc E(z) / (c (1+z)) omits this H0.
    """
    matter = omega_matter() if omega_m is None else omega_m
    redshift = float(z)
    if redshift <= -1.0:
        raise ValueError("z must be greater than -1")
    sine = float(sin_theta)
    if sine < 0.0 or sine > 1.0:
        raise ValueError("sin(theta) must lie in [0, 1]")
    return dc_mpc * e_of_z(redshift, matter) * sine / (hubble_distance_mpc() * (1.0 + redshift))


def k_parallel_mpc(z: float, tau_s: float, omega_m: float | None = None) -> float:
    """k_parallel in Mpc^-1 from delay in seconds.

    k_parallel = 2 pi nu21 H0 E(z) tau / (c (1+z)^2), with H0/c = 1/D_H.
    """
    matter = omega_matter() if omega_m is None else omega_m
    redshift = float(z)
    nu21_hz = NU21_MHZ * 1.0e6
    return (
        2.0
        * math.pi
        * nu21_hz
        * (1.0 / hubble_distance_mpc())
        * e_of_z(redshift, matter)
        * float(tau_s)
        / (1.0 + redshift) ** 2
    )


def k_perpendicular_mpc(baseline_m: float, wavelength: float, dc_mpc: float) -> float:
    """k_perp = 2 pi b / (lambda Dc), inverse of perpendicular_baseline_m."""
    return 2.0 * math.pi * float(baseline_m) / (float(wavelength) * float(dc_mpc))


def slope_from_delay(
    dc_mpc: float,
    z: float,
    nu_hz: float,
    baseline_m: float,
    sin_theta: float,
    omega_m: float | None = None,
) -> float:
    """k_parallel / k_perp from eta = b sin(theta) / c and the delay mapping."""
    eta = float(baseline_m) * float(sin_theta) / C_M_S
    k_par = k_parallel_mpc(z, eta, omega_m)
    k_perp = k_perpendicular_mpc(baseline_m, wavelength_m(nu_hz), dc_mpc)
    if k_perp == 0.0:
        raise ValueError("k_perp is zero")
    return k_par / k_perp


def mu_cut(slope: float, k0: float, buffer: float) -> float:
    """Largest |mu| that still lies inside the wedge. Retained fraction is 1 - mu_cut.

    A mode is discarded when |k_parallel| < slope * k_perp + buffer.
    buffer >= k0 discards the whole shell.
    """
    if k0 <= 0.0:
        raise ValueError("k0 must be positive")
    if buffer >= k0:
        return 1.0
    ratio = buffer / k0
    if ratio >= 1.0:
        return 1.0
    if slope <= 0.0:
        return max(0.0, ratio)
    inner = slope * slope + 1.0 - ratio * ratio
    if inner <= 0.0:
        return 1.0
    root = (ratio + slope * math.sqrt(inner)) / (1.0 + slope * slope)
    if root <= 0.0:
        return 0.0
    if root >= 1.0:
        return 1.0
    return root


def full_shell_retention(slope: float, k0: float, buffer: float) -> float:
    """Fraction of an isotropic |k| shell outside the wedge. mu is uniform on [-1, 1]."""
    return 1.0 - mu_cut(slope, k0, buffer)


def zero_buffer_retention(slope: float) -> float:
    """1 - slope / sqrt(1 + slope^2). Both hemispheres."""
    if slope < 0.0:
        raise ValueError("slope must be >= 0")
    return 1.0 - slope / math.sqrt(1.0 + slope * slope)


def sampled_retention(
    slope: float,
    k0: float,
    buffer: float,
    k_lo: float,
    k_hi: float,
) -> tuple[float, float]:
    """Return (full-shell fraction, fraction of sampled modes that are retained).

    Sampled modes have k_perp in [k_lo, k_hi]. On the shell, k_perp = k0 sqrt(1-mu^2).
    The sampled fraction is the noise-scaling factor. Zero means the layout
    samples no retained mode on this shell.
    """
    f_full = full_shell_retention(slope, k0, buffer)
    if k_hi <= 0.0 or k_lo > k_hi or k_lo >= k0:
        return f_full, 0.0
    mu_edge = mu_cut(slope, k0, buffer)
    mu_a = 0.0 if k_hi >= k0 else math.sqrt(max(0.0, 1.0 - (k_hi / k0) ** 2))
    mu_b = 1.0 if k_lo <= 0.0 else math.sqrt(max(0.0, 1.0 - (k_lo / k0) ** 2))
    if mu_b <= mu_a:
        return f_full, 0.0
    sampled = mu_b - mu_a
    kept = mu_b - max(mu_a, mu_edge)
    if kept <= 0.0:
        return f_full, 0.0
    return f_full, min(1.0, kept / sampled)


def square_factors(n_elements: int) -> tuple[int, int]:
    """Most square factor pair (nx, ny) with nx >= ny and nx * ny = n_elements."""
    if n_elements <= 0:
        raise ValueError("n_elements must be positive")
    root = int(math.isqrt(n_elements))
    for ny in range(root, 0, -1):
        if n_elements % ny == 0:
            return n_elements // ny, ny
    return n_elements, 1


def tile_baselines_m(n_core_elements: int) -> tuple[int, int, float, float]:
    """Square-ish 17 m grid. Returns nx, ny, b_min, b_max.

    N_c = 1 is the 6 by 4 core when n_core_elements is 24. The maximum
    baseline is the corner-to-corner spacing of that grid. Empty sites are
    not added.
    """
    nx, ny = square_factors(n_core_elements)
    b_max = SPACING_M * math.hypot(nx - 1, ny - 1)
    return nx, ny, SPACING_M, b_max


def _redshift(nu_hz: float) -> float:
    nominal = observed_frequency_hz(Z_EVAL)
    if math.isclose(nu_hz, nominal, rel_tol=0.0, abs_tol=1.0e-3):
        return Z_EVAL
    return NU21_MHZ * 1.0e6 / nu_hz - 1.0


def _fwhm_rad(nu_hz: float) -> float:
    """Main-lobe FWHM of the free-space sinusoidal dipole pattern.

    beta = pi L / lambda with L the DEC-008 E1 tip-to-tip length. This is a
    planning estimate. sim.beamformer_cal's element pattern is isotropic and
    does not define an element FWHM. The angle is the free-space polar angle
    about the wire, not a measured zenith beam.
    """
    length = require_option("E1").length_m
    beta = math.pi * length / wavelength_m(nu_hz)
    n_steps = 4000
    peak = 0.0
    peak_i = 0
    values = []
    for index in range(n_steps + 1):
        theta = math.pi * index / n_steps
        power = _power_pattern(theta, beta)
        values.append(power)
        if power > peak:
            peak = power
            peak_i = index
    if peak <= 0.0:
        raise RuntimeError("dipole pattern peak is not positive")
    half = 0.5 * peak
    lo = peak_i
    while lo > 0 and values[lo] >= half:
        lo -= 1
    hi = peak_i
    while hi < n_steps and values[hi] >= half:
        hi += 1

    def _cross(i0: int, i1: int) -> float:
        v0 = values[i0] - half
        v1 = values[i1] - half
        t0 = math.pi * i0 / n_steps
        t1 = math.pi * i1 / n_steps
        if v1 == v0:
            return t1
        return t0 + (t1 - t0) * (0.0 - v0) / (v1 - v0)

    t_lo = _cross(lo, min(lo + 1, n_steps)) if values[lo] < half else 0.0
    t_hi = _cross(max(hi - 1, 0), hi) if values[hi] < half else math.pi
    width = t_hi - t_lo
    if width <= 0.0 or width > math.pi:
        raise RuntimeError("element FWHM is outside (0, 180] deg")
    return width


def _blackman_harris(n_chan: int) -> list[float]:
    if n_chan < 2:
        raise ValueError("the delay grid needs at least two channels")
    a0, a1, a2, a3 = BH_COEFFS
    raw = []
    for index in range(n_chan):
        phase = 2.0 * math.pi * index / (n_chan - 1)
        raw.append(a0 - a1 * math.cos(phase) + a2 * math.cos(2.0 * phase) - a3 * math.cos(3.0 * phase))
    scale = math.sqrt(sum(value * value for value in raw) / n_chan)
    if scale == 0.0:
        raise RuntimeError("Blackman-Harris window is zero")
    return [value / scale for value in raw]


def _band_hz(nominal_hz: float) -> tuple[float, float]:
    """10 MHz power-spectrum band centred on nominal_hz, clipped to 5-50 MHz."""
    half = 0.5 * B_PS_HZ
    lo = max(BAND_LO_MHZ * 1.0e6, nominal_hz - half)
    hi = min(BAND_HI_MHZ * 1.0e6, nominal_hz + half)
    if hi <= lo:
        raise RuntimeError("clipped power-spectrum band is empty")
    return lo, hi


def _channels(lo_hz: float, hi_hz: float, n_chan: int = N_CHAN) -> list[float]:
    step = (hi_hz - lo_hz) / (n_chan - 1)
    return [lo_hz + step * index for index in range(n_chan)]


def sky_many() -> tuple[tuple[float, float, float], ...]:
    """Equal-flux direction-cosine lattice. Deterministic. No random draw.

    l and m each run over -0.6, -0.4, -0.2, 0, 0.2, 0.4, 0.6. A source is
    kept when l^2 + m^2 <= 0.36, so every source is inside 0.6 of zenith in
    direction-cosine radius. Every flux is 1.
    """
    values = (-0.6, -0.4, -0.2, 0.0, 0.2, 0.4, 0.6)
    sources = []
    for ell in values:
        for em in values:
            if ell * ell + em * em <= 0.36 + 1.0e-12:
                sources.append((ell, em, 1.0))
    return tuple(sources)


SKY_MANY = sky_many()


def _max_separation(sources: Sequence[tuple[float, float, float]]) -> float:
    best = 0.0
    for index, (ell, em, _flux) in enumerate(sources):
        for other_l, other_m, _other_flux in sources[index + 1 :]:
            best = max(best, math.hypot(ell - other_l, em - other_m))
    return best


def _dft_trig(n_chan: int) -> tuple[list[list[float]], list[list[float]]]:
    cosines = []
    sines = []
    for bin_index in range(n_chan):
        row_c = []
        row_s = []
        for sample in range(n_chan):
            angle = -2.0 * math.pi * bin_index * sample / n_chan
            row_c.append(math.cos(angle))
            row_s.append(math.sin(angle))
        cosines.append(row_c)
        sines.append(row_s)
    return cosines, sines


def _line_cut(line: str, slope_horizon: float, sin_half: float, buffer: float) -> tuple[float, float]:
    if line == LINE_PRIMARY:
        return slope_horizon * sin_half, 0.0
    if line == LINE_HORIZON:
        return slope_horizon, 0.0
    if line in (LINE_MODERATE, LINE_PESSIMISTIC):
        return slope_horizon, buffer
    raise ValueError(f"unknown wedge line {line}")


def _num(value: float) -> str:
    if value == 0.0:
        return "0"
    magnitude = abs(value)
    if 1.0e-3 <= magnitude < 1.0e6:
        return format_fixed(value, 6)
    return format_sci(value)


def _mhz(frequency_hz: float) -> str:
    return format_fixed(frequency_hz / 1.0e6, 6)


def _md_row(cells: Sequence[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def _table(headers: Sequence[str], body: Sequence[Sequence[str]]) -> str:
    lines = [_md_row(headers), _md_row(["---"] * len(headers))]
    lines.extend(_md_row(row) for row in body)
    return "\n".join(lines)


def _count_text(value: int | None) -> str:
    if value is None:
        return "no window"
    return str(value)


@dataclass(frozen=True)
class GeometryRow:
    frequency_hz: float
    redshift: float
    dc_mpc: float
    wavelength_m: float
    fwhm_deg: float
    sin_half: float
    slope_horizon: float
    slope_primary: float
    b_k01_m: float
    b_core_min_m: float
    b_core_max_m: float
    b_full_max_m: float
    k_core_min: float
    k_core_max: float
    k_full_min: float
    k_full_max: float
    k_parallel_max: float


@dataclass(frozen=True)
class RetentionRow:
    frequency_hz: float
    line: str
    k_mpc: float
    f_full: float
    f_core: float
    f_halo: float


@dataclass(frozen=True)
class CompactGeom:
    n_clusters: int
    n_core_elements: int
    nx: int
    ny: int
    b_min_m: float
    b_max_m: float
    k_min: float
    k_max: float
    label: str


@dataclass(frozen=True)
class ThresholdRow:
    element_baseline: str
    t_int_h: float
    snr_name: str
    ratio_limit: float
    architecture: str
    line: str
    f_sampled: float | None
    n_clusters: int | None
    landings_low: int | None
    landings_high: int | None
    d2n_over_d2s: float | None


@dataclass(frozen=True)
class ChromaticRow:
    frequency_hz: float
    sigma_m: float
    n_real: int
    n_chan: int
    band_lo_hz: float
    band_hi_hz: float
    ratio_horizon_shell: float
    ratio_buffer_shell: float
    ratio_horizon_integrated: float
    ratio_chromatic: float
    frac_horizon: float
    epsilon_rms: float
    leakage_proxy: float
    n_baselines_window: int
    n_baselines: int
    sky: str


@dataclass(frozen=True)
class DiagnosticRow:
    sky: str
    n_sources: int
    max_separation: float
    frequency_hz: float
    sigma_m: float
    n_real: int
    true_gain_span: float
    unwrap_max_abs: float
    highbin_fraction: float
    beyond_sep_fraction: float
    beyond_horizon_fraction: float
    beyond_sum_fraction: float
    tau_horizon_s: float
    tau_sep_s: float
    phase_second_diff: float
    ratio_horizon_shell: float
    ratio_buffer_shell: float
    sigma_square_index: float
    ratio_n11: float
    ratio_n21: float
    ratio_n41: float
    n_conv: int


@dataclass(frozen=True)
class SummaryRow:
    mode: str
    classification: str
    threshold: str


@dataclass(frozen=True)
class Check:
    name: str
    passed: bool
    detail: str


@dataclass(frozen=True)
class Study:
    geometry: tuple[GeometryRow, ...]
    retention: tuple[RetentionRow, ...]
    compact: tuple[CompactGeom, ...]
    thresholds: tuple[ThresholdRow, ...]
    chromatic: tuple[ChromaticRow, ...]
    controls: tuple[ChromaticRow, ...]
    control_budgets: tuple
    diagnostics: tuple[DiagnosticRow, ...]
    budgets: tuple
    summary: tuple[SummaryRow, ...]
    checks: tuple[Check, ...]
    buffer_mpc: float
    hubble_h: float
    signal_mK: float
    d2n_ref_mk2: float
    p32_ratio: float
    redundant_fraction: float
    n_multi_baselines: int
    n_core_baselines: int
    n_groups: int
    re_place_m: float
    dex_horizontal_m: float
    dex_planarity_m: float
    sensitivity_sigma: dict[str, str]
    proxy_sigma: dict[str, str]
    proxy_sigma_snr5: dict[str, str]

    @property
    def sane(self) -> bool:
        return all(item.passed for item in self.checks)


def _dc_mpc(redshift: float, z51_dc: float) -> float:
    if redshift == Z_EVAL:
        return z51_dc
    return comoving_distance_mpc(redshift)


def _build_geometry(z51_dc: float) -> tuple[GeometryRow, ...]:
    matter = omega_matter()
    layout = p32_configuration()
    core = grid_coordinates(layout.nx, layout.ny, SPACING_M)
    full = core + halo_coordinates(layout.n_halo, layout.halo_radius_m)
    b_core_min = SPACING_M
    b_core_max = max_baseline_m(core)
    b_full_max = max_baseline_m(full)
    rows = []
    for frequency in clock_frequencies_hz():
        redshift = _redshift(frequency)
        dc = _dc_mpc(redshift, z51_dc)
        wave = wavelength_m(frequency)
        fwhm = _fwhm_rad(frequency)
        sin_half = math.sin(0.5 * fwhm)
        slope_h = wedge_slope(dc, redshift, 1.0, matter)
        lo, hi = _band_hz(frequency)
        nus = _channels(lo, hi)
        dnu = (nus[-1] - nus[0]) / (N_CHAN - 1)
        tau_max = (N_CHAN // 2) / (N_CHAN * dnu)
        rows.append(
            GeometryRow(
                frequency_hz=frequency,
                redshift=redshift,
                dc_mpc=dc,
                wavelength_m=wave,
                fwhm_deg=math.degrees(fwhm),
                sin_half=sin_half,
                slope_horizon=slope_h,
                slope_primary=wedge_slope(dc, redshift, sin_half, matter),
                b_k01_m=perpendicular_baseline_m(K_PER_MPC, dc, wave),
                b_core_min_m=b_core_min,
                b_core_max_m=b_core_max,
                b_full_max_m=b_full_max,
                k_core_min=k_perpendicular_mpc(b_core_min, wave, dc),
                k_core_max=k_perpendicular_mpc(b_core_max, wave, dc),
                k_full_min=k_perpendicular_mpc(b_core_min, wave, dc),
                k_full_max=k_perpendicular_mpc(b_full_max, wave, dc),
                k_parallel_max=k_parallel_mpc(redshift, tau_max, matter),
            )
        )
    return tuple(rows)


def _retention_rows(geometry: Sequence[GeometryRow], buffer: float) -> tuple[RetentionRow, ...]:
    rows = []
    for geo in geometry:
        for line in WEDGE_LINES:
            slope, buf = _line_cut(line, geo.slope_horizon, geo.sin_half, buffer)
            for k0 in K_GRID:
                f_full, f_core = sampled_retention(slope, k0, buf, geo.k_core_min, geo.k_core_max)
                _full_h, f_halo = sampled_retention(slope, k0, buf, geo.k_full_min, geo.k_full_max)
                rows.append(
                    RetentionRow(
                        frequency_hz=geo.frequency_hz,
                        line=line,
                        k_mpc=k0,
                        f_full=f_full,
                        f_core=f_core,
                        f_halo=f_halo,
                    )
                )
    return tuple(rows)


def _geo_at(geometry: Sequence[GeometryRow], frequency_hz: float) -> GeometryRow:
    for row in geometry:
        if math.isclose(row.frequency_hz, frequency_hz, rel_tol=0.0, abs_tol=1.0):
            return row
    raise KeyError(frequency_hz)


def _f_core_line(geometry: Sequence[GeometryRow], line: str, buffer: float) -> float:
    geo = _geo_at(geometry, observed_frequency_hz(Z_EVAL))
    slope, buf = _line_cut(line, geo.slope_horizon, geo.sin_half, buffer)
    _full, sampled = sampled_retention(slope, K_PER_MPC, buf, geo.k_core_min, geo.k_core_max)
    return sampled


def _f_compact(
    geometry: Sequence[GeometryRow],
    line: str,
    buffer: float,
    n_core: int,
    n_clusters: int,
) -> float:
    geo = _geo_at(geometry, observed_frequency_hz(Z_EVAL))
    _nx, _ny, b_min, b_max = tile_baselines_m(n_core * n_clusters)
    k_lo = k_perpendicular_mpc(b_min, geo.wavelength_m, geo.dc_mpc)
    k_hi = k_perpendicular_mpc(b_max, geo.wavelength_m, geo.dc_mpc)
    slope, buf = _line_cut(line, geo.slope_horizon, geo.sin_half, buffer)
    _full, sampled = sampled_retention(slope, K_PER_MPC, buf, k_lo, k_hi)
    return sampled


def _build_thresholds(
    geometry: Sequence[GeometryRow],
    buffer: float,
    n_core: int,
    n_total: int,
    sky,
) -> tuple[ThresholdRow, ...]:
    frequency = observed_frequency_hz(Z_EVAL)
    baselines = _element_baselines(frequency, sky.tsys_k, n_total)
    battery_low, battery_high = check_dec005_battery()
    cargo_cache: dict[int, tuple[int, int]] = {}

    def landings(count: int | None) -> tuple[int | None, int | None]:
        if count is None:
            return None, None
        cached = cargo_cache.get(count)
        if cached is None:
            _mass_lo, _mass_hi, low, high = _cargo(count, battery_low, battery_high)
            cached = (low, high)
            cargo_cache[count] = cached
        return cached

    rows: list[ThresholdRow] = []
    f_core = {line: _f_core_line(geometry, line, buffer) for line in WEDGE_LINES}
    for baseline in baselines:
        for hours in INTEGRATION_H:
            seconds = _integration_s(hours)
            d2n_one = _noise(
                baseline.tsys_k,
                baseline.a_eff_m2,
                n_core,
                seconds,
                sky.wavelength_m,
                sky.dc_mpc,
                sky.ddc_mpc,
            )
            for snr_name, limit in THRESHOLDS:
                for architecture in (INCOHERENT, VISIBILITY, COMPACT):
                    count = _threshold_count(
                        architecture,
                        d2n_one,
                        limit,
                        baseline.tsys_k,
                        baseline.a_eff_m2,
                        n_core,
                        seconds,
                        sky.wavelength_m,
                        sky.dc_mpc,
                        sky.ddc_mpc,
                    )
                    d2n = _scaled_noise(
                        architecture,
                        d2n_one,
                        count,
                        baseline.tsys_k,
                        baseline.a_eff_m2,
                        n_core,
                        seconds,
                        sky.wavelength_m,
                        sky.dc_mpc,
                        sky.ddc_mpc,
                    )
                    low, high = landings(count)
                    rows.append(
                        ThresholdRow(
                            element_baseline=baseline.name,
                            t_int_h=hours,
                            snr_name=snr_name,
                            ratio_limit=limit,
                            architecture=architecture,
                            line=LINE_NONE,
                            f_sampled=None,
                            n_clusters=count,
                            landings_low=low,
                            landings_high=high,
                            d2n_over_d2s=d2n / D2S_MK2,
                        )
                    )
                if d2n_one <= 0.0:
                    raise RuntimeError("single-cluster noise is not positive")
                for line in WEDGE_LINES:
                    f_vis = f_core[line]
                    if f_vis <= 0.0:
                        vis_count = None
                        vis_ratio = None
                    else:
                        vis_count = _threshold_count(
                            VISIBILITY,
                            d2n_one / math.sqrt(f_vis),
                            limit,
                            baseline.tsys_k,
                            baseline.a_eff_m2,
                            n_core,
                            seconds,
                            sky.wavelength_m,
                            sky.dc_mpc,
                            sky.ddc_mpc,
                        )
                        vis_ratio = (
                            _scaled_noise(
                                VISIBILITY,
                                d2n_one / math.sqrt(f_vis),
                                vis_count,
                                baseline.tsys_k,
                                baseline.a_eff_m2,
                                n_core,
                                seconds,
                                sky.wavelength_m,
                                sky.dc_mpc,
                                sky.ddc_mpc,
                            )
                            / D2S_MK2
                        )
                    low, high = landings(vis_count)
                    rows.append(
                        ThresholdRow(
                            element_baseline=baseline.name,
                            t_int_h=hours,
                            snr_name=snr_name,
                            ratio_limit=limit,
                            architecture=VISIBILITY,
                            line=line,
                            f_sampled=f_vis,
                            n_clusters=vis_count,
                            landings_low=low,
                            landings_high=high,
                            d2n_over_d2s=vis_ratio,
                        )
                    )
                    compact_count, compact_ratio = _compact_threshold(
                        geometry,
                        line,
                        buffer,
                        n_core,
                        d2n_one,
                        limit,
                        baseline.tsys_k,
                        baseline.a_eff_m2,
                        seconds,
                        sky,
                    )
                    low, high = landings(compact_count)
                    f_at = None
                    if compact_count is not None:
                        f_at = _f_compact(geometry, line, buffer, n_core, compact_count)
                    rows.append(
                        ThresholdRow(
                            element_baseline=baseline.name,
                            t_int_h=hours,
                            snr_name=snr_name,
                            ratio_limit=limit,
                            architecture=COMPACT,
                            line=line,
                            f_sampled=f_at,
                            n_clusters=compact_count,
                            landings_low=low,
                            landings_high=high,
                            d2n_over_d2s=compact_ratio,
                        )
                    )
    return tuple(rows)


def _compact_threshold(
    geometry,
    line: str,
    buffer: float,
    n_core: int,
    d2n_one: float,
    limit: float,
    tsys_k: float,
    a_eff_m2: float,
    seconds: float,
    sky,
) -> tuple[int | None, float | None]:
    """Smallest N_c with D2n(N) / sqrt(f(N)) / D2s <= limit. None if there is no window."""

    def ratio_at(count: int) -> float | None:
        fraction = _f_compact(geometry, line, buffer, n_core, count)
        if fraction <= 0.0:
            return None
        noise = _scaled_noise(
            COMPACT,
            d2n_one,
            count,
            tsys_k,
            a_eff_m2,
            n_core,
            seconds,
            sky.wavelength_m,
            sky.dc_mpc,
            sky.ddc_mpc,
        )
        return (noise / math.sqrt(fraction)) / D2S_MK2

    start = _threshold_count(
        COMPACT,
        d2n_one,
        limit,
        tsys_k,
        a_eff_m2,
        n_core,
        seconds,
        sky.wavelength_m,
        sky.dc_mpc,
        sky.ddc_mpc,
    )
    probe = ratio_at(start)
    if probe is None:
        return None, None
    # Above b(k=0.1) the sampled fraction is constant, so the ratio falls as 1/N.
    # The cap sits above the E1, 1000 h, SNR=5, horizon-buffer estimate.
    cap = 1_000_000_000
    if probe > limit:
        hi = start
        while hi < cap:
            nxt = hi * 2
            probe = ratio_at(nxt)
            if probe is None:
                return None, None
            hi = nxt
            if probe <= limit:
                break
        else:
            return None, None
        lo = start
        while lo < hi:
            mid = (lo + hi) // 2
            mid_ratio = ratio_at(mid)
            if mid_ratio is not None and mid_ratio <= limit:
                hi = mid
            else:
                lo = mid + 1
        count = lo
    else:
        count = start
        while count > 1:
            previous = ratio_at(count - 1)
            if previous is None or previous > limit:
                break
            count -= 1
    final = ratio_at(count)
    if final is None or final > limit:
        repaired = count
        found: tuple[int, float] | None = None
        for _step in range(64):
            repaired = min(cap, repaired * 2 if repaired > 1 else 2)
            trial = ratio_at(repaired)
            if trial is not None and trial <= limit:
                found = (repaired, trial)
                break
            if repaired >= cap:
                break
        if found is None:
            return None, None
        count, final = found
    for _step in range(16):
        if count <= 1:
            break
        previous = ratio_at(count - 1)
        if previous is None or previous > limit:
            break
        count -= 1
        final = previous
    return count, final


def _factor_normals(system) -> tuple[list[list[float]], list[list[float]]]:
    """Particular solutions of the normal matrices on the identity.

    solve_normal pivots on the matrix entries only, not on the right-hand side,
    so the map is linear. Column j is the solution for the j-th unit vector.
    """

    def columns(matrix):
        width = len(matrix)
        built = []
        for index in range(width):
            rhs = [0.0] * width
            rhs[index] = 1.0
            solved, _rank = solve_normal(matrix, rhs)
            built.append(solved)
        return built

    return columns(system.normal_amp), columns(system.normal_phase)


def _apply_columns(columns: Sequence[Sequence[float]], rhs: Sequence[float], n_keep: int) -> list[float]:
    out = [0.0] * n_keep
    for weight, column in zip(rhs, columns):
        if weight == 0.0:
            continue
        for index in range(n_keep):
            out[index] += weight * column[index]
    return out


def _empty_spectrum() -> dict[str, float]:
    return {
        "true_gain_span": 0.0,
        "unwrap_max_abs": 0.0,
        "branch_jumps": 0.0,
        "power_total": 0.0,
        "power_highbin": 0.0,
        "power_beyond_sep": 0.0,
        "power_beyond_horizon": 0.0,
        "power_beyond_sum": 0.0,
        "phase_diff_sum": 0.0,
        "phase_diff_count": 0.0,
    }


def _second_diff_rms(values: Sequence[float]) -> float:
    count = len(values) - 2
    if count <= 0:
        return 0.0
    acc = 0.0
    for index in range(1, len(values) - 1):
        diff = values[index + 1] - 2.0 * values[index] + values[index - 1]
        acc += diff * diff
    return math.sqrt(acc / count)


def _unwrap_series(phases: Sequence[float]) -> list[float]:
    out = [phases[0]]
    for value in phases[1:]:
        delta = value - out[-1]
        delta = (delta + math.pi) % (2.0 * math.pi) - math.pi
        out.append(out[-1] + delta)
    return out


def _continuous_phases(
    raw_by_chan: Sequence[Sequence[float]],
    group_eqs: Sequence[Sequence[int]],
) -> list[list[float]]:
    """Unwrap each baseline along frequency, then keep one group branch.

    Channel 0 uses the ordinary within-group wrap. Later channels snap each
    baseline to the previous aligned sample and wrap only the within-group
    difference, so a 2π slip is not chosen again at every channel.
    """
    n_chan = len(raw_by_chan)
    n_eq = len(raw_by_chan[0])
    unwrapped = [
        _unwrap_series([raw_by_chan[channel][eq_index] for channel in range(n_chan)])
        for eq_index in range(n_eq)
    ]
    series = [[unwrapped[eq_index][channel] for eq_index in range(n_eq)] for channel in range(n_chan)]
    series[0] = _align_phases(series[0], group_eqs)
    for channel in range(1, n_chan):
        shifted = []
        for eq_index in range(n_eq):
            value = series[channel][eq_index]
            previous = series[channel - 1][eq_index]
            turns = round((previous - value) / (2.0 * math.pi))
            shifted.append(value + 2.0 * math.pi * turns)
        aligned = list(shifted)
        for indexes in group_eqs:
            reference = aligned[indexes[0]]
            for index in indexes[1:]:
                delta = aligned[index] - reference
                delta = (delta + math.pi) % (2.0 * math.pi) - math.pi
                aligned[index] = reference + delta
        series[channel] = aligned
    return series


def _projected_residual(system, amp_cols, phase_cols, vis, phases, eta, phi, amp_basis, phase_basis):
    n_core = len(eta)
    n_unk = len(system.normal_amp)
    logs = [math.log(abs(value)) for value in vis]
    rhs_amp = [0.0] * n_unk
    rhs_phase = [0.0] * n_unk
    for eq, log_value, phase_value in zip(system.equations, logs, phases):
        rhs_amp[eq.i] += log_value
        rhs_amp[eq.j] += log_value
        rhs_amp[n_core + eq.group] += log_value
        rhs_phase[eq.i] += phase_value
        rhs_phase[eq.j] -= phase_value
        rhs_phase[n_core + eq.group] += phase_value
    eta_hat = _apply_columns(amp_cols, rhs_amp, n_core)
    phi_hat = _apply_columns(phase_cols, rhs_phase, n_core)
    eta_error = _project([eta_hat[i] - eta[i] for i in range(n_core)], amp_basis)
    phi_error = _project([phi_hat[i] - phi[i] for i in range(n_core)], phase_basis)
    residual = []
    for ant in range(n_core):
        amp = math.exp(eta_error[ant])
        residual.append(complex(amp * math.cos(phi_error[ant]), amp * math.sin(phi_error[ant])))
    return residual


def _unwrap_max_abs(
    system,
    amp_cols,
    phase_cols,
    vis_by_chan,
    raw_by_chan,
    eta,
    phi,
    amp_basis,
    phase_basis,
    original,
) -> float:
    continuous = _continuous_phases(raw_by_chan, system.group_eqs)
    worst = 0.0
    for channel, vis in enumerate(vis_by_chan):
        residual = _projected_residual(
            system, amp_cols, phase_cols, vis, continuous[channel], eta, phi, amp_basis, phase_basis
        )
        for ant in range(len(residual)):
            worst = max(worst, abs(residual[ant] - original[channel][ant]))
    return worst


def _delay_powers(real, imag, window, cosines, sines) -> list[float]:
    n_chan = len(real)
    mean_re = sum(real) / n_chan
    mean_im = sum(imag) / n_chan
    sample_re = [window[index] * (real[index] - mean_re) for index in range(n_chan)]
    sample_im = [window[index] * (imag[index] - mean_im) for index in range(n_chan)]
    powers = []
    for bin_index in range(n_chan):
        acc_re = 0.0
        acc_im = 0.0
        row_c = cosines[bin_index]
        row_s = sines[bin_index]
        for channel in range(n_chan):
            acc_re += sample_re[channel] * row_c[channel] - sample_im[channel] * row_s[channel]
            acc_im += sample_re[channel] * row_s[channel] + sample_im[channel] * row_c[channel]
        powers.append((acc_re * acc_re + acc_im * acc_im) / (n_chan * n_chan))
    return powers


def _accumulate_gain_spectrum(
    spectrum: dict[str, float],
    residuals,
    phi_track,
    window,
    cosines,
    sines,
    dnu: float,
    tau_horizon: float,
    tau_sep: float,
) -> None:
    n_chan = len(residuals)
    n_core = len(residuals[0])
    tau_sum = tau_horizon + tau_sep
    for ant in range(n_core):
        powers = _delay_powers(
            [residuals[channel][ant].real for channel in range(n_chan)],
            [residuals[channel][ant].imag for channel in range(n_chan)],
            window,
            cosines,
            sines,
        )
        for bin_index, power in enumerate(powers):
            signed = bin_index if bin_index <= n_chan // 2 else bin_index - n_chan
            tau = abs(signed) / (n_chan * dnu)
            spectrum["power_total"] += power
            if abs(signed) >= HIGH_DELAY_BIN:
                spectrum["power_highbin"] += power
            if tau > tau_sep:
                spectrum["power_beyond_sep"] += power
            if tau > tau_horizon:
                spectrum["power_beyond_horizon"] += power
            if tau > tau_sum:
                spectrum["power_beyond_sum"] += power
        spectrum["phase_diff_sum"] += _second_diff_rms([row[ant] for row in phi_track])
        spectrum["phase_diff_count"] += 1.0


def _branch_jump_count(
    raw_phases: Sequence[float],
    previous: dict[tuple[int, int], float] | None,
    group_eqs: Sequence[Sequence[int]],
) -> tuple[int, dict[tuple[int, int], float]]:
    """Count within-group wrapped phase differences that flip by more than π."""
    current: dict[tuple[int, int], float] = {}
    jumps = 0
    for indexes in group_eqs:
        if len(indexes) < 2:
            continue
        reference = raw_phases[indexes[0]]
        for index in indexes[1:]:
            delta = raw_phases[index] - reference
            delta = (delta + math.pi) % (2.0 * math.pi) - math.pi
            key = (indexes[0], index)
            current[key] = delta
            if previous is not None and abs(delta - previous[key]) > math.pi:
                jumps += 1
    return jumps, current


def _chromatic_rows(
    system,
    geometry: Sequence[GeometryRow],
    buffer: float,
    signal_mK: float,
    amp_cols: Sequence[Sequence[float]],
    phase_cols: Sequence[Sequence[float]],
    sources: Sequence[tuple[float, float, float]] = SKY_SOURCES,
    sky_name: str = SKY_FOUR,
    frequencies: Sequence[float] | None = None,
    sigmas: Sequence[float] | None = None,
    n_chan: int | None = None,
    n_real: int | None = None,
    spectrum: dict[str, float] | None = None,
) -> tuple[ChromaticRow, ...]:
    n_chan = N_CHAN if n_chan is None else n_chan
    n_real = N_REALIZATIONS if n_real is None else n_real
    if n_chan < 2 or n_real < 1:
        raise ValueError("chromatic grid needs at least two channels and one realization")
    n_core = len(system.coords)
    n_unk = len(system.normal_amp)
    amp_basis, phase_basis = antenna_bases(system.coords)
    window = _blackman_harris(n_chan)
    cosines, sines = _dft_trig(n_chan)
    matter = omega_matter()
    equations = system.equations
    n_eq = len(equations)
    rows: list[ChromaticRow] = []
    frequency_list = clock_frequencies_hz() if frequencies is None else frequencies
    sigma_list = SIGMA_GRID if sigmas is None else sigmas
    diag_frequency = observed_frequency_hz(Z_EVAL)
    separation = _max_separation(sources)
    for frequency in frequency_list:
        geo = _geo_at(geometry, frequency)
        lo, hi = _band_hz(frequency)
        nus = _channels(lo, hi, n_chan)
        dnu = (nus[-1] - nus[0]) / (n_chan - 1)
        period = n_chan * dnu
        nearest = min(range(n_chan), key=lambda index: abs(nus[index] - frequency))
        t_sky_mK = system_temperature_k(frequency) * 1000.0
        k_factor = (
            2.0
            * math.pi
            * NU21_MHZ
            * 1.0e6
            * (1.0 / hubble_distance_mpc())
            * e_of_z(geo.redshift, matter)
            / (1.0 + geo.redshift) ** 2
        )
        wave = geo.wavelength_m
        dc = geo.dc_mpc
        slope_h = geo.slope_horizon
        nominal_window = 0
        for eq in equations:
            dx = system.coords[eq.i][0] - system.coords[eq.j][0]
            dy = system.coords[eq.i][1] - system.coords[eq.j][1]
            baseline = math.hypot(dx, dy)
            k_perp = 2.0 * math.pi * baseline / (wave * dc)
            shell_k = math.sqrt(max(0.0, K_PER_MPC * K_PER_MPC - k_perp * k_perp))
            if shell_k > slope_h * k_perp:
                nominal_window += 1
        tau_horizon = geo.b_core_max_m / C_M_S
        tau_sep = geo.b_core_max_m * separation / C_M_S
        for sigma in sigma_list:
            sum_h_shell = 0.0
            sum_b_shell = 0.0
            sum_h_int = 0.0
            sum_all = 0.0
            sum_eps = 0.0
            used_baselines = 0
            collect_here = (
                spectrum is not None
                and math.isclose(frequency, diag_frequency, abs_tol=1.0)
                and sigma == DIAG_SIGMA_M
                and n_chan == N_CHAN
                and n_real == N_REALIZATIONS
            )
            for index in range(n_real):
                rng_gains = make_rng("gains", index)
                rng_position = make_rng("position", index, _sigma_tag(sigma), _freq_tag(frequency))
                eta, phi, gains = _draw_gains(rng_gains, n_core)
                gain_snapshot = tuple(gains)
                coords = _perturb(system.coords, sigma, rng_position)
                gain_conj = [value.conjugate() for value in gains]
                residuals: list[list[complex]] = []
                skies: list[list[complex]] = []
                phi_track: list[list[float]] = []
                vis_track: list[list[complex]] = []
                raw_track: list[list[float]] = []
                prev_delta = None
                eps_here = 0.0
                for channel, nu in enumerate(nus):
                    wavenumber = 2.0 * math.pi * nu / C_M_S
                    vis = [0j] * n_eq
                    sky_row = [0j] * n_eq
                    for eq_index, eq in enumerate(equations):
                        dx = coords[eq.i][0] - coords[eq.j][0]
                        dy = coords[eq.i][1] - coords[eq.j][1]
                        real = 0.0
                        imag = 0.0
                        for ell, em, flux in sources:
                            phase = -wavenumber * (dx * ell + dy * em)
                            real += flux * math.cos(phase)
                            imag += flux * math.sin(phase)
                        sky_value = complex(real, imag)
                        sky_row[eq_index] = sky_value
                        vis[eq_index] = gains[eq.i] * gain_conj[eq.j] * sky_value
                    skies.append(sky_row)
                    logs = [math.log(abs(value)) for value in vis]
                    raw_phases = [math.atan2(value.imag, value.real) for value in vis]
                    if collect_here:
                        jumps, prev_delta = _branch_jump_count(raw_phases, prev_delta, system.group_eqs)
                        spectrum["branch_jumps"] += jumps
                        phi_pending = True
                        if index == 0:
                            vis_track.append(list(vis))
                            raw_track.append(raw_phases)
                    else:
                        phi_pending = False
                    phases = _align_phases(raw_phases, system.group_eqs)
                    rhs_amp = [0.0] * n_unk
                    rhs_phase = [0.0] * n_unk
                    for eq, log_value, phase_value in zip(equations, logs, phases):
                        rhs_amp[eq.i] += log_value
                        rhs_amp[eq.j] += log_value
                        rhs_amp[n_core + eq.group] += log_value
                        rhs_phase[eq.i] += phase_value
                        rhs_phase[eq.j] -= phase_value
                        rhs_phase[n_core + eq.group] += phase_value
                    eta_hat = _apply_columns(amp_cols, rhs_amp, n_core)
                    phi_hat = _apply_columns(phase_cols, rhs_phase, n_core)
                    eta_error = _project([eta_hat[i] - eta[i] for i in range(n_core)], amp_basis)
                    phi_error = _project([phi_hat[i] - phi[i] for i in range(n_core)], phase_basis)
                    residual = []
                    err_sum = 0.0
                    for ant in range(n_core):
                        amp = math.exp(eta_error[ant])
                        value = complex(amp * math.cos(phi_error[ant]), amp * math.sin(phi_error[ant]))
                        residual.append(value)
                        delta = value - 1.0
                        err_sum += delta.real * delta.real + delta.imag * delta.imag
                    residuals.append(residual)
                    if phi_pending:
                        phi_track.append(phi_error)
                    if channel == nearest:
                        eps_here = math.sqrt(err_sum / n_core)
                if collect_here:
                    span = max(
                        abs(gains[ant].real - gain_snapshot[ant].real)
                        + abs(gains[ant].imag - gain_snapshot[ant].imag)
                        for ant in range(n_core)
                    )
                    spectrum["true_gain_span"] = max(spectrum["true_gain_span"], span)
                    _accumulate_gain_spectrum(
                        spectrum, residuals, phi_track, window, cosines, sines, dnu, tau_horizon, tau_sep
                    )
                    if index == 0:
                        spectrum["unwrap_max_abs"] = max(
                            spectrum["unwrap_max_abs"],
                            _unwrap_max_abs(
                                system,
                                amp_cols,
                                phase_cols,
                                vis_track,
                                raw_track,
                                eta,
                                phi,
                                amp_basis,
                                phase_basis,
                                residuals,
                            ),
                        )
                sum_eps += eps_here
                for eq_index, eq in enumerate(equations):
                    dx = coords[eq.i][0] - coords[eq.j][0]
                    dy = coords[eq.i][1] - coords[eq.j][1]
                    baseline = math.hypot(dx, dy)
                    k_perp = 2.0 * math.pi * baseline / (wave * dc)
                    bound_h = slope_h * k_perp
                    bound_b = bound_h + buffer
                    shell_k = math.sqrt(max(0.0, K_PER_MPC * K_PER_MPC - k_perp * k_perp))
                    shell_outside_h = shell_k > bound_h
                    shell_outside_b = shell_k > bound_b
                    power = 0.0
                    raw = []
                    ms = []
                    for channel in range(n_chan):
                        sky_value = skies[channel][eq_index]
                        raw.append(sky_value)
                        power += sky_value.real * sky_value.real + sky_value.imag * sky_value.imag
                        gain_m = residuals[channel][eq.i] * residuals[channel][eq.j].conjugate()
                        ms.append(gain_m)
                    power /= n_chan
                    if power <= 0.0:
                        raise RuntimeError("foreground visibility power is zero")
                    scale = t_sky_mK / math.sqrt(power)
                    mean_re = 0.0
                    mean_im = 0.0
                    for gain_m in ms:
                        mean_re += gain_m.real
                        mean_im += gain_m.imag
                    mean_re /= n_chan
                    mean_im /= n_chan
                    sample_re = []
                    sample_im = []
                    for channel in range(n_chan):
                        dm_re = ms[channel].real - mean_re
                        dm_im = ms[channel].imag - mean_im
                        mixed_re = raw[channel].real * dm_re - raw[channel].imag * dm_im
                        mixed_im = raw[channel].real * dm_im + raw[channel].imag * dm_re
                        sample_re.append(window[channel] * scale * mixed_re)
                        sample_im.append(window[channel] * scale * mixed_im)
                    acc_h_shell = 0.0
                    acc_b_shell = 0.0
                    acc_h_int = 0.0
                    acc_all = 0.0
                    for bin_index in range(n_chan):
                        re = 0.0
                        im = 0.0
                        row_c = cosines[bin_index]
                        row_s = sines[bin_index]
                        for channel in range(n_chan):
                            re += sample_re[channel] * row_c[channel] - sample_im[channel] * row_s[channel]
                            im += sample_re[channel] * row_s[channel] + sample_im[channel] * row_c[channel]
                        bin_power = (re * re + im * im) / (n_chan * n_chan)
                        acc_all += bin_power
                        signed = bin_index if bin_index <= n_chan // 2 else bin_index - n_chan
                        k_par = abs(k_factor * (signed / period))
                        k_abs = math.hypot(k_par, k_perp)
                        on_shell = abs(k_abs - K_PER_MPC) <= SHELL_HALF
                        if k_par > bound_h:
                            acc_h_int += bin_power
                            if shell_outside_h and on_shell:
                                acc_h_shell += bin_power
                        if shell_outside_b and k_par > bound_b and on_shell:
                            acc_b_shell += bin_power
                    sum_all += acc_all
                    sum_h_shell += acc_h_shell
                    sum_b_shell += acc_b_shell
                    sum_h_int += acc_h_int
                    used_baselines += 1
            count_base = float(used_baselines)
            ratio_h_shell = sum_h_shell / count_base / D2S_MK2
            ratio_b_shell = sum_b_shell / count_base / D2S_MK2
            ratio_h_int = sum_h_int / count_base / D2S_MK2
            ratio_all = sum_all / count_base / D2S_MK2
            eps_mean = sum_eps / n_real
            rows.append(
                ChromaticRow(
                    frequency_hz=frequency,
                    sigma_m=sigma,
                    n_real=n_real,
                    n_chan=n_chan,
                    band_lo_hz=lo,
                    band_hi_hz=hi,
                    ratio_horizon_shell=ratio_h_shell,
                    ratio_buffer_shell=ratio_b_shell,
                    ratio_horizon_integrated=ratio_h_int,
                    ratio_chromatic=ratio_all,
                    frac_horizon=(sum_h_int / sum_all) if sum_all > 0.0 else 0.0,
                    epsilon_rms=eps_mean,
                    leakage_proxy=_leakage(eps_mean, frequency, signal_mK),
                    n_baselines_window=nominal_window,
                    n_baselines=n_eq,
                    sky=sky_name,
                )
            )
    return tuple(rows)


_RE_PLACE = re.compile(r"crosses 15\.300000 m at ([0-9.]+) m")
_UNKNOWN_MODE = "unknown core horizontal offset"

# Reference lengths already stated in the repo notes.
# HERA Table 1 is published (Orosz et al. 2019). The DEC-009 band is a planning estimate.
_REFERENCE_LEVELS = (
    ("dec009_low", 0.05, RESULT_PLANNING),
    ("dec009_high", 0.20, RESULT_PLANNING),
    ("hera_low", 0.004, RESULT_PUBLISHED),
    ("hera_fiducial", 0.02, RESULT_PUBLISHED),
    ("hera_high", 0.1, RESULT_PUBLISHED),
)


def _check(name: str, passed: bool, detail: str) -> Check:
    return Check(name, passed, detail)


def _opt(value: float | None) -> str:
    if value is None:
        return "no window"
    return _num(value)


def _f_text(row: ThresholdRow) -> str:
    if row.line == LINE_NONE or row.f_sampled is None:
        return "not applied"
    return _num(row.f_sampled)


def _landing_text(low: int | None, high: int | None) -> str:
    if low is None or high is None:
        return "no window"
    return f"{low}-{high}"


def _find_threshold(
    rows: Sequence[ThresholdRow],
    baseline: str,
    hours: float,
    snr_name: str,
    architecture: str,
    line: str,
) -> ThresholdRow:
    matches = [
        row
        for row in rows
        if row.element_baseline == baseline
        and row.t_int_h == hours
        and row.snr_name == snr_name
        and row.architecture == architecture
        and row.line == line
    ]
    if len(matches) != 1:
        raise RuntimeError(
            f"expected one threshold for {baseline} {hours} {snr_name} {architecture} {line}"
        )
    return matches[0]


def _read_placement_rows() -> list[dict[str, str]]:
    if not PLACEMENT_CSV.is_file():
        raise RuntimeError(f"missing placement results: {PLACEMENT_CSV}")
    with PLACEMENT_CSV.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _placement_sigma_map(rows: Sequence[dict[str, str]], budget: str) -> dict[str, str]:
    found: dict[str, str] = {}
    for row in rows:
        if row["record"] != "budget" or row["quantity"] != "sigma_m":
            continue
        parts = dict(piece.split("=", 1) for piece in row["case"].split(";"))
        if parts.get("budget") != budget:
            continue
        found[parts["f"]] = row["value"]
    expected = {_mhz(frequency) for frequency in clock_frequencies_hz()}
    if set(found) != expected:
        raise RuntimeError(f"placement budget {budget} does not cover the clock frequencies")
    return found


def _re_place_m(rows: Sequence[dict[str, str]]) -> float:
    for row in rows:
        if row["record"] == "summary" and row["quantity"] == "threshold":
            match = _RE_PLACE.search(row["value"])
            if match:
                return float(match.group(1))
    raise RuntimeError("re-placement crossing was not found in the placement CSV")


def _compact_geoms(
    geometry: Sequence[GeometryRow],
    n_core: int,
    n_clusters: int,
) -> tuple[CompactGeom, ...]:
    geo = _geo_at(geometry, observed_frequency_hz(Z_EVAL))
    rows = []
    for label, count in (("n_c_1", 1), ("placeholder_10000h_snr1", n_clusters)):
        elements = n_core * count
        nx, ny, b_min, b_max = tile_baselines_m(elements)
        rows.append(
            CompactGeom(
                n_clusters=count,
                n_core_elements=elements,
                nx=nx,
                ny=ny,
                b_min_m=b_min,
                b_max_m=b_max,
                k_min=k_perpendicular_mpc(b_min, geo.wavelength_m, geo.dc_mpc),
                k_max=k_perpendicular_mpc(b_max, geo.wavelength_m, geo.dc_mpc),
                label=label,
            )
        )
    return tuple(rows)


def _chromatic_budgets(rows: Sequence[ChromaticRow], label: str = "") -> tuple:
    specs = (
        (BUDGET_H1, 1.0, "ratio_horizon_shell"),
        (BUDGET_H5, 0.2, "ratio_horizon_shell"),
        (BUDGET_B1, 1.0, "ratio_buffer_shell"),
        (BUDGET_B5, 0.2, "ratio_buffer_shell"),
    )
    by_frequency: dict[float, list[ChromaticRow]] = {}
    for row in rows:
        by_frequency.setdefault(row.frequency_hz, []).append(row)
    budgets = []
    for frequency in clock_frequencies_hz():
        series = sorted(by_frequency[frequency], key=lambda item: item.sigma_m)
        for name, target, field in specs:
            budget_name = f"{label}_{name}" if label else name
            points = [(item.sigma_m, getattr(item, field)) for item in series]
            budgets.append(_budget_from_points(frequency, budget_name, target, points))
    return tuple(budgets)


def _horizon_at(rows: Sequence[ChromaticRow], frequency_hz: float, sigma_m: float) -> ChromaticRow:
    matches = [
        row
        for row in rows
        if math.isclose(row.frequency_hz, frequency_hz, abs_tol=1.0) and row.sigma_m == sigma_m
    ]
    if len(matches) != 1:
        raise RuntimeError(f"expected one chromatic row at {frequency_hz} Hz and sigma {sigma_m}")
    return matches[0]


def _sigma_square_index(rows: Sequence[ChromaticRow], frequency_hz: float) -> float:
    low = _horizon_at(rows, frequency_hz, SCALE_LO_M).ratio_horizon_shell
    high = _horizon_at(rows, frequency_hz, SCALE_HI_M).ratio_horizon_shell
    if low <= 0.0:
        raise RuntimeError("sigma^2 index needs a positive horizon-shell ratio at 1e-8 m")
    return (high / low) / SCALE_FACTOR


def _fraction(part: float, total: float) -> float:
    if total <= 0.0:
        return 0.0
    return part / total


def _diagnostic_rows(
    system,
    chromatic_by_sky: dict[str, tuple[ChromaticRow, ...]],
    spectra: dict[str, dict[str, float]],
    convergence: dict[str, dict[int, float]],
    frequency_hz: float,
) -> tuple[DiagnosticRow, ...]:
    b_max = 0.0
    for eq in system.equations:
        dx = system.coords[eq.i][0] - system.coords[eq.j][0]
        dy = system.coords[eq.i][1] - system.coords[eq.j][1]
        b_max = max(b_max, math.hypot(dx, dy))
    catalog = (
        (SKY_ONE_NAME, SKY_ONE),
        (SKY_FOUR, SKY_SOURCES),
        (SKY_MANY_NAME, SKY_MANY),
    )
    rows = []
    for sky_name, sources in catalog:
        spectrum = spectra[sky_name]
        grid = chromatic_by_sky[sky_name]
        sample = _horizon_at(grid, frequency_hz, DIAG_SIGMA_M)
        separation = _max_separation(sources)
        total = spectrum["power_total"]
        rows.append(
            DiagnosticRow(
                sky=sky_name,
                n_sources=len(sources),
                max_separation=separation,
                frequency_hz=frequency_hz,
                sigma_m=DIAG_SIGMA_M,
                n_real=N_REALIZATIONS,
                true_gain_span=spectrum["true_gain_span"],
                unwrap_max_abs=spectrum["unwrap_max_abs"],
                highbin_fraction=_fraction(spectrum["power_highbin"], total),
                beyond_sep_fraction=_fraction(spectrum["power_beyond_sep"], total),
                beyond_horizon_fraction=_fraction(spectrum["power_beyond_horizon"], total),
                beyond_sum_fraction=_fraction(spectrum["power_beyond_sum"], total),
                tau_horizon_s=b_max / C_M_S,
                tau_sep_s=b_max * separation / C_M_S,
                phase_second_diff=(
                    spectrum["phase_diff_sum"] / spectrum["phase_diff_count"]
                    if spectrum["phase_diff_count"]
                    else 0.0
                ),
                ratio_horizon_shell=sample.ratio_horizon_shell,
                ratio_buffer_shell=sample.ratio_buffer_shell,
                sigma_square_index=_sigma_square_index(grid, frequency_hz),
                ratio_n11=convergence[sky_name][11],
                ratio_n21=convergence[sky_name][21],
                ratio_n41=convergence[sky_name][41],
                n_conv=CONV_N_REAL,
            )
        )
    return tuple(rows)


def _budget_phrase(row) -> str:
    if row.status == "inside" and row.sigma_m is not None:
        return f"{_num(row.sigma_m)} m"
    if row.status == "above":
        edge = row.hi_sigma_m if row.hi_sigma_m is not None else float("nan")
        return f"above {_num(edge)} m"
    edge = row.lo_sigma_m if row.lo_sigma_m is not None else float("nan")
    return f"below {_num(edge)} m"


def _budget_by_frequency(budgets, name: str) -> str:
    parts = []
    for frequency in clock_frequencies_hz():
        match = next(item for item in budgets if item.frequency_hz == frequency and item.budget == name)
        parts.append(f"{_mhz(frequency)} MHz {_budget_phrase(match)}")
    return "; ".join(parts)


def _unknown_threshold(budgets, sensitivity: dict[str, str]) -> str:
    sens = "; ".join(
        f"{_mhz(frequency)} MHz {sensitivity[_mhz(frequency)]} m" for frequency in clock_frequencies_hz()
    )
    return (
        "Sensitivity budget SNR loss <= 10 percent (planning estimate, sigma from sim.placement_tolerance): "
        f"{sens}. "
        "Realistic chromatic leakage replaces the no-avoidance proxy. "
        "Horizon-window leaked power over D2s <= 1 (calculated): "
        f"{_budget_by_frequency(budgets, BUDGET_H1)}. "
        "Horizon-window leaked power over D2s <= 0.2 (calculated): "
        f"{_budget_by_frequency(budgets, BUDGET_H5)}. "
        "Horizon plus the published 0.1 h Mpc^-1 buffer, leaked power over D2s <= 1 (calculated): "
        f"{_budget_by_frequency(budgets, BUDGET_B1)}. "
        "The same buffer at <= 0.2 (calculated): "
        f"{_budget_by_frequency(budgets, BUDGET_B5)}. "
        "Required survey accuracy is sigma_survey <= the allowable sigma_u. "
        "The allowance uses the four point sources in sim.beamformer_cal. "
        "A single source at direction cosines l = 0.3, m = 0.2 and a deterministic "
        "direction-cosine lattice are controls. They do not set this allowance. "
        "DEC-009 reference band 0.05-0.20 m (planning estimate)."
    )


def _summary_rows(placement_rows: Sequence[dict[str, str]], budgets, sensitivity: dict[str, str]) -> tuple[SummaryRow, ...]:
    ordered: list[str] = []
    stored: dict[str, dict[str, str]] = {}
    for row in placement_rows:
        if row["record"] != "summary":
            continue
        mode = row["item"]
        if mode not in stored:
            stored[mode] = {}
            ordered.append(mode)
        stored[mode][row["quantity"]] = row["value"]
    if _UNKNOWN_MODE not in stored or stored[_UNKNOWN_MODE].get("class") != "survey-and-model":
        raise RuntimeError("placement summary is missing the unknown-offset class")
    stored[_UNKNOWN_MODE]["threshold"] = _unknown_threshold(budgets, sensitivity)
    built = []
    for mode in ordered:
        classification = stored[mode].get("class")
        threshold = stored[mode].get("threshold")
        if not classification or threshold is None:
            raise RuntimeError(f"placement summary row is incomplete: {mode}")
        built.append(SummaryRow(mode, classification, threshold))
    return tuple(built)


def _parseval_error() -> float:
    window = _blackman_harris(N_CHAN)
    cosines, sines = _dft_trig(N_CHAN)
    samples = [0.0] * N_CHAN
    samples[0] = 1.0
    samples[3] = -0.5
    samples[-1] = 0.25
    weighted = [window[index] * samples[index] for index in range(N_CHAN)]
    total = 0.0
    for bin_index in range(N_CHAN):
        real = 0.0
        imag = 0.0
        for channel in range(N_CHAN):
            real += weighted[channel] * cosines[bin_index][channel]
            imag += weighted[channel] * sines[bin_index][channel]
        total += (real * real + imag * imag) / (N_CHAN * N_CHAN)
    mean_power = sum(value * value for value in weighted) / N_CHAN
    return abs(total - mean_power)


def _solver_errors(system, amp_cols, phase_cols) -> tuple[float, float, float]:
    n_core = len(system.coords)
    _eta, _phi, gains = _draw_gains(make_rng("gains", 0), n_core)
    wave = wavelength_m(observed_frequency_hz(Z_EVAL))
    vis = []
    sky_error = 0.0
    wavenumber = 2.0 * math.pi / wave
    for eq in system.equations:
        dx = system.coords[eq.i][0] - system.coords[eq.j][0]
        dy = system.coords[eq.i][1] - system.coords[eq.j][1]
        reference = sky_visibility(dx, dy, wave)
        real = 0.0
        imag = 0.0
        for ell, em, flux in SKY_SOURCES:
            phase = -wavenumber * (dx * ell + dy * em)
            real += flux * math.cos(phase)
            imag += flux * math.sin(phase)
        sky_error = max(sky_error, abs(complex(real, imag) - reference))
        vis.append(gains[eq.i] * gains[eq.j].conjugate() * reference)
    eta_ref, phi_ref = solve_gains(system, vis)
    n_unk = len(system.normal_amp)
    logs = [math.log(abs(value)) for value in vis]
    phases = _align_phases(
        [math.atan2(value.imag, value.real) for value in vis],
        system.group_eqs,
    )
    rhs_amp = [0.0] * n_unk
    rhs_phase = [0.0] * n_unk
    for eq, log_value, phase_value in zip(system.equations, logs, phases):
        rhs_amp[eq.i] += log_value
        rhs_amp[eq.j] += log_value
        rhs_amp[n_core + eq.group] += log_value
        rhs_phase[eq.i] += phase_value
        rhs_phase[eq.j] -= phase_value
        rhs_phase[n_core + eq.group] += phase_value
    eta_hat = _apply_columns(amp_cols, rhs_amp, n_core)
    phi_hat = _apply_columns(phase_cols, rhs_phase, n_core)
    amp_error = max(abs(left - right) for left, right in zip(eta_hat, eta_ref))
    phase_error = max(abs(left - right) for left, right in zip(phi_hat, phi_ref))
    return amp_error, phase_error, sky_error


def _nondecreasing(values: Sequence[float]) -> bool:
    for left, right in zip(values, values[1:]):
        if right < left - max(1.0e-12, 1.0e-9 * abs(left)):
            return False
    return True


def _build_checks(
    geometry: Sequence[GeometryRow],
    retention: Sequence[RetentionRow],
    thresholds: Sequence[ThresholdRow],
    chromatic: Sequence[ChromaticRow],
    sky,
    p32_d2n: float,
    n_core: int,
    system,
    amp_cols,
    phase_cols,
    buffer: float,
    diagnostics: Sequence[DiagnosticRow] = (),
    control_budgets: Sequence = (),
    budgets: Sequence = (),
) -> tuple[Check, ...]:
    checks: list[Check] = []
    slope_ok = True
    slope_detail = "delay-mapping slope matches Dc H0 E(z) sin(theta) / (c (1+z))"
    for geo in geometry:
        direct = wedge_slope(geo.dc_mpc, geo.redshift, 1.0)
        via = slope_from_delay(geo.dc_mpc, geo.redshift, geo.frequency_hz, geo.b_core_max_m, 1.0)
        scale = max(abs(direct), 1.0e-30)
        if abs(direct - via) / scale > 1.0e-9 or abs(direct - geo.slope_horizon) / scale > 1.0e-12:
            slope_ok = False
            slope_detail = f"slope mismatch at {_mhz(geo.frequency_hz)} MHz"
            break
    checks.append(_check("slope_identity", slope_ok, slope_detail))

    formula_ok = True
    for slope in (0.0, 0.5, geo.slope_horizon, geo.slope_primary):
        for k0 in K_GRID:
            left = full_shell_retention(slope, k0, 0.0)
            right = zero_buffer_retention(slope)
            if abs(left - right) > 1.0e-12:
                formula_ok = False
    checks.append(_check(
        "zero_buffer_formula",
        formula_ok,
        "zero-buffer retention equals 1 - slope/sqrt(1+slope^2)",
    ))

    monotone_ok = True
    for slope in (geo.slope_horizon, geo.slope_primary):
        fractions = [full_shell_retention(slope, K_PER_MPC, step * buffer / 4.0) for step in range(0, 6)]
        if not _nondecreasing(list(reversed(fractions))):
            # fractions fall as the buffer rises; reversed sequence must rise.
            monotone_ok = False
        if not all(fractions[index] >= fractions[index + 1] - 1.0e-15 for index in range(len(fractions) - 1)):
            monotone_ok = False
    checks.append(_check(
        "retention_monotone",
        monotone_ok,
        "full-shell retention is non-increasing in the buffer",
    ))

    z51 = _geo_at(geometry, observed_frequency_hz(Z_EVAL))
    checks.append(_check(
        "z51_distance",
        z51.dc_mpc == sky.dc_mpc and abs(z51.b_k01_m - sky.b_perp_m) <= 1.0e-9,
        "z = 51 uses the pathfinder comoving distance and perpendicular baseline",
    ))
    layout = p32_configuration()
    core = grid_coordinates(layout.nx, layout.ny, SPACING_M)
    _nx, _ny, _bmin, b_max = tile_baselines_m(n_core)
    checks.append(_check(
        "compact_tile_n1",
        abs(b_max - max_baseline_m(core)) <= 1.0e-9 and (_nx, _ny) == (layout.nx, layout.ny),
        "N_c = 1 tiling reproduces the 6 by 4 core diagonal",
    ))
    d2n_one = _noise(
        sky.tsys_k,
        A_EFF_M2,
        n_core,
        T_INT_S,
        sky.wavelength_m,
        sky.dc_mpc,
        sky.ddc_mpc,
    )
    scale = max(abs(p32_d2n), 1.0e-30)
    checks.append(_check(
        "d2n_pathfinder",
        abs(d2n_one - p32_d2n) / scale <= 1.0e-12,
        "placeholder one-cluster D2n matches evaluate_reference P32",
    ))

    lock_ok = True
    lock_detail = "no-wedge coherent counts match the intercluster locks"
    for name, expected in _LOCK_10000_SNR1.items():
        row = _find_threshold(thresholds, name, 10000.0, "snr_1", VISIBILITY, LINE_NONE)
        if row.n_clusters != expected:
            lock_ok = False
            lock_detail = f"{name} SNR=1 at 10000 h is {row.n_clusters}, lock {expected}"
    snr5 = _find_threshold(thresholds, PLACEHOLDER, 10000.0, "snr_5", VISIBILITY, LINE_NONE)
    if snr5.n_clusters != _LOCK_PLACEHOLDER_SNR5:
        lock_ok = False
        lock_detail = f"placeholder SNR=5 at 10000 h is {snr5.n_clusters}"
    checks.append(_check("nowedge_locks", lock_ok, lock_detail))

    factor_ok = True
    for row in thresholds:
        if row.line == LINE_NONE or row.architecture != VISIBILITY:
            continue
        plain = _find_threshold(
            thresholds, row.element_baseline, row.t_int_h, row.snr_name, VISIBILITY, LINE_NONE
        )
        if row.f_sampled is None or plain.n_clusters is None or row.n_clusters is None:
            factor_ok = False
            continue
        if abs(row.f_sampled - 1.0) <= 1.0e-12 and row.n_clusters != plain.n_clusters:
            factor_ok = False
        if row.f_sampled < 1.0 - 1.0e-12 and row.n_clusters < plain.n_clusters:
            factor_ok = False
    checks.append(_check(
        "visibility_factor",
        factor_ok,
        "visibility thresholds match the no-wedge count when f_sampled = 1 and rise when f_sampled < 1",
    ))

    same_ok = True
    for baseline in (PLACEHOLDER, FULLWAVE, ANALYTIC_E1):
        for hours in INTEGRATION_H:
            for snr_name, _limit in THRESHOLDS:
                for architecture in (VISIBILITY, COMPACT):
                    moderate = _find_threshold(thresholds, baseline, hours, snr_name, architecture, LINE_MODERATE)
                    pessimistic = _find_threshold(
                        thresholds, baseline, hours, snr_name, architecture, LINE_PESSIMISTIC
                    )
                    if moderate.n_clusters != pessimistic.n_clusters or moderate.f_sampled != pessimistic.f_sampled:
                        same_ok = False
    checks.append(_check(
        "pessimistic_buffer_only",
        same_ok,
        "pessimistic thresholds use the moderate buffer and add no redundant-only factor",
    ))

    compact_ok = True
    compact_detail = "each compact threshold meets the limit and the predecessor does not"
    for row in thresholds:
        if row.architecture != COMPACT or row.line == LINE_NONE:
            continue
        if row.n_clusters is None or row.d2n_over_d2s is None or row.f_sampled is None:
            compact_ok = False
            compact_detail = f"compact {row.element_baseline} {row.line} has no window"
            break
        if row.d2n_over_d2s > row.ratio_limit * (1.0 + 1.0e-9):
            compact_ok = False
            compact_detail = f"compact count {row.n_clusters} exceeds the limit"
            break
        if row.n_clusters == 1:
            continue
        reference = _find_threshold(
            thresholds, row.element_baseline, row.t_int_h, row.snr_name, COMPACT, LINE_NONE
        )
        if reference.n_clusters is None or reference.d2n_over_d2s is None:
            compact_ok = False
            break
        fraction = _f_compact(geometry, row.line, buffer, n_core, row.n_clusters - 1)
        if fraction <= 0.0:
            continue
        previous = reference.d2n_over_d2s * reference.n_clusters / (row.n_clusters - 1) / math.sqrt(fraction)
        if previous <= row.ratio_limit:
            compact_ok = False
            compact_detail = f"compact predecessor of {row.n_clusters} still meets {row.line}"
            break
    checks.append(_check("compact_integer", compact_ok, compact_detail))

    group_sum = sum(group.count for group in system.groups)
    checks.append(_check(
        "group_census",
        group_sum == len(system.equations) and len(system.groups) > 0,
        f"{group_sum} grouped baselines and {len(system.groups)} groups",
    ))

    amp_error, phase_error, sky_error = _solver_errors(system, amp_cols, phase_cols)
    checks.append(_check(
        "solver_agreement",
        amp_error <= 1.0e-8 and phase_error <= 1.0e-8,
        f"max abs gain difference amp {amp_error:.3e} phase {phase_error:.3e}",
    ))
    checks.append(_check(
        "sky_inline",
        sky_error <= 1.0e-12,
        f"inline sky differs from sky_visibility by {sky_error:.3e}",
    ))
    parseval = _parseval_error()
    checks.append(_check(
        "parseval",
        parseval <= 1.0e-9,
        f"windowed DFT power differs from the mean square by {parseval:.3e}",
    ))

    chroma_ok = True
    by_frequency: dict[float, list[ChromaticRow]] = {}
    for row in chromatic:
        by_frequency.setdefault(row.frequency_hz, []).append(row)
    for series in by_frequency.values():
        series.sort(key=lambda item: item.sigma_m)
        if not _nondecreasing([item.ratio_horizon_shell for item in series]):
            chroma_ok = False
        if not _nondecreasing([item.ratio_buffer_shell for item in series]):
            chroma_ok = False
        if any(item.ratio_horizon_shell < 0.0 or item.ratio_buffer_shell < 0.0 for item in series):
            chroma_ok = False
    checks.append(_check(
        "chromatic_monotone",
        chroma_ok,
        "horizon-shell and buffer-shell ratios are non-decreasing in sigma_u",
    ))
    fwhm_ok = all(0.0 < geo.fwhm_deg <= 180.0 for geo in geometry)
    checks.append(_check("fwhm_range", fwhm_ok, "free-space element FWHM lies in (0, 180] deg"))
    buffer_ok = abs(buffer - POBER_BUFFER_H * (H0_KM_S_MPC / 100.0)) <= 1.0e-15
    checks.append(_check(
        "buffer_conversion",
        buffer_ok,
        "0.1 h Mpc^-1 converts with h = H0/100 into Mpc^-1",
    ))
    retained_ok = all(0.0 <= row.f_full <= 1.0 and 0.0 <= row.f_core <= 1.0 for row in retention)
    checks.append(_check("retention_bounds", retained_ok, "retention fractions lie in [0, 1]"))
    checks.extend(_diagnostic_checks(diagnostics, control_budgets, budgets))
    return tuple(checks)


def _allowance_rank(budget) -> float:
    if budget.status == "below":
        return 0.0
    if budget.status == "above":
        return math.inf
    if budget.sigma_m is None:
        return math.nan
    return budget.sigma_m


def _diagnostic_checks(diagnostics: Sequence[DiagnosticRow], control_budgets, budgets) -> tuple[Check, ...]:
    checks: list[Check] = []
    by_sky = {row.sky: row for row in diagnostics}
    present = SKY_ONE_NAME in by_sky and SKY_FOUR in by_sky and SKY_MANY_NAME in by_sky
    smooth = False
    detail = "diagnostic rows are missing"
    if present:
        one = by_sky[SKY_ONE_NAME]
        four = by_sky[SKY_FOUR]
        smooth = (
            one.true_gain_span == 0.0
            and four.true_gain_span == 0.0
            and by_sky[SKY_MANY_NAME].true_gain_span == 0.0
            and one.unwrap_max_abs < 1.0e-8
            and four.unwrap_max_abs < 1.0e-8
            and by_sky[SKY_MANY_NAME].unwrap_max_abs < 1.0e-8
            and one.highbin_fraction < 1.0e-4
            and four.highbin_fraction > 1.0e-2
            and four.highbin_fraction > 100.0 * one.highbin_fraction
        )
        detail = (
            f"one high-bin {one.highbin_fraction:.3e}, four high-bin {four.highbin_fraction:.3e}, "
            f"unwrap {one.unwrap_max_abs:.3e} {four.unwrap_max_abs:.3e} "
            f"{by_sky[SKY_MANY_NAME].unwrap_max_abs:.3e}"
        )
    checks.append(_check("diagnostic_smooth_control", smooth, detail))
    scale_ok = present and all(0.5 <= row.sigma_square_index <= 2.0 for row in diagnostics)
    scale_detail = ", ".join(f"{row.sky} {row.sigma_square_index:.3f}" for row in diagnostics)
    checks.append(_check(
        "diagnostic_sigma_square",
        scale_ok,
        f"horizon-shell ratio from 1e-8 m to 1e-6 m over 10000 is {scale_detail}",
    ))
    conv_ok = present and all(
        row.ratio_n21 > 0.0 and 0.5 <= row.ratio_n41 / row.ratio_n21 <= 2.0 for row in diagnostics
    )
    conv_detail = ", ".join(
        f"{row.sky} N21 {row.ratio_n21:.3e} N41 {row.ratio_n41:.3e}" for row in diagnostics
    )
    checks.append(_check(
        "diagnostic_convergence",
        conv_ok,
        f"N=41 over N=21 at 4 realizations is {conv_detail}",
    ))
    order_ok = bool(control_budgets) and bool(budgets)
    order_bits = []
    for frequency in clock_frequencies_hz():
        if not control_budgets or not budgets:
            break
        one = next(
            item
            for item in control_budgets
            if item.frequency_hz == frequency and item.budget == f"{SKY_ONE_NAME}_{BUDGET_H1}"
        )
        many = next(
            item
            for item in control_budgets
            if item.frequency_hz == frequency and item.budget == f"{SKY_MANY_NAME}_{BUDGET_H1}"
        )
        four = next(item for item in budgets if item.frequency_hz == frequency and item.budget == BUDGET_H1)
        ranks = (_allowance_rank(one), _allowance_rank(four), _allowance_rank(many))
        order_bits.append(
            f"{_mhz(frequency)} {one.status} {_budget_phrase(one)}; "
            f"{four.status} {_budget_phrase(four)}; {many.status} {_budget_phrase(many)}"
        )
        if not (ranks[0] + 1.0e-30 >= ranks[1] and ranks[1] + 1.0e-30 >= ranks[2]):
            order_ok = False
    checks.append(_check(
        "diagnostic_control_order",
        order_ok,
        "horizon SNR=1 allowances order one, four, lattice; " + "; ".join(order_bits),
    ))
    return tuple(checks)


def evaluate_study() -> Study:
    n_core, _n_halo, n_total = _require_anchors()
    sky, ref_rows = evaluate_reference()
    p32 = next(item for item in ref_rows if item.config.name == "P32")
    system = build_core_system()
    amp_cols, phase_cols = _factor_normals(system)
    buffer = buffer_mpc_inv()
    geometry = _build_geometry(sky.dc_mpc)
    retention = _retention_rows(geometry, buffer)
    thresholds = _build_thresholds(geometry, buffer, n_core, n_total, sky)
    anchor = _find_threshold(thresholds, PLACEHOLDER, 10000.0, "snr_1", VISIBILITY, LINE_NONE)
    if anchor.n_clusters is None:
        raise RuntimeError("placeholder no-wedge threshold is missing")
    compact = _compact_geoms(geometry, n_core, anchor.n_clusters)
    signal = _signal_mK()
    spectra = {
        SKY_FOUR: _empty_spectrum(),
        SKY_ONE_NAME: _empty_spectrum(),
        SKY_MANY_NAME: _empty_spectrum(),
    }
    sky_catalog = (
        (SKY_FOUR, SKY_SOURCES),
        (SKY_ONE_NAME, SKY_ONE),
        (SKY_MANY_NAME, SKY_MANY),
    )
    chromatic_by_sky: dict[str, tuple[ChromaticRow, ...]] = {}
    for sky_name, sources in sky_catalog:
        chromatic_by_sky[sky_name] = _chromatic_rows(
            system,
            geometry,
            buffer,
            signal,
            amp_cols,
            phase_cols,
            sources=sources,
            sky_name=sky_name,
            spectrum=spectra[sky_name],
        )
    chromatic = chromatic_by_sky[SKY_FOUR]
    controls = chromatic_by_sky[SKY_ONE_NAME] + chromatic_by_sky[SKY_MANY_NAME]
    budgets = _chromatic_budgets(chromatic)
    control_budgets = _chromatic_budgets(chromatic_by_sky[SKY_ONE_NAME], SKY_ONE_NAME) + _chromatic_budgets(
        chromatic_by_sky[SKY_MANY_NAME], SKY_MANY_NAME
    )
    diag_frequency = observed_frequency_hz(Z_EVAL)
    convergence: dict[str, dict[int, float]] = {name: {} for name, _sources in sky_catalog}
    for n_conv in CONV_CHANNELS:
        for sky_name, sources in sky_catalog:
            conv_rows = _chromatic_rows(
                system,
                geometry,
                buffer,
                signal,
                amp_cols,
                phase_cols,
                sources=sources,
                sky_name=sky_name,
                frequencies=(diag_frequency,),
                sigmas=(DIAG_SIGMA_M,),
                n_chan=n_conv,
                n_real=CONV_N_REAL,
            )
            convergence[sky_name][n_conv] = conv_rows[0].ratio_horizon_shell
    diagnostics = _diagnostic_rows(system, chromatic_by_sky, spectra, convergence, diag_frequency)
    placement_rows = _read_placement_rows()
    sensitivity = _placement_sigma_map(placement_rows, "snr_loss_10")
    proxy = _placement_sigma_map(placement_rows, "leakage_snr1")
    proxy5 = _placement_sigma_map(placement_rows, "leakage_snr5")
    summary = _summary_rows(placement_rows, budgets, sensitivity)
    n_baselines = len(system.equations)
    n_multi = sum(group.count for group in system.groups if group.count > 1)
    dex_horizontal, dex_planarity = _dex_metres()
    checks = _build_checks(
        geometry,
        retention,
        thresholds,
        chromatic,
        sky,
        p32.d2n_mk2,
        n_core,
        system,
        amp_cols,
        phase_cols,
        buffer,
        diagnostics,
        control_budgets,
        budgets,
    )
    return Study(
        geometry=geometry,
        retention=retention,
        compact=compact,
        thresholds=thresholds,
        chromatic=chromatic,
        controls=controls,
        control_budgets=control_budgets,
        diagnostics=diagnostics,
        budgets=budgets,
        summary=summary,
        checks=checks,
        buffer_mpc=buffer,
        hubble_h=_hubble_h(),
        signal_mK=signal,
        d2n_ref_mk2=p32.d2n_mk2,
        p32_ratio=p32.d2n_over_d2s,
        redundant_fraction=n_multi / n_baselines,
        n_multi_baselines=n_multi,
        n_core_baselines=n_baselines,
        n_groups=len(system.groups),
        re_place_m=_re_place_m(placement_rows),
        dex_horizontal_m=dex_horizontal,
        dex_planarity_m=dex_planarity,
        sensitivity_sigma=sensitivity,
        proxy_sigma=proxy,
        proxy_sigma_snr5=proxy5,
    )


def _add(rows: list[tuple[str, ...]], record: str, item: str, case: str, quantity: str, value: str, unit: str, result_class: str) -> None:
    rows.append((record, item, case, quantity, value, unit, result_class))


def _budget_lookup(study: Study, frequency_hz: float, name: str):
    return next(item for item in study.budgets if item.frequency_hz == frequency_hz and item.budget == name)


def _comparison_levels(study: Study) -> tuple[tuple[str, float, str], ...]:
    return _REFERENCE_LEVELS + (
        ("dex_location", study.dex_horizontal_m, RESULT_PUBLISHED),
        ("dex_planarity", study.dex_planarity_m, RESULT_PUBLISHED),
        ("re_place", study.re_place_m, RESULT_CALCULATED),
    )


def csv_rows(study: Study) -> tuple[tuple[str, ...], ...]:
    rows: list[tuple[str, ...]] = []
    _add(rows, "anchor", "buffer", "", "buffer_h_mpc", _num(POBER_BUFFER_H), "h Mpc^-1", RESULT_PUBLISHED)
    _add(rows, "anchor", "buffer", "", "buffer_mpc", _num(study.buffer_mpc), "Mpc^-1", RESULT_CALCULATED)
    _add(rows, "anchor", "hubble", "", "h", _num(study.hubble_h), "1", RESULT_CALCULATED)
    _add(rows, "anchor", "d2s", "", "d2s_mk2", format_fixed(D2S_MK2, 2), "mK^2", RESULT_CALCULATED)
    _add(rows, "anchor", "signal", "", "t_sig_mk", _num(study.signal_mK), "mK", RESULT_CALCULATED)
    _add(rows, "anchor", "p32", "", "d2n_mk2", format_sci(study.d2n_ref_mk2), "mK^2", RESULT_CALCULATED)
    _add(rows, "anchor", "p32", "", "d2n_over_d2s", format_sci(study.p32_ratio), "1", RESULT_CALCULATED)
    _add(rows, "anchor", "channels", "", "n_chan", str(N_CHAN), "1", RESULT_PLANNING)
    _add(rows, "anchor", "shell", "", "half_width_mpc", _num(SHELL_HALF), "Mpc^-1", RESULT_PLANNING)
    _add(rows, "anchor", "realizations", "", "n_real", str(N_REALIZATIONS), "1", RESULT_PLANNING)
    _add(rows, "anchor", "redundancy", "", "n_baselines", str(study.n_core_baselines), "1", RESULT_CALCULATED)
    _add(rows, "anchor", "redundancy", "", "n_groups", str(study.n_groups), "1", RESULT_CALCULATED)
    _add(rows, "anchor", "redundancy", "", "n_multi_baselines", str(study.n_multi_baselines), "1", RESULT_CALCULATED)
    _add(rows, "anchor", "redundancy", "", "redundant_fraction", _num(study.redundant_fraction), "1", RESULT_CALCULATED)
    _add(rows, "anchor", "re_place", "", "sigma_m", _num(study.re_place_m), "m", RESULT_CALCULATED)
    _add(rows, "anchor", "dex", "location", "sigma_m", _num(study.dex_horizontal_m), "m", RESULT_PUBLISHED)
    _add(rows, "anchor", "dex", "planarity", "sigma_m", _num(study.dex_planarity_m), "m", RESULT_PUBLISHED)
    for geo in study.geometry:
        case = f"f={_mhz(geo.frequency_hz)}"
        _add(rows, "geometry", "wedge", case, "redshift", _num(geo.redshift), "1", RESULT_CALCULATED)
        _add(rows, "geometry", "wedge", case, "dc_mpc", _num(geo.dc_mpc), "Mpc", RESULT_CALCULATED)
        _add(rows, "geometry", "wedge", case, "fwhm_deg", _num(geo.fwhm_deg), "deg", RESULT_PLANNING)
        _add(rows, "geometry", "wedge", case, "sin_half", _num(geo.sin_half), "1", RESULT_PLANNING)
        _add(rows, "geometry", "wedge", case, "slope_horizon", _num(geo.slope_horizon), "1", RESULT_CALCULATED)
        _add(rows, "geometry", "wedge", case, "slope_primary", _num(geo.slope_primary), "1", RESULT_CALCULATED)
        _add(rows, "geometry", "wedge", case, "b_k01_m", _num(geo.b_k01_m), "m", RESULT_CALCULATED)
        _add(rows, "geometry", "wedge", case, "b_core_max_m", _num(geo.b_core_max_m), "m", RESULT_CALCULATED)
        _add(rows, "geometry", "wedge", case, "b_full_max_m", _num(geo.b_full_max_m), "m", RESULT_CALCULATED)
        _add(rows, "geometry", "wedge", case, "k_core_min", format_sci(geo.k_core_min), "Mpc^-1", RESULT_CALCULATED)
        _add(rows, "geometry", "wedge", case, "k_core_max", format_sci(geo.k_core_max), "Mpc^-1", RESULT_CALCULATED)
        _add(rows, "geometry", "wedge", case, "k_full_max", format_sci(geo.k_full_max), "Mpc^-1", RESULT_CALCULATED)
        _add(rows, "geometry", "wedge", case, "k_parallel_max", _num(geo.k_parallel_max), "Mpc^-1", RESULT_CALCULATED)
    for row in study.retention:
        case = f"f={_mhz(row.frequency_hz)};line={row.line};k={_num(row.k_mpc)}"
        _add(rows, "retention", row.line, case, "f_full", format_sci(row.f_full), "1", RESULT_CALCULATED)
        _add(rows, "retention", row.line, case, "f_core", format_sci(row.f_core), "1", RESULT_CALCULATED)
        _add(rows, "retention", row.line, case, "f_halo", format_sci(row.f_halo), "1", RESULT_CALCULATED)
    for row in study.compact:
        case = row.label
        _add(rows, "compact", case, case, "n_clusters", str(row.n_clusters), "1", RESULT_CALCULATED)
        _add(rows, "compact", case, case, "nx", str(row.nx), "1", RESULT_CALCULATED)
        _add(rows, "compact", case, case, "ny", str(row.ny), "1", RESULT_CALCULATED)
        _add(rows, "compact", case, case, "b_max_m", _num(row.b_max_m), "m", RESULT_CALCULATED)
        _add(rows, "compact", case, case, "k_max", format_sci(row.k_max), "Mpc^-1", RESULT_CALCULATED)
    for row in study.thresholds:
        case = (
            f"baseline={row.element_baseline};t={format_fixed(row.t_int_h, 0)};"
            f"snr={row.snr_name};arch={row.architecture};line={row.line}"
        )
        _add(rows, "threshold", row.architecture, case, "f_sampled", _f_text(row), "1", RESULT_CALCULATED)
        _add(rows, "threshold", row.architecture, case, "n_clusters", _count_text(row.n_clusters), "1", RESULT_CALCULATED)
        _add(rows, "threshold", row.architecture, case, "landings_low", _count_text(row.landings_low), "1", RESULT_CALCULATED)
        _add(rows, "threshold", row.architecture, case, "landings_high", _count_text(row.landings_high), "1", RESULT_CALCULATED)
        _add(rows, "threshold", row.architecture, case, "d2n_over_d2s", _opt(row.d2n_over_d2s), "1", RESULT_CALCULATED)
    for row in study.chromatic:
        case = f"f={_mhz(row.frequency_hz)};sigma={_num(row.sigma_m)}"
        _add(rows, "chromatic", "horizon_shell", case, "ratio", format_sci(row.ratio_horizon_shell), "1", RESULT_CALCULATED)
        _add(rows, "chromatic", "buffer_shell", case, "ratio", format_sci(row.ratio_buffer_shell), "1", RESULT_CALCULATED)
        _add(rows, "chromatic", "horizon_integrated", case, "ratio", format_sci(row.ratio_horizon_integrated), "1", RESULT_CALCULATED)
        _add(rows, "chromatic", "all", case, "ratio", format_sci(row.ratio_chromatic), "1", RESULT_CALCULATED)
        _add(rows, "chromatic", "proxy", case, "leakage", format_sci(row.leakage_proxy), "1", RESULT_CALCULATED)
        _add(rows, "chromatic", "epsilon", case, "epsilon_rms", format_sci(row.epsilon_rms), "1", RESULT_CALCULATED)
    for row in study.controls:
        case = f"sky={row.sky};f={_mhz(row.frequency_hz)};sigma={_num(row.sigma_m)}"
        _add(rows, "control", "horizon_shell", case, "ratio", format_sci(row.ratio_horizon_shell), "1", RESULT_CALCULATED)
        _add(rows, "control", "buffer_shell", case, "ratio", format_sci(row.ratio_buffer_shell), "1", RESULT_CALCULATED)
        _add(rows, "control", "epsilon", case, "epsilon_rms", format_sci(row.epsilon_rms), "1", RESULT_CALCULATED)
    for row in study.diagnostics:
        case = f"sky={row.sky};f={_mhz(row.frequency_hz)};sigma={_num(row.sigma_m)}"
        _add(rows, "diagnostic", row.sky, case, "n_sources", str(row.n_sources), "1", RESULT_CALCULATED)
        _add(rows, "diagnostic", row.sky, case, "max_separation", _num(row.max_separation), "1", RESULT_CALCULATED)
        _add(rows, "diagnostic", row.sky, case, "true_gain_span", format_sci(row.true_gain_span), "1", RESULT_CALCULATED)
        _add(rows, "diagnostic", row.sky, case, "unwrap_max_abs", format_sci(row.unwrap_max_abs), "1", RESULT_CALCULATED)
        _add(rows, "diagnostic", row.sky, case, "highbin_fraction", format_sci(row.highbin_fraction), "1", RESULT_CALCULATED)
        _add(rows, "diagnostic", row.sky, case, "beyond_sep_fraction", format_sci(row.beyond_sep_fraction), "1", RESULT_CALCULATED)
        _add(rows, "diagnostic", row.sky, case, "beyond_horizon_fraction", format_sci(row.beyond_horizon_fraction), "1", RESULT_CALCULATED)
        _add(rows, "diagnostic", row.sky, case, "beyond_sum_fraction", format_sci(row.beyond_sum_fraction), "1", RESULT_CALCULATED)
        _add(rows, "diagnostic", row.sky, case, "tau_horizon_s", format_sci(row.tau_horizon_s), "s", RESULT_CALCULATED)
        _add(rows, "diagnostic", row.sky, case, "tau_sep_s", format_sci(row.tau_sep_s), "s", RESULT_CALCULATED)
        _add(rows, "diagnostic", row.sky, case, "phase_second_diff", format_sci(row.phase_second_diff), "rad", RESULT_CALCULATED)
        _add(rows, "diagnostic", row.sky, case, "sigma_square_index", _num(row.sigma_square_index), "1", RESULT_CALCULATED)
        _add(rows, "diagnostic", row.sky, case, "ratio_n11", format_sci(row.ratio_n11), "1", RESULT_CALCULATED)
        _add(rows, "diagnostic", row.sky, case, "ratio_n21", format_sci(row.ratio_n21), "1", RESULT_CALCULATED)
        _add(rows, "diagnostic", row.sky, case, "ratio_n41", format_sci(row.ratio_n41), "1", RESULT_CALCULATED)
        _add(rows, "diagnostic", row.sky, case, "n_conv", str(row.n_conv), "1", RESULT_PLANNING)
        for frequency in clock_frequencies_hz():
            grid = study.chromatic if row.sky == SKY_FOUR else tuple(item for item in study.controls if item.sky == row.sky)
            index = _sigma_square_index(grid, frequency)
            scale_case = f"sky={row.sky};f={_mhz(frequency)}"
            _add(rows, "diagnostic", row.sky, scale_case, "sigma_square_index", _num(index), "1", RESULT_CALCULATED)
    for row in study.control_budgets:
        case = f"f={_mhz(row.frequency_hz)};budget={row.budget}"
        _add(rows, "budget", row.budget, case, "status", row.status, "text", RESULT_CALCULATED)
        _add(rows, "budget", row.budget, case, "target", _num(row.target), "1", RESULT_PLANNING)
        sigma = _num(row.sigma_m) if row.sigma_m is not None else row.status
        _add(rows, "budget", row.budget, case, "sigma_m", sigma, "m", RESULT_CALCULATED)
    for row in study.budgets:
        case = f"f={_mhz(row.frequency_hz)};budget={row.budget}"
        _add(rows, "budget", row.budget, case, "status", row.status, "text", RESULT_CALCULATED)
        _add(rows, "budget", row.budget, case, "target", _num(row.target), "1", RESULT_PLANNING)
        sigma = _num(row.sigma_m) if row.sigma_m is not None else row.status
        _add(rows, "budget", row.budget, case, "sigma_m", sigma, "m", RESULT_CALCULATED)
        waves = _num(row.sigma_over_lambda) if row.sigma_over_lambda is not None else row.status
        _add(rows, "budget", row.budget, case, "sigma_over_lambda", waves, "1", RESULT_CALCULATED)
    for frequency in clock_frequencies_hz():
        sens = float(study.sensitivity_sigma[_mhz(frequency)])
        for budget_name in (BUDGET_H1, BUDGET_H5, BUDGET_B1, BUDGET_B5):
            budget = _budget_lookup(study, frequency, budget_name)
            case = f"f={_mhz(frequency)};budget={budget_name};ref=sensitivity"
            ratio = _gap_value(sens, budget)
            _add(rows, "comparison", "sensitivity", case, "gap_ratio", ratio, "1", RESULT_CALCULATED)
        for name, level, result_class in _comparison_levels(study):
            for budget_name in (BUDGET_H1, BUDGET_B1):
                budget = _budget_lookup(study, frequency, budget_name)
                case = f"f={_mhz(frequency)};budget={budget_name};ref={name}"
                _add(rows, "comparison", name, case, "gap_ratio", _gap_value(level, budget), "1", result_class)
    for row in study.summary:
        _add(rows, "summary", row.mode, "", "class", row.classification, "text", RESULT_PLANNING)
        _add(rows, "summary", row.mode, "", "threshold", row.threshold, "text", RESULT_CALCULATED)
    for item in study.checks:
        _add(
            rows,
            "check",
            item.name,
            "",
            "status",
            "pass" if item.passed else "fail",
            "text",
            RESULT_CALCULATED,
        )
        _add(rows, "check", item.name, "", "detail", item.detail, "text", RESULT_CALCULATED)
    return tuple(rows)


def _gap_value(reference: float, budget) -> str:
    if budget.status != "inside" or budget.sigma_m is None or budget.sigma_m <= 0.0:
        return budget.status
    return format_sci(reference / budget.sigma_m)


def render_csv(study: Study) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(CSV_HEADERS)
    for row in csv_rows(study):
        if len(row) != len(CSV_HEADERS):
            raise RuntimeError("CSV row width does not match the header")
        writer.writerow(row)
    return buffer.getvalue()


def _retention_at(study: Study, frequency_hz: float, line: str, k_mpc: float) -> RetentionRow:
    matches = [
        row
        for row in study.retention
        if math.isclose(row.frequency_hz, frequency_hz, abs_tol=1.0)
        and row.line == line
        and math.isclose(row.k_mpc, k_mpc, rel_tol=0.0, abs_tol=1.0e-15)
    ]
    if len(matches) != 1:
        raise RuntimeError(f"missing retention row {frequency_hz} {line} {k_mpc}")
    return matches[0]


def _gap_clause(label: str, reference: float, budget, result_class: str) -> str:
    if budget.status != "inside" or budget.sigma_m is None or budget.sigma_m <= 0.0:
        return f"{label} is not ratioed because the chromatic budget status is {budget.status}"
    ratio = reference / budget.sigma_m
    return (
        f"{label} is {_num(reference)} m, a factor {format_sci(ratio)} above the chromatic allowance "
        f"({result_class} length over calculated sigma_u)."
    )


def _diagnostic_lines(study: Study) -> list[str]:
    one = next(row for row in study.diagnostics if row.sky == SKY_ONE_NAME)
    four = next(row for row in study.diagnostics if row.sky == SKY_FOUR)
    many = next(row for row in study.diagnostics if row.sky == SKY_MANY_NAME)
    lines = [
        "## Residual diagnostics",
        "",
        "The budget sky remains the four point sources in `sim.beamformer_cal`. "
        "Two controls use the same gains, the same position draws, and the same per-channel redundant solve. "
        f"The single-source control is one off-zenith point at direction cosines l = 0.3 and m = 0.2, flux 1. "
        f"The lattice control has {many.n_sources} equal-flux sources. "
        "l and m each run over -0.6, -0.4, -0.2, 0, 0.2, 0.4, and 0.6, and a source is kept when "
        "l^2 + m^2 <= 0.36. Every flux is 1. The list is fixed. It does not use a random draw. "
        "The gain draw and the position draw sit outside the channel loop. "
        "The true gain vector applied on the first channel is the vector applied on the last channel.",
        "",
        "A fixed baseline error adds the phase 2 pi nu b·delta / c. "
        "On one tone that phase is linear in frequency. "
        "After the tilt and the mean phase are projected out, the residual stays at delays inside the horizon. "
        "Its high-delay power is the Blackman-Harris sidelobe floor. "
        "Several tones make log|V| and arg(V) inside a nominal redundant group differ from baseline to baseline. "
        "Those differences already carry combination delays of the source tones. "
        "The per-channel log-gain solution inherits that spectrum. "
        "A continuous phase reference, unwrapped along frequency and aligned once from channel 0, "
        "leaves the projected residual unchanged at the roundoff recorded below. "
        "The normal matrix is factored once. Its pivot path does not change with channel. "
        "The fast part of the four-source residual is therefore the multi-source calibration residual.",
        "",
        "Barry et al. 2016 (arXiv:1603.00607) show that per-frequency calibration with an incomplete sky model "
        "contaminates power-spectrum modes that would otherwise stay clear of the foregrounds. "
        "Ewall-Wice et al. 2017 (arXiv:1610.02689) show that visibility errors which follow the wedge "
        "put frequency structure into per-frequency gain solutions. "
        "Both papers analyze sky-based calibration. "
        "This calculation is redundant calibration with non-redundant true positions. "
        "The shared result is that a per-frequency gain solution carries spectral structure from the visibilities, "
        "and the product of that structure with the foreground leaks outside the horizon wedge.",
        "",
        f"The delay cuts use the core diagonal b_max = {_num(four.tau_horizon_s * C_M_S)} m. "
        f"tau_horizon = b_max / c = {format_sci(four.tau_horizon_s)} s (calculated). "
        "tau_sep = b_max |Δs|_max / c, with |Δs|_max the largest source separation in the plane of direction cosines. "
        "tau_sum = tau_horizon + tau_sep. "
        f"High-bin power is the Blackman-Harris delay power in bins |k| >= {HIGH_DELAY_BIN} "
        "of the mean-subtracted degeneracy-projected complex gain, summed over antennas and the 16 realizations. "
        f"The rows are at {_mhz(four.frequency_hz)} MHz and sigma_u = {_num(four.sigma_m)} m. "
        f"The sigma^2 index is the horizon-shell ratio at 1e-6 m divided by the ratio at 1e-8 m, then divided by {format_sci(SCALE_FACTOR)}. "
        "An index of 1 is exact sigma_u^2 scaling (calculated). "
        f"N = 11, 21, and 41 are horizon-shell ratios at the same frequency and sigma_u with {CONV_N_REAL} realizations. "
        "The budget transform stays at 21 channels.",
        "",
    ]
    body = []
    for row in study.diagnostics:
        body.append((
            row.sky,
            str(row.n_sources),
            _num(row.max_separation),
            format_sci(row.true_gain_span),
            format_sci(row.unwrap_max_abs),
            format_sci(row.highbin_fraction),
            format_sci(row.beyond_sep_fraction),
            format_sci(row.beyond_horizon_fraction),
            format_sci(row.beyond_sum_fraction),
            _num(row.sigma_square_index),
            format_sci(row.ratio_n11),
            format_sci(row.ratio_n21),
            format_sci(row.ratio_n41),
        ))
    lines.append(_table(
        (
            "Sky",
            "Sources",
            "max separation",
            "Gain span",
            "Unwrap delta",
            "High-bin fraction",
            "Beyond sep",
            "Beyond horizon",
            "Beyond sum",
            "sigma^2 index",
            "N=11",
            "N=21",
            "N=41",
        ),
        body,
    ))
    lines.append("")
    lines.append(
        f"For the single source, max |Δs| = 0, so τ_sep = 0 and τ_sum = τ_horizon. "
        f"The fraction beyond τ_sep is the chromatic fraction. "
        f"The fraction beyond τ_horizon is {format_sci(one.beyond_horizon_fraction)} (calculated), "
        f"next to the high-bin fraction {format_sci(one.highbin_fraction)}. "
        f"The phase second difference is {format_sci(one.phase_second_diff)} rad (calculated). "
        f"The four-source phase second difference is {format_sci(four.phase_second_diff)} rad (calculated), "
        f"and {format_sci(four.beyond_sum_fraction)} of its gain-delay power sits beyond τ_sum "
        f"(τ_sep = {format_sci(four.tau_sep_s)} s, τ_sum = {format_sci(four.tau_horizon_s + four.tau_sep_s)} s). "
        f"The lattice phase second difference is {format_sci(many.phase_second_diff)} rad. "
        f"Its horizon-shell ratio at this point is {format_sci(many.ratio_horizon_shell)} (calculated), "
        f"against {format_sci(four.ratio_horizon_shell)} for four sources and {format_sci(one.ratio_horizon_shell)} for one source. "
        "The lattice includes spectral nulls of a discrete equal-flux grid. "
        "A smooth Galactic spectrum is a different sky. The lattice does not set the allowance."
    )
    lines.append("")
    lines.append(
        "Control allowances use the same log-log targets as the budget. "
        "The budget column is the four-source allowance already tabulated above."
    )
    lines.append("")
    allow_body = []
    pairs = (
        ("horizon SNR=1", BUDGET_H1),
        ("horizon SNR=5", BUDGET_H5),
        ("buffer SNR=1", BUDGET_B1),
        ("buffer SNR=5", BUDGET_B5),
    )
    for frequency in clock_frequencies_hz():
        for label in ("one", "four", "many"):
            for title, base in pairs:
                budget_name = base if label == "four" else f"{label}_{base}"
                if label == "four":
                    budget = _budget_lookup(study, frequency, budget_name)
                else:
                    budget = next(
                        item
                        for item in study.control_budgets
                        if item.frequency_hz == frequency and item.budget == budget_name
                    )
                allow_body.append((_mhz(frequency), label, title, budget.status, _budget_phrase(budget)))
    lines.append(_table(
        ("Frequency (MHz)", "Sky", "Budget", "Status", "Allowable sigma_u"),
        allow_body,
    ))
    lines.append("")
    lines.append(
        "At 50 MHz the four-source horizon SNR = 1 allowance is the revised tolerance used for the comparison below. "
        "It sits below the 1.636429 m sensitivity tolerance, the 0.576400 m re-placement criterion, "
        "the DEC-009 0.05-0.20 m band, the DEX 0.30 m location figure, and the HERA 0.004 m low level. "
        "The gap ratio is each reference length divided by that allowance. "
        "Required survey accuracy is sigma_survey <= the allowable sigma_u. "
        "The allowance is calculated. It is not adopted into DEC-009."
    )
    lines.append("")
    return lines


def render_markdown(study: Study) -> str:
    z51 = observed_frequency_hz(Z_EVAL)
    geo51 = _geo_at(study.geometry, z51)
    lines: list[str] = []
    lines.append("# P32 foreground wedge and chromatic calibration leakage (v1)")
    lines.append("")
    lines.append(
        "Calculated quantities use `sim.foreground_wedge`. "
        "Primary inputs are `sim/pathfinder_ref.py`, `sim/intercluster_scaling.py`, "
        "`sim/beamformer_cal.py`, `sim/dipole_regolith.py`, and `sim/placement_tolerance.py`. "
        "No quantity in this file is a measurement of a placed antenna. "
        "This study changes no decision. It closes no issue. "
        "DEC-001 through DEC-010 stay as adopted. "
        "Issue #11 and issue #13 remain open."
    )
    lines.append("")
    lines.append("## Definitions")
    lines.append("")
    lines.append(
        "The wedge follows the delay mapping of Datta, Bowman and Carilli 2010 (arXiv:1005.4071), "
        "Morales et al. 2012 (arXiv:1202.3830), Parsons et al. 2012 (arXiv:1204.4749), "
        "Thyagarajan et al. 2013 (ApJ, 776, 6), Pober et al. 2014 (arXiv:1310.7031), "
        "and Thyagarajan et al. 2015 (ApJ, 804, 14). "
        "k_perp = 2 pi u / Dc and k_parallel = 2 pi nu21 H0 E(z) eta / (c (1+z)^2), "
        "with the horizon delay eta = b sin(theta) / c. "
        "The ratio is k_parallel / k_perp = Dc H0 E(z) sin(theta) / (c (1+z)). "
        "H0/c = 1/D_H and D_H = hubble_distance_mpc(), so H0 is 1 over the Hubble distance in Mpc. "
        "The shorthand Dc E(z) / (c (1+z)) omits this H0. "
        f"Repo k is Mpc^-1. h = H0/100 = {_num(study.hubble_h)} (calculated). "
        f"Pober et al. 2014 Table 2 place a buffer of {_num(POBER_BUFFER_H)} h Mpc^-1 beyond the horizon "
        f"(published). The converted buffer is {_num(study.buffer_mpc)} Mpc^-1 (calculated)."
    )
    lines.append("")
    lines.append(
        "Pober et al. 2014 Table 2 label three models (published definitions). "
        "Optimistic: the wedge extends to the FWHM of the primary beam, k_par,pb = sin(FWHM/2) k_par,hor. "
        "Moderate: the wedge extends 0.1 h Mpc^-1 beyond the horizon. "
        "Pessimistic: the same 0.1 h Mpc^-1 buffer, and only instantaneously redundant baselines are combined coherently. "
        f"`sim.beamformer_cal` uses an isotropic element and defines no element FWHM. "
        "The optimistic slope uses the free-space sinusoidal-current pattern in `sim.dipole_regolith` "
        f"for the DEC-008 E1 length, with beta = pi L / lambda_free (planning estimate). "
        f"At z = 51 that FWHM is {_num(geo51.fwhm_deg)} deg (planning estimate). "
        "A surface-laid dipole has a horizontal axis. A horizon-pointing dipole sees the horizon, "
        "and the isotropic beamformer element sees the horizon as well. "
        "The horizon line remains the geometric bound."
    )
    lines.append("")
    lines.append(
        "On a shell of radius k0, mu = k_parallel / |k| is uniform on [-1, 1]. "
        "A mode lies inside the wedge when |k_parallel| < slope k_perp + buffer. "
        "With a zero buffer the retained fraction is 1 - slope / sqrt(1 + slope^2), counting both hemispheres. "
        "The sampled fraction is the share of modes whose k_perp lies in the layout interval and that sit outside the wedge. "
        "Thermal noise on the spherically averaged power spectrum is taken to scale as 1/sqrt(number of independent modes) "
        "(planning estimate). Foreground avoidance removes modes the no-wedge calculation counted, so "
        "D2n,wedge = D2n / sqrt(f_sampled) and the no-wedge D2n is the reference. "
        "f_sampled at z = 51 and k = 0.1 Mpc^-1 is the factor applied to the coherent visibility stack and to the compact core. "
        "The full-shell fraction is reported and is not that factor. "
        "The incoherent spectral average is left at its no-wedge count. "
        "Band-edge retention is geometry and is not a second noise law."
    )
    lines.append("")
    lines.append(
        f"The P32 core has {study.n_core_baselines} baselines in {study.n_groups} groups, "
        f"of which {study.n_multi_baselines} baselines sit in multi-member groups "
        f"(fraction {_num(study.redundant_fraction)}, calculated). "
        "The pessimistic line uses the moderate buffer. "
        "The published redundant-only condition is not given a separate noise factor. "
        f"An unknown offset above the {format_sci(BASELINE_TOL_M)} m group-key tolerance splits every multi-member group "
        "in the placement-tolerance study, so instantaneous redundancy is absent at those deployment scales."
    )
    lines.append("")
    lines.append(
        "k_perp = 2 pi b / (lambda Dc), the inverse of perpendicular_baseline_m. "
        f"The core minimum baseline is {format_fixed(SPACING_M, 1)} m. "
        f"The core maximum is the 6 by 4 diagonal, {_num(geo51.b_core_max_m)} m at every frequency (calculated). "
        f"The halo ring reaches {_num(geo51.b_full_max_m)} m (calculated). "
        "Core-halo and halo-halo spacings leave a gap between the core diagonal and the ring. "
        "The P32+halo sampled fraction integrates the filled interval from 17 m to that maximum "
        "(planning estimate of the sampled range). Noise thresholds exclude the halo, as in the pathfinder and intercluster formulas. "
        "The compact core tiles 24 N_c noise-core elements on a 17 m grid. "
        "The grid is the most square factor pair with nx >= ny. N_c = 1 is the 6 by 4 core. Empty sites are not added."
    )
    lines.append("")
    one = study.compact[0]
    many = study.compact[1]
    lines.append(
        f"At N_c = 1 the tile is {one.nx} by {one.ny}, b_max = {_num(one.b_max_m)} m, "
        f"k_perp max = {format_sci(one.k_max)} Mpc^-1 (calculated). "
        f"At the no-wedge placeholder SNR = 1 count for 10,000 h, N_c = {many.n_clusters}, "
        f"the tile is {many.nx} by {many.ny}, b_max = {_num(many.b_max_m)} m, "
        f"k_perp max = {format_sci(many.k_max)} Mpc^-1 (calculated). "
        f"The baseline for k = 0.1 Mpc^-1 at z = 51 is {_num(geo51.b_k01_m)} m (calculated)."
    )
    lines.append("")
    lines.append(
        "Chromatic leakage uses the same 16 realizations, position tags, and gain tags as `sim.placement_tolerance`. "
        "Positions are drawn once per realization, sigma_u, and nominal frequency, and held across the band. "
        "Residual complex gains are the degeneracy-projected gains. "
        "m_ij = r_i conj(r_j) multiplies the visibility, the placement convention. "
        "A spectrally flat complex factor is removed by subtracting the mean of m_ij over the channel grid. "
        "The smooth sky is the beamformer point-source sum, scaled so the mean square visibility equals T_sky^2 in mK^2. "
        "T_sky is system_temperature_k, the pathfinder model from Polidan et al. 2024 (arXiv:2404.03840). "
        "T_sig = sqrt(D2s), from Mondal and Barkana 2023 (arXiv:2305.08593). "
        "Moving smooth-spectrum foregrounds through a chromatic calibration residual is the leakage discussed by "
        "Barry et al. 2016 (arXiv:1603.00607) and Ewall-Wice et al. 2017 (arXiv:1610.02689). "
        f"The delay transform is a {N_CHAN}-channel DFT. "
        "The taper is a 4-term Blackman-Harris window with coefficients "
        "0.35875, 0.48829, 0.14128, and 0.01168, normalized to unit mean square. "
        "Parsons et al. 2012 (arXiv:1204.4749) define the windowed delay spectrum. "
        "Those four coefficients are the taper used here. "
        "The power-spectrum band is B_PS_HZ centred on each clock frequency and clipped to 5-50 MHz. "
        "At 5 MHz the window is 5-10 MHz. At 50 MHz it is 45-50 MHz. "
        "k_parallel uses the nominal frequency. k_perp uses the perturbed baseline at the nominal wavelength. "
        f"The horizon shell sums delay bins with |k_parallel| above the horizon, ||k| - 0.1| <= {_num(SHELL_HALF)} Mpc^-1, "
        "and the baseline's |k| = 0.1 mode outside the horizon. "
        "The buffer shell uses the horizon bound plus the converted 0.1 h Mpc^-1 buffer. "
        "The ratio is that power, averaged over core baselines and realizations, divided by D2s. "
        "The half-width is a planning estimate set beside the delay-bin spacing. "
        "Integrated super-horizon power is reported and is not the budget metric. "
        "The normal-matrix map is linear in the right-hand side, so each gain solve is a product with the particular solution from solve_normal."
    )
    lines.append("")
    lines.append("## Geometry")
    lines.append("")
    geo_body = []
    for geo in study.geometry:
        geo_body.append((
            _mhz(geo.frequency_hz),
            _num(geo.redshift),
            _num(geo.dc_mpc),
            _num(geo.fwhm_deg),
            _num(geo.sin_half),
            _num(geo.slope_horizon),
            _num(geo.slope_primary),
            _num(geo.b_k01_m),
            _num(geo.b_core_max_m),
            _num(geo.b_full_max_m),
            format_sci(geo.k_core_max),
            format_sci(geo.k_full_max),
        ))
    lines.append(_table(
        (
            "Frequency (MHz)",
            "z",
            "Dc (Mpc)",
            "FWHM (deg)",
            "sin(FWHM/2)",
            "Horizon slope",
            "Primary slope",
            "b(k=0.1) (m)",
            "b core max (m)",
            "b full max (m)",
            "k core max",
            "k full max",
        ),
        geo_body,
    ))
    lines.append("")
    lines.append("## k-mode retention")
    lines.append("")
    lines.append(
        "f_full is the full-shell retained fraction. f_core uses the P32 core baseline interval. "
        "f_halo uses the filled interval from 17 m to the halo-ring maximum. "
        "Noise scaling uses f_core for one cluster and the compact-core sampled fraction for the tiled core."
    )
    lines.append("")
    ret_body = []
    for row in study.retention:
        if not math.isclose(row.k_mpc, K_PER_MPC, rel_tol=0.0, abs_tol=1.0e-15):
            continue
        ret_body.append((
            _mhz(row.frequency_hz),
            row.line,
            format_sci(row.f_full),
            format_sci(row.f_core),
            format_sci(row.f_halo),
        ))
    lines.append(_table(
        ("Frequency (MHz)", "Line", "f_full", "f_core", "f_halo"),
        ret_body,
    ))
    lines.append("")
    lines.append(
        "The CSV carries the same fractions at 0.05, 0.1, 0.2, 0.5, and 1.0 Mpc^-1. "
        "Where the buffer exceeds k0 the retained fraction is 0 and a threshold would read no window. "
        "At k = 0.1 Mpc^-1 the buffer is inside the shell."
    )
    lines.append("")
    ret51 = []
    for line in WEDGE_LINES:
        row = _retention_at(study, z51, line, K_PER_MPC)
        ret51.append(f"{line} f_full {_num(row.f_full)}, f_core {_num(row.f_core)}")
    lines.append(
        "At z = 51 and k = 0.1 Mpc^-1 (calculated): " + "; ".join(ret51) + "."
    )
    lines.append("")
    lines.append("## Revised cluster thresholds")
    lines.append("")
    lines.append(
        "The no-wedge rows reproduce `sim.intercluster_scaling` at the same element baselines, "
        "integrations, and SNR limits. "
        "Visibility-stack and compact-core rows divide D2n by sqrt(f_sampled). "
        "Landings reuse the intercluster cargo function and the DEC-005 battery cases. "
        "A missing window is written as no window."
    )
    lines.append("")
    threshold_body = []
    for row in study.thresholds:
        threshold_body.append((
            row.element_baseline,
            format_fixed(row.t_int_h, 0),
            row.snr_name,
            row.architecture,
            row.line,
            _f_text(row),
            _count_text(row.n_clusters),
            _landing_text(row.landings_low, row.landings_high),
            _opt(row.d2n_over_d2s),
        ))
    lines.append(_table(
        (
            "Baseline",
            "Hours",
            "SNR",
            "Architecture",
            "Line",
            "f_sampled",
            "Clusters",
            "Landings",
            "D2n/D2s",
        ),
        threshold_body,
    ))
    lines.append("")
    lines.append("## Chromatic leakage")
    lines.append("")
    lines.append(
        "The budget metric is leaked foreground power in the |k| = 0.1 Mpc^-1 shell divided by D2s. "
        "SNR = 1 means that ratio is at most 1. SNR = 5 means the ratio is at most 0.2, "
        "the same numerical targets as the intercluster noise thresholds (planning estimate of the comparison). "
        "Allowable sigma_u is the log-log interpolation used by `sim.placement_tolerance`. "
        "The no-avoidance proxy L at the same sigma_u is the placement leakage, reported for comparison. "
        "This chromatic tolerance replaces that proxy as the realistic leakage tolerance. "
        "Both are calculated. Neither is adopted into DEC-009."
    )
    lines.append("")
    chrom_body = []
    for row in study.chromatic:
        chrom_body.append((
            _mhz(row.frequency_hz),
            _num(row.sigma_m),
            format_sci(row.ratio_horizon_shell),
            format_sci(row.ratio_buffer_shell),
            format_sci(row.ratio_horizon_integrated),
            format_sci(row.leakage_proxy),
            _num(row.frac_horizon),
        ))
    lines.append(_table(
        (
            "Frequency (MHz)",
            "sigma_u (m)",
            "Horizon shell",
            "Buffer shell",
            "Horizon integral",
            "Proxy L",
            "Integral fraction",
        ),
        chrom_body,
    ))
    lines.append("")
    budget_body = []
    for frequency in clock_frequencies_hz():
        for name in (BUDGET_H1, BUDGET_H5, BUDGET_B1, BUDGET_B5):
            budget = _budget_lookup(study, frequency, name)
            budget_body.append((
                _mhz(frequency),
                name,
                _num(budget.target),
                budget.status,
                _budget_phrase(budget),
            ))
    lines.append(_table(
        ("Frequency (MHz)", "Budget", "Target", "Status", "Allowable sigma_u"),
        budget_body,
    ))
    lines.append("")
    lines.extend(_diagnostic_lines(study))
    lines.append("## Comparison")
    lines.append("")
    lines.append(
        "Achieved survey accuracies for rover localization or visibility-based position solving: "
        "not found in the sources reviewed. "
        "The required survey accuracy is sigma_survey <= the allowable sigma_u of the chromatic budget."
    )
    lines.append("")
    for frequency in clock_frequencies_hz():
        mhz = _mhz(frequency)
        horizon = _budget_lookup(study, frequency, BUDGET_H1)
        buffered = _budget_lookup(study, frequency, BUDGET_B1)
        sens = float(study.sensitivity_sigma[mhz])
        proxy = study.proxy_sigma[mhz]
        proxy_clause = f"The no-avoidance proxy L = 1 allowance in `sim.placement_tolerance` is {proxy} m (calculated)."
        if horizon.status == "inside" and horizon.sigma_m is not None and horizon.sigma_m > 0.0:
            proxy_clause += (
                f" The proxy allowance divided by the chromatic allowance is {_num(float(proxy) / horizon.sigma_m)} (calculated)."
            )
        pieces = [
            f"At {mhz} MHz the horizon SNR = 1 allowance is {_budget_phrase(horizon)} (calculated).",
            proxy_clause,
            _gap_clause("The sensitivity tolerance", sens, horizon, "calculated"),
            _gap_clause("The re-placement criterion", study.re_place_m, horizon, "calculated"),
            _gap_clause("The DEC-009 low edge", 0.05, horizon, "planning estimate"),
            _gap_clause("The DEC-009 high edge", 0.20, horizon, "planning estimate"),
            _gap_clause("The HERA low level", 0.004, horizon, "published"),
            _gap_clause("The HERA high case", 0.1, horizon, "published"),
            _gap_clause("The DEX location figure", study.dex_horizontal_m, horizon, "published"),
            f"The horizon-plus-buffer SNR = 1 allowance is {_budget_phrase(buffered)} (calculated).",
        ]
        lines.append(" ".join(pieces))
        lines.append("")
    lines.append(
        "Orosz et al. 2019 Table 1 give HERA position levels of 0.004 m, 0.02 m, and 0.1 m (published, arXiv:1809.09728). "
        "Brinkerink et al. 2025 give DEX location <= 0.30 m and planarity <= 0.19 m (published, arXiv:2504.03418). "
        "The DEC-009 planning tolerance is 0.05-0.20 m. "
        "Where the chromatic allowance sits below these levels, the ratio above is the gap."
    )
    lines.append("")
    lines.append("## Placement classes")
    lines.append("")
    lines.append(
        "Classes match `sim.placement_tolerance`. "
        "The unknown-offset threshold now states the chromatic leakage tolerance and the survey accuracy it requires. "
        "The class remains survey-and-model."
    )
    lines.append("")
    lines.append(_table(
        ("Mode", "Class", "Threshold"),
        tuple((row.mode, row.classification, row.threshold) for row in study.summary),
    ))
    lines.append("")
    lines.append("## Checks")
    lines.append("")
    failed = [item for item in study.checks if not item.passed]
    if failed:
        lines.append(f"{len(failed)} checks failed.")
    else:
        lines.append(f"All {len(study.checks)} checks passed.")
    lines.append("")
    lines.append(_table(
        ("Check", "Status", "Detail"),
        tuple((item.name, "pass" if item.passed else "fail", item.detail) for item in study.checks),
    ))
    lines.append("")
    lines.append("Regenerate the tables with `python3 -m sim.foreground_wedge`.")
    lines.append("")
    return "\n".join(lines)


def render_document(study: Study | None = None) -> str:
    result = study if study is not None else evaluate_study()
    embedded = "\n".join(render_markdown(result).rstrip().splitlines()[2:])
    lines = [
        "# Foreground wedge and horizon limit for the P32 array (v1)",
        "",
        "This note calculates the foreground wedge for one P32 cluster, the fraction of modes that remain outside it, "
        "the coherent-stack and compact-core cluster counts after that cut, and a chromatic calibration leakage tolerance. "
        "The leakage tolerance replaces the no-avoidance proxy in the placement-tolerance study. "
        "It informs DEC-009 (issue #11) and DEC-010 (issue #13). "
        "It changes no decision. It closes no issue. "
        "DEC-001 through DEC-010 stay as adopted. "
        "Issue #11 and issue #13 remain open "
        "([PixnBits/lunar-21cm-array#11](https://github.com/PixnBits/lunar-21cm-array/issues/11), "
        "[PixnBits/lunar-21cm-array#13](https://github.com/PixnBits/lunar-21cm-array/issues/13)).",
        "",
        "Regenerate the result tables with `python3 -m sim.foreground_wedge`. "
        "That command writes `results/foreground_wedge_v1.csv` and `results/foreground_wedge_v1.md`. "
        "This narrative is `render_document()` in `sim/foreground_wedge.py` and embeds that result text. "
        "The command does not write this file.",
        "",
        "## Method",
        "",
        "Wedge slopes use the published delay mapping. "
        "H0 is kept as 1/D_H, with D_H the Hubble distance in Mpc, because the slope is dimensionless and repo k is Mpc^-1. "
        "The Pober et al. 2014 Table 2 buffer of 0.1 h Mpc^-1 is converted by h = H0/100. "
        "The optimistic beam limit uses a free-space dipole FWHM because the beamformer element is isotropic and the repository defines no element primary-beam FWHM. "
        "That FWHM is a planning estimate. "
        "A horizon-pointing dipole sees the horizon.",
        "",
        "Mode retention on |k| = k0 assumes mu uniform on [-1, 1]. "
        "The noise factor is the sampled fraction, not the full-shell fraction. "
        "D2n,wedge = D2n / sqrt(f_sampled) for the coherent visibility stack and the compact core. "
        "The no-wedge column calls the intercluster threshold and landing functions with no extra factor. "
        "The pessimistic redundant-only condition is stated and is not given an extra numeric penalty.",
        "",
        "Chromatic leakage reuses the placement redundant-calibration residuals. "
        "The delay power is the Blackman-Harris DFT of the smooth sky times the frequency-dependent part of m_ij. "
        "The budget is the power that lands in a |k| = 0.1 Mpc^-1 shell outside the horizon, or outside the horizon plus the published buffer, divided by D2s. "
        "Allowable sigma_u is interpolated on that ratio.",
        "",
        "## Results",
        "",
        embedded,
        "",
        "## Limitations",
        "",
        "The element pattern in the calibration solve is isotropic. "
        "The primary-beam wedge uses a free-space FWHM of the E1 dipole and is a planning estimate. "
        "A horizon-pointing dipole sees the horizon, so the horizon line is the geometric bound used for the leakage budget.",
        "",
        "The P32+halo sampled fraction fills the gap between the core and the ring. "
        "That filled interval is a planning estimate and does not enter D2n. "
        "Halo baselines stay out of the noise formula.",
        "",
        "The compact core is a square-ish tiling of 24 N_c elements at 17 m. "
        "Real separated clusters would add long baselines at other k. That layout is not modeled.",
        "",
        "The noise scaling 1/sqrt(f) is a planning estimate of this study. "
        "It treats the discarded modes as an independent subset of the modes the no-wedge formula counted. "
        "f is evaluated only at z = 51 and k = 0.1 Mpc^-1.",
        "",
        "The pessimistic model of Pober et al. 2014 also restricts coherent combination to instantaneously redundant baselines. "
        "This study does not multiply the noise by a redundant-only factor. "
        f"The core redundancy census is {result.n_multi_baselines} of {result.n_core_baselines} baselines.",
        "",
        "The delay spectrum identifies binned mK^2 with power at that delay. "
        f"The shell half-width is {_num(SHELL_HALF)} Mpc^-1 (planning estimate). "
        "The 10 MHz band, and the clipped 5 MHz bands at the edges, set the delay resolution. "
        "A constant gain is removed before the transform so a flat residual does not count as leakage. "
        "The budget sky is the four point sources of the beamformer study, scaled to T_sky. "
        "A single source at l = 0.3, m = 0.2 and a deterministic direction-cosine lattice are controls. "
        "The lattice keeps l and m on a 0.2 grid from -0.6 to 0.6 with l^2 + m^2 <= 0.36 and unit flux. "
        "Per-channel redundant calibration on several tones leaves a residual whose delay spectrum follows log|V| and arg(V). "
        "A continuous cross-channel phase reference does not remove it. "
        "The four-source solve is unchanged. "
        "Sixteen realizations are the DEC-009 count (planning estimate). The sweep is noiseless.",
        "",
        "Rover localization accuracy and visibility-based position accuracy: not found in the sources reviewed. "
        "The chromatic allowance is a calculated planning estimate. It does not edit DEC-009.",
        "",
        "## References",
        "",
        "- Datta, Bowman, and Carilli 2010, arXiv:1005.4071. https://arxiv.org/abs/1005.4071",
        "- Morales, Hazelton, Sullivan, and Beardsley 2012, arXiv:1202.3830. https://arxiv.org/abs/1202.3830",
        "- Parsons, Pober, Aguirre, Carilli, Jacobs, and Moore 2012, arXiv:1204.4749. https://arxiv.org/abs/1204.4749",
        "- Thyagarajan et al. 2013, ApJ, 776, 6.",
        "- Thyagarajan et al. 2015, ApJ, 804, 14. https://doi.org/10.1088/0004-637X/804/1/14",
        "- Pober et al. 2014, arXiv:1310.7031. https://arxiv.org/abs/1310.7031",
        "- Barry, Hazelton, Sullivan, Morales, and Pober 2016, arXiv:1603.00607. https://arxiv.org/abs/1603.00607",
        "- Ewall-Wice et al. 2017, arXiv:1610.02689. https://arxiv.org/abs/1610.02689",
        "- Liu, Tegmark, Morrison, Lutomirski, and Zaldarriaga 2010, arXiv:1001.5268. https://arxiv.org/abs/1001.5268",
        "- Dillon et al. 2020, arXiv:2003.08399. https://arxiv.org/abs/2003.08399",
        "- Orosz, Dillon, Ewall-Wice, Parsons, and Thyagarajan 2019, arXiv:1809.09728. https://arxiv.org/abs/1809.09728",
        "- Polidan et al. 2024, FarView, arXiv:2404.03840. https://arxiv.org/abs/2404.03840",
        "- Brinkerink et al. 2025, DEX, arXiv:2504.03418. https://arxiv.org/abs/2504.03418",
        "- Mondal and Barkana 2023, arXiv:2305.08593. https://arxiv.org/abs/2305.08593",
        "- Koopmans et al. 2015 is the noise formula already implemented in `sim.pathfinder_ref`.",
        "- Repo method notes: `docs/pathfinder-reference-v1.md`, `docs/beamformer-cal-v1.md`, `docs/intercluster-scaling-v1.md`, `docs/placement-tolerance-v1.md`.",
        "",
    ]
    return "\n".join(lines)


def prepare_output_dir(output_dir: str | Path) -> Path:
    if output_dir is None or str(output_dir).strip() == "":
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
    result = study if study is not None else evaluate_study()
    csv_path = directory / CSV_NAME
    md_path = directory / MD_NAME
    csv_path.write_text(render_csv(result), encoding="utf-8", newline="\n")
    md_path.write_text(render_markdown(result), encoding="utf-8", newline="\n")
    return csv_path, md_path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python3 -m sim.foreground_wedge",
        description=(
            "Write the P32 foreground-wedge tables. "
            "Adopted decisions are unchanged."
        ),
    )
    parser.add_argument(
        "--output-dir",
        default="results",
        help=(
            "Directory for foreground_wedge_v1.csv and "
            "foreground_wedge_v1.md. Default: results."
        ),
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        prepare_output_dir(args.output_dir)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    try:
        study = evaluate_study()
        csv_path, md_path = write_results(args.output_dir, study)
    except (ValueError, RuntimeError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    sys.stdout.write(f"{csv_path}\n{md_path}\n")
    if not study.sane:
        print("error: sanity checks failed", file=sys.stderr)
        for item in study.checks:
            if not item.passed:
                print(f"fail {item.name}: {item.detail}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
