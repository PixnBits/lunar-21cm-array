"""Gain-solution noise budget for per-band degree-1 log-gains.

The thermal covariance of the degree-1 gain coefficients is the inverse of the
visibility Fisher information. Conservative horizon leakage is the PR #25 shell
power of those coefficients, normalised by the baseline count and by
D2s = 0.44 mK^2. Monte Carlo draws reuse the PR #34 noise, gain solve, and
leakage engines. Nothing here edits a decision or opens an issue.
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

from sim.beamformer_cal import (
    RESULT_CALCULATED,
    RESULT_PLANNING,
    RESULT_PUBLISHED,
    _draw_gains,
    _perturb,
    antenna_bases,
    clock_frequencies_hz,
    jacobi_eigenvalues,
    make_rng,
)
from sim.foreground_wedge import (
    _mhz,
    _num,
    prepare_output_dir,
)
from sim.pathfinder_ref import (
    CONFIGURATIONS,
    D2S_MK2,
    SPACING_M,
    format_sci,
    grid_coordinates,
    redundancy_margin,
    unique_baseline_count,
)
from sim.placement_tolerance import _freq_tag, _sigma_tag
from sim.position_cal import (
    _accumulate,
    _as_xyz,
    _cholesky_factor,
    _cholesky_solve,
    _crlb_hours,
    _factor_pinned,
    _gain_solve,
    _gauge_rms,
    _max_entry,
    _pack_power,
    _pin,
    _powers,
    _residual_from_gains,
    _shell_kernels,
    _solve_factor,
    _symmetrize,
)
from sim.position_cal_multiband import (
    MC_SIGMA,
    Comp,
    _cells,
    _context,
    _flux_table,
    _noise_weights,
    _observe_flux,
    _sky_rows_flux,
    spectral_crlb_1h,
)

CSV_NAME = "gain_noise_budget_v1.csv"
MD_NAME = "gain_noise_budget_v1.md"
DOC_NAME = "gain-noise-budget-v1.md"
ROOT = Path(__file__).resolve().parents[1]
MB_CSV = ROOT / "results" / "position_cal_multiband_v1.csv"

HOURS = (1000.0, 10000.0)
REF_HOURS = 1000.0
LEAK_TARGET = 1.0
# Draw counts are a planning estimate. The identity replay uses the four
# PR #34 thermal seeds and is not a free parameter.
N_MC = {"P16": 12, "P32": 24, "P64": 12}
N_MC_LONG = 16
N_PRIOR_MC = 12
N_FLUX_MC = 8
N_IDENTITY = 4
# Dimensionless prior strength. Zero is the unregularised baseline.
# lambda = kappa * (median eigenvalue of that band's marginal slope Fisher).
KAPPA = (0.0, 1.0e-4, 1.0e-3, 1.0e-2, 0.1, 1.0, 10.0, 100.0, 1.0e3, 1.0e4)
SHARE_KAPPA = (0.01, 1.0, 100.0)
POINT_SCALES = (10.0, 100.0)
UNIFORM_SCALE = 10.0
STABILITY_H = (1.0, 10.0, 100.0, 1000.0, 10000.0)
# Checkerboard degree-1 amplitude used only for the prior bias floor.
# Planning estimate. The flat-gain draw in sim.beamformer_cal remains the baseline truth.
CHECKER_NEPER = 1.0e-4
CHECKER_RAD = 1.0e-4
N_PACK = 12


@dataclass
class Check:
    name: str
    passed: bool
    detail: str


@dataclass
class Study:
    rows: tuple[tuple[str, ...], ...]
    checks: tuple[Check, ...]
    sane: bool


@dataclass
class Band:
    frequency: float
    n_ant: int
    n_eq: int
    xs: tuple[float, ...]
    ks: tuple[float, ...]
    dnu: float
    half_hz: float
    mean_x2: float
    sums: tuple[float, ...]
    mags: list
    obs_ln: list
    obs_ph: list
    deriv: list
    kernels: list
    spec: dict
    shell_ctx: dict
    coords: list
    eq_i: tuple[int, ...]
    eq_j: tuple[int, ...]
    amp_basis: list
    phase_basis: list
    mu: tuple[float, ...]
    vectors: tuple[tuple[float, ...], ...]
    packs: tuple[tuple[float, ...], ...]
    median_mu: float
    rms: dict[str, float]
    point_fraction: float


def _median(values: Sequence[float]) -> float:
    ordered = sorted(values)
    count = len(ordered)
    if count == 0:
        raise RuntimeError("median of an empty sample")
    mid = count // 2
    if count % 2 == 1:
        return ordered[mid]
    return 0.5 * (ordered[mid - 1] + ordered[mid])


def _mean(values: Sequence[float]) -> float:
    if not values:
        raise RuntimeError("mean of an empty sample")
    return sum(values) / len(values)


def _sample_std(values: Sequence[float]) -> float:
    if len(values) < 2:
        return 0.0
    center = _mean(values)
    return math.sqrt(sum((value - center) ** 2 for value in values) / (len(values) - 1))


def _pairs(n_ant: int) -> tuple[tuple[int, ...], tuple[int, ...]]:
    left: list[int] = []
    right: list[int] = []
    for i in range(n_ant):
        for j in range(i + 1, n_ant):
            left.append(i)
            right.append(j)
    return tuple(left), tuple(right)


def _jacobi(matrix: Sequence[Sequence[float]], max_sweeps: int = 60) -> tuple[list[float], list[list[float]]]:
    """Eigenpairs of a real symmetric matrix.

    The rotations and the sweep tolerance are sim.beamformer_cal.jacobi_eigenvalues.
    That routine returns eigenvalues only, so the vectors are accumulated here.
    """

    n = len(matrix)
    if n == 0 or any(len(row) != n for row in matrix):
        raise ValueError("Jacobi input must be a square matrix")
    factors = [list(row) for row in matrix]
    vectors = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    for _sweep in range(max_sweeps):
        off = 0.0
        for i in range(n):
            for j in range(i + 1, n):
                off = max(off, abs(factors[i][j]))
        if off <= 1.0e-15:
            break
        for p in range(n):
            row_p = factors[p]
            for q in range(p + 1, n):
                apq = row_p[q]
                if abs(apq) <= 1.0e-15:
                    continue
                app = row_p[p]
                aqq = factors[q][q]
                tau = (aqq - app) / (2.0 * apq)
                if tau >= 0.0:
                    tangent = 1.0 / (tau + math.hypot(1.0, tau))
                else:
                    tangent = -1.0 / (-tau + math.hypot(1.0, tau))
                cosine = 1.0 / math.hypot(1.0, tangent)
                sine = tangent * cosine
                row_p[p] = app - tangent * apq
                factors[q][q] = aqq + tangent * apq
                row_p[q] = 0.0
                factors[q][p] = 0.0
                for k in range(n):
                    if k == p or k == q:
                        continue
                    aik = factors[k][p]
                    akq = factors[k][q]
                    rotated_p = cosine * aik - sine * akq
                    rotated_q = sine * aik + cosine * akq
                    factors[k][p] = rotated_p
                    factors[p][k] = rotated_p
                    factors[k][q] = rotated_q
                    factors[q][k] = rotated_q
                for k in range(n):
                    vip = vectors[k][p]
                    viq = vectors[k][q]
                    vectors[k][p] = cosine * vip - sine * viq
                    vectors[k][q] = sine * vip + cosine * viq
    return [factors[i][i] for i in range(n)], vectors


def _zero_pack() -> list[float]:
    return [0.0] * N_PACK


def _horizon_of(pack: Sequence[float], n_eq: int) -> float:
    _cells_out, horizon, _buffer = _cells(pack, n_eq)
    return horizon


def _coeff_from_slope(slope: Sequence[float], n_ant: int) -> list[float]:
    coeff = [0.0] * (n_ant * 4)
    for ant in range(n_ant):
        base = ant * 4
        coeff[base + 2] = slope[2 * ant]
        coeff[base + 3] = slope[2 * ant + 1]
    return coeff


def _pack_of(band: Band, slope: Sequence[float]) -> tuple[float, ...]:
    zeros = [0.0] * band.n_ant
    residuals = _residual_from_gains(
        _coeff_from_slope(slope, band.n_ant),
        zeros,
        zeros,
        band.xs,
        band.amp_basis,
        band.phase_basis,
    )
    return _pack_power(_powers(residuals, band.kernels))


def _scaled_comps(comps: Sequence[Comp], point_factor: float, diffuse_factor: float) -> tuple[Comp, ...]:
    scaled = []
    for comp in comps:
        if comp.point:
            weight = comp.weight * point_factor
            quad = comp.quad
        else:
            weight = comp.weight * diffuse_factor
            quad = comp.quad * diffuse_factor
        scaled.append(Comp(comp.ell, comp.em, comp.en, weight, quad, comp.plane, comp.eps_scale, comp.point))
    return tuple(scaled)


def _thermal(deriv, sums, dnu: float, t_s: float):
    weights = []
    obs_ln = []
    obs_ph = []
    mags = []
    for eq in range(len(deriv)):
        w_row = []
        ln_row = []
        ph_row = []
        mag_row = []
        for channel, flux_sum in enumerate(sums):
            ln, ph, _dln, _dph = deriv[eq][channel]
            mag = math.exp(ln)
            sigma = flux_sum / (mag * math.sqrt(2.0 * dnu * t_s))
            if sigma <= 0.0:
                raise RuntimeError("thermal weight is not defined")
            w_row.append(1.0 / (sigma * sigma))
            ln_row.append(ln)
            ph_row.append(ph)
            mag_row.append(mag)
        weights.append(w_row)
        obs_ln.append(ln_row)
        obs_ph.append(ph_row)
        mags.append(mag_row)
    return weights, obs_ln, obs_ph, mags


def _slope_index(n_ant: int) -> list[int]:
    index = []
    for ant in range(n_ant):
        index.append(ant * 4 + 2)
        index.append(ant * 4 + 3)
    return index


def _modes_from_normal(normal, n_ant: int) -> tuple[list[float], list[list[float]], dict[str, float], list[list[float]]]:
    """Marginal slope eigenpairs at the reference integration, plus coefficient RMS.

    Beta and delta RMS values have the antenna mean removed, matching
    sim.position_cal._solve_factor. Alpha and gamma keep the mean.
    """

    n_par = n_ant * 4
    scale = _max_entry(normal)
    pinned = [row[:] for row in normal]
    _pin(pinned, 4, (1, 3), n_ant, scale)
    _symmetrize(pinned)
    lower = _cholesky_factor(pinned)
    slope = _slope_index(n_ant)
    n_s = len(slope)
    cov = [[0.0] * n_s for _ in range(n_s)]
    for col, index in enumerate(slope):
        rhs = [0.0] * n_par
        rhs[index] = 1.0
        solved = _cholesky_solve(lower, rhs)
        for row, other in enumerate(slope):
            cov[row][col] = solved[other]
    _symmetrize(cov)
    cov_lower = _cholesky_factor(cov)
    precision = [[0.0] * n_s for _ in range(n_s)]
    for col in range(n_s):
        rhs = [0.0] * n_s
        rhs[col] = 1.0
        solved = _cholesky_solve(cov_lower, rhs)
        for row in range(n_s):
            precision[row][col] = solved[row]
    _symmetrize(precision)
    values, vectors = _jacobi(precision)
    if any(value <= 0.0 for value in values):
        raise RuntimeError("marginal slope Fisher is not positive definite")

    def slot_rms(slot: int, remove_mean: bool) -> float:
        block = []
        for ant in range(n_ant):
            rhs = [0.0] * n_par
            rhs[ant * 4 + slot] = 1.0
            solved = _cholesky_solve(lower, rhs)
            block.append([solved[other * 4 + slot] for other in range(n_ant)])
        acc = 0.0
        if remove_mean:
            grand = sum(sum(row) for row in block) / (n_ant * n_ant)
            for ant in range(n_ant):
                row_sum = sum(block[ant]) / n_ant
                var = block[ant][ant] - 2.0 * row_sum + grand
                if var < 0.0 and var > -1.0e-18:
                    var = 0.0
                if var < 0.0:
                    raise RuntimeError("gauge-fixed gain variance is negative")
                acc += var
        else:
            for ant in range(n_ant):
                acc += block[ant][ant]
        return math.sqrt(acc / n_ant)

    rms = {
        "alpha": slot_rms(0, False),
        "beta": slot_rms(1, True),
        "gamma": slot_rms(2, False),
        "delta": slot_rms(3, True),
    }
    return values, vectors, rms, precision


def _prepare_band(config_name: str, coords, eq_i, eq_j, amp_basis, phase_basis, ctx, comps, frequency: float) -> Band:
    spec = ctx["clocks"][frequency]
    params = ctx["params"]
    fluxes, sums = _flux_table(comps, spec["nus"], params)
    nominal = _as_xyz(coords)
    deriv = _sky_rows_flux(nominal, comps, fluxes, spec["ks"], eq_i, eq_j, False)
    t_s = REF_HOURS * 3600.0
    weights, obs_ln, obs_ph, mags = _thermal(deriv, sums, spec["dnu"], t_s)
    normal, _rhs = _accumulate(deriv, spec["xs"], eq_i, eq_j, obs_ln, obs_ph, False, weights)
    mu, vectors, rms, precision = _modes_from_normal(normal, len(coords))
    gains = [complex(1.0, 0.0)] * len(coords)
    _model_ln, _model_ph, skies, _mags_obs = _observe_flux(nominal, gains, comps, fluxes, spec["ks"], eq_i, eq_j)
    shell = {
        "eq_i": eq_i,
        "eq_j": eq_j,
        "window": ctx["shell_ctx"]["window"],
        "cosines": ctx["shell_ctx"]["cosines"],
        "sines": ctx["shell_ctx"]["sines"],
        "buffer": ctx["shell_ctx"]["buffer"],
    }
    kernels = _shell_kernels(skies, nominal, shell, spec)
    n_s = len(mu)
    packs = []
    for mode in range(n_s):
        scale = 1.0 / math.sqrt(mu[mode])
        slope = [vectors[row][mode] * scale for row in range(n_s)]
        band_partial = None
        packs.append(slope)
    # Packs need the Band fields the leakage call uses. Fill after the loop via a temporary.
    half_hz = 0.5 * (spec["hi"] - spec["lo"])
    xs = tuple(spec["xs"])
    mean_x2 = sum(value * value for value in xs) / len(xs)
    point_flux = 0.0
    # Point fraction at the centre channel, from the flux table versus the point weights.
    center = len(sums) // 2
    total = sums[center]
    # Recompute point contribution at the centre channel with the same flux table row.
    point_sum = 0.0
    for comp, flux in zip(comps, fluxes[center]):
        if comp.point:
            point_sum += flux
    if total <= 0.0:
        raise RuntimeError("flux sum is not positive")
    point_flux = point_sum / total
    band = Band(
        frequency=frequency,
        n_ant=len(coords),
        n_eq=len(eq_i),
        xs=xs,
        ks=tuple(spec["ks"]),
        dnu=spec["dnu"],
        half_hz=half_hz,
        mean_x2=mean_x2,
        sums=tuple(sums),
        mags=mags,
        obs_ln=obs_ln,
        obs_ph=obs_ph,
        deriv=deriv,
        kernels=kernels,
        spec=spec,
        shell_ctx=shell,
        coords=nominal,
        eq_i=eq_i,
        eq_j=eq_j,
        amp_basis=amp_basis,
        phase_basis=phase_basis,
        mu=tuple(mu),
        vectors=tuple(tuple(vectors[row][mode] for mode in range(n_s)) for row in range(n_s)),
        packs=tuple(),
        median_mu=_median(mu),
        rms=rms,
        point_fraction=point_flux,
    )
    built = []
    for mode in range(n_s):
        built.append(_pack_of(band, packs[mode]))
    return Band(
        frequency=band.frequency,
        n_ant=band.n_ant,
        n_eq=band.n_eq,
        xs=band.xs,
        ks=band.ks,
        dnu=band.dnu,
        half_hz=band.half_hz,
        mean_x2=band.mean_x2,
        sums=band.sums,
        mags=band.mags,
        obs_ln=band.obs_ln,
        obs_ph=band.obs_ph,
        deriv=band.deriv,
        kernels=band.kernels,
        spec=band.spec,
        shell_ctx=band.shell_ctx,
        coords=band.coords,
        eq_i=band.eq_i,
        eq_j=band.eq_j,
        amp_basis=band.amp_basis,
        phase_basis=band.phase_basis,
        mu=band.mu,
        vectors=band.vectors,
        packs=tuple(built),
        median_mu=band.median_mu,
        rms=band.rms,
        point_fraction=band.point_fraction,
    )


def _mode_variance(mu: float, alpha: float, lam: float) -> float:
    """Sampling variance of one marginal-slope mode of the penalised solve.

    The data precision at this integration is alpha * mu. A ridge lam is the
    prior precision. The solved coefficient, when the true slope is zero, has
    variance (alpha * mu) / (alpha * mu + lam)^2. With lam = 0 this is the
    usual 1 / (alpha * mu).
    """

    data = alpha * mu
    precision = data + lam
    if data <= 0.0 or precision <= 0.0:
        raise RuntimeError("mode precision is not positive")
    if lam == 0.0:
        return 1.0 / data
    return data / (precision * precision)


def _expected_pack(band: Band, alpha: float, lam: float) -> list[float]:
    total = _zero_pack()
    for mu, pack in zip(band.mu, band.packs):
        # pack is the shell of the unit eigenvector divided by sqrt(mu).
        weight = _mode_variance(mu, alpha, lam) * mu
        for index, value in enumerate(pack):
            total[index] += weight * value
    return total


def _horizon_at(band: Band, hours: float, lam: float) -> float:
    alpha = hours / REF_HOURS
    return _horizon_of(_expected_pack(band, alpha, lam), band.n_eq)


def _rms_at(band: Band, hours: float, lam: float) -> dict[str, float]:
    """Coefficient RMS of the penalised solve when the true slope is zero.

    Alpha and beta are not ridged. They scale as 1/sqrt(t) from the reference
    solve. Gamma and delta use the marginal-slope sampling variance. Delta
    has the antenna mean removed inside each eigenmode.
    """

    alpha = hours / REF_HOURS
    scale = math.sqrt(REF_HOURS / hours)
    gamma_acc = [0.0] * band.n_ant
    delta_acc = [0.0] * band.n_ant
    for mode, mu in enumerate(band.mu):
        var = _mode_variance(mu, alpha, lam)
        delta_mode = []
        for ant in range(band.n_ant):
            gamma_acc[ant] += band.vectors[2 * ant][mode] ** 2 * var
            delta_mode.append(band.vectors[2 * ant + 1][mode])
        mean_delta = sum(delta_mode) / band.n_ant
        for ant, value in enumerate(delta_mode):
            delta_acc[ant] += (value - mean_delta) ** 2 * var
    return {
        "alpha": band.rms["alpha"] * scale,
        "beta": band.rms["beta"] * scale,
        "gamma": math.sqrt(sum(gamma_acc) / band.n_ant),
        "delta": math.sqrt(sum(delta_acc) / band.n_ant),
    }


def _chromatic(band: Band, rms: dict[str, float]) -> float:
    return math.sqrt(band.mean_x2 * (rms["gamma"] ** 2 + rms["delta"] ** 2))


def _checkerboard(n_ant: int, nx: int) -> list[float]:
    slope = []
    for ant in range(n_ant):
        ix = ant % nx
        iy = ant // nx
        sign = 1.0 if ((ix + iy) % 2) == 0 else -1.0
        slope.append(sign * CHECKER_NEPER)
        slope.append(sign * CHECKER_RAD)
    mean_g = _mean(slope[0::2])
    mean_d = _mean(slope[1::2])
    for ant in range(n_ant):
        slope[2 * ant] -= mean_g
        slope[2 * ant + 1] -= mean_d
    return slope


def _bias_slope(band: Band, alpha: float, lam: float, theta: Sequence[float]) -> list[float]:
    """Noiseless error of the penalised solution: -lam / (alpha mu + lam) on each mode."""

    if lam == 0.0:
        return [0.0] * len(theta)
    n_s = len(band.mu)
    coord = []
    for mode in range(n_s):
        acc = 0.0
        for row in range(n_s):
            acc += band.vectors[row][mode] * theta[row]
        coord.append(acc)
    error = [0.0] * n_s
    for row in range(n_s):
        acc = 0.0
        for mode in range(n_s):
            shrink = lam / (alpha * band.mu[mode] + lam)
            acc += band.vectors[row][mode] * (-shrink) * coord[mode]
        error[row] = acc
    return error


def _prepare_config(config, ctx, comps) -> dict:
    if config.name == "P32":
        coords = ctx["system"].coords
        eq_i = tuple(ctx["eq_i"])
        eq_j = tuple(ctx["eq_j"])
    else:
        coords = grid_coordinates(config.nx, config.ny, SPACING_M)
        eq_i, eq_j = _pairs(len(coords))
    n_unique = unique_baseline_count(coords)
    margin = redundancy_margin(len(coords), n_unique)
    amp_basis, phase_basis = antenna_bases(coords)
    bands = {}
    for frequency in clock_frequencies_hz():
        bands[frequency] = _prepare_band(
            config.name, coords, eq_i, eq_j, amp_basis, phase_basis, ctx, comps, frequency
        )
    return {
        "name": config.name,
        "nx": config.nx,
        "ny": config.ny,
        "n_ant": len(coords),
        "n_eq": len(eq_i),
        "n_unique": n_unique,
        "margin": margin,
        "bands": bands,
        "theta": _checkerboard(len(coords), config.nx),
    }


def _unit_mc(band: Band, config: str, hours: float, n_draw: int) -> dict:
    leaks = []
    packs = _zero_pack()
    squares = {"alpha": 0.0, "beta": 0.0, "gamma": 0.0, "delta": 0.0}
    gain_band = {"xs": band.xs, "ks": band.ks}
    gains = [complex(1.0, 0.0)] * band.n_ant
    t_s = hours * 3600.0
    for real in range(n_draw):
        rng = make_rng("gain-noise-unit", config, _mhz(band.frequency), _num(hours), real)
        noisy_ln, noisy_ph, weights = _noise_weights(
            band.mags,
            gains,
            band.sums,
            band.eq_i,
            band.eq_j,
            band.dnu,
            t_s,
            band.obs_ln,
            band.obs_ph,
            rng,
        )
        solved = _gain_solve(
            band.coords,
            (),
            noisy_ln,
            noisy_ph,
            gain_band,
            band.eq_i,
            band.eq_j,
            band.n_ant,
            weights,
            band.deriv,
        )
        pack = _pack_power(
            _powers(
                _residual_from_gains(
                    solved,
                    [0.0] * band.n_ant,
                    [0.0] * band.n_ant,
                    band.xs,
                    band.amp_basis,
                    band.phase_basis,
                ),
                band.kernels,
            )
        )
        for index, value in enumerate(pack):
            packs[index] += value
        leaks.append(_horizon_of(pack, band.n_eq))
        for ant in range(band.n_ant):
            base = ant * 4
            squares["alpha"] += solved[base] ** 2
            squares["beta"] += solved[base + 1] ** 2
            squares["gamma"] += solved[base + 2] ** 2
            squares["delta"] += solved[base + 3] ** 2
    mean_pack = [value / n_draw for value in packs]
    count = n_draw * band.n_ant
    return {
        "horizon": _horizon_of(mean_pack, band.n_eq),
        "horizon_draw_mean": _mean(leaks),
        "sample_std": _sample_std(leaks),
        "rms": {name: math.sqrt(total / count) for name, total in squares.items()},
        "n": n_draw,
    }


def _replay(ctx, joint_1h: float) -> dict[tuple[float, float], dict]:
    n_ant = ctx["n_ant"]
    nominal = ctx["nominal"]
    eq_i = ctx["eq_i"]
    eq_j = ctx["eq_j"]
    comps = ctx["truth_comps"]
    params = ctx["params"]
    draws: dict[tuple[float, float], list] = {}
    packs: dict[tuple[float, float], list] = {}
    for frequency in clock_frequencies_hz():
        for hours in HOURS:
            draws[(frequency, hours)] = []
            packs[(frequency, hours)] = _zero_pack()
    for real in range(N_IDENTITY):
        rng_g = make_rng("gains", real)
        eta, phi, gains = _draw_gains(rng_g, n_ant)
        rng_p = make_rng("multiband-position", real, _sigma_tag(MC_SIGMA))
        truth = _as_xyz(_perturb(ctx["system"].coords, MC_SIGMA, rng_p))
        initial = _gauge_rms(nominal, truth)
        for frequency in clock_frequencies_hz():
            spec = ctx["clocks"][frequency]
            fluxes, sums = _flux_table(comps, spec["nus"], params)
            obs_ln, obs_ph, skies, mags = _observe_flux(truth, gains, comps, fluxes, spec["ks"], eq_i, eq_j)
            kernels = _shell_kernels(skies, truth, ctx["shell_ctx"], spec)
            for hours in HOURS:
                crlb = _crlb_hours(joint_1h, hours)
                scale = crlb / initial if initial > 0.0 else 0.0
                held = [
                    [
                        truth[ant][0] + scale * (nominal[ant][0] - truth[ant][0]),
                        truth[ant][1] + scale * (nominal[ant][1] - truth[ant][1]),
                        truth[ant][2] + scale * (nominal[ant][2] - truth[ant][2]),
                    ]
                    for ant in range(n_ant)
                ]
                rng_n = make_rng(
                    "multiband-thermal",
                    real,
                    _sigma_tag(MC_SIGMA),
                    _freq_tag(frequency),
                    f"{hours:.0f}",
                )
                noisy_ln, noisy_ph, weights = _noise_weights(
                    mags, gains, sums, eq_i, eq_j, spec["dnu"], hours * 3600.0, obs_ln, obs_ph, rng_n
                )
                deriv = _sky_rows_flux(held, comps, fluxes, spec["ks"], eq_i, eq_j, False)
                solved = _gain_solve(
                    held,
                    (),
                    noisy_ln,
                    noisy_ph,
                    {"xs": spec["xs"], "ks": spec["ks"]},
                    eq_i,
                    eq_j,
                    n_ant,
                    weights,
                    deriv,
                )
                pack = _pack_power(
                    _powers(
                        _residual_from_gains(solved, eta, phi, spec["xs"], ctx["amp_basis"], ctx["phase_basis"]),
                        kernels,
                    )
                )
                bucket = packs[(frequency, hours)]
                for index, value in enumerate(pack):
                    bucket[index] += value
                draws[(frequency, hours)].append(_horizon_of(pack, ctx["n_eq"]))
    out = {}
    for key, samples in draws.items():
        mean_pack = [value / N_IDENTITY for value in packs[key]]
        out[key] = {
            "horizon": _horizon_of(mean_pack, ctx["n_eq"]),
            "sample_std": _sample_std(samples),
            "draw_mean": _mean(samples),
        }
    return out


def _load_published() -> dict[tuple[str, str, str, str], str]:
    if not MB_CSV.is_file():
        raise RuntimeError("results/position_cal_multiband_v1.csv is missing")
    found = {}
    with MB_CSV.open(newline="") as handle:
        for row in csv.DictReader(handle):
            found[(row["record"], row["item"], row["case"], row["quantity"])] = row["value"]
    return found


def _published(table, frequency: float, hours: float, kind: str) -> str:
    mhz = _mhz(frequency)
    hour = _num(hours)
    if kind == "pred":
        key = ("mc", "leak_pred", f"f={mhz};hours={hour}", "horizon_conservative")
    else:
        key = ("mc", "leak", f"f={mhz};hours={hour};eps=0", "horizon_conservative")
    if key not in table:
        raise RuntimeError(f"published row is missing: {key}")
    return table[key]


def _add(rows, seen, record, item, case, quantity, value, unit, result_class) -> None:
    key = (record, item, case, quantity)
    if key in seen:
        raise RuntimeError(f"duplicate row {key}")
    seen.add(key)
    rows.append((record, item, case, quantity, value, unit, result_class))


def _case(config: str, frequency: float, hours: float | None = None, extra: str = "") -> str:
    text = f"config={config};f={_mhz(frequency)}"
    if hours is not None:
        text += f";hours={_num(hours)}"
    if extra:
        text += f";{extra}"
    return text


def _meets(value: float) -> str:
    if float(format_sci(value)) <= LEAK_TARGET:
        return "meets"
    return "does not meet"


def _share_from_precision(
    bands: Sequence[Band],
    precisions: Sequence[list[list[float]]],
    kappa: float,
    mu_ref: float,
    half_ref: float,
    hours: float,
) -> dict[float, float]:
    """Horizon ratio of the multi-band penalised solve when the true slope is zero.

    The penalty is a Gaussian on adjacent-band physical-slope differences.
    Sampling covariance is P^{-1} F P^{-1}. Its factor is P^{-1} F^{1/2}, with
    F^{1/2} the eigenfactor of the block-diagonal data Fisher. The band
    covariance is the Gram matrix of those factor slices.
    """

    alpha = hours / REF_HOURS
    n_s = len(bands[0].mu)
    n_band = len(bands)
    n_joint = n_s * n_band
    matrix = [[0.0] * n_joint for _ in range(n_joint)]
    for band_index, precision in enumerate(precisions):
        base = band_index * n_s
        for row in range(n_s):
            for col in range(n_s):
                matrix[base + row][base + col] = alpha * precision[row][col]
    if kappa > 0.0:
        for left, right in ((0, 1), (1, 2), (2, 3)):
            half_l = bands[left].half_hz
            half_r = bands[right].half_hz
            for ant in range(bands[0].n_ant):
                for slot in (0, 1):
                    row_l = left * n_s + 2 * ant + slot
                    row_r = right * n_s + 2 * ant + slot
                    coeff_l = kappa * mu_ref * (half_ref / half_l) ** 2
                    coeff_r = kappa * mu_ref * (half_ref / half_r) ** 2
                    cross = kappa * mu_ref * (half_ref ** 2) / (half_l * half_r)
                    matrix[row_l][row_l] += coeff_l
                    matrix[row_r][row_r] += coeff_r
                    matrix[row_l][row_r] -= cross
                    matrix[row_r][row_l] -= cross
    _symmetrize(matrix)
    lower = _cholesky_factor(matrix)
    covs = [[[0.0] * n_s for _ in range(n_s)] for _ in range(n_band)]
    for band_index, band in enumerate(bands):
        base = band_index * n_s
        for mode, mu in enumerate(band.mu):
            scale = math.sqrt(alpha * mu)
            rhs = [0.0] * n_joint
            for row in range(n_s):
                rhs[base + row] = band.vectors[row][mode] * scale
            solved = _cholesky_solve(lower, rhs)
            for target in range(n_band):
                tbase = target * n_s
                block = covs[target]
                for row in range(n_s):
                    value = solved[tbase + row]
                    block_row = block[row]
                    for col in range(row, n_s):
                        block_row[col] += value * solved[tbase + col]
    horizons = {}
    for band_index, band in enumerate(bands):
        cov = covs[band_index]
        for row in range(n_s):
            for col in range(row):
                cov[row][col] = cov[col][row]
        chol = _cholesky_factor(cov)
        total = _zero_pack()
        for col in range(n_s):
            slope = [0.0] * n_s
            for row in range(col, n_s):
                slope[row] = chol[row][col]
            pack = _pack_of(band, slope)
            for index, value in enumerate(pack):
                total[index] += value
        horizons[band.frequency] = _horizon_of(total, band.n_eq)
    return horizons


def _gamma_ratio(num: float, den: float) -> float:
    if den == 0.0:
        raise RuntimeError("ratio denominator is zero")
    return num / den


def evaluate_study() -> Study:
    ctx = _context()
    joint_1h, _per = spectral_crlb_1h(ctx["params"])
    published = _load_published()
    comps = ctx["truth_comps"]
    prepared = [_prepare_config(config, ctx, comps) for config in CONFIGURATIONS]
    by_name = {item["name"]: item for item in prepared}
    p32 = by_name["P32"]
    rows: list[tuple[str, ...]] = []
    seen: set[tuple[str, str, str, str]] = set()
    checks: list[Check] = []

    def add(record, item, case, quantity, value, unit, result_class) -> None:
        _add(rows, seen, record, item, case, quantity, value, unit, result_class)

    add("anchor", "d2s", "", "mK2", _num(D2S_MK2), "mK^2", f"{RESULT_CALCULATED}, {RESULT_PUBLISHED}")
    add("anchor", "spacing", "", "m", _num(SPACING_M), "m", RESULT_PLANNING)
    add("anchor", "sigma_position", "identity", "m", _num(MC_SIGMA), "m", RESULT_PLANNING)
    add("anchor", "checker", "neper", "1", format_sci(CHECKER_NEPER), "neper", RESULT_PLANNING)
    add("anchor", "checker", "rad", "1", format_sci(CHECKER_RAD), "rad", RESULT_PLANNING)
    add("anchor", "uniform_scale", "", "1", _num(UNIFORM_SCALE), "1", RESULT_PLANNING)
    add("anchor", "identity_draws", "", "count", str(N_IDENTITY), "1", RESULT_PLANNING)
    for config in prepared:
        add("anchor", "array", config["name"], "n_ant", str(config["n_ant"]), "1", RESULT_PLANNING if config["name"] != "P32" else RESULT_CALCULATED)
        add("anchor", "array", config["name"], "n_baselines", str(config["n_eq"]), "1", RESULT_CALCULATED)
        add("anchor", "array", config["name"], "n_unique", str(config["n_unique"]), "1", RESULT_CALCULATED)
        add("anchor", "array", config["name"], "redundancy_margin", str(config["margin"]), "1", RESULT_CALCULATED)
        add("anchor", "mc_draws", f"config={config['name']};hours={_num(REF_HOURS)}", "count", str(N_MC[config["name"]]), "1", RESULT_PLANNING)
    add("anchor", "mc_draws", f"config=P32;hours={_num(10000.0)}", "count", str(N_MC_LONG), "1", RESULT_PLANNING)
    for kappa in KAPPA:
        add("anchor", "kappa", _num(kappa) if kappa == 0.0 else format_sci(kappa), "1", "0" if kappa == 0.0 else format_sci(kappa), "1", RESULT_PLANNING)
    for kappa in SHARE_KAPPA:
        add("anchor", "share_kappa", format_sci(kappa), "1", format_sci(kappa), "1", RESULT_PLANNING)
    for scale in POINT_SCALES:
        add("anchor", "point_scale", _num(scale), "1", _num(scale), "1", RESULT_PLANNING)
    for hours in STABILITY_H:
        add("anchor", "stability", f"hours={_num(hours)}", "h", _num(hours), "h", RESULT_PLANNING)

    # Baseline Fisher leakage, RMS, and Monte Carlo.
    mc_store: dict[tuple[str, float, float], dict] = {}
    fisher_store: dict[tuple[str, float, float], float] = {}
    for config in prepared:
        for frequency, band in config["bands"].items():
            add(
                "anchor",
                "point_fraction",
                _case(config["name"], frequency),
                "1",
                format_sci(band.point_fraction),
                "1",
                RESULT_CALCULATED,
            )
            hours_list = HOURS if config["name"] == "P32" else (REF_HOURS,)
            for hours in hours_list:
                n_draw = N_MC[config["name"]] if hours == REF_HOURS else N_MC_LONG
                mc = _unit_mc(band, config["name"], hours, n_draw)
                mc_store[(config["name"], frequency, hours)] = mc
                horizon = _horizon_at(band, hours, 0.0)
                fisher_store[(config["name"], frequency, hours)] = horizon
                rms = _rms_at(band, hours, 0.0)
                case = _case(config["name"], frequency, hours)
                add("noise", "fisher", case, "horizon", format_sci(horizon), "1", RESULT_CALCULATED)
                add("noise", "mc", case, "horizon", format_sci(mc["horizon"]), "1", RESULT_CALCULATED)
                add("noise", "mc", case, "horizon_draw_mean", format_sci(mc["horizon_draw_mean"]), "1", RESULT_CALCULATED)
                add("noise", "mc", case, "sample_std", format_sci(mc["sample_std"]), "1", RESULT_CALCULATED)
                add("noise", "ratio", case, "fisher_over_mc", format_sci(_gamma_ratio(horizon, mc["horizon"])), "1", RESULT_CALCULATED)
                for slot in ("alpha", "beta", "gamma", "delta"):
                    add("noise", "fisher", case, f"rms_{slot}", format_sci(rms[slot]), "1", RESULT_CALCULATED)
                    add("noise", "mc", case, f"rms_{slot}", format_sci(mc["rms"][slot]), "1", RESULT_CALCULATED)
                    add(
                        "noise",
                        "ratio",
                        case,
                        f"rms_{slot}",
                        format_sci(_gamma_ratio(mc["rms"][slot], rms[slot])),
                        "1",
                        RESULT_CALCULATED,
                    )
                chrom = _chromatic(band, rms)
                allow = 1.0 / math.sqrt(horizon) if horizon > 0.0 else float("inf")
                add("noise", "fisher", case, "rms_chromatic", format_sci(chrom), "1", RESULT_CALCULATED)
                add("allow", "fisher", case, "rms_chromatic_max", format_sci(chrom * allow), "1", RESULT_CALCULATED)
                add("allow", "fisher", case, "rms_gamma_max", format_sci(rms["gamma"] * allow), "1", RESULT_CALCULATED)
                add("allow", "fisher", case, "rms_delta_max", format_sci(rms["delta"] * allow), "1", RESULT_CALCULATED)
                add("allow", "fisher", case, "t_req_h", format_sci(hours * horizon / LEAK_TARGET), "h", RESULT_CALCULATED)
                add(
                    "allow",
                    "mc",
                    case,
                    "t_req_h",
                    format_sci(hours * mc["horizon"] / LEAK_TARGET),
                    "h",
                    RESULT_CALCULATED,
                )
                add("verdict", "fisher", case, "horizon_meets", _meets(horizon), "text", RESULT_CALCULATED)
                add("verdict", "mc", case, "horizon_meets", _meets(mc["horizon"]), "text", RESULT_CALCULATED)
            # Analytical 10000 h for the comparison arrays, from the 1/t scaling of the quadratic form.
            if config["name"] != "P32":
                horizon_long = _horizon_at(band, 10000.0, 0.0)
                fisher_store[(config["name"], frequency, 10000.0)] = horizon_long
                case_long = _case(config["name"], frequency, 10000.0)
                rms_long = _rms_at(band, 10000.0, 0.0)
                add("noise", "fisher", case_long, "horizon", format_sci(horizon_long), "1", RESULT_CALCULATED)
                for slot in ("alpha", "beta", "gamma", "delta"):
                    add("noise", "fisher", case_long, f"rms_{slot}", format_sci(rms_long[slot]), "1", RESULT_CALCULATED)
                add("allow", "fisher", case_long, "t_req_h", format_sci(REF_HOURS * _horizon_at(band, REF_HOURS, 0.0) / LEAK_TARGET), "h", RESULT_CALCULATED)
                add("verdict", "fisher", case_long, "horizon_meets", _meets(horizon_long), "text", RESULT_CALCULATED)

    # Time-scaling diagnostic on the P32 Monte Carlo.
    for frequency in clock_frequencies_hz():
        short = mc_store[("P32", frequency, 1000.0)]["horizon"]
        long = mc_store[("P32", frequency, 10000.0)]["horizon"]
        add(
            "diagnostic",
            "mc_time",
            _case("P32", frequency),
            "ratio_1000_over_10000",
            format_sci(short / long),
            "1",
            RESULT_CALCULATED,
        )

    # PR #34 identity replay.
    replay = _replay(ctx, joint_1h)
    clocks = {_mhz(frequency): frequency for frequency in clock_frequencies_hz()}
    highlighted = (
        (clocks["17.000000"], 1000.0),
        (clocks["17.000000"], 10000.0),
        (clocks["27.315495"], 1000.0),
    )
    for frequency in clock_frequencies_hz():
        for hours in HOURS:
            got = replay[(frequency, hours)]
            pred = _published(published, frequency, hours, "pred")
            full = _published(published, frequency, hours, "full")
            case = _case("P32", frequency, hours)
            add("identity", "replay", case, "horizon", format_sci(got["horizon"]), "1", RESULT_CALCULATED)
            add("identity", "replay", case, "sample_std", format_sci(got["sample_std"]), "1", RESULT_CALCULATED)
            add("identity", "published_pred", case, "horizon", pred, "1", RESULT_CALCULATED)
            add("identity", "published_mc", case, "horizon", full, "1", RESULT_CALCULATED)
            if got["sample_std"] > 0.0:
                zed = (float(full) - got["horizon"]) / got["sample_std"]
            else:
                zed = float("inf")
            add("identity", "replay", case, "z_vs_published_mc", format_sci(zed), "1", RESULT_CALCULATED)
            matched = format_sci(got["horizon"]) == pred
            add("identity", "replay", case, "matches_pred", "yes" if matched else "no", "text", RESULT_CALCULATED)

    # Per-band slope prior. kappa = 0 reproduces the baseline.
    precisions = {}
    for frequency, band in p32["bands"].items():
        # Rebuild precision from the stored eigenpairs. S = U diag(mu) U^T.
        n_s = len(band.mu)
        precision = [[0.0] * n_s for _ in range(n_s)]
        for mode, mu in enumerate(band.mu):
            for row in range(n_s):
                for col in range(row, n_s):
                    value = band.vectors[row][mode] * mu * band.vectors[col][mode]
                    precision[row][col] += value
                    if row != col:
                        precision[col][row] += value
        precisions[frequency] = precision
        theta = p32["theta"]
        floor_pack = _pack_of(band, theta)
        floor = _horizon_of(floor_pack, band.n_eq)
        add("prior", "floor", _case("P32", frequency), "horizon_at_checker", format_sci(floor), "1", RESULT_CALCULATED)
        if floor > 0.0:
            amp_at_one = CHECKER_NEPER / math.sqrt(floor / 1.0)  # both components scale together; reported on the neper amplitude
            # The pattern scales gamma and delta together, so leakage scales as amplitude^2
            # only when both amplitudes stay in proportion. CHECKER_NEPER == CHECKER_RAD.
            add("prior", "floor", _case("P32", frequency), "checker_neper_at_horizon_1", format_sci(amp_at_one), "neper", RESULT_CALCULATED)
        for kappa in KAPPA:
            lam = kappa * band.median_mu
            for hours in HOURS:
                alpha = hours / REF_HOURS
                noise_pack = _expected_pack(band, alpha, lam)
                variance_h = _horizon_of(noise_pack, band.n_eq)
                rms = _rms_at(band, hours, lam)
                if kappa == 0.0:
                    bias_pack = _zero_pack()
                else:
                    bias_pack = list(_pack_of(band, _bias_slope(band, alpha, lam, theta)))
                bias_h = _horizon_of(bias_pack, band.n_eq)
                total_h = _horizon_of([left + right for left, right in zip(noise_pack, bias_pack)], band.n_eq)
                tag = "k=0" if kappa == 0.0 else f"k={format_sci(kappa)}"
                case = _case("P32", frequency, hours, tag)
                add("prior", "variance", case, "horizon", format_sci(variance_h), "1", RESULT_CALCULATED)
                add("prior", "bias", case, "horizon", format_sci(bias_h), "1", RESULT_CALCULATED)
                add("prior", "total", case, "horizon", format_sci(total_h), "1", RESULT_CALCULATED)
                add("prior", "variance", case, "rms_gamma", format_sci(rms["gamma"]), "1", RESULT_CALCULATED)
                add("prior", "variance", case, "rms_delta", format_sci(rms["delta"]), "1", RESULT_CALCULATED)
                base = fisher_store[("P32", frequency, hours)]
                add(
                    "prior",
                    "variance",
                    case,
                    "variance_ratio_gamma",
                    format_sci((rms["gamma"] / _rms_at(band, hours, 0.0)["gamma"]) ** 2),
                    "1",
                    RESULT_CALCULATED,
                )
                add("prior", "variance", case, "horizon_meets", _meets(variance_h), "text", RESULT_CALCULATED)
                add("prior", "total", case, "horizon_meets", _meets(total_h), "text", RESULT_CALCULATED)
                if kappa == 0.0 and abs(variance_h - base) > 1.0e-9 * max(1.0, base):
                    raise RuntimeError("kappa = 0 does not reproduce the baseline leakage")

    # Prior Monte Carlo at one strength, flat truth, 17 MHz, 1000 h.
    prior_kappa = 100.0
    band17 = p32["bands"][17.0e6]
    lam17 = prior_kappa * band17.median_mu
    weights, obs_ln, obs_ph, _mags = _thermal(band17.deriv, band17.sums, band17.dnu, REF_HOURS * 3600.0)
    normal, _rhs = _accumulate(band17.deriv, band17.xs, band17.eq_i, band17.eq_j, obs_ln, obs_ph, False, weights)
    scale = _max_entry(normal)
    pinned = [row[:] for row in normal]
    for ant in range(band17.n_ant):
        pinned[ant * 4 + 2][ant * 4 + 2] += lam17
        pinned[ant * 4 + 3][ant * 4 + 3] += lam17
    _pin(pinned, 4, (1, 3), band17.n_ant, scale)
    _symmetrize(pinned)
    prior_lower = _cholesky_factor(pinned)
    prior_leaks = []
    prior_pack = _zero_pack()
    gains = [complex(1.0, 0.0)] * band17.n_ant
    for real in range(N_PRIOR_MC):
        rng = make_rng("gain-noise-prior", _mhz(17.0e6), format_sci(prior_kappa), real)
        noisy_ln, noisy_ph, w_draw = _noise_weights(
            band17.mags,
            gains,
            band17.sums,
            band17.eq_i,
            band17.eq_j,
            band17.dnu,
            REF_HOURS * 3600.0,
            band17.obs_ln,
            band17.obs_ph,
            rng,
        )
        _normal_unused, rhs = _accumulate(
            band17.deriv, band17.xs, band17.eq_i, band17.eq_j, noisy_ln, noisy_ph, False, w_draw
        )
        solved = _solve_factor(prior_lower, rhs, 4, (1, 3), band17.n_ant)
        full_pack = _pack_power(
            _powers(
                _residual_from_gains(
                    solved,
                    [0.0] * band17.n_ant,
                    [0.0] * band17.n_ant,
                    band17.xs,
                    band17.amp_basis,
                    band17.phase_basis,
                ),
                band17.kernels,
            )
        )
        for index, value in enumerate(full_pack):
            prior_pack[index] += value
        prior_leaks.append(_horizon_of(full_pack, band17.n_eq))
    prior_mc = _horizon_of([value / N_PRIOR_MC for value in prior_pack], band17.n_eq)
    prior_fisher = _horizon_at(band17, REF_HOURS, lam17)
    add("prior", "mc", _case("P32", 17.0e6, REF_HOURS, f"k={format_sci(prior_kappa)}"), "horizon", format_sci(prior_mc), "1", RESULT_CALCULATED)
    add(
        "prior",
        "mc",
        _case("P32", 17.0e6, REF_HOURS, f"k={format_sci(prior_kappa)}"),
        "fisher_over_mc",
        format_sci(prior_fisher / prior_mc),
        "1",
        RESULT_CALCULATED,
    )

    # Inter-band sharing on P32.
    ordered = [p32["bands"][frequency] for frequency in clock_frequencies_hz()]
    ordered_p = [precisions[frequency] for frequency in clock_frequencies_hz()]
    mu_ref = p32["bands"][17.0e6].median_mu
    half_ref = p32["bands"][17.0e6].half_hz
    for kappa in SHARE_KAPPA:
        for hours in HOURS:
            horizons = _share_from_precision(ordered, ordered_p, kappa, mu_ref, half_ref, hours)
            for frequency, horizon in horizons.items():
                base = fisher_store[("P32", frequency, hours)]
                case = _case("P32", frequency, hours, f"share={format_sci(kappa)}")
                add("share", "fisher", case, "horizon", format_sci(horizon), "1", RESULT_CALCULATED)
                add("share", "fisher", case, "ratio_to_baseline", format_sci(horizon / base), "1", RESULT_CALCULATED)
                add("share", "fisher", case, "horizon_meets", _meets(horizon), "text", RESULT_CALCULATED)

    # Uniform flux scale is a null test of the fractional noise model.
    uniform_comps = _scaled_comps(comps, UNIFORM_SCALE, UNIFORM_SCALE)
    uniform = _prepare_config(next(item for item in CONFIGURATIONS if item.name == "P32"), ctx, uniform_comps)
    for frequency in clock_frequencies_hz():
        base = p32["bands"][frequency].rms["gamma"]
        got = uniform["bands"][frequency].rms["gamma"]
        add(
            "flux",
            "uniform",
            _case("P32", frequency, extra=f"scale={_num(UNIFORM_SCALE)}"),
            "rms_gamma_ratio",
            format_sci(got / base),
            "1",
            RESULT_CALCULATED,
        )

    # Point-source flux scales.
    for scale in POINT_SCALES:
        scaled = _prepare_config(
            next(item for item in CONFIGURATIONS if item.name == "P32"),
            ctx,
            _scaled_comps(comps, scale, 1.0),
        )
        for frequency in clock_frequencies_hz():
            band = scaled["bands"][frequency]
            for hours in HOURS:
                horizon = _horizon_at(band, hours, 0.0)
                rms = _rms_at(band, hours, 0.0)
                base_h = fisher_store[("P32", frequency, hours)]
                base_g = _rms_at(p32["bands"][frequency], hours, 0.0)["gamma"]
                case = _case("P32", frequency, hours, f"points={_num(scale)}")
                add("flux", "points", case, "horizon", format_sci(horizon), "1", RESULT_CALCULATED)
                add("flux", "points", case, "rms_gamma", format_sci(rms["gamma"]), "1", RESULT_CALCULATED)
                add("flux", "points", case, "horizon_ratio", format_sci(horizon / base_h), "1", RESULT_CALCULATED)
                add("flux", "points", case, "rms_gamma_ratio", format_sci(rms["gamma"] / base_g), "1", RESULT_CALCULATED)
                add("flux", "points", case, "horizon_meets", _meets(horizon), "text", RESULT_CALCULATED)
        if scale == POINT_SCALES[0]:
            mc_flux = _unit_mc(scaled["bands"][17.0e6], "P32-points", REF_HOURS, N_FLUX_MC)
            fisher_flux = _horizon_at(scaled["bands"][17.0e6], REF_HOURS, 0.0)
            add(
                "flux",
                "mc",
                _case("P32", 17.0e6, REF_HOURS, f"points={_num(scale)}"),
                "horizon",
                format_sci(mc_flux["horizon"]),
                "1",
                RESULT_CALCULATED,
            )
            add(
                "flux",
                "mc",
                _case("P32", 17.0e6, REF_HOURS, f"points={_num(scale)}"),
                "fisher_over_mc",
                format_sci(fisher_flux / mc_flux["horizon"]),
                "1",
                RESULT_CALCULATED,
            )

    # Stability table. The gain is assumed constant over the averaging window.
    for frequency in clock_frequencies_hz():
        base = fisher_store[("P32", frequency, REF_HOURS)]
        for hours in STABILITY_H:
            horizon = base * (REF_HOURS / hours)
            case = _case("P32", frequency, hours, "stable")
            add("stability", "fisher", case, "horizon", format_sci(horizon), "1", RESULT_CALCULATED)
            add("stability", "fisher", case, "horizon_meets", _meets(horizon), "text", RESULT_CALCULATED)
        t_req = REF_HOURS * base / LEAK_TARGET
        add("stability", "fisher", _case("P32", frequency), "t_req_h", format_sci(t_req), "h", RESULT_CALCULATED)

    # Checks.
    margin_ok = p32["margin"] == 214 and p32["n_ant"] == 24 and p32["n_eq"] == 276
    checks.append(Check("p32_redundancy", margin_ok, f"margin {p32['margin']}, baselines {p32['n_eq']}"))
    ident_ok = True
    ident_bits = []
    for frequency, hours in highlighted:
        case = _case("P32", frequency, hours)
        text = format_sci(replay[(frequency, hours)]["horizon"])
        pred = _published(published, frequency, hours, "pred")
        full = float(_published(published, frequency, hours, "full"))
        std = replay[(frequency, hours)]["sample_std"]
        zed = abs(full - replay[(frequency, hours)]["horizon"]) / std if std > 0.0 else float("inf")
        good = text == pred and zed <= 3.0 and std > 0.0
        ident_ok = ident_ok and good
        ident_bits.append(f"{_mhz(frequency)} h={_num(hours)} {text} vs pred {pred}, z={format_sci(zed)}")
    checks.append(Check("identity_replay", ident_ok, "; ".join(ident_bits)))
    ratio_ok = True
    ratio_bits = []
    for config in prepared:
        for frequency in clock_frequencies_hz():
            name = config["name"]
            mc = mc_store[(name, frequency, REF_HOURS)]
            leak_ratio = fisher_store[(name, frequency, REF_HOURS)] / mc["horizon"]
            gamma_ratio = mc["rms"]["gamma"] / config["bands"][frequency].rms["gamma"]
            beta_ratio = mc["rms"]["beta"] / config["bands"][frequency].rms["beta"]
            good = 0.75 <= leak_ratio <= 1.25 and 0.75 <= gamma_ratio <= 1.25 and 0.75 <= beta_ratio <= 1.25
            ratio_ok = ratio_ok and good
            ratio_bits.append(
                f"{name} {_mhz(frequency)} leak {format_sci(leak_ratio)} gamma {format_sci(gamma_ratio)} beta {format_sci(beta_ratio)}"
            )
    checks.append(Check("fisher_mc_p32", ratio_ok, "; ".join(ratio_bits)))
    time_ok = True
    for frequency in clock_frequencies_hz():
        ratio = mc_store[("P32", frequency, 1000.0)]["horizon"] / mc_store[("P32", frequency, 10000.0)]["horizon"]
        if not 7.0 <= ratio <= 13.0:
            time_ok = False
    checks.append(Check("mc_time_scaling", time_ok, "P32 Monte Carlo 1000 h / 10000 h near 10"))
    # Jacobi agrees with the existing eigenvalue routine on the 17 MHz precision.
    ref_values = jacobi_eigenvalues(precisions[17.0e6])
    eigen_pairs = zip(sorted(ref_values), sorted(p32["bands"][17.0e6].mu))
    eigen_worst = max(abs(left - right) / max(1.0, abs(right)) for left, right in eigen_pairs)
    # Rebuilt U diag(mu) U^T. A 1e10 condition number moves the smallest
    # eigenvalue by about 1e-5 even when the rotations match.
    jacobi_ok = eigen_worst <= 1.0e-4
    checks.append(
        Check(
            "jacobi_matches_beamformer",
            jacobi_ok,
            f"17 MHz worst relative eigenvalue difference {format_sci(eigen_worst)}",
        )
    )
    uniform_ok = True
    for frequency in clock_frequencies_hz():
        ratio = uniform["bands"][frequency].rms["gamma"] / p32["bands"][frequency].rms["gamma"]
        if abs(ratio - 1.0) > 1.0e-8:
            uniform_ok = False
    checks.append(Check("uniform_flux_null", uniform_ok, f"scale {_num(UNIFORM_SCALE)} gamma RMS ratio"))
    prior_mc_ratio = prior_fisher / prior_mc
    checks.append(
        Check(
            "prior_mc",
            0.7 <= prior_mc_ratio <= 1.3,
            f"kappa {format_sci(prior_kappa)} Fisher/MC {format_sci(prior_mc_ratio)}",
        )
    )
    monotone = True
    for frequency in clock_frequencies_hz():
        previous = None
        for kappa in KAPPA:
            tag = "k=0" if kappa == 0.0 else f"k={format_sci(kappa)}"
            case = _case("P32", frequency, REF_HOURS, tag)
            value = float(next(row[4] for row in rows if row[:4] == ("prior", "variance", case, "rms_gamma")))
            if previous is not None and value > previous * (1.0 + 1.0e-9):
                monotone = False
            previous = value
    checks.append(Check("prior_monotone", monotone, "gamma RMS falls as kappa rises at 1000 h"))
    sane = all(item.passed for item in checks)
    for item in checks:
        add("check", item.name, "", "status", "pass" if item.passed else "fail", "text", RESULT_CALCULATED)
        add("check", item.name, "", "detail", item.detail, "text", RESULT_CALCULATED)
    return Study(tuple(rows), tuple(checks), sane)


def _index(rows: Sequence[tuple[str, ...]]) -> dict[tuple[str, str, str, str], str]:
    return {(row[0], row[1], row[2], row[3]): row[4] for row in rows}


def _md_row(cells: Sequence[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def _table(headers: Sequence[str], body: Sequence[Sequence[str]]) -> str:
    lines = [_md_row(headers), _md_row("---" for _ in headers)]
    lines.extend(_md_row(row) for row in body)
    return "\n".join(lines)


def _first_kappa(idx, frequency: float, hours: float, record: str, _key_prefix: str) -> str:
    for kappa in KAPPA:
        tag = "k=0" if kappa == 0.0 else f"k={format_sci(kappa)}"
        case = _case("P32", frequency, hours, tag)
        item = "variance" if record == "prior" else "fisher"
        if idx[(record, item, case, "horizon_meets")] == "meets":
            return "0" if kappa == 0.0 else format_sci(kappa)
    return "none on the grid"


def _first_share(idx, frequency: float, hours: float) -> str:
    for kappa in SHARE_KAPPA:
        case = _case("P32", frequency, hours, f"share={format_sci(kappa)}")
        if idx[("share", "fisher", case, "horizon_meets")] == "meets":
            return format_sci(kappa)
    return "none on the grid"


def _first_total(idx, frequency: float, hours: float) -> str:
    for kappa in KAPPA:
        tag = "k=0" if kappa == 0.0 else f"k={format_sci(kappa)}"
        case = _case("P32", frequency, hours, tag)
        if idx[("prior", "total", case, "horizon_meets")] == "meets":
            return "0" if kappa == 0.0 else format_sci(kappa)
    return "none on the grid"


def _first_points(idx, frequency: float, hours: float) -> str:
    for scale in POINT_SCALES:
        case = _case("P32", frequency, hours, f"points={_num(scale)}")
        if idx[("flux", "points", case, "horizon_meets")] == "meets":
            return _num(scale)
    return "none on the grid"


def render_markdown(study: Study) -> str:
    idx = _index(study.rows)
    lines = [
        "# Gain-solution noise budget v1",
        "",
        "Question: how large is the thermal noise on a per-band degree-1 gain solution, "
        "what conservative horizon leakage does that noise produce, and which degree-1 mitigation "
        "brings the leakage to 1 or below?",
        "",
        "The array baseline is the P32 wired core. Leakage is shell power divided by the baseline count "
        f"and by D2s = {idx[('anchor', 'd2s', '', 'mK2')]} mK^2. "
        "The conservative ratio is the worst cell of the six-point shell and window grid. "
        "Hours of 1000 and 10000 are planning estimates. "
        "Fisher values and Monte Carlo values below are calculated.",
        "",
        "## Headline",
        "",
        "Fisher leakage is the expected shell power of the unit-gain coefficient covariance at the catalogue. "
        "Monte Carlo leakage averages the shell packs over unit-gain draws at that same position, then takes the worst cell. "
        "The replay column holds the position at the joint Cramér-Rao bound and refits degree-1 gains on the PR #34 noise seeds. "
        "The published Monte Carlo column is the joint position-and-gain solve in `results/position_cal_multiband_v1.csv`.",
        "",
    ]
    head = []
    for frequency in clock_frequencies_hz():
        mhz = _mhz(frequency)
        for hours in HOURS:
            case = _case("P32", frequency, hours)
            head.append(
                [
                    mhz,
                    _num(hours),
                    idx[("noise", "fisher", case, "horizon")],
                    idx[("noise", "mc", case, "horizon")],
                    idx[("noise", "ratio", case, "fisher_over_mc")],
                    idx[("identity", "replay", case, "horizon")],
                    idx[("identity", "published_mc", case, "horizon")],
                    idx[("verdict", "fisher", case, "horizon_meets")],
                    idx[("allow", "fisher", case, "t_req_h")],
                    idx[("allow", "mc", case, "t_req_h")],
                ]
            )
    lines.append(
        _table(
            [
                "MHz",
                "hours",
                "Fisher horizon",
                "MC horizon",
                "Fisher/MC",
                "CRLB-hold replay",
                "published joint MC",
                "Fisher",
                "t_req Fisher (h)",
                "t_req MC (h)",
            ],
            head,
        )
    )
    lines.extend(
        [
            "",
            "A meet means the printed horizon ratio is at or below 1. "
            "t_req is the averaging time that puts that ratio on 1 if leakage scales as 1/t. "
            "The Monte Carlo t_req is a calculated extrapolation from the tabulated integration. "
            "The Fisher t_req uses the same scaling on the quadratic form.",
            "",
            "## Gain-coefficient noise",
            "",
            "RMS values are the root-mean-square of the coefficient variance across the core. "
            "Beta and delta have the antenna mean removed, as in the gain solve. "
            "Alpha and gamma keep the mean. "
            "The chromatic RMS is sqrt(mean(x^2) (rms_gamma^2 + rms_delta^2)), with x the channel coordinate on [-1, 1]. "
            "The maximum RMS scales the whole coefficient covariance until the Fisher horizon ratio is 1.",
            "",
        ]
    )
    gain_rows = []
    for frequency in clock_frequencies_hz():
        for hours in HOURS:
            case = _case("P32", frequency, hours)
            gain_rows.append(
                [
                    _mhz(frequency),
                    _num(hours),
                    idx[("noise", "fisher", case, "rms_alpha")],
                    idx[("noise", "fisher", case, "rms_beta")],
                    idx[("noise", "fisher", case, "rms_gamma")],
                    idx[("noise", "fisher", case, "rms_delta")],
                    idx[("noise", "fisher", case, "rms_chromatic")],
                    idx[("allow", "fisher", case, "rms_chromatic_max")],
                    idx[("noise", "ratio", case, "rms_gamma")],
                    idx[("noise", "ratio", case, "rms_delta")],
                ]
            )
    lines.append(
        _table(
            [
                "MHz",
                "hours",
                "rms alpha",
                "rms beta",
                "rms gamma",
                "rms delta",
                "chromatic RMS",
                "max chromatic RMS",
                "MC/Fisher gamma",
                "MC/Fisher delta",
            ],
            gain_rows,
        )
    )
    lines.extend(["", "## PR #34 identity", ""])
    ident_rows = []
    for frequency in clock_frequencies_hz():
        for hours in HOURS:
            case = _case("P32", frequency, hours)
            ident_rows.append(
                [
                    _mhz(frequency),
                    _num(hours),
                    idx[("identity", "replay", case, "horizon")],
                    idx[("identity", "replay", case, "sample_std")],
                    idx[("identity", "published_pred", case, "horizon")],
                    idx[("identity", "published_mc", case, "horizon")],
                    idx[("identity", "replay", case, "matches_pred")],
                    idx[("identity", "replay", case, "z_vs_published_mc")],
                ]
            )
    lines.append(
        _table(
            [
                "MHz",
                "hours",
                "replay",
                "sample std",
                "published prediction",
                "published joint MC",
                "matches prediction",
                "z versus joint MC",
            ],
            ident_rows,
        )
    )
    z_terms = []
    predictions_match = True
    for frequency in clock_frequencies_hz():
        for hours in HOURS:
            case = _case("P32", frequency, hours)
            if idx[("identity", "replay", case, "matches_pred")] != "yes":
                predictions_match = False
            z_terms.append(
                f"{idx[('identity', 'replay', case, 'z_vs_published_mc')]} "
                f"({_mhz(frequency)} MHz, {_num(hours)} h)"
            )
    if predictions_match:
        identity_claim = (
            "The identity replay reproduces the PR #34 prediction column (`mc, leak_pred`) exactly, "
            "and the PR #34 noisy joint MC within scatter."
        )
    else:
        identity_claim = "The identity replay does not reproduce every cell of the PR #34 prediction column."
    identity_text = " ".join(
        [
            "The replay uses the PR #34 gain draw, position draw, and thermal seeds.",
            "The position is held on the line from the truth to the catalogue at the joint Cramér-Rao length, "
            "and the degree-1 gains are refit with `sim.position_cal._gain_solve`.",
            "The published prediction is `mc, leak_pred` in the multi-band CSV.",
            identity_claim,
            "z is (published joint MC − replay) / sample standard deviation of the four replay draws.",
            "The eight calculated z values are " + "; ".join(z_terms) + ".",
            "The Fisher horizon is a different calculation: unit gains at the catalogue, with positions known.",
            "The replay draws the PR #34 gain scatter and holds a Cramér-Rao position error.",
            "Both numbers are calculated and are listed side by side above.",
        ]
    )
    lines.extend(
        [
            "",
            identity_text,
            "",
            "## Array configuration",
            "",
            "P16, P32, and P64 are the wired cores in `sim.pathfinder_ref.CONFIGURATIONS`. "
            "Spacing is 17 m (planning estimate). The halo is outside this gain solve, as in the core calibration studies. "
            "P32 is the baseline. P16 and P64 are the existing comparison layouts (planning estimates of those layouts; "
            "the noise on each layout is calculated).",
            "",
        ]
    )
    array_rows = []
    for name in ("P16", "P32", "P64"):
        array_rows.append(
            [
                name,
                idx[("anchor", "array", name, "n_ant")],
                idx[("anchor", "array", name, "n_baselines")],
                idx[("anchor", "array", name, "n_unique")],
                idx[("anchor", "array", name, "redundancy_margin")],
            ]
        )
    lines.append(_table(["config", "elements", "baselines", "unique", "margin"], array_rows))
    lines.append("")
    leak_rows = []
    for name in ("P16", "P32", "P64"):
        for frequency in clock_frequencies_hz():
            for hours in HOURS:
                case = _case(name, frequency, hours)
                mc = idx.get(("noise", "mc", case, "horizon"), "")
                leak_rows.append(
                    [
                        name,
                        _mhz(frequency),
                        _num(hours),
                        idx[("noise", "fisher", case, "horizon")],
                        mc,
                        idx[("verdict", "fisher", case, "horizon_meets")],
                    ]
                )
    lines.append(_table(["config", "MHz", "hours", "Fisher horizon", "MC horizon", "Fisher"], leak_rows))
    lines.extend(
        [
            "",
            "Monte Carlo cells are empty where that layout was not drawn. "
            "The 10000 h Fisher column for P16 and P64 is the quadratic form scaled as 1/t from the 1000 h covariance.",
            "",
            "## Slope prior",
            "",
            "The prior is independent Gaussian shrinkage of every degree-1 slope coefficient, gamma and delta, toward zero. "
            "Kappa multiplies the median eigenvalue of that band's marginal slope Fisher at 1000 h. "
            "Kappa = 0 is the baseline. The prior precision does not grow with integration, so the same kappa is a weaker constraint at 10000 h. "
            "The variance column is the thermal leakage of the penalised solve when the true slope is zero, "
            "the flat-gain model used by `_draw_gains`. "
            "The bias column is the noiseless leakage of the solution's pull when the truth is a checkerboard of "
            f"amplitude {idx[('anchor', 'checker', 'neper', '1')]} neper and {idx[('anchor', 'checker', 'rad', '1')]} rad "
            "(planning estimate). The total is the worst cell of the sum of the noise pack and the bias pack.",
            "",
        ]
    )
    prior_rows = []
    for frequency in clock_frequencies_hz():
        for hours in (1000.0,):
            for kappa in KAPPA:
                tag = "k=0" if kappa == 0.0 else f"k={format_sci(kappa)}"
                case = _case("P32", frequency, hours, tag)
                prior_rows.append(
                    [
                        _mhz(frequency),
                        "0" if kappa == 0.0 else format_sci(kappa),
                        idx[("prior", "variance", case, "horizon")],
                        idx[("prior", "variance", case, "rms_gamma")],
                        idx[("prior", "variance", case, "variance_ratio_gamma")],
                        idx[("prior", "bias", case, "horizon")],
                        idx[("prior", "total", case, "horizon")],
                        idx[("prior", "variance", case, "horizon_meets")],
                    ]
                )
    lines.append(
        _table(
            ["MHz", "kappa", "variance leakage", "rms gamma", "gamma variance ratio", "bias leakage", "total", "variance"],
            prior_rows,
        )
    )
    lines.extend(["", "Same prior at 10000 h:", ""])
    prior_long = []
    for frequency in clock_frequencies_hz():
        for kappa in (0.0, 1.0, 100.0, 1.0e4):
            tag = "k=0" if kappa == 0.0 else f"k={format_sci(kappa)}"
            case = _case("P32", frequency, 10000.0, tag)
            prior_long.append(
                [
                    _mhz(frequency),
                    "0" if kappa == 0.0 else format_sci(kappa),
                    idx[("prior", "variance", case, "horizon")],
                    idx[("prior", "bias", case, "horizon")],
                    idx[("prior", "total", case, "horizon")],
                    idx[("prior", "variance", case, "horizon_meets")],
                ]
            )
    lines.append(_table(["MHz", "kappa", "variance leakage", "bias leakage", "total", "variance"], prior_long))
    floor_rows = []
    for frequency in clock_frequencies_hz():
        case = _case("P32", frequency)
        floor_rows.append(
            [
                _mhz(frequency),
                idx[("prior", "floor", case, "horizon_at_checker")],
                idx[("prior", "floor", case, "checker_neper_at_horizon_1")],
            ]
        )
    lines.extend(
        [
            "",
            "Infinite prior leaves the checkerboard uncorrected. That floor, and the checkerboard neper amplitude that would put the floor on 1, are calculated.",
            "",
            _table(["MHz", "floor at the stated checkerboard", "neper amplitude for floor = 1"], floor_rows),
            "",
            f"A flat-truth Monte Carlo at kappa = {format_sci(100.0)}, 17 MHz, and 1000 h gives Fisher/MC "
            f"{idx[('prior', 'mc', _case('P32', 17.0e6, 1000.0, 'k=1.000e2'), 'fisher_over_mc')]} (calculated).",
            "",
            "## Inter-band slope sharing",
            "",
            "Adjacent clocks are tied by a Gaussian penalty on the difference of physical slopes, "
            "d(log gain)/d(frequency) = gamma / half-span, and the same for delta. "
            "Half-span is half the clipped 10 MHz band. "
            "Kappa = 1 sets the penalty on a 17 MHz physical-slope difference equal to that band's median slope eigenvalue. "
            "The common physical slope is unpenalised. "
            "The horizon is the sampling variance of that penalised solve when the true slope is zero. "
            "Values are calculated. Kappa is a planning estimate.",
            "",
        ]
    )
    share_rows = []
    for frequency in clock_frequencies_hz():
        for hours in HOURS:
            for kappa in SHARE_KAPPA:
                case = _case("P32", frequency, hours, f"share={format_sci(kappa)}")
                share_rows.append(
                    [
                        _mhz(frequency),
                        _num(hours),
                        format_sci(kappa),
                        idx[("share", "fisher", case, "horizon")],
                        idx[("share", "fisher", case, "ratio_to_baseline")],
                        idx[("share", "fisher", case, "horizon_meets")],
                    ]
                )
    lines.append(_table(["MHz", "hours", "kappa", "horizon", "ratio to baseline", "meets"], share_rows))
    lines.extend(
        [
            "",
            "## Averaging time",
            "",
            "The baseline gain solution uses the full campaign as its averaging window, which is the PR #34 weight. "
            "If the degree-1 gain is constant over a shorter or longer window (planning estimate), "
            "the horizon ratio is the 1000 h Fisher ratio times 1000/t. "
            "A window longer than the time on which the gain is actually stable is outside this model.",
            "",
        ]
    )
    stable_rows = []
    for frequency in clock_frequencies_hz():
        row = [_mhz(frequency), idx[("stability", "fisher", _case("P32", frequency), "t_req_h")]]
        for hours in STABILITY_H:
            case = _case("P32", frequency, hours, "stable")
            row.append(idx[("stability", "fisher", case, "horizon")])
        stable_rows.append(row)
    lines.append(
        _table(
            ["MHz", "t_req (h)"] + [f"horizon leakage ratio, {_num(hours)} h" for hours in STABILITY_H],
            stable_rows,
        )
    )
    lines.extend(
        [
            "",
            "## Calibrator flux",
            "",
            "The thermal weight is flux_sum / (|S| sqrt(2 dnu t)). "
            "A uniform scale of every diffuse weight, diffuse cell, and catalogue flux leaves that ratio unchanged. "
            f"At scale {_num(UNIFORM_SCALE)} the gamma-RMS ratio to the baseline is "
            + ", ".join(
                f"{_mhz(frequency)} {idx[('flux', 'uniform', _case('P32', frequency, extra=f'scale={_num(UNIFORM_SCALE)}'), 'rms_gamma_ratio')]}"
                for frequency in clock_frequencies_hz()
            )
            + " (calculated).",
            "",
            "The point-source sweep multiplies only the four catalogue fluxes. "
            "The scale factors are planning estimates. The diffuse sky and the noise formula are the existing model. "
            "The centre-channel point-source fraction of the flux sum is calculated:",
            "",
        ]
    )
    frac_rows = [
        [_mhz(frequency), idx[("anchor", "point_fraction", _case("P32", frequency), "1")]]
        for frequency in clock_frequencies_hz()
    ]
    lines.append(_table(["MHz", "point fraction"], frac_rows))
    lines.append("")
    flux_rows = []
    for frequency in clock_frequencies_hz():
        for hours in HOURS:
            for scale in POINT_SCALES:
                case = _case("P32", frequency, hours, f"points={_num(scale)}")
                flux_rows.append(
                    [
                        _mhz(frequency),
                        _num(hours),
                        _num(scale),
                        idx[("flux", "points", case, "horizon")],
                        idx[("flux", "points", case, "horizon_ratio")],
                        idx[("flux", "points", case, "rms_gamma_ratio")],
                        idx[("flux", "points", case, "horizon_meets")],
                    ]
                )
    lines.append(
        _table(
            ["MHz", "hours", "point scale", "horizon", "horizon ratio", "gamma RMS ratio", "meets"],
            flux_rows,
        )
    )
    lines.extend(
        [
            "",
            f"At 17 MHz, 1000 h, and point scale {_num(POINT_SCALES[0])}, Fisher/MC is "
            f"{idx[('flux', 'mc', _case('P32', 17.0e6, 1000.0, f'points={_num(POINT_SCALES[0])}'), 'fisher_over_mc')]} (calculated).",
            "",
            "## What closes",
            "",
            "Closes means conservative horizon leakage at or below 1. "
            "The prior column is the smallest tested kappa, including zero, whose flat-truth variance leakage meets that line. "
            "A reported 0 means the baseline already meets. "
            "The checkerboard-total column is the smallest kappa, including zero, whose noise-plus-bias leakage meets. "
            "That bias uses the stated checkerboard (planning estimate). "
            "The share and point-source columns are the smallest positive strength on those grids, for a flat truth. "
            "None on the grid means every tested strength still misses.",
            "",
        ]
    )
    close_rows = []
    for frequency in clock_frequencies_hz():
        for hours in HOURS:
            case = _case("P32", frequency, hours)
            close_rows.append(
                [
                    _mhz(frequency),
                    _num(hours),
                    idx[("verdict", "fisher", case, "horizon_meets")],
                    _first_kappa(idx, frequency, hours, "prior", "k"),
                    _first_total(idx, frequency, hours),
                    _first_share(idx, frequency, hours),
                    _first_points(idx, frequency, hours),
                    idx[("allow", "fisher", case, "t_req_h")],
                ]
            )
    lines.append(
        _table(
            [
                "MHz",
                "hours",
                "baseline",
                "smallest prior kappa",
                "checkerboard total",
                "smallest share kappa",
                "smallest point scale",
                "t_req Fisher (h)",
            ],
            close_rows,
        )
    )
    lines.extend(
        [
            "",
            "## DEC-011 and DEC-010",
            "",
            "DEC-011 remains accepted as a reversible decision-point baseline with reliance gated. "
            "This note does not change that status and does not open an issue. "
            "Gate 1, the shared-position solver, does not by itself retire horizon leakage. "
            "At the joint Cramér-Rao position the degree-1 gain solution still misses a horizon ratio of 1 "
            "at 5 MHz, at 17 MHz, and at 27.315495 MHz for 1000 h. "
            "Gate 2 is the diffuse sky used here. "
            "Gate 3 is the separate 5 MHz position allowance. This note does not re-decide it. "
            "DEC-010 placement tolerance stays as accepted. "
            "A further decision point, not opened here, is whether reliance on DEC-011 should also require "
            "an explicit gain-solution noise allocation: averaging time, a slope prior with a stated truth, or calibrator flux.",
            "",
            "## Checks",
            "",
        ]
    )
    check_rows = []
    for item in study.checks:
        check_rows.append([item.name, "pass" if item.passed else "fail", item.detail])
    lines.append(_table(["check", "status", "detail"], check_rows))
    lines.extend(
        [
            "",
            "## Monte Carlo time ratio",
            "",
            "White gain noise puts the horizon ratio on a 1/t line, so the 1000 h Monte Carlo divided by the 10000 h Monte Carlo is 10.",
            "",
        ]
    )
    time_rows = [
        [_mhz(frequency), idx[("diagnostic", "mc_time", _case("P32", frequency), "ratio_1000_over_10000")]]
        for frequency in clock_frequencies_hz()
    ]
    lines.append(_table(["MHz", "MC 1000 h / 10000 h"], time_rows))
    lines.append("")
    return "\n".join(lines) + "\n"


def render_document(study: Study | None = None) -> str:
    result = study if study is not None else evaluate_study()
    body = render_markdown(result).split("\n", 1)[1]
    text = f"""# Gain-solution noise budget (v1)

This note derives the thermal covariance of the per-band degree-1 gain solution and the conservative horizon leakage that covariance produces. It uses the diffuse sky, the thermal weight, and the shell engine already in the position and smoothing studies. It changes no decision. It closes no issue. It does not relax DEC-010.

Regenerate the tables with `python3 -m sim.gain_noise_budget`. That command writes `results/gain_noise_budget_v1.csv` and `results/gain_noise_budget_v1.md`. This narrative is `render_document()` in `sim/gain_noise_budget.py` and embeds that result text. Pass `--write-doc` to write this file. The default command does not.

## Method

The core is the P32 24-element, 6 by 4, 17 m wired grid, one polarisation, isotropic elements. Comparison cores are P16 (4 by 3) and P64 (8 by 6) from `sim.pathfinder_ref.CONFIGURATIONS`, at the same spacing. Those two layouts are planning estimates already carried as alternatives in DEC-005. The halo is not in the gain solve.

Each clock is the 21-channel band from `sim.position_cal`, clipped to 5–50 MHz. The gain in a band is exp(alpha + gamma x) exp(i (beta + delta x)), with x the channel frequency on [-1, 1]. The Fisher matrix is the normal matrix of `sim.position_cal._accumulate` with thermal weights and with positions held out. The weight matches PR #34: on ln|V| and on arg V the standard deviation is F(nu) / (|g_i| |g_j| |S| sqrt(2 dnu t)). The unit-gain matrix is evaluated at the catalogue. Beta and delta are pinned with the relative ridge from PR #27, and the reported beta and delta RMS values have the antenna mean removed, as `_solve_factor` does. Alpha and gamma are left unpinned because the sky scale and the sky spectrum fix them.

The marginal covariance of the slope coefficients is diagonalised in that Fisher metric. Horizon power is a quadratic form on those coefficients once the complex gain error is small. Each eigenmode is passed through `sim.position_cal._residual_from_gains` and `_powers` at the reference amplitude 1/sqrt(mu). The expected shell pack is the sum of those mode packs, weighted by the sampling variance of the solved mode. With no prior that weight is 1/(alpha mu). A ridge of precision lambda, held fixed as integration grows, changes the weight to (alpha mu)/(alpha mu + lambda)^2. That is the variance of the penalised solution when the true slope is zero, which is the gain that would be applied. The conservative ratio is the worst cell, divided by the baseline count and by D2s = 0.44 mK^2. Because the pack is quadratic in the coefficients, a change of integration or of prior precision rescales the modes and does not rebuild the shells. The Monte Carlo draws thermal noise with `sim.position_cal_multiband._noise_weights`, solves with `_gain_solve`, and scores leakage with the same residual and power calls.

The PR #34 identity replay is narrower. It reuses the four gain seeds, position seeds, and thermal seeds of the multi-band Monte Carlo, holds the position at the joint Cramér-Rao length along the true offset, and refits the degree-1 gains. That is the prediction column of the multi-band study.

## Assumptions labelled as planning estimates

Integration times of 1000 h and 10000 h. Monte Carlo draw counts, other than the four PR #34 identity seeds. The P16 and P64 cores and the 17 m spacing, as already used for DEC-005. Kappa grids for the slope prior and the inter-band penalty. A checkerboard true slope of 1e-4 neper and 1e-4 rad, used only to show the prior floor. The baseline truth remains the spectrally flat gain draw. Point-source flux scales of 10 and 100. Gain stability over each averaging window in the stability table. Isotropic elements and one polarisation.

## Results

{body}"""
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
        prog="python3 -m sim.gain_noise_budget",
        description="Write the gain-solution noise budget. Adopted decisions are unchanged.",
    )
    parser.add_argument(
        "--outdir",
        "--output-dir",
        dest="outdir",
        default="results",
        help="Directory for the CSV and markdown. Default: results.",
    )
    parser.add_argument(
        "--write-doc",
        action="store_true",
        help="Also write docs/gain-noise-budget-v1.md.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        prepare_output_dir(args.outdir)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    try:
        study = evaluate_study()
        csv_path, md_path = write_results(args.outdir, study, write_doc=args.write_doc)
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
