"""Joint position solving and spectrally smooth gain calibration.

The question is whether a solve that adjusts element positions together with
degree-1 complex log-gains, against a diffuse-plus-point sky model, brings
the residual position error and the chromatic leakage inside the conservative
allowances of the smoothing study. Smoothness is a parameter of the objective.
It is not a filter applied after a per-channel solve.

The diffuse brightness, the direction-cosine quadrature, the deployment
sigmas above the foreground-wedge grid, and the realization count on that
sky are planning estimates. The four point sources are the beamformer
catalogue. Identity rows on that four-source sky, with position solving off
and smoothing off, use the foreground-wedge and smoothing engines unchanged.

Each clock frequency is its own 21-channel band. A position estimate is not
tied across the four clocks. A joint multi-band Cramér-Rao bound shares the
positions and keeps a degree-1 log-gain in each band. The solver does not.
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
    RESULT_CALCULATED,
    RESULT_PLANNING,
    RESULT_PUBLISHED,
    SKY_SOURCES,
    _draw_gains,
    _perturb,
    _project,
    antenna_bases,
    build_core_system,
    clock_frequencies_hz,
    jacobi_eigenvalues,
    make_rng,
    solve_normal,
)
from sim.cal_smoothing import (
    DEC009_HIGH_M,
    DEC009_LOW_M,
    HERA_HIGH_M,
    HERA_LOW_M,
    HERA_MID_M,
    METHOD_NONE,
    SHELL_HALVES,
    SKY_EPSILONS,
    SOURCE_SIGNS,
    WINDOW_BH,
    WINDOW_MIXED,
    _allowance_key,
    _budget_one,
    _emit_grid,
    _exact_baseline_sums,
    _first_upward,
    _is_rising,
    _solve_vis,
    _split,
    _wide_powers,
    _wide_shell_kernels,
    _zero_grid,
)
from sim.cal_smoothing import BudgetView, LeakRow
from sim.foreground_wedge import (
    BUDGET_B1,
    BUDGET_B5,
    BUDGET_H1,
    BUDGET_H5,
    N_CHAN,
    PLACEMENT_CSV,
    SIGMA_GRID,
    SKY_FOUR,
    _band_hz,
    _blackman_harris,
    _build_geometry,
    _channels,
    _chromatic_rows,
    _dft_trig,
    _factor_normals,
    _geo_at,
    _mhz,
    _num,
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
from sim.placement_tolerance import _budget_from_points, _dex_metres, _freq_tag, _sigma_tag, _signal_mK

CSV_NAME = "position_cal_v1.csv"
MD_NAME = "position_cal_v1.md"
DOC_NAME = "position-cal-v1.md"
ROOT = Path(__file__).resolve().parents[1]

# Deployment sigmas sit above the foreground-wedge grid and are labeled deploy.
DEPLOY_SIGMAS = (1.0e-4, 1.0e-3, 1.0e-2, 0.05, 0.20)
ALL_SIGMAS = tuple(SIGMA_GRID) + DEPLOY_SIGMAS
MODES = (METHOD_NONE, "smooth_fixed", "joint")
# Two draws on the diffuse sky. Identity keeps the 16-draw wedge count.
N_REAL_DIFFUSE = 2
INTEGRATION_H = (1.0, 10.0, 100.0, 1000.0, 10000.0)
MC_SIGMAS = (1.0e-6, 0.05)
# Weighted Gauss-Newton stops when the position step is this fraction of the
# Cramér-Rao RMS, or after MC_ITERS, whichever comes first.
MC_ITERS = 14
MC_STEP_FRACTION = 0.1
# A full Gauss-Newton step longer than this is shortened until the joint
# objective falls. Shorter steps stay in the linear regime and are accepted.
LINE_SEARCH_M = 1.0e-3
# Ridge relative to the largest normal-matrix entry. It pins the gauge
# directions so Cholesky is defined. It sits far below the first physical mode.
RIDGE_REL = 1.0e-12
DIFFUSE_STEP = 0.3
DIFFUSE_RADIUS2 = 0.64
MAX_WORKERS = 8
BUDGET_SPECS = (
    (BUDGET_H1, 1.0, "ratio_horizon_shell"),
    (BUDGET_H5, 0.2, "ratio_horizon_shell"),
    (BUDGET_B1, 1.0, "ratio_buffer_shell"),
    (BUDGET_B5, 0.2, "ratio_buffer_shell"),
)
# Degree-1 conservative horizon SNR=1 allowances already printed by the smoothing study.
PR25_HORIZON = {
    "5.000000": "1.053e-7",
    "17.000000": "1.451e-6",
    "27.315495": "2.994e-6",
    "50.000000": "2.067e-6",
}
PR25_LARGEST = "1.682e-5"

_CTX: dict | None = None


def _grid_name(sigma: float) -> str:
    return "pr24" if sigma in SIGMA_GRID else "deploy"


def _wrap(delta: float) -> float:
    return (delta + math.pi) % (2.0 * math.pi) - math.pi


def _components(epsilon: float) -> tuple[tuple[float, float, float, float], ...]:
    """Diffuse lattice plus the four catalogue sources.

    Pixel brightness is a low-order function of l, m, and n. The pixel weight
    is the direction-cosine cell area divided by n. Both are planning estimates.
    Catalogue fluxes use the smoothing-study signs. Epsilon scales the model
    only. The truth is epsilon = 0.
    """

    if len(SOURCE_SIGNS) != len(SKY_SOURCES):
        raise RuntimeError("source sign pattern does not match the four-source sky")
    step = DIFFUSE_STEP
    built: list[tuple[float, float, float, float]] = []
    for ix in range(-2, 3):
        for iy in range(-2, 3):
            ell = step * ix
            em = step * iy
            if ell * ell + em * em > DIFFUSE_RADIUS2:
                continue
            en = math.sqrt(1.0 - ell * ell - em * em)
            bright = (
                1.0
                + 0.35 * en
                + 0.20 * ell
                + 0.15 * em
                + 0.10 * (ell * ell - em * em)
                + 0.08 * ell * em
            )
            sign = 1.0 if ((ix + iy) & 1) == 0 else -1.0
            scale = 1.0 + epsilon * sign
            if scale <= 0.0 or bright <= 0.0:
                raise RuntimeError("diffuse component flux is not positive")
            built.append((ell, em, en, bright * step * step / en * scale))
    for (ell, em, flux), sign in zip(SKY_SOURCES, SOURCE_SIGNS):
        en = math.sqrt(max(0.0, 1.0 - ell * ell - em * em))
        scale = 1.0 + epsilon * sign
        if scale <= 0.0:
            raise RuntimeError("catalogue flux scale is not positive")
        built.append((ell, em, en, flux * scale))
    return tuple(built)


def _flux_sum(comps: Sequence[tuple[float, float, float, float]]) -> float:
    total = sum(item[3] for item in comps)
    if total <= 0.0:
        raise RuntimeError("sky flux sum is not positive")
    return total


def _cholesky_factor(matrix: Sequence[Sequence[float]]) -> list[list[float]]:
    n = len(matrix)
    lower = [list(row) for row in matrix]
    for i in range(n):
        row_i = lower[i]
        for j in range(i):
            row_j = lower[j]
            acc = row_i[j]
            for k in range(j):
                acc -= row_i[k] * row_j[k]
            row_i[j] = acc / row_j[j]
        acc = row_i[i]
        for k in range(i):
            acc -= row_i[k] * row_i[k]
        if acc <= 0.0:
            raise RuntimeError(f"normal matrix is not positive definite at pivot {i}")
        row_i[i] = math.sqrt(acc)
    return lower


def _cholesky_solve(lower: Sequence[Sequence[float]], rhs: Sequence[float]) -> list[float]:
    n = len(rhs)
    y = [0.0] * n
    for i in range(n):
        acc = rhs[i]
        row = lower[i]
        for k in range(i):
            acc -= row[k] * y[k]
        y[i] = acc / row[i]
    solved = [0.0] * n
    for i in range(n - 1, -1, -1):
        acc = y[i]
        diag = lower[i][i]
        for k in range(i + 1, n):
            acc -= lower[k][i] * solved[k]
        solved[i] = acc / diag
    return solved


def _symmetrize(matrix: list[list[float]]) -> None:
    n = len(matrix)
    for i in range(n):
        row = matrix[i]
        for j in range(i):
            value = 0.5 * (row[j] + matrix[j][i])
            row[j] = value
            matrix[j][i] = value


def _max_entry(matrix: Sequence[Sequence[float]]) -> float:
    scale = 0.0
    for row in matrix:
        for value in row:
            scale = max(scale, abs(value))
    return scale


def _pin(matrix: list[list[float]], stride: int, slots: Sequence[int], n_ant: int, scale: float) -> None:
    lam = RIDGE_REL * scale
    if lam <= 0.0:
        raise RuntimeError("gauge ridge is not positive")
    for slot in slots:
        index = [ant * stride + slot for ant in range(n_ant)]
        for row_i in index:
            row = matrix[row_i]
            for col_i in index:
                row[col_i] += lam


def _sky_rows(pos, comps, ks, eq_i, eq_j, with_deriv: bool):
    """Per baseline and channel: ln|S|, arg S, and optional d(ln), d(arg)."""

    cos = math.cos
    sin = math.sin
    log = math.log
    atan2 = math.atan2
    n_eq = len(eq_i)
    out = []
    for eq in range(n_eq):
        i = eq_i[eq]
        j = eq_j[eq]
        dx = pos[i][0] - pos[j][0]
        dy = pos[i][1] - pos[j][1]
        dz = pos[i][2] - pos[j][2]
        row = []
        for wavenumber in ks:
            real = 0.0
            imag = 0.0
            dre = [0.0, 0.0, 0.0]
            dim = [0.0, 0.0, 0.0]
            for ell, em, en, flux in comps:
                phase = -wavenumber * (dx * ell + dy * em + dz * en)
                cv = cos(phase)
                sv = sin(phase)
                real += flux * cv
                imag += flux * sv
                if with_deriv:
                    sl = (ell, em, en)
                    for axis in range(3):
                        dre[axis] += flux * wavenumber * sl[axis] * sv
                        dim[axis] += -flux * wavenumber * sl[axis] * cv
            mag2 = real * real + imag * imag
            if mag2 <= 0.0:
                raise RuntimeError("sky visibility amplitude is zero")
            ln = 0.5 * log(mag2)
            ph = atan2(imag, real)
            if with_deriv:
                dln = tuple((real * dre[axis] + imag * dim[axis]) / mag2 for axis in range(3))
                dph = tuple((real * dim[axis] - imag * dre[axis]) / mag2 for axis in range(3))
            else:
                dln = (0.0, 0.0, 0.0)
                dph = (0.0, 0.0, 0.0)
            row.append((ln, ph, dln, dph))
        out.append(row)
    return out


def _accumulate(deriv, xs, eq_i, eq_j, obs_ln, obs_ph, with_pos: bool, weights=None, with_normal: bool = True):
    n_ant = max(max(eq_i), max(eq_j)) + 1
    stride = 7 if with_pos else 4
    n_par = n_ant * stride
    normal = [[0.0] * n_par for _ in range(n_par)] if with_normal else None
    rhs = [0.0] * n_par
    n_eq = len(eq_i)
    for eq in range(n_eq):
        i = eq_i[eq]
        j = eq_j[eq]
        ii = i * stride
        jj = j * stride
        row = deriv[eq]
        obs_ln_row = obs_ln[eq]
        obs_ph_row = obs_ph[eq]
        weight_row = None if weights is None else weights[eq]
        for channel, x_value in enumerate(xs):
            ln, ph, dln, dph = row[channel]
            ra = obs_ln_row[channel] - ln
            rp = _wrap(obs_ph_row[channel] - ph)
            weight = 1.0 if weight_row is None else weight_row[channel]
            cols = [
                (ii + 0, 1.0, 0.0),
                (ii + 1, 0.0, 1.0),
                (ii + 2, x_value, 0.0),
                (ii + 3, 0.0, x_value),
                (jj + 0, 1.0, 0.0),
                (jj + 1, 0.0, -1.0),
                (jj + 2, x_value, 0.0),
                (jj + 3, 0.0, -x_value),
            ]
            if with_pos:
                cols.extend(
                    (
                        (ii + 4, dln[0], dph[0]),
                        (jj + 4, -dln[0], -dph[0]),
                        (ii + 5, dln[1], dph[1]),
                        (jj + 5, -dln[1], -dph[1]),
                        (ii + 6, dln[2], dph[2]),
                        (jj + 6, -dln[2], -dph[2]),
                    )
                )
            for col, amp, phase in cols:
                rhs[col] += weight * (amp * ra + phase * rp)
            if normal is None:
                continue
            for left, (col_a, amp_a, phase_a) in enumerate(cols):
                row_a = normal[col_a]
                for col_b, amp_b, phase_b in cols[left:]:
                    value = weight * (amp_a * amp_b + phase_a * phase_b)
                    row_a[col_b] += value
                    if col_b != col_a:
                        normal[col_b][col_a] += value
    return normal, rhs


def _factor_pinned(normal: list[list[float]], stride: int, slots: Sequence[int], n_ant: int):
    scale = _max_entry(normal)
    if scale <= 0.0:
        raise RuntimeError("normal matrix is all zeros")
    _pin(normal, stride, slots, n_ant, scale)
    _symmetrize(normal)
    return _cholesky_factor(normal)


def _solve_factor(lower, rhs, stride: int, slots: Sequence[int], n_ant: int) -> list[float]:
    solved = _cholesky_solve(lower, rhs)
    for slot in slots:
        mean = sum(solved[ant * stride + slot] for ant in range(n_ant)) / n_ant
        for ant in range(n_ant):
            solved[ant * stride + slot] -= mean
    return solved


def _iteration_cap(sigma: float, epsilon: float) -> int:
    """Bound a stall. A nonzero sky-model error can move positions by more than sigma."""

    if epsilon != 0.0:
        return 16
    if sigma <= 1.0e-5:
        return 1
    if sigma <= 1.0e-4:
        return 2
    if sigma <= 1.0e-3:
        return 3
    if sigma <= 1.0e-2:
        return 8
    return 12


def _gauge_rms(pos, truth) -> float:
    n_ant = len(truth)
    mx = sum(pos[ant][0] - truth[ant][0] for ant in range(n_ant)) / n_ant
    my = sum(pos[ant][1] - truth[ant][1] for ant in range(n_ant)) / n_ant
    mz = sum(pos[ant][2] - truth[ant][2] for ant in range(n_ant)) / n_ant
    acc = 0.0
    for ant in range(n_ant):
        ex = pos[ant][0] - truth[ant][0] - mx
        ey = pos[ant][1] - truth[ant][1] - my
        ez = pos[ant][2] - truth[ant][2] - mz
        acc += ex * ex + ey * ey + ez * ez
    return math.sqrt(acc / n_ant)


def _baseline_rms(pos, truth, eq_i, eq_j) -> float:
    acc = 0.0
    n_eq = len(eq_i)
    for eq in range(n_eq):
        i = eq_i[eq]
        j = eq_j[eq]
        for axis in range(3):
            delta = (pos[i][axis] - pos[j][axis]) - (truth[i][axis] - truth[j][axis])
            acc += delta * delta
    return math.sqrt(acc / n_eq)


def _step_rms(solved, n_ant: int) -> float:
    acc = 0.0
    for ant in range(n_ant):
        base = ant * 7
        acc += solved[base + 4] ** 2 + solved[base + 5] ** 2 + solved[base + 6] ** 2
    return math.sqrt(acc / n_ant)


def _apply_positions(pos, solved, fraction: float = 1.0) -> None:
    n_ant = len(pos)
    for ant in range(n_ant):
        base = ant * 7
        pos[ant][0] += fraction * solved[base + 4]
        pos[ant][1] += fraction * solved[base + 5]
        pos[ant][2] += fraction * solved[base + 6]


def _residual_from_gains(solved, eta, phi, xs, amp_basis, phase_basis) -> list[list[complex]]:
    n_ant = len(eta)
    residuals = []
    for _channel, x_value in enumerate(xs):
        log_amp = []
        phase = []
        for ant in range(n_ant):
            base = ant * 4
            log_amp.append(solved[base] + solved[base + 2] * x_value - eta[ant])
            phase.append(solved[base + 1] + solved[base + 3] * x_value - phi[ant])
        log_amp = _project(log_amp, amp_basis)
        phase = _project(phase, phase_basis)
        row = []
        for ant in range(n_ant):
            amp = math.exp(log_amp[ant])
            row.append(complex(amp * math.cos(phase[ant]), amp * math.sin(phase[ant])))
        residuals.append(row)
    return residuals


def _as_xyz(coords) -> list[list[float]]:
    return [[coords[ant][0], coords[ant][1], 0.0] for ant in range(len(coords))]


def _observe(pos, gains, comps, ks, eq_i, eq_j):
    rows = _sky_rows(pos, comps, ks, eq_i, eq_j, False)
    n_eq = len(eq_i)
    n_chan = len(ks)
    obs_ln = []
    obs_ph = []
    skies = [[0j] * n_eq for _ in range(n_chan)]
    mags = []
    for eq in range(n_eq):
        i = eq_i[eq]
        j = eq_j[eq]
        gain = gains[i] * gains[j].conjugate()
        ln_row = []
        ph_row = []
        mag_row = []
        for channel in range(n_chan):
            ln, ph, _dln, _dph = rows[eq][channel]
            mag = math.exp(ln)
            vis = gain * complex(mag * math.cos(ph), mag * math.sin(ph))
            skies[channel][eq] = complex(mag * math.cos(ph), mag * math.sin(ph))
            ln_row.append(math.log(abs(vis)))
            ph_row.append(math.atan2(vis.imag, vis.real))
            mag_row.append(mag)
        obs_ln.append(ln_row)
        obs_ph.append(ph_row)
        mags.append(mag_row)
    return obs_ln, obs_ph, skies, mags


def _noise_scale(mag, gain_i, gain_j, flux_sum: float, dnu: float, t_s: float) -> float:
    amp = abs(gain_i) * abs(gain_j) * mag
    if amp <= 0.0 or dnu <= 0.0 or t_s <= 0.0:
        raise RuntimeError("thermal weight is not defined")
    return flux_sum / (amp * math.sqrt(2.0 * dnu * t_s))


def _prepare_context() -> dict:
    reference, _rows = evaluate_reference()
    system = build_core_system()
    amp_cols, phase_cols = _factor_normals(system)
    geometry = _build_geometry(reference.dc_mpc)
    matter = omega_matter()
    equations = system.equations
    eq_i = [eq.i for eq in equations]
    eq_j = [eq.j for eq in equations]
    eq_g = [eq.group for eq in equations]
    n_ant = len(system.coords)
    nominal = _as_xyz(system.coords)
    truth = _components(0.0)
    models = {epsilon: _components(epsilon) for epsilon in SKY_EPSILONS}
    window = _blackman_harris(N_CHAN)
    cosines, sines = _dft_trig(N_CHAN)
    amp_basis, phase_basis = antenna_bases(system.coords)
    bands = {}
    caches = {}
    crlb = {}
    position_fishers = []
    for frequency in clock_frequencies_hz():
        geo = _geo_at(geometry, frequency)
        lo, hi = _band_hz(frequency)
        nus = _channels(lo, hi, N_CHAN)
        dnu = (nus[-1] - nus[0]) / (N_CHAN - 1)
        mid = 0.5 * (nus[0] + nus[-1])
        half = 0.5 * (nus[-1] - nus[0])
        xs = [(nu - mid) / half for nu in nus]
        ks = [2.0 * math.pi * nu / C_M_S for nu in nus]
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
        # Gain block does not depend on the sky or the positions.
        dummy_ln = [[0.0] * N_CHAN for _ in range(len(eq_i))]
        dummy_ph = [[0.0] * N_CHAN for _ in range(len(eq_i))]
        empty = [[(0.0, 0.0, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)) for _ in range(N_CHAN)] for _ in range(len(eq_i))]
        gain_normal, _rhs = _accumulate(empty, xs, eq_i, eq_j, dummy_ln, dummy_ph, False, None)
        gain_factor = _factor_pinned(gain_normal, 4, (1, 3), n_ant)
        band = {
            "geo": geo,
            "lo": lo,
            "hi": hi,
            "nus": nus,
            "xs": xs,
            "ks": ks,
            "dnu": dnu,
            "period": period,
            "k_factor": k_factor,
            "t_sky_mK": system_temperature_k(frequency) * 1000.0,
            "t_sys": system_temperature_k(frequency),
            "gain_factor": gain_factor,
            "nearest": min(range(N_CHAN), key=lambda index: abs(nus[index] - frequency)),
        }
        bands[frequency] = band
        freq_cache = {}
        for epsilon, comps in models.items():
            deriv = _sky_rows(nominal, comps, ks, eq_i, eq_j, True)
            normal, _rhs = _accumulate(deriv, xs, eq_i, eq_j, dummy_ln, dummy_ph, True, None)
            factor = _factor_pinned(normal, 7, (1, 3, 4, 5, 6), n_ant)
            freq_cache[epsilon] = {"deriv": deriv, "factor": factor}
        caches[frequency] = freq_cache
        crlb[frequency] = _crlb_one_hour(nominal, truth, ks, xs, eq_i, eq_j, dnu, n_ant)
        normal = _unit_gain_normal(nominal, truth, ks, xs, eq_i, eq_j, dnu, 3600.0)
        position_fishers.append(_marginal_position_fisher(normal, n_ant))
    joint_1h = _position_contrast_rms(_sum_matrices(position_fishers), n_ant)
    return {
        "system": system,
        "geometry": geometry,
        "buffer": buffer_mpc_inv(),
        "signal": _signal_mK(),
        "amp_cols": amp_cols,
        "phase_cols": phase_cols,
        "amp_basis": amp_basis,
        "phase_basis": phase_basis,
        "eq_i": eq_i,
        "eq_j": eq_j,
        "eq_g": eq_g,
        "group_eqs": system.group_eqs,
        "n_ant": n_ant,
        "n_eq": len(eq_i),
        "n_unk": len(system.normal_amp),
        "nominal": nominal,
        "truth": truth,
        "models": models,
        "flux_sum": _flux_sum(truth),
        "window": window,
        "cosines": cosines,
        "sines": sines,
        "bands": bands,
        "caches": caches,
        "crlb_1h": crlb,
        "crlb_joint_1h": joint_1h,
        "n_diffuse": sum(1 for _item in truth) - len(SKY_SOURCES),
    }


def _crlb_one_hour(nominal, comps, ks, xs, eq_i, eq_j, dnu: float, n_ant: int) -> float:
    """Unit-gain Fisher information at the catalogue, for one hour.

    Weight on ln|V| and arg V is |V|^2 / sigma_K^2. sigma_K = T_sys / sqrt(2 dnu t)
    and the zero-spacing visibility is set to T_sys, so T_sys cancels. The bound
    scales as 1/sqrt(t).
    """

    deriv = _sky_rows(nominal, comps, ks, eq_i, eq_j, True)
    flux_sum = _flux_sum(comps)
    t_s = 3600.0
    n_eq = len(eq_i)
    n_chan = len(ks)
    weights = []
    obs_ln = []
    obs_ph = []
    for eq in range(n_eq):
        w_row = []
        ln_row = []
        ph_row = []
        for channel in range(n_chan):
            ln, ph, _dln, _dph = deriv[eq][channel]
            mag = math.exp(ln)
            sigma_ln = flux_sum / (mag * math.sqrt(2.0 * dnu * t_s))
            w_row.append(1.0 / (sigma_ln * sigma_ln))
            ln_row.append(ln)
            ph_row.append(ph)
        weights.append(w_row)
        obs_ln.append(ln_row)
        obs_ph.append(ph_row)
    normal, _rhs = _accumulate(deriv, xs, eq_i, eq_j, obs_ln, obs_ph, True, weights)
    lower = _factor_pinned(normal, 7, (1, 3, 4, 5, 6), n_ant)
    # Variance of the gauge-fixed position. The contrast for antenna a subtracts
    # the antenna mean, so the translation null does not enter the bound.
    acc = 0.0
    n_par = n_ant * 7
    for ant in range(n_ant):
        for slot in (4, 5, 6):
            rhs = [-1.0 / n_ant if (index % 7) == slot else 0.0 for index in range(n_par)]
            rhs[ant * 7 + slot] += 1.0
            solved = _cholesky_solve(lower, rhs)
            variance = 0.0
            for other in range(n_ant):
                variance += rhs[other * 7 + slot] * solved[other * 7 + slot]
            if variance < 0.0 and variance > -1.0e-18:
                variance = 0.0
            if variance < 0.0:
                raise RuntimeError("position variance is negative")
            acc += variance
    return math.sqrt(acc / n_ant)


def _crlb_hours(rms_1h: float, hours: float) -> float:
    return rms_1h / math.sqrt(hours)


# Hours at which the joint bound is compared with the per-band bound.
JOINT_HOURS = (1000.0, 10000.0)


def _unit_gain_normal(nominal, comps, ks, xs, eq_i, eq_j, dnu: float, t_s: float):
    """Weighted normal matrix at the catalogue and at unit gains.

    The weights match _crlb_one_hour. The matrix is not pinned.
    """

    deriv = _sky_rows(nominal, comps, ks, eq_i, eq_j, True)
    flux_sum = _flux_sum(comps)
    n_eq = len(eq_i)
    n_chan = len(ks)
    weights = []
    obs_ln = []
    obs_ph = []
    for eq in range(n_eq):
        w_row = []
        ln_row = []
        ph_row = []
        for channel in range(n_chan):
            ln, ph, _dln, _dph = deriv[eq][channel]
            mag = math.exp(ln)
            sigma_ln = flux_sum / (mag * math.sqrt(2.0 * dnu * t_s))
            w_row.append(1.0 / (sigma_ln * sigma_ln))
            ln_row.append(ln)
            ph_row.append(ph)
        weights.append(w_row)
        obs_ln.append(ln_row)
        obs_ph.append(ph_row)
    normal, _rhs = _accumulate(deriv, xs, eq_i, eq_j, obs_ln, obs_ph, True, weights)
    return normal


def _marginal_position_fisher(normal: list[list[float]], n_ant: int) -> list[list[float]]:
    """Position information after the per-band degree-1 gains are marginalized.

    The phase and phase-slope gauge is pinned with the same relative ridge as
    the per-band bound. Position slots are left unpinned so each band's
    translation null can be summed before one gauge pin.
    """

    stride = 7
    matrix = [row[:] for row in normal]
    scale = _max_entry(matrix)
    _pin(matrix, stride, (1, 3), n_ant, scale)
    _symmetrize(matrix)
    gain_index: list[int] = []
    pos_index: list[int] = []
    for ant in range(n_ant):
        base = ant * stride
        gain_index.extend(base + slot for slot in range(4))
        pos_index.extend(base + slot for slot in (4, 5, 6))
    n_gain = len(gain_index)
    n_pos = len(pos_index)
    gain = [[matrix[gain_index[row]][gain_index[col]] for col in range(n_gain)] for row in range(n_gain)]
    lower = _cholesky_factor(gain)
    solved_cols = []
    for col in range(n_pos):
        rhs = [matrix[gain_index[row]][pos_index[col]] for row in range(n_gain)]
        solved_cols.append(_cholesky_solve(lower, rhs))
    schur = [[0.0] * n_pos for _ in range(n_pos)]
    for row in range(n_pos):
        for col in range(row, n_pos):
            acc = matrix[pos_index[row]][pos_index[col]]
            column = solved_cols[col]
            for gain_row in range(n_gain):
                acc -= matrix[pos_index[row]][gain_index[gain_row]] * column[gain_row]
            schur[row][col] = acc
            schur[col][row] = acc
    return schur


def _sum_matrices(parts: Sequence[list[list[float]]]) -> list[list[float]]:
    total = [row[:] for row in parts[0]]
    for part in parts[1:]:
        for index, row in enumerate(part):
            dest = total[index]
            for col, value in enumerate(row):
                dest[col] += value
    return total


def _position_contrast_rms(info: list[list[float]], n_ant: int) -> float:
    """Gauge-fixed position RMS of a position Fisher ordered antenna, then x, y, z."""

    lower = _factor_pinned([row[:] for row in info], 3, (0, 1, 2), n_ant)
    acc = 0.0
    n_par = n_ant * 3
    for ant in range(n_ant):
        for slot in (0, 1, 2):
            rhs = [-1.0 / n_ant if (index % 3) == slot else 0.0 for index in range(n_par)]
            rhs[ant * 3 + slot] += 1.0
            solved = _cholesky_solve(lower, rhs)
            variance = 0.0
            for other in range(n_ant):
                variance += rhs[other * 3 + slot] * solved[other * 3 + slot]
            if variance < 0.0 and variance > -1.0e-18:
                variance = 0.0
            if variance < 0.0:
                raise RuntimeError("position variance is negative")
            acc += variance
    return math.sqrt(acc / n_ant)


def _meets_allowance(value_text: str, allowance_text: str) -> str:
    if float(value_text) <= float(allowance_text):
        return "meets"
    return "does not meet"


def _joint_solve(
    pos,
    comps,
    obs_ln,
    obs_ph,
    band,
    cache,
    eq_i,
    eq_j,
    n_ant: int,
    sigma: float,
    weights=None,
    stop_rms: float = 1.0e-9,
    epsilon: float = 0.0,
):
    """Gauss-Newton on positions. Gains are re-solved at the accepted geometry."""

    xs = band["xs"]
    ks = band["ks"]
    cap = MC_ITERS if weights is not None else _iteration_cap(sigma, epsilon)
    current = [list(item) for item in pos]
    for iteration in range(cap):
        if iteration == 0 and weights is None:
            deriv = cache["deriv"]
            rhs = _accumulate(deriv, xs, eq_i, eq_j, obs_ln, obs_ph, True, None, False)[1]
            solved = _solve_factor(cache["factor"], rhs, 7, (1, 3, 4, 5, 6), n_ant)
        else:
            deriv = _sky_rows(current, comps, ks, eq_i, eq_j, True)
            normal, rhs = _accumulate(deriv, xs, eq_i, eq_j, obs_ln, obs_ph, True, weights)
            lower = _factor_pinned(normal, 7, (1, 3, 4, 5, 6), n_ant)
            solved = _solve_factor(lower, rhs, 7, (1, 3, 4, 5, 6), n_ant)
        step = _step_rms(solved, n_ant)
        if step < stop_rms or step < LINE_SEARCH_M:
            _apply_positions(current, solved)
            if step < stop_rms:
                break
            continue
        cost0 = _objective(current, comps, obs_ln, obs_ph, band, eq_i, eq_j, n_ant, weights)
        fraction = 1.0
        accepted = False
        for _attempt in range(8):
            trial = [list(item) for item in current]
            _apply_positions(trial, solved, fraction)
            if _objective(trial, comps, obs_ln, obs_ph, band, eq_i, eq_j, n_ant, weights) < cost0:
                current = trial
                accepted = True
                break
            fraction *= 0.5
        if not accepted or step * fraction < stop_rms:
            break
    gain = _gain_solve(current, comps, obs_ln, obs_ph, band, eq_i, eq_j, n_ant, weights)
    return current, gain, cap


def _objective(pos, comps, obs_ln, obs_ph, band, eq_i, eq_j, n_ant: int, weights=None) -> float:
    """Joint log-domain cost after the exact linear gain solve at these positions."""

    deriv = _sky_rows(pos, comps, band["ks"], eq_i, eq_j, False)
    gain = _gain_solve(pos, comps, obs_ln, obs_ph, band, eq_i, eq_j, n_ant, weights, deriv)
    xs = band["xs"]
    acc = 0.0
    for eq, (i, j) in enumerate(zip(eq_i, eq_j)):
        gi = i * 4
        gj = j * 4
        row = deriv[eq]
        ln_row = obs_ln[eq]
        ph_row = obs_ph[eq]
        weight_row = None if weights is None else weights[eq]
        for channel, x_value in enumerate(xs):
            ln, ph, _dln, _dph = row[channel]
            pred_ln = gain[gi] + gain[gj] + x_value * (gain[gi + 2] + gain[gj + 2]) + ln
            pred_ph = gain[gi + 1] - gain[gj + 1] + x_value * (gain[gi + 3] - gain[gj + 3]) + ph
            ra = ln_row[channel] - pred_ln
            rp = _wrap(ph_row[channel] - pred_ph)
            weight = 1.0 if weight_row is None else weight_row[channel]
            acc += weight * (ra * ra + rp * rp)
    return acc


def _gain_solve(pos, comps, obs_ln, obs_ph, band, eq_i, eq_j, n_ant: int, weights=None, deriv=None) -> list[float]:
    if deriv is None:
        deriv = _sky_rows(pos, comps, band["ks"], eq_i, eq_j, False)
    if weights is None:
        rhs = _accumulate(deriv, band["xs"], eq_i, eq_j, obs_ln, obs_ph, False, None, False)[1]
        return _solve_factor(band["gain_factor"], rhs, 4, (1, 3), n_ant)
    normal, rhs = _accumulate(deriv, band["xs"], eq_i, eq_j, obs_ln, obs_ph, False, weights)
    lower = _factor_pinned(normal, 4, (1, 3), n_ant)
    return _solve_factor(lower, rhs, 4, (1, 3), n_ant)


def _shell_kernels(skies, coords, ctx, band):
    return _wide_shell_kernels(
        skies,
        coords,
        ctx["eq_i"],
        ctx["eq_j"],
        ctx["window"],
        ctx["cosines"],
        ctx["sines"],
        band["geo"].wavelength_m,
        band["geo"].dc_mpc,
        band["geo"].slope_horizon,
        ctx["buffer"],
        band["k_factor"],
        band["period"],
        band["t_sky_mK"],
    )


def _powers(residuals, kernels):
    real, imag = _split(residuals)
    return _wide_powers(real, imag, kernels, N_CHAN)


def _unsmoothed_residuals(vis_rows, eta, phi, ctx):
    residuals = []
    for vis in vis_rows:
        residual, _eps = _solve_vis(
            vis,
            eta,
            phi,
            ctx["eq_i"],
            ctx["eq_j"],
            ctx["eq_g"],
            ctx["group_eqs"],
            ctx["amp_cols"],
            ctx["phase_cols"],
            ctx["amp_basis"],
            ctx["phase_basis"],
            ctx["n_ant"],
            ctx["n_unk"],
        )
        residuals.append(residual)
    return residuals


def _vis_rows(skies, gains, eq_i, eq_j):
    n_chan = len(skies)
    n_eq = len(eq_i)
    rows = []
    for channel in range(n_chan):
        vis = [0j] * n_eq
        for eq in range(n_eq):
            i = eq_i[eq]
            j = eq_j[eq]
            vis[eq] = gains[i] * gains[j].conjugate() * skies[channel][eq]
        rows.append(vis)
    return rows


def _pack_power(power) -> tuple:
    """Flatten the six-cell horizon/buffer sums in window, half order."""

    packed = []
    for window_index in range(2):
        for half_index in range(3):
            packed.append(power[window_index][half_index][0])
            packed.append(power[window_index][half_index][1])
    return tuple(packed)


def _identity_one(ctx, frequency: float) -> dict:
    """Four-source sky, position solving off, smoothing off, foreground-wedge grid."""

    system = ctx["system"]
    band = ctx["bands"][frequency]
    chromatic = _chromatic_rows(
        system,
        ctx["geometry"],
        ctx["buffer"],
        ctx["signal"],
        ctx["amp_cols"],
        ctx["phase_cols"],
        frequencies=(frequency,),
        sigmas=SIGMA_GRID,
    )
    geo = band["geo"]
    equations = system.equations
    totals = {sigma: _zero_grid() for sigma in SIGMA_GRID}
    sum_h = {sigma: 0.0 for sigma in SIGMA_GRID}
    sum_b = {sigma: 0.0 for sigma in SIGMA_GRID}
    for sigma in SIGMA_GRID:
        for index in range(N_REALIZATIONS):
            rng_gains = make_rng("gains", index)
            rng_position = make_rng("position", index, _sigma_tag(sigma), _freq_tag(frequency))
            eta, phi, gains = _draw_gains(rng_gains, ctx["n_ant"])
            coords = _perturb(system.coords, sigma, rng_position)
            skies = []
            vis_rows = []
            for nu in band["nus"]:
                wavenumber = 2.0 * math.pi * nu / C_M_S
                sky_row = [0j] * ctx["n_eq"]
                vis = [0j] * ctx["n_eq"]
                for eq_index, eq in enumerate(equations):
                    dx = coords[eq.i][0] - coords[eq.j][0]
                    dy = coords[eq.i][1] - coords[eq.j][1]
                    real = 0.0
                    imag = 0.0
                    for ell, em, flux in SKY_SOURCES:
                        phase = -wavenumber * (dx * ell + dy * em)
                        real += flux * math.cos(phase)
                        imag += flux * math.sin(phase)
                    sky_value = complex(real, imag)
                    sky_row[eq_index] = sky_value
                    vis[eq_index] = gains[eq.i] * gains[eq.j].conjugate() * sky_value
                skies.append(sky_row)
                vis_rows.append(vis)
            residuals = _unsmoothed_residuals(vis_rows, eta, phi, ctx)
            part_h, part_b, _part_int, _part_all = _exact_baseline_sums(
                residuals,
                skies,
                coords,
                equations,
                ctx["window"],
                ctx["cosines"],
                ctx["sines"],
                geo.wavelength_m,
                geo.dc_mpc,
                geo.slope_horizon,
                ctx["buffer"],
                band["k_factor"],
                band["period"],
                band["t_sky_mK"],
                True,
            )
            sum_h[sigma] += part_h
            sum_b[sigma] += part_b
            real, imag = _split(residuals)
            kernels = _wide_shell_kernels(
                skies,
                coords,
                ctx["eq_i"],
                ctx["eq_j"],
                ctx["window"],
                ctx["cosines"],
                ctx["sines"],
                geo.wavelength_m,
                geo.dc_mpc,
                geo.slope_horizon,
                ctx["buffer"],
                band["k_factor"],
                band["period"],
                band["t_sky_mK"],
            )
            part = _wide_powers(real, imag, kernels, N_CHAN)
            for window_index in range(2):
                for half_index in range(3):
                    totals[sigma][window_index][half_index][0] += part[window_index][half_index][0]
                    totals[sigma][window_index][half_index][1] += part[window_index][half_index][1]
        # Nominal Blackman-Harris half-width 0.05 uses the foreground-wedge sum.
        totals[sigma][0][0][0] = sum_h[sigma]
        totals[sigma][0][0][1] = sum_b[sigma]
    grid = []
    for sigma in SIGMA_GRID:
        for item in _emit_grid(frequency, sigma, METHOD_NONE, totals[sigma], N_REALIZATIONS, ctx["n_eq"]):
            grid.append(
                (
                    sigma,
                    item.half_width,
                    item.window,
                    item.ratio_horizon,
                    item.ratio_buffer,
                )
            )
    chrom = []
    for row in chromatic:
        chrom.append(
            (
                row.sigma_m,
                row.ratio_horizon_shell,
                row.ratio_buffer_shell,
                row.ratio_horizon_integrated,
                row.ratio_chromatic,
                row.epsilon_rms,
                row.leakage_proxy,
            )
        )
    return {"chromatic": chrom, "grid": grid}


def _null_count(eigenvalues: Sequence[float]) -> tuple[int, float, list[float]]:
    largest = max(abs(value) for value in eigenvalues)
    if largest <= 0.0:
        raise RuntimeError("Jacobian normal has no scale")
    ordered = sorted(eigenvalues)
    small = [value for value in ordered if abs(value) <= 1.0e-8 * largest]
    return len(small), largest, ordered[:12]


def _degeneracy(ctx, frequency: float) -> dict:
    """Position Jacobian at one channel, with the sky and with redundant differences only."""

    band = ctx["bands"][frequency]
    channel = band["nearest"]
    wavenumber = band["ks"][channel]
    nominal = ctx["nominal"]
    comps = ctx["truth"]
    eq_i = ctx["eq_i"]
    eq_j = ctx["eq_j"]
    n_ant = ctx["n_ant"]
    deriv = _sky_rows(nominal, comps, (wavenumber,), eq_i, eq_j, True)
    n_pos = n_ant * 3

    def add_row(normal, coeffs):
        for left, (ia, va) in enumerate(coeffs):
            row = normal[ia]
            for ib, vb in coeffs[left:]:
                value = va * vb
                row[ib] += value
                if ib != ia:
                    normal[ib][ia] += value

    sky = [[0.0] * n_pos for _ in range(n_pos)]
    red = [[0.0] * n_pos for _ in range(n_pos)]
    per_eq = []
    for eq, (i, j) in enumerate(zip(eq_i, eq_j)):
        _ln, _ph, dln, dph = deriv[eq][0]
        coeffs_ln = []
        coeffs_ph = []
        for axis in range(3):
            coeffs_ln.append((i * 3 + axis, dln[axis]))
            coeffs_ln.append((j * 3 + axis, -dln[axis]))
            coeffs_ph.append((i * 3 + axis, dph[axis]))
            coeffs_ph.append((j * 3 + axis, -dph[axis]))
        add_row(sky, coeffs_ln)
        add_row(sky, coeffs_ph)
        per_eq.append((coeffs_ln, coeffs_ph))
    for members in ctx["group_eqs"]:
        if len(members) < 2:
            continue
        base = members[0]
        for other in members[1:]:
            for kind in range(2):
                diff: dict[int, float] = {}
                for index, value in per_eq[other][kind]:
                    diff[index] = diff.get(index, 0.0) + value
                for index, value in per_eq[base][kind]:
                    diff[index] = diff.get(index, 0.0) - value
                add_row(red, list(diff.items()))
    sky_eigs = jacobi_eigenvalues(sky, max_sweeps=40)
    red_eigs = jacobi_eigenvalues(red, max_sweeps=40)
    sky_n, sky_max, sky_small = _null_count(sky_eigs)
    red_n, red_max, red_small = _null_count(red_eigs)
    # Unpinned ranks of the joint and gain-only normals, one channel-band system.
    joint = ctx["caches"][frequency][0.0]
    dummy = [[0.0] * N_CHAN for _ in range(ctx["n_eq"])]
    rhs = [0.0] * (n_ant * 7)
    # Rebuild the unpinned joint normal; the cache is already pinned.
    deriv_band = joint["deriv"]
    normal, _rhs = _accumulate(deriv_band, band["xs"], eq_i, eq_j, dummy, dummy, True, None)
    _solved, joint_rank = solve_normal(normal, rhs)
    gain_normal, _rhs = _accumulate(deriv_band, band["xs"], eq_i, eq_j, dummy, dummy, False, None)
    _solved, gain_rank = solve_normal(gain_normal, [0.0] * (n_ant * 4))
    # Cholesky versus elimination on a drawn right-hand side.
    sigma = 1.0e-6
    rng_g = make_rng("gains", 0)
    rng_p = make_rng("position", 0, _sigma_tag(sigma), _freq_tag(frequency))
    _eta, _phi, gains = _draw_gains(rng_g, n_ant)
    truth = _as_xyz(_perturb(ctx["system"].coords, sigma, rng_p))
    obs_ln, obs_ph, _skies, _mags = _observe(truth, gains, comps, band["ks"], eq_i, eq_j)
    rhs = _accumulate(deriv_band, band["xs"], eq_i, eq_j, obs_ln, obs_ph, True, None)[1]
    ge, _rank = solve_normal([row[:] for row in normal], rhs)
    chol = _solve_factor(joint["factor"], rhs, 7, (1, 3, 4, 5, 6), n_ant)
    # ge is unpinned. Compare after the same mean removal.
    for slot in (1, 3, 4, 5, 6):
        mean = sum(ge[ant * 7 + slot] for ant in range(n_ant)) / n_ant
        for ant in range(n_ant):
            ge[ant * 7 + slot] -= mean
    pos_diff = 0.0
    for ant in range(n_ant):
        for slot in (4, 5, 6):
            delta = ge[ant * 7 + slot] - chol[ant * 7 + slot]
            pos_diff += delta * delta
    pos_diff = math.sqrt(pos_diff / n_ant)
    translation = _translation_delta(nominal, comps, band["ks"], eq_i, eq_j)
    rotation_abs, rotation_red = _rotation_split(nominal, comps, wavenumber, eq_i, eq_j, ctx["group_eqs"])
    return {
        "sky_nullity": sky_n,
        "sky_max": sky_max,
        "sky_small": sky_small,
        "red_nullity": red_n,
        "red_max": red_max,
        "red_small": red_small,
        "joint_rank": joint_rank,
        "gain_rank": gain_rank,
        "cholesky_pos_diff": pos_diff,
        "translation": translation,
        "rotation_abs": rotation_abs,
        "rotation_red": rotation_red,
    }


def _translation_delta(pos, comps, ks, eq_i, eq_j) -> float:
    shifted = [[item[0] + 0.25, item[1] - 0.5, item[2] + 0.125] for item in pos]
    left = _sky_rows(pos, comps, ks, eq_i, eq_j, False)
    right = _sky_rows(shifted, comps, ks, eq_i, eq_j, False)
    worst = 0.0
    for eq in range(len(eq_i)):
        for channel in range(len(ks)):
            ln_a, ph_a, _d1, _d2 = left[eq][channel]
            ln_b, ph_b, _d3, _d4 = right[eq][channel]
            worst = max(worst, abs(ln_a - ln_b), abs(_wrap(ph_a - ph_b)))
    return worst


def _rotation_split(pos, comps, wavenumber, eq_i, eq_j, group_eqs) -> tuple[float, float]:
    angle = 1.0e-4
    cv = math.cos(angle)
    sv = math.sin(angle)
    rotated = [[cv * item[0] - sv * item[1], sv * item[0] + cv * item[1], item[2]] for item in pos]
    left = _sky_rows(pos, comps, (wavenumber,), eq_i, eq_j, False)
    right = _sky_rows(rotated, comps, (wavenumber,), eq_i, eq_j, False)
    phases_l = []
    phases_r = []
    worst = 0.0
    for eq in range(len(eq_i)):
        _ln, ph_l, _a, _b = left[eq][0]
        _ln, ph_r, _c, _d = right[eq][0]
        phases_l.append(ph_l)
        phases_r.append(ph_r)
        worst = max(worst, abs(_wrap(ph_l - ph_r)))
    red = 0.0
    for members in group_eqs:
        if len(members) < 2:
            continue
        base = members[0]
        for other in members[1:]:
            before = _wrap(phases_l[other] - phases_l[base])
            after = _wrap(phases_r[other] - phases_r[base])
            red = max(red, abs(_wrap(after - before)))
    return worst, red


def _worker(key: tuple) -> dict:
    if _CTX is None:
        raise RuntimeError("position-cal context was not prepared")
    ctx = _CTX
    freq_index, realization = key
    frequency = clock_frequencies_hz()[freq_index]
    band = ctx["bands"][frequency]
    eq_i = ctx["eq_i"]
    eq_j = ctx["eq_j"]
    n_ant = ctx["n_ant"]
    nominal = ctx["nominal"]
    truth_comps = ctx["truth"]
    out = {
        "frequency": frequency,
        "realization": realization,
        "recovery": [],
        "leak": [],
        "mc": [],
        "identity": None,
        "degeneracy": None,
    }
    if realization == 0:
        out["identity"] = _identity_one(ctx, frequency)
        out["degeneracy"] = _degeneracy(ctx, frequency)
    for sigma in ALL_SIGMAS:
        rng_g = make_rng("gains", realization)
        rng_p = make_rng("position", realization, _sigma_tag(sigma), _freq_tag(frequency))
        eta, phi, gains = _draw_gains(rng_g, n_ant)
        truth = _as_xyz(_perturb(ctx["system"].coords, sigma, rng_p))
        obs_ln, obs_ph, skies, _mags = _observe(truth, gains, truth_comps, band["ks"], eq_i, eq_j)
        initial = _gauge_rms(nominal, truth)
        base = _baseline_rms(nominal, truth, eq_i, eq_j)
        vis_rows = _vis_rows(skies, gains, eq_i, eq_j)
        unsmoothed = _unsmoothed_residuals(vis_rows, eta, phi, ctx)
        kernels = _shell_kernels(skies, truth, ctx, band)
        unsmoothed_power = _powers(unsmoothed, kernels)
        for epsilon in SKY_EPSILONS:
            comps = ctx["models"][epsilon]
            cache = ctx["caches"][frequency][epsilon]
            fixed = _gain_solve(nominal, comps, obs_ln, obs_ph, band, eq_i, eq_j, n_ant, None)
            solved_pos, joint_gain, _cap = _joint_solve(
                nominal,
                comps,
                obs_ln,
                obs_ph,
                band,
                cache,
                eq_i,
                eq_j,
                n_ant,
                sigma,
                None,
                epsilon=epsilon,
            )
            modes = {
                METHOD_NONE: (initial, base, unsmoothed),
                "smooth_fixed": (
                    initial,
                    base,
                    _residual_from_gains(fixed, eta, phi, band["xs"], ctx["amp_basis"], ctx["phase_basis"]),
                ),
                "joint": (
                    _gauge_rms(solved_pos, truth),
                    _baseline_rms(solved_pos, truth, eq_i, eq_j),
                    _residual_from_gains(joint_gain, eta, phi, band["xs"], ctx["amp_basis"], ctx["phase_basis"]),
                ),
            }
            for mode, (rms, brms, residuals) in modes.items():
                out["recovery"].append((mode, sigma, epsilon, rms, brms))
                if mode == METHOD_NONE:
                    power = unsmoothed_power
                else:
                    power = _powers(residuals, kernels)
                out["leak"].append((mode, sigma, epsilon, _pack_power(power)))
    rms_1h = ctx["crlb_1h"][frequency]
    for sigma in MC_SIGMAS:
        rng_g = make_rng("gains", realization)
        rng_p = make_rng("position", realization, _sigma_tag(sigma), _freq_tag(frequency))
        eta, phi, gains = _draw_gains(rng_g, n_ant)
        truth = _as_xyz(_perturb(ctx["system"].coords, sigma, rng_p))
        obs_ln, obs_ph, _skies, mags = _observe(truth, gains, truth_comps, band["ks"], eq_i, eq_j)
        for hours in INTEGRATION_H:
            t_s = hours * 3600.0
            rng_n = make_rng("thermal", realization, _sigma_tag(sigma), _freq_tag(frequency), f"{hours:.0f}")
            noisy_ln = []
            noisy_ph = []
            weights = []
            for eq in range(ctx["n_eq"]):
                i = eq_i[eq]
                j = eq_j[eq]
                ln_row = []
                ph_row = []
                w_row = []
                for channel in range(N_CHAN):
                    sigma_ln = _noise_scale(mags[eq][channel], gains[i], gains[j], ctx["flux_sum"], band["dnu"], t_s)
                    ln_row.append(obs_ln[eq][channel] + rng_n.gauss(0.0, sigma_ln))
                    ph_row.append(obs_ph[eq][channel] + rng_n.gauss(0.0, sigma_ln))
                    w_row.append(1.0 / (sigma_ln * sigma_ln))
                noisy_ln.append(ln_row)
                noisy_ph.append(ph_row)
                weights.append(w_row)
            crlb = _crlb_hours(rms_1h, hours)
            solved_pos, _gain, _cap = _joint_solve(
                nominal,
                truth_comps,
                noisy_ln,
                noisy_ph,
                band,
                ctx["caches"][frequency][0.0],
                eq_i,
                eq_j,
                n_ant,
                sigma,
                weights,
                stop_rms=MC_STEP_FRACTION * crlb,
            )
            out["mc"].append((sigma, hours, _gauge_rms(solved_pos, truth), crlb))
    return out


def _map_workers(keys: Sequence[tuple]) -> list[dict]:
    workers = min(len(keys), multiprocessing.cpu_count() or 1, MAX_WORKERS)
    if workers <= 1:
        return [_worker(key) for key in keys]
    pool_ctx = multiprocessing.get_context("fork")
    with pool_ctx.Pool(processes=workers) as pool:
        return pool.map(_worker, keys, chunksize=1)


def recovery_probe(sigma: float = 1.0e-4, epsilon: float = 0.0, frequency: float = 50.0e6, realization: int = 0) -> float:
    """Gauge-fixed position RMS of one joint solve. Independent of the full sweep."""

    global _CTX
    if _CTX is None:
        _CTX = _prepare_context()
    ctx = _CTX
    band = ctx["bands"][frequency]
    n_ant = ctx["n_ant"]
    rng_g = make_rng("gains", realization)
    rng_p = make_rng("position", realization, _sigma_tag(sigma), _freq_tag(frequency))
    _eta, _phi, gains = _draw_gains(rng_g, n_ant)
    truth = _as_xyz(_perturb(ctx["system"].coords, sigma, rng_p))
    obs_ln, obs_ph, _skies, _mags = _observe(truth, gains, ctx["truth"], band["ks"], ctx["eq_i"], ctx["eq_j"])
    solved, _gain, _cap = _joint_solve(
        ctx["nominal"],
        ctx["models"][epsilon],
        obs_ln,
        obs_ph,
        band,
        ctx["caches"][frequency][epsilon],
        ctx["eq_i"],
        ctx["eq_j"],
        n_ant,
        sigma,
        None,
        epsilon=epsilon,
    )
    return _gauge_rms(solved, truth)


def degeneracy_probe(frequency: float = 50.0e6) -> dict:
    global _CTX
    if _CTX is None:
        _CTX = _prepare_context()
    return _degeneracy(_CTX, frequency)


@dataclass(frozen=True)
class Check:
    name: str
    passed: bool
    detail: str


@dataclass(frozen=True)
class Study:
    rows: tuple[tuple[str, ...], ...]
    checks: tuple[Check, ...]

    @property
    def sane(self) -> bool:
        return all(item.passed for item in self.checks)


def _add(rows, record, item, case, quantity, value, unit, result_class) -> None:
    rows.append((record, item, case, quantity, value, unit, result_class))


def _case_sigma(frequency: float, sigma: float, epsilon: float, mode: str) -> str:
    return (
        f"grid={_grid_name(sigma)};f={_mhz(frequency)};sigma={_num(sigma)};"
        f"eps={_num(epsilon)};mode={mode}"
    )


def _mean(values: Sequence[float]) -> float:
    if not values:
        raise RuntimeError("cannot average an empty sample")
    return sum(values) / len(values)


def _sigma_text(status: str, sigma: float | None) -> str:
    if sigma is None:
        return status
    return _num(sigma)


def _budget_from_ratios(
    frequency: float,
    method: str,
    budget: str,
    target: float,
    samples: Sequence[tuple[float, float]],
) -> BudgetView:
    """Allowance on every positive sigma, including the deployment grid.

    The smoothing-study helper drops deployment sigmas for the unsmoothed
    method. This copy does not. An all-zero series is above the grid.
    """

    ordered = sorted((sigma, ratio) for sigma, ratio in samples if sigma > 0.0)
    positive = [item for item in ordered if item[1] > 0.0]
    if not positive:
        edge = ordered[-1][0] if ordered else None
        return BudgetView(
            sky="diffuse",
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
    rising = _is_rising(ordered)
    if rising:
        raw = _budget_from_points(frequency, budget, target, ordered)
        status = raw.status
        sigma = raw.sigma_m
        lo = raw.lo_sigma_m
        hi = raw.hi_sigma_m
        note = raw.method
        wave = raw.sigma_over_lambda
    else:
        status, sigma, lo, hi, note = _first_upward(ordered, target, frequency, budget)
        wave = None if sigma is None else sigma / wavelength_m(frequency)
        note = "non-monotonic; " + note
    return BudgetView(
        sky="diffuse",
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


def _conservative(frequency: float, mode: str, epsilon: float, samples_by_cell: dict):
    """Minimum allowance across the six shell/window cells."""

    chosen = []
    for name, target, field in BUDGET_SPECS:
        group = []
        horizon = field == "ratio_horizon_shell"
        for half in SHELL_HALVES:
            for window in (WINDOW_BH, WINDOW_MIXED):
                samples = samples_by_cell[(half, window)]
                points = [
                    (sigma, ratio_h if horizon else ratio_b)
                    for sigma, ratio_h, ratio_b in samples
                ]
                view = _budget_from_ratios(frequency, mode, name, target, points)
                group.append((view, half, window))
        winner = min(range(len(group)), key=lambda index: (_allowance_key(group[index][0]), index))
        chosen.append((name, group, group[winner]))
    return chosen


def _identity_budgets(frequency: float, grid_rows: Sequence[tuple]):
    """Same six-cell minimum as the smoothing study, four-source unsmoothed sky."""

    chosen = []
    cells = []
    for name, target, field in BUDGET_SPECS:
        group = []
        for half in SHELL_HALVES:
            for window in (WINDOW_BH, WINDOW_MIXED):
                leaks = []
                for sigma, half_i, window_i, ratio_h, ratio_b in grid_rows:
                    if half_i != half or window_i != window:
                        continue
                    leaks.append(
                        LeakRow(
                            sky=SKY_FOUR,
                            frequency_hz=frequency,
                            sigma_m=sigma,
                            method=METHOD_NONE,
                            ratio_horizon_shell=ratio_h,
                            ratio_buffer_shell=ratio_b,
                            ratio_horizon_integrated=None,
                            ratio_chromatic=None,
                            epsilon_rms=float("nan"),
                            leakage_proxy=None,
                            rms_gain=0.0,
                        )
                    )
                view = _budget_one(frequency, SKY_FOUR, METHOD_NONE, name, target, field, leaks)
                group.append((view, half, window))
                cells.append((name, view, half, window))
        winner = min(range(len(group)), key=lambda index: (_allowance_key(group[index][0]), index))
        chosen.append((name, group[winner]))
    return chosen, cells


def _pr24_budget(chromatic_rows: Sequence[tuple], frequency: float, name: str, target: float, field_index: int):
    points = [(item[0], item[field_index]) for item in chromatic_rows]
    return _budget_from_points(frequency, name, target, points)


def evaluate_study() -> Study:
    global _CTX
    _CTX = _prepare_context()
    ctx = _CTX
    keys = [(freq_index, realization) for freq_index in range(4) for realization in range(N_REAL_DIFFUSE)]
    parts = _map_workers(keys)
    by_freq: dict[float, list[dict]] = {}
    for part in parts:
        by_freq.setdefault(part["frequency"], []).append(part)
    for frequency in by_freq:
        by_freq[frequency].sort(key=lambda item: item["realization"])

    rows: list[tuple[str, ...]] = []
    dex_h, dex_p = _dex_metres()
    placement_rows = list(csv.DictReader(PLACEMENT_CSV.read_text(encoding="utf-8").splitlines()))
    re_place = _re_place_m(placement_rows)
    _add(rows, "anchor", "channels", "", "n_chan", str(N_CHAN), "1", RESULT_PLANNING)
    _add(rows, "anchor", "realizations_identity", "", "n_real", str(N_REALIZATIONS), "1", RESULT_PLANNING)
    _add(rows, "anchor", "realizations_diffuse", "", "n_real", str(N_REAL_DIFFUSE), "1", RESULT_PLANNING)
    _add(rows, "anchor", "diffuse_pixels", "", "count", str(ctx["n_diffuse"]), "1", RESULT_CALCULATED)
    _add(rows, "anchor", "catalogue_sources", "", "count", str(len(SKY_SOURCES)), "1", RESULT_PLANNING)
    _add(rows, "anchor", "poly_degree", "", "degree", "1", "1", RESULT_PLANNING)
    _add(rows, "anchor", "shell_halves", "", "half_width", " ".join(_num(half) for half in SHELL_HALVES), "Mpc^-1", RESULT_PLANNING)
    _add(rows, "anchor", "sigma_grid", "pr24", "sigma_m", " ".join(_num(sigma) for sigma in SIGMA_GRID), "m", RESULT_PLANNING)
    _add(rows, "anchor", "sigma_grid", "deploy", "sigma_m", " ".join(_num(sigma) for sigma in DEPLOY_SIGMAS), "m", RESULT_PLANNING)
    _add(rows, "anchor", "sky_epsilons", "", "epsilon", " ".join(_num(eps) for eps in SKY_EPSILONS), "1", RESULT_PLANNING)
    _add(rows, "anchor", "integration", "", "hours", " ".join(_num(hours) for hours in INTEGRATION_H), "h", RESULT_PLANNING)
    _add(rows, "anchor", "re_place", "", "sigma_m", _num(re_place), "m", RESULT_CALCULATED)
    _add(rows, "anchor", "dex", "location", "sigma_m", _num(dex_h), "m", RESULT_PUBLISHED)
    _add(rows, "anchor", "dex", "planarity", "sigma_m", _num(dex_p), "m", RESULT_PUBLISHED)
    _add(rows, "anchor", "dec009_low", "", "sigma_m", _num(DEC009_LOW_M), "m", RESULT_PLANNING)
    _add(rows, "anchor", "dec009_high", "", "sigma_m", _num(DEC009_HIGH_M), "m", RESULT_PLANNING)
    _add(rows, "anchor", "hera_low", "", "sigma_m", _num(HERA_LOW_M), "m", RESULT_PUBLISHED)
    _add(rows, "anchor", "hera_fiducial", "", "sigma_m", _num(HERA_MID_M), "m", RESULT_PUBLISHED)
    _add(rows, "anchor", "hera_high", "", "sigma_m", _num(HERA_HIGH_M), "m", RESULT_PUBLISHED)
    _add(rows, "anchor", "pr25_largest", "", "sigma_m", PR25_LARGEST, "m", RESULT_CALCULATED)
    for mhz, text in PR25_HORIZON.items():
        _add(rows, "anchor", "pr25_poly1_horizon_snr1", f"f={mhz}", "sigma_m", text, "m", RESULT_CALCULATED)
    _add(rows, "anchor", "gauge", "", "removed", "mean beta, mean delta, mean x, mean y, mean z", "text", RESULT_CALCULATED)
    _add(rows, "anchor", "ridge", "", "relative", format_sci(RIDGE_REL), "1", RESULT_PLANNING)
    _add(rows, "anchor", "line_search", "", "step_m", _num(LINE_SEARCH_M), "m", RESULT_PLANNING)
    _add(rows, "anchor", "mc_iterations", "", "count", str(MC_ITERS), "1", RESULT_PLANNING)
    _add(rows, "anchor", "mc_step_fraction", "", "fraction", _num(MC_STEP_FRACTION), "1", RESULT_PLANNING)

    checks: list[Check] = []
    store = {
        "recovery": {},
        "leak": {},
        "allow": {},
        "thermal": {},
        "degeneracy": {},
        "identity_headline": {},
        "identity_pin": False,
    }

    for frequency in clock_frequencies_hz():
        parts_f = by_freq[frequency]
        ident = parts_f[0]["identity"]
        deg = parts_f[0]["degeneracy"]
        store["degeneracy"][frequency] = deg
        case_f = f"f={_mhz(frequency)}"
        _add(rows, "degeneracy", "sky", case_f, "nullity", str(deg["sky_nullity"]), "1", RESULT_CALCULATED)
        _add(rows, "degeneracy", "sky", case_f, "eigen_max", format_sci(deg["sky_max"]), "1", RESULT_CALCULATED)
        _add(
            rows,
            "degeneracy",
            "sky",
            case_f,
            "eigen_small",
            " ".join(format_sci(value) for value in deg["sky_small"][:6]),
            "1",
            RESULT_CALCULATED,
        )
        _add(rows, "degeneracy", "redundant", case_f, "nullity", str(deg["red_nullity"]), "1", RESULT_CALCULATED)
        _add(rows, "degeneracy", "redundant", case_f, "eigen_max", format_sci(deg["red_max"]), "1", RESULT_CALCULATED)
        _add(
            rows,
            "degeneracy",
            "redundant",
            case_f,
            "eigen_small",
            " ".join(format_sci(value) for value in deg["red_small"][:10]),
            "1",
            RESULT_CALCULATED,
        )
        _add(rows, "degeneracy", "joint", case_f, "rank", str(deg["joint_rank"]), "1", RESULT_CALCULATED)
        _add(rows, "degeneracy", "gain", case_f, "rank", str(deg["gain_rank"]), "1", RESULT_CALCULATED)
        _add(rows, "degeneracy", "cholesky", case_f, "pos_diff_m", format_sci(deg["cholesky_pos_diff"]), "m", RESULT_CALCULATED)
        _add(rows, "degeneracy", "translation", case_f, "max_abs", format_sci(deg["translation"]), "1", RESULT_CALCULATED)
        _add(rows, "degeneracy", "rotation", case_f, "max_abs_phase", format_sci(deg["rotation_abs"]), "rad", RESULT_CALCULATED)
        _add(rows, "degeneracy", "rotation", case_f, "redundant_phase", format_sci(deg["rotation_red"]), "rad", RESULT_CALCULATED)

        for item in ident["chromatic"]:
            sigma, ratio_h, ratio_b, ratio_int, ratio_all, eps, proxy = item
            case = f"f={_mhz(frequency)};sigma={_num(sigma)}"
            ratio_text = format_sci(ratio_h)
            if _mhz(frequency) == "5.000000" and sigma == 1.0e-10:
                store["identity_pin"] = ratio_text == "4.709e-5"
            _add(rows, "chromatic", "horizon_shell", case, "ratio", ratio_text, "1", RESULT_CALCULATED)
            _add(rows, "chromatic", "buffer_shell", case, "ratio", format_sci(ratio_b), "1", RESULT_CALCULATED)
            _add(rows, "chromatic", "horizon_integrated", case, "ratio", format_sci(ratio_int), "1", RESULT_CALCULATED)
            _add(rows, "chromatic", "all", case, "ratio", format_sci(ratio_all), "1", RESULT_CALCULATED)
            _add(rows, "chromatic", "proxy", case, "leakage", format_sci(proxy), "1", RESULT_CALCULATED)
            _add(rows, "chromatic", "epsilon", case, "epsilon_rms", format_sci(eps), "1", RESULT_CALCULATED)
        pr24 = {
            BUDGET_H1: _pr24_budget(ident["chromatic"], frequency, BUDGET_H1, 1.0, 1),
            BUDGET_H5: _pr24_budget(ident["chromatic"], frequency, BUDGET_H5, 0.2, 1),
            BUDGET_B1: _pr24_budget(ident["chromatic"], frequency, BUDGET_B1, 1.0, 2),
            BUDGET_B5: _pr24_budget(ident["chromatic"], frequency, BUDGET_B5, 0.2, 2),
        }
        for name, budget in pr24.items():
            case = f"f={_mhz(frequency)};budget={name}"
            _add(rows, "budget", name, case, "status", budget.status, "text", RESULT_CALCULATED)
            _add(rows, "budget", name, case, "target", _num(budget.target), "1", RESULT_PLANNING)
            _add(rows, "budget", name, case, "sigma_m", _sigma_text(budget.status, budget.sigma_m), "m", RESULT_CALCULATED)
            waves = _num(budget.sigma_over_lambda) if budget.sigma_over_lambda is not None else budget.status
            _add(rows, "budget", name, case, "sigma_over_lambda", waves, "1", RESULT_CALCULATED)
        headlines, cells = _identity_budgets(frequency, ident["grid"])
        for name, view, half, window in cells:
            case = (
                f"f={_mhz(frequency)};method={METHOD_NONE};budget={name};"
                f"half={_num(half)};window={window}"
            )
            _add(rows, "grid_budget", METHOD_NONE, case, "status", view.status, "text", RESULT_CALCULATED)
            _add(rows, "grid_budget", METHOD_NONE, case, "sigma_m", _sigma_text(view.status, view.sigma_m), "m", RESULT_CALCULATED)
        for name, (view, half, window) in headlines:
            case = f"f={_mhz(frequency)};method={METHOD_NONE};budget={name}"
            _add(rows, "headline", METHOD_NONE, case, "status", view.status, "text", RESULT_CALCULATED)
            _add(rows, "headline", METHOD_NONE, case, "sigma_m", _sigma_text(view.status, view.sigma_m), "m", RESULT_CALCULATED)
            _add(rows, "headline", METHOD_NONE, case, "half_width", _num(half), "Mpc^-1", RESULT_PLANNING)
            _add(rows, "headline", METHOD_NONE, case, "window", window, "text", RESULT_PLANNING)
            nominal = pr24[name]
            if view.status == "inside" and nominal.status == "inside" and view.sigma_m and nominal.sigma_m:
                _add(
                    rows,
                    "headline",
                    METHOD_NONE,
                    case,
                    "ratio_to_pr24",
                    format_sci(view.sigma_m / nominal.sigma_m),
                    "1",
                    RESULT_CALCULATED,
                )
            store["identity_headline"][(frequency, name)] = (view, half, window, nominal)

        # Average recovery and leakage over the diffuse realizations.
        rec_bucket: dict[tuple, list] = {}
        leak_bucket: dict[tuple, list] = {}
        for part in parts_f:
            for mode, sigma, epsilon, rms, brms in part["recovery"]:
                rec_bucket.setdefault((mode, sigma, epsilon), []).append((rms, brms))
            for mode, sigma, epsilon, packed in part["leak"]:
                leak_bucket.setdefault((mode, sigma, epsilon), []).append(packed)
        for mode in MODES:
            for epsilon in SKY_EPSILONS:
                cell_samples = {(half, window): [] for half in SHELL_HALVES for window in (WINDOW_BH, WINDOW_MIXED)}
                for sigma in ALL_SIGMAS:
                    rms, brms = _mean_pair(rec_bucket[(mode, sigma, epsilon)])
                    store["recovery"][(frequency, mode, sigma, epsilon)] = (rms, brms)
                    case = _case_sigma(frequency, sigma, epsilon, mode)
                    _add(rows, "recovery", mode, case, "position_rms_m", format_sci(rms), "m", RESULT_CALCULATED)
                    _add(rows, "recovery", mode, case, "baseline_rms_m", format_sci(brms), "m", RESULT_CALCULATED)
                    packed = _mean_pack(leak_bucket[(mode, sigma, epsilon)])
                    flat = 0
                    for window_index, window in enumerate((WINDOW_BH, WINDOW_MIXED)):
                        for half_index, half in enumerate(SHELL_HALVES):
                            ratio_h = packed[flat] / float(N_REAL_DIFFUSE * ctx["n_eq"]) / D2S_MK2
                            ratio_b = packed[flat + 1] / float(N_REAL_DIFFUSE * ctx["n_eq"]) / D2S_MK2
                            flat += 2
                            # Budget from the printed ratios so a reader of the CSV
                            # recovers the same allowance. Full precision stays in store.
                            ratio_h_text = format_sci(ratio_h)
                            ratio_b_text = format_sci(ratio_b)
                            cell_samples[(half, window)].append((sigma, float(ratio_h_text), float(ratio_b_text)))
                            case_c = f"{case};half={_num(half)};window={window}"
                            _add(rows, "leak", mode, case_c, "horizon_shell", ratio_h_text, "1", RESULT_CALCULATED)
                            _add(rows, "leak", mode, case_c, "buffer_shell", ratio_b_text, "1", RESULT_CALCULATED)
                            store["leak"][(frequency, mode, sigma, epsilon, half, window)] = (ratio_h, ratio_b)
                conservative = _conservative(frequency, mode, epsilon, cell_samples)
                for name, _group, (view, half, window) in conservative:
                    case_a = f"f={_mhz(frequency)};eps={_num(epsilon)};mode={mode};budget={name}"
                    _add(rows, "allowance", mode, case_a, "status", view.status, "text", RESULT_CALCULATED)
                    _add(rows, "allowance", mode, case_a, "sigma_m", _sigma_text(view.status, view.sigma_m), "m", RESULT_CALCULATED)
                    _add(rows, "allowance", mode, case_a, "half_width", _num(half), "Mpc^-1", RESULT_PLANNING)
                    _add(rows, "allowance", mode, case_a, "window", window, "text", RESULT_PLANNING)
                    store["allow"][(frequency, mode, epsilon, name)] = (view, half, window)

        mc_bucket: dict[tuple, list] = {}
        for part in parts_f:
            for sigma, hours, rms, crlb in part["mc"]:
                mc_bucket.setdefault((sigma, hours), []).append((rms, crlb))
        for sigma in MC_SIGMAS:
            for hours in INTEGRATION_H:
                rms, crlb = _mean_pair(mc_bucket[(sigma, hours)])
                case = f"f={_mhz(frequency)};sigma={_num(sigma)};hours={_num(hours)}"
                _add(rows, "thermal", "mc", case, "position_rms_m", format_sci(rms), "m", RESULT_CALCULATED)
                _add(rows, "thermal", "crlb", case, "position_rms_m", format_sci(crlb), "m", RESULT_CALCULATED)
                store["thermal"][(frequency, sigma, hours)] = (rms, crlb)

    _verdicts(rows, store)
    checks.extend(_checks(store, ctx))
    for item in checks:
        _add(rows, "check", item.name, "", "status", "pass" if item.passed else "fail", "text", RESULT_CALCULATED)
        _add(rows, "check", item.name, "", "detail", item.detail, "text", RESULT_CALCULATED)
    _append_joint_crlb(rows, store, float(ctx["crlb_joint_1h"]))
    return Study(tuple(rows), tuple(checks))


def _mean_pair(pairs: Sequence[tuple[float, float]]) -> tuple[float, float]:
    return _mean([item[0] for item in pairs]), _mean([item[1] for item in pairs])


def _mean_pack(packs: Sequence[Sequence[float]]) -> list[float]:
    width = len(packs[0])
    return [sum(pack[index] for pack in packs) for index in range(width)]


def _allowance_meets(view, length: float) -> bool:
    if view.status == "above":
        return True
    if view.status == "inside" and view.sigma_m is not None and view.sigma_m >= length:
        return True
    return False


def _largest_epsilon(store, frequency: float, mode: str, budget: str, length: float) -> float | None:
    found = None
    for epsilon in SKY_EPSILONS:
        view, _half, _window = store["allow"][(frequency, mode, epsilon, budget)]
        if _allowance_meets(view, length):
            found = epsilon
    return found


def _largest_epsilon_all(store, frequency: float, mode: str, length: float) -> float | None:
    """Largest epsilon whose horizon and buffer allowances, at SNR 1 and 5, meet length."""

    names = (BUDGET_H1, BUDGET_H5, BUDGET_B1, BUDGET_B5)
    found = None
    for epsilon in SKY_EPSILONS:
        meets = True
        for name in names:
            view, _half, _window = store["allow"][(frequency, mode, epsilon, name)]
            if not _allowance_meets(view, length):
                meets = False
                break
        if meets:
            found = epsilon
    return found


def _hours_at_or_below(store, frequency: float, sigma: float, length: float, kind: int) -> float | None:
    found = None
    for hours in INTEGRATION_H:
        value = store["thermal"][(frequency, sigma, hours)][kind]
        if value <= length:
            found = hours if found is None else min(found, hours)
    return found


def _verdicts(rows, store) -> None:
    for frequency in clock_frequencies_hz():
        mhz = _mhz(frequency)
        pr25 = PR25_HORIZON[mhz]
        pr25_m = float(pr25)
        joint = store["allow"][(frequency, "joint", 0.0, BUDGET_H1)][0]
        smooth = store["allow"][(frequency, "smooth_fixed", 0.0, BUDGET_H1)][0]
        plain = store["allow"][(frequency, METHOD_NONE, 0.0, BUDGET_H1)][0]
        rms_005 = store["recovery"][(frequency, "joint", 0.05, 0.0)][0]
        rms_020 = store["recovery"][(frequency, "joint", 0.20, 0.0)][0]
        rms_eps = store["recovery"][(frequency, "joint", 0.05, 1.0e-2)][0]
        base_005 = store["recovery"][(frequency, METHOD_NONE, 0.05, 0.0)][0]
        eps_005 = _largest_epsilon(store, frequency, "joint", BUDGET_H1, DEC009_LOW_M)
        eps_all = _largest_epsilon_all(store, frequency, "joint", DEC009_LOW_M)
        eps_pr25 = _largest_epsilon(store, frequency, "joint", BUDGET_H1, pr25_m)
        crlb_1000 = store["thermal"][(frequency, 0.05, 1000.0)][1]
        mc_1000 = store["thermal"][(frequency, 0.05, 1000.0)][0]
        hours_pr25 = _hours_at_or_below(store, frequency, 0.05, pr25_m, 1)
        hours_dec = _hours_at_or_below(store, frequency, 0.05, DEC009_LOW_M, 1)
        h5 = store["allow"][(frequency, "joint", 0.0, BUDGET_H5)][0]
        b1 = store["allow"][(frequency, "joint", 0.0, BUDGET_B1)][0]
        b5 = store["allow"][(frequency, "joint", 0.0, BUDGET_B5)][0]
        leak_small = store["leak"][(frequency, "joint", 1.0e-6, 0.0, SHELL_HALVES[0], WINDOW_BH)]
        leak_place = store["leak"][(frequency, "joint", 0.05, 0.0, SHELL_HALVES[0], WINDOW_BH)]
        leak_bias = store["leak"][(frequency, "joint", 0.05, 1.0e-2, SHELL_HALVES[0], WINDOW_BH)]
        case = f"f={mhz}"
        _add(rows, "verdict", "joint", case, "recovered_0.05_m", format_sci(rms_005), "m", RESULT_CALCULATED)
        _add(rows, "verdict", "joint", case, "recovered_0.20_m", format_sci(rms_020), "m", RESULT_CALCULATED)
        _add(rows, "verdict", "joint", case, "initial_0.05_m", format_sci(base_005), "m", RESULT_CALCULATED)
        _add(rows, "verdict", "joint", case, "recovered_eps_1e-2", format_sci(rms_eps), "m", RESULT_CALCULATED)
        _add(rows, "verdict", "joint", case, "allow_h1_status", joint.status, "text", RESULT_CALCULATED)
        _add(rows, "verdict", "joint", case, "allow_h1_m", _sigma_text(joint.status, joint.sigma_m), "m", RESULT_CALCULATED)
        _add(rows, "verdict", "joint", case, "allow_h5_m", _sigma_text(h5.status, h5.sigma_m), "m", RESULT_CALCULATED)
        _add(rows, "verdict", "joint", case, "allow_b1_m", _sigma_text(b1.status, b1.sigma_m), "m", RESULT_CALCULATED)
        _add(rows, "verdict", "joint", case, "allow_b5_m", _sigma_text(b5.status, b5.sigma_m), "m", RESULT_CALCULATED)
        _add(rows, "verdict", "joint", case, "leak_h_1e-6_eps0", format_sci(leak_small[0]), "1", RESULT_CALCULATED)
        _add(rows, "verdict", "joint", case, "leak_b_1e-6_eps0", format_sci(leak_small[1]), "1", RESULT_CALCULATED)
        _add(rows, "verdict", "joint", case, "leak_h_0.05_eps0", format_sci(leak_place[0]), "1", RESULT_CALCULATED)
        _add(rows, "verdict", "joint", case, "leak_b_0.05_eps0", format_sci(leak_place[1]), "1", RESULT_CALCULATED)
        _add(rows, "verdict", "joint", case, "leak_h_0.05_eps1e-2", format_sci(leak_bias[0]), "1", RESULT_CALCULATED)
        _add(rows, "verdict", "joint", case, "leak_b_0.05_eps1e-2", format_sci(leak_bias[1]), "1", RESULT_CALCULATED)
        _add(rows, "verdict", "smooth_fixed", case, "allow_h1_m", _sigma_text(smooth.status, smooth.sigma_m), "m", RESULT_CALCULATED)
        _add(rows, "verdict", METHOD_NONE, case, "allow_h1_m", _sigma_text(plain.status, plain.sigma_m), "m", RESULT_CALCULATED)
        _add(rows, "verdict", "joint", case, "pr25_poly1_h1_m", pr25, "m", RESULT_CALCULATED)
        _add(rows, "verdict", "crlb", case, "rms_1000h_m", format_sci(crlb_1000), "m", RESULT_CALCULATED)
        _add(rows, "verdict", "mc", case, "rms_1000h_m", format_sci(mc_1000), "m", RESULT_CALCULATED)
        _add(rows, "verdict", "joint", case, "eps_meets_0.05m", _num(eps_005) if eps_005 is not None else "none", "1", RESULT_CALCULATED)
        _add(
            rows,
            "verdict",
            "joint",
            case,
            "eps_meets_all_0.05m",
            _num(eps_all) if eps_all is not None else "none",
            "1",
            RESULT_CALCULATED,
        )
        _add(
            rows,
            "verdict",
            "joint",
            case,
            "eps_meets_pr25",
            _num(eps_pr25) if eps_pr25 is not None else "none",
            "1",
            RESULT_CALCULATED,
        )
        _add(
            rows,
            "verdict",
            "crlb",
            case,
            "hours_below_pr25",
            _num(hours_pr25) if hours_pr25 is not None else "none",
            "h",
            RESULT_CALCULATED,
        )
        _add(
            rows,
            "verdict",
            "crlb",
            case,
            "hours_below_0.05m",
            _num(hours_dec) if hours_dec is not None else "none",
            "h",
            RESULT_CALCULATED,
        )
        closes_noise = rms_020 < pr25_m and rms_005 < pr25_m
        closes_leak = _allowance_meets(joint, DEC009_HIGH_M)
        _add(rows, "verdict", "joint", case, "noiseless_rms_inside_pr25", "yes" if closes_noise else "no", "text", RESULT_CALCULATED)
        _add(rows, "verdict", "joint", case, "leak_meets_dec009_high", "yes" if closes_leak else "no", "text", RESULT_CALCULATED)


def _append_joint_crlb(rows, store, joint_1h: float) -> None:
    """Append the shared-position bound. Existing rows stay above this block."""

    for hours in JOINT_HOURS:
        joint_text = format_sci(_crlb_hours(joint_1h, hours))
        _add(
            rows,
            "joint_crlb",
            "shared",
            f"hours={_num(hours)}",
            "position_rms_m",
            joint_text,
            "m",
            RESULT_CALCULATED,
        )
        for frequency in clock_frequencies_hz():
            mhz = _mhz(frequency)
            per_text = format_sci(store["thermal"][(frequency, 0.05, hours)][1])
            allowance = PR25_HORIZON[mhz]
            case = f"f={mhz};hours={_num(hours)}"
            _add(rows, "joint_crlb", "per_band", case, "position_rms_m", per_text, "m", RESULT_CALCULATED)
            _add(
                rows,
                "joint_crlb",
                "per_band",
                case,
                "meets_pr25",
                _meets_allowance(per_text, allowance),
                "text",
                RESULT_CALCULATED,
            )
            _add(rows, "joint_crlb", "shared", case, "position_rms_m", joint_text, "m", RESULT_CALCULATED)
            _add(rows, "joint_crlb", "shared", case, "allowance_m", allowance, "m", RESULT_CALCULATED)
            _add(
                rows,
                "joint_crlb",
                "shared",
                case,
                "meets_pr25",
                _meets_allowance(joint_text, allowance),
                "text",
                RESULT_CALCULATED,
            )


def _checks(store, ctx) -> list[Check]:
    checks = []
    sky_ok = all(item["sky_nullity"] == 3 for item in store["degeneracy"].values())
    red_ok = all(item["red_nullity"] == 9 for item in store["degeneracy"].values())
    joint_ok = all(item["joint_rank"] == 163 for item in store["degeneracy"].values())
    gain_ok = all(item["gain_rank"] == 94 for item in store["degeneracy"].values())
    trans_ok = all(item["translation"] < 1.0e-9 for item in store["degeneracy"].values())
    rot_ok = all(
        item["rotation_abs"] > 1.0e-6 and item["rotation_red"] < 1.0e-8 for item in store["degeneracy"].values()
    )
    chol_ok = all(item["cholesky_pos_diff"] < 1.0e-8 for item in store["degeneracy"].values())
    checks.append(Check("nullspace_sky", sky_ok, "position Jacobian with the sky model has nullity 3"))
    checks.append(Check("nullspace_redundant", red_ok, "redundant-difference position Jacobian has nullity 9"))
    checks.append(Check("joint_rank", joint_ok, "unpinned joint rank 163"))
    checks.append(Check("gain_rank", gain_ok, "unpinned gain-only rank 94"))
    checks.append(Check("translation", trans_ok, "a rigid translation leaves sky visibilities unchanged"))
    checks.append(Check("rotation", rot_ok, "a sky model breaks rotation; redundant differences do not"))
    checks.append(Check("cholesky_gauge", chol_ok, "ridge Cholesky matches elimination after the mean gauge"))
    beat = True
    details = []
    for frequency in clock_frequencies_hz():
        for sigma in ALL_SIGMAS:
            joint = store["recovery"][(frequency, "joint", sigma, 0.0)][0]
            initial = store["recovery"][(frequency, METHOD_NONE, sigma, 0.0)][0]
            if not joint < initial:
                beat = False
                details.append(f"{_mhz(frequency)} {_num(sigma)}")
    checks.append(
        Check(
            "joint_beats_initial",
            beat,
            "epsilon 0 joint RMS is below the unsolved RMS" if beat else " ".join(details),
        )
    )
    scale_ok = True
    for frequency in clock_frequencies_hz():
        base = store["thermal"][(frequency, 0.05, 1.0)][1]
        for hours in INTEGRATION_H:
            got = store["thermal"][(frequency, 0.05, hours)][1]
            expect = base / math.sqrt(hours)
            if abs(got - expect) > 1.0e-12 * max(1.0, expect):
                scale_ok = False
    checks.append(Check("crlb_scales", scale_ok, "CRLB position RMS scales as 1/sqrt(hours)"))
    checks.append(Check("identity_pin", bool(store["identity_pin"]), "5 MHz sigma 1e-10 horizon ratio is 4.709e-5"))
    joint_1h = float(ctx["crlb_joint_1h"])
    tighter = True
    joint_scale = True
    flags = True
    for hours in JOINT_HOURS:
        joint = _crlb_hours(joint_1h, hours)
        joint_text = format_sci(joint)
        best = min(store["thermal"][(frequency, 0.05, hours)][1] for frequency in clock_frequencies_hz())
        if joint > best * (1.0 + 1.0e-9):
            tighter = False
        expect = joint_1h / math.sqrt(hours)
        if abs(joint - expect) > 1.0e-12 * max(1.0, expect):
            joint_scale = False
        for frequency in clock_frequencies_hz():
            per_text = format_sci(store["thermal"][(frequency, 0.05, hours)][1])
            allowance = PR25_HORIZON[_mhz(frequency)]
            if _meets_allowance(per_text, allowance) not in {"meets", "does not meet"}:
                flags = False
            if _meets_allowance(joint_text, allowance) not in {"meets", "does not meet"}:
                flags = False
            if (float(per_text) <= float(allowance)) != (_meets_allowance(per_text, allowance) == "meets"):
                flags = False
            if (float(joint_text) <= float(allowance)) != (_meets_allowance(joint_text, allowance) == "meets"):
                flags = False
    checks.append(Check("joint_crlb_tighter", tighter, "joint multi-band CRLB is no larger than the best per-band CRLB"))
    checks.append(Check("joint_crlb_scales", joint_scale, "joint multi-band CRLB scales as 1/sqrt(hours)"))
    checks.append(Check("joint_crlb_flags", flags, "reported meets flags match the PR #25 allowances"))
    return checks


def _md_row(cells: Sequence[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def _table(headers: Sequence[str], body: Sequence[Sequence[str]]) -> str:
    lines = [_md_row(headers), _md_row(["---"] * len(headers))]
    lines.extend(_md_row(row) for row in body)
    return "\n".join(lines)


def _index(rows: Sequence[tuple[str, ...]]) -> dict[tuple[str, str, str, str], str]:
    return {(row[0], row[1], row[2], row[3]): row[4] for row in rows}


def _hours_prose(hours: float) -> str:
    return str(int(hours))


def _epsilon_grid_sentence() -> str:
    grid = ", ".join(_num(eps) for eps in SKY_EPSILONS)
    return (
        f"The epsilon grid is decade-spaced ({grid}; planning estimate), "
        "so these tolerances are resolved only to within a decade (calculated)."
    )


def _cap_residual_sentence(idx) -> str:
    frequency = 50.0e6
    mhz = _mhz(frequency)

    def recovered(sigma: float) -> str:
        case = _case_sigma(frequency, sigma, 0.0, "joint")
        return idx[("recovery", "joint", case, "position_rms_m")]

    allowance = idx[("verdict", "joint", f"f={mhz}", "pr25_poly1_h1_m")]
    cap_small = _iteration_cap(1.0e-5, 0.0)
    cap_mid = _iteration_cap(1.0e-4, 0.0)
    return (
        f"At {mhz} MHz and epsilon = 0 the joint recovered RMS is "
        f"{recovered(1.0e-7)} m at sigma {_num(1.0e-7)} m, "
        f"{recovered(1.0e-6)} m at {_num(1.0e-6)} m, and "
        f"{recovered(1.0e-5)} m at {_num(1.0e-5)} m, "
        f"against {recovered(0.20)} m at {_num(0.20)} m (calculated). "
        "That elevation is an iteration-cap residual, not a stopping-tolerance residual. "
        f"At epsilon = 0 the cap is {cap_small} when sigma is at most {_num(1.0e-5)} m "
        f"and {cap_mid} at {_num(1.0e-4)} m. "
        f"The residual stays far below the PR #25 allowance of {allowance} m at this frequency (calculated)."
    )


def _per_band_meet_sentence(idx) -> str:
    met = []
    missed = []
    for hours in JOINT_HOURS:
        for frequency in clock_frequencies_hz():
            mhz = _mhz(frequency)
            case = f"f={mhz};hours={_num(hours)}"
            flag = idx[("joint_crlb", "per_band", case, "meets_pr25")]
            label = f"{mhz} MHz at {_hours_prose(hours)} h"
            if flag == "meets":
                met.append(label)
            else:
                missed.append(label)
    return (
        "The per-band bound meets the PR #25 allowance at "
        + ", ".join(met)
        + ", and does not meet it at "
        + ", ".join(missed)
        + " (calculated)."
    )


def _joint_change_sentence(idx) -> str:
    changed = []
    for hours in JOINT_HOURS:
        for frequency in clock_frequencies_hz():
            mhz = _mhz(frequency)
            case = f"f={mhz};hours={_num(hours)}"
            per_flag = idx[("joint_crlb", "per_band", case, "meets_pr25")]
            joint_flag = idx[("joint_crlb", "shared", case, "meets_pr25")]
            if per_flag != joint_flag:
                changed.append(
                    f"{mhz} MHz at {_hours_prose(hours)} h ({per_flag} per band, {joint_flag} for the joint bound)"
                )
    if not changed:
        return "The joint bound does not change any per-band meet or does-not-meet result on this grid (calculated)."
    return "The joint bound changes the per-band result at " + "; ".join(changed) + " (calculated)."


def _joint_section(idx) -> list[str]:
    body = []
    for hours in JOINT_HOURS:
        for frequency in clock_frequencies_hz():
            mhz = _mhz(frequency)
            case = f"f={mhz};hours={_num(hours)}"
            body.append(
                (
                    mhz,
                    _num(hours),
                    idx[("joint_crlb", "per_band", case, "position_rms_m")],
                    idx[("joint_crlb", "shared", case, "position_rms_m")],
                    idx[("joint_crlb", "shared", case, "allowance_m")],
                    idx[("joint_crlb", "per_band", case, "meets_pr25")],
                    idx[("joint_crlb", "shared", case, "meets_pr25")],
                )
            )
    return [
        "## Joint multi-band Cramér-Rao bound",
        "",
        "Element positions are shared across the four clock bands. "
        "Each band keeps its own degree-1 log-gain. "
        "The bands are independent measurements, so the joint Fisher information for the shared positions "
        "is the sum of the per-band position information after those gains are marginalized (calculated). "
        "The per-band information uses the same unit-gain, catalogue, gauge-fixed Fisher matrix as the per-band bound. "
        "The joint figure is a Cramér-Rao bound for that shared-position model. "
        "It is not a demonstrated solver result. The solver in this study solves each band separately.",
        "",
        _per_band_meet_sentence(idx),
        "",
        _table(
            [
                "MHz",
                "hours",
                "per-band CRLB (m)",
                "joint CRLB (m)",
                "PR #25 allowance (m)",
                "per-band",
                "joint",
            ],
            body,
        ),
        "",
        "Every entry in the table is calculated. "
        "A meets entry means the printed bound is at or below the printed PR #25 degree-1 conservative horizon allowance. "
        + _joint_change_sentence(idx),
        "",
    ]


def render_markdown(study: Study) -> str:
    idx = _index(study.rows)
    lines = [
        "# Joint position and smooth-gain calibration (v1)",
        "",
        "Question: does a joint solve for element positions and degree-1 complex log-gains, "
        "fit to a diffuse-plus-point sky, bring residual position error and chromatic leakage "
        "inside the conservative allowances of the smoothing study?",
        "",
        "Smoothness is inside the least-squares objective. A per-channel redundant solve is not smoothed afterwards. "
        "Three modes share the diffuse sky: unsmoothed (positions fixed, one gain per channel), "
        "smooth_fixed (degree-1 log-gains, positions fixed at the catalogue), and joint (degree-1 log-gains and positions). "
        f"The diffuse sweep uses {idx[('anchor', 'realizations_diffuse', '', 'n_real')]} realizations (planning estimate). "
        f"Identity on the four-source sky uses {idx[('anchor', 'realizations_identity', '', 'n_real')]} realizations (planning estimate).",
        "",
        "## Anchors",
        "",
        _table(
            ["item", "value", "unit", "class"],
            [
                ("diffuse pixels", idx[("anchor", "diffuse_pixels", "", "count")], "1", "calculated"),
                ("catalogue sources", idx[("anchor", "catalogue_sources", "", "count")], "1", "planning estimate"),
                ("PR #24 sigmas", idx[("anchor", "sigma_grid", "pr24", "sigma_m")], "m", "planning estimate"),
                ("deployment sigmas", idx[("anchor", "sigma_grid", "deploy", "sigma_m")], "m", "planning estimate"),
                ("re-place threshold", idx[("anchor", "re_place", "", "sigma_m")], "m", "calculated"),
                ("DEX location", idx[("anchor", "dex", "location", "sigma_m")], "m", "published"),
                ("DEC-009 low", idx[("anchor", "dec009_low", "", "sigma_m")], "m", "planning estimate"),
                ("DEC-009 high", idx[("anchor", "dec009_high", "", "sigma_m")], "m", "planning estimate"),
                ("HERA low", idx[("anchor", "hera_low", "", "sigma_m")], "m", "published"),
                ("HERA fiducial", idx[("anchor", "hera_fiducial", "", "sigma_m")], "m", "published"),
                ("HERA high", idx[("anchor", "hera_high", "", "sigma_m")], "m", "published"),
                ("largest PR #25 allowance", idx[("anchor", "pr25_largest", "", "sigma_m")], "m", "calculated"),
            ],
        ),
        "",
        "## Degeneracy",
        "",
        "A global translation leaves every baseline unchanged, so visibilities are invariant. "
        "On this planar core the redundant-only position nullspace is the planar affine family: "
        "in-plane rotation, dilation, and shear, the two in-plane translations, the z translation, and two tip-tilts. "
        "A known sky model removes every mode except the three translations. "
        "Degree-1 gains add a common phase and a common phase slope. They do not restore dilation or shear. "
        "The gauge subtracts the antenna-mean of those five null updates after the solve. "
        "Dillon et al. 2020 (arXiv:2003.08399) count the gain degeneracies of a planar array. "
        "Liu et al. 2010 (arXiv:1001.5268) give the redundant-calibration nullspace this gauge follows.",
        "",
    ]
    deg_body = []
    for frequency in clock_frequencies_hz():
        mhz = _mhz(frequency)
        case = f"f={mhz}"
        deg_body.append(
            (
                mhz,
                idx[("degeneracy", "sky", case, "nullity")],
                idx[("degeneracy", "redundant", case, "nullity")],
                idx[("degeneracy", "joint", case, "rank")],
                idx[("degeneracy", "gain", case, "rank")],
                idx[("degeneracy", "translation", case, "max_abs")],
                idx[("degeneracy", "cholesky", case, "pos_diff_m")],
            )
        )
    lines.append(
        _table(
            ["MHz", "sky nullity", "redundant nullity", "joint rank", "gain rank", "translation max", "Cholesky minus GE (m)"],
            deg_body,
        )
    )
    lines.extend(
        [
            "",
            "Nullities, ranks, and the translation residual are calculated. "
            "The translation test shifts the array by 0.25 m, -0.50 m, and 0.125 m (planning estimate of the probe, not a deployment error).",
            "",
            "## Identity",
            "",
            "Position solving off and smoothing off, on the four-source sky and the foreground-wedge sigma grid, "
            "reproduces the unsmoothed chromatic rows and the four chromatic budgets. "
            "The six-point headline is the minimum allowance over half-widths 0.050000, 0.065000, and 0.080000 Mpc^-1 (planning estimate) "
            "and over the RMS-normalized Blackman-Harris window and the RMS-normalized mixed window "
            "(0.850000 times Blackman-Harris plus 0.150000, planning estimate). The nominal cell is the foreground-wedge sum.",
            "",
        ]
    )
    id_body = []
    for frequency in clock_frequencies_hz():
        mhz = _mhz(frequency)
        case = f"f={mhz};method={METHOD_NONE};budget={BUDGET_H1}"
        id_body.append(
            (
                mhz,
                idx[("headline", METHOD_NONE, case, "sigma_m")],
                idx[("headline", METHOD_NONE, case, "half_width")],
                idx[("headline", METHOD_NONE, case, "window")],
                idx.get(("headline", METHOD_NONE, case, "ratio_to_pr24"), "none"),
            )
        )
    lines.append(_table(["MHz", "unsmoothed horizon SNR=1 (m)", "half-width", "window", "ratio to PR #24"], id_body))
    lines.extend(["", "## Recovered position RMS at epsilon = 0", ""])
    lines.append(
        "RMS is the root-mean-square of the three-vector error after the mean translation is removed (calculated). "
        "Unsmoothed and smooth_fixed do not move positions, so their RMS is the gauge-fixed initial draw."
    )
    lines.append("")
    rec_body = []
    for frequency in clock_frequencies_hz():
        mhz = _mhz(frequency)
        for sigma in ALL_SIGMAS:
            cells = [mhz, _num(sigma), _grid_name(sigma)]
            for mode in MODES:
                case = _case_sigma(frequency, sigma, 0.0, mode)
                cells.append(idx[("recovery", mode, case, "position_rms_m")])
            rec_body.append(tuple(cells))
    lines.append(_table(["MHz", "sigma (m)", "grid", "unsmoothed", "smooth_fixed", "joint"], rec_body))
    lines.extend(
        [
            "",
            _cap_residual_sentence(idx),
            "",
            "## Allowances at selected sky-model errors",
            "",
            "Each allowance is the minimum over the six shell and window cells (calculated). "
            "Status above means the ratio stays at or under the target through 0.200000 m. "
            "Status below means the ratio is already over the target at 1.000e-10 m. "
            "No allowance is extrapolated past the computed sigmas.",
            "",
        ]
    )
    allow_body = []
    for frequency in clock_frequencies_hz():
        mhz = _mhz(frequency)
        for epsilon in (0.0, 1.0e-6, 1.0e-4, 1.0e-2):
            for mode in MODES:
                case = f"f={mhz};eps={_num(epsilon)};mode={mode};budget={BUDGET_H1}"
                allow_body.append(
                    (
                        mhz,
                        _num(epsilon),
                        mode,
                        idx[("allowance", mode, case, "status")],
                        idx[("allowance", mode, case, "sigma_m")],
                        idx[("allowance", mode, f"f={mhz};eps={_num(epsilon)};mode={mode};budget={BUDGET_B1}", "sigma_m")],
                    )
                )
    lines.append(_table(["MHz", "epsilon", "mode", "horizon SNR=1 status", "horizon SNR=1 (m)", "buffer SNR=1 (m)"], allow_body))
    lines.extend(["", "## Thermal floor", ""])
    lines.append(
        "The visibility noise is the radiometer equation. "
        "Per-baseline real and imaginary parts in kelvin have standard deviation T_sys / sqrt(2 dnu t) (calculated). "
        "dnu is the 21-channel spacing of the clipped band (calculated). "
        "The zero-spacing visibility is scaled to T_sys so the position solution can be quoted in kelvin (planning estimate). "
        "T_sys cancels in the high-SNR weight. "
        "The Cramér-Rao bound is the linearized Fisher matrix at the catalogue and at unit gains, "
        "after the mean translation is removed (calculated). "
        "Monte Carlo draws use the same gain and position seeds as the noiseless sweep, with high-SNR noise on ln|V| and arg V (calculated). "
        f"A weighted iteration stops when the position step drops below {idx[('anchor', 'mc_step_fraction', '', 'fraction')]} "
        f"of that bound, or after {idx[('anchor', 'mc_iterations', '', 'count')]} iterations (planning estimate)."
    )
    lines.append("")
    therm_body = []
    for frequency in clock_frequencies_hz():
        mhz = _mhz(frequency)
        for hours in INTEGRATION_H:
            case = f"f={mhz};sigma={_num(0.05)};hours={_num(hours)}"
            therm_body.append(
                (
                    mhz,
                    _num(hours),
                    idx[("thermal", "crlb", case, "position_rms_m")],
                    idx[("thermal", "mc", case, "position_rms_m")],
                )
            )
    lines.append(_table(["MHz", "hours", "CRLB RMS at 0.05 m start (m)", "Monte Carlo RMS (m)"], therm_body))
    lines.extend(["", "## Verdict", ""])
    verd_body = []
    for frequency in clock_frequencies_hz():
        mhz = _mhz(frequency)
        case = f"f={mhz}"
        verd_body.append(
            (
                mhz,
                idx[("verdict", "joint", case, "recovered_0.20_m")],
                idx[("verdict", "joint", case, "allow_h1_m")],
                idx[("verdict", "smooth_fixed", case, "allow_h1_m")],
                idx[("verdict", METHOD_NONE, case, "allow_h1_m")],
                idx[("verdict", "joint", case, "pr25_poly1_h1_m")],
                idx[("verdict", "crlb", case, "rms_1000h_m")],
                idx[("verdict", "joint", case, "eps_meets_0.05m")],
                idx[("verdict", "joint", case, "eps_meets_all_0.05m")],
                idx[("verdict", "crlb", case, "hours_below_pr25")],
                idx[("verdict", "joint", case, "noiseless_rms_inside_pr25")],
                idx[("verdict", "joint", case, "leak_meets_dec009_high")],
            )
        )
    lines.append(
        _table(
            [
                "MHz",
                "joint RMS at 0.20 m, eps 0",
                "joint horizon SNR=1",
                "smooth_fixed horizon SNR=1",
                "unsmoothed horizon SNR=1",
                "PR #25 poly:1 horizon SNR=1",
                "CRLB at 1000 h",
                "largest eps, horizon SNR=1 at 0.05 m",
                "largest eps, all four budgets at 0.05 m",
                "hours for CRLB under PR #25",
                "noiseless RMS inside PR #25",
                "leakage meets 0.20 m",
            ],
            verd_body,
        )
    )
    leak_body = []
    for frequency in clock_frequencies_hz():
        mhz = _mhz(frequency)
        case = f"f={mhz}"
        leak_body.append(
            (
                mhz,
                idx[("verdict", "joint", case, "leak_h_1e-6_eps0")],
                idx[("verdict", "joint", case, "leak_b_1e-6_eps0")],
                idx[("verdict", "joint", case, "leak_h_0.05_eps0")],
                idx[("verdict", "joint", case, "leak_b_0.05_eps0")],
                idx[("verdict", "joint", case, "leak_h_0.05_eps1e-2")],
                idx[("verdict", "joint", case, "leak_b_0.05_eps1e-2")],
            )
        )
    lines.extend(
        [
            "",
            "Joint leakage over signal on the nominal shell, half-width 0.050000 Mpc^-1 with the Blackman-Harris window (calculated). "
            "The allowance columns above are the six-point minimum, not this one cell.",
            "",
        ]
    )
    lines.append(
        _table(
            [
                "MHz",
                "horizon, sigma 1e-6, eps 0",
                "buffer, sigma 1e-6, eps 0",
                "horizon, sigma 0.05, eps 0",
                "buffer, sigma 0.05, eps 0",
                "horizon, sigma 0.05, eps 1e-2",
                "buffer, sigma 0.05, eps 1e-2",
            ],
            leak_body,
        )
    )
    lines.extend(
        [
            "",
            "A yes under noiseless RMS inside PR #25, or under leakage meets 0.20 m, is calculated on this grid. "
            "It is not a published measurement of a lunar array. "
            "The largest-epsilon columns use 0.050000 m (planning estimate, the DEC-009 low edge). "
            "The first of those columns is the horizon SNR=1 budget alone. "
            "The second requires horizon and buffer at both SNR = 1 and SNR = 5. "
            + _epsilon_grid_sentence(),
            "",
            "The full (sigma, epsilon, shell) table is `results/position_cal_v1.csv`.",
            "",
        ]
    )
    lines.extend(_joint_section(idx))
    return "\n".join(lines)


def render_document(study: Study | None = None) -> str:
    result = study if study is not None else evaluate_study()
    idx = _index(result.rows)
    embedded_lines = render_markdown(result).splitlines()
    if embedded_lines and embedded_lines[0].startswith("# "):
        embedded_lines = embedded_lines[1:]
        if embedded_lines and embedded_lines[0] == "":
            embedded_lines = embedded_lines[1:]
    embedded = "\n".join(embedded_lines).rstrip()
    lines = [
        "# Joint position solving and spectrally smooth gains (v1)",
        "",
        "This note asks whether calibration that solves element positions jointly with spectrally smooth gains, "
        "on a diffuse sky model, can put residual placement error and chromatic foreground leakage "
        "inside the conservative allowances of the smoothing study. "
        "It informs DEC-009 (issue #11). It changes no decision. It closes no issue. "
        "DEC-001 through DEC-010 stay as adopted. Issue #11 remains open "
        "([PixnBits/lunar-21cm-array#11](https://github.com/PixnBits/lunar-21cm-array/issues/11)).",
        "",
        "Regenerate the tables with `python3 -m sim.position_cal`. "
        "That command writes `results/position_cal_v1.csv` and `results/position_cal_v1.md`. "
        "This narrative is `render_document()` in `sim/position_cal.py` and embeds that result text. "
        "Pass `--write-doc` to write this file. The default command does not.",
        "",
        "## Method",
        "",
        "The array is the P32 core used by the beamformer, wedge, and smoothing studies: 24 elements, isotropic, one polarization. "
        "Each clock frequency is an independent 21-channel band clipped to 5–50 MHz (planning estimate of the band, same as the wedge study). "
        "A position estimate is not shared across clocks. "
        "The main per-band study therefore understates the precision of a joint multi-band solve that shares element positions and keeps a degree-1 log-gain in each band (calculated). "
        "The joint figure reported with the tables is a Cramér-Rao bound for that shared-position model, not a demonstrated solver result. "
        "The solver still solves each band separately.",
        "",
        "The truth sky is a planning-estimate diffuse brightness on a direction-cosine lattice, plus the four beamformer point sources. "
        f"The lattice step is 0.300000 (planning estimate). Cells with l^2 + m^2 above 0.640000 (planning estimate) are dropped, "
        f"leaving {idx[('anchor', 'diffuse_pixels', '', 'count')]} pixels (calculated). "
        "Brightness is 1 + 0.35 n + 0.20 l + 0.15 m + 0.10 (l^2 − m^2) + 0.08 l m, with n = sqrt(1 − l^2 − m^2) (planning estimate). "
        "The pixel weight is the cell area divided by n (planning estimate). "
        "None of these coefficients is a published global sky model.",
        "",
        "Sky-model error multiplies each component by (1 + epsilon s). "
        "Diffuse pixels use a checkerboard sign. Catalogue sources use the signs +1, −1, +1, −1 from the smoothing study (planning estimate). "
        "Epsilon = 0 is a perfect model of this sky. It is not a perfect model of the real sky.",
        "",
        "True gains are the beamformer draw: channel-independent, log-amplitude scatter 0.10 neper and phase scatter 20 degrees (planning estimate). "
        "True positions are independent horizontal Gaussian offsets of standard deviation sigma. The catalogue is the starting geometry.",
        "",
        "The joint objective is unweighted complex-log least squares. "
        "Per antenna and per band the gain is exp(alpha + gamma x) exp(i (beta + delta x)), with x the channel frequency mapped onto [−1, 1]. "
        "Positions enter through the model visibility. The update is Gauss-Newton. "
        f"A trial step longer than {idx[('anchor', 'line_search', '', 'step_m')]} m is halved until the joint objective falls (planning estimate). "
        "Shorter steps are accepted. "
        "The normal matrix is accumulated on both triangles. "
        "A relative ridge of "
        f"{idx[('anchor', 'ridge', '', 'relative')]} (planning estimate) pins the gauge so a Cholesky factor exists. "
        "After each solve the antenna-mean of beta, delta, x, y, and z is removed. "
        "Alpha and gamma are not removed: the sky flux scale and the sky spectrum fix them.",
        "",
        "Leakage uses the residual gain after that solve, projected into the redundant-calibration gauge "
        "(common log-amplitude, common phase, and the two planar phase slopes), then the same delay transform and "
        "six-point shell grid as the smoothing study. "
        "The shell power is divided by D2s = 0.44 mK^2 (calculated in the pathfinder reference). "
        "The foreground visibility is scaled to T_sys in the same way as the wedge study.",
        "",
        embedded,
        "",
        "## DEC-009 follow-up note",
        "",
        "DEC-009 adopted a planning-estimate placement band of "
        f"{idx[('anchor', 'dec009_low', '', 'sigma_m')]}–{idx[('anchor', 'dec009_high', '', 'sigma_m')]} m. "
        "This study does not edit that decision or `docs/decision-log.md`.",
        "",
        "Read the verdict table as follows. "
        "The joint column at epsilon = 0 is the noiseless perfect-model case on this planning-estimate sky (calculated). "
        "If the recovered RMS at a 0.200000 m start lies under the PR #25 degree-1 conservative horizon allowance, "
        "the solve has put the residual position error inside that allowance for this sky and this noise-free draw. "
        "If the joint horizon SNR=1 allowance is above, leakage on both shells stays at or under the SNR = 1 target "
        "through the deployment grid, which includes 0.050000 m and 0.200000 m. "
        "smooth_fixed is the same gain model with positions held at the catalogue. "
        "The gap between smooth_fixed and joint is the part that comes from solving positions rather than from the smoothness constraint.",
        "",
        "The thermal floor is a separate limit. "
        "The Cramér-Rao RMS at 1000 h (the pathfinder integration, planning estimate of that duration) "
        "is compared with the PR #25 allowance and with 0.050000 m. "
        "An entry of none under hours means no integration on the grid "
        f"({idx[('anchor', 'integration', '', 'hours')]} h, planning estimate) puts the unit-gain bound under the stated length. "
        "Monte Carlo at a 0.050000 m start uses two draws (planning estimate). It is not a survey requirement.",
        "",
        "Sky-model error is the other limit. "
        "The largest epsilon that still lets the joint horizon SNR=1 allowance reach 0.050000 m is a calculated tolerance on this lattice, "
        "not a published catalogue accuracy. "
        "The stricter figure requires the same length on the horizon and the buffer, at SNR = 1 and at SNR = 5. "
        + _epsilon_grid_sentence(),
        "",
        "Published lengths used only as rulers, not as claims about this solve: "
        f"HERA position errors {idx[('anchor', 'hera_low', '', 'sigma_m')]} m, "
        f"{idx[('anchor', 'hera_fiducial', '', 'sigma_m')]} m, and "
        f"{idx[('anchor', 'hera_high', '', 'sigma_m')]} m (published; Orosz et al. 2019, arXiv:1809.09728); "
        f"DEX location {idx[('anchor', 'dex', 'location', 'sigma_m')]} m and planarity {idx[('anchor', 'dex', 'planarity', 'sigma_m')]} m "
        "(Brinkerink et al. 2025, arXiv:2504.03418). "
        f"The re-placement threshold {idx[('anchor', 're_place', '', 'sigma_m')]} m is calculated in the placement study. "
        f"The largest allowance in the smoothing study is {idx[('anchor', 'pr25_largest', '', 'sigma_m')]} m (calculated).",
        "",
        "A published end-to-end demonstration of joint position and smooth-gain calibration at DEC-009 length on a lunar array: "
        "not found in the sources reviewed.",
        "",
        "## Limitations",
        "",
        "The element pattern is isotropic. One polarization is solved. "
        "The diffuse sky is a smooth planning-estimate brightness, not a measured global sky model. "
        "Direction-dependent gains are not solved. "
        "The log-domain thermal model is the high-SNR expansion of additive radiometer noise. "
        "The Cramér-Rao evaluation uses unit gains at the catalogue. "
        "The Monte Carlo uses the drawn gains. "
        "Neither includes confusion noise or an unmodeled diffuse component beyond epsilon. "
        "The 21 cm signal is not drawn, so absorption of the signal into the smooth gains is not estimated. "
        "Identity checks the four-source unsmoothed path. It does not rerun the smoothed or sky-model rows of the smoothing study. "
        "Byrne et al. 2019 (arXiv:1811.01378) discuss coupling of non-redundancy and sky-model error into redundant calibration. "
        "The epsilon pattern here is the smoothing-study sign pattern on this diffuse-plus-point model (planning estimate), not that paper's error model. "
        "The delay shells follow the wedge mapping of the foreground study, including Thyagarajan et al. 2013 (ApJ, 776, 6).",
        "",
        "## References",
        "",
        "- Dillon, Lee, Ali, Parsons, et al. 2020, arXiv:2003.08399, doi:10.1093/mnras/staa3001. https://arxiv.org/abs/2003.08399",
        "- Liu, Tegmark, Morrison, Lutomirski, and Zaldarriaga 2010, arXiv:1001.5268. https://arxiv.org/abs/1001.5268",
        "- Orosz, Dillon, Ewall-Wice, Parsons, and Thyagarajan 2019, arXiv:1809.09728. https://arxiv.org/abs/1809.09728",
        "- Kern, Dillon, Parsons, et al. 2020, arXiv:1910.12943, doi:10.3847/1538-4357/ab67bc. https://arxiv.org/abs/1910.12943",
        "- Barry, Hazelton, Sullivan, Morales, and Pober 2016, arXiv:1603.00607. https://arxiv.org/abs/1603.00607",
        "- Ewall-Wice, Dillon, Liu, and Hewitt 2017, arXiv:1610.02689. https://arxiv.org/abs/1610.02689",
        "- Byrne, Morales, Hazelton, and Li 2019, arXiv:1811.01378. https://arxiv.org/abs/1811.01378",
        "- Datta, Bowman, and Carilli 2010, arXiv:1005.4071. https://arxiv.org/abs/1005.4071",
        "- Morales, Hazelton, Sullivan, and Beardsley 2012, arXiv:1202.3830. https://arxiv.org/abs/1202.3830",
        "- Parsons, Pober, Aguirre, Carilli, Jacobs, and Moore 2012, arXiv:1204.4749. https://arxiv.org/abs/1204.4749",
        "- Pober et al. 2014, arXiv:1310.7031. https://arxiv.org/abs/1310.7031",
        "- Thyagarajan et al. 2013, ApJ, 776, 6.",
        "- Thyagarajan et al. 2015, ApJ, 804, 14. https://doi.org/10.1088/0004-637X/804/1/14",
        "- Brinkerink et al. 2025, DEX, arXiv:2504.03418. https://arxiv.org/abs/2504.03418",
        "- Polidan et al. 2024, FarView, arXiv:2404.03840. https://arxiv.org/abs/2404.03840",
        "- Mondal and Barkana 2023, arXiv:2305.08593. https://arxiv.org/abs/2305.08593",
        "- Repo method notes: `docs/foreground-wedge-v1.md`, `docs/cal-smoothing-v1.md`, `docs/beamformer-cal-v1.md`, `docs/placement-tolerance-v1.md`.",
        "",
    ]
    return "\n".join(lines)


def render_csv(study: Study) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(("record", "item", "case", "quantity", "value", "unit", "result_class"))
    writer.writerows(study.rows)
    return buffer.getvalue()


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
        prog="python3 -m sim.position_cal",
        description=(
            "Write the joint position and smooth-gain tables. "
            "Adopted decisions are unchanged."
        ),
    )
    parser.add_argument(
        "--output-dir",
        default="results",
        help="Directory for position_cal_v1.csv and position_cal_v1.md. Default: results.",
    )
    parser.add_argument(
        "--write-doc",
        action="store_true",
        help="Also write docs/position-cal-v1.md from render_document().",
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
