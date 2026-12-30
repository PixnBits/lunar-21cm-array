"""P32 synthesized beam, redundant calibration, and pipeline cadence.

The layout, correlator constants, and voltage rate come from
sim.pathfinder_ref. The clock model comes from sim.halo_link. This module
does not redefine those constants.

The element pattern is isotropic. The DEC-008 dipole pattern is not applied.
No compute hardware is selected. The first-order clock is the DEC-006 model,
not a measured oscillator.

Planning estimates in this module: the off-zenith sky sources, the gain
scatter, the per-visibility SNR grid, the position-error grid, the optional
Gaussian taper width, and the recovery realization count.
"""

from __future__ import annotations

import argparse
import csv
import io
import math
import random
import sys
from array import array
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Sequence

from sim.halo_link import (
    ALLAN_DEVIATION,
    COHERENCE_RETAINED,
    DRIFT_TAUS_S,
    coherence_sigma_phi_deg,
    coherence_tau_limit_s,
    phase_drift_deg,
    phase_drift_rad,
)
from sim.pathfinder_ref import (
    BASELINE_TOL_M,
    C_M_S,
    CONFIGURATIONS,
    DUMP_S,
    N_POL_PRODUCTS,
    NCHAN,
    RF_BAND_HZ,
    SPACING_M,
    Z_EVAL,
    correlator_mbit_s,
    format_fixed,
    format_sci,
    grid_coordinates,
    halo_coordinates,
    max_baseline_m,
    observed_frequency_hz,
    redundancy_margin,
    unique_baseline_count,
    voltage_element_mbit_s,
)

CSV_NAME = "beamformer_cal_v1.csv"
MD_NAME = "beamformer_cal_v1.md"
RESULT_CALCULATED = "calculated"
RESULT_PLANNING = "planning estimate"
RESULT_PUBLISHED = "published"

SEED = 20261229
N_REALIZATIONS = 16
LOG_AMP_SIGMA_NEPER = 0.10
PHASE_SIGMA_DEG = 20.0
SNR_VALUES: tuple[float, ...] = (1.0, 3.0, 10.0, 30.0, 100.0, 1000.0)
SNR_FREQUENCY_HZ = 17.0e6
POSITION_SIGMA_M: tuple[float, ...] = (0.0, 0.05, 0.20, 0.50, 1.0)
POSITION_FREQUENCIES_HZ: tuple[float, ...] = (17.0e6, 50.0e6)
POSITION_NOISE_SNR = 30.0
TAPER_SIGMA_OVER_BMAX = 0.5
NATURAL_STEP_DIVISOR = 8.0
UNIFORM_STEP_DIVISOR = 6.0
NULL_EIGEN_REL = 1e-8
PIVOT_REL = 1e-10

# Off zenith on purpose. A zenith-only sky hides position phase errors.
SKY_SOURCES: tuple[tuple[float, float, float], ...] = (
    (0.10, -0.15, 1.00),
    (-0.25, 0.10, 0.70),
    (0.20, 0.30, 0.45),
    (-0.05, -0.35, 0.30),
)

_PsfFn = Callable[[float, float], float]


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


def _require_positive_int(name: str, value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be a positive integer")
    if value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value


def study_frequencies_hz() -> tuple[float, ...]:
    """5, 10, 17, the z = 51 line, 30, 40, and 50 MHz."""
    return (
        5.0e6,
        10.0e6,
        17.0e6,
        observed_frequency_hz(Z_EVAL),
        30.0e6,
        40.0e6,
        50.0e6,
    )


def clock_frequencies_hz() -> tuple[float, ...]:
    return (
        5.0e6,
        17.0e6,
        observed_frequency_hz(Z_EVAL),
        50.0e6,
    )


def clock_windows_s() -> tuple[float, ...]:
    """Windows requested for the tie-in, including the dump and the DEC-006 limit.

    1 s and 1760 s are the ends of DRIFT_TAUS_S. 60 s is DUMP_S. The fifth
    window is coherence_tau_limit_s() at 50 MHz, the DEC-006 first-order limit.
    """
    if abs(DRIFT_TAUS_S[0] - 1.0) > 0.0 or abs(DRIFT_TAUS_S[-1] - 1760.0) > 0.0:
        raise RuntimeError("DRIFT_TAUS_S does not match the DEC-006 windows 1 s and 1760 s")
    if DUMP_S != 60.0:
        raise RuntimeError("DUMP_S is not the 60 s correlator dump")
    limit = coherence_tau_limit_s()
    return (DRIFT_TAUS_S[0], 10.0, 30.0, DUMP_S, limit, 120.0, 600.0, DRIFT_TAUS_S[-1])


def validate_sources(sources: Sequence[tuple[float, float, float]]) -> None:
    if len(sources) < 2:
        raise ValueError("the sky model needs at least two sources")
    for index, source in enumerate(sources):
        if len(source) != 3:
            raise ValueError(f"source {index} must be (l, m, flux)")
        ell = _require_finite("l", source[0])
        em = _require_finite("m", source[1])
        flux = _require_positive("flux", source[2])
        if ell * ell + em * em > 1.0:
            raise ValueError(f"source {index} is outside the visible hemisphere")
        if ell == 0.0 and em == 0.0:
            raise ValueError(f"source {index} is at zenith; the sky must be off zenith")
        if flux <= 0.0:
            raise ValueError(f"source {index} flux must be positive")


def p32_configuration():
    matches = [item for item in CONFIGURATIONS if item.name == "P32"]
    if len(matches) != 1:
        raise ValueError("CONFIGURATIONS must contain exactly one P32 layout")
    return matches[0]


def canonical_offset(dx: float, dy: float, tol_m: float = BASELINE_TOL_M) -> tuple[float, float]:
    """Flip (dx, dy) so it lies in the same half-plane as unique_baseline_count."""
    tol = _require_positive("tol_m", tol_m)
    if dx < -tol or (abs(dx) <= tol and dy < -tol):
        dx, dy = -dx, -dy
    # Unary minus on +0.0 is -0.0. A pure north-south or east-west baseline
    # would otherwise format as -0.0000.
    if abs(dx) <= tol:
        dx = 0.0
    if abs(dy) <= tol:
        dy = 0.0
    return dx, dy


def baseline_key(dx: float, dy: float, tol_m: float = BASELINE_TOL_M) -> tuple[int, int]:
    tol = _require_positive("tol_m", tol_m)
    cx, cy = canonical_offset(dx, dy, tol)
    return (round(cx / tol), round(cy / tol))


@dataclass(frozen=True)
class Group:
    dx_m: float
    dy_m: float
    length_m: float
    count: int


@dataclass(frozen=True)
class Equation:
    i: int
    j: int
    group: int


@dataclass(frozen=True)
class Geometry:
    n_core: int
    n_halo: int
    n_total: int
    spacing_m: float
    halo_radius_m: float
    core_extent_x_m: float
    core_extent_y_m: float
    b_max_core_m: float
    b_max_full_m: float
    n_core_baselines: int
    n_core_halo: int
    n_halo_halo: int
    n_total_baselines: int
    n_unique_core: int
    margin: int
    redundancy_min: int
    redundancy_max: int
    redundancy_mean: float
    n_unique_core_halo: int
    core_halo_min: int
    core_halo_max: int
    core_halo_singletons: int
    n_unique_halo_halo: int
    halo_halo_singletons: int
    halo_halo_pairs: int
    core_halo_overlap: int
    halo_halo_overlap: int
    groups: tuple[Group, ...]
    histogram: tuple[tuple[int, int], ...]


@dataclass(frozen=True)
class CoreSystem:
    coords: tuple[tuple[float, float], ...]
    equations: tuple[Equation, ...]
    groups: tuple[Group, ...]
    group_eqs: tuple[tuple[int, ...], ...]
    normal_amp: tuple[tuple[float, ...], ...]
    normal_phase: tuple[tuple[float, ...], ...]
    amp_null: tuple[float, ...]
    phase_nulls: tuple[tuple[float, ...], ...]


def _pair_records(
    points_a: Sequence[tuple[float, float]],
    points_b: Sequence[tuple[float, float]] | None = None,
) -> list[tuple[int, int, float, float]]:
    records: list[tuple[int, int, float, float]] = []
    if points_b is None:
        for i in range(len(points_a)):
            xi, yi = points_a[i]
            for j in range(i + 1, len(points_a)):
                records.append((i, j, xi - points_a[j][0], yi - points_a[j][1]))
        return records
    for i, (xi, yi) in enumerate(points_a):
        for j, (xj, yj) in enumerate(points_b):
            records.append((i, j, xi - xj, yi - yj))
    return records


def _group_map(
    records: Sequence[tuple[int, int, float, float]],
) -> dict[tuple[int, int], list[tuple[int, int, float, float]]]:
    grouped: dict[tuple[int, int], list[tuple[int, int, float, float]]] = {}
    for i, j, dx, dy in records:
        grouped.setdefault(baseline_key(dx, dy), []).append((i, j, dx, dy))
    return grouped


def build_geometry() -> Geometry:
    """P32 core grid, halo ring, and redundant-baseline census."""
    layout = p32_configuration()
    core = grid_coordinates(layout.nx, layout.ny, SPACING_M)
    halo = halo_coordinates(layout.n_halo, layout.halo_radius_m)
    n_core = len(core)
    n_halo = len(halo)
    if n_core != layout.nx * layout.ny:
        raise RuntimeError("core coordinate count does not match the P32 grid")
    core_records = _pair_records(core)
    core_halo_records = _pair_records(core, halo)
    halo_records = _pair_records(halo)
    n_core_baselines = len(core_records)
    n_core_halo = len(core_halo_records)
    n_halo_halo = len(halo_records)
    n_total = n_core + n_halo
    expected_total = n_total * (n_total - 1) // 2
    if n_core_baselines + n_core_halo + n_halo_halo != expected_total:
        raise RuntimeError("baseline partition does not sum to N(N-1)/2")
    core_groups = _group_map(core_records)
    reported_unique = unique_baseline_count(core)
    if len(core_groups) != reported_unique:
        raise RuntimeError("redundant-group count disagrees with unique_baseline_count")
    groups: list[Group] = []
    for members in core_groups.values():
        dx, dy = canonical_offset(members[0][2], members[0][3])
        groups.append(Group(dx, dy, math.hypot(dx, dy), len(members)))
    groups.sort(key=lambda item: (item.length_m, item.dx_m, item.dy_m))
    counts = [item.count for item in groups]
    if sum(counts) != n_core_baselines:
        raise RuntimeError("redundant-group counts do not sum to the core baselines")
    margin = redundancy_margin(n_core, len(groups))
    if margin != n_core_baselines - (n_core + len(groups)):
        raise RuntimeError("redundancy_margin disagrees with N(N-1)/2 - (N + U)")
    histogram_map: dict[int, int] = {}
    for count in counts:
        histogram_map[count] = histogram_map.get(count, 0) + 1
    ch_groups = _group_map(core_halo_records)
    hh_groups = _group_map(halo_records)
    ch_counts = [len(members) for members in ch_groups.values()]
    hh_counts = [len(members) for members in hh_groups.values()]
    core_keys = set(core_groups)
    return Geometry(
        n_core=n_core,
        n_halo=n_halo,
        n_total=n_total,
        spacing_m=SPACING_M,
        halo_radius_m=layout.halo_radius_m,
        core_extent_x_m=(layout.nx - 1) * SPACING_M,
        core_extent_y_m=(layout.ny - 1) * SPACING_M,
        b_max_core_m=max_baseline_m(core),
        b_max_full_m=max_baseline_m(core + halo),
        n_core_baselines=n_core_baselines,
        n_core_halo=n_core_halo,
        n_halo_halo=n_halo_halo,
        n_total_baselines=expected_total,
        n_unique_core=len(groups),
        margin=margin,
        redundancy_min=min(counts),
        redundancy_max=max(counts),
        redundancy_mean=sum(counts) / len(counts),
        n_unique_core_halo=len(ch_groups),
        core_halo_min=min(ch_counts),
        core_halo_max=max(ch_counts),
        core_halo_singletons=sum(1 for count in ch_counts if count == 1),
        n_unique_halo_halo=len(hh_groups),
        halo_halo_singletons=sum(1 for count in hh_counts if count == 1),
        halo_halo_pairs=sum(1 for count in hh_counts if count == 2),
        core_halo_overlap=sum(1 for key in ch_groups if key in core_keys),
        halo_halo_overlap=sum(1 for key in hh_groups if key in core_keys),
        groups=tuple(groups),
        histogram=tuple(sorted(histogram_map.items())),
    )


def build_core_system() -> CoreSystem:
    """Oriented core equations and the two real normal matrices."""
    layout = p32_configuration()
    coords = grid_coordinates(layout.nx, layout.ny, SPACING_M)
    n_core = len(coords)
    grouped: dict[tuple[int, int], list[Equation]] = {}
    canonical: dict[tuple[int, int], tuple[float, float]] = {}
    for a in range(n_core):
        ax, ay = coords[a]
        for b in range(a + 1, n_core):
            dx = ax - coords[b][0]
            dy = ay - coords[b][1]
            key = baseline_key(dx, dy)
            cx, cy = canonical_offset(dx, dy)
            canonical.setdefault(key, (cx, cy))
            # Orient the ordered pair so p_i - p_j equals the canonical vector.
            if abs(dx - cx) <= BASELINE_TOL_M and abs(dy - cy) <= BASELINE_TOL_M:
                grouped.setdefault(key, []).append(Equation(a, b, -1))
            else:
                grouped.setdefault(key, []).append(Equation(b, a, -1))
    keys = sorted(canonical, key=lambda key: (canonical[key][0], canonical[key][1], key))
    groups: list[Group] = []
    equations: list[Equation] = []
    group_eqs: list[tuple[int, ...]] = []
    for group_index, key in enumerate(keys):
        dx, dy = canonical[key]
        members = sorted(grouped[key], key=lambda eq: (eq.i, eq.j))
        groups.append(Group(dx, dy, math.hypot(dx, dy), len(members)))
        start = len(equations)
        for eq in members:
            equations.append(Equation(eq.i, eq.j, group_index))
        group_eqs.append(tuple(range(start, len(equations))))
    n_eq = len(equations)
    n_unique = len(groups)
    n_unk = n_core + n_unique
    amp = [[0.0] * n_unk for _ in range(n_unk)]
    phase = [[0.0] * n_unk for _ in range(n_unk)]
    for eq in equations:
        amp_cols = (eq.i, eq.j, n_core + eq.group)
        for col_a in amp_cols:
            for col_b in amp_cols:
                amp[col_a][col_b] += 1.0
        phase_terms = ((eq.i, 1.0), (eq.j, -1.0), (n_core + eq.group, 1.0))
        for col_a, sign_a in phase_terms:
            for col_b, sign_b in phase_terms:
                phase[col_a][col_b] += sign_a * sign_b
    amp_null = [1.0] * n_core + [-2.0] * n_unique
    xs = [coords[i][0] for i in range(n_core)]
    ys = [coords[i][1] for i in range(n_core)]
    overall = [1.0] * n_core + [0.0] * n_unique
    x_tilt = xs + [-group.dx_m for group in groups]
    y_tilt = ys + [-group.dy_m for group in groups]
    if n_eq != n_core * (n_core - 1) // 2:
        raise RuntimeError("core equation count is not N(N-1)/2")
    return CoreSystem(
        coords=coords,
        equations=tuple(equations),
        groups=tuple(groups),
        group_eqs=tuple(group_eqs),
        normal_amp=tuple(tuple(row) for row in amp),
        normal_phase=tuple(tuple(row) for row in phase),
        amp_null=tuple(amp_null),
        phase_nulls=(tuple(overall), tuple(x_tilt), tuple(y_tilt)),
    )


def _matmul(matrix: Sequence[Sequence[float]], vector: Sequence[float]) -> list[float]:
    return [sum(row[j] * vector[j] for j in range(len(vector))) for row in matrix]


def _dot(left: Sequence[float], right: Sequence[float]) -> float:
    return sum(a * b for a, b in zip(left, right))


def _norm(vector: Sequence[float]) -> float:
    return math.sqrt(_dot(vector, vector))


def jacobi_eigenvalues(matrix: Sequence[Sequence[float]], max_sweeps: int = 60) -> list[float]:
    """Eigenvalues of a real symmetric matrix by Jacobi rotations.

    Off-diagonal elements are annihilated in sweeps. The method does not use
    a singular-value routine. Tolerance is relative to the largest diagonal
    magnitude seen after the sweeps, applied by the caller.
    """
    n = len(matrix)
    if n == 0 or any(len(row) != n for row in matrix):
        raise ValueError("Jacobi input must be a square matrix")
    factors = [list(row) for row in matrix]
    for _sweep in range(max_sweeps):
        off = 0.0
        for i in range(n):
            for j in range(i + 1, n):
                off = max(off, abs(factors[i][j]))
        if off <= 1e-15:
            break
        for p in range(n):
            row_p = factors[p]
            for q in range(p + 1, n):
                apq = row_p[q]
                if abs(apq) <= 1e-15:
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
    return [factors[i][i] for i in range(n)]


def solve_normal(matrix: Sequence[Sequence[float]], rhs: Sequence[float]) -> tuple[list[float], int]:
    """Least-squares solution by Gaussian elimination with full pivoting.

    A pivot below PIVOT_REL times the largest initial entry is treated as a
    null direction. That free variable is set to 0. The returned vector is one
    particular solution. Degeneracy is removed later from the gain error.
    """
    n = len(rhs)
    if len(matrix) != n or any(len(row) != n for row in matrix):
        raise ValueError("normal matrix and right-hand side sizes differ")
    augmented = [list(matrix[i]) + [rhs[i]] for i in range(n)]
    column = list(range(n))
    scale = 0.0
    for i in range(n):
        for j in range(n):
            scale = max(scale, abs(augmented[i][j]))
    if scale == 0.0:
        raise ValueError("normal matrix is all zeros")
    tolerance = PIVOT_REL * scale
    rank = 0
    for k in range(n):
        pivot_i = k
        pivot_j = k
        best = 0.0
        for i in range(k, n):
            row = augmented[i]
            for j in range(k, n):
                value = abs(row[j])
                if value > best:
                    best = value
                    pivot_i = i
                    pivot_j = j
        if best <= tolerance:
            break
        if pivot_i != k:
            augmented[k], augmented[pivot_i] = augmented[pivot_i], augmented[k]
        if pivot_j != k:
            for i in range(n):
                row = augmented[i]
                row[k], row[pivot_j] = row[pivot_j], row[k]
            column[k], column[pivot_j] = column[pivot_j], column[k]
        pivot = augmented[k][k]
        row_k = augmented[k]
        inv = 1.0 / pivot
        for j in range(k, n + 1):
            row_k[j] *= inv
        for i in range(n):
            if i == k:
                continue
            factor = augmented[i][k]
            if factor == 0.0:
                continue
            row_i = augmented[i]
            for j in range(k, n + 1):
                row_i[j] -= factor * row_k[j]
        rank += 1
    solved = [0.0] * n
    for i in range(rank):
        solved[column[i]] = augmented[i][n]
    return solved, rank


def _gram_det(vectors: Sequence[Sequence[float]]) -> float:
    if len(vectors) == 1:
        return _dot(vectors[0], vectors[0])
    if len(vectors) != 3:
        raise ValueError("independence check expects 1 or 3 vectors")
    gram = [[_dot(vectors[i], vectors[j]) for j in range(3)] for i in range(3)]
    return (
        gram[0][0] * (gram[1][1] * gram[2][2] - gram[1][2] * gram[2][1])
        - gram[0][1] * (gram[1][0] * gram[2][2] - gram[1][2] * gram[2][0])
        + gram[0][2] * (gram[1][0] * gram[2][1] - gram[1][1] * gram[2][0])
    )


@dataclass(frozen=True)
class NullReport:
    name: str
    n_unknowns: int
    n_equations: int
    rank: int
    nullity: int
    eigenvalue_max: float
    eigenvalue_small: tuple[float, ...]
    residual: float
    independent: bool


def degeneracy_report(system: CoreSystem | None = None) -> tuple[NullReport, NullReport]:
    """Rank of the log-amplitude and phase normal matrices.

    The design does not depend on frequency. Dillon et al. 2020 count four
    real degeneracies per frequency and polarization for a planar array. This
    study solves one polarization, so the matrices are built once.
    """
    model = system if system is not None else build_core_system()
    reports: list[NullReport] = []
    specs = (
        ("log-amplitude", model.normal_amp, (model.amp_null,), 1),
        ("phase", model.normal_phase, model.phase_nulls, 3),
    )
    for name, normal, nulls, expected in specs:
        eigenvalues = jacobi_eigenvalues(normal)
        largest = max(abs(value) for value in eigenvalues)
        if largest <= 0.0:
            raise RuntimeError(f"{name} normal matrix has no positive scale")
        small = tuple(sorted(value for value in eigenvalues if abs(value) <= NULL_EIGEN_REL * largest))
        _solved, rank = solve_normal(normal, [0.0] * len(normal))
        residuals = []
        for vector in nulls:
            image = _matmul(normal, vector)
            residuals.append(_norm(image))
        residual = max(residuals)
        independent = _gram_det(nulls) > 0.0
        report = NullReport(
            name=name,
            n_unknowns=len(normal),
            n_equations=len(model.equations),
            rank=rank,
            nullity=len(small),
            eigenvalue_max=largest,
            eigenvalue_small=small,
            residual=residual,
            independent=independent,
        )
        if report.nullity != expected or report.rank != report.n_unknowns - expected:
            raise RuntimeError(f"{name} nullity is {report.nullity}, expected {expected}")
        if residual > 1e-6 or not independent:
            raise RuntimeError(f"{name} analytic null vectors failed the numerical check")
        reports.append(report)
    return reports[0], reports[1]


def make_rng(*parts: object) -> random.Random:
    """Deterministic generator. The mix uses only integer arithmetic."""
    seed = SEED & 0xFFFFFFFF
    for part in parts:
        for character in str(part):
            seed = (seed * 1315423911 + ord(character)) & 0xFFFFFFFF
        seed = (seed * 1315423911 + 0x9E3779B9) & 0xFFFFFFFF
    return random.Random(seed)


def sky_visibility(dx_m: float, dy_m: float, wavelength_m: float) -> complex:
    """Coherent sum of the fixed off-zenith point sources. Isotropic elements."""
    wave = _require_positive("wavelength_m", wavelength_m)
    _dx = _require_finite("dx_m", dx_m)
    _dy = _require_finite("dy_m", dy_m)
    k = 2.0 * math.pi / wave
    real = 0.0
    imag = 0.0
    for ell, em, flux in SKY_SOURCES:
        phase = -k * (_dx * ell + _dy * em)
        real += flux * math.cos(phase)
        imag += flux * math.sin(phase)
    return complex(real, imag)


def _draw_gains(rng: random.Random, n_ant: int) -> tuple[list[float], list[float], list[complex]]:
    eta = [rng.gauss(0.0, LOG_AMP_SIGMA_NEPER) for _ in range(n_ant)]
    phi = [rng.gauss(0.0, math.radians(PHASE_SIGMA_DEG)) for _ in range(n_ant)]
    gains = [
        complex(math.exp(eta[i]) * math.cos(phi[i]), math.exp(eta[i]) * math.sin(phi[i]))
        for i in range(n_ant)
    ]
    return eta, phi, gains


def _complex_unit(rng: random.Random) -> complex:
    return complex(rng.gauss(0.0, 1.0), rng.gauss(0.0, 1.0)) / math.sqrt(2.0)


def add_noise(visibility: complex, snr: float, rng: random.Random) -> complex:
    """Circular complex noise with E[|n|^2] = (|V| / snr)^2.

    SNR is the per-visibility amplitude ratio against the noiseless visibility.
    """
    ratio = _require_positive("snr", snr)
    sigma = abs(visibility) / ratio
    return visibility + sigma * _complex_unit(rng)


def _align_phases(phases: list[float], group_eqs: Sequence[Sequence[int]]) -> list[float]:
    """Put every baseline in a group on the same 2π branch as the reference.

    The reference is the first equation of the group, which is the lowest
    oriented antenna pair. Differences are wrapped into (-π, π]. The common
    group phase is kept, so the sky phase θ_α is not removed.
    """
    aligned = list(phases)
    for indexes in group_eqs:
        reference = aligned[indexes[0]]
        for index in indexes[1:]:
            delta = aligned[index] - reference
            delta = (delta + math.pi) % (2.0 * math.pi) - math.pi
            aligned[index] = reference + delta
    return aligned


def _project(error: list[float], basis: Sequence[Sequence[float]]) -> list[float]:
    """Component of `error` orthogonal to `basis`, after Gram-Schmidt."""
    orthogonal: list[list[float]] = []
    for vector in basis:
        work = list(vector)
        for axis in orthogonal:
            scale = _dot(work, axis)
            for index, component in enumerate(axis):
                work[index] -= scale * component
        length = _norm(work)
        if length < 1e-12:
            continue
        orthogonal.append([component / length for component in work])
    out = list(error)
    for axis in orthogonal:
        scale = _dot(out, axis)
        for index, component in enumerate(axis):
            out[index] -= scale * component
    return out


def antenna_bases(coords: Sequence[tuple[float, float]]) -> tuple[list[list[float]], list[list[float]]]:
    n_ant = len(coords)
    ones = [1.0] * n_ant
    xs = [coords[i][0] for i in range(n_ant)]
    ys = [coords[i][1] for i in range(n_ant)]
    return ([ones], [ones, xs, ys])


def solve_gains(
    system: CoreSystem,
    visibilities: Sequence[complex],
) -> tuple[list[float], list[float]]:
    """Log-amplitude and phase solutions, one particular gauge each."""
    if len(visibilities) != len(system.equations):
        raise ValueError("visibility count does not match the core equations")
    n_core = len(system.coords)
    n_unk = len(system.normal_amp)
    logs = []
    phases = []
    for visibility in visibilities:
        magnitude = abs(visibility)
        if magnitude == 0.0:
            raise ValueError("visibility amplitude is zero; log-amplitude is undefined")
        logs.append(math.log(magnitude))
        phases.append(math.atan2(visibility.imag, visibility.real))
    phases = _align_phases(phases, system.group_eqs)
    rhs_amp = [0.0] * n_unk
    rhs_phase = [0.0] * n_unk
    for eq, log_value, phase_value in zip(system.equations, logs, phases):
        rhs_amp[eq.i] += log_value
        rhs_amp[eq.j] += log_value
        rhs_amp[n_core + eq.group] += log_value
        rhs_phase[eq.i] += phase_value
        rhs_phase[eq.j] -= phase_value
        rhs_phase[n_core + eq.group] += phase_value
    eta, _rank_a = solve_normal(system.normal_amp, rhs_amp)
    phi, _rank_p = solve_normal(system.normal_phase, rhs_phase)
    return eta[:n_core], phi[:n_core]


def recovery_rms(
    eta_hat: Sequence[float],
    phi_hat: Sequence[float],
    eta_true: Sequence[float],
    phi_true: Sequence[float],
    coords: Sequence[tuple[float, float]],
) -> tuple[float, float]:
    """RMS of gain errors after removing the degeneracy subspace.

    Amplitude is reported in dB: (20 / ln(10)) times the RMS of the projected
    log-amplitude error, which is 20 log10 of the amplitude ratio. Phase is
    the RMS of the projected phase error, in degrees. Both averages are over
    the 24 core elements.
    """
    if not (len(eta_hat) == len(eta_true) == len(phi_hat) == len(phi_true) == len(coords)):
        raise ValueError("gain-error vectors must cover every core element")
    amp_basis, phase_basis = antenna_bases(coords)
    eta_error = _project([a - b for a, b in zip(eta_hat, eta_true)], amp_basis)
    phi_error = _project([a - b for a, b in zip(phi_hat, phi_true)], phase_basis)
    n_ant = len(coords)
    rms_neper = math.sqrt(sum(value * value for value in eta_error) / n_ant)
    rms_phase = math.sqrt(sum(value * value for value in phi_error) / n_ant)
    rms_db = rms_neper * 20.0 / math.log(10.0)
    return rms_db, math.degrees(rms_phase)


def _perturb(
    coords: Sequence[tuple[float, float]],
    sigma_m: float,
    rng: random.Random,
) -> tuple[tuple[float, float], ...]:
    sigma = _require_non_negative("sigma_m", sigma_m)
    if sigma == 0.0:
        return tuple(coords)
    return tuple((x + rng.gauss(0.0, sigma), y + rng.gauss(0.0, sigma)) for x, y in coords)


def synthesize_visibilities(
    system: CoreSystem,
    coords_true: Sequence[tuple[float, float]],
    gains: Sequence[complex],
    wavelength_m: float,
    snr: float | None,
    rng: random.Random | None,
) -> list[complex]:
    if len(coords_true) != len(system.coords) or len(gains) != len(system.coords):
        raise ValueError("true coordinates and gains must cover the core")
    if snr is not None and rng is None:
        raise ValueError("noise requires a generator")
    visibilities: list[complex] = []
    for eq in system.equations:
        dx = coords_true[eq.i][0] - coords_true[eq.j][0]
        dy = coords_true[eq.i][1] - coords_true[eq.j][1]
        model = gains[eq.i] * gains[eq.j].conjugate() * sky_visibility(dx, dy, wavelength_m)
        if snr is not None and rng is not None:
            model = add_noise(model, snr, rng)
        visibilities.append(model)
    return visibilities


def nonredundancy_phase_rms(
    system: CoreSystem,
    coords_true: Sequence[tuple[float, float]],
    wavelength_m: float,
) -> float:
    """RMS, in degrees, of sky-phase scatter inside nominal redundant groups."""
    phases = []
    for eq in system.equations:
        dx = coords_true[eq.i][0] - coords_true[eq.j][0]
        dy = coords_true[eq.i][1] - coords_true[eq.j][1]
        visibility = sky_visibility(dx, dy, wavelength_m)
        phases.append(math.atan2(visibility.imag, visibility.real))
    total = 0.0
    count = 0
    for indexes in system.group_eqs:
        real = sum(math.cos(phases[index]) for index in indexes)
        imag = sum(math.sin(phases[index]) for index in indexes)
        if real == 0.0 and imag == 0.0:
            raise ValueError("a redundant group has an undefined mean phase")
        mean = math.atan2(imag, real)
        for index in indexes:
            delta = phases[index] - mean
            delta = (delta + math.pi) % (2.0 * math.pi) - math.pi
            total += delta * delta
            count += 1
    if count == 0:
        raise ValueError("no baselines are available for the non-redundancy RMS")
    return math.degrees(math.sqrt(total / count))


def phase_error_scale_deg(sigma_m: float, wavelength_m: float) -> float:
    """2π σ √2 / λ, in degrees.

    Each antenna coordinate has standard deviation σ. One baseline coordinate
    is the difference of two antennas, so its standard deviation is σ √2.
    The phase scale is that length times 2π / λ.
    """
    sigma = _require_non_negative("sigma_m", sigma_m)
    wave = _require_positive("wavelength_m", wavelength_m)
    return math.degrees(2.0 * math.pi * sigma * math.sqrt(2.0) / wave)


@dataclass(frozen=True)
class RecoveryRow:
    frequency_hz: float
    snr: float | None
    sigma_m: float
    rms_amp_db: float
    rms_phase_deg: float
    phase_scale_deg: float
    nonredundancy_deg: float


def _mean_recovery(
    system: CoreSystem,
    frequency_hz: float,
    snr: float | None,
    sigma_m: float,
    realizations: int,
) -> RecoveryRow:
    n_real = _require_positive_int("realizations", realizations)
    frequency = _require_positive("frequency_hz", frequency_hz)
    sigma = _require_non_negative("sigma_m", sigma_m)
    if snr is not None:
        _require_positive("snr", snr)
    wavelength = C_M_S / frequency
    amp = 0.0
    phase = 0.0
    scatter = 0.0
    tag_snr = "inf" if snr is None else f"{snr:.6f}"
    for index in range(n_real):
        rng_gains = make_rng("gains", index)
        rng_noise = make_rng("noise", index, f"{frequency:.6f}", tag_snr)
        rng_position = make_rng("position", index, f"{sigma:.6f}", f"{frequency:.6f}")
        eta, phi, gains = _draw_gains(rng_gains, len(system.coords))
        coords = _perturb(system.coords, sigma, rng_position)
        visibilities = synthesize_visibilities(system, coords, gains, wavelength, snr, rng_noise)
        eta_hat, phi_hat = solve_gains(system, visibilities)
        rms_db, rms_deg = recovery_rms(eta_hat, phi_hat, eta, phi, system.coords)
        amp += rms_db
        phase += rms_deg
        scatter += nonredundancy_phase_rms(system, coords, wavelength)
    return RecoveryRow(
        frequency_hz=frequency,
        snr=snr,
        sigma_m=sigma,
        rms_amp_db=amp / n_real,
        rms_phase_deg=phase / n_real,
        phase_scale_deg=phase_error_scale_deg(sigma, wavelength),
        nonredundancy_deg=scatter / n_real,
    )


def snr_rows(system: CoreSystem | None = None) -> tuple[RecoveryRow, ...]:
    model = system if system is not None else build_core_system()
    return tuple(
        _mean_recovery(model, SNR_FREQUENCY_HZ, snr, 0.0, N_REALIZATIONS) for snr in SNR_VALUES
    )


def position_rows(system: CoreSystem | None = None) -> tuple[RecoveryRow, ...]:
    model = system if system is not None else build_core_system()
    rows: list[RecoveryRow] = []
    for frequency in POSITION_FREQUENCIES_HZ:
        for sigma in POSITION_SIGMA_M:
            rows.append(_mean_recovery(model, frequency, None, sigma, N_REALIZATIONS))
            rows.append(_mean_recovery(model, frequency, POSITION_NOISE_SNR, sigma, N_REALIZATIONS))
    return tuple(rows)


def noiseless_recovery(system: CoreSystem | None = None) -> RecoveryRow:
    """One noiseless, unperturbed realization. Used as the exact-recovery check."""
    model = system if system is not None else build_core_system()
    return _mean_recovery(model, SNR_FREQUENCY_HZ, None, 0.0, 1)


def linear_array_sum(n_ant: int, spacing_m: float, coord: float, wavelength_m: float) -> float:
    """Real sum of a centered linear array, sin(n β/2) / sin(β/2)."""
    count = _require_positive_int("n_ant", n_ant)
    spacing = _require_positive("spacing_m", spacing_m)
    wave = _require_positive("wavelength_m", wavelength_m)
    beta = 2.0 * math.pi * spacing * coord / wave
    half = 0.5 * beta
    sine = math.sin(half)
    if abs(sine) < 1e-12:
        turn = beta / (2.0 * math.pi)
        nearest = round(turn)
        if abs(turn - nearest) < 1e-8:
            sign = 1.0 if (nearest * (count - 1)) % 2 == 0 else -1.0
            return sign * float(count)
    return math.sin(count * half) / sine


def natural_psf(
    ell: float,
    em: float,
    wavelength_m: float,
    core: Sequence[tuple[float, float]],
    halo: Sequence[tuple[float, float]],
    include_halo: bool,
) -> float:
    """(|A|^2 - N) / (N (N - 1)), the natural-weight cosine sum.

    A is the sum of zenith-phased element phasors. For equal baseline weights
    this equals the normalized sum of cos(2π (u l + v m)) over unordered pairs.
    """
    layout = p32_configuration()
    wave = _require_positive("wavelength_m", wavelength_m)
    sx = linear_array_sum(layout.nx, SPACING_M, ell, wave)
    sy = linear_array_sum(layout.ny, SPACING_M, em, wave)
    real = sx * sy
    imag = 0.0
    n_ant = len(core)
    if include_halo:
        k = 2.0 * math.pi / wave
        for x, y in halo:
            phase = k * (x * ell + y * em)
            real += math.cos(phase)
            imag += math.sin(phase)
        n_ant += len(halo)
    if n_ant < 2:
        raise ValueError("the natural PSF needs at least two elements")
    power = real * real + imag * imag
    return (power - n_ant) / (n_ant * (n_ant - 1))


def cosine_psf(
    ell: float,
    em: float,
    wavelength_m: float,
    terms: Sequence[tuple[float, float, float]],
) -> float:
    """Normalized sum of w cos(2π (dx l + dy m) / λ). Equals 1 at the origin."""
    wave = _require_positive("wavelength_m", wavelength_m)
    if len(terms) == 0:
        raise ValueError("the cosine PSF needs at least one baseline term")
    k = 2.0 * math.pi / wave
    acc = 0.0
    weight = 0.0
    for dx, dy, term_weight in terms:
        acc += term_weight * math.cos(k * (dx * ell + dy * em))
        weight += term_weight
    if weight == 0.0:
        raise ValueError("PSF weights sum to zero")
    return acc / weight


def uniform_terms(geometry: Geometry, system: CoreSystem) -> tuple[tuple[float, float, float], ...]:
    """Core groups have total weight 1. Each unordered halo baseline has weight 1.

    Baselines that are geometric negatives share a cosine. Their weights add.
    That addition is an evaluation identity, not a change in the definition:
    b and -b of two different halo pairs each still contribute weight 1.
    """
    layout = p32_configuration()
    core = system.coords
    halo = halo_coordinates(layout.n_halo, layout.halo_radius_m)
    weights: dict[tuple[int, int], list[float]] = {}
    for group in system.groups:
        key = baseline_key(group.dx_m, group.dy_m)
        bucket = weights.setdefault(key, [group.dx_m, group.dy_m, 0.0])
        bucket[2] += 1.0
    for i, (cx, cy) in enumerate(core):
        for hx, hy in halo:
            dx, dy = canonical_offset(cx - hx, cy - hy)
            key = baseline_key(dx, dy)
            bucket = weights.setdefault(key, [dx, dy, 0.0])
            bucket[2] += 1.0
    for a, (x1, y1) in enumerate(halo):
        for x2, y2 in halo[a + 1 :]:
            dx, dy = canonical_offset(x1 - x2, y1 - y2)
            key = baseline_key(dx, dy)
            bucket = weights.setdefault(key, [dx, dy, 0.0])
            bucket[2] += 1.0
    if len(weights) == 0:
        raise RuntimeError("uniform weighting produced no terms")
    core_weight = sum(group.count and 1.0 for group in system.groups)
    if abs(core_weight - geometry.n_unique_core) > 0.0:
        raise RuntimeError("core uniform weights do not match the group count")
    total = sum(bucket[2] for bucket in weights.values())
    expected = float(geometry.n_unique_core + geometry.n_core_halo + geometry.n_halo_halo)
    if abs(total - expected) > 1e-6:
        raise RuntimeError("uniform weights do not sum to U + halo baselines")
    terms = tuple((bucket[0], bucket[1], bucket[2]) for bucket in weights.values())
    return tuple(sorted(terms, key=lambda item: (item[0], item[1], item[2])))


def gaussian_taper(length_m: float, b_max_m: float) -> float:
    """Optional weight exp(-|b|^2 / (2 σ^2)) with σ = 0.5 b_max.

    The reported beams do not apply this factor. It is defined so the taper
    is not an undefined option.
    """
    length = _require_non_negative("length_m", length_m)
    baseline = _require_positive("b_max_m", b_max_m)
    sigma = TAPER_SIGMA_OVER_BMAX * baseline
    return math.exp(-0.5 * (length / sigma) ** 2)


def _assert_zenith(value: float, label: str) -> None:
    if abs(value - 1.0) > 1e-9:
        raise RuntimeError(f"{label} PSF at zenith is {value}, not 1")


@dataclass(frozen=True)
class BeamCase:
    subset: str
    weighting: str
    b_max_m: float
    include_halo: bool
    terms: tuple[tuple[float, float, float], ...]


def beam_cases(geometry: Geometry, system: CoreSystem) -> tuple[BeamCase, ...]:
    layout = p32_configuration()
    core = system.coords
    halo = halo_coordinates(layout.n_halo, layout.halo_radius_m)
    core_terms: dict[tuple[int, int], list[float]] = {}
    for a, (x1, y1) in enumerate(core):
        for x2, y2 in core[a + 1 :]:
            dx, dy = canonical_offset(x1 - x2, y1 - y2)
            key = baseline_key(dx, dy)
            bucket = core_terms.setdefault(key, [dx, dy, 0.0])
            bucket[2] += 1.0
    full_terms = uniform_terms(geometry, system)
    # Natural cosine terms are the same directions with the raw baseline counts.
    # The fast natural evaluator uses the array factor. These terms are the check.
    natural_core = tuple(sorted(
        ((bucket[0], bucket[1], bucket[2]) for bucket in core_terms.values()),
        key=lambda item: (item[0], item[1]),
    ))
    return (
        BeamCase("core", "natural", geometry.b_max_core_m, False, natural_core),
        BeamCase("core", "uniform", geometry.b_max_core_m, False, tuple(
            (group.dx_m, group.dy_m, 1.0) for group in system.groups
        )),
        BeamCase("full", "natural", geometry.b_max_full_m, True, ()),
        BeamCase("full", "uniform", geometry.b_max_full_m, True, full_terms),
    )


def psf_value(case: BeamCase, ell: float, em: float, wavelength_m: float) -> float:
    if case.weighting == "natural":
        layout = p32_configuration()
        core = grid_coordinates(layout.nx, layout.ny, SPACING_M)
        halo = halo_coordinates(layout.n_halo, layout.halo_radius_m)
        return natural_psf(ell, em, wavelength_m, core, halo, case.include_halo)
    if case.weighting == "uniform":
        return cosine_psf(ell, em, wavelength_m, case.terms)
    raise ValueError("weighting must be natural or uniform")


def _half_power(eval_psf: _PsfFn, axis: str, wavelength_m: float, b_max_m: float) -> tuple[float, float]:
    step = wavelength_m / (256.0 * b_max_m)

    def value(offset: float) -> float:
        if axis == "l":
            return eval_psf(offset, 0.0)
        if axis == "m":
            return eval_psf(0.0, offset)
        raise ValueError("axis must be l or m")

    zenith = value(0.0)
    _assert_zenith(zenith, axis)
    lo = 0.0
    hi = None
    offset = step
    while offset <= 1.0:
        if value(offset) <= 0.5:
            hi = offset
            lo = offset - step
            break
        offset += step
    if hi is None:
        raise ValueError("half-power crossing is outside the visible hemisphere")
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if value(mid) > 0.5:
            lo = mid
        else:
            hi = mid
    half = 0.5 * (lo + hi)
    other = value(-half)
    if abs(other - 0.5) > 1e-4:
        raise RuntimeError("the half-power cut is not symmetric")
    return half, math.degrees(2.0 * math.asin(half))


def _first_null(eval_psf: _PsfFn, phi: float, step: float) -> float | None:
    cosine = math.cos(phi)
    sine = math.sin(phi)
    previous_r = 0.0
    previous = eval_psf(0.0, 0.0)
    fell = False
    radius = step
    while radius <= 1.0:
        current = eval_psf(radius * cosine, radius * sine)
        if current < 0.5:
            fell = True
        if fell and current > previous + 1e-7:
            lo = previous_r
            hi = radius
            for _ in range(40):
                left = (2.0 * lo + hi) / 3.0
                right = (lo + 2.0 * hi) / 3.0
                if eval_psf(left * cosine, left * sine) < eval_psf(right * cosine, right * sine):
                    hi = right
                else:
                    lo = left
            return 0.5 * (lo + hi)
        previous = current
        previous_r = radius
        radius += step
    return None


def _null_table(eval_psf: _PsfFn, step: float) -> list[float | None]:
    table: list[float | None] = []
    for degree in range(0, 91):
        table.append(_first_null(eval_psf, math.radians(degree), step))
    return table


def _null_radius(table: Sequence[float | None], phi: float) -> float | None:
    degree = math.degrees(phi)
    if degree < 0.0:
        degree = -degree
    if degree > 90.0:
        degree = 180.0 - degree
    if degree < 0.0:
        degree = 0.0
    if degree >= 90.0:
        return table[90]
    index = int(math.floor(degree))
    frac = degree - index
    left = table[index]
    right = table[index + 1]
    if left is None or right is None:
        return None
    return (1.0 - frac) * left + frac * right


def _outside_main(table: Sequence[float | None], ell: float, em: float) -> bool:
    radius = math.hypot(ell, em)
    if radius == 0.0:
        return False
    limit = _null_radius(table, math.atan2(em, ell))
    if limit is None:
        return False
    return radius > limit


def _polish(
    score_fn: _PsfFn,
    outside_fn: _PsfFn,
    ell: float,
    em: float,
    step: float,
) -> tuple[float, float, float]:
    best = score_fn(ell, em)
    current_l = ell
    current_m = em
    for _ in range(30):
        improved = False
        for dl, dm in ((step, 0.0), (-step, 0.0), (0.0, step), (0.0, -step)):
            trial_l = current_l + dl
            trial_m = current_m + dm
            if trial_l < 0.0 or trial_m < 0.0:
                continue
            if trial_l * trial_l + trial_m * trial_m > 1.0:
                continue
            if outside_fn(trial_l, trial_m) < 0.5:
                continue
            trial = score_fn(trial_l, trial_m)
            # Ignore 1e-7 gains. They are rounding, not a higher sidelobe.
            if trial > best + 1.0e-7:
                best = trial
                current_l = trial_l
                current_m = trial_m
                improved = True
        if not improved:
            step *= 0.5
            if step < 1e-8:
                break
    return current_l, current_m, best


def _direct_abs(case: BeamCase, wavelength_m: float) -> _PsfFn:
    def score(ell: float, em: float) -> float:
        return abs(psf_value(case, ell, em, wavelength_m))

    return score


def _grating_seeds(wavelength_m: float) -> tuple[tuple[float, float], ...]:
    """Core grating replicas (n λ/s, p λ/s) inside the visible quadrant.

    Every core baseline is an integer number of 17 m spacings, so the core PSF
    is exactly 1 at each of these points. They are search seeds. The reported
    location is still the maximum, with ties broken by larger l, then larger m.
    """
    ratio = wavelength_m / SPACING_M
    if ratio >= 1.0:
        return ()
    n_max = int(math.floor(1.0 / ratio + 1e-12)) + 1
    seeds: list[tuple[float, float]] = []
    for nx in range(n_max + 1):
        for ny in range(n_max + 1):
            if nx == 0 and ny == 0:
                continue
            ell = nx * ratio
            em = ny * ratio
            if ell * ell + em * em <= 1.0 + 1e-12:
                seeds.append((ell, em))
    return tuple(seeds)


def peak_sidelobe(case: BeamCase, wavelength_m: float) -> tuple[float, float, float, float]:
    """Maximum |PSF| outside the first radial minimum, in the l >= 0, m >= 0 quadrant.

    The layout is symmetric under reflection through both axes, so the other
    quadrants repeat this peak. The main lobe is the interior of the first
    radial minimum found after the cut has fallen below half power. The search
    grid uses step λ / (8 b_max) for natural weighting. Uniform weighting uses
    a coarse step λ / (6 b_max) and then local polishing. The value that is
    returned is recomputed from the direct PSF, not from the running recurrence.
    """
    wave = _require_positive("wavelength_m", wavelength_m)
    baseline = _require_positive("b_max_m", case.b_max_m)
    if case.weighting == "natural":
        divisor = NATURAL_STEP_DIVISOR
    elif case.weighting == "uniform":
        divisor = UNIFORM_STEP_DIVISOR
    else:
        raise ValueError("weighting must be natural or uniform")
    step = wave / (divisor * baseline)
    null_step = wave / (128.0 * baseline)

    def eval_psf(ell: float, em: float) -> float:
        return psf_value(case, ell, em, wave)

    _assert_zenith(eval_psf(0.0, 0.0), f"{case.subset} {case.weighting}")
    nulls = _null_table(eval_psf, null_step)

    def outside_flag(ell: float, em: float) -> float:
        return 1.0 if _outside_main(nulls, ell, em) else 0.0

    n_axis = int(math.floor(1.0 / step)) + 1
    values = array("d", [0.0]) * (n_axis * n_axis)
    valid = array("b", [0]) * (n_axis * n_axis)
    _fill_beam(case, wave, step, n_axis, values, valid)
    _check_grid_samples(case, wave, step, n_axis, values, valid)
    candidates: list[tuple[float, float, float]] = []
    best_coarse = -1.0
    best_coarse_l = 0.0
    best_coarse_m = 0.0
    for iy in range(n_axis):
        em = iy * step
        for ix in range(n_axis):
            ell = ix * step
            index = iy * n_axis + ix
            if not valid[index]:
                continue
            if outside_flag(ell, em) < 0.5:
                continue
            magnitude = abs(values[index])
            if magnitude > best_coarse:
                best_coarse = magnitude
                best_coarse_l = ell
                best_coarse_m = em
            if not _is_local_max(values, valid, n_axis, ix, iy):
                continue
            candidates.append((magnitude, ell, em))
    if best_coarse < 0.0:
        raise RuntimeError("no sidelobe sample lies outside the main lobe")
    threshold = best_coarse * 10.0 ** (-2.0 / 20.0)
    selected = [item for item in candidates if item[0] >= threshold]
    selected.sort(reverse=True)
    selected = selected[:200]
    selected.append((best_coarse, best_coarse_l, best_coarse_m))
    for ell, em in _grating_seeds(wave):
        if outside_flag(ell, em) < 0.5:
            continue
        selected.append((abs(eval_psf(ell, em)), ell, em))
    score = _direct_abs(case, wave)
    best_l = 0.0
    best_m = 0.0
    best_value = -1.0
    for _magnitude, ell, em in selected:
        polished_l, polished_m, polished = _polish(score, outside_flag, ell, em, step / 8.0)
        if polished > best_value + 1e-12 or (
            abs(polished - best_value) <= 1e-12 and (polished_l, polished_m) > (best_l, best_m)
        ):
            best_value = polished
            best_l = polished_l
            best_m = polished_m
    for axis_value in _axis_sidelobe_peaks(eval_psf, nulls, wave, baseline):
        if axis_value[0] > best_value + 1.0e-7 or (
            axis_value[0] >= best_value - 1.0e-7
            and (axis_value[1], axis_value[2]) > (best_l, best_m)
        ):
            best_l, best_m, best_value = axis_value[1], axis_value[2], axis_value[0]
    # A regular-core grating replica is analytically 1. Numerical neighbors can
    # sit 1e-8 above that. When the peak is that unit lobe, report the replica
    # with the largest (l, m) rather than the rounding bump.
    if best_value >= 1.0 - 1.0e-6:
        unit_seeds = []
        for ell, em in _grating_seeds(wave):
            if outside_flag(ell, em) < 0.5:
                continue
            value = abs(eval_psf(ell, em))
            if value >= 1.0 - 1.0e-6:
                unit_seeds.append((ell, em, value))
        if unit_seeds:
            best_l, best_m, best_value = max(unit_seeds, key=lambda item: (item[0], item[1]))
    if best_value < 0.0 or not _outside_main(nulls, best_l, best_m):
        raise RuntimeError("the sidelobe peak is not outside the main lobe")
    direct = score(best_l, best_m)
    return direct, 20.0 * math.log10(direct), best_l, best_m


def _axis_sidelobe_peaks(
    eval_psf: _PsfFn,
    nulls: Sequence[float | None],
    wavelength_m: float,
    b_max_m: float,
) -> list[tuple[float, float, float]]:
    step = wavelength_m / (64.0 * b_max_m)
    found: list[tuple[float, float, float]] = []
    for axis in ("l", "m"):
        best = -1.0
        best_l = 0.0
        best_m = 0.0
        offset = step
        while offset <= 1.0:
            ell = offset if axis == "l" else 0.0
            em = 0.0 if axis == "l" else offset
            if _outside_main(nulls, ell, em):
                magnitude = abs(eval_psf(ell, em))
                if magnitude > best:
                    best = magnitude
                    best_l = ell
                    best_m = em
            offset += step
        if best >= 0.0:
            found.append((best, best_l, best_m))
    return found


def _check_grid_samples(
    case: BeamCase,
    wavelength_m: float,
    step: float,
    n_axis: int,
    values: array,
    valid: array,
) -> None:
    """The recurrence must match the direct PSF at a few fixed samples."""
    for ix, iy in ((0, 0), (n_axis // 5, n_axis // 7), (n_axis // 3, n_axis // 3)):
        if ix >= n_axis or iy >= n_axis or not valid[iy * n_axis + ix]:
            continue
        ell = ix * step
        em = iy * step
        direct = psf_value(case, ell, em, wavelength_m)
        if abs(values[iy * n_axis + ix] - direct) > 1e-6:
            raise RuntimeError(
                f"PSF grid disagrees with the direct sum at ({ell}, {em}) for "
                f"{case.subset} {case.weighting}"
            )


def _is_local_max(values: array, valid: array, n_axis: int, ix: int, iy: int) -> bool:
    center = abs(values[iy * n_axis + ix])
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dx == 0 and dy == 0:
                continue
            nx = ix + dx
            ny = iy + dy
            if nx < 0 or ny < 0 or nx >= n_axis or ny >= n_axis:
                continue
            index = ny * n_axis + nx
            if valid[index] and abs(values[index]) > center:
                return False
    return True


def _fill_beam(
    case: BeamCase,
    wavelength_m: float,
    step: float,
    n_axis: int,
    values: array,
    valid: array,
) -> None:
    if case.weighting == "natural":
        _fill_natural(case.include_halo, wavelength_m, step, n_axis, values, valid)
        return
    _fill_uniform(case.terms, wavelength_m, step, n_axis, values, valid)


def _fill_natural(
    include_halo: bool,
    wavelength_m: float,
    step: float,
    n_axis: int,
    values: array,
    valid: array,
) -> None:
    layout = p32_configuration()
    halo = halo_coordinates(layout.n_halo, layout.halo_radius_m) if include_halo else ()
    n_ant = layout.nx * layout.ny + len(halo)
    denom = float(n_ant * (n_ant - 1))
    k = 2.0 * math.pi / wavelength_m
    rotations = []
    for x, _y in halo:
        dphi = k * x * step
        rotations.append((math.cos(dphi), math.sin(dphi)))
    for iy in range(n_axis):
        em = iy * step
        sy = linear_array_sum(layout.ny, SPACING_M, em, wavelength_m)
        phasors = []
        for index, (_x, y) in enumerate(halo):
            phase = k * y * em
            phasors.append([math.cos(phase), math.sin(phase)])
        base = iy * n_axis
        for ix in range(n_axis):
            ell = ix * step
            inside = ell * ell + em * em <= 1.0 + 1e-12
            sx = linear_array_sum(layout.nx, SPACING_M, ell, wavelength_m)
            real = sx * sy
            imag = 0.0
            for index, (cre, cim) in enumerate(phasors):
                real += cre
                imag += cim
                cd, sd = rotations[index]
                phasors[index][0] = cre * cd - cim * sd
                phasors[index][1] = cim * cd + cre * sd
            if inside:
                values[base + ix] = (real * real + imag * imag - n_ant) / denom
                valid[base + ix] = 1
            if ix % 32 == 31 and halo:
                ell_next = (ix + 1) * step
                for index, (x, y) in enumerate(halo):
                    phase = k * (x * ell_next + y * em)
                    phasors[index][0] = math.cos(phase)
                    phasors[index][1] = math.sin(phase)


def _fill_uniform(
    terms: Sequence[tuple[float, float, float]],
    wavelength_m: float,
    step: float,
    n_axis: int,
    values: array,
    valid: array,
) -> None:
    k = 2.0 * math.pi / wavelength_m
    dxs = [term[0] for term in terms]
    dys = [term[1] for term in terms]
    weights = [term[2] for term in terms]
    n_terms = len(terms)
    weight_sum = sum(weights)
    if weight_sum == 0.0:
        raise RuntimeError("uniform weights sum to zero")
    inv = 1.0 / weight_sum
    cos_d = []
    sin_d = []
    for dx in dxs:
        dphi = k * dx * step
        cos_d.append(math.cos(dphi))
        sin_d.append(math.sin(dphi))
    for iy in range(n_axis):
        em = iy * step
        cos_v = []
        sin_v = []
        for dx, dy in zip(dxs, dys):
            phase = k * dy * em
            cos_v.append(math.cos(phase))
            sin_v.append(math.sin(phase))
        base = iy * n_axis
        for ix in range(n_axis):
            ell = ix * step
            acc = 0.0
            for t in range(n_terms):
                acc += weights[t] * cos_v[t]
                cre = cos_v[t]
                cim = sin_v[t]
                cd = cos_d[t]
                sd = sin_d[t]
                cos_v[t] = cre * cd - cim * sd
                sin_v[t] = cim * cd + cre * sd
            if ell * ell + em * em <= 1.0 + 1e-12:
                values[base + ix] = acc * inv
                valid[base + ix] = 1
            if ix % 32 == 31:
                ell_next = (ix + 1) * step
                for t in range(n_terms):
                    phase = k * (dxs[t] * ell_next + dys[t] * em)
                    cos_v[t] = math.cos(phase)
                    sin_v[t] = math.sin(phase)


@dataclass(frozen=True)
class PsfRow:
    frequency_hz: float
    subset: str
    weighting: str
    l_half: float
    m_half: float
    fwhm_l_deg: float
    fwhm_m_deg: float
    sidelobe_abs: float
    sidelobe_db: float
    sidelobe_l: float
    sidelobe_m: float


def evaluate_psf_row(case: BeamCase, frequency_hz: float) -> PsfRow:
    frequency = _require_positive("frequency_hz", frequency_hz)
    wavelength = C_M_S / frequency

    def eval_psf(ell: float, em: float) -> float:
        return psf_value(case, ell, em, wavelength)

    l_half, fwhm_l = _half_power(eval_psf, "l", wavelength, case.b_max_m)
    m_half, fwhm_m = _half_power(eval_psf, "m", wavelength, case.b_max_m)
    magnitude, decibel, ell, em = peak_sidelobe(case, wavelength)
    return PsfRow(
        frequency_hz=frequency,
        subset=case.subset,
        weighting=case.weighting,
        l_half=l_half,
        m_half=m_half,
        fwhm_l_deg=fwhm_l,
        fwhm_m_deg=fwhm_m,
        sidelobe_abs=magnitude,
        sidelobe_db=decibel,
        sidelobe_l=ell,
        sidelobe_m=em,
    )


def grating_onset_hz() -> float:
    """c / s. The first core grating condition is λ = s."""
    return C_M_S / _require_positive("spacing_m", SPACING_M)


@dataclass(frozen=True)
class GratingRow:
    frequency_hz: float
    wavelength_m: float
    lambda_over_s: float
    inside: bool


def grating_rows() -> tuple[GratingRow, ...]:
    spacing = _require_positive("spacing_m", SPACING_M)
    rows = []
    for frequency in study_frequencies_hz():
        wavelength = C_M_S / frequency
        ratio = wavelength / spacing
        rows.append(GratingRow(frequency, wavelength, ratio, ratio < 1.0))
    return tuple(rows)


def averaged_phasor(end_phase_rad: float) -> complex:
    """Average of exp(i φ t / τ) over the window. Magnitude is |sinc(φ/2)|.

    sinc(x) = sin(x) / x. A negative sinc is kept in the complex value so the
    phase is the argument of exp(i φ/2) sinc(φ/2). The reported coherence uses
    the absolute value, and the reported residual phase is φ/2.
    """
    phase = _require_finite("end_phase_rad", end_phase_rad)
    half = 0.5 * phase
    if half == 0.0:
        return 1.0 + 0.0j
    return complex(math.cos(half), math.sin(half)) * (math.sin(half) / half)


def solve_halo_gain(
    visibilities: Sequence[complex],
    core_gains: Sequence[complex],
    model_vis: Sequence[complex],
) -> complex:
    """g_h = sum V_hc g_c y_hc* / sum |g_c y_hc|^2.

    The ordering is the core-halo visibility V_hc = g_h conj(g_c) y_hc.
    """
    if not visibilities or len(visibilities) != len(core_gains) or len(visibilities) != len(model_vis):
        raise ValueError("halo tie-in inputs must be non-empty and the same length")
    numerator = 0.0j
    denominator = 0.0
    for visibility, gain, model in zip(visibilities, core_gains, model_vis):
        numerator += visibility * gain * model.conjugate()
        denominator += abs(gain * model) ** 2
    if denominator == 0.0:
        raise ValueError("halo tie-in denominator is zero")
    return numerator / denominator


@dataclass(frozen=True)
class HaloTie:
    max_fractional_amp: float
    max_phase_error_deg: float


@dataclass(frozen=True)
class ClockRow:
    frequency_hz: float
    tau_s: float
    end_phase_deg: float
    coherence: float
    coherence_loss: float
    residual_phase_deg: float
    recovered_amp_ratio: float
    recovered_phase_deg: float


def halo_tie_in(system: CoreSystem | None = None) -> HaloTie:
    """Noiseless core-halo tie-in with known core gains and the sky model."""
    validate_sources(SKY_SOURCES)
    model = system if system is not None else build_core_system()
    layout = p32_configuration()
    halo = halo_coordinates(layout.n_halo, layout.halo_radius_m)
    wavelength = C_M_S / SNR_FREQUENCY_HZ
    rng = make_rng("halo-tie")
    _eta, _phi, core_gains = _draw_gains(rng, len(model.coords))
    _eta_h, _phi_h, halo_gains = _draw_gains(rng, len(halo))
    worst_amp = 0.0
    worst_phase = 0.0
    for h_index, gain_h in enumerate(halo_gains):
        visibilities = []
        models = []
        for c_index, core_gain in enumerate(core_gains):
            dx = halo[h_index][0] - model.coords[c_index][0]
            dy = halo[h_index][1] - model.coords[c_index][1]
            sky = sky_visibility(dx, dy, wavelength)
            # V_hc uses the halo as antenna i and the core as antenna j.
            visibilities.append(gain_h * core_gain.conjugate() * sky)
            models.append(sky)
        recovered = solve_halo_gain(visibilities, core_gains, models)
        if abs(gain_h) == 0.0:
            raise RuntimeError("drawn halo gain is zero")
        ratio = abs(recovered) / abs(gain_h)
        worst_amp = max(worst_amp, abs(ratio - 1.0))
        delta = math.atan2(recovered.imag, recovered.real) - math.atan2(gain_h.imag, gain_h.real)
        delta = (delta + math.pi) % (2.0 * math.pi) - math.pi
        worst_phase = max(worst_phase, abs(math.degrees(delta)))
    return HaloTie(worst_amp, worst_phase)


def clock_rows() -> tuple[ClockRow, ...]:
    """First-order constant fractional offset, averaged over the window.

    The same phasor is applied to every core-halo visibility of one halo
    element. This is not a Monte Carlo of a stochastic clock. The DEC-006
    model used here is a constant σ_y.
    """
    validate_sources(SKY_SOURCES)
    layout = p32_configuration()
    core = grid_coordinates(layout.nx, layout.ny, SPACING_M)
    halo = halo_coordinates(layout.n_halo, layout.halo_radius_m)
    rng = make_rng("clock-tie")
    _eta, _phi, core_gains = _draw_gains(rng, len(core))
    _eta_h, _phi_h, halo_gains = _draw_gains(rng, len(halo))
    rows: list[ClockRow] = []
    for frequency in clock_frequencies_hz():
        wavelength = C_M_S / frequency
        for tau in clock_windows_s():
            end = phase_drift_rad(tau, frequency, ALLAN_DEVIATION)
            phasor = averaged_phasor(end)
            coherence = abs(phasor)
            # Recover one halo element. Every element sees the same phasor.
            h_index = 0
            gain_h = halo_gains[h_index]
            visibilities = []
            models = []
            for c_index, core_gain in enumerate(core_gains):
                dx = halo[h_index][0] - core[c_index][0]
                dy = halo[h_index][1] - core[c_index][1]
                sky = sky_visibility(dx, dy, wavelength)
                visibilities.append(gain_h * core_gain.conjugate() * sky * phasor)
                models.append(sky)
            recovered = solve_halo_gain(visibilities, core_gains, models)
            ratio = abs(recovered) / abs(gain_h)
            pred = math.atan2(phasor.imag, phasor.real)
            got = math.atan2(recovered.imag, recovered.real) - math.atan2(gain_h.imag, gain_h.real)
            got = (got + math.pi) % (2.0 * math.pi) - math.pi
            # The reported residual is φ/2, not the wrapped argument.
            rows.append(
                ClockRow(
                    frequency_hz=frequency,
                    tau_s=tau,
                    end_phase_deg=math.degrees(end),
                    coherence=coherence,
                    coherence_loss=1.0 - coherence,
                    residual_phase_deg=math.degrees(0.5 * end),
                    recovered_amp_ratio=ratio,
                    recovered_phase_deg=math.degrees(got),
                )
            )
            if abs(ratio - coherence) > 1e-6:
                raise RuntimeError("clocked halo amplitude does not match |sinc|")
            if abs(got - pred) > 1e-6:
                raise RuntimeError("clocked halo phase does not match the phasor argument")
    return tuple(rows)


@dataclass(frozen=True)
class Compute:
    n_baselines: int
    correlator_mbit_s: float
    voltage_element_mbit_s: float
    voltage_halo_mbit_s: float
    channel_hz: float
    cmac_per_s: float
    dump_s: float
    tau_limit_s: float
    dex_recal_s: float
    phase_dump_deg: float
    phase_limit_deg: float
    phase_dex_deg: float
    jitter_deg: float


def compute_summary(geometry: Geometry) -> Compute:
    n_total = geometry.n_total
    if n_total < 2:
        raise ValueError("the correlator needs at least two elements")
    n_bl = n_total * (n_total - 1) // 2
    if RF_BAND_HZ % NCHAN != 0:
        raise RuntimeError("channel width is not an integer hertz")
    channel_hz = RF_BAND_HZ / NCHAN
    cmac = n_bl * NCHAN * N_POL_PRODUCTS * channel_hz
    limit = coherence_tau_limit_s()
    dex = DRIFT_TAUS_S[-1]
    nu = 50.0e6
    return Compute(
        n_baselines=n_bl,
        correlator_mbit_s=correlator_mbit_s(n_total),
        voltage_element_mbit_s=voltage_element_mbit_s(),
        voltage_halo_mbit_s=voltage_element_mbit_s() * geometry.n_halo,
        channel_hz=channel_hz,
        cmac_per_s=cmac,
        dump_s=DUMP_S,
        tau_limit_s=limit,
        dex_recal_s=dex,
        phase_dump_deg=phase_drift_deg(DUMP_S, nu, ALLAN_DEVIATION),
        phase_limit_deg=phase_drift_deg(limit, nu, ALLAN_DEVIATION),
        phase_dex_deg=phase_drift_deg(dex, nu, ALLAN_DEVIATION),
        jitter_deg=coherence_sigma_phi_deg(),
    )


@dataclass(frozen=True)
class ArchMetrics:
    code: str
    n_real_unknowns: int | None
    n_real_degeneracies: int | None
    n_complex_measurements: int | None


def architecture_metrics(geometry: Geometry) -> tuple[ArchMetrics, ...]:
    """Parameter counts for one frequency and one polarization.

    Direction-dependent calibration is not given a parameter count. That count
    was not found in the sources reviewed.
    """
    core_real = 2 * (geometry.n_core + geometry.n_unique_core)
    halo_real = 2 * geometry.n_halo
    return (
        ArchMetrics("a", core_real + halo_real, 4, geometry.n_core_baselines + geometry.n_core_halo),
        ArchMetrics("b", 2 * geometry.n_total, 1, geometry.n_total_baselines),
        ArchMetrics("c", core_real, 4, geometry.n_core_baselines),
        ArchMetrics("d", core_real + halo_real, 4, geometry.n_core_baselines + geometry.n_core_halo),
    )


@dataclass(frozen=True)
class Study:
    geometry: Geometry
    amplitude: NullReport
    phase: NullReport
    psf: tuple[PsfRow, ...]
    grating_onset_hz: float
    grating: tuple[GratingRow, ...]
    snr: tuple[RecoveryRow, ...]
    position: tuple[RecoveryRow, ...]
    noiseless: RecoveryRow
    halo: HaloTie
    clock: tuple[ClockRow, ...]
    compute: Compute
    architecture: tuple[ArchMetrics, ...]


def _check_natural_identity(case: BeamCase, wavelength_m: float) -> None:
    if case.weighting != "natural" or case.subset != "core":
        return
    for ell, em in ((0.0, 0.0), (0.2, -0.1), (0.5, 0.25)):
        direct = cosine_psf(ell, em, wavelength_m, case.terms)
        fast = psf_value(case, ell, em, wavelength_m)
        if abs(direct - fast) > 1e-8:
            raise RuntimeError("natural array factor disagrees with the cosine sum")


def _check_psf(geometry: Geometry, rows: Sequence[PsfRow]) -> None:
    by_key = {(row.frequency_hz, row.subset, row.weighting): row for row in rows}
    onset = grating_onset_hz()
    for row in rows:
        if row.sidelobe_abs <= 0.0 or row.sidelobe_l < -1e-9 or row.sidelobe_m < -1e-9:
            raise RuntimeError("sidelobe peak is outside the reported quadrant")
        ratio = (C_M_S / row.frequency_hz) / geometry.spacing_m
        if row.subset == "core" and row.frequency_hz > onset:
            if row.sidelobe_abs < 0.99:
                raise RuntimeError("core grating lobe was not recovered near unit amplitude")
            order_l = row.sidelobe_l / ratio
            order_m = row.sidelobe_m / ratio
            on_replica = (
                abs(order_l - round(order_l)) <= 0.02
                and abs(order_m - round(order_m)) <= 0.02
                and (round(order_l) != 0 or round(order_m) != 0)
            )
            if not on_replica:
                raise RuntimeError("core sidelobe is not on a grating replica")
        full = by_key[(row.frequency_hz, "full", row.weighting)]
        core = by_key[(row.frequency_hz, "core", row.weighting)]
        if full.fwhm_l_deg >= core.fwhm_l_deg or full.fwhm_m_deg >= core.fwhm_m_deg:
            raise RuntimeError("the full array is not narrower than the core")
    for subset in ("core", "full"):
        for weighting in ("natural", "uniform"):
            ordered = [by_key[(freq, subset, weighting)] for freq in study_frequencies_hz()]
            for earlier, later in zip(ordered, ordered[1:]):
                if later.fwhm_l_deg >= earlier.fwhm_l_deg or later.fwhm_m_deg >= earlier.fwhm_m_deg:
                    raise RuntimeError("FWHM does not decrease with frequency")
                scale_l = earlier.l_half * earlier.frequency_hz
                scale_later = later.l_half * later.frequency_hz
                if abs(scale_l - scale_later) / scale_l > 1e-6:
                    raise RuntimeError("half-power l does not scale with wavelength")


def evaluate_study() -> Study:
    validate_sources(SKY_SOURCES)
    geometry = build_geometry()
    system = build_core_system()
    if len(system.groups) != geometry.n_unique_core:
        raise RuntimeError("solver groups disagree with the geometry census")
    amplitude, phase = degeneracy_report(system)
    cases = beam_cases(geometry, system)
    wavelength_check = C_M_S / 50.0e6
    for case in cases:
        if case.subset == "core" and case.weighting == "natural":
            _check_natural_identity(case, wavelength_check)
        _assert_zenith(psf_value(case, 0.0, 0.0, wavelength_check), case.subset)
    psf = tuple(
        evaluate_psf_row(case, frequency)
        for frequency in study_frequencies_hz()
        for case in cases
    )
    _check_psf(geometry, psf)
    return Study(
        geometry=geometry,
        amplitude=amplitude,
        phase=phase,
        psf=psf,
        grating_onset_hz=grating_onset_hz(),
        grating=grating_rows(),
        snr=snr_rows(system),
        position=position_rows(system),
        noiseless=noiseless_recovery(system),
        halo=halo_tie_in(system),
        clock=clock_rows(),
        compute=compute_summary(geometry),
        architecture=architecture_metrics(geometry),
    )


def _fmt_mhz(frequency_hz: float) -> str:
    return format_fixed(frequency_hz / 1e6, 6)


def _fmt_deg(value: float) -> str:
    return format_fixed(value, 4)


def _fmt_db(value: float) -> str:
    return format_fixed(value, 4)


def _fmt_m(value: float) -> str:
    return format_fixed(value, 4)


def _fmt_dim(value: float) -> str:
    return format_fixed(value, 6)


def _fmt_coh(value: float) -> str:
    return format_fixed(value, 8)


def _fmt_rms(value: float) -> str:
    if abs(value) >= 1.0e-3:
        return format_fixed(value, 6)
    return format_sci(value)


def _fmt_rate(value: float) -> str:
    return format_fixed(value, 3)


def _blank(text: str = "") -> str:
    return text


CSV_HEADERS: tuple[str, ...] = (
    "record",
    "frequency_mhz",
    "subset",
    "weighting",
    "group",
    "dx_m",
    "dy_m",
    "length_m",
    "count",
    "snr",
    "sigma_m",
    "tau_s",
    "quantity",
    "value",
    "unit",
    "result_class",
)


def _row(
    record: str,
    quantity: str,
    value: str,
    unit: str,
    result_class: str,
    frequency_mhz: str = "",
    subset: str = "",
    weighting: str = "",
    group: str = "",
    dx_m: str = "",
    dy_m: str = "",
    length_m: str = "",
    count: str = "",
    snr: str = "",
    sigma_m: str = "",
    tau_s: str = "",
) -> tuple[str, ...]:
    return (
        record,
        frequency_mhz,
        subset,
        weighting,
        group,
        dx_m,
        dy_m,
        length_m,
        count,
        snr,
        sigma_m,
        tau_s,
        quantity,
        value,
        unit,
        result_class,
    )


def _snr_cell(snr: float | None) -> str:
    if snr is None:
        return "inf"
    return format_fixed(snr, 0)


def csv_rows(study: Study) -> tuple[tuple[str, ...], ...]:
    geo = study.geometry
    rows: list[tuple[str, ...]] = []
    scalars = (
        ("n_core", str(geo.n_core), "count"),
        ("n_halo", str(geo.n_halo), "count"),
        ("n_total", str(geo.n_total), "count"),
        ("spacing_m", _fmt_m(geo.spacing_m), "m"),
        ("halo_radius_m", _fmt_m(geo.halo_radius_m), "m"),
        ("core_extent_x_m", _fmt_m(geo.core_extent_x_m), "m"),
        ("core_extent_y_m", _fmt_m(geo.core_extent_y_m), "m"),
        ("b_max_core_m", format_fixed(geo.b_max_core_m, 3), "m"),
        ("b_max_full_m", format_fixed(geo.b_max_full_m, 3), "m"),
        ("n_core_baselines", str(geo.n_core_baselines), "count"),
        ("n_core_halo", str(geo.n_core_halo), "count"),
        ("n_halo_halo", str(geo.n_halo_halo), "count"),
        ("n_total_baselines", str(geo.n_total_baselines), "count"),
        ("n_unique_core", str(geo.n_unique_core), "count"),
        ("redundancy_margin", str(geo.margin), "count"),
        ("redundancy_min", str(geo.redundancy_min), "count"),
        ("redundancy_max", str(geo.redundancy_max), "count"),
        ("redundancy_mean", _fmt_dim(geo.redundancy_mean), "count"),
        ("n_unique_core_halo", str(geo.n_unique_core_halo), "count"),
        ("core_halo_min", str(geo.core_halo_min), "count"),
        ("core_halo_max", str(geo.core_halo_max), "count"),
        ("core_halo_singletons", str(geo.core_halo_singletons), "count"),
        ("n_unique_halo_halo", str(geo.n_unique_halo_halo), "count"),
        ("halo_halo_singletons", str(geo.halo_halo_singletons), "count"),
        ("halo_halo_pairs", str(geo.halo_halo_pairs), "count"),
        ("core_halo_overlap_core", str(geo.core_halo_overlap), "count"),
        ("halo_halo_overlap_core", str(geo.halo_halo_overlap), "count"),
    )
    for quantity, value, unit in scalars:
        rows.append(_row("geometry", quantity, value, unit, RESULT_CALCULATED))
    for index, group in enumerate(geo.groups):
        rows.append(
            _row(
                "group",
                "redundancy",
                str(group.count),
                "count",
                RESULT_CALCULATED,
                group=str(index),
                dx_m=_fmt_m(group.dx_m),
                dy_m=_fmt_m(group.dy_m),
                length_m=_fmt_m(group.length_m),
                count=str(group.count),
            )
        )
    rows.append(_row(
        "grating",
        "onset_mhz",
        _fmt_mhz(study.grating_onset_hz),
        "MHz",
        RESULT_CALCULATED,
    ))
    for grating in study.grating:
        freq = _fmt_mhz(grating.frequency_hz)
        rows.append(_row(
            "grating", "lambda_m", _fmt_m(grating.wavelength_m), "m", RESULT_CALCULATED,
            frequency_mhz=freq,
        ))
        rows.append(_row(
            "grating", "lambda_over_s", _fmt_dim(grating.lambda_over_s), "1", RESULT_CALCULATED,
            frequency_mhz=freq,
        ))
        rows.append(_row(
            "grating", "inside_visible", "yes" if grating.inside else "no", "flag", RESULT_CALCULATED,
            frequency_mhz=freq,
        ))
    for psf in study.psf:
        freq = _fmt_mhz(psf.frequency_hz)
        common = {"frequency_mhz": freq, "subset": psf.subset, "weighting": psf.weighting}
        for quantity, value, unit in (
            ("l_half", _fmt_dim(psf.l_half), "1"),
            ("m_half", _fmt_dim(psf.m_half), "1"),
            ("fwhm_l_deg", _fmt_deg(psf.fwhm_l_deg), "deg"),
            ("fwhm_m_deg", _fmt_deg(psf.fwhm_m_deg), "deg"),
            ("sidelobe_abs", _fmt_dim(psf.sidelobe_abs), "1"),
            ("sidelobe_db", _fmt_db(psf.sidelobe_db), "dB"),
            ("sidelobe_l", _fmt_dim(psf.sidelobe_l), "1"),
            ("sidelobe_m", _fmt_dim(psf.sidelobe_m), "1"),
        ):
            rows.append(_row("psf", quantity, value, unit, RESULT_CALCULATED, **common))
    for frequency in study_frequencies_hz():
        freq = _fmt_mhz(frequency)
        for weighting in ("natural", "uniform"):
            full = _psf_lookup(study, frequency, "full", weighting)
            core = _psf_lookup(study, frequency, "core", weighting)
            rows.append(_row(
                "psf_ratio",
                "fwhm_l_full_over_core",
                _fmt_dim(full.fwhm_l_deg / core.fwhm_l_deg),
                "1",
                RESULT_CALCULATED,
                frequency_mhz=freq,
                weighting=weighting,
            ))
            rows.append(_row(
                "psf_ratio",
                "fwhm_m_full_over_core",
                _fmt_dim(full.fwhm_m_deg / core.fwhm_m_deg),
                "1",
                RESULT_CALCULATED,
                frequency_mhz=freq,
                weighting=weighting,
            ))
            rows.append(_row(
                "psf_ratio",
                "sidelobe_db_full_minus_core",
                _fmt_db(full.sidelobe_db - core.sidelobe_db),
                "dB",
                RESULT_CALCULATED,
                frequency_mhz=freq,
                weighting=weighting,
            ))
    for report in (study.amplitude, study.phase):
        for quantity, value, unit in (
            ("n_unknowns", str(report.n_unknowns), "count"),
            ("n_equations", str(report.n_equations), "count"),
            ("rank", str(report.rank), "count"),
            ("nullity", str(report.nullity), "count"),
            ("null_residual", format_sci(report.residual), "1"),
            ("independent", "yes" if report.independent else "no", "flag"),
        ):
            rows.append(_row(
                "degeneracy", quantity, value, unit, RESULT_CALCULATED, subset=report.name,
            ))
    rows.append(_row(
        "recovery", "rms_amp_db", _fmt_rms(study.noiseless.rms_amp_db), "dB", RESULT_CALCULATED,
        frequency_mhz=_fmt_mhz(study.noiseless.frequency_hz), snr="inf", sigma_m=_fmt_m(0.0),
    ))
    rows.append(_row(
        "recovery", "rms_phase_deg", _fmt_rms(study.noiseless.rms_phase_deg), "deg", RESULT_CALCULATED,
        frequency_mhz=_fmt_mhz(study.noiseless.frequency_hz), snr="inf", sigma_m=_fmt_m(0.0),
    ))
    for item in study.snr:
        freq = _fmt_mhz(item.frequency_hz)
        snr = _snr_cell(item.snr)
        rows.append(_row(
            "snr", "rms_amp_db", _fmt_rms(item.rms_amp_db), "dB", RESULT_CALCULATED,
            frequency_mhz=freq, snr=snr, sigma_m=_fmt_m(item.sigma_m),
        ))
        rows.append(_row(
            "snr", "rms_phase_deg", _fmt_rms(item.rms_phase_deg), "deg", RESULT_CALCULATED,
            frequency_mhz=freq, snr=snr, sigma_m=_fmt_m(item.sigma_m),
        ))
    for item in study.position:
        freq = _fmt_mhz(item.frequency_hz)
        snr = _snr_cell(item.snr)
        sigma = _fmt_m(item.sigma_m)
        for quantity, value, unit in (
            ("rms_amp_db", _fmt_rms(item.rms_amp_db), "dB"),
            ("rms_phase_deg", _fmt_rms(item.rms_phase_deg), "deg"),
            ("phase_scale_deg", _fmt_deg(item.phase_scale_deg), "deg"),
            ("nonredundancy_deg", _fmt_rms(item.nonredundancy_deg), "deg"),
        ):
            rows.append(_row(
                "position", quantity, value, unit, RESULT_CALCULATED,
                frequency_mhz=freq, snr=snr, sigma_m=sigma,
            ))
    rows.append(_row(
        "halo", "max_fractional_amp", format_sci(study.halo.max_fractional_amp), "1", RESULT_CALCULATED,
    ))
    rows.append(_row(
        "halo", "max_phase_error_deg", format_sci(study.halo.max_phase_error_deg), "deg", RESULT_CALCULATED,
    ))
    for item in study.clock:
        freq = _fmt_mhz(item.frequency_hz)
        tau = _fmt_dim(item.tau_s)
        for quantity, value, unit in (
            ("end_phase_deg", _fmt_deg(item.end_phase_deg), "deg"),
            ("coherence", _fmt_coh(item.coherence), "1"),
            ("coherence_loss", _fmt_coh(item.coherence_loss), "1"),
            ("residual_phase_deg", _fmt_deg(item.residual_phase_deg), "deg"),
            ("recovered_amp_ratio", _fmt_coh(item.recovered_amp_ratio), "1"),
            ("recovered_phase_deg", _fmt_deg(item.recovered_phase_deg), "deg"),
        ):
            rows.append(_row(
                "clock", quantity, value, unit, RESULT_CALCULATED,
                frequency_mhz=freq, tau_s=tau,
            ))
    comp = study.compute
    for quantity, value, unit in (
        ("n_baselines", str(comp.n_baselines), "count"),
        ("correlator_mbit_s", _fmt_rate(comp.correlator_mbit_s), "Mbit/s"),
        ("voltage_element_mbit_s", _fmt_rate(comp.voltage_element_mbit_s), "Mbit/s"),
        ("voltage_halo_aggregate_mbit_s", _fmt_rate(comp.voltage_halo_mbit_s), "Mbit/s"),
        ("channel_hz", format_fixed(comp.channel_hz, 0), "Hz"),
        ("cmac_per_s", format_sci(comp.cmac_per_s), "1/s"),
        ("dump_s", format_fixed(comp.dump_s, 0), "s"),
        ("tau_limit_s", format_fixed(comp.tau_limit_s, 3), "s"),
        ("dex_recal_s", format_fixed(comp.dex_recal_s, 0), "s"),
        ("phase_dump_50mhz_deg", _fmt_deg(comp.phase_dump_deg), "deg"),
        ("phase_limit_50mhz_deg", _fmt_deg(comp.phase_limit_deg), "deg"),
        ("phase_dex_50mhz_deg", _fmt_deg(comp.phase_dex_deg), "deg"),
        ("jitter_deg", _fmt_deg(comp.jitter_deg), "deg"),
    ):
        rows.append(_row("compute", quantity, value, unit, RESULT_CALCULATED))
    for item in study.architecture:
        unknowns = "not found in the sources reviewed" if item.n_real_unknowns is None else str(item.n_real_unknowns)
        degeneracies = "" if item.n_real_degeneracies is None else str(item.n_real_degeneracies)
        measurements = "" if item.n_complex_measurements is None else str(item.n_complex_measurements)
        klass_u = RESULT_CALCULATED if item.n_real_unknowns is not None else RESULT_PUBLISHED
        rows.append(_row("architecture", "n_real_unknowns", unknowns, "count", klass_u, subset=item.code))
        if degeneracies:
            rows.append(_row(
                "architecture", "n_real_degeneracies", degeneracies, "count", RESULT_CALCULATED,
                subset=item.code,
            ))
        if measurements:
            rows.append(_row(
                "architecture", "n_complex_measurements", measurements, "count", RESULT_CALCULATED,
                subset=item.code,
            ))
    rows.append(_row(
        "input", "log_amp_sigma_neper", _fmt_dim(LOG_AMP_SIGMA_NEPER), "neper", RESULT_PLANNING,
    ))
    rows.append(_row(
        "input", "phase_sigma_deg", _fmt_deg(PHASE_SIGMA_DEG), "deg", RESULT_PLANNING,
    ))
    rows.append(_row("input", "n_realizations", str(N_REALIZATIONS), "count", RESULT_PLANNING))
    rows.append(_row(
        "input", "position_noise_snr", format_fixed(POSITION_NOISE_SNR, 0), "1", RESULT_PLANNING,
    ))
    rows.append(_row(
        "input", "allan_deviation", format_sci(ALLAN_DEVIATION), "1", RESULT_PUBLISHED,
    ))
    rows.append(_row(
        "input", "coherence_retained", _fmt_dim(COHERENCE_RETAINED), "1", RESULT_PUBLISHED,
    ))
    for index, (ell, em, flux) in enumerate(SKY_SOURCES):
        rows.append(_row(
            "input", "source_l", _fmt_dim(ell), "1", RESULT_PLANNING, group=str(index),
        ))
        rows.append(_row(
            "input", "source_m", _fmt_dim(em), "1", RESULT_PLANNING, group=str(index),
        ))
        rows.append(_row(
            "input", "source_flux", _fmt_dim(flux), "1", RESULT_PLANNING, group=str(index),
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


def _psf_lookup(study: Study, frequency_hz: float, subset: str, weighting: str) -> PsfRow:
    for row in study.psf:
        if row.frequency_hz == frequency_hz and row.subset == subset and row.weighting == weighting:
            return row
    raise RuntimeError("missing PSF row")


def render_markdown(study: Study) -> str:
    geo = study.geometry
    comp = study.compute
    lines = [
        "# P32 beamformer, redundant calibration, and pipeline (v1)",
        "",
        "Calculated quantities use `sim.beamformer_cal`. "
        "The element pattern is isotropic. The DEC-008 element pattern is not applied. "
        "Layout, spacing, correlator constants, and the voltage rate are taken from "
        "`sim.pathfinder_ref`. The clock model is taken from `sim.halo_link`. "
        "No compute hardware is selected. The clock is the DEC-006 first-order model, "
        "not a measured oscillator.",
        "",
        "## Geometry",
        "",
        (
            "Geometry (calculated). The 6 by 4 core at 17 m and the 8-element 500 m ring "
            "are planning estimates from DEC-005. U identifies b with -b. "
            "Margin = 276 - (24 + U). Mean redundancy is the mean of the group counts."
        ),
        "",
        _table(
            ("Quantity", "Value"),
            (
                ("Core elements", str(geo.n_core)),
                ("Halo elements", str(geo.n_halo)),
                ("Core extent x (m)", _fmt_m(geo.core_extent_x_m)),
                ("Core extent y (m)", _fmt_m(geo.core_extent_y_m)),
                ("b max core (m)", format_fixed(geo.b_max_core_m, 3)),
                ("b max full (m)", format_fixed(geo.b_max_full_m, 3)),
                ("Core baselines", str(geo.n_core_baselines)),
                ("Core-halo baselines", str(geo.n_core_halo)),
                ("Halo-halo baselines", str(geo.n_halo_halo)),
                ("Total baselines", str(geo.n_total_baselines)),
                ("Unique core groups U", str(geo.n_unique_core)),
                ("Redundancy margin", str(geo.margin)),
                ("Min redundancy", str(geo.redundancy_min)),
                ("Max redundancy", str(geo.redundancy_max)),
                ("Mean redundancy", _fmt_dim(geo.redundancy_mean)),
                ("Unique core-halo groups", str(geo.n_unique_core_halo)),
                ("Core-halo singletons", str(geo.core_halo_singletons)),
                ("Unique halo-halo groups", str(geo.n_unique_halo_halo)),
                ("Halo-halo singletons", str(geo.halo_halo_singletons)),
                ("Halo-halo pairs", str(geo.halo_halo_pairs)),
                ("Core-halo groups shared with the core", str(geo.core_halo_overlap)),
                ("Halo-halo groups shared with the core", str(geo.halo_halo_overlap)),
            ),
        ),
        "",
        (
            "Core-halo and halo-halo baselines are not all unique once b is identified "
            "with -b. The P32 layout is centrosymmetric, so each core-halo vector is the "
            "negative of another core-halo vector. All "
            f"{geo.n_core_halo} core-halo baselines form {geo.n_unique_core_halo} groups "
            f"of redundancy {geo.core_halo_min}. "
            f"{geo.halo_halo_singletons} halo-halo baselines are unique (the diameters). "
            f"The other halo-halo baselines form {geo.halo_halo_pairs} groups of redundancy 2. "
            "No halo baseline coincides with a core group (calculated)."
        ),
        "",
        "Core redundant groups, canonical (dx, dy), with b identified with -b (calculated).",
        "",
        _table(
            ("Group", "dx (m)", "dy (m)", "Length (m)", "Count"),
            tuple(
                (str(index), _fmt_m(group.dx_m), _fmt_m(group.dy_m), _fmt_m(group.length_m), str(group.count))
                for index, group in enumerate(geo.groups)
            ),
        ),
        "",
        "## Grating lobes",
        "",
        (
            f"The first grating condition for spacing s = {_fmt_m(geo.spacing_m)} m is λ = s, "
            f"so ν = c/s = {_fmt_mhz(study.grating_onset_hz)} MHz (calculated). "
            "The first core grating lobe lies inside the visible hemisphere when λ/s < 1. "
            "On the horizon, λ/s = 1, which is not inside."
        ),
        "",
        _table(
            ("Frequency (MHz)", "lambda (m)", "lambda/s", "Inside"),
            tuple(
                (
                    _fmt_mhz(row.frequency_hz),
                    _fmt_m(row.wavelength_m),
                    _fmt_dim(row.lambda_over_s),
                    "yes" if row.inside else "no",
                )
                for row in study.grating
            ),
        ),
        "",
        "## Synthesized beam",
        "",
        (
            "Zenith-phased PSF, normalized to 1 at (l, m) = (0, 0) (calculated). "
            "The sum is over unordered baselines of w cos(2π (dx l + dy m) / λ). "
            "The cosine is even, so b and -b are both included. "
            "Natural weighting gives every unordered baseline weight 1. "
            "Uniform weighting gives each core redundant group total weight 1 and each "
            "unordered halo baseline total weight 1, even when two halo baselines are "
            "geometric negatives. "
            f"An optional Gaussian taper exp(-|b|^2 / (2 σ^2)) with σ = {format_fixed(TAPER_SIGMA_OVER_BMAX, 1)} b_max "
            "is defined and is not applied to this table. "
            "The element pattern is isotropic. "
            "FWHM is the sky angle 2 arcsin(l_half) in degrees, where the cut first falls through 0.5. "
            "The main lobe is the interior of the first radial minimum after the profile has fallen below half power. "
            "The peak sidelobe is the maximum of |PSF| outside that boundary, reported as 20 log10(|PSF|). "
            "The search is restricted to l >= 0 and m >= 0. "
            "The layout is symmetric under reflection through both axes, so the other quadrants repeat the peak. "
            "If several points share that maximum, the reported location is the one with larger l, then larger m. "
            "For the regular core that tie selects a grating replica (n λ/s, p λ/s), which can be a higher order than the first. "
            "Because the cosine sum is already a power response, a power ratio in decibels is 10 log10(|PSF|), "
            "half of the 20 log10 column."
        ),
        "",
        _table(
            (
                "Frequency (MHz)",
                "Subset",
                "Weight",
                "FWHM l (deg)",
                "FWHM m (deg)",
                "Sidelobe (dB)",
                "l",
                "m",
            ),
            tuple(
                (
                    _fmt_mhz(row.frequency_hz),
                    row.subset,
                    row.weighting,
                    _fmt_deg(row.fwhm_l_deg),
                    _fmt_deg(row.fwhm_m_deg),
                    _fmt_db(row.sidelobe_db),
                    _fmt_dim(row.sidelobe_l),
                    _fmt_dim(row.sidelobe_m),
                )
                for row in study.psf
            ),
        ),
        "",
        (
            "Full-array resolution and sidelobes relative to the core (calculated). "
            "The FWHM ratio is full/core. The sidelobe difference is full minus core, in the 20 log10 column."
        ),
        "",
        _table(
            (
                "Frequency (MHz)",
                "Weight",
                "FWHM l ratio",
                "FWHM m ratio",
                "Sidelobe full - core (dB)",
            ),
            tuple(
                (
                    _fmt_mhz(frequency),
                    weighting,
                    _fmt_dim(
                        _psf_lookup(study, frequency, "full", weighting).fwhm_l_deg
                        / _psf_lookup(study, frequency, "core", weighting).fwhm_l_deg
                    ),
                    _fmt_dim(
                        _psf_lookup(study, frequency, "full", weighting).fwhm_m_deg
                        / _psf_lookup(study, frequency, "core", weighting).fwhm_m_deg
                    ),
                    _fmt_db(
                        _psf_lookup(study, frequency, "full", weighting).sidelobe_db
                        - _psf_lookup(study, frequency, "core", weighting).sidelobe_db
                    ),
                )
                for frequency in study_frequencies_hz()
                for weighting in ("natural", "uniform")
            ),
        ),
        "",
        "## Redundant calibration",
        "",
        (
            "Measurement model V_ij = g_i conj(g_j) y_(i-j) + n_ij "
            "(published form; Dillon et al. 2020 eq. 1). "
            "Log-amplitude: ln|V_ij| = η_i + η_j + ln|y_α|. "
            "Phase: arg(V_ij) = φ_i - φ_j + θ_α, with the ordered pair oriented so that "
            "the baseline vector equals the canonical group vector. "
            "Inside a group, phases are unwrapped onto the branch of the reference baseline, "
            "the lowest oriented antenna pair. The group median is not subtracted. "
            "The normal equations are solved by Gaussian elimination with full pivoting. "
            "Free variables are set to 0. "
            "Nullity is the count of Jacobi eigenvalues of the normal matrix below "
            f"{format_sci(NULL_EIGEN_REL)} times the largest eigenvalue. "
            "The design matrix does not depend on frequency. "
            "Four real degeneracies per frequency and polarization are the published count "
            "for a planar array (Liu et al. 2010; Dillon et al. 2020). This solve is one polarization."
        ),
        "",
        _table(
            ("System", "Unknowns", "Equations", "Rank", "Nullity", "Null residual", "Independent"),
            tuple(
                (
                    report.name,
                    str(report.n_unknowns),
                    str(report.n_equations),
                    str(report.rank),
                    str(report.nullity),
                    format_sci(report.residual),
                    "yes" if report.independent else "no",
                )
                for report in (study.amplitude, study.phase)
            ),
        ),
        "",
        (
            "Synthetic gains use log-amplitude scatter "
            f"{_fmt_dim(LOG_AMP_SIGMA_NEPER)} neper and phase scatter {_fmt_deg(PHASE_SIGMA_DEG)} deg "
            f"(planning estimates), seed {SEED}, generator random.Random. "
            "The sky is four off-zenith point sources (planning estimates). "
            "Complex noise is circular Gaussian with per-visibility SNR defined by "
            "E[|n|^2] = (|V| / SNR)^2. "
            f"The SNR curve is at {_fmt_mhz(SNR_FREQUENCY_HZ)} MHz with no position error, "
            f"averaged over {N_REALIZATIONS} realizations (planning estimate). "
            "RMS is the mean, over realizations, of the per-realization RMS over the 24 core elements "
            "after the gain-error vector is projected orthogonal to the degeneracy subspace. "
            "Amplitude RMS is in dB, (20 / ln 10) times the RMS log-amplitude error. "
            f"Noiseless, unperturbed recovery at that frequency is {_fmt_rms(study.noiseless.rms_amp_db)} dB "
            f"and {_fmt_rms(study.noiseless.rms_phase_deg)} deg (calculated)."
        ),
        "",
        _table(
            ("SNR", "Amplitude RMS (dB)", "Phase RMS (deg)"),
            tuple(
                (_snr_cell(row.snr), _fmt_rms(row.rms_amp_db), _fmt_rms(row.rms_phase_deg))
                for row in study.snr
            ),
        ),
        "",
        (
            "Position errors are independent Gaussian draws on each core coordinate, "
            "with the stated standard deviation (planning estimates). "
            "True visibilities use the perturbed positions. Grouping uses the nominal grid. "
            f"The noisy case uses SNR {format_fixed(POSITION_NOISE_SNR, 0)} (planning estimate). "
            "The phase scale is 2π σ √2 / λ in degrees (calculated): one baseline coordinate "
            "has standard deviation σ √2. "
            "The non-redundancy column is the RMS sky-phase scatter inside nominal groups (calculated)."
        ),
        "",
        _table(
            (
                "Frequency (MHz)",
                "sigma (m)",
                "SNR",
                "Amplitude RMS (dB)",
                "Phase RMS (deg)",
                "Phase scale (deg)",
                "Non-redundancy (deg)",
            ),
            tuple(
                (
                    _fmt_mhz(row.frequency_hz),
                    _fmt_m(row.sigma_m),
                    _snr_cell(row.snr),
                    _fmt_rms(row.rms_amp_db),
                    _fmt_rms(row.rms_phase_deg),
                    _fmt_deg(row.phase_scale_deg),
                    _fmt_rms(row.nonredundancy_deg),
                )
                for row in study.position
            ),
        ),
        "",
        "## Halo tie-in and clock",
        "",
        (
            "With core gains and the sky model known, each halo gain is "
            "g_h = sum_c V_hc g_c y_hc* / sum_c |g_c y_hc|^2, using the 24 core-halo "
            "visibilities. Halo-halo visibilities are not required. "
            f"Noiseless maximum fractional amplitude error is {format_sci(study.halo.max_fractional_amp)}. "
            f"Noiseless maximum phase error is {format_sci(study.halo.max_phase_error_deg)} deg "
            "(calculated)."
        ),
        "",
        (
            "A free-running halo clock with constant fractional offset σ_y = "
            f"{format_sci(ALLAN_DEVIATION)} (published; DEX: most available clocks have Allan variances "
            "better than 10^-11) accumulates phase 2π ν τ σ_y. "
            "Over a window the averaged phasor has magnitude |sinc(φ/2)| and residual phase φ/2, "
            "with sinc(x) = sin(x) / x. "
            f"The 2% coherence jitter is {_fmt_deg(comp.jitter_deg)} deg and the first-order limit is "
            f"{format_fixed(comp.tau_limit_s, 3)} s (calculated, DEC-006). "
            "The recovered amplitude ratio and phase below use that phasor on otherwise noiseless "
            "visibilities. This is not a Monte Carlo. The model is a constant offset."
        ),
        "",
        _table(
            (
                "Frequency (MHz)",
                "Window (s)",
                "End phase (deg)",
                "|sinc|",
                "Loss",
                "Residual phase (deg)",
                "Recovered |g| ratio",
                "Recovered phase (deg)",
            ),
            tuple(
                (
                    _fmt_mhz(row.frequency_hz),
                    _fmt_dim(row.tau_s),
                    _fmt_deg(row.end_phase_deg),
                    _fmt_coh(row.coherence),
                    _fmt_coh(row.coherence_loss),
                    _fmt_deg(row.residual_phase_deg),
                    _fmt_coh(row.recovered_amp_ratio),
                    _fmt_deg(row.recovered_phase_deg),
                )
                for row in study.clock
            ),
        ),
        "",
        "## Pipeline compute and cadence",
        "",
        (
            "Correlator output uses pathfinder_ref.correlator_mbit_s for 32 elements. "
            "Autocorrelations and overhead are excluded. "
            "The complex multiply-add rate is baselines × channels × polarization products × channel sample rate "
            f"({comp.n_baselines} × {NCHAN} × {N_POL_PRODUCTS} × {format_fixed(comp.channel_hz, 0)} Hz). "
            "The channel rate is the critically sampled width RF_BAND_HZ / NCHAN. "
            "The product equals baselines × products × RF bandwidth. "
            "These factors are the pathfinder correlator parameters (planning estimates). "
            "No compute hardware is selected. "
            "Snapshot duty cycles are DEC-006 context and are not recomputed here."
        ),
        "",
        _table(
            ("Quantity", "Value", "Unit"),
            (
                ("Baselines", str(comp.n_baselines), "count"),
                ("Correlator output", _fmt_rate(comp.correlator_mbit_s), "Mbit/s"),
                ("Halo voltage per element", _fmt_rate(comp.voltage_element_mbit_s), "Mbit/s"),
                ("Halo voltage, eight elements", _fmt_rate(comp.voltage_halo_mbit_s), "Mbit/s"),
                ("Complex multiply-adds", format_sci(comp.cmac_per_s), "1/s"),
                ("Dump", format_fixed(comp.dump_s, 0), "s"),
                ("Coherence limit at 50 MHz", format_fixed(comp.tau_limit_s, 3), "s"),
                ("DEX recalibration interval", format_fixed(comp.dex_recal_s, 0), "s"),
                ("Phase at the dump, 50 MHz", _fmt_deg(comp.phase_dump_deg), "deg"),
                ("Phase at the limit, 50 MHz", _fmt_deg(comp.phase_limit_deg), "deg"),
                ("Phase at 1760 s, 50 MHz", _fmt_deg(comp.phase_dex_deg), "deg"),
                ("2% coherence jitter", _fmt_deg(comp.jitter_deg), "deg"),
            ),
        ),
        "",
        (
            f"At 50 MHz the {format_fixed(comp.dump_s, 0)} s dump accumulates "
            f"{_fmt_deg(comp.phase_dump_deg)} deg, inside the {_fmt_deg(comp.jitter_deg)} deg jitter "
            f"and inside the {format_fixed(comp.tau_limit_s, 3)} s limit (calculated). "
            f"The {format_fixed(comp.dex_recal_s, 0)} s DEX interval accumulates "
            f"{_fmt_deg(comp.phase_dex_deg)} deg and does not (calculated; the interval is published)."
        ),
        "",
        "## Calibration architectures",
        "",
        (
            "Counts are one frequency and one polarization (calculated). "
            "Architecture (a) is the redundant core, sky-based breaking of the absolute degeneracies, "
            "and a halo tie-in. It is the recommended baseline. "
            "(b) is a known-sky gain fit for all 32 elements, with one real degeneracy, the overall phase, "
            "because the sky fixes the flux scale. Liu et al. 2010 count two degeneracies when the "
            "point-source parameters are solved for as well. "
            "(c) stops at the core. "
            "(d) keeps the (a) parameter count and tightens placement instead of adding a "
            "direction-dependent beam model. A direction-dependent parameter count: "
            "not found in the sources reviewed. "
            "Sky-model sensitivity is qualitative and is stated in the decision record, "
            "from Dillon et al. 2020, Liu et al. 2010, and Orosz et al. 2019."
        ),
        "",
        _table(
            ("Code", "Real unknowns", "Real degeneracies", "Complex measurements"),
            tuple(
                (
                    item.code,
                    str(item.n_real_unknowns),
                    str(item.n_real_degeneracies),
                    str(item.n_complex_measurements),
                )
                for item in study.architecture
            ),
        ),
        "",
    ]
    return "\n".join(lines)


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
        prog="python3 -m sim.beamformer_cal",
        description=(
            "Write the P32 beamformer and redundant-calibration tables (calculated). "
            "The element pattern is isotropic."
        ),
    )
    parser.add_argument(
        "--output-dir",
        default="results",
        help="Directory for beamformer_cal_v1.csv and beamformer_cal_v1.md. Default: results.",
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
