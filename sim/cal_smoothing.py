"""Spectral smoothing of redundant-calibration gains for the P32 array.

The study does not change an adopted decision and it does not close an issue.
It reuses the foreground-wedge realizations, skies, and shell metric. Each
realization is solved once. Smoothing variants are applied to the cached
residual gains.

Best realistic, fixed before the sweep: among delay-filter and polynomial
settings whose planning-estimate absolute signal-amplitude bias is at most
1 percent and whose planning-estimate fraction of flat-signal power beyond
the horizon is at most 0.20, the setting with the largest four-source
horizon-shell allowance (leaked power over D2s <= 1). That allowance is the
minimum over the six-point shell and window grid. The cost limits were fixed
before the sweep. The grid is a robustness rule applied to the same
candidates. It is not the original pre-registration. The same rule is
applied separately to the horizon SNR=5 and buffer shells and reported
beside it. Cost at an allowance is the greater endpoint of the bracketing
sigma pair on the limiting grid point. The unconstrained best ignores the
cost limit.

The sky-model solve fits antenna gains only. Its achievability rows assume
the planning-estimate source-flux pattern at epsilon = 0 and at epsilon = 1e-2.
They are not folded into the pre-registered smoother ranking.
"""

from __future__ import annotations

import argparse
import csv
import io
import math
import multiprocessing
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from sim.beamformer_cal import (
    N_REALIZATIONS,
    SKY_SOURCES,
    _align_phases,
    _draw_gains,
    _perturb,
    _project,
    antenna_bases,
    build_core_system,
    clock_frequencies_hz,
    make_rng,
    solve_normal,
)
from sim.foreground_wedge import (
    BH_COEFFS,
    BUDGET_B1,
    BUDGET_B5,
    BUDGET_H1,
    BUDGET_H5,
    CSV_HEADERS,
    DOC_NAME as WEDGE_DOC_NAME,
    K_PER_MPC,
    N_CHAN,
    RESULT_CALCULATED,
    RESULT_PLANNING,
    RESULT_PUBLISHED,
    SHELL_HALF,
    SIGMA_GRID,
    SKY_FOUR,
    SKY_MANY,
    SKY_MANY_NAME,
    SKY_ONE,
    SKY_ONE_NAME,
    ChromaticRow,
    _apply_columns,
    _band_hz,
    _blackman_harris,
    _build_geometry,
    _channels,
    _chromatic_budgets,
    _dft_trig,
    _factor_normals,
    _geo_at,
    _mhz,
    _num,
    _read_placement_rows,
    _re_place_m,
    buffer_mpc_inv,
    prepare_output_dir,
)
from sim.pathfinder_ref import (
    C_M_S,
    D2S_MK2,
    NU21_MHZ,
    e_of_z,
    evaluate_reference,
    format_sci,
    hubble_distance_mpc,
    omega_matter,
    system_temperature_k,
    wavelength_m,
)
from sim.placement_tolerance import _dex_metres, _freq_tag, _leakage, _sigma_tag, _signal_mK

CSV_NAME = "cal_smoothing_v1.csv"
MD_NAME = "cal_smoothing_v1.md"
DOC_NAME = "cal-smoothing-v1.md"

# Planning-estimate limits fixed before the sweep. They are not fit to the output.
BIAS_LIMIT = 0.01
POWER_LIMIT = 0.20
SLOPE_LO = 1.5
SLOPE_HI = 2.5
SLOPE_FLOOR = 1.0e-6
SCALE_LO_M = 1.0e-8
SCALE_HI_M = 1.0e-6
DEC009_LOW_M = 0.05
DEC009_HIGH_M = 0.20
HERA_LOW_M = 0.004
HERA_MID_M = 0.02
HERA_HIGH_M = 0.1
DELAY_FACTORS = (1.0, 1.5, 2.0, 3.0, 4.0)
POLY_ORDERS = (1, 2, 3, 4, 5)
# Fixed signs, one per SKY_SOURCES entry. A common scale is not this pattern.
SOURCE_SIGNS = (1.0, -1.0, 1.0, -1.0)
SKY_EPSILONS = (0.0, 1.0e-8, 1.0e-7, 1.0e-6, 1.0e-5, 1.0e-4, 1.0e-3, 1.0e-2)
# Planning-estimate catalogue error used in the achievability comparison.
SKY_EPSILON_REF = 1.0e-2
SIGMA_EXTENDED = (
    3.0e-5,
    1.0e-4,
    3.0e-4,
    1.0e-3,
    3.0e-3,
    1.0e-2,
    3.0e-2,
    1.0e-1,
    3.0e-1,
    1.0,
)
SIGMA_FINE = (
    3.0e-9,
    1.0e-8,
    3.0e-8,
    1.0e-7,
    3.0e-7,
    1.0e-6,
    3.0e-6,
    1.0e-5,
    3.0e-5,
    1.0e-4,
    3.0e-4,
    1.0e-3,
    3.0e-3,
    1.0e-2,
    3.0e-2,
    1.0e-1,
    3.0e-1,
    1.0,
)
# Every smoother is evaluated on this core, including after its leakage has crossed.
SIGMA_CORE = (1.0e-8, 1.0e-6, 1.0e-4)
# Antenna-only sky model, four-source sky. Includes a zero-sigma floor.
# Positive points are a subset of the smoother grid so the worker already
# builds those visibilities. Allowances interpolate only these points.
SKY_SIGMAS = (0.0, 1.0e-8, 1.0e-6, 1.0e-4, 1.0e-2, 1.0)
# Nearest computed smoother-grid point to the DEC-009 low edge of 0.05 m.
COST_PLACE_M = 3.0e-2
METHOD_NONE = "unsmoothed"
N_SHARDS = 4
MAX_WORKERS = 24
# Control skies keep the original grid and the 1-2-5 extension. The half-decade
# points above 1e-5 m are reserved for the four-source budget sky.
SIGMA_CONTROL_SKIP = (3.0e-5, 3.0e-4, 3.0e-3, 3.0e-2, 3.0e-1)
FAMILY_DELAY = "delay"
FAMILY_POLY = "poly"
FAMILY_SKY = "sky"
# Robustness grid. Planning estimate of the shell definition.
# The first half-width is the foreground-wedge shell. Wider halves are nested.
# The mixed window is 0.85 * RMS-normalized Blackman-Harris + 0.15, and that
# sum is RMS-normalized again. Window 0 and half 0 are the nominal metric.
SHELL_HALF_MID = 0.065
SHELL_HALF_WIDE = 0.08
SHELL_HALVES = (SHELL_HALF, SHELL_HALF_MID, SHELL_HALF_WIDE)
WINDOW_BH = "blackman-harris"
WINDOW_MIXED = "mixed"
SENSITIVITY_WINDOWS = (WINDOW_BH, WINDOW_MIXED)
MIXED_BH_WEIGHT = 0.85
MIXED_RECT_WEIGHT = 0.15
# max/min of the 17 MHz and 27.315495 MHz degree-1 horizon SNR=1 headlines.
# Kept below the nominal ~34x discrepancy so that discrepancy fails the check.
# The number is set from the corrected grid.
HEADLINE_RATIO_BOUND = 8.0
if SENSITIVITY_WINDOWS[0] != WINDOW_BH or SHELL_HALVES[0] != SHELL_HALF:
    raise RuntimeError("nominal shell must be the first sensitivity-grid point")
if not HEADLINE_RATIO_BOUND < 34.0:
    raise RuntimeError("headline ratio bound must stay under the nominal 34x discrepancy")


def _mixed_rms(n_chan: int = N_CHAN) -> float:
    """RMS of 0.85 * Blackman-Harris + 0.15, using the same RMS rule as the Blackman-Harris window."""

    window = _blackman_harris(n_chan)
    raw = [MIXED_BH_WEIGHT * value + MIXED_RECT_WEIGHT for value in window]
    scale = math.sqrt(sum(value * value for value in raw) / float(n_chan))
    if scale <= 0.0:
        raise RuntimeError("mixed window scale is not positive")
    return scale


MIXED_RMS = _mixed_rms()

ROOT = Path(__file__).resolve().parents[1]
WEDGE_CSV = ROOT / "results" / "foreground_wedge_v1.csv"

_JOB: dict = {}


@dataclass(frozen=True)
class LeakRow:
    sky: str
    frequency_hz: float
    sigma_m: float
    method: str
    ratio_horizon_shell: float
    ratio_buffer_shell: float
    ratio_horizon_integrated: float | None
    ratio_chromatic: float | None
    epsilon_rms: float
    leakage_proxy: float | None
    rms_gain: float


@dataclass(frozen=True)
class CostRow:
    sky: str
    frequency_hz: float
    sigma_m: float
    method: str
    bias_abs: float
    power_fraction: float
    rms_gain: float
    kept_horizon: float
    kept_buffer: float
    noise_power: float


@dataclass(frozen=True)
class RetainedRow:
    frequency_hz: float
    sigma_m: float
    factor: float
    power: float


@dataclass(frozen=True)
class BudgetView:
    sky: str
    frequency_hz: float
    method: str
    budget: str
    target: float
    status: str
    sigma_m: float | None
    sigma_over_lambda: float | None
    lo_sigma_m: float | None
    hi_sigma_m: float | None
    monotonic: bool
    note: str


@dataclass(frozen=True)
class GridRatio:
    frequency_hz: float
    sigma_m: float
    method: str
    half_width: float
    window: str
    ratio_horizon: float
    ratio_buffer: float


@dataclass(frozen=True)
class GridBudget:
    view: BudgetView
    half_width: float
    window: str


@dataclass(frozen=True)
class Headline:
    view: BudgetView
    half_width: float
    window: str


@dataclass(frozen=True)
class DelayBinRow:
    frequency_hz: float
    factor: float
    tau_cut_s: float
    signed_bins: tuple[int, ...]
    n_kept: int
    noise_gain: float
    identity: bool


@dataclass(frozen=True)
class AchieveRow:
    frequency_hz: float
    kind: str
    method: str
    sigma_m: float | None
    status: str
    bias_abs: float | None
    power_fraction: float | None
    within_limit: bool


@dataclass(frozen=True)
class ClassRow:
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
    leaks: tuple[LeakRow, ...]
    costs: tuple[CostRow, ...]
    budgets: tuple[BudgetView, ...]
    delay_bins: tuple[DelayBinRow, ...]
    achieve: tuple[AchieveRow, ...]
    classes: tuple[ClassRow, ...]
    checks: tuple[Check, ...]
    exceptions: tuple[str, ...]
    slopes: tuple[tuple[str, float, float, str, float], ...]
    tau_horizon_s: float
    re_place_m: float
    dex_horizontal_m: float
    sensitivity_50_m: float
    true_gain_span: float
    roundtrip_error: float
    poly_error: float
    sky_eps0_delta: float
    sky_source_delta: float
    sky_amp_rank: int
    sky_phase_rank: int
    n_core: int
    retained: tuple[RetainedRow, ...]
    headlines: tuple[Headline, ...]
    grid_budgets: tuple[GridBudget, ...]

    @property
    def sane(self) -> bool:
        return all(item.passed for item in self.checks)


def _delay_method(factor: float) -> str:
    return f"delay:{_num(factor)}"


def _poly_method(order: int) -> str:
    return f"poly:{order}"


def _sky_method(epsilon: float) -> str:
    return f"sky:{_num(epsilon)}"


# Rectangular-cut horizon-shell decreases on the four-source core sigmas.
# Pinned so a new decrease fails the check. See the method note for the cause.
DELAY_LEAK_PIN: tuple[str, ...] = (
    "delay-horizon 27.315495 MHz sigma 1.000e-8 delay:1.500000 5.273e-5 then delay:2.000000 4.956e-5",
    "delay-horizon 27.315495 MHz sigma 1.000e-8 delay:2.000000 4.956e-5 then delay:3.000000 3.980e-5",
    "delay-buffer 27.315495 MHz sigma 1.000e-8 delay:2.000000 1.181e-5 then delay:3.000000 9.513e-6",
    "delay-horizon 27.315495 MHz sigma 1.000e-6 delay:2.000000 0.430924 then delay:3.000000 0.369450",
    "delay-buffer 27.315495 MHz sigma 1.000e-6 delay:2.000000 0.099778 then delay:3.000000 0.090215",
    "delay-horizon 27.315495 MHz sigma 1.000e-4 delay:1.500000 5438.804727 then delay:2.000000 5301.816137",
    "delay-horizon 27.315495 MHz sigma 1.000e-4 delay:2.000000 5301.816137 then delay:3.000000 4365.848285",
    "delay-buffer 27.315495 MHz sigma 1.000e-4 delay:2.000000 1293.918222 then delay:3.000000 1172.092663",
    "delay-horizon 50.000000 MHz sigma 1.000e-8 delay:2.000000 3.082e-4 then delay:3.000000 2.664e-4",
    "delay-horizon 50.000000 MHz sigma 1.000e-8 delay:3.000000 2.664e-4 then delay:4.000000 2.662e-4",
    "delay-buffer 50.000000 MHz sigma 1.000e-8 delay:2.000000 8.800e-5 then delay:3.000000 6.986e-5",
    "delay-buffer 50.000000 MHz sigma 1.000e-8 delay:3.000000 6.986e-5 then delay:4.000000 6.985e-5",
    "delay-horizon 50.000000 MHz sigma 1.000e-6 delay:2.000000 2.546743 then delay:3.000000 2.214252",
    "delay-horizon 50.000000 MHz sigma 1.000e-6 delay:3.000000 2.214252 then delay:4.000000 2.212692",
    "delay-buffer 50.000000 MHz sigma 1.000e-6 delay:2.000000 0.734803 then delay:3.000000 0.586882",
    "delay-horizon 50.000000 MHz sigma 1.000e-4 delay:2.000000 29658.216453 then delay:3.000000 25492.938034",
    "delay-horizon 50.000000 MHz sigma 1.000e-4 delay:3.000000 25492.938034 then delay:4.000000 25480.195924",
    "delay-buffer 50.000000 MHz sigma 1.000e-4 delay:2.000000 8813.437758 then delay:3.000000 6974.730960",
)

GAUGE_REMOVED = (
    "The comparison residual removes the redundant-calibration gauge: "
    "the common log-amplitude, the common phase, and the two planar phase gradients. "
    "The antenna-only phase normal matrix is degenerate only in the common phase. "
    "solve_normal sets that free variable to 0. "
    "The amplitude system is full rank. "
    "The extra amplitude and tip-tilt projections are applied after the solve "
    "so the residual sits in the same gauge as the redundant residual."
)


def _signed_index(bin_index: int, n_chan: int) -> int:
    if bin_index <= n_chan // 2:
        return bin_index
    return bin_index - n_chan


def _keep_bins(period_hz: float, tau_horizon_s: float, factor: float, n_chan: int) -> tuple[tuple[int, ...], tuple[int, ...]]:
    limit = factor * tau_horizon_s
    bins = []
    signed = []
    for bin_index in range(n_chan):
        sign = _signed_index(bin_index, n_chan)
        tau = abs(sign) / period_hz
        if tau <= limit:
            bins.append(bin_index)
            signed.append(sign)
    return tuple(bins), tuple(signed)


def _beyond_bins(period_hz: float, tau_horizon_s: float, n_chan: int) -> tuple[int, ...]:
    kept = []
    for bin_index in range(n_chan):
        sign = _signed_index(bin_index, n_chan)
        tau = abs(sign) / period_hz
        if tau > tau_horizon_s:
            kept.append(bin_index)
    return tuple(kept)


def _filter_matrix(keep: Sequence[int], cosines, sines, n_chan: int) -> list[list[float]]:
    scale = 1.0 / n_chan
    matrix = [[0.0] * n_chan for _ in range(n_chan)]
    for sample in range(n_chan):
        for out in range(n_chan):
            real = 0.0
            for bin_index in keep:
                xre = cosines[bin_index][sample]
                xim = sines[bin_index][sample]
                real += xre * cosines[bin_index][out] + xim * sines[bin_index][out]
            matrix[out][sample] = real * scale
    return matrix


def _apply_matrix(matrix: Sequence[Sequence[float]], values: Sequence[float]) -> list[float]:
    return [sum(row[sample] * values[sample] for sample in range(len(values))) for row in matrix]


def _poly_matrices(nus: Sequence[float]) -> dict[int, list[list[float]]]:
    mid = 0.5 * (nus[0] + nus[-1])
    half = 0.5 * (nus[-1] - nus[0])
    if half <= 0.0:
        raise RuntimeError("channel span is zero")
    x = [(nu - mid) / half for nu in nus]
    n_chan = len(x)
    max_order = max(POLY_ORDERS)
    basis = [[1.0] * n_chan]
    for power in range(1, max_order + 1):
        basis.append([basis[-1][index] * x[index] for index in range(n_chan)])
    matrices = {}
    for order in POLY_ORDERS:
        size = order + 1
        normal = [[0.0] * size for _ in range(size)]
        for row in range(size):
            for col in range(row, size):
                dot = sum(basis[row][index] * basis[col][index] for index in range(n_chan))
                normal[row][col] = dot
                normal[col][row] = dot
        columns = []
        for col in range(size):
            rhs = [0.0] * size
            rhs[col] = 1.0
            solved, rank = solve_normal(normal, rhs)
            if rank != size:
                raise RuntimeError(f"polynomial normal matrix of order {order} is rank deficient")
            columns.append(solved)
        hat = [[0.0] * n_chan for _ in range(n_chan)]
        for out in range(n_chan):
            for sample in range(n_chan):
                acc = 0.0
                for coeff in range(size):
                    inv_row_on_sample = 0.0
                    for rhs_index in range(size):
                        inv_row_on_sample += columns[rhs_index][coeff] * basis[rhs_index][sample]
                    acc += basis[coeff][out] * inv_row_on_sample
                hat[out][sample] = acc
        matrices[order] = hat
    return matrices


def _fit_series(matrix: Sequence[Sequence[float]], values: Sequence[float]) -> list[float]:
    width = len(values)
    return [sum(matrix[out][sample] * values[sample] for sample in range(width)) for out in range(width)]


def _solve_vis(
    vis: Sequence[complex],
    eta: Sequence[float],
    phi: Sequence[float],
    eq_i: Sequence[int],
    eq_j: Sequence[int],
    eq_g: Sequence[int],
    group_eqs,
    amp_cols,
    phase_cols,
    amp_basis,
    phase_basis,
    n_core: int,
    n_unk: int,
) -> tuple[list[complex], float]:
    n_eq = len(vis)
    logs = [math.log(abs(value)) for value in vis]
    raw_phases = [math.atan2(value.imag, value.real) for value in vis]
    phases = _align_phases(raw_phases, group_eqs)
    rhs_amp = [0.0] * n_unk
    rhs_phase = [0.0] * n_unk
    for index in range(n_eq):
        log_value = logs[index]
        phase_value = phases[index]
        i = eq_i[index]
        j = eq_j[index]
        group = eq_g[index]
        rhs_amp[i] += log_value
        rhs_amp[j] += log_value
        rhs_amp[n_core + group] += log_value
        rhs_phase[i] += phase_value
        rhs_phase[j] -= phase_value
        rhs_phase[n_core + group] += phase_value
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
    return residual, math.sqrt(err_sum / n_core)


def _antenna_factors(eq_i: Sequence[int], eq_j: Sequence[int], n_core: int):
    """Antenna-only normal matrices. No per-group sky amplitude or phase."""

    amp = [[0.0] * n_core for _ in range(n_core)]
    phase = [[0.0] * n_core for _ in range(n_core)]
    for i, j in zip(eq_i, eq_j):
        amp[i][i] += 1.0
        amp[j][j] += 1.0
        amp[i][j] += 1.0
        amp[j][i] += 1.0
        phase[i][i] += 1.0
        phase[j][j] += 1.0
        phase[i][j] -= 1.0
        phase[j][i] -= 1.0

    def columns(matrix: list[list[float]]) -> tuple[list[list[float]], int]:
        width = len(matrix)
        built = []
        rank = 0
        for index in range(width):
            rhs = [0.0] * width
            rhs[index] = 1.0
            solved, this_rank = solve_normal(matrix, rhs)
            built.append(solved)
            rank = this_rank
        return built, rank

    amp_cols, amp_rank = columns(amp)
    phase_cols, phase_rank = columns(phase)
    return amp_cols, phase_cols, amp_rank, phase_rank


def _model_sources(epsilon: float) -> tuple[tuple[float, float, float], ...]:
    if len(SOURCE_SIGNS) != len(SKY_SOURCES):
        raise RuntimeError("source sign pattern does not match the four-source sky")
    built = []
    for (ell, em, flux), sign in zip(SKY_SOURCES, SOURCE_SIGNS):
        scale = 1.0 + epsilon * sign
        if scale <= 0.0:
            raise RuntimeError("model flux scale is not positive")
        built.append((ell, em, flux * scale))
    return tuple(built)


def _solve_sky(
    vis: Sequence[complex],
    model: Sequence[complex],
    eta: Sequence[float],
    phi: Sequence[float],
    eq_i: Sequence[int],
    eq_j: Sequence[int],
    amp_cols,
    phase_cols,
    amp_basis,
    phase_basis,
    n_core: int,
) -> tuple[list[complex], float]:
    """Antenna log-amplitude and phase only.

    log|V_obs / V_model| = eta_i + eta_j
    arg(V_obs / V_model) = phi_i - phi_j

    Phases are principal values. There is no redundant-group parameter and no
    group-branch alignment. The returned residual is projected into the
    redundant-calibration gauge described by GAUGE_REMOVED.
    """

    n_eq = len(vis)
    if len(model) != n_eq:
        raise RuntimeError("sky-model visibility count does not match the equations")
    rhs_amp = [0.0] * n_core
    rhs_phase = [0.0] * n_core
    for index in range(n_eq):
        ratio = vis[index] / model[index]
        magnitude = abs(ratio)
        if magnitude == 0.0:
            raise RuntimeError("sky-model ratio amplitude is zero")
        log_value = math.log(magnitude)
        phase_value = math.atan2(ratio.imag, ratio.real)
        i = eq_i[index]
        j = eq_j[index]
        rhs_amp[i] += log_value
        rhs_amp[j] += log_value
        rhs_phase[i] += phase_value
        rhs_phase[j] -= phase_value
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
    return residual, math.sqrt(err_sum / n_core)


def gain_recovery_probe(
    epsilon: float = 0.0,
    sigma: float = 0.0,
    realization: int = 0,
    frequency: float = 50.0e6,
) -> tuple[float, float]:
    """One channel. Returns RMS and peak of |residual - 1| after the gauge projection."""

    system = build_core_system()
    n_core = len(system.coords)
    equations = system.equations
    eq_i = tuple(eq.i for eq in equations)
    eq_j = tuple(eq.j for eq in equations)
    amp_cols, phase_cols, amp_rank, phase_rank = _antenna_factors(eq_i, eq_j, n_core)
    if amp_rank != n_core or phase_rank != n_core - 1:
        raise RuntimeError(f"antenna-only ranks are {amp_rank} and {phase_rank}")
    amp_basis, phase_basis = antenna_bases(system.coords)
    eta, phi, gains = _draw_gains(make_rng("gains", realization), n_core)
    coords = _perturb(
        system.coords,
        sigma,
        make_rng("position", realization, _sigma_tag(sigma), _freq_tag(frequency)),
    )
    wavenumber = 2.0 * math.pi * frequency / C_M_S
    gain_conj = [value.conjugate() for value in gains]
    nominal = system.coords
    sources = _model_sources(epsilon)
    vis = []
    model = []
    for eq in equations:
        dx = coords[eq.i][0] - coords[eq.j][0]
        dy = coords[eq.i][1] - coords[eq.j][1]
        real = 0.0
        imag = 0.0
        for ell, em, flux in SKY_SOURCES:
            phase = -wavenumber * (dx * ell + dy * em)
            real += flux * math.cos(phase)
            imag += flux * math.sin(phase)
        vis.append(gains[eq.i] * gain_conj[eq.j] * complex(real, imag))
        mdx = nominal[eq.i][0] - nominal[eq.j][0]
        mdy = nominal[eq.i][1] - nominal[eq.j][1]
        mreal = 0.0
        mimag = 0.0
        for ell, em, flux in sources:
            phase = -wavenumber * (mdx * ell + mdy * em)
            mreal += flux * math.cos(phase)
            mimag += flux * math.sin(phase)
        model.append(complex(mreal, mimag))
    residual, rms = _solve_sky(
        vis, model, eta, phi, eq_i, eq_j, amp_cols, phase_cols, amp_basis, phase_basis, n_core,
    )
    peak = 0.0
    for value in residual:
        peak = max(peak, abs(value - 1.0))
    return rms, peak


def _split(residuals: Sequence[Sequence[complex]]) -> tuple[list[list[float]], list[list[float]]]:
    n_chan = len(residuals)
    n_core = len(residuals[0])
    real = [[residuals[channel][ant].real for channel in range(n_chan)] for ant in range(n_core)]
    imag = [[residuals[channel][ant].imag for channel in range(n_chan)] for ant in range(n_core)]
    return real, imag


def _rms_gain(real: Sequence[Sequence[float]], imag: Sequence[Sequence[float]]) -> float:
    acc = 0.0
    count = 0
    for ant in range(len(real)):
        row_re = real[ant]
        row_im = imag[ant]
        for channel in range(len(row_re)):
            delta_re = row_re[channel] - 1.0
            delta_im = row_im[channel]
            acc += delta_re * delta_re + delta_im * delta_im
            count += 1
    return math.sqrt(acc / count)


def _smooth_delay(real, imag, matrix) -> tuple[list[list[float]], list[list[float]]]:
    out_re = [_apply_matrix(matrix, row) for row in real]
    out_im = [_apply_matrix(matrix, row) for row in imag]
    return out_re, out_im


def _smooth_poly(real, imag, matrix) -> tuple[list[list[float]], list[list[float]]]:
    out_re = [_fit_series(matrix, row) for row in real]
    out_im = [_fit_series(matrix, row) for row in imag]
    return out_re, out_im


def _shell_kernels(skies, coords, eq_i, eq_j, window, cosines, sines, wave, dc, slope_h, buffer, k_factor, period, t_sky_mK):
    n_chan = len(skies)
    n_eq = len(eq_i)
    k_par_abs = []
    for bin_index in range(n_chan):
        signed = _signed_index(bin_index, n_chan)
        k_par_abs.append(abs(k_factor * (signed / period)))
    kernels = []
    for eq_index in range(n_eq):
        i = eq_i[eq_index]
        j = eq_j[eq_index]
        dx = coords[i][0] - coords[j][0]
        dy = coords[i][1] - coords[j][1]
        baseline = math.hypot(dx, dy)
        k_perp = 2.0 * math.pi * baseline / (wave * dc)
        bound_h = slope_h * k_perp
        bound_b = bound_h + buffer
        shell_k = math.sqrt(max(0.0, K_PER_MPC * K_PER_MPC - k_perp * k_perp))
        outside_h = shell_k > bound_h
        outside_b = shell_k > bound_b
        power = 0.0
        for channel in range(n_chan):
            sky_value = skies[channel][eq_index]
            power += sky_value.real * sky_value.real + sky_value.imag * sky_value.imag
        power /= n_chan
        if power <= 0.0:
            raise RuntimeError("foreground visibility power is zero")
        scale = t_sky_mK / math.sqrt(power)
        blocks_a = []
        blocks_b = []
        bufs = []
        for bin_index in range(n_chan):
            k_par = k_par_abs[bin_index]
            if not (outside_h and k_par > bound_h):
                continue
            k_abs = math.hypot(k_par, k_perp)
            if abs(k_abs - K_PER_MPC) > SHELL_HALF:
                continue
            row_c = cosines[bin_index]
            row_s = sines[bin_index]
            block_a = [0.0] * n_chan
            block_b = [0.0] * n_chan
            for channel in range(n_chan):
                weight = window[channel] * scale
                sky_value = skies[channel][eq_index]
                cv = row_c[channel]
                sv = row_s[channel]
                block_a[channel] = weight * (sky_value.real * cv - sky_value.imag * sv)
                block_b[channel] = weight * (sky_value.real * sv + sky_value.imag * cv)
            blocks_a.append(block_a)
            blocks_b.append(block_b)
            bufs.append(outside_b and k_par > bound_b)
        kernels.append((i, j, blocks_a, blocks_b, bufs))
    return kernels


def _kernel_power(real, imag, kernels, n_chan: int) -> tuple[float, float]:
    acc_h = 0.0
    acc_b = 0.0
    inv = 1.0 / n_chan
    norm = inv * inv
    m_re = [0.0] * n_chan
    m_im = [0.0] * n_chan
    for i, j, blocks_a, blocks_b, bufs in kernels:
        n_blocks = len(blocks_a)
        if n_blocks == 0:
            continue
        left_re = real[i]
        left_im = imag[i]
        right_re = real[j]
        right_im = imag[j]
        mean_re = 0.0
        mean_im = 0.0
        for channel in range(n_chan):
            ar = left_re[channel]
            ai = left_im[channel]
            br = right_re[channel]
            bi = right_im[channel]
            mr = ar * br + ai * bi
            mi = ai * br - ar * bi
            m_re[channel] = mr
            m_im[channel] = mi
            mean_re += mr
            mean_im += mi
        mean_re *= inv
        mean_im *= inv
        for channel in range(n_chan):
            m_re[channel] -= mean_re
            m_im[channel] -= mean_im
        for block_index in range(n_blocks):
            block_a = blocks_a[block_index]
            block_b = blocks_b[block_index]
            re = 0.0
            im = 0.0
            for channel in range(n_chan):
                dre = m_re[channel]
                dim = m_im[channel]
                av = block_a[channel]
                bv = block_b[channel]
                re += dre * av - dim * bv
                im += dre * bv + dim * av
            power = (re * re + im * im) * norm
            acc_h += power
            if bufs[block_index]:
                acc_b += power
    return acc_h, acc_b


def _zero_grid() -> list:
    return [[[0.0, 0.0] for _half in SHELL_HALVES] for _window in SENSITIVITY_WINDOWS]


def _accumulate_grid(total, part) -> None:
    for window_index in range(len(SENSITIVITY_WINDOWS)):
        for half_index in range(len(SHELL_HALVES)):
            total[window_index][half_index][0] += part[window_index][half_index][0]
            total[window_index][half_index][1] += part[window_index][half_index][1]


def _wide_shell_kernels(skies, coords, eq_i, eq_j, window, cosines, sines, wave, dc, slope_h, buffer, k_factor, period, t_sky_mK):
    """Delay bins outside the horizon and inside the widest shell.

    Each bin stores the Blackman-Harris blocks and the rectangular blocks.
    The rectangular weight is 1. The mixed window is applied after the dots
    and then divided by the mixed-window RMS. Bins are appended in DFT index
    order so the nominal half-width sum matches _kernel_power.
    """

    n_chan = len(skies)
    n_eq = len(eq_i)
    wide = SHELL_HALVES[-1]
    k_par_abs = []
    for bin_index in range(n_chan):
        signed = _signed_index(bin_index, n_chan)
        k_par_abs.append(abs(k_factor * (signed / period)))
    kernels = []
    for eq_index in range(n_eq):
        i = eq_i[eq_index]
        j = eq_j[eq_index]
        dx = coords[i][0] - coords[j][0]
        dy = coords[i][1] - coords[j][1]
        baseline = math.hypot(dx, dy)
        k_perp = 2.0 * math.pi * baseline / (wave * dc)
        bound_h = slope_h * k_perp
        bound_b = bound_h + buffer
        shell_k = math.sqrt(max(0.0, K_PER_MPC * K_PER_MPC - k_perp * k_perp))
        outside_h = shell_k > bound_h
        outside_b = shell_k > bound_b
        power = 0.0
        for channel in range(n_chan):
            sky_value = skies[channel][eq_index]
            power += sky_value.real * sky_value.real + sky_value.imag * sky_value.imag
        power /= n_chan
        if power <= 0.0:
            raise RuntimeError("foreground visibility power is zero")
        scale = t_sky_mK / math.sqrt(power)
        bins = []
        for bin_index in range(n_chan):
            k_par = k_par_abs[bin_index]
            if not (outside_h and k_par > bound_h):
                continue
            k_abs = math.hypot(k_par, k_perp)
            delta = abs(k_abs - K_PER_MPC)
            if delta > wide:
                continue
            row_c = cosines[bin_index]
            row_s = sines[bin_index]
            block_a_bh = [0.0] * n_chan
            block_b_bh = [0.0] * n_chan
            block_a_rect = [0.0] * n_chan
            block_b_rect = [0.0] * n_chan
            for channel in range(n_chan):
                sky_value = skies[channel][eq_index]
                cv = row_c[channel]
                sv = row_s[channel]
                mixed_re = sky_value.real * cv - sky_value.imag * sv
                mixed_im = sky_value.real * sv + sky_value.imag * cv
                weight_bh = window[channel] * scale
                weight_rect = scale
                block_a_bh[channel] = weight_bh * mixed_re
                block_b_bh[channel] = weight_bh * mixed_im
                block_a_rect[channel] = weight_rect * mixed_re
                block_b_rect[channel] = weight_rect * mixed_im
            in_halves = tuple(delta <= half for half in SHELL_HALVES)
            in_buffer = outside_b and k_par > bound_b
            bins.append((block_a_bh, block_b_bh, block_a_rect, block_b_rect, in_halves, in_buffer))
        kernels.append((i, j, bins))
    return kernels


def _wide_powers(real, imag, kernels, n_chan: int):
    """Shell power for each window and each nested half-width.

    Index 0 of each pair is the horizon shell. Index 1 is the buffer shell.
    The mixed window is 0.85 * Blackman-Harris + 0.15 * rectangular, divided
    by the RMS of that sum. Powers for one half-width are added in DFT bin order.
    """

    acc = _zero_grid()
    inv = 1.0 / n_chan
    norm = inv * inv
    bh_weight = MIXED_BH_WEIGHT
    rect_weight = MIXED_RECT_WEIGHT
    m_re = [0.0] * n_chan
    m_im = [0.0] * n_chan
    for i, j, bins in kernels:
        if not bins:
            continue
        left_re = real[i]
        left_im = imag[i]
        right_re = real[j]
        right_im = imag[j]
        mean_re = 0.0
        mean_im = 0.0
        for channel in range(n_chan):
            ar = left_re[channel]
            ai = left_im[channel]
            br = right_re[channel]
            bi = right_im[channel]
            mr = ar * br + ai * bi
            mi = ai * br - ar * bi
            m_re[channel] = mr
            m_im[channel] = mi
            mean_re += mr
            mean_im += mi
        mean_re *= inv
        mean_im *= inv
        for channel in range(n_chan):
            m_re[channel] -= mean_re
            m_im[channel] -= mean_im
        for block_a_bh, block_b_bh, block_a_rect, block_b_rect, in_halves, in_buffer in bins:
            re_bh = 0.0
            im_bh = 0.0
            re_rect = 0.0
            im_rect = 0.0
            for channel in range(n_chan):
                dre = m_re[channel]
                dim = m_im[channel]
                re_bh += dre * block_a_bh[channel] - dim * block_b_bh[channel]
                im_bh += dre * block_b_bh[channel] + dim * block_a_bh[channel]
                re_rect += dre * block_a_rect[channel] - dim * block_b_rect[channel]
                im_rect += dre * block_b_rect[channel] + dim * block_a_rect[channel]
            power_bh = (re_bh * re_bh + im_bh * im_bh) * norm
            re_mix = (bh_weight * re_bh + rect_weight * re_rect) / MIXED_RMS
            im_mix = (bh_weight * im_bh + rect_weight * im_rect) / MIXED_RMS
            power_mix = (re_mix * re_mix + im_mix * im_mix) * norm
            powers = (power_bh, power_mix)
            for half_index, keep in enumerate(in_halves):
                if not keep:
                    continue
                acc[0][half_index][0] += powers[0]
                acc[1][half_index][0] += powers[1]
                if in_buffer:
                    acc[0][half_index][1] += powers[0]
                    acc[1][half_index][1] += powers[1]
    return acc


def _emit_grid(frequency: float, sigma: float, method: str, total, n_real: int, n_eq: int) -> list[GridRatio]:
    rows = []
    for window_index, window in enumerate(SENSITIVITY_WINDOWS):
        for half_index, half in enumerate(SHELL_HALVES):
            rows.append(
                GridRatio(
                    frequency_hz=frequency,
                    sigma_m=sigma,
                    method=method,
                    half_width=half,
                    window=window,
                    ratio_horizon=_ratio(total[window_index][half_index][0], n_real, n_eq),
                    ratio_buffer=_ratio(total[window_index][half_index][1], n_real, n_eq),
                )
            )
    return rows


def _exact_baseline_sums(
    residuals,
    skies,
    coords,
    equations,
    window,
    cosines,
    sines,
    wave,
    dc,
    slope_h,
    buffer,
    k_factor,
    period,
    t_sky_mK,
    full: bool,
) -> tuple[float, float, float, float]:
    """Same accumulation order as sim.foreground_wedge._chromatic_rows."""

    n_chan = len(residuals)
    sum_h = 0.0
    sum_b = 0.0
    sum_int = 0.0
    sum_all = 0.0
    half = n_chan // 2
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
            signed = bin_index if bin_index <= half else bin_index - n_chan
            k_par = abs(k_factor * (signed / period))
            k_abs = math.hypot(k_par, k_perp)
            on_shell = abs(k_abs - K_PER_MPC) <= SHELL_HALF
            need_h = shell_outside_h and k_par > bound_h and on_shell
            need_b = shell_outside_b and k_par > bound_b and on_shell
            need_int = full and k_par > bound_h
            if not (full or need_h or need_b):
                continue
            re = 0.0
            im = 0.0
            row_c = cosines[bin_index]
            row_s = sines[bin_index]
            for channel in range(n_chan):
                re += sample_re[channel] * row_c[channel] - sample_im[channel] * row_s[channel]
                im += sample_re[channel] * row_s[channel] + sample_im[channel] * row_c[channel]
            bin_power = (re * re + im * im) / (n_chan * n_chan)
            if full:
                acc_all += bin_power
            if k_par > bound_h:
                if full:
                    acc_h_int += bin_power
                if need_h:
                    acc_h_shell += bin_power
            if need_b:
                acc_b_shell += bin_power
        sum_all += acc_all
        sum_h += acc_h_shell
        sum_b += acc_b_shell
        sum_int += acc_h_int
    return sum_h, sum_b, sum_int, sum_all


def _antenna_delay_power(real, imag, cosines, sines, bins: Sequence[int]) -> float:
    """Mean over antennas of the delay power of (residual - 1) on the listed bins."""

    n_ant = len(real)
    if n_ant == 0:
        return 0.0
    n_chan = len(real[0])
    norm = 1.0 / (n_chan * n_chan)
    acc = 0.0
    for ant in range(n_ant):
        row_re = real[ant]
        row_im = imag[ant]
        for bin_index in bins:
            row_c = cosines[bin_index]
            row_s = sines[bin_index]
            re = 0.0
            im = 0.0
            for channel in range(n_chan):
                dre = row_re[channel] - 1.0
                dim = row_im[channel]
                re += dre * row_c[channel] - dim * row_s[channel]
                im += dre * row_s[channel] + dim * row_c[channel]
            acc += (re * re + im * im) * norm
    return acc / n_ant


def _signal_metrics(real, imag, eq_i, eq_j, beyond, cosines, sines, n_chan: int) -> tuple[float, float, float]:
    inv = 1.0 / n_chan
    norm = 1.0 / (n_chan * n_chan)
    bias_sum = 0.0
    frac_sum = 0.0
    noise_sum = 0.0
    n_eq = len(eq_i)
    for eq_index in range(n_eq):
        i = eq_i[eq_index]
        j = eq_j[eq_index]
        left_re = real[i]
        left_im = imag[i]
        right_re = real[j]
        right_im = imag[j]
        mean_re = 0.0
        mean_im = 0.0
        power_time = 0.0
        m_re = [0.0] * n_chan
        m_im = [0.0] * n_chan
        for channel in range(n_chan):
            ar = left_re[channel]
            ai = left_im[channel]
            br = right_re[channel]
            bi = right_im[channel]
            mr = ar * br + ai * bi
            mi = ai * br - ar * bi
            m_re[channel] = mr
            m_im[channel] = mi
            mean_re += mr
            mean_im += mi
            power_time += mr * mr + mi * mi
        mean_re *= inv
        mean_im *= inv
        bias_sum += abs(math.hypot(mean_re, mean_im) - 1.0)
        noise_sum += power_time * inv
        beyond_power = 0.0
        for bin_index in beyond:
            row_c = cosines[bin_index]
            row_s = sines[bin_index]
            re = 0.0
            im = 0.0
            for channel in range(n_chan):
                re += m_re[channel] * row_c[channel] - m_im[channel] * row_s[channel]
                im += m_re[channel] * row_s[channel] + m_im[channel] * row_c[channel]
            beyond_power += (re * re + im * im) * norm
        total = power_time * inv
        frac_sum += beyond_power / total if total > 0.0 else 0.0
    return bias_sum / n_eq, frac_sum / n_eq, noise_sum / n_eq


def _ratio(total: float, n_real: int, n_eq: int) -> float:
    return total / float(n_real * n_eq) / D2S_MK2


def _build_context() -> dict:
    sky, _rows = evaluate_reference()
    system = build_core_system()
    amp_cols, phase_cols = _factor_normals(system)
    geometry = _build_geometry(sky.dc_mpc)
    buffer = buffer_mpc_inv()
    matter = omega_matter()
    signal = _signal_mK()
    window = _blackman_harris(N_CHAN)
    cosines, sines = _dft_trig(N_CHAN)
    amp_basis, phase_basis = antenna_bases(system.coords)
    sky_amp_cols, sky_phase_cols, sky_amp_rank, sky_phase_rank = _antenna_factors(
        tuple(eq.i for eq in system.equations),
        tuple(eq.j for eq in system.equations),
        len(system.coords),
    )
    equations = system.equations
    eq_i = tuple(eq.i for eq in equations)
    eq_j = tuple(eq.j for eq in equations)
    eq_g = tuple(eq.group for eq in equations)
    tau_horizon = geometry[0].b_core_max_m / C_M_S
    bands = {}
    for frequency in clock_frequencies_hz():
        geo = _geo_at(geometry, frequency)
        lo, hi = _band_hz(frequency)
        nus = _channels(lo, hi, N_CHAN)
        dnu = (nus[-1] - nus[0]) / (N_CHAN - 1)
        period = N_CHAN * dnu
        k_factor = (
            2.0
            * math.pi
            * NU21_MHZ
            * 1.0e6
            * (1.0 / hubble_distance_mpc())
            * e_of_z(geo.redshift, matter)
            / (1.0 + geo.redshift) ** 2
        )
        delay = {}
        for factor in DELAY_FACTORS:
            bins, signed = _keep_bins(period, tau_horizon, factor, N_CHAN)
            delay[factor] = {
                "bins": bins,
                "signed": signed,
                "matrix": _filter_matrix(bins, cosines, sines, N_CHAN),
                "identity": len(bins) == N_CHAN,
            }
        horizon_bins, _horizon_signed = _keep_bins(period, tau_horizon, 1.0, N_CHAN)
        buffer_tau = buffer / k_factor
        buffer_bins = []
        for bin_index in range(N_CHAN):
            sign = _signed_index(bin_index, N_CHAN)
            if abs(sign) / period <= tau_horizon + buffer_tau:
                buffer_bins.append(bin_index)
        bands[frequency] = {
            "geo": geo,
            "lo": lo,
            "hi": hi,
            "nus": nus,
            "period": period,
            "k_factor": k_factor,
            "t_sky_mK": system_temperature_k(frequency) * 1000.0,
            "delay": delay,
            "poly": _poly_matrices(nus),
            "beyond": _beyond_bins(period, tau_horizon, N_CHAN),
            "horizon_bins": horizon_bins,
            "buffer_bins": tuple(buffer_bins),
            "nearest": min(range(N_CHAN), key=lambda index: abs(nus[index] - frequency)),
        }
    return {
        "system": system,
        "equations": equations,
        "eq_i": eq_i,
        "eq_j": eq_j,
        "eq_g": eq_g,
        "group_eqs": system.group_eqs,
        "amp_cols": amp_cols,
        "phase_cols": phase_cols,
        "amp_basis": amp_basis,
        "phase_basis": phase_basis,
        "sky_amp_cols": sky_amp_cols,
        "sky_phase_cols": sky_phase_cols,
        "sky_amp_rank": sky_amp_rank,
        "sky_phase_rank": sky_phase_rank,
        "n_core": len(system.coords),
        "n_unk": len(system.normal_amp),
        "n_eq": len(equations),
        "buffer": buffer,
        "signal": signal,
        "window": window,
        "cosines": cosines,
        "sines": sines,
        "tau_horizon": tau_horizon,
        "bands": bands,
        "sources": {
            SKY_FOUR: SKY_SOURCES,
            SKY_ONE_NAME: SKY_ONE,
            SKY_MANY_NAME: SKY_MANY,
        },
    }


def _nominal_skies(job, band, sources):
    n_eq = job["n_eq"]
    equations = job["equations"]
    coords = job["system"].coords
    skies = []
    for nu in band["nus"]:
        wavenumber = 2.0 * math.pi * nu / C_M_S
        row = [0j] * n_eq
        for eq_index, eq in enumerate(equations):
            dx = coords[eq.i][0] - coords[eq.j][0]
            dy = coords[eq.i][1] - coords[eq.j][1]
            real = 0.0
            imag = 0.0
            for ell, em, flux in sources:
                phase = -wavenumber * (dx * ell + dy * em)
                real += flux * math.cos(phase)
                imag += flux * math.sin(phase)
            row[eq_index] = complex(real, imag)
        skies.append(row)
    return skies


def _sigma_union() -> tuple[float, ...]:
    union = []
    seen = set()
    for sigma in list(SIGMA_GRID) + list(SIGMA_FINE) + list(SKY_SIGMAS):
        if sigma not in seen:
            seen.add(sigma)
            union.append(sigma)
    return tuple(union)


def _balanced_shards(sigmas: Sequence[float], n_shards: int, heavy: Sequence[float]) -> tuple[tuple[float, ...], ...]:
    """Split sigmas so the expensive sky-model points do not all land in one shard."""

    heavy_set = set(heavy)
    buckets: list[list[float]] = [[] for _ in range(n_shards)]
    heavy_index = 0
    light_index = 0
    for sigma in sigmas:
        if sigma in heavy_set:
            buckets[heavy_index % n_shards].append(sigma)
            heavy_index += 1
        else:
            buckets[(light_index + 1) % n_shards].append(sigma)
            light_index += 1
    return tuple(tuple(bucket) for bucket in buckets if bucket)


def _run_pair(key: tuple) -> dict:
    frequency, sky_name, sigmas = key
    job = _JOB
    band = job["bands"][frequency]
    sources = job["sources"][sky_name]
    equations = job["equations"]
    n_core = job["n_core"]
    n_unk = job["n_unk"]
    n_eq = job["n_eq"]
    n_chan = N_CHAN
    n_real = N_REALIZATIONS
    geo = band["geo"]
    wave = geo.wavelength_m
    dc = geo.dc_mpc
    slope_h = geo.slope_horizon
    buffer = job["buffer"]
    window = job["window"]
    cosines = job["cosines"]
    sines = job["sines"]
    period = band["period"]
    k_factor = band["k_factor"]
    t_sky_mK = band["t_sky_mK"]
    signal = job["signal"]
    nearest = band["nearest"]
    do_sky = sky_name == SKY_FOUR
    models = None
    if do_sky:
        models = {
            epsilon: _nominal_skies(job, band, _model_sources(epsilon))
            for epsilon in SKY_EPSILONS
        }
    leaks: list[LeakRow] = []
    grid_rows: list[GridRatio] = []
    true_span = 0.0
    raw_cache: dict[float, list] = {}
    identity = { _delay_method(factor): band["delay"][factor]["identity"] for factor in DELAY_FACTORS }
    delay_methods = tuple(_delay_method(factor) for factor in DELAY_FACTORS)
    poly_methods = tuple(_poly_method(order) for order in POLY_ORDERS)
    for sigma in sigmas:
        on_grid = sigma in SIGMA_GRID
        on_fine = sigma in SIGMA_FINE
        on_sky = do_sky and sigma in SKY_SIGMAS
        if not (on_grid or on_fine or on_sky):
            continue
        if sky_name != SKY_FOUR and sigma in SIGMA_CONTROL_SKIP:
            continue
        sum_h = 0.0
        sum_b = 0.0
        sum_int = 0.0
        sum_all = 0.0
        sum_eps = 0.0
        rms_acc = 0.0
        active = []
        if on_fine:
            active.extend(delay_methods)
            active.extend(poly_methods)
        smooth_totals = { method: [0.0, 0.0, 0.0] for method in active }
        sky_totals: dict[str, list[float]] = {}
        if on_sky:
            for epsilon in SKY_EPSILONS:
                sky_totals[_sky_method(epsilon)] = [0.0, 0.0, 0.0, 0.0]
        grid_totals: dict[str, list] = {}
        if do_sky and (on_grid or on_fine):
            grid_totals[METHOD_NONE] = _zero_grid()
            if on_fine:
                for method in active:
                    if not identity.get(method, False):
                        grid_totals[method] = _zero_grid()
        sky_grid = _zero_grid() if do_sky and on_sky and (on_grid or on_fine) else None
        full = on_grid and sky_name == SKY_FOUR
        need_redundant = on_grid or on_fine
        cache_this = do_sky and (on_grid or on_fine)
        cached_here = []
        for index in range(n_real):
            rng_gains = make_rng("gains", index)
            rng_position = make_rng("position", index, _sigma_tag(sigma), _freq_tag(frequency))
            eta, phi, gains = _draw_gains(rng_gains, n_core)
            gain_snapshot = tuple(gains)
            coords = _perturb(job["system"].coords, sigma, rng_position)
            gain_conj = [value.conjugate() for value in gains]
            residuals = []
            skies = []
            vis_rows = []
            eps_here = 0.0
            for channel, nu in enumerate(band["nus"]):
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
                vis_rows.append(vis)
                if need_redundant:
                    residual, eps_chan = _solve_vis(
                        vis, eta, phi, job["eq_i"], job["eq_j"], job["eq_g"], job["group_eqs"],
                        job["amp_cols"], job["phase_cols"], job["amp_basis"], job["phase_basis"], n_core, n_unk,
                    )
                    residuals.append(residual)
                    if channel == nearest:
                        eps_here = eps_chan
            span = max(
                abs(gains[ant].real - gain_snapshot[ant].real) + abs(gains[ant].imag - gain_snapshot[ant].imag)
                for ant in range(n_core)
            )
            true_span = max(true_span, span)
            real = None
            imag = None
            kernels = None
            wide = None
            if need_redundant:
                sum_eps += eps_here
                part_h, part_b, part_int, part_all = _exact_baseline_sums(
                    residuals, skies, coords, equations, window, cosines, sines,
                    wave, dc, slope_h, buffer, k_factor, period, t_sky_mK, full,
                )
                sum_h += part_h
                sum_b += part_b
                sum_int += part_int
                sum_all += part_all
                real, imag = _split(residuals)
                rms_acc += _rms_gain(real, imag)
                if cache_this:
                    cached_here.append((real, imag))
                if do_sky and (on_grid or on_fine):
                    wide = _wide_shell_kernels(
                        skies, coords, job["eq_i"], job["eq_j"], window, cosines, sines,
                        wave, dc, slope_h, buffer, k_factor, period, t_sky_mK,
                    )
                if on_sky or (active and not do_sky):
                    kernels = _shell_kernels(
                        skies, coords, job["eq_i"], job["eq_j"], window, cosines, sines,
                        wave, dc, slope_h, buffer, k_factor, period, t_sky_mK,
                    )
            elif on_sky:
                kernels = _shell_kernels(
                    skies, coords, job["eq_i"], job["eq_j"], window, cosines, sines,
                    wave, dc, slope_h, buffer, k_factor, period, t_sky_mK,
                )
            if active and do_sky:
                if wide is None or real is None or imag is None:
                    raise RuntimeError("four-source smoother is missing the wide shell")
                for method in active:
                    if identity.get(method, False):
                        continue
                    if method.startswith("delay:"):
                        factor = float(method.split(":", 1)[1])
                        smoothed_re, smoothed_im = _smooth_delay(real, imag, band["delay"][factor]["matrix"])
                    else:
                        order = int(method.split(":", 1)[1])
                        smoothed_re, smoothed_im = _smooth_poly(real, imag, band["poly"][order])
                    powers = _wide_powers(smoothed_re, smoothed_im, wide, n_chan)
                    _accumulate_grid(grid_totals[method], powers)
                    bucket = smooth_totals[method]
                    bucket[0] += powers[0][0][0]
                    bucket[1] += powers[0][0][1]
                    bucket[2] += _rms_gain(smoothed_re, smoothed_im)
            elif active and kernels is not None and real is not None and imag is not None:
                for method in active:
                    if identity.get(method, False):
                        continue
                    if method.startswith("delay:"):
                        factor = float(method.split(":", 1)[1])
                        smoothed_re, smoothed_im = _smooth_delay(real, imag, band["delay"][factor]["matrix"])
                    else:
                        order = int(method.split(":", 1)[1])
                        smoothed_re, smoothed_im = _smooth_poly(real, imag, band["poly"][order])
                    part_h, part_b = _kernel_power(smoothed_re, smoothed_im, kernels, n_chan)
                    bucket = smooth_totals[method]
                    bucket[0] += part_h
                    bucket[1] += part_b
                    bucket[2] += _rms_gain(smoothed_re, smoothed_im)
            if METHOD_NONE in grid_totals and wide is not None and real is not None and imag is not None:
                _accumulate_grid(grid_totals[METHOD_NONE], _wide_powers(real, imag, wide, n_chan))
            if on_sky and models is not None and kernels is not None:
                for epsilon in SKY_EPSILONS:
                    method = _sky_method(epsilon)
                    model_band = models[epsilon]
                    model_residuals = []
                    eps_acc = 0.0
                    for channel in range(n_chan):
                        residual, eps_chan = _solve_sky(
                            vis_rows[channel],
                            model_band[channel],
                            eta,
                            phi,
                            job["eq_i"],
                            job["eq_j"],
                            job["sky_amp_cols"],
                            job["sky_phase_cols"],
                            job["amp_basis"],
                            job["phase_basis"],
                            n_core,
                        )
                        model_residuals.append(residual)
                        if channel == nearest:
                            eps_acc = eps_chan
                    split_re, split_im = _split(model_residuals)
                    part_h, part_b = _kernel_power(split_re, split_im, kernels, n_chan)
                    bucket = sky_totals[method]
                    bucket[0] += part_h
                    bucket[1] += part_b
                    bucket[2] += _rms_gain(split_re, split_im)
                    bucket[3] += eps_acc
                    if epsilon == 0.0 and wide is not None and sky_grid is not None:
                        _accumulate_grid(sky_grid, _wide_powers(split_re, split_im, wide, n_chan))
        if cache_this:
            raw_cache[sigma] = cached_here
        count = float(n_real)
        if on_grid or on_fine:
            eps_mean = sum_eps / count
            leaks.append(
                LeakRow(
                    sky=sky_name,
                    frequency_hz=frequency,
                    sigma_m=sigma,
                    method=METHOD_NONE,
                    ratio_horizon_shell=_ratio(sum_h, n_real, n_eq),
                    ratio_buffer_shell=_ratio(sum_b, n_real, n_eq),
                    ratio_horizon_integrated=_ratio(sum_int, n_real, n_eq) if full else None,
                    ratio_chromatic=_ratio(sum_all, n_real, n_eq) if full else None,
                    epsilon_rms=eps_mean,
                    leakage_proxy=_leakage(eps_mean, frequency, signal) if on_grid else None,
                    rms_gain=rms_acc / count,
                )
            )
        for method, bucket in smooth_totals.items():
            if identity.get(method, False):
                ratio_h = _ratio(sum_h, n_real, n_eq)
                ratio_b = _ratio(sum_b, n_real, n_eq)
                rms_gain = rms_acc / count
            else:
                ratio_h = _ratio(bucket[0], n_real, n_eq)
                ratio_b = _ratio(bucket[1], n_real, n_eq)
                rms_gain = bucket[2] / count
            leaks.append(
                LeakRow(
                    sky=sky_name,
                    frequency_hz=frequency,
                    sigma_m=sigma,
                    method=method,
                    ratio_horizon_shell=ratio_h,
                    ratio_buffer_shell=ratio_b,
                    ratio_horizon_integrated=None,
                    ratio_chromatic=None,
                    epsilon_rms=float("nan"),
                    leakage_proxy=None,
                    rms_gain=rms_gain,
                )
            )
        for method, bucket in sky_totals.items():
            eps_mean = bucket[3] / count
            leaks.append(
                LeakRow(
                    sky=sky_name,
                    frequency_hz=frequency,
                    sigma_m=sigma,
                    method=method,
                    ratio_horizon_shell=_ratio(bucket[0], n_real, n_eq),
                    ratio_buffer_shell=_ratio(bucket[1], n_real, n_eq),
                    ratio_horizon_integrated=None,
                    ratio_chromatic=None,
                    epsilon_rms=eps_mean,
                    leakage_proxy=_leakage(eps_mean, frequency, signal),
                    rms_gain=bucket[2] / count,
                )
            )
        if METHOD_NONE in grid_totals:
            acc = grid_totals[METHOD_NONE]
            acc[0][0][0] = sum_h
            acc[0][0][1] = sum_b
            if sigma in SIGMA_GRID:
                grid_rows.extend(_emit_grid(frequency, sigma, METHOD_NONE, acc, n_real, n_eq))
            if on_fine:
                for method in active:
                    source = acc if identity.get(method, False) else grid_totals[method]
                    grid_rows.extend(_emit_grid(frequency, sigma, method, source, n_real, n_eq))
        if sky_grid is not None and sigma > 0.0:
            grid_rows.extend(_emit_grid(frequency, sigma, _sky_method(0.0), sky_grid, n_real, n_eq))
    return {
        "frequency": frequency,
        "sky": sky_name,
        "leaks": leaks,
        "grid": grid_rows,
        "cache": raw_cache if do_sky else {},
        "true_span": true_span,
    }


def _roundtrip_error(band, cosines, sines) -> float:
    full = _filter_matrix(tuple(range(N_CHAN)), cosines, sines, N_CHAN)
    probe = [math.sin(0.37 * index) + 0.1 * index for index in range(N_CHAN)]
    fitted = _apply_matrix(full, probe)
    return max(abs(fitted[index] - probe[index]) for index in range(N_CHAN))


def _poly_probe(band) -> float:
    nus = band["nus"]
    mid = 0.5 * (nus[0] + nus[-1])
    half = 0.5 * (nus[-1] - nus[0])
    x = [(nu - mid) / half for nu in nus]
    target = [1.7 + 0.3 * value for value in x]
    fitted = _fit_series(band["poly"][1], target)
    return max(abs(fitted[index] - target[index]) for index in range(N_CHAN))


def _series(leaks: Sequence[LeakRow], frequency: float, method: str, field: str) -> list[tuple[float, float]]:
    rows = [row for row in leaks if row.frequency_hz == frequency and row.method == method]
    rows.sort(key=lambda row: row.sigma_m)
    return [(row.sigma_m, getattr(row, field)) for row in rows]


def _first_upward(points: Sequence[tuple[float, float]], target: float, frequency: float, budget: str):
    positive = [item for item in points if item[0] > 0.0 and item[1] > 0.0]
    if not positive:
        raise RuntimeError(f"{budget} has no positive metric")
    for left, right in zip(positive, positive[1:]):
        if left[1] < target <= right[1]:
            from sim.placement_tolerance import _loglog

            sigma = _loglog(left[0], left[1], right[0], right[1], target)
            return "inside", sigma, left[0], right[0], "first upward crossing; log-log"
    if positive[0][1] >= target:
        return "below", None, positive[0][0], positive[0][0], "first sample is already above the target"
    return (
        "above",
        None,
        positive[-1][0],
        positive[-1][0],
        "metric stays under the target through the last computed sigma",
    )


def _is_rising(points: Sequence[tuple[float, float]]) -> bool:
    values = [item[1] for item in points if item[0] > 0.0 and item[1] > 0.0]
    for left, right in zip(values, values[1:]):
        if right < left * (1.0 - 1.0e-6) - 1.0e-30:
            return False
    return True


def _budget_one(frequency: float, sky: str, method: str, budget: str, target: float, field: str, leaks) -> BudgetView:
    points = [item for item in _series(leaks, frequency, method, field) if item[0] > 0.0]
    if method == METHOD_NONE and sky == SKY_FOUR:
        points = [item for item in points if item[0] in SIGMA_GRID]
    if method == METHOD_NONE and sky != SKY_FOUR:
        points = [item for item in points if any(math.isclose(item[0], sigma, rel_tol=0.0, abs_tol=0.0) for sigma in SIGMA_GRID)]
    positive = [item for item in points if item[0] > 0.0 and item[1] > 0.0]
    if not positive:
        edge = points[-1][0] if points else None
        return BudgetView(
            sky=sky,
            frequency_hz=frequency,
            method=method,
            budget=budget,
            target=target,
            status="above",
            sigma_m=None,
            sigma_over_lambda=None,
            lo_sigma_m=edge,
            hi_sigma_m=edge,
            monotonic=True,
            note="no positive leakage; treated as above the grid",
        )
    rising = _is_rising(points)
    if rising:
        from sim.placement_tolerance import _budget_from_points

        raw = _budget_from_points(frequency, budget, target, points)
        status = raw.status
        sigma = raw.sigma_m
        lo = raw.lo_sigma_m
        hi = raw.hi_sigma_m
        note = raw.method
        wave = raw.sigma_over_lambda
    else:
        status, sigma, lo, hi, note = _first_upward(points, target, frequency, budget)
        wave = None if sigma is None else sigma / wavelength_m(frequency)
        note = "non-monotonic; " + note
    return BudgetView(
        sky=sky,
        frequency_hz=frequency,
        method=method,
        budget=budget,
        target=target,
        status=status,
        sigma_m=sigma,
        sigma_over_lambda=wave,
        lo_sigma_m=lo,
        hi_sigma_m=hi,
        monotonic=rising,
        note=note,
    )


def _costs_for_frequency(job, frequency: float, leaks: Sequence[LeakRow], raw_cache: dict, edges: dict[str, Sequence[float]]):
    band = job["bands"][frequency]
    needed: set[tuple[str, float]] = set()
    methods = [METHOD_NONE]
    methods.extend(_delay_method(factor) for factor in DELAY_FACTORS)
    methods.extend(_poly_method(order) for order in POLY_ORDERS)
    for method in methods:
        for sigma in SIGMA_CORE:
            if sigma in raw_cache:
                needed.add((method, sigma))
        if COST_PLACE_M in raw_cache:
            needed.add((method, COST_PLACE_M))
        for edge in edges.get(method, ()):
            if edge is not None and edge in raw_cache:
                needed.add((method, edge))
    identity = {_delay_method(factor): band["delay"][factor]["identity"] for factor in DELAY_FACTORS}
    costs = []
    retained = []
    by_sigma: dict[float, list[str]] = {}
    for method, sigma in sorted(needed, key=lambda item: (item[1], item[0])):
        by_sigma.setdefault(sigma, []).append(method)
    cosines = job["cosines"]
    sines = job["sines"]
    horizon_bins = band["horizon_bins"]
    buffer_bins = band["buffer_bins"]
    for sigma, method_list in by_sigma.items():
        if METHOD_NONE not in method_list:
            method_list.append(METHOD_NONE)
        cached = raw_cache[sigma]
        acc = {method: [0.0, 0.0, 0.0, 0.0, 0.0, 0] for method in method_list}
        if sigma in SIGMA_CORE and METHOD_NONE in method_list:
            bin_power = {factor: 0.0 for factor in DELAY_FACTORS}
            for real, imag in cached:
                for factor in DELAY_FACTORS:
                    bin_power[factor] += _antenna_delay_power(
                        real, imag, cosines, sines, band["delay"][factor]["bins"],
                    )
            count_real = float(len(cached))
            for factor in DELAY_FACTORS:
                retained.append(RetainedRow(frequency, sigma, factor, bin_power[factor] / count_real))
        for real, imag in cached:
            for method in method_list:
                if method == METHOD_NONE or identity.get(method, False):
                    use_re, use_im = real, imag
                elif method.startswith("delay:"):
                    factor = float(method.split(":", 1)[1])
                    use_re, use_im = _smooth_delay(real, imag, band["delay"][factor]["matrix"])
                else:
                    order = int(method.split(":", 1)[1])
                    use_re, use_im = _smooth_poly(real, imag, band["poly"][order])
                bias, fraction, noise_power = _signal_metrics(
                    use_re, use_im, job["eq_i"], job["eq_j"], band["beyond"], cosines, sines, N_CHAN,
                )
                kept_h = _antenna_delay_power(use_re, use_im, cosines, sines, horizon_bins)
                kept_b = _antenna_delay_power(use_re, use_im, cosines, sines, buffer_bins)
                bucket = acc[method]
                bucket[0] += bias
                bucket[1] += fraction
                bucket[2] += noise_power
                bucket[3] += kept_h
                bucket[4] += kept_b
                bucket[5] += 1
        for method, bucket in acc.items():
            count = float(bucket[5])
            rms = 0.0
            for row in leaks:
                if row.method == method and row.sigma_m == sigma and row.frequency_hz == frequency and row.sky == SKY_FOUR:
                    rms = row.rms_gain
                    break
            costs.append(
                CostRow(
                    sky=SKY_FOUR,
                    frequency_hz=frequency,
                    sigma_m=sigma,
                    method=method,
                    bias_abs=bucket[0] / count,
                    power_fraction=bucket[1] / count,
                    rms_gain=rms,
                    kept_horizon=bucket[3] / count,
                    kept_buffer=bucket[4] / count,
                    noise_power=bucket[2] / count,
                )
            )
    return costs, retained


def _worker(key: tuple) -> dict:
    return _run_pair(key)


def _cost_worker(frequency: float):
    payload = _JOB["cost_payload"][frequency]
    return _costs_for_frequency(_JOB, frequency, payload["leaks"], payload["cache"], payload["edges"])


def _map_tasks(fn, keys):
    workers = min(len(keys), multiprocessing.cpu_count() or 1, MAX_WORKERS)
    if workers <= 1:
        return [fn(key) for key in keys]
    pool_ctx = multiprocessing.get_context("fork")
    with pool_ctx.Pool(processes=workers) as pool:
        return pool.map(fn, keys, chunksize=1)


def _chromatic_from_leaks(leaks: Sequence[LeakRow], sky: str) -> tuple[ChromaticRow, ...]:
    rows = []
    for row in leaks:
        if row.sky != sky or row.method != METHOD_NONE or row.sigma_m not in SIGMA_GRID:
            continue
        if row.leakage_proxy is None:
            continue
        rows.append(
            ChromaticRow(
                frequency_hz=row.frequency_hz,
                sigma_m=row.sigma_m,
                n_real=N_REALIZATIONS,
                n_chan=N_CHAN,
                band_lo_hz=0.0,
                band_hi_hz=0.0,
                ratio_horizon_shell=row.ratio_horizon_shell,
                ratio_buffer_shell=row.ratio_buffer_shell,
                ratio_horizon_integrated=row.ratio_horizon_integrated or 0.0,
                ratio_chromatic=row.ratio_chromatic or 0.0,
                frac_horizon=0.0,
                epsilon_rms=row.epsilon_rms,
                leakage_proxy=row.leakage_proxy,
                n_baselines_window=0,
                n_baselines=0,
                sky=sky,
            )
        )
    return tuple(rows)


def _smooth_budgets(leaks: Sequence[LeakRow]) -> tuple[BudgetView, ...]:
    specs = (
        (BUDGET_H1, 1.0, "ratio_horizon_shell"),
        (BUDGET_H5, 0.2, "ratio_horizon_shell"),
        (BUDGET_B1, 1.0, "ratio_buffer_shell"),
        (BUDGET_B5, 0.2, "ratio_buffer_shell"),
    )
    methods = []
    for row in leaks:
        if row.method not in methods:
            methods.append(row.method)
    skies = []
    for row in leaks:
        if row.sky not in skies:
            skies.append(row.sky)
    built = []
    for sky in skies:
        for method in methods:
            present = any(row.sky == sky and row.method == method for row in leaks)
            if not present:
                continue
            subset = [row for row in leaks if row.sky == sky and row.method == method]
            for frequency in clock_frequencies_hz():
                for name, target, field in specs:
                    built.append(_budget_one(frequency, sky, method, name, target, field, subset))
    return tuple(built)


def _unsmoothed_budget_views(leaks: Sequence[LeakRow]) -> tuple[BudgetView, ...]:
    four = _chromatic_budgets(_chromatic_from_leaks(leaks, SKY_FOUR))
    one = _chromatic_budgets(_chromatic_from_leaks(leaks, SKY_ONE_NAME), SKY_ONE_NAME)
    many = _chromatic_budgets(_chromatic_from_leaks(leaks, SKY_MANY_NAME), SKY_MANY_NAME)
    views = []
    for row in four:
        views.append(
            BudgetView(
                SKY_FOUR, row.frequency_hz, METHOD_NONE, row.budget, row.target, row.status,
                row.sigma_m, row.sigma_over_lambda, row.lo_sigma_m, row.hi_sigma_m, True, row.method,
            )
        )
    for row in one + many:
        sky = SKY_ONE_NAME if row.budget.startswith(f"{SKY_ONE_NAME}_") else SKY_MANY_NAME
        views.append(
            BudgetView(
                sky, row.frequency_hz, METHOD_NONE, row.budget, row.target, row.status,
                row.sigma_m, row.sigma_over_lambda, row.lo_sigma_m, row.hi_sigma_m, True, row.method,
            )
        )
    return tuple(views)


def _cost_at(costs: Sequence[CostRow], frequency: float, method: str, sigmas: Sequence[float | None]) -> tuple[float | None, float | None]:
    bias = None
    power = None
    for sigma in sigmas:
        if sigma is None:
            continue
        matches = [
            row for row in costs
            if row.frequency_hz == frequency and row.method == method and math.isclose(row.sigma_m, sigma, rel_tol=0.0, abs_tol=1.0e-15)
        ]
        if not matches:
            continue
        row = matches[0]
        bias = row.bias_abs if bias is None else max(bias, row.bias_abs)
        power = row.power_fraction if power is None else max(power, row.power_fraction)
    return bias, power


def _sigma_rank(view: BudgetView) -> float:
    if view.status == "below":
        return -1.0
    if view.status == "above":
        return math.inf
    if view.sigma_m is None:
        return -1.0
    return view.sigma_m


def _signal_cost(bias: float | None, power: float | None) -> float:
    if bias is None or power is None:
        return math.inf
    return max(bias, power)


def _pick_allowance(items):
    """Largest allowance. Equal above-grid ranks break on the smaller signal cost."""

    def key(item):
        view, bias, power, _within = item
        return (_sigma_rank(view), -_signal_cost(bias, power))

    return max(items, key=key)


def _achieve(budgets: Sequence[BudgetView], costs: Sequence[CostRow]) -> tuple[AchieveRow, ...]:
    methods = []
    for factor in DELAY_FACTORS:
        methods.append(_delay_method(factor))
    for order in POLY_ORDERS:
        methods.append(_poly_method(order))
    selections = (
        (BUDGET_H1, "best_realistic", "unconstrained", True),
        (BUDGET_H5, "best_horizon_snr5", "unconstrained_horizon_snr5", False),
        (BUDGET_B1, "best_buffer_snr1", "unconstrained_buffer_snr1", False),
        (BUDGET_B5, "best_buffer_snr5", "unconstrained_buffer_snr5", False),
    )
    rows = []
    for frequency in clock_frequencies_hz():
        for budget_name, best_kind, free_kind, keep_candidates in selections:
            ranked = []
            for method in methods:
                view = next(
                    item for item in budgets
                    if item.sky == SKY_FOUR
                    and item.frequency_hz == frequency
                    and item.method == method
                    and item.budget == budget_name
                )
                bias, power = _cost_at(costs, frequency, method, (view.lo_sigma_m, view.hi_sigma_m))
                within = (
                    view.status != "below"
                    and bias is not None
                    and power is not None
                    and bias <= BIAS_LIMIT
                    and power <= POWER_LIMIT
                )
                ranked.append((view, bias, power, within))
                if keep_candidates:
                    rows.append(
                        AchieveRow(
                            frequency_hz=frequency,
                            kind="candidate",
                            method=method,
                            sigma_m=view.sigma_m,
                            status=view.status,
                            bias_abs=bias,
                            power_fraction=power,
                            within_limit=within,
                        )
                    )
            feasible = [item for item in ranked if item[3]]
            best = _pick_allowance(feasible) if feasible else None
            unconstrained = _pick_allowance(ranked)
            if best is not None:
                view, bias, power, _within = best
                rows.append(AchieveRow(frequency, best_kind, view.method, view.sigma_m, view.status, bias, power, True))
            else:
                rows.append(AchieveRow(frequency, best_kind, "none", None, "none", None, None, False))
            view, bias, power, within = unconstrained
            rows.append(AchieveRow(frequency, free_kind, view.method, view.sigma_m, view.status, bias, power, within))
    return tuple(rows)


def _delay_table(ctx) -> tuple[DelayBinRow, ...]:
    rows = []
    tau = ctx["tau_horizon"]
    for frequency in clock_frequencies_hz():
        band = ctx["bands"][frequency]
        for factor in DELAY_FACTORS:
            item = band["delay"][factor]
            rows.append(
                DelayBinRow(
                    frequency_hz=frequency,
                    factor=factor,
                    tau_cut_s=factor * tau,
                    signed_bins=item["signed"],
                    n_kept=len(item["bins"]),
                    noise_gain=len(item["bins"]) / N_CHAN,
                    identity=item["identity"],
                )
            )
    return tuple(rows)


def _load_wedge_summaries() -> list[dict[str, str]]:
    if not WEDGE_CSV.is_file():
        raise RuntimeError(f"missing foreground-wedge results: {WEDGE_CSV}")
    with WEDGE_CSV.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    summary = [row for row in rows if row["record"] == "summary"]
    if not summary:
        raise RuntimeError("foreground-wedge summary rows are missing")
    return summary


def _ceiling(status: str, sigma_m: float | None) -> float:
    if status == "above":
        return math.inf
    if status == "inside" and sigma_m is not None:
        return sigma_m
    return 0.0


_BUDGET_SPECS = (
    (BUDGET_H1, 1.0, "ratio_horizon_shell"),
    (BUDGET_H5, 0.2, "ratio_horizon_shell"),
    (BUDGET_B1, 1.0, "ratio_buffer_shell"),
    (BUDGET_B5, 0.2, "ratio_buffer_shell"),
)


def _leaks_for_cell(rows: Sequence[GridRatio], frequency: float, method: str, half: float, window: str) -> list[LeakRow]:
    built = []
    for row in rows:
        if row.frequency_hz != frequency or row.method != method or row.window != window:
            continue
        if not math.isclose(row.half_width, half, rel_tol=0.0, abs_tol=0.0):
            continue
        built.append(
            LeakRow(
                sky=SKY_FOUR,
                frequency_hz=frequency,
                sigma_m=row.sigma_m,
                method=method,
                ratio_horizon_shell=row.ratio_horizon,
                ratio_buffer_shell=row.ratio_buffer,
                ratio_horizon_integrated=None,
                ratio_chromatic=None,
                epsilon_rms=float("nan"),
                leakage_proxy=None,
                rms_gain=0.0,
            )
        )
    return built


def _reviewer_omit_sigmas() -> tuple[float, ...]:
    """Sigma samples strictly between 1e-6 m and 1e-5 m.

    The reviewer diagnostic interpolated across that gap. The study grid keeps
    the interior sample, so the headline bracket is tighter.
    """

    return tuple(sigma for sigma in SIGMA_FINE if 1.0e-6 < sigma < 1.0e-5)


def _diagnostic_sigma(rows: Sequence[GridRatio], frequency: float, method: str, half: float, window: str) -> str:
    omit = set(_reviewer_omit_sigmas())
    leaks = [
        row for row in _leaks_for_cell(rows, frequency, method, half, window)
        if row.sigma_m not in omit
    ]
    view = _budget_one(frequency, SKY_FOUR, method, BUDGET_H1, 1.0, "ratio_horizon_shell", leaks)
    return _sigma_text(view)


def _allowance_key(view: BudgetView) -> tuple[int, float]:
    """Below-grid is most restrictive. Above-grid is least restrictive.

    Inside allowances are compared at the reported four-significant-figure
    precision. Equal reported values are ties. The caller keeps the first
    grid point.
    """

    if view.status == "below":
        return (-1, 0.0)
    if view.status == "inside" and view.sigma_m is not None:
        return (0, float(_sigma_text(view)))
    return (1, math.inf)


def _assemble_sensitivity(rows: Sequence[GridRatio]) -> tuple[tuple[Headline, ...], tuple[GridBudget, ...]]:
    present = {(row.frequency_hz, row.method) for row in rows}
    methods = [METHOD_NONE]
    methods.extend(_delay_method(factor) for factor in DELAY_FACTORS)
    methods.extend(_poly_method(order) for order in POLY_ORDERS)
    methods.append(_sky_method(0.0))
    headlines = []
    cells = []
    for frequency in clock_frequencies_hz():
        for method in methods:
            if (frequency, method) not in present:
                continue
            for name, target, field in _BUDGET_SPECS:
                group = []
                for half in SHELL_HALVES:
                    for window in SENSITIVITY_WINDOWS:
                        leaks = _leaks_for_cell(rows, frequency, method, half, window)
                        if not leaks:
                            raise RuntimeError(
                                f"missing sensitivity cell {_mhz(frequency)} {method} {name} {_num(half)} {window}"
                            )
                        view = _budget_one(frequency, SKY_FOUR, method, name, target, field, leaks)
                        group.append(GridBudget(view, half, window))
                winner = min(range(len(group)), key=lambda index: (_allowance_key(group[index].view), index))
                chosen = group[winner]
                cells.extend(group)
                headlines.append(Headline(chosen.view, chosen.half_width, chosen.window))
    return tuple(headlines), tuple(cells)


def _headline_edges(headlines: Sequence[Headline], frequency: float) -> dict[str, list[float]]:
    edges: dict[str, list[float]] = {}
    for item in headlines:
        view = item.view
        if view.frequency_hz != frequency or view.method.startswith("sky:"):
            continue
        bucket = edges.setdefault(view.method, [])
        for edge in (view.lo_sigma_m, view.hi_sigma_m):
            if edge is not None and edge not in bucket:
                bucket.append(edge)
    return edges


def _headline_for(headlines: Sequence[Headline], frequency: float, method: str, budget: str) -> Headline | None:
    for item in headlines:
        view = item.view
        if view.frequency_hz == frequency and view.method == method and view.budget == budget:
            return item
    return None


def _clock_mhz(text: str) -> float:
    for frequency in clock_frequencies_hz():
        if _mhz(frequency) == text:
            return frequency
    raise RuntimeError(f"clock frequency {text} MHz is missing")


def _shell_identity(grid_budgets: Sequence[GridBudget], unsmoothed: Sequence[BudgetView]) -> list[str]:
    mismatches = []
    for frequency in clock_frequencies_hz():
        for name, _target, _field in _BUDGET_SPECS:
            nominal = next(
                row for row in unsmoothed
                if row.sky == SKY_FOUR
                and row.frequency_hz == frequency
                and row.method == METHOD_NONE
                and row.budget == name
            )
            cell = next(
                item for item in grid_budgets
                if item.view.sky == SKY_FOUR
                and item.view.frequency_hz == frequency
                and item.view.method == METHOD_NONE
                and item.view.budget == name
                and item.window == WINDOW_BH
                and math.isclose(item.half_width, SHELL_HALF, rel_tol=0.0, abs_tol=0.0)
            )
            if cell.view.status != nominal.status or _sigma_text(cell.view) != _sigma_text(nominal):
                mismatches.append(
                    f"{_mhz(frequency)} {name} grid {cell.view.status} {_sigma_text(cell.view)} "
                    f"nominal {nominal.status} {_sigma_text(nominal)}"
                )
    return mismatches


def _pair_ratio(headlines: Sequence[Headline], method: str, budget: str) -> float | None:
    left = _headline_for(headlines, _clock_mhz("17.000000"), method, budget)
    right = _headline_for(headlines, _clock_mhz("27.315495"), method, budget)
    if left is None or right is None:
        return None
    if left.view.status != "inside" or right.view.status != "inside":
        return None
    if left.view.sigma_m is None or right.view.sigma_m is None:
        return None
    if left.view.sigma_m <= 0.0 or right.view.sigma_m <= 0.0:
        return None
    return max(left.view.sigma_m, right.view.sigma_m) / min(left.view.sigma_m, right.view.sigma_m)


def _spread_value(views: Sequence[BudgetView]) -> float | None:
    finite = [
        view.sigma_m
        for view in views
        if view.status == "inside" and view.sigma_m is not None and view.sigma_m > 0.0
    ]
    if len(finite) != len(views):
        return None
    return max(finite) / min(finite)


def _class_rows(
    achieve: Sequence[AchieveRow],
    budgets: Sequence[BudgetView],
    headlines: Sequence[Headline],
) -> tuple[ClassRow, ...]:
    realistic = [row for row in achieve if row.kind == "best_realistic"]
    tolerate_parts = []
    survey_parts = []
    correct_parts = []
    for frequency in clock_frequencies_hz():
        smooth = next(item for item in realistic if item.frequency_hz == frequency)
        sky_headline = _headline_for(headlines, frequency, _sky_method(0.0), BUDGET_H1)
        if sky_headline is None:
            sky0 = next(
                item for item in budgets
                if item.sky == SKY_FOUR
                and item.frequency_hz == frequency
                and item.method == _sky_method(0.0)
                and item.budget == BUDGET_H1
            )
        else:
            sky0 = sky_headline.view
        sky_ref = next(
            item for item in budgets
            if item.sky == SKY_FOUR
            and item.frequency_hz == frequency
            and item.method == _sky_method(SKY_EPSILON_REF)
            and item.budget == BUDGET_H1
        )
        smooth_edge = _ceiling(smooth.status, smooth.sigma_m)
        sky_edge = _ceiling(sky0.status, sky0.sigma_m)
        upper = max(smooth_edge, sky_edge)
        tolerate_parts.append(
            f"{_mhz(frequency)} MHz sigma_u at or below {_budget_phrase_view(smooth.status, smooth.sigma_m)} ({smooth.method})"
        )
        if sky_edge > smooth_edge:
            if math.isinf(sky_edge):
                sky_bound = f"the top of the computed grid, {_num(SIGMA_FINE[-1])} m"
            else:
                sky_bound = f"{_num(sky_edge)} m"
            survey_parts.append(
                f"{_mhz(frequency)} MHz above the smoothing allowance and at or below {sky_bound} (epsilon = 0 sky model)"
            )
        else:
            survey_parts.append(
                f"{_mhz(frequency)} MHz no interval; epsilon = 0 sky-model allowance {_allow_text(sky0)} does not exceed smoothing"
            )
        if math.isinf(upper):
            edge_text = f"above {_num(SIGMA_FINE[-1])} m"
        else:
            edge_text = f"above {_num(upper)} m"
        correct_parts.append(
            f"{_mhz(frequency)} MHz {edge_text} "
            f"(epsilon = {_num(SKY_EPSILON_REF)} sky-model allowance {_allow_text(sky_ref)}, reported separately)"
        )
    horizon = _allowance_phrase_headlines(headlines, METHOD_NONE, BUDGET_H1)
    nominal = _allowance_phrase(budgets, SKY_FOUR, METHOD_NONE, BUDGET_H1)
    common = (
        "Thresholds are the calculated four-source horizon SNR=1 conservative allowances, "
        "the minimum over the shell and window grid. "
        "Best realistic smoothing uses cost limits fixed before the sweep: bias at most "
        f"{_num(BIAS_LIMIT)} and flat-signal power beyond the horizon at most {_num(POWER_LIMIT)} "
        "(planning estimates). "
        "The six-point grid is a robustness rule applied to those candidates. "
        "It is not the original pre-registration. "
        "The survey-and-model ceiling is the antenna-only sky model at epsilon = 0 "
        "on the same conservative grid, "
        "a perfect four-source catalogue at the nominal positions (planning estimate of a known sky). "
        f"Epsilon = {_num(SKY_EPSILON_REF)} with signs +1,-1,+1,-1 is the stressed catalogue, "
        "stays on the nominal shell, and is not this ceiling. "
        "The conservative unsmoothed horizon SNR=1 allowance is "
        + horizon
        + " (calculated). "
        "The original PR #24 value, half-width 0.05 Mpc^-1 and the Blackman-Harris window, remains "
        + nominal
        + " (calculated). "
        "Any material shift of that unsmoothed allowance will be carried into the Phase-1 rollup later. "
        "This table does not edit the foreground-wedge results or DEC-009. "
        "DEC-009 0.05-0.20 m is a reference (planning estimate)."
    )
    rebuilt = [
        ClassRow(
            "unknown core horizontal offset",
            "tolerate",
            "Unknown offset may remain unknown while leakage stays at or below the signal. "
            + "; ".join(tolerate_parts)
            + ". "
            + common,
        ),
        ClassRow(
            "unknown core horizontal offset",
            "survey-and-model",
            "Survey the position and calibrate with the four-source model at the nominal coordinates. "
            + "; ".join(survey_parts)
            + ". "
            + common,
        ),
        ClassRow(
            "unknown core horizontal offset",
            "must correct",
            "Reduce the physical offset. Smoothing and a perfect four-source model both miss the leakage target. "
            + "; ".join(correct_parts)
            + ". "
            + common,
        ),
    ]
    stored: dict[str, dict[str, str]] = {}
    order: list[str] = []
    for row in _load_wedge_summaries():
        mode = row["item"]
        if mode not in stored:
            stored[mode] = {}
            order.append(mode)
        stored[mode][row["quantity"]] = row["value"]
    for mode in order:
        if mode == "unknown core horizontal offset":
            continue
        rebuilt.append(ClassRow(mode, stored[mode]["class"], stored[mode]["threshold"]))
    return tuple(rebuilt)


def _budget_phrase_view(
    status: str,
    sigma_m: float | None,
    lo: float | None = None,
    hi: float | None = None,
) -> str:
    if status == "inside" and sigma_m is not None:
        return f"{_num(sigma_m)} m"
    if status == "above":
        edge = SIGMA_FINE[-1] if hi is None else hi
        return f"above {_num(edge)} m"
    if status == "below":
        edge = SIGMA_FINE[0] if lo is None else lo
        return f"below {_num(edge)} m"
    if status == "none":
        return "no setting met the cost limit"
    return status


def _allow_text(row: BudgetView) -> str:
    return _budget_phrase_view(row.status, row.sigma_m, row.lo_sigma_m, row.hi_sigma_m)


def _allowance_phrase(budgets: Sequence[BudgetView], sky: str, method: str, name: str) -> str:
    parts = []
    for frequency in clock_frequencies_hz():
        row = next(
            item for item in budgets
            if item.sky == sky and item.method == method and item.frequency_hz == frequency and item.budget == name
        )
        parts.append(f"{_mhz(frequency)} MHz {_allow_text(row)}")
    return "; ".join(parts)


def _allowance_phrase_headlines(headlines: Sequence[Headline], method: str, name: str) -> str:
    parts = []
    for frequency in clock_frequencies_hz():
        item = _headline_for(headlines, frequency, method, name)
        if item is None:
            raise RuntimeError(f"missing headline {_mhz(frequency)} {method} {name}")
        parts.append(f"{_mhz(frequency)} MHz {_allow_text(item.view)}")
    return "; ".join(parts)


def _grid_sigma_text(grid_budgets: Sequence[GridBudget], frequency: float, method: str, budget: str, half: float, window: str) -> str:
    for item in grid_budgets:
        view = item.view
        if view.frequency_hz != frequency or view.method != method or view.budget != budget:
            continue
        if item.window != window:
            continue
        if not math.isclose(item.half_width, half, rel_tol=0.0, abs_tol=0.0):
            continue
        return _sigma_text(view)
    raise RuntimeError(f"missing grid cell {_mhz(frequency)} {method} {budget} {_num(half)} {window}")


def _slope_rows(leaks: Sequence[LeakRow]) -> tuple[tuple[str, float, float, str, float], ...]:
    rows = []
    methods = []
    for row in leaks:
        if row.method not in methods and not row.method.startswith("sky"):
            methods.append(row.method)
    for sky in (SKY_FOUR, SKY_ONE_NAME, SKY_MANY_NAME):
        for method in methods:
            for frequency in clock_frequencies_hz():
                series = {
                    row.sigma_m: row.ratio_horizon_shell
                    for row in leaks
                    if row.sky == sky and row.method == method and row.frequency_hz == frequency
                }
                if SCALE_LO_M not in series or SCALE_HI_M not in series:
                    continue
                low = series[SCALE_LO_M]
                high = series[SCALE_HI_M]
                if low <= SLOPE_FLOOR or high <= SLOPE_FLOOR:
                    continue
                slope = math.log(high / low) / math.log(SCALE_HI_M / SCALE_LO_M)
                rows.append((sky, frequency, method, slope))
    return tuple((sky, frequency, 0.0, method, slope) for sky, frequency, method, slope in rows)


def _order_drop(left: float, right: float) -> bool:
    return right < left * (1.0 - 1.0e-8) - 1.0e-30


def _shell_order_lines(leaks: Sequence[LeakRow]) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Decreases of four-source leakage as the delay cut or polynomial order grows."""

    delay_lines = []
    poly_lines = []
    shells = (
        ("delay-horizon", "poly-horizon", "ratio_horizon_shell"),
        ("delay-buffer", "poly-buffer", "ratio_buffer_shell"),
    )
    for frequency in clock_frequencies_hz():
        for sigma in SIGMA_CORE:
            for delay_label, poly_label, field in shells:
                delay_values = []
                for factor in DELAY_FACTORS:
                    match = [
                        getattr(row, field)
                        for row in leaks
                        if row.sky == SKY_FOUR
                        and row.frequency_hz == frequency
                        and row.sigma_m == sigma
                        and row.method == _delay_method(factor)
                    ]
                    if len(match) == 1:
                        delay_values.append((factor, match[0]))
                for (left_f, left_v), (right_f, right_v) in zip(delay_values, delay_values[1:]):
                    if _order_drop(left_v, right_v):
                        delay_lines.append(
                            f"{delay_label} {_mhz(frequency)} MHz sigma {_num(sigma)} "
                            f"{_delay_method(left_f)} {_num(left_v)} then {_delay_method(right_f)} {_num(right_v)}"
                        )
                poly_values = []
                for order in POLY_ORDERS:
                    match = [
                        getattr(row, field)
                        for row in leaks
                        if row.sky == SKY_FOUR
                        and row.frequency_hz == frequency
                        and row.sigma_m == sigma
                        and row.method == _poly_method(order)
                    ]
                    if len(match) == 1:
                        poly_values.append((order, match[0]))
                for (left_o, left_v), (right_o, right_v) in zip(poly_values, poly_values[1:]):
                    if _order_drop(left_v, right_v):
                        poly_lines.append(
                            f"{poly_label} {_mhz(frequency)} MHz sigma {_num(sigma)} "
                            f"order {left_o} {_num(left_v)} then order {right_o} {_num(right_v)}"
                        )
    return tuple(delay_lines), tuple(poly_lines)


def _retained_drops(retained: Sequence[RetainedRow]) -> tuple[str, ...]:
    lines = []
    grouped: dict[tuple[float, float], list[RetainedRow]] = {}
    for row in retained:
        grouped.setdefault((row.frequency_hz, row.sigma_m), []).append(row)
    for (frequency, sigma), rows in sorted(grouped.items()):
        ordered = sorted(rows, key=lambda item: item.factor)
        for left, right in zip(ordered, ordered[1:]):
            if _order_drop(left.power, right.power):
                lines.append(
                    f"retained {_mhz(frequency)} MHz sigma {_num(sigma)} "
                    f"factor {_num(left.factor)} {_num(left.power)} then {_num(right.factor)} {_num(right.power)}"
                )
    return tuple(lines)


def _exception_lines(leaks: Sequence[LeakRow], budgets: Sequence[BudgetView], slopes, delay_lines, poly_lines) -> tuple[str, ...]:
    lines = list(delay_lines) + list(poly_lines)
    for sky, frequency, _zero, method, slope in slopes:
        if SLOPE_LO <= slope <= SLOPE_HI:
            continue
        if sky != SKY_FOUR:
            continue
        lines.append(f"slope {sky} {_mhz(frequency)} {method} {slope:.4f}")
    for row in budgets:
        if row.sky == SKY_FOUR and row.method != METHOD_NONE and not row.monotonic and row.budget == BUDGET_H1:
            if row.method.startswith("sky"):
                continue
            lines.append(f"sigma-series {row.method} {_mhz(row.frequency_hz)} {row.note}")
    return tuple(lines)


def _sky_deltas(leaks: Sequence[LeakRow]) -> tuple[float, float]:
    """Relative horizon-shell gap between redundant calibration and epsilon = 0,
    and between epsilon = 0 and the reference source-flux error.
    """

    def horizon(method: str, frequency: float, sigma: float) -> float | None:
        for row in leaks:
            if (
                row.sky == SKY_FOUR
                and row.method == method
                and row.frequency_hz == frequency
                and row.sigma_m == sigma
            ):
                return row.ratio_horizon_shell
        return None

    eps0 = 0.0
    source = 0.0
    for frequency in clock_frequencies_hz():
        for sigma in SKY_SIGMAS:
            if sigma == 0.0:
                base = None
            else:
                base = horizon(METHOD_NONE, frequency, sigma)
            sky0 = horizon(_sky_method(0.0), frequency, sigma)
            if base is not None and sky0 is not None and sky0 > SLOPE_FLOOR:
                scale = max(abs(base), 1.0e-30)
                eps0 = max(eps0, abs(sky0 - base) / scale)
            if sky0 is None or sky0 <= SLOPE_FLOOR:
                continue
            value = horizon(_sky_method(SKY_EPSILON_REF), frequency, sigma)
            if value is None:
                continue
            source = max(source, abs(value - sky0) / sky0)
    return eps0, source


def _foreground_mismatches(leaks: Sequence[LeakRow], budgets: Sequence[BudgetView]) -> list[str]:
    if not WEDGE_CSV.is_file():
        return [f"missing {WEDGE_CSV}"]
    with WEDGE_CSV.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    produced: dict[tuple[str, str, str, str], str] = {}
    for row in leaks:
        if row.method != METHOD_NONE or row.sigma_m not in SIGMA_GRID:
            continue
        if row.sky == SKY_FOUR and row.leakage_proxy is not None:
            case = f"f={_mhz(row.frequency_hz)};sigma={_num(row.sigma_m)}"
            produced[("chromatic", "horizon_shell", case, "ratio")] = format_sci(row.ratio_horizon_shell)
            produced[("chromatic", "buffer_shell", case, "ratio")] = format_sci(row.ratio_buffer_shell)
            produced[("chromatic", "horizon_integrated", case, "ratio")] = format_sci(row.ratio_horizon_integrated or 0.0)
            produced[("chromatic", "all", case, "ratio")] = format_sci(row.ratio_chromatic or 0.0)
            produced[("chromatic", "proxy", case, "leakage")] = format_sci(row.leakage_proxy)
            produced[("chromatic", "epsilon", case, "epsilon_rms")] = format_sci(row.epsilon_rms)
        if row.sky in (SKY_ONE_NAME, SKY_MANY_NAME):
            case = f"sky={row.sky};f={_mhz(row.frequency_hz)};sigma={_num(row.sigma_m)}"
            produced[("control", "horizon_shell", case, "ratio")] = format_sci(row.ratio_horizon_shell)
            produced[("control", "buffer_shell", case, "ratio")] = format_sci(row.ratio_buffer_shell)
            produced[("control", "epsilon", case, "epsilon_rms")] = format_sci(row.epsilon_rms)
    for row in budgets:
        if row.method != METHOD_NONE:
            continue
        case = f"f={_mhz(row.frequency_hz)};budget={row.budget}"
        produced[("budget", row.budget, case, "sigma_m")] = _sigma_text(row)
        if row.sky == SKY_FOUR:
            waves = _num(row.sigma_over_lambda) if row.sigma_over_lambda is not None else row.status
            produced[("budget", row.budget, case, "sigma_over_lambda")] = waves
    mismatches = []
    chromatic_items = {"horizon_shell", "buffer_shell", "horizon_integrated", "all", "proxy", "epsilon"}
    control_items = {"horizon_shell", "buffer_shell", "epsilon"}
    for row in rows:
        record = row["record"]
        item = row["item"]
        quantity = row["quantity"]
        if record == "chromatic" and item in chromatic_items:
            key = (record, item, row["case"], quantity)
        elif record == "control" and item in control_items:
            key = (record, item, row["case"], quantity)
        elif record == "budget" and quantity in {"sigma_m", "sigma_over_lambda"} and (
            item.startswith("one_") or item.startswith("many_") or item.startswith("chromatic_")
        ):
            key = (record, item, row["case"], quantity)
        else:
            continue
        got = produced.get(key)
        if got is None:
            mismatches.append(f"missing {record} {row['case']} {item} {quantity}")
            continue
        if got != row["value"]:
            mismatches.append(f"{record} {row['case']} {item} {got} != {row['value']}")
    return mismatches


def _checks(study_bits: dict) -> tuple[Check, ...]:
    checks = []
    span = study_bits["true_span"]
    checks.append(Check(
        "true_gain_constant",
        span == 0.0,
        f"max true-gain span across the band is {format_sci(span)} (calculated)",
    ))
    roundtrip = study_bits["roundtrip"]
    checks.append(Check(
        "delay_roundtrip",
        roundtrip <= 1.0e-9,
        f"keeping every delay bin restores a probe to {format_sci(roundtrip)} (calculated)",
    ))
    poly_error = study_bits["poly_error"]
    checks.append(Check(
        "poly_line",
        poly_error <= 1.0e-8,
        f"order-1 fit reproduces a straight line to {format_sci(poly_error)} (calculated)",
    ))
    mismatches = study_bits["mismatches"]
    checks.append(Check(
        "unsmoothed_pr24",
        not mismatches,
        "unsmoothed rows match foreground_wedge_v1.csv"
        if not mismatches
        else mismatches[0],
    ))
    checks.append(Check(
        "bias_limit_fixed",
        BIAS_LIMIT == 0.01 and POWER_LIMIT == 0.20,
        f"bias <= {_num(BIAS_LIMIT)} and flat-signal fraction <= {_num(POWER_LIMIT)} (planning estimate)",
    ))
    slope_fail = study_bits["slope_fail"]
    checks.append(Check(
        "slope_window",
        not slope_fail,
        "four-source log-log slopes between 1e-8 m and 1e-6 m lie in "
        f"[{_num(SLOPE_LO)}, {_num(SLOPE_HI)}] when both ratios exceed {_num(SLOPE_FLOOR)} (calculated)"
        if not slope_fail
        else slope_fail[0],
    ))
    poly_lines = study_bits["poly_lines"]
    checks.append(Check(
        "poly_order_monotone",
        not poly_lines,
        "four-source horizon and buffer leakage are nondecreasing in polynomial order on the core sigmas (calculated)"
        if not poly_lines
        else poly_lines[0],
    ))
    delay_lines = study_bits["delay_lines"]
    delay_ok = delay_lines == DELAY_LEAK_PIN
    if delay_ok:
        delay_detail = f"{len(delay_lines)} delay-leakage decreases match the pinned rectangular-cut list (calculated)"
    else:
        extra = [line for line in delay_lines if line not in DELAY_LEAK_PIN]
        missing = [line for line in DELAY_LEAK_PIN if line not in delay_lines]
        delay_detail = (
            f"delay-leakage decreases differ from the pinned list ({len(extra)} new, {len(missing)} missing)"
        )
        if extra:
            delay_detail += ": " + extra[0]
        elif missing:
            delay_detail += ": missing " + missing[0]
    checks.append(Check(
        "delay_leak_pinned",
        delay_ok,
        delay_detail,
    ))
    retained_lines = study_bits["retained_lines"]
    checks.append(Check(
        "delay_retained_power",
        not retained_lines,
        "retained gain-error power of (residual - 1) is nondecreasing in tau_cut (calculated)"
        if not retained_lines
        else retained_lines[0],
    ))
    rank_ok = study_bits["sky_amp_rank"] == study_bits["n_core"] and study_bits["sky_phase_rank"] == study_bits["n_core"] - 1
    checks.append(Check(
        "sky_solver_rank",
        rank_ok,
        f"antenna-only amplitude rank {study_bits['sky_amp_rank']} of {study_bits['n_core']}, "
        f"phase rank {study_bits['sky_phase_rank']} (calculated). {GAUGE_REMOVED}",
    ))
    source_delta = study_bits["sky_source_delta"]
    checks.append(Check(
        "sky_source_epsilon",
        source_delta > 1.0e-3,
        f"source-flux epsilon {_num(SKY_EPSILON_REF)} moves the horizon-shell ratio by a relative {format_sci(source_delta)} (calculated)",
    ))
    wide_bh, mixed_nominal = study_bits["reviewer_cells"]
    reviewer_ok = wide_bh == "4.674e-6" and mixed_nominal == "6.273e-6"
    omit = ", ".join(f"{_num(sigma)} m" for sigma in _reviewer_omit_sigmas())
    checks.append(Check(
        "shell_window_review",
        reviewer_ok,
        "17 MHz degree-1 horizon SNR=1, with sigma samples "
        f"{omit} removed, is "
        f"{wide_bh} m at half-width {_num(SHELL_HALF_MID)} Mpc^-1 with the Blackman-Harris window and "
        f"{mixed_nominal} m at half-width {_num(SHELL_HALF)} Mpc^-1 with the mixed window (calculated). "
        "The headline keeps those samples.",
    ))
    shell_identity = study_bits["shell_identity"]
    checks.append(Check(
        "unsmoothed_shell_identity",
        not shell_identity,
        "unsmoothed half-width 0.05 Blackman-Harris grid cell matches the PR #24 allowance (calculated)"
        if not shell_identity
        else shell_identity[0],
    ))
    pair = study_bits["headline_pair_ratio"]
    pair_ok = pair is not None and pair <= HEADLINE_RATIO_BOUND
    if pair is None:
        pair_text = "censored"
    else:
        pair_text = format_sci(pair)
    checks.append(Check(
        "headline_frequency_ratio",
        pair_ok,
        "17 MHz to 27.315495 MHz degree-1 horizon SNR=1 conservative headline ratio "
        f"{pair_text} is at most {_num(HEADLINE_RATIO_BOUND)} (calculated). "
        "The bound is a planning threshold below 34 so the nominal discrepancy fails the check.",
    ))
    return tuple(checks)


def evaluate_study() -> Study:
    global _JOB
    ctx = _build_context()
    _JOB = ctx
    union = _sigma_union()
    shards = _balanced_shards(union, N_SHARDS, SKY_SIGMAS)
    keys = [
        (frequency, sky, shard)
        for frequency in clock_frequencies_hz()
        for sky in (SKY_FOUR, SKY_ONE_NAME, SKY_MANY_NAME)
        for shard in shards
    ]
    parts = _map_tasks(_worker, keys)
    leaks: list[LeakRow] = []
    grids: list[GridRatio] = []
    true_span = 0.0
    caches: dict[float, dict] = {frequency: {} for frequency in clock_frequencies_hz()}
    four_leaks: dict[float, list[LeakRow]] = {frequency: [] for frequency in clock_frequencies_hz()}
    for part in parts:
        leaks.extend(part["leaks"])
        grids.extend(part["grid"])
        true_span = max(true_span, part["true_span"])
        if part["sky"] == SKY_FOUR:
            caches[part["frequency"]].update(part["cache"])
            four_leaks[part["frequency"]].extend(part["leaks"])
    leaks.sort(key=lambda row: (row.frequency_hz, row.sky, row.sigma_m, row.method))
    headlines, grid_budgets = _assemble_sensitivity(grids)
    _JOB["cost_payload"] = {
        frequency: {
            "leaks": four_leaks[frequency],
            "cache": caches[frequency],
            "edges": _headline_edges(headlines, frequency),
        }
        for frequency in clock_frequencies_hz()
    }
    cost_parts = _map_tasks(_cost_worker, list(clock_frequencies_hz()))
    costs: list[CostRow] = []
    retained: list[RetainedRow] = []
    for part_costs, part_retained in cost_parts:
        costs.extend(part_costs)
        retained.extend(part_retained)
    costs.sort(key=lambda row: (row.frequency_hz, row.sigma_m, row.method))
    retained.sort(key=lambda row: (row.frequency_hz, row.sigma_m, row.factor))
    roundtrip = 0.0
    poly_error = 0.0
    for band in ctx["bands"].values():
        roundtrip = max(roundtrip, _roundtrip_error(band, ctx["cosines"], ctx["sines"]))
        poly_error = max(poly_error, _poly_probe(band))
    unsmoothed = _unsmoothed_budget_views(leaks)
    smooth_only = [row for row in leaks if row.method != METHOD_NONE]
    smooth_budgets = _smooth_budgets(smooth_only)
    budgets = unsmoothed + smooth_budgets
    headline_views = tuple(
        item.view
        for item in headlines
        if item.view.method != METHOD_NONE and not item.view.method.startswith("sky:")
    )
    achieve = _achieve(headline_views, costs)
    classes = _class_rows(achieve, budgets, headlines)
    slopes = _slope_rows(leaks)
    delay_lines, poly_lines = _shell_order_lines(leaks)
    retained_lines = _retained_drops(retained)
    exceptions = _exception_lines(leaks, budgets, slopes, delay_lines, poly_lines)
    eps0, source_delta = _sky_deltas(leaks)
    mismatches = _foreground_mismatches(leaks, budgets)
    placement = _read_placement_rows()
    re_place = _re_place_m(placement)
    dex_h, _dex_p = _dex_metres()
    sensitivity = None
    for row in placement:
        if row["record"] == "budget" and row["quantity"] == "sigma_m" and "snr_loss_10" in row["case"] and row["case"].startswith("f=50.000000;"):
            sensitivity = float(row["value"])
    if sensitivity is None:
        raise RuntimeError("50 MHz sensitivity allowance is missing from the placement CSV")
    slope_fail = [
        f"slope {sky} {_mhz(frequency)} {method} {slope:.4f}"
        for sky, frequency, _zero, method, slope in slopes
        if sky == SKY_FOUR and not (SLOPE_LO <= slope <= SLOPE_HI)
    ]
    bits = {
        "true_span": true_span,
        "roundtrip": roundtrip,
        "poly_error": poly_error,
        "mismatches": mismatches,
        "slope_fail": slope_fail,
        "poly_lines": poly_lines,
        "delay_lines": delay_lines,
        "retained_lines": retained_lines,
        "sky_amp_rank": ctx["sky_amp_rank"],
        "sky_phase_rank": ctx["sky_phase_rank"],
        "n_core": ctx["n_core"],
        "sky_source_delta": source_delta,
        "headline_pair_ratio": _pair_ratio(headlines, _poly_method(1), BUDGET_H1),
        "reviewer_cells": (
            _diagnostic_sigma(
                grids, _clock_mhz("17.000000"), _poly_method(1), SHELL_HALF_MID, WINDOW_BH,
            ),
            _diagnostic_sigma(
                grids, _clock_mhz("17.000000"), _poly_method(1), SHELL_HALF, WINDOW_MIXED,
            ),
        ),
        "shell_identity": _shell_identity(grid_budgets, unsmoothed),
    }
    checks = _checks(bits)
    return Study(
        leaks=tuple(leaks),
        costs=tuple(costs),
        budgets=budgets,
        delay_bins=_delay_table(ctx),
        achieve=achieve,
        classes=classes,
        checks=checks,
        exceptions=exceptions,
        slopes=slopes,
        tau_horizon_s=ctx["tau_horizon"],
        re_place_m=re_place,
        dex_horizontal_m=dex_h,
        sensitivity_50_m=sensitivity,
        true_gain_span=true_span,
        roundtrip_error=roundtrip,
        poly_error=poly_error,
        sky_eps0_delta=eps0,
        sky_source_delta=source_delta,
        sky_amp_rank=ctx["sky_amp_rank"],
        sky_phase_rank=ctx["sky_phase_rank"],
        n_core=ctx["n_core"],
        retained=tuple(retained),
        headlines=headlines,
        grid_budgets=grid_budgets,
    )


def _add(rows: list[tuple[str, ...]], record: str, item: str, case: str, quantity: str, value: str, unit: str, result_class: str) -> None:
    rows.append((record, item, case, quantity, value, unit, result_class))


def _sigma_text(view: BudgetView) -> str:
    if view.sigma_m is None:
        return view.status
    return _num(view.sigma_m)


def csv_rows(study: Study) -> tuple[tuple[str, ...], ...]:
    rows: list[tuple[str, ...]] = []
    _add(rows, "anchor", "bias_limit", "", "fraction", _num(BIAS_LIMIT), "1", RESULT_PLANNING)
    _add(rows, "anchor", "power_limit", "", "fraction", _num(POWER_LIMIT), "1", RESULT_PLANNING)
    _add(rows, "anchor", "slope_lo", "", "slope", _num(SLOPE_LO), "1", RESULT_PLANNING)
    _add(rows, "anchor", "slope_hi", "", "slope", _num(SLOPE_HI), "1", RESULT_PLANNING)
    _add(rows, "anchor", "slope_floor", "", "ratio", _num(SLOPE_FLOOR), "1", RESULT_PLANNING)
    _add(rows, "anchor", "horizon", "", "tau_s", format_sci(study.tau_horizon_s), "s", RESULT_CALCULATED)
    _add(rows, "anchor", "channels", "", "n_chan", str(N_CHAN), "1", RESULT_PLANNING)
    _add(rows, "anchor", "realizations", "", "n_real", str(N_REALIZATIONS), "1", RESULT_PLANNING)
    _add(rows, "anchor", "blackman_harris", "", "coefficients", " ".join(str(item) for item in BH_COEFFS), "1", RESULT_PLANNING)
    _add(rows, "anchor", "re_place", "", "sigma_m", _num(study.re_place_m), "m", RESULT_CALCULATED)
    _add(rows, "anchor", "dex", "", "sigma_m", _num(study.dex_horizontal_m), "m", RESULT_PUBLISHED)
    _add(rows, "anchor", "sensitivity_50", "", "sigma_m", _num(study.sensitivity_50_m), "m", RESULT_CALCULATED)
    _add(rows, "anchor", "dec009_low", "", "sigma_m", _num(DEC009_LOW_M), "m", RESULT_PLANNING)
    _add(rows, "anchor", "dec009_high", "", "sigma_m", _num(DEC009_HIGH_M), "m", RESULT_PLANNING)
    _add(rows, "anchor", "hera_low", "", "sigma_m", _num(HERA_LOW_M), "m", RESULT_PUBLISHED)
    _add(rows, "anchor", "hera_fiducial", "", "sigma_m", _num(HERA_MID_M), "m", RESULT_PUBLISHED)
    _add(rows, "anchor", "hera_high", "", "sigma_m", _num(HERA_HIGH_M), "m", RESULT_PUBLISHED)
    _add(rows, "anchor", "cost_place", "", "sigma_m", _num(COST_PLACE_M), "m", RESULT_PLANNING)
    _add(rows, "anchor", "sky_epsilon_ref", "", "epsilon", _num(SKY_EPSILON_REF), "1", RESULT_PLANNING)
    _add(rows, "anchor", "source_signs", "", "pattern", " ".join(_num(sign) for sign in SOURCE_SIGNS), "1", RESULT_PLANNING)
    _add(rows, "anchor", "shell_halves", "", "half_width", " ".join(_num(half) for half in SHELL_HALVES), "Mpc^-1", RESULT_PLANNING)
    _add(rows, "anchor", "mixed_window", "", "weights", f"{_num(MIXED_BH_WEIGHT)} {_num(MIXED_RECT_WEIGHT)}", "1", RESULT_PLANNING)
    _add(rows, "anchor", "mixed_window", "", "rms", format_sci(MIXED_RMS), "1", RESULT_CALCULATED)
    _add(rows, "anchor", "headline_ratio_bound", "", "ratio", _num(HEADLINE_RATIO_BOUND), "1", RESULT_PLANNING)
    for item in study.delay_bins:
        case = f"f={_mhz(item.frequency_hz)};factor={_num(item.factor)}"
        _add(rows, "delay_bin", _delay_method(item.factor), case, "signed_bins", " ".join(str(bin_index) for bin_index in item.signed_bins), "1", RESULT_CALCULATED)
        _add(rows, "delay_bin", _delay_method(item.factor), case, "n_kept", str(item.n_kept), "1", RESULT_CALCULATED)
        _add(rows, "delay_bin", _delay_method(item.factor), case, "noise_gain", format_sci(item.noise_gain), "1", RESULT_CALCULATED)
        _add(rows, "delay_bin", _delay_method(item.factor), case, "tau_cut_s", format_sci(item.tau_cut_s), "s", RESULT_CALCULATED)
        _add(rows, "delay_bin", _delay_method(item.factor), case, "identity", "yes" if item.identity else "no", "text", RESULT_CALCULATED)
    for order in POLY_ORDERS:
        noise = (order + 1) / N_CHAN
        _add(rows, "polynomial", _poly_method(order), f"order={order}", "n_coeff", str(order + 1), "1", RESULT_CALCULATED)
        _add(rows, "polynomial", _poly_method(order), f"order={order}", "noise_gain", format_sci(noise), "1", RESULT_CALCULATED)
    for row in study.leaks:
        if row.method == METHOD_NONE and row.sky == SKY_FOUR and row.sigma_m in SIGMA_GRID and row.leakage_proxy is not None:
            case = f"f={_mhz(row.frequency_hz)};sigma={_num(row.sigma_m)}"
            _add(rows, "chromatic", "horizon_shell", case, "ratio", format_sci(row.ratio_horizon_shell), "1", RESULT_CALCULATED)
            _add(rows, "chromatic", "buffer_shell", case, "ratio", format_sci(row.ratio_buffer_shell), "1", RESULT_CALCULATED)
            _add(rows, "chromatic", "horizon_integrated", case, "ratio", format_sci(row.ratio_horizon_integrated or 0.0), "1", RESULT_CALCULATED)
            _add(rows, "chromatic", "all", case, "ratio", format_sci(row.ratio_chromatic or 0.0), "1", RESULT_CALCULATED)
            _add(rows, "chromatic", "proxy", case, "leakage", format_sci(row.leakage_proxy), "1", RESULT_CALCULATED)
            _add(rows, "chromatic", "epsilon", case, "epsilon_rms", format_sci(row.epsilon_rms), "1", RESULT_CALCULATED)
        if row.method == METHOD_NONE and row.sky in (SKY_ONE_NAME, SKY_MANY_NAME) and row.sigma_m in SIGMA_GRID:
            case = f"sky={row.sky};f={_mhz(row.frequency_hz)};sigma={_num(row.sigma_m)}"
            _add(rows, "control", "horizon_shell", case, "ratio", format_sci(row.ratio_horizon_shell), "1", RESULT_CALCULATED)
            _add(rows, "control", "buffer_shell", case, "ratio", format_sci(row.ratio_buffer_shell), "1", RESULT_CALCULATED)
            _add(rows, "control", "epsilon", case, "epsilon_rms", format_sci(row.epsilon_rms), "1", RESULT_CALCULATED)
        case = f"sky={row.sky};f={_mhz(row.frequency_hz)};sigma={_num(row.sigma_m)};method={row.method}"
        _add(rows, "leak", row.method, case, "horizon_shell", format_sci(row.ratio_horizon_shell), "1", RESULT_CALCULATED)
        _add(rows, "leak", row.method, case, "buffer_shell", format_sci(row.ratio_buffer_shell), "1", RESULT_CALCULATED)
        _add(rows, "leak", row.method, case, "rms_gain", format_sci(row.rms_gain), "1", RESULT_CALCULATED)
    for row in study.budgets:
        if row.method == METHOD_NONE and row.sky == SKY_FOUR and not row.budget.startswith("one_") and not row.budget.startswith("many_"):
            case = f"f={_mhz(row.frequency_hz)};budget={row.budget}"
            _add(rows, "budget", row.budget, case, "status", row.status, "text", RESULT_CALCULATED)
            _add(rows, "budget", row.budget, case, "target", _num(row.target), "1", RESULT_PLANNING)
            _add(rows, "budget", row.budget, case, "sigma_m", _sigma_text(row), "m", RESULT_CALCULATED)
            if row.sigma_over_lambda is not None or row.status != "inside":
                waves = _num(row.sigma_over_lambda) if row.sigma_over_lambda is not None else row.status
                _add(rows, "budget", row.budget, case, "sigma_over_lambda", waves, "1", RESULT_CALCULATED)
        if row.method == METHOD_NONE and row.sky in (SKY_ONE_NAME, SKY_MANY_NAME):
            case = f"f={_mhz(row.frequency_hz)};budget={row.budget}"
            _add(rows, "budget", row.budget, case, "status", row.status, "text", RESULT_CALCULATED)
            _add(rows, "budget", row.budget, case, "target", _num(row.target), "1", RESULT_PLANNING)
            _add(rows, "budget", row.budget, case, "sigma_m", _sigma_text(row), "m", RESULT_CALCULATED)
        case = f"sky={row.sky};f={_mhz(row.frequency_hz)};method={row.method};budget={row.budget}"
        _add(rows, "smooth_budget", row.method, case, "status", row.status, "text", RESULT_CALCULATED)
        _add(rows, "smooth_budget", row.method, case, "sigma_m", _sigma_text(row), "m", RESULT_CALCULATED)
        _add(rows, "smooth_budget", row.method, case, "monotonic", "yes" if row.monotonic else "no", "text", RESULT_CALCULATED)
        _add(rows, "smooth_budget", row.method, case, "note", row.note, "text", RESULT_CALCULATED)
    for item in study.grid_budgets:
        view = item.view
        case = (
            f"f={_mhz(view.frequency_hz)};method={view.method};budget={view.budget};"
            f"half={_num(item.half_width)};window={item.window}"
        )
        _add(rows, "grid_budget", view.method, case, "status", view.status, "text", RESULT_CALCULATED)
        _add(rows, "grid_budget", view.method, case, "sigma_m", _sigma_text(view), "m", RESULT_CALCULATED)
    for item in study.headlines:
        view = item.view
        case = f"f={_mhz(view.frequency_hz)};method={view.method};budget={view.budget}"
        _add(rows, "headline", view.method, case, "status", view.status, "text", RESULT_CALCULATED)
        _add(rows, "headline", view.method, case, "sigma_m", _sigma_text(view), "m", RESULT_CALCULATED)
        _add(rows, "headline", view.method, case, "half_width", _num(item.half_width), "Mpc^-1", RESULT_PLANNING)
        _add(rows, "headline", view.method, case, "window", item.window, "text", RESULT_PLANNING)
        nominal = next(
            (
                row for row in study.budgets
                if row.sky == SKY_FOUR
                and row.frequency_hz == view.frequency_hz
                and row.method == view.method
                and row.budget == view.budget
            ),
            None,
        )
        if view.method == METHOD_NONE and nominal is not None and view.status == "inside" and nominal.status == "inside":
            if view.sigma_m is not None and nominal.sigma_m is not None and nominal.sigma_m > 0.0:
                _add(
                    rows, "headline", view.method, case, "ratio_to_pr24",
                    format_sci(view.sigma_m / nominal.sigma_m), "1", RESULT_CALCULATED,
                )
    for row in study.costs:
        case = f"sky={row.sky};f={_mhz(row.frequency_hz)};sigma={_num(row.sigma_m)};method={row.method}"
        _add(rows, "cost", row.method, case, "bias_abs", format_sci(row.bias_abs), "1", RESULT_PLANNING)
        _add(rows, "cost", row.method, case, "power_fraction", format_sci(row.power_fraction), "1", RESULT_PLANNING)
        _add(rows, "cost", row.method, case, "rms_gain", format_sci(row.rms_gain), "1", RESULT_CALCULATED)
        _add(rows, "cost", row.method, case, "kept_horizon", format_sci(row.kept_horizon), "1", RESULT_CALCULATED)
        _add(rows, "cost", row.method, case, "kept_buffer", format_sci(row.kept_buffer), "1", RESULT_CALCULATED)
        _add(rows, "cost", row.method, case, "noise_power", format_sci(row.noise_power), "1", RESULT_CALCULATED)
    for sky, frequency, _zero, method, slope in study.slopes:
        case = f"sky={sky};f={_mhz(frequency)};method={method}"
        _add(rows, "slope", method, case, "loglog_slope", f"{slope:.4f}", "1", RESULT_CALCULATED)
    for line in study.exceptions:
        _add(rows, "exception", "smoothing", "", "detail", line, "text", RESULT_CALCULATED)
    if not study.exceptions:
        _add(rows, "exception", "smoothing", "", "detail", "none", "text", RESULT_CALCULATED)
    _add(rows, "sky_model", "epsilon0", "", "relative_delta", format_sci(study.sky_eps0_delta), "1", RESULT_CALCULATED)
    _add(rows, "sky_model", "source_flux", "", "relative_delta", format_sci(study.sky_source_delta), "1", RESULT_CALCULATED)
    _add(rows, "sky_model", "gauge", "", "removed", GAUGE_REMOVED, "text", RESULT_CALCULATED)
    for row in study.retained:
        case = f"f={_mhz(row.frequency_hz)};sigma={_num(row.sigma_m)};factor={_num(row.factor)}"
        _add(rows, "retained", _delay_method(row.factor), case, "power", format_sci(row.power), "1", RESULT_CALCULATED)
    for row in study.achieve:
        case = f"f={_mhz(row.frequency_hz)};kind={row.kind};method={row.method}"
        _add(rows, "achieve", row.kind, case, "status", row.status, "text", RESULT_CALCULATED)
        sigma = _num(row.sigma_m) if row.sigma_m is not None else row.status
        _add(rows, "achieve", row.kind, case, "sigma_m", sigma, "m", RESULT_CALCULATED)
        bias = format_sci(row.bias_abs) if row.bias_abs is not None else "none"
        power = format_sci(row.power_fraction) if row.power_fraction is not None else "none"
        _add(rows, "achieve", row.kind, case, "bias_abs", bias, "1", RESULT_PLANNING)
        _add(rows, "achieve", row.kind, case, "power_fraction", power, "1", RESULT_PLANNING)
        _add(rows, "achieve", row.kind, case, "within_limit", "yes" if row.within_limit else "no", "text", RESULT_PLANNING)
    for row in study.classes:
        _add(rows, "summary", row.mode, "", "class", row.classification, "text", RESULT_PLANNING)
        _add(rows, "summary", row.mode, "", "threshold", row.threshold, "text", RESULT_CALCULATED)
    for item in study.checks:
        _add(rows, "check", item.name, "", "status", "pass" if item.passed else "fail", "text", RESULT_CALCULATED)
        _add(rows, "check", item.name, "", "detail", item.detail, "text", RESULT_CALCULATED)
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


def _cell(value: str) -> str:
    return value.replace("\\", "\\\\").replace("|", "\\|")


def _md_row(cells: Sequence[str]) -> str:
    return "| " + " | ".join(_cell(cell) for cell in cells) + " |"


def _table(headers: Sequence[str], body: Sequence[Sequence[str]]) -> str:
    lines = [_md_row(headers), _md_row(["---"] * len(headers))]
    lines.extend(_md_row(row) for row in body)
    return "\n".join(lines)


def _budget_lookup(study: Study, sky: str, method: str, frequency: float, name: str) -> BudgetView:
    return next(
        row for row in study.budgets
        if row.sky == sky and row.method == method and row.frequency_hz == frequency and row.budget == name
    )


def _estimation_gain(study: Study, frequency: float, method: str) -> float:
    """Mean leverage of the smoother for independent per-channel gain noise."""

    if method == METHOD_NONE or method.startswith("sky:"):
        return 1.0
    if method.startswith("poly:"):
        return (int(method.split(":", 1)[1]) + 1) / N_CHAN
    if method.startswith("delay:"):
        factor = float(method.split(":", 1)[1])
        return next(
            item.noise_gain
            for item in study.delay_bins
            if item.frequency_hz == frequency and math.isclose(item.factor, factor, rel_tol=0.0, abs_tol=0.0)
        )
    return 1.0


def _cost_metrics(study: Study, frequency: float, method: str, sigma: float) -> tuple[str, ...] | None:
    row = next(
        (
            item for item in study.costs
            if item.frequency_hz == frequency
            and item.method == method
            and math.isclose(item.sigma_m, sigma, rel_tol=0.0, abs_tol=0.0)
        ),
        None,
    )
    if row is None:
        return None
    unsmoothed = next(
        (
            item for item in study.costs
            if item.frequency_hz == frequency
            and item.method == METHOD_NONE
            and math.isclose(item.sigma_m, sigma, rel_tol=0.0, abs_tol=0.0)
        ),
        None,
    )
    rms_ratio = row.rms_gain / unsmoothed.rms_gain if unsmoothed is not None and unsmoothed.rms_gain else 0.0
    kept_h = row.kept_horizon / unsmoothed.kept_horizon if unsmoothed is not None and unsmoothed.kept_horizon else 0.0
    kept_b = row.kept_buffer / unsmoothed.kept_buffer if unsmoothed is not None and unsmoothed.kept_buffer else 0.0
    shown_noise = format_sci(row.noise_power)
    return (
        format_sci(row.rms_gain),
        format_sci(rms_ratio),
        format_sci(kept_h),
        format_sci(kept_b),
        format_sci(row.bias_abs),
        format_sci(row.power_fraction),
        shown_noise,
        format_sci(_estimation_gain(study, frequency, method)),
        "yes" if float(shown_noise) > 1.0 else "no",
    )


def _headline_views(study: Study, method: str, budget: str) -> list[BudgetView]:
    views = []
    for frequency in clock_frequencies_hz():
        item = _headline_for(study.headlines, frequency, method, budget)
        if item is None:
            raise RuntimeError(f"missing headline {_mhz(frequency)} {method} {budget}")
        views.append(item.view)
    return views


def _spread_sentence(title: str, views: Sequence[BudgetView]) -> str:
    parts = []
    finite = []
    for frequency, view in zip(clock_frequencies_hz(), views):
        if view.status == "inside" and view.sigma_m is not None and view.sigma_m > 0.0:
            finite.append(view.sigma_m)
            parts.append(f"{_mhz(frequency)} MHz {_num(view.sigma_m)} m")
        else:
            parts.append(f"{_mhz(frequency)} MHz {view.status}")
    listed = "; ".join(parts)
    if len(finite) == len(views) and finite:
        return (
            f"The {title} cross-frequency spread, maximum divided by minimum, is "
            f"{format_sci(max(finite) / min(finite))} (calculated): {listed}."
        )
    return (
        f"The {title} has no finite cross-frequency spread because a frequency is censored "
        f"(calculated): {listed}."
    )


def _view_pair_ratio(left: BudgetView, right: BudgetView) -> float | None:
    if left.status != "inside" or right.status != "inside":
        return None
    if left.sigma_m is None or right.sigma_m is None or left.sigma_m <= 0.0 or right.sigma_m <= 0.0:
        return None
    return max(left.sigma_m, right.sigma_m) / min(left.sigma_m, right.sigma_m)


def _best_family(study: Study, frequency: float, budget: str, methods: Sequence[str]) -> BudgetView | None:
    ranked = []
    for method in methods:
        item = _headline_for(study.headlines, frequency, method, budget)
        if item is None:
            continue
        view = item.view
        bias, power = _cost_at(study.costs, frequency, method, (view.lo_sigma_m, view.hi_sigma_m))
        within = (
            view.status != "below"
            and bias is not None
            and power is not None
            and bias <= BIAS_LIMIT
            and power <= POWER_LIMIT
        )
        ranked.append((view, bias, power, within))
    feasible = [row for row in ranked if row[3]]
    if not feasible:
        return None
    return _pick_allowance(feasible)[0]


def _blank_view(frequency: float, method: str, budget: str) -> BudgetView:
    return BudgetView(
        SKY_FOUR, frequency, method, budget, 1.0, "none", None, None, None, None, True, "no feasible setting",
    )


def _append_sensitivity(lines: list[str], study: Study) -> None:
    labels = (
        (BUDGET_H1, "horizon SNR=1"),
        (BUDGET_H5, "horizon SNR=5"),
        (BUDGET_B1, "buffer SNR=1"),
        (BUDGET_B5, "buffer SNR=5"),
    )
    methods = [_delay_method(factor) for factor in DELAY_FACTORS] + [_poly_method(order) for order in POLY_ORDERS]
    delay_methods = [_delay_method(factor) for factor in DELAY_FACTORS]
    poly_methods = [_poly_method(order) for order in POLY_ORDERS]
    cells = {}
    for item in study.grid_budgets:
        view = item.view
        cells[(view.frequency_hz, view.method, view.budget, _num(item.half_width), item.window)] = item
    lines.append("## Conservative allowances")
    lines.append("")
    lines.append(
        "The headline allowance is the minimum across six combinations of shell half-width and delay window (calculated). "
        f"The half-widths are {_num(SHELL_HALVES[0])}, {_num(SHELL_HALVES[1])}, and {_num(SHELL_HALVES[2])} Mpc^-1 "
        "(planning estimate). "
        "The windows are the RMS-normalized Blackman-Harris window and a mixed window. "
        f"The mixed window is {_num(MIXED_BH_WEIGHT)} times that window plus {_num(MIXED_RECT_WEIGHT)}, "
        "and that sum is RMS-normalized again by the same rule (planning estimate). "
        "A below-grid cell is more restrictive than any finite allowance. "
        "An above-grid cell is less restrictive. "
        "Equal allowances keep the first grid point: half-width order "
        f"{_num(SHELL_HALVES[0])}, {_num(SHELL_HALVES[1])}, {_num(SHELL_HALVES[2])}, "
        "and within a half-width the Blackman-Harris window before the mixed window. "
        "The allowance is not extrapolated. "
        f"The cost limits, bias at most {_num(BIAS_LIMIT)} and flat-signal fraction at most {_num(POWER_LIMIT)}, "
        "were fixed before the sweep (planning estimates). "
        "The grid is a robustness rule applied to the same delay-filter and polynomial candidates. "
        "It is not the original pre-registration and it changes no decision."
    )
    lines.append("")
    freq17 = _clock_mhz("17.000000")
    freq27 = _clock_mhz("27.315495")
    wide_cell = cells[(freq17, _poly_method(1), BUDGET_H1, _num(SHELL_HALF_MID), WINDOW_BH)]
    mixed_cell = cells[(freq17, _poly_method(1), BUDGET_H1, _num(SHELL_HALF), WINDOW_MIXED)]
    lines.append(
        f"At 17 MHz, degree 1, horizon SNR=1, half-width {_num(SHELL_HALF_MID)} Mpc^-1 with the Blackman-Harris window "
        f"gives {_allow_text(wide_cell.view)} (calculated). "
        f"Half-width {_num(SHELL_HALF)} Mpc^-1 with the mixed window gives {_allow_text(mixed_cell.view)} (calculated). "
        "Both cells use the full smoother sigma grid, including the sample between "
        f"{_num(1.0e-6)} m and {_num(1.0e-5)} m. "
        "Removing that interior sample is the reviewer diagnostic, recorded by shell_window_review. "
        "That diagnostic is not the headline."
    )
    lines.append("")
    family_body = []
    for frequency in clock_frequencies_hz():
        for name, label in labels:
            unsmoothed = _headline_for(study.headlines, frequency, METHOD_NONE, name)
            delay = _best_family(study, frequency, name, delay_methods)
            poly = _best_family(study, frequency, name, poly_methods)
            if unsmoothed is None:
                raise RuntimeError("missing unsmoothed headline")
            family_body.append((
                _mhz(frequency),
                label,
                _allow_text(unsmoothed.view),
                f"{_num(unsmoothed.half_width)} {unsmoothed.window}",
                "none" if delay is None else delay.method,
                "none" if delay is None else _allow_text(delay),
                "none" if poly is None else poly.method,
                "none" if poly is None else _allow_text(poly),
            ))
    lines.append(_table(
        (
            "Frequency (MHz)",
            "Budget",
            "Unsmoothed",
            "Unsmoothed limiting point",
            "Best delay",
            "Best delay allowance",
            "Best polynomial",
            "Best polynomial allowance",
        ),
        family_body,
    ))
    lines.append("")
    lines.append(
        "Best delay and best polynomial are the largest conservative allowances inside each family "
        f"whose bias is at most {_num(BIAS_LIMIT)} and whose flat-signal fraction is at most {_num(POWER_LIMIT)} "
        "(planning estimates). A below-grid headline is ineligible. "
        "The overall best realistic choice, reported under Achievability, is the larger of those two families "
        "under the same cost limits."
    )
    lines.append("")
    nominal_poly = [
        _budget_lookup(study, SKY_FOUR, _poly_method(1), frequency, BUDGET_H1)
        for frequency in clock_frequencies_hz()
    ]
    lines.append(_spread_sentence(
        "nominal degree-1 horizon SNR=1 allowance (half-width 0.05, Blackman-Harris)",
        nominal_poly,
    ))
    lines.append(_spread_sentence(
        "conservative degree-1 horizon SNR=1 allowance",
        _headline_views(study, _poly_method(1), BUDGET_H1),
    ))
    nominal_unsmoothed = [
        _budget_lookup(study, SKY_FOUR, METHOD_NONE, frequency, BUDGET_H1)
        for frequency in clock_frequencies_hz()
    ]
    lines.append(_spread_sentence(
        "nominal unsmoothed horizon SNR=1 allowance (half-width 0.05, Blackman-Harris)",
        nominal_unsmoothed,
    ))
    lines.append(_spread_sentence(
        "conservative unsmoothed horizon SNR=1 allowance",
        _headline_views(study, METHOD_NONE, BUDGET_H1),
    ))
    nominal_pair = _view_pair_ratio(
        _budget_lookup(study, SKY_FOUR, _poly_method(1), freq17, BUDGET_H1),
        _budget_lookup(study, SKY_FOUR, _poly_method(1), freq27, BUDGET_H1),
    )
    pair = _pair_ratio(study.headlines, _poly_method(1), BUDGET_H1)
    nominal_pair_text = "censored" if nominal_pair is None else format_sci(nominal_pair)
    pair_text = "censored" if pair is None else format_sci(pair)
    lines.append(
        "The ratio of the 17 MHz and 27.315495 MHz degree-1 horizon SNR=1 allowances, larger divided by smaller, "
        f"is {pair_text} for the conservative headlines and {nominal_pair_text} for the nominal "
        "half-width 0.05 Blackman-Harris reference (calculated). "
        f"The documented bound is {_num(HEADLINE_RATIO_BOUND)} (planning estimate). "
        "The bound sits above the corrected ratio and below the nominal ratio, "
        "so a return to that nominal discrepancy fails the check."
    )
    lines.append("")
    for name, label in labels:
        selected = []
        for frequency in clock_frequencies_hz():
            row = next(
                item for item in study.achieve
                if item.frequency_hz == frequency and item.kind == {
                    BUDGET_H1: "best_realistic",
                    BUDGET_H5: "best_horizon_snr5",
                    BUDGET_B1: "best_buffer_snr1",
                    BUDGET_B5: "best_buffer_snr5",
                }[name]
            )
            selected.append(BudgetView(
                SKY_FOUR, frequency, row.method, name, 1.0, row.status, row.sigma_m, None, None, None, True, "",
            ))
        lines.append(_spread_sentence(f"best-realistic {label} allowance", selected))
        delay_selected = []
        poly_selected = []
        for frequency in clock_frequencies_hz():
            delay = _best_family(study, frequency, name, delay_methods)
            poly = _best_family(study, frequency, name, poly_methods)
            delay_selected.append(delay if delay is not None else _blank_view(frequency, "none", name))
            poly_selected.append(poly if poly is not None else _blank_view(frequency, "none", name))
        lines.append(_spread_sentence(f"best-delay {label} allowance", delay_selected))
        lines.append(_spread_sentence(f"best-polynomial {label} allowance", poly_selected))
    lines.append("")
    lines.append("## Shell and window sensitivity")
    lines.append("")
    lines.append(
        "Each cell is the calculated allowance at that half-width and window. "
        "Half-widths and windows are planning estimates. "
        "The conservative minimum is the headline. "
        "Delay filters that keep every bin copy the unsmoothed sensitivity totals. "
        "For unsmoothed rows, and for those identity filters, the half-width "
        f"{_num(SHELL_HALF)} Blackman-Harris cell uses the exact foreground-wedge shell sum. "
        "Control skies are not on this grid."
    )
    lines.append("")
    headers = ["Frequency (MHz)", "Method", "Budget"]
    for half in SHELL_HALVES:
        for window in SENSITIVITY_WINDOWS:
            short = "BH" if window == WINDOW_BH else "mixed"
            headers.append(f"{_num(half)} {short}")
    headers.extend(["Conservative minimum", "Limiting grid point"])
    body = []
    for frequency in clock_frequencies_hz():
        for method in methods:
            for name, label in labels:
                headline = _headline_for(study.headlines, frequency, method, name)
                if headline is None:
                    raise RuntimeError(f"missing headline {method} {name}")
                row = [_mhz(frequency), method, label]
                for half in SHELL_HALVES:
                    for window in SENSITIVITY_WINDOWS:
                        cell = cells[(frequency, method, name, _num(half), window)]
                        row.append(_allow_text(cell.view))
                row.append(_allow_text(headline.view))
                row.append(f"{_num(headline.half_width)} {headline.window}")
                body.append(tuple(row))
    lines.append(_table(tuple(headers), body))
    lines.append("")
    lines.append("## Unsmoothed shell sensitivity")
    lines.append("")
    lines.append(
        "The unsmoothed allowance on the same six-point grid (calculated). "
        "The ratio is the conservative allowance divided by the original PR #24 allowance. "
        "A ratio below 1 means the conservative shell is tighter than the published foreground-wedge value. "
        "Any material shift will be carried into the Phase-1 rollup later. "
        "This study does not edit the foreground-wedge results."
    )
    lines.append("")
    unsmoothed_headers = ["Frequency (MHz)", "Budget"]
    for half in SHELL_HALVES:
        for window in SENSITIVITY_WINDOWS:
            short = "BH" if window == WINDOW_BH else "mixed"
            unsmoothed_headers.append(f"{_num(half)} {short}")
    unsmoothed_headers.extend(["Conservative minimum", "Limiting grid point", "Conservative / PR #24"])
    unsmoothed_body = []
    for frequency in clock_frequencies_hz():
        for name, label in labels:
            headline = _headline_for(study.headlines, frequency, METHOD_NONE, name)
            nominal = _budget_lookup(study, SKY_FOUR, METHOD_NONE, frequency, name)
            if headline is None:
                raise RuntimeError("missing unsmoothed headline")
            row = [_mhz(frequency), label]
            for half in SHELL_HALVES:
                for window in SENSITIVITY_WINDOWS:
                    cell = cells[(frequency, METHOD_NONE, name, _num(half), window)]
                    row.append(_allow_text(cell.view))
            row.append(_allow_text(headline.view))
            row.append(f"{_num(headline.half_width)} {headline.window}")
            if (
                headline.view.status == "inside"
                and nominal.status == "inside"
                and headline.view.sigma_m is not None
                and nominal.sigma_m is not None
                and nominal.sigma_m > 0.0
            ):
                row.append(format_sci(headline.view.sigma_m / nominal.sigma_m))
            else:
                row.append("censored")
            unsmoothed_body.append(tuple(row))
    lines.append(_table(tuple(unsmoothed_headers), unsmoothed_body))
    lines.append("")


def render_markdown(study: Study) -> str:
    lines = [
        "# Calibration smoothing and the chromatic leakage tolerance (v1)",
        "",
        "Calculated quantities use `sim.cal_smoothing`. "
        "The unsmoothed rows reproduce `sim.foreground_wedge`. "
        "No quantity in this file is a measurement of a placed antenna. "
        "This study changes no decision. It closes no issue. "
        "DEC-001 through DEC-010 stay as adopted. "
        "Issue #11 and issue #13 remain open.",
        "",
        "## Delay bins and noise gain",
        "",
        (
            f"The horizon delay of the longest core baseline is {format_sci(study.tau_horizon_s)} s "
            f"(calculated). A delay filter keeps DFT bins with absolute delay at or below the listed multiple of that horizon. "
            "The noise gain is the number of kept bins divided by 21, the ratio to an unsmoothed per-channel solution "
            "(calculated property of the smoother; the sweep is noiseless). "
            "A polynomial of degree n has noise gain (n+1)/21 (calculated)."
        ),
        "",
    ]
    delay_body = []
    for row in study.delay_bins:
        delay_body.append((
            _mhz(row.frequency_hz),
            _num(row.factor),
            " ".join(str(item) for item in row.signed_bins),
            str(row.n_kept),
            format_sci(row.noise_gain),
            "yes" if row.identity else "no",
        ))
    lines.append(_table(
        ("Frequency (MHz)", "Factor", "Signed bins", "Kept", "Noise gain", "Identity"),
        delay_body,
    ))
    lines.append("")
    poly_body = [(str(order), str(order + 1), format_sci((order + 1) / N_CHAN)) for order in POLY_ORDERS]
    lines.append(_table(("Degree", "Coefficients", "Noise gain"), poly_body))
    lines.append("")
    _append_sensitivity(lines, study)
    lines.append("## Nominal unsmoothed allowances (half-width 0.05, Blackman-Harris)")
    lines.append("")
    lines.append(
        "These allowances use only the original foreground-wedge sigma grid. "
        "They are the PR #24 chromatic budgets (calculated). "
        "This table is the nominal reference at half-width 0.05 Mpc^-1 with the Blackman-Harris window. "
        "It is not the headline."
    )
    lines.append("")
    budget_body = []
    for frequency in clock_frequencies_hz():
        for sky, method in ((SKY_ONE_NAME, METHOD_NONE), (SKY_FOUR, METHOD_NONE), (SKY_MANY_NAME, METHOD_NONE)):
            for name, label in (
                (BUDGET_H1, "horizon SNR=1"),
                (BUDGET_H5, "horizon SNR=5"),
                (BUDGET_B1, "buffer SNR=1"),
                (BUDGET_B5, "buffer SNR=5"),
            ):
                row = _budget_lookup(study, sky, method, frequency, name if sky == SKY_FOUR else f"{sky}_{name}")
                budget_body.append((
                    _mhz(frequency), sky, label, row.status, _allow_text(row),
                ))
    lines.append(_table(("Frequency (MHz)", "Sky", "Budget", "Status", "Allowable sigma_u"), budget_body))
    lines.append("")
    lines.append("## Nominal smoothed allowances (half-width 0.05, Blackman-Harris)")
    lines.append("")
    lines.append(
        "Nominal reference at half-width 0.05 Mpc^-1 with the Blackman-Harris window, "
        "four-source budget sky (calculated). "
        "The headline is the conservative minimum in the sensitivity table above. "
        "Status above means the ratio stays under the target through the largest computed sigma, "
        f"{_num(SIGMA_FINE[-1])} m. Status below means the ratio already exceeds the target at the smallest computed sigma. "
        "The allowance is not extrapolated past the grid. "
        "A non-monotonic sigma series uses the first upward crossing."
    )
    lines.append("")
    smooth_body = []
    methods = [_delay_method(factor) for factor in DELAY_FACTORS] + [_poly_method(order) for order in POLY_ORDERS]
    for frequency in clock_frequencies_hz():
        for method in methods:
            for name, label in (
                (BUDGET_H1, "horizon SNR=1"),
                (BUDGET_H5, "horizon SNR=5"),
                (BUDGET_B1, "buffer SNR=1"),
                (BUDGET_B5, "buffer SNR=5"),
            ):
                row = _budget_lookup(study, SKY_FOUR, method, frequency, name)
                smooth_body.append((
                    _mhz(frequency),
                    method,
                    label,
                    row.status,
                    _allow_text(row),
                    "yes" if row.monotonic else "no",
                ))
    lines.append(_table(
        ("Frequency (MHz)", "Method", "Budget", "Status", "Allowable sigma_u", "Monotone in sigma"),
        smooth_body,
    ))
    lines.append("")
    lines.append(
        "Control skies use the same smoothers. "
        "Their horizon SNR=1 allowances are calculated. "
        "They do not set the best-realistic choice."
    )
    lines.append("")
    control_body = []
    for frequency in clock_frequencies_hz():
        for sky in (SKY_ONE_NAME, SKY_MANY_NAME):
            for method in methods:
                row = _budget_lookup(study, sky, method, frequency, BUDGET_H1)
                control_body.append((
                    _mhz(frequency),
                    sky,
                    method,
                    row.status,
                    _allow_text(row),
                    "yes" if row.monotonic else "no",
                ))
    lines.append(_table(
        ("Frequency (MHz)", "Sky", "Method", "Status", "Horizon SNR=1 sigma_u", "Monotone in sigma"),
        control_body,
    ))
    lines.append("")
    lines.append("## Cost")
    lines.append("")
    lines.append(
        f"The summary sigma is {_num(COST_PLACE_M)} m, the nearest computed smoother-grid point to 0.05 m "
        "(planning-estimate comparison point). "
        "RMS gain is the root mean square of |residual - 1| over antennas, channels, and realizations (calculated). "
        "Kept horizon and kept buffer are the mean delay power of (residual - 1) on bins with delay at or below the core horizon, "
        "and at or below the horizon plus the published buffer converted to delay, divided by the same power of the unsmoothed residual (calculated). "
        "Bias is the mean absolute fractional departure of the band-averaged gain-product amplitude from 1 (planning estimate). "
        "The flat-signal fraction is the share of that gain product's delay power beyond the core horizon (planning estimate). "
        "Mean |m|^2 is the mean squared gain-product amplitude. It is the first-order factor by which a residual gain multiplies visibility noise power (calculated). "
        "Values above 1 mean that factor increases the noise. "
        "Estimation noise gain is the smoother's mean leverage for independent per-channel gain noise, "
        "kept bins over 21 or (degree+1)/21 (calculated property; the sweep is noiseless). "
        "A value below 1 is a reduction of gain-estimation noise. "
        "Smoothing is applied to the gain solutions, not to the visibilities. "
        "The redundant solve can absorb a spectrally structured piece of the sky into the gains. "
        "This sweep does not draw a 21 cm sky, so that absorption is not quantified. "
        "The flat-signal numbers estimate only the multiplicative effect of the smoothed residual. "
        f"The pre-registered cost limit is bias <= {_num(BIAS_LIMIT)} and flat-signal fraction <= {_num(POWER_LIMIT)}."
    )
    lines.append("")
    cost_body = []
    noise_up = []
    for frequency in clock_frequencies_hz():
        for method in [METHOD_NONE] + methods:
            metrics = _cost_metrics(study, frequency, method, COST_PLACE_M)
            if metrics is None:
                continue
            cost_body.append((_mhz(frequency), method, *metrics))
            if metrics[-1] == "yes":
                noise_up.append(f"{_mhz(frequency)} MHz {method}")
    lines.append(_table(
        (
            "Frequency (MHz)",
            "Method",
            "RMS |r-1|",
            "RMS / unsmoothed",
            "Kept horizon / unsmoothed",
            "Kept buffer / unsmoothed",
            "Bias",
            "Power beyond horizon",
            "Mean |m|^2",
            "Estimation noise gain",
            "|m|^2 increases noise",
        ),
        cost_body,
    ))
    lines.append("")
    if noise_up:
        lines.append(
            f"At {_num(COST_PLACE_M)} m, mean |m|^2 exceeds 1, so the residual gain increases visibility noise, for: "
            + "; ".join(noise_up)
            + "."
        )
    else:
        lines.append(
            f"At {_num(COST_PLACE_M)} m, mean |m|^2 rounds to 1.000 at four significant figures for every listed method. "
            "At that precision the residual gain does not increase visibility noise. "
            "The estimation noise gain is separate. A value below 1 reduces gain-estimation noise. It is not multiplied by |m|^2."
        )
    lines.append("")
    lines.append(
        "The selected-allowance table uses each bracketing grid endpoint of the conservative best-realistic horizon SNR=1 choice. "
        "Those endpoints belong to the limiting shell and window. "
        "The selection itself takes the greater bias and the greater flat-signal fraction of those two endpoints (planning estimate). "
        "Kept-mode ratios compare the smoothed residual with the unsmoothed residual at the same sigma_u (calculated)."
    )
    lines.append("")
    allowance_body = []
    allowance_noise = []
    for frequency in clock_frequencies_hz():
        best = next(row for row in study.achieve if row.frequency_hz == frequency and row.kind == "best_realistic")
        if best.method == "none":
            continue
        chosen = _headline_for(study.headlines, frequency, best.method, BUDGET_H1)
        if chosen is None:
            raise RuntimeError(f"missing headline for {best.method}")
        view = chosen.view
        edges = []
        for edge in (view.lo_sigma_m, view.hi_sigma_m):
            if edge is not None and edge not in edges:
                edges.append(edge)
        for edge in edges:
            metrics = _cost_metrics(study, frequency, best.method, edge)
            if metrics is None:
                continue
            allowance_body.append((_mhz(frequency), best.method, _num(edge), *metrics))
            if metrics[-1] == "yes":
                allowance_noise.append(f"{_mhz(frequency)} MHz {best.method} at {_num(edge)} m")
    lines.append(_table(
        (
            "Frequency (MHz)",
            "Method",
            "sigma_u (m)",
            "RMS |r-1|",
            "RMS / unsmoothed",
            "Kept horizon / unsmoothed",
            "Kept buffer / unsmoothed",
            "Bias",
            "Power beyond horizon",
            "Mean |m|^2",
            "Estimation noise gain",
            "|m|^2 increases noise",
        ),
        allowance_body,
    ))
    lines.append("")
    if allowance_noise:
        lines.append(
            "At a selected-allowance endpoint, mean |m|^2 exceeds 1 for: " + "; ".join(allowance_noise) + "."
        )
    else:
        lines.append(
            "At the selected-allowance endpoints, mean |m|^2 rounds to 1.000 at four significant figures. "
            "At that precision the residual gain does not increase visibility noise. "
            "The estimation noise gain is the smoother's reduction of gain-estimation variance and is not multiplied by |m|^2."
        )
    lines.append("")
    lines.append("## Sky-model calibration")
    lines.append("")
    lines.append(
        "The solve fits only antenna log-amplitudes and phases. "
        "log|V_obs / V_model| = eta_i + eta_j and arg(V_obs / V_model) = phi_i - phi_j. "
        "There is no free amplitude or phase for the 38 redundant groups. "
        f"{GAUGE_REMOVED} "
        "V_model is the four-source sky at the nominal positions. "
        "Each source flux is multiplied by (1 + epsilon s_k) with the fixed signs +1, -1, +1, -1 (planning-estimate sweep). "
        "A common flux scale is not used. "
        f"At shared positive sigmas, where the epsilon = 0 horizon-shell ratio exceeds {_num(SLOPE_FLOOR)}, "
        f"that solve differs from redundant calibration by at most a relative {format_sci(study.sky_eps0_delta)} (calculated). "
        f"On those same points, epsilon = {_num(SKY_EPSILON_REF)} changes the epsilon = 0 ratio by at most a relative {format_sci(study.sky_source_delta)} (calculated). "
        "That relative change is largest at small sigma_u, where the flux error dominates placement error. "
        "Sigma = 0 is left out of the relative comparison when the epsilon = 0 ratio is at or below the floor. "
        "Sigma = 0 is the model-error floor with no placement error. "
        "If that horizon-shell ratio already exceeds 1, the catalogue error alone misses the horizon SNR=1 target and the placement allowance is below the computed grid. "
        "The positive sky-model sigmas are 1e-8, 1e-6, 1e-4, 1e-2, and 1 m. "
        "Allowances interpolate only those positive points and are not extrapolated."
    )
    lines.append("")
    sky_leak = []
    for frequency in clock_frequencies_hz():
        for epsilon in SKY_EPSILONS:
            method = _sky_method(epsilon)
            for sigma in SKY_SIGMAS:
                match = [
                    row for row in study.leaks
                    if row.sky == SKY_FOUR
                    and row.frequency_hz == frequency
                    and row.method == method
                    and math.isclose(row.sigma_m, sigma, rel_tol=0.0, abs_tol=0.0)
                ]
                if not match:
                    continue
                row = match[0]
                sky_leak.append((
                    _mhz(frequency),
                    _num(epsilon),
                    _num(sigma),
                    format_sci(row.ratio_horizon_shell),
                    format_sci(row.ratio_buffer_shell),
                ))
    lines.append(_table(
        ("Frequency (MHz)", "Epsilon", "sigma_u (m)", "Horizon shell ratio", "Buffer shell ratio"),
        sky_leak,
    ))
    lines.append("")
    sky_allow = []
    for frequency in clock_frequencies_hz():
        for epsilon in SKY_EPSILONS:
            method = _sky_method(epsilon)
            cells = [_mhz(frequency), _num(epsilon)]
            for name in (BUDGET_H1, BUDGET_H5, BUDGET_B1, BUDGET_B5):
                row = _budget_lookup(study, SKY_FOUR, method, frequency, name)
                cells.append(f"{row.status} {_allow_text(row)}")
            sky_allow.append(tuple(cells))
    lines.append(
        "The sky-model ratio table and the allowance table below use the nominal half-width "
        f"{_num(SHELL_HALF)} Mpc^-1 Blackman-Harris shell (calculated). "
        "They are not the headline. "
        "Epsilon = 0 is also evaluated on the conservative grid. That value is the survey ceiling."
    )
    lines.append("")
    lines.append(_table(
        (
            "Frequency (MHz)",
            "Epsilon",
            "Horizon SNR=1",
            "Horizon SNR=5",
            "Buffer SNR=1",
            "Buffer SNR=5",
        ),
        sky_allow,
    ))
    lines.append("")
    lines.append("## Achievability")
    lines.append("")
    lines.append(
        "Best realistic uses the pre-registered cost limits on the conservative allowance: delay or polynomial only, "
        "four-source leakage at most the named target, "
        f"bias at most {_num(BIAS_LIMIT)}, and flat-signal power beyond the horizon at most {_num(POWER_LIMIT)} (planning estimates). "
        "The allowance in that rule is the minimum over the six-point shell and window grid. "
        "The cost limits were fixed before the sweep. The grid is a robustness rule, not the original pre-registration. "
        "Horizon SNR=1 is the primary selection. The other three selections use the same cost limit. "
        "The sky-model rows are not part of that argmax. "
        "Epsilon = 0 uses the same conservative grid. "
        f"Epsilon = {_num(SKY_EPSILON_REF)} stays on the nominal half-width 0.05 Blackman-Harris shell and is labeled as such. "
        "Both use signs +1, -1, +1, -1 (planning estimates). "
        "A reference satisfies the allowance when its length is at or below the allowable sigma_u, so a placement error of that size meets the leakage target. "
        "The ratio is reference length divided by the allowable sigma_u (calculated). "
        f"References: 50 MHz sensitivity {_num(study.sensitivity_50_m)} m (calculated), "
        f"re-placement {_num(study.re_place_m)} m (calculated), "
        f"DEC-009 {_num(DEC009_LOW_M)}-{_num(DEC009_HIGH_M)} m (planning estimate), "
        f"DEX location {_num(study.dex_horizontal_m)} m (published), "
        f"HERA {_num(HERA_LOW_M)}, {_num(HERA_MID_M)}, and {_num(HERA_HIGH_M)} m (published)."
    )
    lines.append("")
    achieve_body = []
    for row in study.achieve:
        if row.kind == "candidate" or row.kind.startswith("unconstrained"):
            continue
        achieve_body.append((
            _mhz(row.frequency_hz),
            row.kind,
            row.method,
            row.status,
            _budget_phrase_view(row.status, row.sigma_m),
            "none" if row.bias_abs is None else format_sci(row.bias_abs),
            "none" if row.power_fraction is None else format_sci(row.power_fraction),
            "yes" if row.within_limit else "no",
        ))
    lines.append(_table(
        ("Frequency (MHz)", "Kind", "Method", "Status", "Allowable sigma_u", "Bias", "Power fraction", "Within limit"),
        achieve_body,
    ))
    lines.append("")
    references = (
        ("sensitivity 50 MHz", study.sensitivity_50_m, "calculated"),
        ("re-placement", study.re_place_m, "calculated"),
        ("DEC-009 low", DEC009_LOW_M, "planning estimate"),
        ("DEC-009 high", DEC009_HIGH_M, "planning estimate"),
        ("DEX location", study.dex_horizontal_m, "published"),
        ("HERA low", HERA_LOW_M, "published"),
        ("HERA fiducial", HERA_MID_M, "published"),
        ("HERA high", HERA_HIGH_M, "published"),
    )
    compare_rows = []
    selections = (
        ("best_realistic", "horizon SNR=1", None),
        ("best_horizon_snr5", "horizon SNR=5", None),
        ("best_buffer_snr1", "buffer SNR=1", None),
        ("best_buffer_snr5", "buffer SNR=5", None),
    )
    for frequency in clock_frequencies_hz():
        chosen = []
        for kind, label, _skip in selections:
            item = next(row for row in study.achieve if row.frequency_hz == frequency and row.kind == kind)
            chosen.append((label, item.method, item.status, item.sigma_m))
        for epsilon, label_eps, conservative in (
            (0.0, "sky epsilon 0", True),
            (SKY_EPSILON_REF, f"sky epsilon {_num(SKY_EPSILON_REF)} nominal shell", False),
        ):
            for budget_name, label in ((BUDGET_H1, "horizon SNR=1"), (BUDGET_B1, "buffer SNR=1")):
                if conservative:
                    item = _headline_for(study.headlines, frequency, _sky_method(epsilon), budget_name)
                    if item is None:
                        raise RuntimeError("missing epsilon 0 headline")
                    view = item.view
                else:
                    view = _budget_lookup(study, SKY_FOUR, _sky_method(epsilon), frequency, budget_name)
                chosen.append((f"{label_eps} {label}", _sky_method(epsilon), view.status, view.sigma_m))
        for label, method, status, sigma in chosen:
            for ref_name, ref_value, ref_class in references:
                if status == "inside" and sigma is not None and sigma > 0.0:
                    ratio = format_sci(ref_value / sigma)
                    satisfies = "yes" if ref_value <= sigma else "no"
                elif status == "above":
                    ratio = "above grid"
                    satisfies = "yes" if ref_value <= SIGMA_FINE[-1] else "above grid"
                else:
                    ratio = "no allowance"
                    satisfies = "no"
                compare_rows.append((
                    _mhz(frequency),
                    label,
                    method,
                    ref_name,
                    _num(ref_value),
                    ref_class,
                    ratio,
                    satisfies,
                ))
    lines.append(_table(
        (
            "Frequency (MHz)",
            "Budget",
            "Method",
            "Reference",
            "Reference (m)",
            "Reference class",
            "Reference / allowable",
            "Reference satisfies allowance",
        ),
        compare_rows,
    ))
    lines.append("")
    buffer_diffs = []
    for frequency in clock_frequencies_hz():
        horizon_best = next(row for row in study.achieve if row.frequency_hz == frequency and row.kind == "best_realistic")
        buffer_best = next(row for row in study.achieve if row.frequency_hz == frequency and row.kind == "best_buffer_snr1")
        if buffer_best.method != horizon_best.method:
            buffer_diffs.append(
                f"At {_mhz(frequency)} MHz the buffer SNR=1 selection is {buffer_best.method}, "
                f"and the horizon SNR=1 selection is {horizon_best.method}."
            )
    if buffer_diffs:
        lines.extend(buffer_diffs)
    else:
        lines.append(
            "The buffer SNR=1 selection uses the same method as the horizon SNR=1 selection at every clock frequency."
        )
    lines.append("")
    for frequency in clock_frequencies_hz():
        best = next(row for row in study.achieve if row.frequency_hz == frequency and row.kind == "best_realistic")
        free = next(row for row in study.achieve if row.frequency_hz == frequency and row.kind == "unconstrained")
        driver = best.status == "above" or (
            best.status == "inside" and best.sigma_m is not None and best.sigma_m >= DEC009_LOW_M
        )
        if driver:
            verdict = (
                "Unknown placement error is a non-driver at this frequency: "
                "the best-realistic allowance is at or above 0.05 m."
            )
        else:
            verdict = (
                "Unknown placement error remains a driver at this frequency: "
                "the best-realistic allowance is below 0.05 m."
            )
        lines.append(
            f"At {_mhz(frequency)} MHz the best realistic setting is {best.method}, "
            f"allowance {_budget_phrase_view(best.status, best.sigma_m)} (calculated). "
            f"{verdict} "
            f"The unconstrained best is {free.method}, allowance {_budget_phrase_view(free.status, free.sigma_m)}, "
            f"bias {'none' if free.bias_abs is None else format_sci(free.bias_abs)}, "
            f"flat-signal fraction {'none' if free.power_fraction is None else format_sci(free.power_fraction)} "
            "(planning estimate of the cost)."
        )
        lines.append("")
    lines.append("## Placement classes")
    lines.append("")
    lines.append(
        "Classes use the same names as the foreground-wedge note. "
        "Only the unknown-offset row is retold from this sweep. "
        "The other rows are copied from that note and are not re-decided."
    )
    lines.append("")
    lines.append(_table(
        ("Mode", "Class", "Threshold"),
        tuple((row.mode, row.classification, row.threshold) for row in study.classes),
    ))
    lines.append("")
    lines.append("## Checks")
    lines.append("")
    lines.append(f"All {sum(1 for item in study.checks if item.passed)} of {len(study.checks)} checks passed." if study.sane else "One or more checks failed.")
    lines.append("")
    lines.append(_table(
        ("Check", "Status", "Detail"),
        tuple((item.name, "pass" if item.passed else "fail", item.detail) for item in study.checks),
    ))
    lines.append("")
    lines.append(
        "Four-source leakage is required to be nondecreasing in polynomial degree on the horizon shell and on the horizon-plus-buffer shell "
        "at sigma_u of 1e-8, 1e-6, and 1e-4 m (calculated). "
        "A hard rectangular delay cutoff rings. Widening the cut can remove shell power that the narrower cutoff placed in the shell, "
        "so the horizon-shell ratio and the buffer-shell ratio can fall as tau_cut grows. "
        "Those decreases are an explicit pinned list. A decrease that is not on the list fails the check. "
        "The rectangular bins are the requested sweep. A tapered delay window was not substituted. "
        "The retained delay power of the unsmoothed residual minus one, summed independently on each cut's kept bins and averaged over antennas, "
        "is nondecreasing in tau_cut (calculated). "
        "That retained power, not the shell ratio, is the monotone delay-filter quantity."
    )
    lines.append("")
    if study.exceptions:
        lines.append("Reported smoothing exceptions: " + "; ".join(study.exceptions) + ".")
    else:
        lines.append(
            "No exception to delay-cut or polynomial-order monotonicity was found on the four-source core sigmas, "
            "and every four-source log-log slope between 1e-8 m and 1e-6 m that sits above the floor "
            f"{_num(SLOPE_FLOOR)} lies in [{_num(SLOPE_LO)}, {_num(SLOPE_HI)}]."
        )
    lines.append("")
    lines.append("Regenerate the tables with `python3 -m sim.cal_smoothing`.")
    lines.append("")
    return "\n".join(lines)


def render_document(study: Study | None = None) -> str:
    result = study if study is not None else evaluate_study()
    embedded_lines = render_markdown(result).splitlines()
    if embedded_lines and embedded_lines[0].startswith("# "):
        embedded_lines = embedded_lines[1:]
        if embedded_lines and embedded_lines[0] == "":
            embedded_lines = embedded_lines[1:]
    embedded = "\n".join(embedded_lines).rstrip()
    lines = [
        "# Gain smoothing and sky-model calibration for unknown placement error (v1)",
        "",
        "This note asks whether smoothing the per-channel redundant gains, or replacing that solve with a sky-model gain solve, "
        "moves the chromatic leakage tolerance on unknown placement error up to a length a deployer can meet. "
        "It informs DEC-009 (issue #11) and DEC-010 (issue #13). "
        "It changes no decision. It closes no issue. "
        "DEC-001 through DEC-010 stay as adopted. "
        "Issue #11 and issue #13 remain open "
        "([PixnBits/lunar-21cm-array#11](https://github.com/PixnBits/lunar-21cm-array/issues/11), "
        "[PixnBits/lunar-21cm-array#13](https://github.com/PixnBits/lunar-21cm-array/issues/13)).",
        "",
        "Regenerate the result tables with `python3 -m sim.cal_smoothing`. "
        "That command writes `results/cal_smoothing_v1.csv` and `results/cal_smoothing_v1.md`. "
        "This narrative is `render_document()` in `sim/cal_smoothing.py` and embeds that result text. "
        "Pass `--write-doc` to write this file. The default command does not.",
        "",
        "## Method",
        "",
        "The foreground-wedge study found that per-channel redundant calibration with an unknown placement error "
        "leaks foreground power beyond the horizon on a multi-source sky. "
        "That calculation applied no spectral smoothing to the gain solutions. "
        "This study keeps the same 16 realizations, the same position and gain draws, the same three skies, "
        "the same Blackman-Harris delay transform, and the same horizon and buffer shell ratios. "
        "Each realization is solved once. The residual gains and the sky visibilities are cached. "
        "Every smoother is applied to that cache.",
        "",
        "The drawn true gains do not depend on channel. "
        f"The maximum absolute change of a true gain between the stored draw and the gain used on the band is {format_sci(result.true_gain_span)} (calculated). "
        "A delay filter and a polynomial fit are linear. "
        "For a channel-independent true gain, smoothing the solved gain and dividing by that true gain is the same operation as smoothing the residual gain. "
        "The code smooths the residual.",
        "",
        "The delay filter uses the foreground-wedge DFT convention. "
        "Delay of a signed bin is |bin| / (N dnu), with dnu the channel spacing. "
        "Bins with absolute delay at or below a multiple of the core-horizon delay are kept and inverse-transformed. "
        "The multiples are 1, 1.5, 2, 3, and 4. "
        "A polynomial fit is an unweighted least-squares fit of degree 1, 2, 3, 4, or 5 to the real part and the imaginary part separately, "
        "on an affine map of the channel frequency onto [-1, 1]. "
        "The fitted values are the unique polynomial of that degree. "
        "Four-source leakage is required to be nondecreasing in that degree on both shells.",
        "",
        "The delay keep is a hard rectangle in the DFT. "
        "A sharp cutoff rings. A wider rectangle can remove shell power that the narrower cutoff's ringing added, "
        "so the horizon-shell ratio and the buffer-shell ratio are not monotone functions of tau_cut. "
        "The decreases found on the four-source core sigmas are pinned. A new decrease fails the check. "
        "A tapered window was not substituted for this rectangular sweep. "
        "The retained power of (residual - 1) on the nested kept bins is the quantity that is nondecreasing in the cut.",
        "",
        "Leakage is recomputed with the same shell metric: power in the |k| = 0.1 Mpc^-1 shell outside the horizon, "
        "or outside the horizon plus the published buffer, divided by D2s. "
        "Allowable sigma_u is the log-log interpolation of that ratio to 1 and to 0.2. "
        "The original sigma grid is unchanged. "
        "The grid is extended upward through 1 m so an allowance above the unsmoothed grid can be located. "
        "If the ratio never reaches the target, the status is above the grid. "
        "If it exceeds the target at the first positive sample, the status is below the grid. "
        "Neither case is extrapolated. "
        "If the ratio is not monotone in sigma, the note says so and uses the first upward crossing.",
        "",
        "The headline allowance is the minimum over a six-point sensitivity grid. "
        f"The half-widths are {_num(SHELL_HALVES[0])}, {_num(SHELL_HALVES[1])}, and {_num(SHELL_HALVES[2])} Mpc^-1 "
        "(planning estimate). "
        "The windows are the RMS-normalized Blackman-Harris window and a mixed window. "
        f"The mixed window is {_num(MIXED_BH_WEIGHT)} times that window plus {_num(MIXED_RECT_WEIGHT)}, "
        "and that sum is RMS-normalized again by the same rule (planning estimate). "
        "A below-grid cell is the most restrictive. An above-grid cell is the least restrictive. "
        "The result is not extrapolated. "
        "The nominal tables keep half-width 0.05 Mpc^-1 and the Blackman-Harris window, "
        "which is the foreground-wedge shell. Those tables are a reference. They are not the headline. "
        "At that nominal point the unsmoothed rows match the foreground-wedge study. "
        "Any material shift of the unsmoothed allowance will be carried into the Phase-1 rollup later. "
        "This note does not edit those results.",
        "",
        "Best realistic uses cost limits fixed before the sweep. "
        f"It is the delay or polynomial setting with the largest conservative four-source horizon SNR=1 allowance "
        f"whose planning-estimate signal-amplitude bias is at most {_num(BIAS_LIMIT)} and whose planning-estimate "
        f"flat-signal power beyond the horizon is at most {_num(POWER_LIMIT)}. "
        "The grid is a robustness rule applied to those same candidates. It is not the original pre-registration. "
        "The cost used for that test is the greater of the two sigma endpoints that bracket the limiting grid point. "
        "The unconstrained best is the largest conservative allowance with no cost test, reported so the trade is visible.",
        "",
        "The noise gain of a delay filter is the number of kept bins over 21. "
        "The noise gain of a degree-n polynomial is (n+1)/21. "
        "Both are calculated properties of the linear smoother. "
        "The sweep adds no thermal noise, so these are not measured noise gains.",
        "",
        "The sky-model alternative, four-source sky only, fits antenna log-amplitudes and phases. "
        "There is no free amplitude or phase for the 38 redundant groups. "
        "log|V_obs / V_model| = eta_i + eta_j and arg(V_obs / V_model) = phi_i - phi_j. "
        "V_model is the four-source sky at the nominal antenna positions. "
        "Each source flux is multiplied by (1 + epsilon s_k) with the fixed signs +1, -1, +1, and -1. "
        "A common flux scale is not the test: the amplitude gauge would absorb it. "
        "Epsilon is a planning-estimate fractional accuracy of that catalogue, not a fit. "
        "After the solve, the comparison residual is projected into the redundant-calibration gauge: "
        "the common log-amplitude, the common phase, and the two planar phase gradients. "
        "The antenna-only amplitude matrix is full rank. "
        "The phase matrix is degenerate only in the common phase, which solve_normal sets to 0. "
        "The extra amplitude and tip-tilt projections are applied after the solve so the residual can be compared with the redundant residual. "
        "The sky-model placement sigmas are 0, 1e-8, 1e-6, 1e-4, 1e-2, and 1 m, with all 16 realizations. "
        "Sigma = 0 is the model-error floor. Allowances use only the positive points and are not extrapolated. "
        "The sky-model rows are reported beside the smoother. They are not inside the pre-registered delay and polynomial ranking. "
        "Kern et al. 2020 smooth absolute-calibration gains; the cuts here are not their published settings. "
        "A numerical gain-smoothing width for this array: not found in the sources reviewed.",
        "",
        "## Results",
        "",
        embedded,
        "",
        "## Limitations",
        "",
        "The element pattern is isotropic, as in the beamformer calibration. "
        "The sweep is noiseless. Sixteen realizations are the DEC-009 count (planning estimate).",
        "",
        "Signal loss is a flat-spectrum proxy of the multiplicative residual. "
        "Smoothing acts on the gain solutions. "
        "The redundant solve uses the foreground sky only. "
        "The 21 cm sky is not drawn, so any absorption of the 21 cm signal into the gains is not estimated. "
        "Smoothing is not applied to the visibilities themselves. "
        "The bias and the beyond-horizon power fraction are planning estimates of the residual's multiplicative effect.",
        "",
        "The estimation noise gain assumes independent per-channel gain noise and reports the mean leverage of the smoother. "
        "It is not a radiometer equation. "
        "Mean |m|^2 is the first-order factor by which a residual gain multiplies visibility noise power. "
        "A value above 1 increases that noise. "
        "The two factors are reported separately and are not combined into one net noise.",
        "",
        "The sky-model solve is antenna-only. "
        "The catalogue error is the fixed per-source flux pattern. "
        "Direction-dependent errors beyond that four-source pattern are not swept. "
        "A baseline-independent complex scale would still be removed by the amplitude and phase gauge and is not the test. "
        "Byrne et al. 2019 discuss the coupling of non-redundancy and sky-model error into redundant calibration; "
        "a numerical bound for this layout: not found in the sources reviewed.",
        "",
        "The four-source budget sky is evaluated on the original grid and on the extended grid through 1 m, "
        "including the half-decade points. "
        "A control sky keeps the original grid and the extension at 1e-4, 1e-3, 1e-2, 1e-1, and 1 m. "
        "It omits 3e-5, 3e-4, 3e-3, 3e-2, and 3e-1 m. "
        "The sky-model rows use sigma_u of 0, 1e-8, 1e-6, 1e-4, 1e-2, and 1 m. "
        "No omitted point is filled by extrapolation. "
        "The headline shell is the minimum over the six-point half-width and window grid. "
        "Control skies, and sky epsilon other than 0, stay on the nominal half-width 0.05 Blackman-Harris shell. "
        "Epsilon = 0 is on the conservative grid because it sets the survey ceiling.",
        "",
        "Rover localization accuracy and a published smoothing width that meets 0.05 m on this band: not found in the sources reviewed. "
        "The allowances are calculated. They do not edit DEC-009.",
        "",
        "## References",
        "",
        "- Byrne, Morales, Hazelton, and Li 2019, arXiv:1811.01378. https://arxiv.org/abs/1811.01378",
        "- Orosz, Dillon, Ewall-Wice, Parsons, and Thyagarajan 2019, arXiv:1809.09728. https://arxiv.org/abs/1809.09728",
        "- Barry, Hazelton, Sullivan, Morales, and Pober 2016, arXiv:1603.00607. https://arxiv.org/abs/1603.00607",
        "- Ewall-Wice, Dillon, Liu, and Hewitt 2017, arXiv:1610.02689. https://arxiv.org/abs/1610.02689",
        "- Kern, Dillon, Parsons, et al. 2020, arXiv:1910.12943, doi:10.3847/1538-4357/ab67bc. https://arxiv.org/abs/1910.12943",
        "- Dillon, Lee, Ali, Parsons, et al. 2020, arXiv:2003.08399, doi:10.1093/mnras/staa3001. https://arxiv.org/abs/2003.08399",
        "- Parsons, Pober, Aguirre, Carilli, Jacobs, and Moore 2012, arXiv:1204.4749. https://arxiv.org/abs/1204.4749",
        "- Pober et al. 2014, arXiv:1310.7031. https://arxiv.org/abs/1310.7031",
        "- Datta, Bowman, and Carilli 2010, arXiv:1005.4071. https://arxiv.org/abs/1005.4071",
        "- Morales, Hazelton, Sullivan, and Beardsley 2012, arXiv:1202.3830. https://arxiv.org/abs/1202.3830",
        "- Thyagarajan et al. 2013, ApJ, 776, 6.",
        "- Thyagarajan et al. 2015, ApJ, 804, 14. https://doi.org/10.1088/0004-637X/804/1/14",
        "- Liu, Tegmark, Morrison, Lutomirski, and Zaldarriaga 2010, arXiv:1001.5268. https://arxiv.org/abs/1001.5268",
        "- Polidan et al. 2024, FarView, arXiv:2404.03840. https://arxiv.org/abs/2404.03840",
        "- Brinkerink et al. 2025, DEX, arXiv:2504.03418. https://arxiv.org/abs/2504.03418",
        "- Mondal and Barkana 2023, arXiv:2305.08593. https://arxiv.org/abs/2305.08593",
        "- Repo method notes: `docs/foreground-wedge-v1.md`, `docs/placement-tolerance-v1.md`, `docs/beamformer-cal-v1.md`.",
        "",
    ]
    text = "\n".join(lines)
    if WEDGE_DOC_NAME not in text:
        raise RuntimeError("document lost the wedge cross-reference")
    return text


def write_results(output_dir: str | Path, study: Study | None = None, write_doc: bool = False) -> tuple[Path, Path]:
    directory = prepare_output_dir(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    result = study if study is not None else evaluate_study()
    csv_path = directory / CSV_NAME
    md_path = directory / MD_NAME
    csv_path.write_text(render_csv(result), encoding="utf-8", newline="\n")
    md_path.write_text(render_markdown(result), encoding="utf-8", newline="\n")
    if write_doc:
        doc_path = ROOT / "docs" / DOC_NAME
        doc_path.write_text(render_document(result), encoding="utf-8", newline="\n")
    return csv_path, md_path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python3 -m sim.cal_smoothing",
        description=(
            "Write the calibration-smoothing tables. "
            "Adopted decisions are unchanged."
        ),
    )
    parser.add_argument(
        "--output-dir",
        default="results",
        help="Directory for cal_smoothing_v1.csv and cal_smoothing_v1.md. Default: results.",
    )
    parser.add_argument(
        "--write-doc",
        action="store_true",
        help="Also write docs/cal-smoothing-v1.md from render_document().",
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
        csv_path, md_path = write_results(args.output_dir, study, write_doc=args.write_doc)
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
