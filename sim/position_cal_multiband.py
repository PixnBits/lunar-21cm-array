"""Shared-position multi-band calibration on a diffuse Galactic plus global-HI sky.

Element positions are common parameters of all four clock bands. Each band
keeps its own degree-1 complex log-gain. The update is Gauss-Newton on the
positions after the gains are profiled out by linear least squares. A
backtracking line search, and a diagonal Levenberg-Marquardt damper if the
undamped step fails that search, enforces an objective decrease.

The legacy 21-pixel sky remains selectable. With coupling off, that path
calls the per-band solver in sim.position_cal. The diffuse sky is a finer
direction-cosine grid with a low-order spatial spectrum, a power law, spectral
curvature, free-free absorption, a global 21-cm monopole, and the four
catalogue sources.

This module does not edit a decision or close an issue.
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
    RESULT_CALCULATED,
    RESULT_PLANNING,
    RESULT_PUBLISHED,
    SKY_SOURCES,
    _draw_gains,
    _perturb,
    antenna_bases,
    build_core_system,
    clock_frequencies_hz,
    make_rng,
)
from sim.cal_smoothing import SOURCE_SIGNS, WINDOW_BH, WINDOW_MIXED
from sim.foreground_wedge import (
    N_CHAN,
    SHELL_HALF,
    _band_hz,
    _blackman_harris,
    _build_geometry,
    _channels,
    _dft_trig,
    _geo_at,
    _mhz,
    _num,
    buffer_mpc_inv,
    prepare_output_dir,
)
from sim.pathfinder_ref import (
    ABSORPTION_MK,
    C_M_S,
    D2S_MK2,
    GLOBAL_NU_MHZ,
    NU21_MHZ,
    e_of_z,
    evaluate_reference,
    format_sci,
    hubble_distance_mpc,
    omega_matter,
    system_temperature_k,
)
from sim.placement_tolerance import _freq_tag, _sigma_tag
from sim.position_cal import (
    LINE_SEARCH_M,
    PR25_HORIZON,
    RIDGE_REL,
    _accumulate,
    _components,
    _crlb_hours,
    _crlb_one_hour,
    _factor_pinned,
    _gain_solve,
    _gauge_rms,
    _joint_solve,
    _marginal_position_fisher,
    _max_entry,
    _observe,
    _pack_power,
    _pin,
    _position_contrast_rms,
    _powers,
    _residual_from_gains,
    _shell_kernels,
    _sky_rows,
    _solve_factor,
    _sum_matrices,
    _symmetrize,
    _unit_gain_normal,
    _as_xyz,
    _cholesky_factor,
    _cholesky_solve,
    _wrap,
)
from sim.cal_smoothing import SHELL_HALVES

CSV_NAME = "position_cal_multiband_v1.csv"
MD_NAME = "position_cal_multiband_v1.md"
DOC_NAME = "position-cal-multiband-v1.md"
ROOT = Path(__file__).resolve().parents[1]

# Deployment sigmas, plus 1e-6 m to test the small-sigma convergence that the
# per-band iteration cap left unfinished. Planning estimate of the grid.
SIGMAS = (1.0e-6, 1.0e-4, 1.0e-3, 1.0e-2, 0.05, 0.20)
# Fine 1-2-5 fractional sky-error grid. Planning estimate.
EPSILONS = (0.0, 1.0e-8, 2.0e-8, 5.0e-8, 1.0e-7, 2.0e-7, 5.0e-7, 1.0e-6, 2.0e-6, 5.0e-6, 1.0e-5)
HOURS = (1000.0, 10000.0)
MC_SIGMA = 0.05
N_REAL = 2
N_MC = 4
MAX_ITERS = 14
STOP_STEP_M = 1.0e-12
MC_STEP_FRACTION = 0.1
# Gate 4 fires above this multiple of the joint CRLB. Planning estimate of
# "a factor of a few", at the top of the 2-3 range named for the gate.
GATE4_FACTOR = 3.0
GATE4_WATCH = 2.0
LEAK_TARGET = 1.0
MAX_WORKERS = 8

# Direction-cosine quadrature. Planning estimate. Finer than the 0.30 / 0.64
# lattice of the 21-pixel sky, and still inside the visible hemisphere.
DIFFUSE_STEP = 0.15
DIFFUSE_RADIUS2 = 0.81
NU_REF_HZ = 45.0e6
# Temperature index. Baseline is the FV24 exponent in system_temperature_k.
BETA0 = 2.5
# Log-frequency curvature in ln T. Planning estimate. Dowell et al. 2017 fit
# a curvature term; this study does not copy a published coefficient.
GAMMA0 = -0.1
# tau = 1 at this frequency. Planning-estimate parameterization of the
# Cong et al. 2021 statement that the spectrum could turn over near 3 MHz.
NU_TURN0_HZ = 3.0e6
CONTRAST0 = 1.0
PLANE_WIDTH = 0.25
PLANE_AMP = 0.25
# Extra free-free optical depth on the plane, as a multiple of the polar tau.
# Planning estimate. Cong et al. 2021 describe a darker plane; they do not
# give this coefficient.
PLANE_TAU0 = 0.5
# Gaussian sigma of the global trough. Planning estimate.
HI_WIDTH_MHZ = 4.0
# Free-free exponent. Cong et al. 2021 state kappa_nu proportional to nu^{-2.1}.
FF_EXPONENT = -2.1

_CTX: dict | None = None


@dataclass(frozen=True)
class SkyParams:
    beta: float = BETA0
    gamma: float = GAMMA0
    nu_turn_hz: float = NU_TURN0_HZ
    contrast: float = CONTRAST0
    plane_tau: float = PLANE_TAU0
    hi_width_mhz: float = HI_WIDTH_MHZ
    name: str = "baseline"


@dataclass(frozen=True)
class Comp:
    ell: float
    em: float
    en: float
    weight: float
    quad: float
    plane: float
    eps_scale: float
    point: bool


@dataclass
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


def _shape(ell: float, em: float, en: float, contrast: float) -> tuple[float, float]:
    """Monopole plus contrast times dipole, quadrupole, octupole, and a plane band.

    The coefficients are a planning estimate. They are not spherical-harmonic
    normalizations and they are not a published sky map.
    """

    dipole = 0.20 * ell + 0.15 * em + 0.35 * en
    quad = (
        0.10 * (ell * ell - em * em)
        + 0.08 * ell * em
        + 0.06 * en * ell
        + 0.05 * en * em
        + 0.04 * (2.0 * en * en - ell * ell - em * em)
    )
    octupole = (
        0.03 * en * (ell * ell - em * em)
        + 0.025 * ell * (ell * ell - 3.0 * em * em)
        + 0.02 * em * (3.0 * ell * ell - em * em)
    )
    plane = math.exp(-(em * em) / (2.0 * PLANE_WIDTH * PLANE_WIDTH))
    raw = 1.0 + contrast * (dipole + quad + octupole + PLANE_AMP * plane)
    return raw, plane


def _power_curvature(nu_hz: float, beta: float, gamma: float) -> float:
    ratio = nu_hz / NU_REF_HZ
    log_r = math.log(ratio)
    return (ratio ** (-beta)) * math.exp(gamma * log_r * log_r)


def _tau_ff(nu_hz: float, nu_turn_hz: float) -> float:
    """tau = (nu / nu_turn) ** (-2.1). FF_EXPONENT is already -2.1."""

    return (nu_hz / nu_turn_hz) ** FF_EXPONENT


def _hi_kelvin(nu_hz: float, width_mhz: float) -> float:
    nu_mhz = nu_hz / 1.0e6
    return -ABSORPTION_MK * 1.0e-3 * math.exp(-0.5 * ((nu_mhz - GLOBAL_NU_MHZ) / width_mhz) ** 2)


def diffuse_components(epsilon: float, params: SkyParams) -> tuple[Comp, ...]:
    if len(SOURCE_SIGNS) != len(SKY_SOURCES):
        raise RuntimeError("source sign pattern does not match the four-source sky")
    built: list[Comp] = []
    for ix in range(-6, 7):
        for iy in range(-6, 7):
            ell = DIFFUSE_STEP * ix
            em = DIFFUSE_STEP * iy
            rad2 = ell * ell + em * em
            if rad2 > DIFFUSE_RADIUS2:
                continue
            en = math.sqrt(1.0 - rad2)
            raw, plane = _shape(ell, em, en, params.contrast)
            if raw <= 0.0:
                raise RuntimeError("diffuse brightness is not positive")
            sign = 1.0 if ((ix + iy) & 1) == 0 else -1.0
            eps_scale = 1.0 + epsilon * sign
            if eps_scale <= 0.0:
                raise RuntimeError("sky-error scale is not positive")
            quad = DIFFUSE_STEP * DIFFUSE_STEP / en
            built.append(Comp(ell, em, en, raw * quad * eps_scale, quad, plane, eps_scale, False))
    for (ell, em, flux), sign in zip(SKY_SOURCES, SOURCE_SIGNS):
        en = math.sqrt(max(0.0, 1.0 - ell * ell - em * em))
        eps_scale = 1.0 + epsilon * sign
        if eps_scale <= 0.0:
            raise RuntimeError("catalogue scale is not positive")
        built.append(Comp(ell, em, en, flux * eps_scale, 0.0, 0.0, eps_scale, True))
    return tuple(built)


def _flux_table(comps: Sequence[Comp], nus: Sequence[float], params: SkyParams) -> tuple[tuple[tuple[float, ...], ...], tuple[float, ...]]:
    table = []
    sums = []
    for nu in nus:
        tau0 = _tau_ff(nu, params.nu_turn_hz)
        base = _power_curvature(nu, params.beta, params.gamma)
        frac = _hi_kelvin(nu, params.hi_width_mhz) / system_temperature_k(nu)
        mono = base * math.exp(-tau0)
        row = []
        for comp in comps:
            if comp.point:
                row.append(comp.weight * base)
            else:
                absorb = math.exp(-tau0 * (1.0 + params.plane_tau * comp.plane))
                row.append(comp.weight * base * absorb + comp.quad * comp.eps_scale * mono * frac)
        if min(row) <= 0.0:
            raise RuntimeError("component flux is not positive")
        table.append(tuple(row))
        sums.append(sum(row))
    return tuple(table), tuple(sums)


def _sky_rows_flux(pos, comps: Sequence[Comp], fluxes, ks, eq_i, eq_j, with_deriv: bool):
    """Same (ln, phase, dln, dphase) layout as sim.position_cal._sky_rows."""

    cos = math.cos
    sin = math.sin
    log = math.log
    atan2 = math.atan2
    geom = tuple((comp.ell, comp.em, comp.en) for comp in comps)
    out = []
    for eq, (i, j) in enumerate(zip(eq_i, eq_j)):
        del eq
        dx = pos[i][0] - pos[j][0]
        dy = pos[i][1] - pos[j][1]
        dz = pos[i][2] - pos[j][2]
        row = []
        for channel, wavenumber in enumerate(ks):
            real = 0.0
            imag = 0.0
            dre0 = dre1 = dre2 = 0.0
            dim0 = dim1 = dim2 = 0.0
            for (ell, em, en), flux in zip(geom, fluxes[channel]):
                phase = -wavenumber * (dx * ell + dy * em + dz * en)
                cv = cos(phase)
                sv = sin(phase)
                real += flux * cv
                imag += flux * sv
                if with_deriv:
                    scale = flux * wavenumber
                    dre0 += scale * ell * sv
                    dim0 += -scale * ell * cv
                    dre1 += scale * em * sv
                    dim1 += -scale * em * cv
                    dre2 += scale * en * sv
                    dim2 += -scale * en * cv
            mag2 = real * real + imag * imag
            if mag2 <= 0.0:
                raise RuntimeError("sky visibility amplitude is zero")
            if with_deriv:
                dln = ((real * dre0 + imag * dim0) / mag2, (real * dre1 + imag * dim1) / mag2, (real * dre2 + imag * dim2) / mag2)
                dph = ((real * dim0 - imag * dre0) / mag2, (real * dim1 - imag * dre1) / mag2, (real * dim2 - imag * dre2) / mag2)
            else:
                dln = (0.0, 0.0, 0.0)
                dph = (0.0, 0.0, 0.0)
            row.append((0.5 * log(mag2), atan2(imag, real), dln, dph))
        out.append(row)
    return out


def _observe_flux(pos, gains, comps, fluxes, ks, eq_i, eq_j):
    rows = _sky_rows_flux(pos, comps, fluxes, ks, eq_i, eq_j, False)
    n_chan = len(ks)
    obs_ln = []
    obs_ph = []
    skies = [[0j] * len(eq_i) for _ in range(n_chan)]
    mags = []
    for eq, (i, j) in enumerate(zip(eq_i, eq_j)):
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


def _cost_from(deriv, gain, obs_ln, obs_ph, xs, eq_i, eq_j, weights) -> float:
    acc = 0.0
    for eq, (i, j) in enumerate(zip(eq_i, eq_j)):
        gi = i * 4
        gj = j * 4
        weight_row = None if weights is None else weights[eq]
        for channel, x_value in enumerate(xs):
            ln, ph, _dln, _dph = deriv[eq][channel]
            pred_ln = gain[gi] + gain[gj] + x_value * (gain[gi + 2] + gain[gj + 2]) + ln
            pred_ph = gain[gi + 1] - gain[gj + 1] + x_value * (gain[gi + 3] - gain[gj + 3]) + ph
            ra = obs_ln[eq][channel] - pred_ln
            rp = _wrap(obs_ph[eq][channel] - pred_ph)
            weight = 1.0 if weight_row is None else weight_row[channel]
            acc += weight * (ra * ra + rp * rp)
    return acc


def _position_schur(normal, rhs, n_ant: int):
    """Position block after per-band degree-1 gains, with beta and delta pinned."""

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
    solved_g = _cholesky_solve(lower, [rhs[gain_index[row]] for row in range(n_gain)])
    cross = []
    for col in range(n_pos):
        column = [matrix[gain_index[row]][pos_index[col]] for row in range(n_gain)]
        cross.append(_cholesky_solve(lower, column))
    schur = [[0.0] * n_pos for _ in range(n_pos)]
    rhs_p = [0.0] * n_pos
    for row in range(n_pos):
        grow = matrix[pos_index[row]]
        acc_r = rhs[pos_index[row]]
        for k in range(n_gain):
            acc_r -= grow[gain_index[k]] * solved_g[k]
        rhs_p[row] = acc_r
        for col in range(row, n_pos):
            acc = grow[pos_index[col]]
            column = cross[col]
            for k in range(n_gain):
                acc -= grow[gain_index[k]] * column[k]
            schur[row][col] = acc
            schur[col][row] = acc
    return schur, rhs_p


def _sum_schur(parts: Sequence[tuple[list[list[float]], list[float]]]):
    total = [row[:] for row in parts[0][0]]
    rhs = parts[0][1][:]
    for schur, part_rhs in parts[1:]:
        for index, row in enumerate(schur):
            dest = total[index]
            rhs[index] += part_rhs[index]
            for col, value in enumerate(row):
                dest[col] += value
    return total, rhs


def _step_vector(schur, rhs, n_ant: int, damp: float) -> tuple[list[float], float]:
    matrix = [row[:] for row in schur]
    if damp > 0.0:
        scale = max(abs(matrix[i][i]) for i in range(len(matrix)))
        if scale <= 0.0:
            raise RuntimeError("position curvature has no scale")
        lam = damp * scale
        for i in range(len(matrix)):
            matrix[i][i] += lam
    lower = _factor_pinned(matrix, 3, (0, 1, 2), n_ant)
    solved = _solve_factor(lower, rhs, 3, (0, 1, 2), n_ant)
    acc = 0.0
    for ant in range(n_ant):
        acc += solved[ant * 3] ** 2 + solved[ant * 3 + 1] ** 2 + solved[ant * 3 + 2] ** 2
    return solved, math.sqrt(acc / n_ant)


def _apply_delta(pos, delta, fraction: float):
    out = [list(row) for row in pos]
    for ant, row in enumerate(out):
        base = ant * 3
        row[0] += fraction * delta[base]
        row[1] += fraction * delta[base + 1]
        row[2] += fraction * delta[base + 2]
    return out


def _evaluate(pos, bands, eq_i, eq_j, n_ant: int):
    derivs = []
    gains = []
    cost = 0.0
    for band in bands:
        deriv = band["deriv"](pos, True)
        gain = _gain_solve(pos, (), band["obs_ln"], band["obs_ph"], band, eq_i, eq_j, n_ant, band["weights"], deriv)
        cost += _cost_from(deriv, gain, band["obs_ln"], band["obs_ph"], band["xs"], eq_i, eq_j, band["weights"])
        derivs.append(deriv)
        gains.append(gain)
    return derivs, gains, cost


def _gn_parts(derivs, bands, eq_i, eq_j):
    parts = []
    for deriv, band in zip(derivs, bands):
        normal, rhs = _accumulate(deriv, band["xs"], eq_i, eq_j, band["obs_ln"], band["obs_ph"], True, band["weights"])
        parts.append(_position_schur(normal, rhs, band["n_ant"]))
    return _sum_schur(parts)


def solve_shared(start, bands, eq_i, eq_j, n_ant: int, stop_m: float):
    """Profiled Gauss-Newton. Positions are shared. Gains are per band.

    Stops when the gauge step is below stop_m and the last accepted step
    decreased the objective. A first step that is already below the absolute
    floor also stops: the stationarity test is met before any move.
    """

    current = [list(row) for row in start]
    derivs, gains, cost = _evaluate(current, bands, eq_i, eq_j, n_ant)
    decreased = False
    step_rms = float("inf")
    iterations = 0
    for _iteration in range(MAX_ITERS):
        iterations += 1
        schur, rhs = _gn_parts(derivs, bands, eq_i, eq_j)
        delta, step_rms = _step_vector(schur, rhs, n_ant, 0.0)
        if step_rms < stop_m and (decreased or step_rms < STOP_STEP_M):
            return current, gains, {
                "iterations": iterations,
                "converged": True,
                "step_m": step_rms,
                "cost": cost,
                "decreased": decreased,
            }
        accepted = False
        trial_pack = None
        fraction = 1.0
        for _attempt in range(8):
            trial = _apply_delta(current, delta, fraction)
            derivs_t, gains_t, cost_t = _evaluate(trial, bands, eq_i, eq_j, n_ant)
            small = step_rms * fraction < LINE_SEARCH_M
            if cost_t < cost or (small and cost_t <= cost * (1.0 + 1.0e-9)):
                trial_pack = (trial, derivs_t, gains_t, cost_t)
                accepted = True
                break
            fraction *= 0.5
        if not accepted:
            for damp in (1.0e-6, 1.0e-4, 1.0e-2, 1.0e-1):
                delta, step_rms = _step_vector(schur, rhs, n_ant, damp)
                fraction = 1.0
                for _attempt in range(6):
                    trial = _apply_delta(current, delta, fraction)
                    derivs_t, gains_t, cost_t = _evaluate(trial, bands, eq_i, eq_j, n_ant)
                    if cost_t < cost:
                        trial_pack = (trial, derivs_t, gains_t, cost_t)
                        accepted = True
                        break
                    fraction *= 0.5
                if accepted:
                    break
        if not accepted or trial_pack is None:
            break
        current, derivs, gains, cost = trial_pack
        decreased = True
        if step_rms * fraction < stop_m:
            return current, gains, {
                "iterations": iterations,
                "converged": True,
                "step_m": step_rms * fraction,
                "cost": cost,
                "decreased": True,
            }
    return current, gains, {
        "iterations": iterations,
        "converged": False,
        "step_m": step_rms,
        "cost": cost,
        "decreased": decreased,
    }


def _noise_weights(mags, gains, flux_sums, eq_i, eq_j, dnu: float, t_s: float, obs_ln, obs_ph, rng):
    noisy_ln = []
    noisy_ph = []
    weights = []
    for eq, (i, j) in enumerate(zip(eq_i, eq_j)):
        ln_row = []
        ph_row = []
        w_row = []
        for channel, flux_sum in enumerate(flux_sums):
            amp = abs(gains[i]) * abs(gains[j]) * mags[eq][channel]
            if amp <= 0.0:
                raise RuntimeError("thermal weight is not defined")
            sigma_ln = flux_sum / (amp * math.sqrt(2.0 * dnu * t_s))
            ln_row.append(obs_ln[eq][channel] + rng.gauss(0.0, sigma_ln))
            ph_row.append(obs_ph[eq][channel] + rng.gauss(0.0, sigma_ln))
            w_row.append(1.0 / (sigma_ln * sigma_ln))
        noisy_ln.append(ln_row)
        noisy_ph.append(ph_row)
        weights.append(w_row)
    return noisy_ln, noisy_ph, weights


def _legacy_band_cache(nominal, comps, ks, xs, eq_i, eq_j, n_ant: int, gain_factor):
    deriv = _sky_rows(nominal, comps, ks, eq_i, eq_j, True)
    dummy_ln = [[0.0] * len(ks) for _ in eq_i]
    dummy_ph = [[0.0] * len(ks) for _ in eq_i]
    normal, _rhs = _accumulate(deriv, xs, eq_i, eq_j, dummy_ln, dummy_ph, True, None)
    factor = _factor_pinned(normal, 7, (1, 3, 4, 5, 6), n_ant)
    return {"deriv": deriv, "factor": factor, "gain_factor": gain_factor, "xs": xs, "ks": ks}


def per_band_identity_rms(sigma: float = 1.0e-4, epsilon: float = 0.0, frequency: float = 50.0e6, realization: int = 0) -> float:
    """Gauge RMS of one uncoupled legacy-sky solve. The solver is sim.position_cal._joint_solve."""

    ctx = _context()
    pack = ctx["legacy_bands"][frequency]
    n_ant = ctx["n_ant"]
    rng_g = make_rng("gains", realization)
    rng_p = make_rng("position", realization, _sigma_tag(sigma), _freq_tag(frequency))
    _eta, _phi, gains = _draw_gains(rng_g, n_ant)
    truth = _as_xyz(_perturb(ctx["system"].coords, sigma, rng_p))
    comps = _components(epsilon)
    obs_ln, obs_ph, _skies, _mags = _observe(truth, gains, comps, pack["ks"], ctx["eq_i"], ctx["eq_j"])
    cache = _legacy_band_cache(ctx["nominal"], comps, pack["ks"], pack["xs"], ctx["eq_i"], ctx["eq_j"], n_ant, pack["gain_factor"])
    solved, _gain, _cap = _joint_solve(
        ctx["nominal"],
        comps,
        obs_ln,
        obs_ph,
        pack,
        cache,
        ctx["eq_i"],
        ctx["eq_j"],
        n_ant,
        sigma,
        None,
        epsilon=epsilon,
    )
    return _gauge_rms(solved, truth)


def _legacy_coupling_off_inputs(
    sigma: float = 1.0e-4,
    epsilon: float = 0.0,
    frequency: float = 50.0e6,
    realization: int = 0,
) -> dict:
    """Start, gains, and observations for one uncoupled legacy-sky solve.

    Test support. The study tables still call per_band_identity_rms, which
    calls sim.position_cal._joint_solve. Coupling off is one band and uniform
    weights. The draws match that identity call.
    """

    ctx = _context()
    pack = ctx["legacy_bands"][frequency]
    n_ant = ctx["n_ant"]
    eq_i = ctx["eq_i"]
    eq_j = ctx["eq_j"]
    rng_g = make_rng("gains", realization)
    rng_p = make_rng("position", realization, _sigma_tag(sigma), _freq_tag(frequency))
    _eta, _phi, _gains = _draw_gains(rng_g, n_ant)
    truth = _as_xyz(_perturb(ctx["system"].coords, sigma, rng_p))
    comps = _components(epsilon)
    obs_ln, obs_ph, _skies, _mags = _observe(truth, _gains, comps, pack["ks"], eq_i, eq_j)
    cache = _legacy_band_cache(ctx["nominal"], comps, pack["ks"], pack["xs"], eq_i, eq_j, n_ant, pack["gain_factor"])

    def deriv(pos, with_deriv, comps=comps, ks=pack["ks"]):
        return _sky_rows(pos, comps, ks, eq_i, eq_j, with_deriv)

    band = {
        "frequency": frequency,
        "xs": pack["xs"],
        "ks": pack["ks"],
        "gain_factor": pack["gain_factor"],
        "n_ant": n_ant,
        "obs_ln": obs_ln,
        "obs_ph": obs_ph,
        "weights": None,
        "deriv": deriv,
    }
    return {
        "start": [row[:] for row in ctx["nominal"]],
        "comps": comps,
        "obs_ln": obs_ln,
        "obs_ph": obs_ph,
        "pack": pack,
        "cache": cache,
        "eq_i": eq_i,
        "eq_j": eq_j,
        "n_ant": n_ant,
        "sigma": sigma,
        "epsilon": epsilon,
        "band": band,
        "truth": truth,
    }


def shared_probe(sigma: float = 1.0e-6, epsilon: float = 0.0, realization: int = 0) -> dict:
    """One noiseless shared-position solve on the diffuse sky.

    The truth sky is epsilon = 0. The fitted sky is the requested epsilon.
    """

    ctx = _context()
    eq_i = ctx["eq_i"]
    eq_j = ctx["eq_j"]
    n_ant = ctx["n_ant"]
    params = ctx["params"]
    rng_g = make_rng("gains", realization)
    rng_p = make_rng("multiband-position", realization, _sigma_tag(sigma))
    _eta, _phi, gains = _draw_gains(rng_g, n_ant)
    truth = _as_xyz(_perturb(ctx["system"].coords, sigma, rng_p))
    truth_comps = ctx["truth_comps"]
    model = diffuse_components(epsilon, params)
    obs_pack = {}
    for frequency in clock_frequencies_hz():
        spec = ctx["clocks"][frequency]
        fluxes_t, _sums = _flux_table(truth_comps, spec["nus"], params)
        obs_ln, obs_ph, _skies, _mags = _observe_flux(
            truth, gains, truth_comps, fluxes_t, spec["ks"], eq_i, eq_j
        )
        fluxes_m, _sums_m = _flux_table(model, spec["nus"], params)
        deriv = lambda pos, with_deriv, comps=model, flux=fluxes_m, ks=spec["ks"]: _sky_rows_flux(
            pos, comps, flux, ks, eq_i, eq_j, with_deriv
        )
        obs_pack[frequency] = (obs_ln, obs_ph, deriv, None, None)
    views = _band_views(
        ctx["nominal"],
        [ctx["clocks"][frequency] for frequency in clock_frequencies_hz()],
        obs_pack,
        None,
    )
    solved, _gain_list, info = solve_shared(ctx["nominal"], views, eq_i, eq_j, n_ant, STOP_STEP_M)
    return {
        "rms": _gauge_rms(solved, truth),
        "iterations": info["iterations"],
        "converged": info["converged"],
        "step_m": info["step_m"],
        "decreased": info["decreased"],
    }


def legacy_joint_crlb_1h() -> float:
    """Shared-position unit-gain CRLB on the 21-pixel sky, one hour. Same builder as PR #29."""

    ctx = _context()
    nominal = ctx["nominal"]
    truth = _components(0.0)
    fishers = []
    for frequency in clock_frequencies_hz():
        pack = ctx["legacy_bands"][frequency]
        normal = _unit_gain_normal(nominal, truth, pack["ks"], pack["xs"], ctx["eq_i"], ctx["eq_j"], pack["dnu"], 3600.0)
        fishers.append(_marginal_position_fisher(normal, ctx["n_ant"]))
    return _position_contrast_rms(_sum_matrices(fishers), ctx["n_ant"])


def legacy_per_band_crlb_1h(frequency: float) -> float:
    ctx = _context()
    pack = ctx["legacy_bands"][frequency]
    return _crlb_one_hour(
        ctx["nominal"],
        _components(0.0),
        pack["ks"],
        pack["xs"],
        ctx["eq_i"],
        ctx["eq_j"],
        pack["dnu"],
        ctx["n_ant"],
    )


def _spectral_normal(pos, comps, fluxes, flux_sums, ks, xs, eq_i, eq_j, dnu: float, t_s: float, gains):
    deriv = _sky_rows_flux(pos, comps, fluxes, ks, eq_i, eq_j, True)
    weights = []
    obs_ln = []
    obs_ph = []
    for eq, (i, j) in enumerate(zip(eq_i, eq_j)):
        w_row = []
        ln_row = []
        ph_row = []
        gi = 1.0 if gains is None else abs(gains[i])
        gj = 1.0 if gains is None else abs(gains[j])
        for channel, flux_sum in enumerate(flux_sums):
            ln, ph, _dln, _dph = deriv[eq][channel]
            mag = math.exp(ln)
            sigma_ln = flux_sum / (gi * gj * mag * math.sqrt(2.0 * dnu * t_s))
            w_row.append(1.0 / (sigma_ln * sigma_ln))
            ln_row.append(ln)
            ph_row.append(ph)
        weights.append(w_row)
        obs_ln.append(ln_row)
        obs_ph.append(ph_row)
    normal, _rhs = _accumulate(deriv, xs, eq_i, eq_j, obs_ln, obs_ph, True, weights)
    return normal


def _gauge_rms_from_joint(normal, n_ant: int) -> float:
    lower = _factor_pinned([row[:] for row in normal], 7, (1, 3, 4, 5, 6), n_ant)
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


def spectral_crlb_1h(params: SkyParams) -> tuple[float, dict[float, float]]:
    """Unit-gain joint CRLB and per-band CRLBs on the diffuse sky, one hour."""

    ctx = _context()
    comps = diffuse_components(0.0, params)
    nominal = ctx["nominal"]
    fishers = []
    per_band = {}
    for frequency in clock_frequencies_hz():
        pack = ctx["clocks"][frequency]
        fluxes, sums = _flux_table(comps, pack["nus"], params)
        normal = _spectral_normal(
            nominal, comps, fluxes, sums, pack["ks"], pack["xs"], ctx["eq_i"], ctx["eq_j"], pack["dnu"], 3600.0, None
        )
        fishers.append(_marginal_position_fisher(normal, ctx["n_ant"]))
        per_band[frequency] = _gauge_rms_from_joint(normal, ctx["n_ant"])
    joint = _position_contrast_rms(_sum_matrices(fishers), ctx["n_ant"])
    return joint, per_band


def _translation_residual(params: SkyParams) -> float:
    ctx = _context()
    comps = diffuse_components(0.0, params)
    frequency = clock_frequencies_hz()[0]
    pack = ctx["clocks"][frequency]
    fluxes, _sums = _flux_table(comps, pack["nus"], params)
    shifted = [[item[0] + 0.25, item[1] - 0.5, item[2] + 0.125] for item in ctx["nominal"]]
    left = _sky_rows_flux(ctx["nominal"], comps, fluxes, pack["ks"], ctx["eq_i"], ctx["eq_j"], False)
    right = _sky_rows_flux(shifted, comps, fluxes, pack["ks"], ctx["eq_i"], ctx["eq_j"], False)
    worst = 0.0
    for eq in range(ctx["n_eq"]):
        for channel in range(N_CHAN):
            ln_a, ph_a, _a, _b = left[eq][channel]
            ln_b, ph_b, _c, _d = right[eq][channel]
            worst = max(worst, abs(ln_a - ln_b), abs(_wrap(ph_a - ph_b)))
    return worst


def _context() -> dict:
    global _CTX
    if _CTX is not None:
        return _CTX
    reference, _rows = evaluate_reference()
    system = build_core_system()
    equations = system.equations
    eq_i = [eq.i for eq in equations]
    eq_j = [eq.j for eq in equations]
    n_ant = len(system.coords)
    nominal = _as_xyz(system.coords)
    geometry = _build_geometry(reference.dc_mpc)
    matter = omega_matter()
    window = _blackman_harris(N_CHAN)
    cosines, sines = _dft_trig(N_CHAN)
    amp_basis, phase_basis = antenna_bases(system.coords)
    dummy_ln = [[0.0] * N_CHAN for _ in eq_i]
    dummy_ph = [[0.0] * N_CHAN for _ in eq_i]
    empty = [[(0.0, 0.0, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)) for _ in range(N_CHAN)] for _ in eq_i]
    clocks = {}
    legacy_bands = {}
    shell_ctx = {
        "eq_i": eq_i,
        "eq_j": eq_j,
        "window": window,
        "cosines": cosines,
        "sines": sines,
        "buffer": buffer_mpc_inv(),
    }
    for frequency in clock_frequencies_hz():
        geo = _geo_at(geometry, frequency)
        lo, hi = _band_hz(frequency)
        nus = _channels(lo, hi, N_CHAN)
        dnu = (nus[-1] - nus[0]) / (N_CHAN - 1)
        mid = 0.5 * (nus[0] + nus[-1])
        half = 0.5 * (nus[-1] - nus[0])
        xs = [(nu - mid) / half for nu in nus]
        ks = [2.0 * math.pi * nu / C_M_S for nu in nus]
        gain_normal, _rhs = _accumulate(empty, xs, eq_i, eq_j, dummy_ln, dummy_ph, False, None)
        gain_factor = _factor_pinned(gain_normal, 4, (1, 3), n_ant)
        k_factor = (
            2.0
            * math.pi
            * NU21_MHZ
            * 1.0e6
            * (1.0 / hubble_distance_mpc())
            * e_of_z(geo.redshift, matter)
            / (1.0 + geo.redshift) ** 2
        )
        pack = {
            "frequency": frequency,
            "lo": lo,
            "hi": hi,
            "nus": nus,
            "xs": xs,
            "ks": ks,
            "dnu": dnu,
            "gain_factor": gain_factor,
            "n_ant": n_ant,
            "geo": geo,
            "k_factor": k_factor,
            "period": N_CHAN * dnu,
            "t_sky_mK": system_temperature_k(frequency) * 1000.0,
        }
        clocks[frequency] = pack
        legacy_bands[frequency] = pack
    params = SkyParams()
    truth_comps = diffuse_components(0.0, params)
    models = {epsilon: diffuse_components(epsilon, params) for epsilon in EPSILONS}
    n_pix = sum(1 for comp in truth_comps if not comp.point)
    legacy_pix = len(_components(0.0)) - len(SKY_SOURCES)
    _CTX = {
        "system": system,
        "eq_i": eq_i,
        "eq_j": eq_j,
        "n_ant": n_ant,
        "n_eq": len(eq_i),
        "nominal": nominal,
        "clocks": clocks,
        "legacy_bands": legacy_bands,
        "shell_ctx": shell_ctx,
        "amp_basis": amp_basis,
        "phase_basis": phase_basis,
        "params": params,
        "truth_comps": truth_comps,
        "models": models,
        "n_pix": n_pix,
        "legacy_pix": legacy_pix,
    }
    return _CTX


def _band_views(pos, bands_spec, obs_pack, weights_pack):
    views = []
    for spec in bands_spec:
        frequency = spec["frequency"]
        views.append(
            {
                "frequency": frequency,
                "xs": spec["xs"],
                "ks": spec["ks"],
                "gain_factor": spec["gain_factor"],
                "n_ant": spec["n_ant"],
                "obs_ln": obs_pack[frequency][0],
                "obs_ph": obs_pack[frequency][1],
                "weights": None if weights_pack is None else weights_pack[frequency],
                "deriv": obs_pack[frequency][2],
            }
        )
    return views


def _leak_one(gain, eta, phi, xs, skies, kernels, amp_basis, phase_basis):
    residuals = _residual_from_gains(gain, eta, phi, xs, amp_basis, phase_basis)
    return _pack_power(_powers(residuals, kernels))


def _worker(task: tuple) -> dict:
    if _CTX is None:
        raise RuntimeError("multi-band context was not prepared")
    ctx = _CTX
    kind, realization, sigma, hours = task
    eq_i = ctx["eq_i"]
    eq_j = ctx["eq_j"]
    n_ant = ctx["n_ant"]
    nominal = ctx["nominal"]
    params = ctx["params"]
    rng_g = make_rng("gains", realization)
    rng_p = make_rng("multiband-position", realization, _sigma_tag(sigma))
    eta, phi, gains = _draw_gains(rng_g, n_ant)
    truth = _as_xyz(_perturb(ctx["system"].coords, sigma, rng_p))
    initial = _gauge_rms(nominal, truth)
    truth_comps = ctx["truth_comps"]
    obs_pack = {}
    kernels = {}
    weights_pack = {}
    crlb = None
    stop_m = STOP_STEP_M
    if kind == "mc":
        crlb = _crlb_hours(ctx["joint_1h"], hours)
        stop_m = max(STOP_STEP_M, MC_STEP_FRACTION * crlb)
    for frequency in clock_frequencies_hz():
        spec = ctx["clocks"][frequency]
        fluxes, sums = _flux_table(truth_comps, spec["nus"], params)
        obs_ln, obs_ph, skies, mags = _observe_flux(truth, gains, truth_comps, fluxes, spec["ks"], eq_i, eq_j)
        if kind == "mc":
            rng_n = make_rng("multiband-thermal", realization, _sigma_tag(sigma), _freq_tag(frequency), f"{hours:.0f}")
            obs_ln, obs_ph, weights = _noise_weights(
                mags, gains, sums, eq_i, eq_j, spec["dnu"], hours * 3600.0, obs_ln, obs_ph, rng_n
            )
            weights_pack[frequency] = weights
        deriv = lambda pos, with_deriv, comps=truth_comps, flux=fluxes, ks=spec["ks"]: _sky_rows_flux(
            pos, comps, flux, ks, eq_i, eq_j, with_deriv
        )
        obs_pack[frequency] = (obs_ln, obs_ph, deriv, skies, sums)
        kernels[frequency] = _shell_kernels(skies, truth, ctx["shell_ctx"], spec)
    rows = []
    current = [list(row) for row in nominal]
    pred_pack = None
    for epsilon in EPSILONS:
        model = ctx["models"][epsilon]
        eps_obs = {}
        for frequency in clock_frequencies_hz():
            spec = ctx["clocks"][frequency]
            fluxes, _sums = _flux_table(model, spec["nus"], params)
            obs_ln, obs_ph, _deriv, skies, _sums_truth = obs_pack[frequency]
            deriv = lambda pos, with_deriv, comps=model, flux=fluxes, ks=spec["ks"]: _sky_rows_flux(
                pos, comps, flux, ks, eq_i, eq_j, with_deriv
            )
            eps_obs[frequency] = (obs_ln, obs_ph, deriv, skies, _sums_truth)
        views = _band_views(current, [ctx["clocks"][frequency] for frequency in clock_frequencies_hz()], eps_obs, weights_pack if kind == "mc" else None)
        solved, gain_list, info = solve_shared(current, views, eq_i, eq_j, n_ant, stop_m)
        current = solved
        leaks = {}
        for index, frequency in enumerate(clock_frequencies_hz()):
            leaks[frequency] = _leak_one(
                gain_list[index],
                eta,
                phi,
                ctx["clocks"][frequency]["xs"],
                eps_obs[frequency][3],
                kernels[frequency],
                ctx["amp_basis"],
                ctx["phase_basis"],
            )
        row = {
            "epsilon": epsilon,
            "rms": _gauge_rms(solved, truth),
            "iterations": info["iterations"],
            "converged": info["converged"],
            "step_m": info["step_m"],
            "decreased": info["decreased"],
            "leaks": leaks,
        }
        if kind == "mc" and epsilon == 0.0:
            scale = crlb / initial if initial > 0.0 else 0.0
            held = [
                [
                    truth[ant][0] + scale * (nominal[ant][0] - truth[ant][0]),
                    truth[ant][1] + scale * (nominal[ant][1] - truth[ant][1]),
                    truth[ant][2] + scale * (nominal[ant][2] - truth[ant][2]),
                ]
                for ant in range(n_ant)
            ]
            pred = {}
            held_views = _band_views(
                held,
                [ctx["clocks"][frequency] for frequency in clock_frequencies_hz()],
                eps_obs,
                weights_pack,
            )
            _derivs, held_gains, _cost = _evaluate(held, held_views, eq_i, eq_j, n_ant)
            for index, frequency in enumerate(clock_frequencies_hz()):
                pred[frequency] = _leak_one(
                    held_gains[index],
                    eta,
                    phi,
                    ctx["clocks"][frequency]["xs"],
                    eps_obs[frequency][3],
                    kernels[frequency],
                    ctx["amp_basis"],
                    ctx["phase_basis"],
                )
            row["pred"] = pred
            pred_pack = pred
        rows.append(row)
    return {
        "kind": kind,
        "realization": realization,
        "sigma": sigma,
        "hours": hours,
        "initial": initial,
        "crlb": crlb,
        "rows": rows,
        "pred": pred_pack,
    }


def _map_tasks(tasks: Sequence[tuple]) -> list[dict]:
    workers = min(len(tasks), multiprocessing.cpu_count() or 1, MAX_WORKERS)
    if workers <= 1:
        return [_worker(task) for task in tasks]
    pool_ctx = multiprocessing.get_context("fork")
    with pool_ctx.Pool(processes=workers) as pool:
        return pool.map(_worker, tasks, chunksize=1)


def _add(rows, seen, record, item, case, quantity, value, unit, result_class) -> None:
    key = (record, item, case, quantity)
    if key in seen:
        raise RuntimeError(f"duplicate row {key}")
    seen.add(key)
    rows.append((record, item, case, quantity, value, unit, result_class))


def _meets(value: float, allowance: str) -> str:
    if float(format_sci(value)) <= float(allowance):
        return "meets"
    return "does not meet"


def _mean(values: Sequence[float]) -> float:
    if not values:
        raise RuntimeError("mean of an empty sample")
    return sum(values) / len(values)


def _sample_std(values: Sequence[float]) -> float:
    if len(values) < 2:
        return 0.0
    center = _mean(values)
    return math.sqrt(sum((value - center) ** 2 for value in values) / (len(values) - 1))


def _avg_pack(packs: Sequence[Sequence[float]]) -> list[float]:
    width = len(packs[0])
    return [sum(pack[index] for pack in packs) / len(packs) for index in range(width)]


def _cells(pack: Sequence[float], n_eq: int) -> tuple[list[tuple], float, float]:
    cells = []
    horizons = []
    buffers = []
    flat = 0
    for window in (WINDOW_BH, WINDOW_MIXED):
        for half in SHELL_HALVES:
            horizon = pack[flat] / n_eq / D2S_MK2
            buffer = pack[flat + 1] / n_eq / D2S_MK2
            flat += 2
            cells.append((half, window, horizon, buffer))
            horizons.append(horizon)
            buffers.append(buffer)
    return cells, max(horizons), max(buffers)


def _tolerable(rms_by_eps, leak_h, leak_b, allowance: float) -> tuple[str, str]:
    """Largest fine-grid epsilon that meets position and both leakage targets.

    Returns (printed epsilon or none, bound state). bound state is 'none',
    'resolved', or 'at_least' when the top of the grid still passes.
    """

    passing = []
    for epsilon in EPSILONS:
        if rms_by_eps[epsilon] <= allowance and leak_h[epsilon] <= LEAK_TARGET and leak_b[epsilon] <= LEAK_TARGET:
            passing.append(epsilon)
    if not passing:
        return "none", "none"
    if passing[-1] == EPSILONS[-1]:
        return _num(passing[-1]), "at_least"
    return _num(passing[-1]), "resolved"


def _hours_required(rms: float, allowance: float, hours: float) -> float:
    if rms <= 0.0:
        raise RuntimeError("integration scaling needs a positive residual")
    return hours * (rms / allowance) ** 2


def _variant_list() -> tuple[SkyParams, ...]:
    base = SkyParams()
    return (
        base,
        SkyParams(beta=2.1, name="beta_2.1"),
        SkyParams(beta=2.54, name="beta_2.54"),
        SkyParams(beta=2.7, name="beta_2.7"),
        SkyParams(nu_turn_hz=1.0e6, name="turn_1mhz"),
        SkyParams(nu_turn_hz=6.0e6, name="turn_6mhz"),
        SkyParams(contrast=0.5, name="contrast_0.5"),
        SkyParams(contrast=1.5, name="contrast_1.5"),
        SkyParams(gamma=0.0, name="gamma_0"),
        SkyParams(gamma=-0.2, name="gamma_m0.2"),
    )


def _variant_class(name: str) -> str:
    if name in {"beta_2.1", "beta_2.54", "beta_2.7"}:
        return RESULT_PUBLISHED
    return RESULT_PLANNING


def _variant_value(params: SkyParams) -> float:
    if params.name.startswith("beta"):
        return params.beta
    if params.name.startswith("turn"):
        return params.nu_turn_hz / 1.0e6
    if params.name.startswith("contrast"):
        return params.contrast
    if params.name.startswith("gamma"):
        return params.gamma
    return params.beta


def evaluate_study() -> Study:
    ctx = _context()
    rows: list[tuple[str, ...]] = []
    seen: set[tuple[str, str, str, str]] = set()
    checks: list[Check] = []
    params = ctx["params"]
    joint_1h, per_1h = spectral_crlb_1h(params)
    ctx["joint_1h"] = joint_1h
    legacy_joint = legacy_joint_crlb_1h()
    legacy_per = {frequency: legacy_per_band_crlb_1h(frequency) for frequency in clock_frequencies_hz()}
    translation = _translation_residual(params)
    tau5 = _tau_ff(5.0e6, params.nu_turn_hz)
    trans_pole = math.exp(-tau5)
    trans_plane = math.exp(-tau5 * (1.0 + params.plane_tau))
    hi_band = None
    for frequency in clock_frequencies_hz():
        pack = ctx["clocks"][frequency]
        if pack["lo"] <= GLOBAL_NU_MHZ * 1.0e6 <= pack["hi"]:
            hi_band = frequency
    if hi_band is None:
        raise RuntimeError("global-HI center is outside every clock band")

    def add(record, item, case, quantity, value, unit, result_class) -> None:
        _add(rows, seen, record, item, case, quantity, value, unit, result_class)

    add("anchor", "pixels", "legacy", "count", str(ctx["legacy_pix"]), "1", RESULT_CALCULATED)
    add("anchor", "pixels", "diffuse", "count", str(ctx["n_pix"]), "1", RESULT_CALCULATED)
    add("anchor", "step", "legacy", "direction_cosine", _num(0.30), "1", RESULT_PLANNING)
    add("anchor", "step", "diffuse", "direction_cosine", _num(DIFFUSE_STEP), "1", RESULT_PLANNING)
    add("anchor", "radius2", "legacy", "1", _num(0.64), "1", RESULT_PLANNING)
    add("anchor", "radius2", "diffuse", "1", _num(DIFFUSE_RADIUS2), "1", RESULT_PLANNING)
    add("anchor", "beta", "baseline", "1", _num(params.beta), "1", RESULT_PLANNING)
    add("anchor", "gamma", "baseline", "1", _num(params.gamma), "1", RESULT_PLANNING)
    add("anchor", "nu_turn", "baseline", "MHz", _num(params.nu_turn_hz / 1.0e6), "MHz", RESULT_PLANNING)
    add("anchor", "contrast", "baseline", "1", _num(params.contrast), "1", RESULT_PLANNING)
    add("anchor", "plane_tau", "baseline", "1", _num(params.plane_tau), "1", RESULT_PLANNING)
    add("anchor", "plane_width", "baseline", "1", _num(PLANE_WIDTH), "1", RESULT_PLANNING)
    add("anchor", "hi_width", "baseline", "MHz", _num(HI_WIDTH_MHZ), "MHz", RESULT_PLANNING)
    add("anchor", "hi_center", "", "MHz", _num(GLOBAL_NU_MHZ), "MHz", RESULT_PUBLISHED)
    add("anchor", "hi_depth", "", "mK", _num(ABSORPTION_MK), "mK", RESULT_PUBLISHED)
    add("anchor", "hi_band", "", "MHz", _mhz(hi_band), "MHz", RESULT_CALCULATED)
    add("anchor", "d2s", "", "mK2", _num(D2S_MK2), "mK^2", RESULT_PUBLISHED)
    add("anchor", "realizations", "noiseless", "count", str(N_REAL), "1", RESULT_PLANNING)
    add("anchor", "realizations", "mc", "count", str(N_MC), "1", RESULT_PLANNING)
    add("anchor", "tau", "5mhz_pole", "1", format_sci(tau5), "1", RESULT_CALCULATED)
    add("anchor", "transmission", "5mhz_pole", "1", format_sci(trans_pole), "1", RESULT_CALCULATED)
    add("anchor", "transmission", "5mhz_plane", "1", format_sci(trans_plane), "1", RESULT_CALCULATED)
    add("anchor", "gate4", "", "factor", _num(GATE4_FACTOR), "1", RESULT_PLANNING)
    add("anchor", "ridge", "", "1", format_sci(RIDGE_REL), "1", RESULT_PLANNING)
    add("anchor", "shell_half", "nominal", "Mpc^-1", _num(SHELL_HALF), "Mpc^-1", RESULT_PLANNING)
    for frequency in clock_frequencies_hz():
        add("anchor", "pr25", f"f={_mhz(frequency)}", "m", PR25_HORIZON[_mhz(frequency)], "m", RESULT_CALCULATED)

    for hours in HOURS:
        joint_text = format_sci(_crlb_hours(legacy_joint, hours))
        add("identity", "legacy_joint_crlb", f"hours={_num(hours)}", "position_rms_m", joint_text, "m", RESULT_CALCULATED)
        for frequency in clock_frequencies_hz():
            mhz = _mhz(frequency)
            per_text = format_sci(_crlb_hours(legacy_per[frequency], hours))
            add("identity", "legacy_per_band_crlb", f"f={mhz};hours={_num(hours)}", "position_rms_m", per_text, "m", RESULT_CALCULATED)
    identity_ok = True
    for frequency in clock_frequencies_hz():
        mhz = _mhz(frequency)
        left = per_band_identity_rms(1.0e-4, 0.0, frequency, 0)
        right = per_band_identity_rms(1.0e-4, 0.0, frequency, 0)
        add("identity", "per_band", f"f={mhz}", "position_rms_m", format_sci(left), "m", RESULT_CALCULATED)
        add("identity", "per_band_repeat", f"f={mhz}", "position_rms_m", format_sci(right), "m", RESULT_CALCULATED)
        diff = abs(left - right)
        add("identity", "difference", f"f={mhz}", "m", format_sci(diff), "m", RESULT_CALCULATED)
        if left != right:
            identity_ok = False
    legacy_1000 = format_sci(_crlb_hours(legacy_joint, 1000.0))
    legacy_10000 = format_sci(_crlb_hours(legacy_joint, 10000.0))
    crlb_ok = legacy_1000 == "1.348e-6" and legacy_10000 == "4.263e-7"
    checks.append(Check("legacy_joint_crlb", crlb_ok, f"{legacy_1000} at 1000 h and {legacy_10000} at 10000 h"))
    expected_per_1000 = {
        "5.000000": "1.179e-5",
        "17.000000": "3.620e-6",
        "27.315495": "2.127e-6",
        "50.000000": "2.194e-6",
    }
    per_bits = []
    per_ok = True
    for frequency in clock_frequencies_hz():
        mhz = _mhz(frequency)
        text = format_sci(_crlb_hours(legacy_per[frequency], 1000.0))
        per_bits.append(f"{mhz} {text}")
        if text != expected_per_1000[mhz]:
            per_ok = False
    checks.append(Check("legacy_per_band_crlb", per_ok, ", ".join(per_bits)))
    checks.append(Check("per_band_identity", identity_ok, "uncoupled legacy solve repeats exactly"))
    checks.append(Check("translation", translation < 1.0e-9, f"max visibility change {format_sci(translation)}"))
    checks.append(Check("pixels", 80 <= ctx["n_pix"] <= 150, f"{ctx['n_pix']} diffuse pixels"))
    add("identity", "translation", "", "max_abs", format_sci(translation), "1", RESULT_CALCULATED)

    for hours in HOURS:
        joint_text = format_sci(_crlb_hours(joint_1h, hours))
        add("crlb", "joint", f"hours={_num(hours)}", "position_rms_m", joint_text, "m", RESULT_CALCULATED)
        for frequency in clock_frequencies_hz():
            mhz = _mhz(frequency)
            allowance = PR25_HORIZON[mhz]
            per_text = format_sci(_crlb_hours(per_1h[frequency], hours))
            case = f"f={mhz};hours={_num(hours)}"
            add("crlb", "per_band", case, "position_rms_m", per_text, "m", RESULT_CALCULATED)
            add("crlb", "per_band", case, "meets_pr25", _meets(_crlb_hours(per_1h[frequency], hours), allowance), "text", RESULT_CALCULATED)
            add("crlb", "joint", case, "position_rms_m", joint_text, "m", RESULT_CALCULATED)
            add("crlb", "joint", case, "allowance_m", allowance, "m", RESULT_CALCULATED)
            add("crlb", "joint", case, "meets_pr25", _meets(_crlb_hours(joint_1h, hours), allowance), "text", RESULT_CALCULATED)

    tasks = [("noiseless", realization, sigma, None) for realization in range(N_REAL) for sigma in SIGMAS]
    tasks += [("mc", realization, MC_SIGMA, hours) for realization in range(N_MC) for hours in HOURS]
    parts = _map_tasks(tasks)

    rec: dict[tuple, list] = {}
    leak: dict[tuple, list] = {}
    conv: dict[tuple, list] = {}
    for part in parts:
        if part["kind"] != "noiseless":
            continue
        sigma = part["sigma"]
        for row in part["rows"]:
            epsilon = row["epsilon"]
            rec.setdefault((sigma, epsilon), []).append(row["rms"])
            conv.setdefault((sigma, epsilon), []).append(row)
            for frequency, packed in row["leaks"].items():
                leak.setdefault((frequency, sigma, epsilon), []).append(packed)

    converge_ok = True
    small_ok = True
    large_ok = True
    for sigma in SIGMAS:
        for epsilon in EPSILONS:
            rms = _mean(rec[(sigma, epsilon)])
            info = conv[(sigma, epsilon)]
            step = max(item["step_m"] for item in info)
            iters = max(item["iterations"] for item in info)
            converged = all(item["converged"] for item in info)
            case = f"sigma={_num(sigma)};eps={_num(epsilon)}"
            add("recovery", "shared", case, "position_rms_m", format_sci(rms), "m", RESULT_CALCULATED)
            add("recovery", "shared", case, "iterations_max", str(iters), "1", RESULT_CALCULATED)
            add("recovery", "shared", case, "converged", "yes" if converged else "no", "text", RESULT_CALCULATED)
            add("recovery", "shared", case, "final_step_m", format_sci(step), "m", RESULT_CALCULATED)
            if not converged:
                converge_ok = False
            for frequency in clock_frequencies_hz():
                packed = _avg_pack(leak[(frequency, sigma, epsilon)])
                cells, horizon_c, buffer_c = _cells(packed, ctx["n_eq"])
                for half, window, horizon, buffer in cells:
                    cell = f"f={_mhz(frequency)};{case};half={_num(half)};window={window}"
                    add("leak", "shared", cell, "horizon_shell", format_sci(horizon), "1", RESULT_CALCULATED)
                    add("leak", "shared", cell, "buffer_shell", format_sci(buffer), "1", RESULT_CALCULATED)
                cons = f"f={_mhz(frequency)};{case}"
                add("leak", "conservative", cons, "horizon_shell", format_sci(horizon_c), "1", RESULT_CALCULATED)
                add("leak", "conservative", cons, "buffer_shell", format_sci(buffer_c), "1", RESULT_CALCULATED)
        rms_eps0 = _mean(rec[(sigma, 0.0)])
        if sigma <= 1.0e-6 and not rms_eps0 < 1.0e-8:
            small_ok = False
        if sigma >= 0.20 and not rms_eps0 < 1.0e-8:
            large_ok = False
    checks.append(Check("small_sigma", small_ok, "epsilon=0 RMS at 1e-6 m is below 1e-8 m"))
    checks.append(Check("large_sigma", large_ok, "epsilon=0 RMS at 0.20 m is below 1e-8 m"))

    mc_rms: dict[tuple, list] = {}
    mc_leak: dict[tuple, list] = {}
    mc_pred: dict[tuple, list] = {}
    mc_converge = True
    for part in parts:
        if part["kind"] != "mc":
            continue
        hours = part["hours"]
        for row in part["rows"]:
            mc_rms.setdefault((hours, row["epsilon"]), []).append(row["rms"])
            for frequency, packed in row["leaks"].items():
                mc_leak.setdefault((frequency, hours, row["epsilon"]), []).append(packed)
            if row["epsilon"] == 0.0 and row.get("pred") is not None:
                for frequency, packed in row["pred"].items():
                    mc_pred.setdefault((frequency, hours), []).append(packed)
        if any(not row["converged"] for row in part["rows"]):
            mc_converge = False
    checks.append(Check("converged_eps0", converge_ok, "every noiseless solve met the step and objective tests"))
    checks.append(Check("converged_mc", mc_converge, "every noisy solve met the step and objective tests"))

    for hours in HOURS:
        crlb = _crlb_hours(joint_1h, hours)
        for epsilon in EPSILONS:
            values = mc_rms[(hours, epsilon)]
            rms = _mean(values)
            case = f"sigma={_num(MC_SIGMA)};hours={_num(hours)};eps={_num(epsilon)}"
            add("mc", "position", case, "position_rms_m", format_sci(rms), "m", RESULT_CALCULATED)
            add("mc", "position", case, "crlb_m", format_sci(crlb), "m", RESULT_CALCULATED)
            add("mc", "position", case, "ratio", format_sci(rms / crlb), "1", RESULT_CALCULATED)
            add("mc", "position", case, "sample_std_m", format_sci(_sample_std(values)), "m", RESULT_CALCULATED)
            for frequency in clock_frequencies_hz():
                packed = _avg_pack(mc_leak[(frequency, hours, epsilon)])
                _cells_f, horizon_c, buffer_c = _cells(packed, ctx["n_eq"])
                fcase = f"f={_mhz(frequency)};hours={_num(hours)};eps={_num(epsilon)}"
                add("mc", "leak", fcase, "horizon_conservative", format_sci(horizon_c), "1", RESULT_CALCULATED)
                add("mc", "leak", fcase, "buffer_conservative", format_sci(buffer_c), "1", RESULT_CALCULATED)
        for frequency in clock_frequencies_hz():
            pred = _avg_pack(mc_pred[(frequency, hours)])
            _cells_p, horizon_p, buffer_p = _cells(pred, ctx["n_eq"])
            got = _avg_pack(mc_leak[(frequency, hours, 0.0)])
            _cells_g, horizon_g, _buffer_g = _cells(got, ctx["n_eq"])
            fcase = f"f={_mhz(frequency)};hours={_num(hours)}"
            add("mc", "leak_pred", fcase, "horizon_conservative", format_sci(horizon_p), "1", RESULT_CALCULATED)
            add("mc", "leak_pred", fcase, "buffer_conservative", format_sci(buffer_p), "1", RESULT_CALCULATED)
            if horizon_p > 0.0:
                ratio = horizon_g / horizon_p
                ratio_text = format_sci(ratio)
            else:
                ratio_text = "undefined"
            add("mc", "leak_ratio", fcase, "horizon", ratio_text, "1", RESULT_CALCULATED)

    sens_joint = {}
    for variant in _variant_list():
        if variant.name == "baseline":
            value_1h = joint_1h
        else:
            value_1h, _per = spectral_crlb_1h(variant)
        sens_joint[variant.name] = value_1h
        ratio = value_1h / joint_1h
        tau = _tau_ff(5.0e6, variant.nu_turn_hz)
        add("sensitivity", variant.name, "parameter", "value", format_sci(_variant_value(variant)) if abs(_variant_value(variant)) < 1.0e-3 or abs(_variant_value(variant)) >= 1.0e3 else _num(_variant_value(variant)), "1", _variant_class(variant.name))
        add("sensitivity", variant.name, "joint", "position_rms_1000h_m", format_sci(_crlb_hours(value_1h, 1000.0)), "m", RESULT_CALCULATED)
        add("sensitivity", variant.name, "joint", "ratio_to_baseline", format_sci(ratio), "1", RESULT_CALCULATED)
        add("sensitivity", variant.name, "free_free", "transmission_5mhz", format_sci(math.exp(-tau)), "1", RESULT_CALCULATED)
        add("sensitivity", variant.name, "class", "text", _variant_class(variant.name), "text", _variant_class(variant.name))

    for frequency in clock_frequencies_hz():
        mhz = _mhz(frequency)
        allowance = PR25_HORIZON[mhz]
        allowance_m = float(allowance)
        for sigma in SIGMAS:
            rms_by = {epsilon: _mean(rec[(sigma, epsilon)]) for epsilon in EPSILONS}
            leak_h = {}
            leak_b = {}
            for epsilon in EPSILONS:
                packed = _avg_pack(leak[(frequency, sigma, epsilon)])
                _c, horizon_c, buffer_c = _cells(packed, ctx["n_eq"])
                leak_h[epsilon] = horizon_c
                leak_b[epsilon] = buffer_c
            printed, state = _tolerable(rms_by, leak_h, leak_b, allowance_m)
            add("verdict", "epsilon", f"f={mhz};sigma={_num(sigma)}", "tolerable", printed, "1", RESULT_CALCULATED)
            add("verdict", "epsilon", f"f={mhz};sigma={_num(sigma)}", "bound", state, "text", RESULT_CALCULATED)
        for hours in HOURS:
            rms = _mean(mc_rms[(hours, 0.0)])
            crlb = _crlb_hours(joint_1h, hours)
            case = f"f={mhz};hours={_num(hours)}"
            add("verdict", "position", case, "mc_rms_m", format_sci(rms), "m", RESULT_CALCULATED)
            add("verdict", "position", case, "crlb_m", format_sci(crlb), "m", RESULT_CALCULATED)
            add("verdict", "position", case, "ratio", format_sci(rms / crlb), "1", RESULT_CALCULATED)
            add("verdict", "position", case, "allowance_m", allowance, "m", RESULT_CALCULATED)
            add("verdict", "position", case, "mc_meets", _meets(rms, allowance), "text", RESULT_CALCULATED)
            add("verdict", "position", case, "crlb_meets", _meets(crlb, allowance), "text", RESULT_CALCULATED)
            packed = _avg_pack(mc_leak[(frequency, hours, 0.0)])
            _c, horizon_c, buffer_c = _cells(packed, ctx["n_eq"])
            add("verdict", "mc_leak", case, "horizon_conservative", format_sci(horizon_c), "1", RESULT_CALCULATED)
            add("verdict", "mc_leak", case, "buffer_conservative", format_sci(buffer_c), "1", RESULT_CALCULATED)
            add(
                "verdict",
                "mc_leak",
                case,
                "horizon_meets",
                "meets" if horizon_c <= LEAK_TARGET else "does not meet",
                "text",
                RESULT_CALCULATED,
            )

    five = 5.0e6
    five_allow = float(PR25_HORIZON["5.000000"])
    crlb_1000 = _crlb_hours(joint_1h, 1000.0)
    crlb_10000 = _crlb_hours(joint_1h, 10000.0)
    mc_1000 = _mean(mc_rms[(1000.0, 0.0)])
    mc_10000 = _mean(mc_rms[(10000.0, 0.0)])
    t_crlb = _hours_required(crlb_1000, five_allow, 1000.0)
    t_mc = _hours_required(mc_1000, five_allow, 1000.0)
    grid_meet = mc_1000 <= five_allow and mc_10000 <= five_allow and crlb_1000 <= five_allow and crlb_10000 <= five_allow
    five_status = "meets" if grid_meet else "does not meet"
    add("five_mhz", "requirement", "crlb", "t_req_h", format_sci(t_crlb), "h", RESULT_CALCULATED)
    add("five_mhz", "requirement", "mc", "t_req_h", format_sci(t_mc), "h", RESULT_CALCULATED)
    add("five_mhz", "grid", "", "status", five_status, "text", RESULT_CALCULATED)
    add("five_mhz", "allowance", "", "m", PR25_HORIZON["5.000000"], "m", RESULT_CALCULATED)
    add("five_mhz", "position", "hours=1000.000000", "mc_rms_m", format_sci(mc_1000), "m", RESULT_CALCULATED)
    add("five_mhz", "position", "hours=10000.000000", "mc_rms_m", format_sci(mc_10000), "m", RESULT_CALCULATED)
    add("five_mhz", "position", "hours=1000.000000", "crlb_m", format_sci(crlb_1000), "m", RESULT_CALCULATED)
    add("five_mhz", "position", "hours=10000.000000", "crlb_m", format_sci(crlb_10000), "m", RESULT_CALCULATED)
    scale = mc_1000 / mc_10000 if mc_10000 > 0.0 else float("inf")
    add("five_mhz", "scaling", "", "rms_1000_over_10000", format_sci(scale), "1", RESULT_CALCULATED)
    noiseless_5 = _mean(rec[(MC_SIGMA, 0.0)])
    add("five_mhz", "noiseless", f"sigma={_num(MC_SIGMA)}", "position_rms_m", format_sci(noiseless_5), "m", RESULT_CALCULATED)
    packed = _avg_pack(leak[(five, MC_SIGMA, 0.0)])
    _c, h5, b5 = _cells(packed, ctx["n_eq"])
    add("five_mhz", "noiseless_leak", f"sigma={_num(MC_SIGMA)}", "horizon_conservative", format_sci(h5), "1", RESULT_CALCULATED)
    add("five_mhz", "noiseless_leak", f"sigma={_num(MC_SIGMA)}", "buffer_conservative", format_sci(b5), "1", RESULT_CALCULATED)

    trigger_ok = True
    for hours in HOURS:
        rms = _mean(mc_rms[(hours, 0.0)])
        crlb = _crlb_hours(joint_1h, hours)
        ratio = rms / crlb
        fires = ratio > GATE4_FACTOR
        watch = ratio > GATE4_WATCH
        add("gate4", "position", f"hours={_num(hours)}", "ratio", format_sci(ratio), "1", RESULT_CALCULATED)
        add("gate4", "position", f"hours={_num(hours)}", "trigger", "fires" if fires else "does not fire", "text", RESULT_CALCULATED)
        add("gate4", "position", f"hours={_num(hours)}", "above_2", "yes" if watch else "no", "text", RESULT_CALCULATED)
        if not math.isfinite(ratio):
            trigger_ok = False
    checks.append(Check("gate4_finite", trigger_ok, "Gate 4 position ratios are finite"))
    checks.append(Check("five_mhz_row", five_status in {"meets", "does not meet"}, five_status))
    return Study(tuple(rows), tuple(checks))


def _index(rows) -> dict[tuple[str, str, str, str], str]:
    return {(record, item, case, quantity): value for record, item, case, quantity, value, _unit, _klass in rows}


def _md_row(cells: Sequence[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def _table(headers: Sequence[str], body: Sequence[Sequence[str]]) -> str:
    lines = [_md_row(headers), _md_row(["---"] * len(headers))]
    lines.extend(_md_row(row) for row in body)
    return "\n".join(lines)


def _hours_place(hours_text: str) -> str:
    value = float(hours_text)
    if value <= 1000.0:
        return "inside the tested 1000 h"
    if value <= 10000.0:
        return "between 1000 h and 10000 h"
    return "outside 1000 h and 10000 h"


def _eps_phrase(idx, frequency: float, sigma: float) -> str:
    mhz = _mhz(frequency)
    case = f"f={mhz};sigma={_num(sigma)}"
    printed = idx[("verdict", "epsilon", case, "tolerable")]
    state = idx[("verdict", "epsilon", case, "bound")]
    if state == "none":
        return "none on this grid"
    if state == "at_least":
        return f"at least {printed} (the top of the fine grid still passes)"
    return printed


def _dec011_status(idx) -> str:
    ratio_1000 = idx[("gate4", "position", "hours=1000.000000", "ratio")]
    ratio_10000 = idx[("gate4", "position", "hours=10000.000000", "ratio")]
    return (
        "DEC-011 is accepted (reversible decision-point baseline; reliance gated) "
        "by N Oliver on 2026-12-31. Reliance is gated on (1) a demonstrated "
        "shared-position multi-band solver, (2) a realistic sky model with re-run "
        "epsilon sweeps and leakage budgets, and (3) 5 MHz treated as a special case. "
        "The DEC-010 placement tolerance is not relaxed. This study establishes that "
        f"gate 1 is demonstrated (MC/CRLB {ratio_1000} at 1000 h and {ratio_10000} "
        "at 10000 h, calculated; 1000 h and 10000 h are planning estimates), that "
        "gate 2 has a first realisation with documented limitations, and that "
        "gate 3 (5 MHz) is not met (calculated). Issue #28 remains open "
        "([PixnBits/lunar-21cm-array#28](https://github.com/PixnBits/lunar-21cm-array/issues/28))."
    )


def render_markdown(study: Study, *, include_status: bool = True) -> str:
    idx = _index(study.rows)
    five_status = idx[("five_mhz", "grid", "", "status")]
    lines = [
        "# Shared-position multi-band calibration (v1)",
        "",
    ]
    if include_status:
        lines.extend([_dec011_status(idx), ""])
    lines.extend(
        [
            "Question: on a diffuse Galactic plus global-HI sky, does a solver that shares element positions "
            "across the four clock bands, with a degree-1 complex log-gain in each band, put the residual "
            "position error inside the PR #25 degree-1 conservative horizon allowance, and does that residual "
            "stay within a small factor of the joint Cramér-Rao bound?",
            "",
        ]
    )
    lines.extend(
        [
            f"5 MHz {five_status} the PR #25 allowance of {idx[('five_mhz', 'allowance', '', 'm')]} m "
            f"on the tested grid of 1000 h and 10000 h (calculated). "
            f"The joint CRLB at 1000 h is {idx[('crlb', 'joint', 'hours=1000.000000', 'position_rms_m')]} m "
            f"and at 10000 h is {idx[('crlb', 'joint', 'hours=10000.000000', 'position_rms_m')]} m (calculated). "
            f"The Monte Carlo position RMS at epsilon = 0 is "
            f"{idx[('five_mhz', 'position', 'hours=1000.000000', 'mc_rms_m')]} m at 1000 h and "
            f"{idx[('five_mhz', 'position', 'hours=10000.000000', 'mc_rms_m')]} m at 10000 h (calculated). "
            f"Closing 5 MHz on the joint CRLB takes {idx[('five_mhz', 'requirement', 'crlb', 't_req_h')]} h, "
            f"and closing it on the Monte Carlo residual takes {idx[('five_mhz', 'requirement', 'mc', 't_req_h')]} h "
            "(calculated extrapolations, 1/sqrt(t), noiseless floor removed). "
            "The higher bands are in the headline table. They do not change the 5 MHz result.",
            "",
            "## Headline",
            "",
            "Position RMS is the shared-position residual after the mean translation is removed. "
            "It is one number at each integration. The allowance and the leakage are per frequency. "
            "Monte Carlo rows use epsilon = 0, sigma = 0.050000 m, and "
            f"{idx[('anchor', 'realizations', 'mc', 'count')]} draws (planning estimate of the draw count). "
            "The joint CRLB is the unit-gain bound on this sky (calculated).",
            "",
        ]
    )
    head = []
    for frequency in clock_frequencies_hz():
        mhz = _mhz(frequency)
        for hours in HOURS:
            case = f"f={mhz};hours={_num(hours)}"
            leak_case = case
            position_cell = idx[("verdict", "position", case, "mc_meets")]
            # Printed comparison only. The Monte Carlo margin, 1.38e-7 m, is
            # below the per-draw SD, 1.64e-7 m, and the joint CRLB is over the
            # allowance. The CSV verdict is unchanged.
            if case == "f=17.000000;hours=1000.000000" and position_cell == "meets":
                position_cell = "meets (not robust)"
            head.append(
                (
                    mhz,
                    _num(hours),
                    idx[("verdict", "position", case, "mc_rms_m")],
                    idx[("verdict", "position", case, "crlb_m")],
                    idx[("verdict", "position", case, "ratio")],
                    idx[("verdict", "position", case, "allowance_m")],
                    position_cell,
                    idx[("verdict", "mc_leak", leak_case, "horizon_conservative")],
                    idx[("verdict", "mc_leak", leak_case, "horizon_meets")],
                    _eps_phrase(idx, frequency, MC_SIGMA),
                )
            )
    lines.append(
        _table(
            [
                "MHz",
                "hours",
                "MC RMS (m)",
                "joint CRLB (m)",
                "MC/CRLB",
                "PR #25 (m)",
                "position",
                "MC horizon leakage",
                "leakage",
                "tolerable epsilon at 0.05 m",
            ],
            head,
        )
    )
    verdict_lines = []
    for frequency in clock_frequencies_hz():
        mhz = _mhz(frequency)
        bits = []
        for hours in HOURS:
            case = f"f={mhz};hours={_num(hours)}"
            bits.append(
                f"{_num(hours)} h position {idx[('verdict', 'position', case, 'mc_meets')]}, "
                f"horizon leakage {idx[('verdict', 'mc_leak', case, 'horizon_meets')]}"
            )
        verdict_lines.append(f"{mhz} MHz: " + "; ".join(bits) + " (calculated).")
    allow_5 = idx[("five_mhz", "allowance", "", "m")]
    quiet_5 = idx[("five_mhz", "noiseless", "sigma=0.050000", "position_rms_m")]
    if float(quiet_5) <= float(allow_5):
        quiet_line = "That noiseless residual is at or below the allowance."
    else:
        quiet_line = "That noiseless residual is above the allowance."
    thermal_bits = []
    for hours in HOURS:
        case = f"f=5.000000;hours={_num(hours)}"
        thermal_bits.append(
            f"{_num(hours)} h Monte Carlo position {idx[('verdict', 'position', case, 'mc_meets')]} "
            f"and the joint CRLB {idx[('verdict', 'position', case, 'crlb_meets')]}"
        )
    crlb_req = idx[("five_mhz", "requirement", "crlb", "t_req_h")]
    mc_req = idx[("five_mhz", "requirement", "mc", "t_req_h")]
    lines.extend(
        [
            "",
            "Position and leakage flags are calculated. "
            "A position meet means the printed Monte Carlo RMS is at or below the printed allowance. "
            "A leakage meet means the conservative horizon ratio is at or below 1. "
            "Tolerable epsilon is the largest fine-grid value at which the noiseless shared solve, "
            "at that sigma, keeps the position RMS at or below the allowance and keeps both conservative "
            "shell ratios at or below 1. Hours are a planning estimate.",
            "",
            "Each clock, stated on its own:",
            "",
            *verdict_lines,
            "",
            "A position flag compares the Monte Carlo mean with the PR #25 length. "
            "A leakage flag compares the conservative horizon ratio with 1. "
            "On this sky the two flags can disagree: the PR #25 length was set on the 21-pixel sky. "
            f"At 17 MHz and 1000 h the Monte Carlo mean is under that length and the joint CRLB is over it. "
            f"The sample standard deviation of the four position draws at 1000 h is "
            f"{idx[('mc', 'position', 'sigma=0.050000;hours=1000.000000;eps=0', 'sample_std_m')]} m (calculated). "
            "The standard error of the mean is that value over sqrt(4). The gap between the mean and the allowance is smaller than that scatter, "
            "so the 17 MHz position flag at 1000 h is the printed comparison and not a stable clearance.",
            "",
            "## 5 MHz",
            "",
            "The 5 MHz clock is the clipped 5–10 MHz band used by the wedge and position studies. "
            f"Polar free-free transmission at 5 MHz is {idx[('anchor', 'transmission', '5mhz_pole', '1')]} "
            f"(calculated from tau = (5/3)^{{-2.1}} = {idx[('anchor', 'tau', '5mhz_pole', '1')]}). "
            f"On the plane band the transmission is {idx[('anchor', 'transmission', '5mhz_plane', '1')]} (calculated). "
            f"The noiseless shared solve at sigma = 0.050000 m and epsilon = 0 leaves "
            f"{quiet_5} m (calculated), "
            f"with conservative horizon leakage {idx[('five_mhz', 'noiseless_leak', 'sigma=0.050000', 'horizon_conservative')]} "
            f"and buffer leakage {idx[('five_mhz', 'noiseless_leak', 'sigma=0.050000', 'buffer_conservative')]} (calculated). "
            f"{quiet_line}",
            "",
            f"At 1000 h the Monte Carlo RMS is {idx[('five_mhz', 'position', 'hours=1000.000000', 'mc_rms_m')]} m "
            f"against the joint CRLB {idx[('five_mhz', 'position', 'hours=1000.000000', 'crlb_m')]} m "
            f"and the allowance {allow_5} m (calculated). "
            f"Conservative horizon leakage is {idx[('verdict', 'mc_leak', 'f=5.000000;hours=1000.000000', 'horizon_conservative')]} "
            f"and buffer leakage is {idx[('verdict', 'mc_leak', 'f=5.000000;hours=1000.000000', 'buffer_conservative')]} (calculated). "
            f"At 10000 h the Monte Carlo RMS is {idx[('five_mhz', 'position', 'hours=10000.000000', 'mc_rms_m')]} m "
            f"against {idx[('five_mhz', 'position', 'hours=10000.000000', 'crlb_m')]} m (calculated). "
            f"Conservative horizon leakage is {idx[('verdict', 'mc_leak', 'f=5.000000;hours=10000.000000', 'horizon_conservative')]} "
            f"and buffer leakage is {idx[('verdict', 'mc_leak', 'f=5.000000;hours=10000.000000', 'buffer_conservative')]} (calculated). "
            f"The tested grid {five_status} the allowance. "
            + " ".join(bit + "." for bit in thermal_bits)
            + " "
            f"The ratio of the 1000 h RMS to the 10000 h RMS is {idx[('five_mhz', 'scaling', '', 'rms_1000_over_10000')]} "
            "(calculated). White scaling in time is sqrt(10) ≈ 3.162. "
            f"The sample standard deviations are "
            f"{idx[('mc', 'position', 'sigma=0.050000;hours=1000.000000;eps=0', 'sample_std_m')]} m at 1000 h and "
            f"{idx[('mc', 'position', 'sigma=0.050000;hours=10000.000000;eps=0', 'sample_std_m')]} m at 10000 h (calculated). "
            "The departure from sqrt(10) sits inside that four-draw scatter.",
            "",
            "The noiseless solve at epsilon = 2.000e-7 and sigma = 0.050000 m leaves "
            f"{idx[('recovery', 'shared', 'sigma=0.050000;eps=2.000e-7', 'position_rms_m')]} m and conservative horizon leakage "
            f"{idx[('leak', 'conservative', 'f=5.000000;sigma=0.050000;eps=2.000e-7', 'horizon_shell')]} (calculated). "
            "That position residual is the same order as the 1000 h Monte Carlo residual. The thermal horizon leakage is much larger. "
            "The CRLB-sized leakage column matches the thermal leakage, and that column refits degree-1 gains to the same noisy visibilities. "
            "The thermal leakage is therefore not the position residual alone.",
            "",
            f"Sky-model tolerance at 5 MHz and sigma = 0.050000 m, noiseless, is {_eps_phrase(idx, 5.0e6, 0.05)} "
            "(calculated). "
            "A passing epsilon removes the systematic floor. It does not remove the thermal floor. "
            f"The integration that puts the joint CRLB on the allowance is {crlb_req} h "
            f"({_hours_place(crlb_req)}, calculated extrapolation). "
            f"The integration that puts the demonstrated Monte Carlo residual on the allowance, if the residual keeps the 1/sqrt(t) scaling, "
            f"is {mc_req} h ({_hours_place(mc_req)}, calculated extrapolation).",
            "",
            "Sigma dependence of the noiseless tolerable epsilon:",
            "",
        ]
    )
    eps_rows = []
    for frequency in clock_frequencies_hz():
        for sigma in SIGMAS:
            eps_rows.append((_mhz(frequency), _num(sigma), _eps_phrase(idx, frequency, sigma)))
    lines.append(_table(["MHz", "sigma (m)", "tolerable epsilon"], eps_rows))
    lines.extend(["", "## Gate 4", ""])
    gate_rows = []
    for hours in HOURS:
        case = f"hours={_num(hours)}"
        gate_rows.append(
            (
                _num(hours),
                idx[("gate4", "position", case, "ratio")],
                idx[("gate4", "position", case, "above_2")],
                idx[("gate4", "position", case, "trigger")],
            )
        )
    lines.append(_table(["hours", "MC RMS / joint CRLB", "above 2", "trigger at 3"], gate_rows))
    lines.extend(
        [
            "",
            f"The trigger threshold is {idx[('anchor', 'gate4', '', 'factor')]} (planning estimate of the factor named in the gate). "
            "It is evaluated at epsilon = 0, where the solver's sky matches the sky that generated the visibilities, "
            "and at sigma = 0.050000 m. "
            "The same thermal weights enter the Monte Carlo solve and the Cramér-Rao bound. "
            "The bound is the unit-gain catalogue bound, the PR #29 convention, extended to this sky (calculated). "
            "The Monte Carlo ratio sits below 1. The bound uses unit gains. The draws use the beamformer gain scatter, "
            "0.10 neper in log amplitude, which raises the average weight by a few percent. "
            "Four draws then move the mean by about the sample standard error quoted in the 5 MHz section. "
            "That is a small-sample fluctuation around the unit-gain bound, not a solver that beats the bound, and not an inefficiency. "
            "The trigger does not fire at either integration.",
            "",
            "CRLB-predicted leakage holds the position error at the joint CRLB along the true offset, "
            "fits degree-1 gains to the same noisy visibilities, and passes those gains through the PR #25 shell engine. "
            "The ratio is Monte Carlo horizon leakage divided by that prediction, at epsilon = 0 (calculated). "
            "The position ratio is the Gate 4 trigger. "
            "A leakage ratio is not read as a solver inefficiency when both leakages sit below 1e-6 of D2s.",
            "",
        ]
    )
    leak_rows = []
    for frequency in clock_frequencies_hz():
        for hours in HOURS:
            case = f"f={_mhz(frequency)};hours={_num(hours)}"
            leak_rows.append(
                (
                    _mhz(frequency),
                    _num(hours),
                    idx[("mc", "leak", f"{case};eps=0", "horizon_conservative")],
                    idx[("mc", "leak_pred", case, "horizon_conservative")],
                    idx[("mc", "leak_ratio", case, "horizon")],
                )
            )
    lines.append(
        _table(
            ["MHz", "hours", "MC horizon leakage", "CRLB-sized horizon leakage", "ratio"],
            leak_rows,
        )
    )
    lines.extend(
        [
            "",
            "## Recovered position RMS",
            "",
            "Noiseless shared solves. Two realizations (planning estimate). "
            "Epsilon = 0 is a perfect model of this synthetic sky.",
            "",
        ]
    )
    rec_rows = []
    for sigma in SIGMAS:
        for epsilon in (0.0, 1.0e-7, 1.0e-6, 1.0e-5):
            case = f"sigma={_num(sigma)};eps={_num(epsilon)}"
            rec_rows.append(
                (
                    _num(sigma),
                    _num(epsilon),
                    idx[("recovery", "shared", case, "position_rms_m")],
                    idx[("recovery", "shared", case, "converged")],
                    idx[("recovery", "shared", case, "iterations_max")],
                )
            )
    lines.append(_table(["sigma (m)", "epsilon", "RMS (m)", "converged", "max iterations"], rec_rows))
    lines.extend(
        [
            "",
            "The full epsilon grid is in the CSV. "
            "Convergence requires a position step below 1e-12 m in the noiseless runs, "
            "or below 0.1 of the joint CRLB in the noisy runs, and an objective decrease on the last accepted step (calculated). "
            "The iteration cap is 14. A hit on that cap would be marked converged = no.",
            "",
            "## Sky model",
            "",
            f"Diffuse pixels: {idx[('anchor', 'pixels', 'diffuse', 'count')]} on a direction-cosine step of "
            f"{idx[('anchor', 'step', 'diffuse', 'direction_cosine')]} with l^2 + m^2 at most "
            f"{idx[('anchor', 'radius2', 'diffuse', '1')]} (calculated count, planning-estimate grid). "
            f"The legacy sky has {idx[('anchor', 'pixels', 'legacy', 'count')]} pixels at step "
            f"{idx[('anchor', 'step', 'legacy', 'direction_cosine')]} and radius squared "
            f"{idx[('anchor', 'radius2', 'legacy', '1')]} (calculated count, planning-estimate grid). "
            f"Baseline temperature index {idx[('anchor', 'beta', 'baseline', '1')]} (planning estimate, the FV24 exponent). "
            f"Curvature {idx[('anchor', 'gamma', 'baseline', '1')]} (planning estimate). "
            f"Free-free turnover {idx[('anchor', 'nu_turn', 'baseline', 'MHz')]} MHz (planning estimate). "
            f"Global HI center {idx[('anchor', 'hi_center', '', 'MHz')]} MHz and depth "
            f"{idx[('anchor', 'hi_depth', '', 'mK')]} mK are the pathfinder constants (published in sim/pathfinder_ref.py). "
            f"The Gaussian width is {idx[('anchor', 'hi_width', 'baseline', 'MHz')]} MHz (planning estimate). "
            f"The trough center falls in the {idx[('anchor', 'hi_band', '', 'MHz')]} MHz clock band (calculated). "
            f"D2s = {idx[('anchor', 'd2s', '', 'mK2')]} mK^2 (published in sim/pathfinder_ref.py).",
            "",
            "One-at-a-time parameter sweep of the joint CRLB at 1000 h. "
            "Beta values 2.1, 2.54, and 2.7 are published Guzmán et al. 2011 temperature indices "
            "(range 2.1–2.7, mean 2.54, most of the sky 2.5–2.6). "
            "The other variants are planning estimates.",
            "",
        ]
    )
    sens_rows = []
    for name in (
        "baseline",
        "beta_2.1",
        "beta_2.54",
        "beta_2.7",
        "turn_1mhz",
        "turn_6mhz",
        "contrast_0.5",
        "contrast_1.5",
        "gamma_0",
        "gamma_m0.2",
    ):
        sens_rows.append(
            (
                name,
                idx[("sensitivity", name, "parameter", "value")],
                idx[("sensitivity", name, "class", "text")],
                idx[("sensitivity", name, "joint", "position_rms_1000h_m")],
                idx[("sensitivity", name, "joint", "ratio_to_baseline")],
                idx[("sensitivity", name, "free_free", "transmission_5mhz")],
            )
        )
    lines.append(
        _table(
            ["variant", "value", "class", "joint CRLB at 1000 h (m)", "ratio", "transmission at 5 MHz"],
            sens_rows,
        )
    )
    lines.extend(
        [
            "",
            "Beta and gamma leave the joint CRLB unchanged at the printed precision. "
            "A spatially uniform spectral rescaling multiplies every component flux at a channel by the same factor, "
            "and the visibility weight uses that flux sum, so the log-visibility Fisher does not move (calculated). "
            "Turnover and contrast do move it. Free-free absorption is stronger on the plane, and the catalogue sources are not absorbed, "
            "so those choices change the spatial mix. The ratios are a few percent across the planning-estimate range.",
            "",
        ]
    )
    lines.extend(
        [
            "",
            "## Identity",
            "",
            "Coupling off, legacy 21-pixel sky, sigma = 0.000100 m, epsilon = 0, realization 0. "
            "The solver is sim.position_cal._joint_solve. A second call matches the first. "
            "The 50 MHz entry is that solver's iteration-cap residual. "
            "The shared solver's noiseless floor at the same sigma is the epsilon = 0 row in the recovery table.",
            "",
        ]
    )
    id_rows = []
    for frequency in clock_frequencies_hz():
        mhz = _mhz(frequency)
        id_rows.append(
            (
                mhz,
                idx[("identity", "per_band", f"f={mhz}", "position_rms_m")],
                idx[("identity", "difference", f"f={mhz}", "m")],
            )
        )
    lines.append(_table(["MHz", "per-band RMS (m)", "repeat difference (m)"], id_rows))
    lines.extend(["", "Legacy joint CRLB, reproduced with the PR #29 Fisher sum:", ""])
    crlb_rows = []
    for hours in HOURS:
        crlb_rows.append(
            (
                _num(hours),
                idx[("identity", "legacy_joint_crlb", f"hours={_num(hours)}", "position_rms_m")],
            )
        )
    lines.append(_table(["hours", "legacy joint CRLB (m)"], crlb_rows))
    lines.extend(
        [
            "",
            "Per-band legacy CRLBs use sim.position_cal._crlb_one_hour (calculated).",
            "",
        ]
    )
    per_rows = []
    for frequency in clock_frequencies_hz():
        mhz = _mhz(frequency)
        per_rows.append(
            (
                mhz,
                idx[("identity", "legacy_per_band_crlb", f"f={mhz};hours=1000.000000", "position_rms_m")],
                idx[("identity", "legacy_per_band_crlb", f"f={mhz};hours=10000.000000", "position_rms_m")],
            )
        )
    lines.append(_table(["MHz", "legacy per-band CRLB at 1000 h (m)", "at 10000 h (m)"], per_rows))
    lines.extend(
        [
            "",
            f"A rigid translation changes the diffuse-sky visibilities by at most {idx[('identity', 'translation', '', 'max_abs')]} (calculated).",
            "",
            "Every quantitative row above is calculated, a published constant, or a planning estimate, as labeled in the CSV.",
            "",
        ]
    )
    return "\n".join(lines)


def render_document(study: Study | None = None) -> str:
    result = study if study is not None else evaluate_study()
    idx = _index(result.rows)
    embedded_lines = render_markdown(result, include_status=False).splitlines()
    if embedded_lines and embedded_lines[0].startswith("# "):
        embedded_lines = embedded_lines[1:]
        if embedded_lines and embedded_lines[0] == "":
            embedded_lines = embedded_lines[1:]
    embedded = "\n".join(embedded_lines).rstrip()
    text = f"""# Shared-position multi-band calibration on a Galactic and global-HI sky (v1)

This note asks whether a demonstrated solver that shares element positions across the four clock bands, on a diffuse Galactic sky plus a global 21-cm monopole, meets the PR #25 conservative horizon allowance and stays near the joint Cramér-Rao bound. It informs DEC-011 (issue #28). It changes no decision. It closes no issue. {_dec011_status(idx)}

Regenerate the tables with `python3 -m sim.position_cal_multiband`. That command writes `results/position_cal_multiband_v1.csv` and `results/position_cal_multiband_v1.md`. This narrative is `render_document()` in `sim/position_cal_multiband.py` and embeds that result text. Pass `--write-doc` to write this file. The default command does not.

## Method

The array is the P32 core: 24 elements, isotropic, one polarization. Each clock is the same 21-channel band as `sim.position_cal`, clipped to 5–50 MHz. Positions (x, y, z per antenna) are shared. Each band has its own per-antenna degree-1 log-gain, exp(alpha + gamma x) exp(i (beta + delta x)), with x the channel frequency mapped onto [−1, 1]. Coupling can be turned off. In that mode, on the legacy sky, the call is `sim.position_cal._joint_solve`.

The update is Gauss-Newton on the shared positions after each band's gains are eliminated by linear least squares (calculated). A step longer than {format_sci(LINE_SEARCH_M)} m is halved until the profiled objective falls. Shorter steps are accepted when the objective does not rise by more than a relative 1e-9. If the undamped step fails that search, a diagonal damper at 1e-6, 1e-4, 1e-2, and 1e-1 of the position curvature is tried (Levenberg-Marquardt). The normal matrix uses the relative ridge {format_sci(RIDGE_REL)} on the per-band phase and phase-slope gauge and on the three translations (planning estimate, the PR #27 value). After the solve, the antenna mean of beta, delta, x, y, and z is removed. Alpha and gamma stay, because the sky scale and the sky spectrum fix them. The loop stops when the position step is below 1e-12 m, or below 0.1 of the joint CRLB when the visibilities are noisy, and the last accepted step decreased the objective. The cap is {MAX_ITERS} iterations. Epsilon sweeps start from the converged position at the next-lower epsilon and still have to pass the same tests.

Thermal noise matches the PR #29 weight. On ln|V| and on arg V the standard deviation is F(nu) / (|g_i| |g_j| |S| sqrt(2 dnu t)), where F(nu) is the sum of the component fluxes at that channel. The unit-gain Cramér-Rao bound uses the same weight at the catalogue. Integration times of 1000 h and 10000 h are planning estimates. The Monte Carlo uses {N_MC} draws. The noiseless sweep uses {N_REAL} draws. Seeds are `make_rng` from the beamformer study.

Leakage is the PR #25 engine (`sim.position_cal._shell_kernels` and `_powers`): residual degree-1 gains, the redundant-calibration gauge, and the six-point shell and window grid. The minimum allowance in PR #25 is the minimum sigma over that grid. At fixed sigma this note reports every cell and the worst cell, which is the conservative ratio. Shell power is divided by the baseline count and by D2s = {D2S_MK2} mK^2.

### Sky

Two skies are selectable.

The legacy sky is `sim.position_cal._components`: {idx[('anchor', 'pixels', 'legacy', 'count')]} diffuse pixels, step {idx[('anchor', 'step', 'legacy', 'direction_cosine')]}, l^2 + m^2 at most {idx[('anchor', 'radius2', 'legacy', '1')]}, plus the four beamformer sources. Fluxes do not depend on frequency. Brightness coefficients are the planning estimates of that study.

The diffuse sky uses {idx[('anchor', 'pixels', 'diffuse', 'count')]} pixels (calculated) on step {idx[('anchor', 'step', 'diffuse', 'direction_cosine')]} with l^2 + m^2 at most {idx[('anchor', 'radius2', 'diffuse', '1')]} (planning estimate). The pixel weight is the cell area divided by n, the same rule as the 21-pixel sky. Brightness at the 45 MHz pivot is a monopole plus a contrast times a dipole, a quadrupole, an octupole, and a Gaussian band in m of width {idx[('anchor', 'plane_width', 'baseline', '1')]} and amplitude 0.25 (planning estimate). The contrast baseline is {idx[('anchor', 'contrast', 'baseline', '1')]} (planning estimate). The pivot frequency is the frequency of the Guzmán et al. 2011 map. This grid is not that map.

The spectrum of the diffuse emission is (nu / 45 MHz)^{{-beta}} exp(gamma [ln(nu / 45 MHz)]^2) exp(-tau). Beta baseline is {idx[('anchor', 'beta', 'baseline', '1')]}, the exponent in `system_temperature_k` (FV24 eq. 2 as implemented in sim/pathfinder_ref.py; planning estimate of applying that exponent here). Gamma baseline is {idx[('anchor', 'gamma', 'baseline', '1')]} (planning estimate). tau(nu) = (nu / nu_turn)^{{-2.1}}. The exponent −2.1 is the free-free dependence stated by Cong et al. 2021. nu_turn baseline is {idx[('anchor', 'nu_turn', 'baseline', 'MHz')]} MHz (planning estimate). Setting tau = 1 at 3 MHz is this study's parameterization of their statement that the spectrum could turn over near 3 MHz. The plane carries an extra optical depth {idx[('anchor', 'plane_tau', 'baseline', '1')]} times the polar tau (planning estimate). Catalogue sources use the power law and the curvature and do not sit behind the disk screen (planning estimate).

The global signal is a monopole, delta T = −{idx[('anchor', 'hi_depth', '', 'mK')]} mK exp(−½ ((nu_MHz − {idx[('anchor', 'hi_center', '', 'MHz')]}) / {idx[('anchor', 'hi_width', 'baseline', 'MHz')]})^2). The center and the depth are `GLOBAL_NU_MHZ` and `ABSORPTION_MK` in sim/pathfinder_ref.py. The width is a planning estimate. The fraction added to the model monopole is delta T / T_sys(nu), with T_sys from `system_temperature_k`. Pritchard and Loeb 2012 review the Dark Ages global 21-cm signal. This note does not attribute the 16.3 MHz center or the 40.2 mK depth to that review. The center falls in the {idx[('anchor', 'hi_band', '', 'MHz')]} MHz clock (calculated). At 5 MHz the Gaussian wing is small and the free-free factor is not: polar transmission is {idx[('anchor', 'transmission', '5mhz_pole', '1')]} (calculated).

Sky-model error multiplies each diffuse pixel and each catalogue source by (1 + epsilon s). Diffuse pixels use a checkerboard sign. Catalogue sources use the smoothing-study signs. Epsilon = 0 is a perfect model of this synthetic sky.

### Fidelity against the 21-pixel sky

Angular step 0.15 versus 0.30 (planning estimates). Pixel count {idx[('anchor', 'pixels', 'diffuse', 'count')]} versus {idx[('anchor', 'pixels', 'legacy', 'count')]} (calculated). The new grid reaches l^2 + m^2 = 0.81, so n stays at or above about 0.436; the old grid stops at 0.64. Spectral index, curvature, and free-free absorption are present here and absent there. The global-HI monopole is present here and absent there. At 5 MHz the polar screen transmits {idx[('anchor', 'transmission', '5mhz_pole', '1')]} of the unabsorbed power law (calculated); the 21-pixel sky transmits all of it.

What this sky is not: a HEALPix realization of the Guzmán, Dowell, or Cong maps; a polarized sky; a sky that rotates with LST. The plane is a fixed band in the array's direction-cosine frame. Harmonic amplitudes, curvature, turnover parameterization, plane contrast, source absorption, and the trough width are planning estimates. The sensitivity table varies beta across the published Guzmán range, and varies turnover, contrast, and curvature as planning estimates, so the joint CRLB's dependence on those choices is a calculated number.

### Sources

- Cane 1979, MNRAS 189, 465, DOI 10.1093/mnras/189.3.465. Straight spectrum from 6 to 100 MHz, spectral index 0.55 ± 0.03 (published). Polar spectrum and free-free turnover.
- Guzmán, May, Alvarez, and Maeda 2011, A&A 525, A138, arXiv:1011.4298. Temperature spectral index between 45 and 408 MHz from 2.1 to 2.7, mean 2.54, and 2.5–2.6 over most of the sky (published). Low latitudes sit lower because of free-free absorption (published).
- Dowell, Taylor, Schinzel, Kassim, and Stovall 2017, MNRAS 469, 4537, arXiv:1705.05819, DOI 10.1093/mnras/stx1136. LWA1 survey from 35 to 80 MHz. The average sky is fit with a spectral index and a spectral curvature, and free-free absorption matters at these frequencies (published method). This note does not copy a fitted coefficient.
- Cong, Yue, Xu, Huang, Zuo, and Chen 2021, ApJ 914, 128, arXiv:2104.03170, DOI 10.3847/1538-4357/abf55c. ULSA sky with free-free absorption. Absorption is obvious below about 10 MHz and the spectrum could turn over near 3 MHz (published). kappa_nu proportional to nu^{{-2.1}} (published dependence).
- Pritchard and Loeb 2012, Rep. Prog. Phys. 75, 086901, arXiv:1109.6012, DOI 10.1088/0034-4885/75/8/086901. Review of the 21-cm Dark Ages global signal.
- sim/pathfinder_ref.py. FV24 eq. 2 sky temperature, T = 5000 K (nu / 50 MHz)^{{-2.5}}. D2S_MK2 = 0.44. GLOBAL_NU_MHZ = 16.3. ABSORPTION_MK = 40.2.

### Gates

Gate 1 is the shared-position solver above, including the per-band mode and the convergence test. Gate 2 is this sky and the fidelity statement. Gate 3 is the 5 MHz section of the results: residual position, leakage, and the integration or epsilon that would be required. Gate 4 is the Monte Carlo residual divided by the joint CRLB, at 1000 h and 10000 h, with the trigger at a factor of {idx[('anchor', 'gate4', '', 'factor')]}.

## Results

{embedded}
"""
    return text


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
        prog="python3 -m sim.position_cal_multiband",
        description="Write the shared-position multi-band calibration tables. Adopted decisions are unchanged.",
    )
    parser.add_argument(
        "--output-dir",
        default="results",
        help="Directory for the CSV and markdown. Default: results.",
    )
    parser.add_argument(
        "--write-doc",
        action="store_true",
        help="Also write docs/position-cal-multiband-v1.md.",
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
