"""Full-wave thin-wire dipole on lunar regolith, 5-50 MHz.

Rooftop (piecewise-linear) Galerkin method of moments for a 10 m horizontal
PEC wire. The direct field uses the exact thin-wire kernel. The ground
reaction is a Sommerfeld integral of the tangential-E Fresnel coefficients
for a homogeneous lossy half-space or a regolith layer over bedrock. Free
space is the same solver with the reflected field omitted.

Calculated electromagnetics. Not a measurement. The DEC-005 30 m^2 placeholder
is an input to the comparison and is not replaced.
"""

from __future__ import annotations

import argparse
import csv
import cmath
import io
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from sim.dipole_regolith import (
    EPS_CHANGE4_UPPER,
    EPS_FARSIDE,
    EPS_SURFACE,
    ETA0_OHM,
    FRONT_HIGH_Z,
    TAN_D_BASELINE,
    TAN_D_CHANGE4,
    TAN_D_CHANGE6,
    T_MOON_K,
    WIRE_RADIUS_M,
    build_row,
    divider_power_factor,
    p32_element_count,
    receiver_impedance,
    referred_receiver_temperature_k,
    require_option,
    study_frequencies_hz,
)
from sim.pathfinder_ref import (
    A_EFF_M2,
    B_PS_HZ,
    C_M_S,
    NU21_MHZ,
    T_INT_S,
    Z_EVAL,
    format_fixed,
    format_sci,
    observed_frequency_hz,
    point_source_rms_mjy,
    system_temperature_k,
)

MU0 = ETA0_OHM / C_M_S
EPS0 = 1.0 / (ETA0_OHM * C_M_S)

LENGTH_M = 10.0
HEIGHT_BASELINE_M = 0.05
RADIUS_M = WIRE_RADIUS_M
N_BASELINE = 25
N_MESH: tuple[int, ...] = (15, 25, 35)
TEXTBOOK_R_OHM = 73.1
TEXTBOOK_X_OHM = 42.5

# Dense mare-basalt bracket used as the bedrock permittivity. Carrier, Olhoeft,
# and Mendell 1991 compile Apollo sample permittivities that increase with
# density. Chang'e radar models put a higher-permittivity substrate under the
# regolith. 7.0, 7.5, and 8.0 are that range as used in this package. They are
# not a new measurement, and the Lunar Sourcebook tables were not re-read here.
EPS_BEDROCK = 7.5
EPS_BEDROCK_SPAN: tuple[float, ...] = (7.0, 7.5, 8.0)
TAN_D_BEDROCK = TAN_D_CHANGE6
LAYER_DEPTHS_M: tuple[float, ...] = (3.0, 5.0, 10.0)
HEIGHTS_M: tuple[float, ...] = (0.01, HEIGHT_BASELINE_M, 0.10)
TAN_D_EXTRA: tuple[float, ...] = (0.001, TAN_D_CHANGE4, TAN_D_CHANGE6)

N_PER_CYCLE = 6
TAIL_NEPERS = 12.0
BOW_FRACTION = 0.35
BOW_ORDER = 40
RESULT_CLASS = "calculated"
CSV_NAME = "dipole_em_fullwave_v1.csv"
MD_NAME = "dipole_em_fullwave_v1.md"

_GL: dict[int, tuple[tuple[float, float], ...]] = {}


def _finite(name: str, value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite real number")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{name} must be a finite real number")
    return number


def _positive(name: str, value: object) -> float:
    number = _finite(name, value)
    if number <= 0.0:
        raise ValueError(f"{name} must be positive")
    return number


def csqrt_down(value: complex) -> complex:
    """Square root with Im <= 0, for the exp(j ω t) radiation condition."""
    root = cmath.sqrt(value)
    if root.imag > 0.0:
        root = -root
    return root


# Hankel expansion (DLMF 10.17) for |z| >= 10. A one-term cosine is off by
# about 0.01 in J2 near |z| = 24, and that bias moves Z_in by hundreds of ohms.
_BESSEL_SWITCH = 10.0
_HANKEL_TERMS = 5


def _hankel_coefficients(order: int, terms: int = _HANKEL_TERMS) -> tuple[tuple[float, ...], tuple[float, ...]]:
    mu = 4.0 * order * order
    p_term = 1.0
    q_term = (mu - 1.0) / 8.0
    p_coeffs = [p_term]
    q_coeffs = [q_term]
    for k in range(1, terms):
        left = mu - float((4 * k - 3) ** 2)
        right = mu - float((4 * k - 1) ** 2)
        p_term *= -left * right / ((2 * k - 1) * (2 * k) * 64.0)
        p_coeffs.append(p_term)
        left = mu - float((4 * k - 1) ** 2)
        right = mu - float((4 * k + 1) ** 2)
        q_term *= -left * right / ((2 * k) * (2 * k + 1) * 64.0)
        q_coeffs.append(q_term)
    return tuple(p_coeffs), tuple(q_coeffs)


_P0, _Q0 = _hankel_coefficients(0)
_P2, _Q2 = _hankel_coefficients(2)


def _horner(coeffs: Sequence[float], inv2: complex) -> complex:
    acc = 0.0j
    for coeff in reversed(coeffs):
        acc = coeff + acc * inv2
    return acc


def _bessel_series(z: complex) -> tuple[complex, complex]:
    z2 = z * z
    term = 1.0 + 0.0j
    j0 = term
    for k in range(1, 90):
        term *= -z2 / (4.0 * k * k)
        j0 += term
        if abs(term) < 1e-16:
            break
    term = 0.5 * z
    j1 = term
    for k in range(1, 90):
        term *= -z2 / (4.0 * k * (k + 1.0))
        j1 += term
        if abs(term) < 1e-16:
            break
    return j0, (2.0 * j1 / z) - j0


def _bessel_asymptotic(z: complex) -> tuple[complex, complex]:
    inv = 1.0 / z
    inv2 = inv * inv
    p0 = _horner(_P0, inv2)
    q0 = _horner(_Q0, inv2) * inv
    p2 = _horner(_P2, inv2)
    q2 = _horner(_Q2, inv2) * inv
    pref = cmath.sqrt((2.0 / math.pi) * inv)
    chi = z - 0.25 * math.pi
    cosine = cmath.cos(chi)
    sine = cmath.sin(chi)
    # chi_2 = chi - pi, so cos and sin each pick up a minus.
    return pref * (cosine * p0 - sine * q0), pref * (-cosine * p2 + sine * q2)


def bessel_j0_j2(z: complex) -> tuple[complex, complex]:
    """J0 and J2 for Re(z) >= 0. Series below |z| = 10, Hankel expansion above."""
    if z == 0:
        return 1.0 + 0.0j, 0.0j
    if abs(z) < _BESSEL_SWITCH:
        return _bessel_series(z)
    return _bessel_asymptotic(z)


def _poly_real(coeffs: tuple[float, ...], inv2: float) -> float:
    acc = 0.0
    for coeff in reversed(coeffs):
        acc = coeff + acc * inv2
    return acc


def _bessel_j0_j2_real(x: float) -> tuple[float, float]:
    """Real J0 and J2. Same expansion as bessel_j0_j2, without complex arithmetic."""
    if x < 1.0e-14:
        return 1.0, 0.0
    if x < _BESSEL_SWITCH:
        y = x * x
        term = 1.0
        j0 = 1.0
        for k in range(1, 40):
            term *= -y / (4.0 * k * k)
            j0 += term
            if abs(term) < 1.0e-16:
                break
        term = 0.5 * x
        j1 = term
        for k in range(1, 40):
            term *= -y / (4.0 * k * (k + 1.0))
            j1 += term
            if abs(term) < 1.0e-16:
                break
        return j0, (2.0 * j1 / x) - j0
    inv = 1.0 / x
    inv2 = inv * inv
    p0 = _poly_real(_P0, inv2)
    q0 = _poly_real(_Q0, inv2) * inv
    p2 = _poly_real(_P2, inv2)
    q2 = _poly_real(_Q2, inv2) * inv
    root = math.sqrt(0.5)
    cosine_x = math.cos(x)
    sine_x = math.sin(x)
    cosine = (cosine_x + sine_x) * root
    sine = (sine_x - cosine_x) * root
    pref = math.sqrt((2.0 / math.pi) * inv)
    return pref * (cosine * p0 - sine * q0), pref * (-cosine * p2 + sine * q2)


def gauss_legendre(order: int) -> tuple[tuple[float, float], ...]:
    """Gauss-Legendre nodes and weights on [-1, 1], sorted by node."""
    if order < 1:
        raise ValueError("order must be positive")
    cached = _GL.get(order)
    if cached is not None:
        return cached
    found: list[tuple[float, float]] = []
    for i in range(1, order + 1):
        x = math.cos(math.pi * (i - 0.25) / (order + 0.5))
        for _ in range(80):
            p0 = 1.0
            p1 = x
            for k in range(2, order + 1):
                p0, p1 = p1, ((2.0 * k - 1.0) * x * p1 - (k - 1.0) * p0) / k
            deriv = order * (p0 - x * p1) / (1.0 - x * x)
            step = p1 / deriv
            x -= step
            if abs(step) < 1e-15:
                break
        p0 = 1.0
        p1 = x
        for k in range(2, order + 1):
            p0, p1 = p1, ((2.0 * k - 1.0) * x * p1 - (k - 1.0) * p0) / k
        deriv = order * (p0 - x * p1) / (1.0 - x * x)
        weight = 2.0 / ((1.0 - x * x) * deriv * deriv)
        found.append((x, weight))
    pairs = tuple(sorted(found, key=lambda item: item[0]))
    _GL[order] = pairs
    return pairs


def _mapped(order: int, left: float, right: float) -> tuple[tuple[float, float], ...]:
    half = 0.5 * (right - left)
    mid = 0.5 * (right + left)
    return tuple((mid + half * node, weight * half) for node, weight in gauss_legendre(order))


@dataclass(frozen=True)
class Stack:
    """Planar stack under the wire. kind is free, half, or two."""

    kind: str
    eps_r: float
    tan_d: float
    height_m: float
    depth_m: float
    eps_r2: float
    tan_d2: float
    label: str

    def __post_init__(self) -> None:
        if self.kind not in {"free", "half", "two"}:
            raise ValueError("kind must be free, half, or two")
        _positive("eps_r", self.eps_r)
        if _finite("tan_d", self.tan_d) < 0.0:
            raise ValueError("tan_d must be >= 0")
        if self.kind == "free":
            _finite("height_m", self.height_m)
        else:
            _positive("height_m", self.height_m)
        if self.kind == "two":
            _positive("depth_m", self.depth_m)
            _positive("eps_r2", self.eps_r2)
            if _finite("tan_d2", self.tan_d2) < 0.0:
                raise ValueError("tan_d2 must be >= 0")


def free_space() -> Stack:
    return Stack("free", 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, "free")


def half_space(eps_r: float, tan_d: float, height_m: float, label: str) -> Stack:
    return Stack("half", eps_r, tan_d, height_m, 0.0, eps_r, tan_d, label)


def two_layer(
    depth_m: float,
    eps_r2: float,
    label: str,
    eps_r: float = EPS_FARSIDE,
    tan_d: float = TAN_D_BASELINE,
    height_m: float = HEIGHT_BASELINE_M,
    tan_d2: float = TAN_D_BEDROCK,
) -> Stack:
    return Stack("two", eps_r, tan_d, height_m, depth_m, eps_r2, tan_d2, label)


def k_medium(frequency_hz: float, eps_r: float, tan_d: float) -> complex:
    k0 = 2.0 * math.pi * _positive("frequency_hz", frequency_hz) / C_M_S
    if eps_r == 1.0 and tan_d == 0.0:
        return complex(k0, 0.0)
    return k0 * csqrt_down(complex(eps_r, -eps_r * tan_d))


def fresnel(
    kz_i: complex,
    kz_j: complex,
    eps_i: complex,
    eps_j: complex,
) -> tuple[complex, complex]:
    """Tangential-E reflection, incidence from medium i. PEC limit is -1, -1."""
    r_perp = (kz_i - kz_j) / (kz_i + kz_j)
    r_para = (eps_i * kz_j - eps_j * kz_i) / (eps_i * kz_j + eps_j * kz_i)
    return r_perp, r_para


def stack_response(
    k_rho: complex,
    k0: complex,
    k1: complex,
    k2: complex,
    eps0: complex,
    eps1: complex,
    eps2: complex,
    depth_m: float,
    kind: str,
) -> tuple[complex, complex, complex, complex, complex]:
    """R_perp, R_para, T_perp, T_para, kz0.

    T transmits into the half-space (kind half) or into the bedrock (kind two).
    """
    kz0 = csqrt_down(k0 * k0 - k_rho * k_rho)
    if kind == "free":
        return 0.0j, 0.0j, 1.0 + 0.0j, 1.0 + 0.0j, kz0
    kz1 = csqrt_down(k1 * k1 - k_rho * k_rho)
    r01_perp, r01_para = fresnel(kz0, kz1, eps0, eps1)
    if kind == "half":
        return r01_perp, r01_para, 1.0 + r01_perp, 1.0 + r01_para, kz0
    kz2 = csqrt_down(k2 * k2 - k_rho * k_rho)
    r12_perp, r12_para = fresnel(kz1, kz2, eps1, eps2)
    phase = cmath.exp(-1j * 2.0 * kz1 * depth_m)
    down = cmath.exp(-1j * kz1 * depth_m)

    def reflected(r01: complex, r12: complex) -> complex:
        return (r01 + r12 * phase) / (1.0 + r01 * r12 * phase)

    def transmitted(r01: complex, r12: complex) -> complex:
        return (1.0 + r01) * (1.0 + r12) * down / (1.0 + r01 * r12 * phase)

    return (
        reflected(r01_perp, r12_perp),
        reflected(r01_para, r12_para),
        transmitted(r01_perp, r12_perp),
        transmitted(r01_para, r12_para),
        kz0,
    )


def hertzian_ex(x_m: float, z_m: float, k: complex) -> complex:
    """Ex of a unit x-directed Hertzian dipole at the origin, in free space.

    Observation is (x, 0, z). The formula is the standard near-field dipole
    (Balanis), rotated onto x. It is the reference for the PEC image test.
    """
    r = math.hypot(x_m, z_m)
    if r == 0.0:
        raise ValueError("observation coincides with the dipole")
    cos_psi = x_m / r
    sin_psi = abs(z_m) / r
    phase = cmath.exp(-1j * k * r)
    kr = k * r
    e_r = (
        ETA0_OHM
        * cos_psi
        * phase
        / (2.0 * math.pi * r * r)
        * (1.0 + 1.0 / (1j * kr))
    )
    e_psi = (
        1j
        * ETA0_OHM
        * k
        * sin_psi
        * phase
        / (4.0 * math.pi * r)
        * (1.0 + 1.0 / (1j * kr) - 1.0 / (kr * kr))
    )
    return e_r * cos_psi + e_psi * (-z_m / r)


def _inner_over_r(
    v: float,
    xi: float,
    delta: float,
    radius: float,
    a0: float,
    a1: float,
) -> float:
    """∫_0^Δ (a0 + a1 u) / sqrt((xi + u - v)^2 + a^2) du."""
    # τ = xi + u - v. At u=0, τ=xi-v. At u=Δ, τ=xi+Δ-v.
    # u = τ - xi + v, du = dτ
    # a0 + a1 u = a0 + a1 (τ - xi + v) = A + a1 τ, A = a0 + a1 (v - xi)
    slope = a1
    intercept = a0 + a1 * (v - xi)
    tau_lo = xi - v
    tau_hi = xi + delta - v

    def primitive(tau: float) -> float:
        radial = math.hypot(tau, radius)
        return intercept * math.log(tau + radial) + slope * radial

    return primitive(tau_hi) - primitive(tau_lo)


def _double_green(
    xi: float,
    delta: float,
    radius: float,
    k: complex,
    shape_u: tuple[float, float],
    shape_v: tuple[float, float],
    order_outer: int,
    order_dynamic: int,
) -> complex:
    """∫_0^Δ ∫_0^Δ shape_u(u) shape_v(v) exp(-j k R)/(4π R) du dv.

    shape = (a0, a1) means a0 + a1 * coordinate. R uses xi + u - v.
    """
    a0, a1 = shape_u
    b0, b1 = shape_v
    static = 0.0
    for v, weight in _mapped(order_outer, 0.0, delta):
        inner = _inner_over_r(v, xi, delta, radius, a0, a1)
        static += weight * (b0 + b1 * v) * inner
    acc = static / (4.0 * math.pi)
    if k == 0:
        return acc
    dynamic = 0.0j
    for u, wu in _mapped(order_dynamic, 0.0, delta):
        su = a0 + a1 * u
        for v, wv in _mapped(order_dynamic, 0.0, delta):
            rel = xi + u - v
            radial = math.hypot(rel, radius)
            smooth = (cmath.exp(-1j * k * radial) - 1.0) / (4.0 * math.pi * radial)
            dynamic += wu * wv * su * (b0 + b1 * v) * smooth
    return acc + dynamic


def _require_odd_segments(n_seg: int) -> int:
    if n_seg < 3 or n_seg % 2 == 0:
        raise ValueError("n_seg must be an odd integer >= 3")
    return n_seg


def direct_toeplitz(frequency_hz: float, n_seg: int, length_m: float, radius: float) -> list[complex]:
    """First row of the free-space rooftop Galerkin matrix, in ohm.

    Unknowns are the interior node currents. The wire is split into n_seg
    segments, so the row length is n_seg - 1.
    """
    freq = _positive("frequency_hz", frequency_hz)
    n_seg = _require_odd_segments(n_seg)
    length = _positive("length_m", length_m)
    wire = _positive("radius", radius)
    delta = length / n_seg
    omega = 2.0 * math.pi * freq
    k = complex(omega / C_M_S, 0.0)
    left = (0.0, 1.0 / delta)
    right = (1.0, -1.0 / delta)
    flat = (1.0, 0.0)
    n_basis = n_seg - 1
    cache: dict[tuple[float, str], complex] = {}

    def moment(xi: float, shape_u: tuple[float, float], shape_v: tuple[float, float]) -> complex:
        key = (round(xi, 12), f"{shape_u}-{shape_v}")
        found = cache.get(key)
        if found is None:
            outer = 28 if abs(xi) <= 2.0 * delta else 12
            dynamic = 8 if abs(xi) <= 2.0 * delta else 5
            found = _double_green(xi, delta, wire, k, shape_u, shape_v, outer, dynamic)
            cache[key] = found
        return found

    halves = ((-1, left, 1.0), (0, right, -1.0))
    row: list[complex] = []
    for lag in range(n_basis):
        vector = 0.0j
        charge = 0.0j
        for seg_t, shape_t, sig_t in ((lag - 1, left, 1.0), (lag, right, -1.0)):
            for seg_s, shape_s, sig_s in halves:
                xi = (seg_t - seg_s) * delta
                vector += moment(xi, shape_t, shape_s)
                charge += (sig_t / delta) * (sig_s / delta) * moment(xi, flat, flat)
        row.append(1j * omega * MU0 * vector + charge / (1j * omega * EPS0))
    return row


def _rho_grid(length_m: float, height_m: float) -> list[float]:
    step_near = max(height_m / 10.0, 0.0015)
    limit = length_m + length_m / N_BASELINE
    rhos = [0.0]
    value = 0.0
    while value < limit - 1e-12:
        if value < 0.40:
            value += step_near
        elif value < 2.0:
            value += 0.04
        else:
            value += 0.12
        rhos.append(min(value, limit))
    return rhos


# Production tail step on the real k_rho axis. The dense check uses N_PER_CYCLE.
PROD_DK = 0.30


def _spectral_weights(
    frequency_hz: float,
    stack: Stack,
    n_per_cycle: int,
    tail_nepers: float,
    dk: float | None = None,
) -> tuple[list[complex], list[complex], list[complex]]:
    """Complex kρ samples and the J0 and J2 weights, path Jacobian included."""
    omega = 2.0 * math.pi * frequency_hz
    k0 = complex(omega / C_M_S, 0.0)
    eps0 = complex(EPS0, 0.0)
    if stack.kind == "free":
        return [], [], []
    k1 = k_medium(frequency_hz, stack.eps_r, stack.tan_d)
    if stack.kind == "two":
        k2 = k_medium(frequency_hz, stack.eps_r2, stack.tan_d2)
        eps2 = EPS0 * complex(stack.eps_r2, -stack.eps_r2 * stack.tan_d2)
        eps_max = max(stack.eps_r, stack.eps_r2)
    else:
        k2 = k1
        eps2 = EPS0 * complex(stack.eps_r, -stack.eps_r * stack.tan_d)
        eps_max = stack.eps_r
    eps1 = EPS0 * complex(stack.eps_r, -stack.eps_r * stack.tan_d)
    k_end = (1.40 * abs(k0) * math.sqrt(eps_max)) + 0.25
    bow = BOW_FRACTION * abs(k0)
    height = stack.height_m
    ks: list[complex] = []
    w0: list[complex] = []
    w2: list[complex] = []

    def absorb(k_rho: complex, dk: complex) -> None:
        r_perp, r_para, _t_perp, _t_para, kz0 = stack_response(
            k_rho, k0, k1, k2, eps0, eps1, eps2, stack.depth_m, stack.kind
        )
        gamma = (kz0 * kz0) / (k0 * k0)
        phase = cmath.exp(-1j * kz0 * (2.0 * height))
        pref = (-1j * omega * MU0 * phase) / (2j * kz0 * 4.0 * math.pi) * k_rho * dk
        w0.append(pref * (r_perp + gamma * r_para))
        w2.append(pref * (r_perp - gamma * r_para))
        ks.append(k_rho)

    for node, weight in gauss_legendre(BOW_ORDER):
        t = 0.5 * (node + 1.0)
        dt = 0.5 * weight
        k_rho = k_end * t + 1j * bow * math.sin(math.pi * t)
        dk_dt = k_end + 1j * bow * math.pi * math.cos(math.pi * t)
        absorb(k_rho, dk_dt * dt)

    if dk is None:
        dk = (2.0 * math.pi) / (n_per_cycle * LENGTH_M)
    k_tail = max(k_end + dk, tail_nepers / (2.0 * height))
    k_real = k_end + 0.5 * dk
    while k_real < k_tail:
        absorb(complex(k_real, 0.0), complex(dk, 0.0))
        k_real += dk
    return ks, w0, w2


def reflected_kernel(
    frequency_hz: float,
    stack: Stack,
    rhos: Sequence[float],
    n_per_cycle: int = N_PER_CYCLE,
    tail_nepers: float = TAIL_NEPERS,
    dk: float | None = None,
) -> list[complex]:
    """Reflected Ex per unit ampere-metre at each lateral distance."""
    if stack.kind == "free":
        return [0.0j for _ in rhos]
    ks, w0, w2 = _spectral_weights(
        frequency_hz,
        stack,
        n_per_cycle,
        tail_nepers,
        dk=dk,
    )
    values = [0.0j for _ in rhos]
    for k_rho, a0, a2 in zip(ks, w0, w2):
        if k_rho.imag == 0.0 and k_rho.real >= 0.0:
            kr = k_rho.real
            for index, rho in enumerate(rhos):
                if rho == 0.0:
                    values[index] += a0
                else:
                    j0, j2 = _bessel_j0_j2_real(kr * rho)
                    values[index] += a0 * j0 + a2 * j2
        else:
            for index, rho in enumerate(rhos):
                if rho == 0.0:
                    values[index] += a0
                else:
                    j0, j2 = bessel_j0_j2(k_rho * rho)
                    values[index] += a0 * j0 + a2 * j2
    return values


def _interp(grid: Sequence[float], values: Sequence[complex], rho: float) -> complex:
    if rho <= grid[0]:
        return values[0]
    if rho >= grid[-1]:
        return values[-1]
    lo = 0
    hi = len(grid) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if grid[mid] <= rho:
            lo = mid
        else:
            hi = mid
    span = grid[hi] - grid[lo]
    frac = (rho - grid[lo]) / span
    return values[lo] * (1.0 - frac) + values[hi] * frac


def _reflectionless(stack: Stack) -> bool:
    """True when every interface coefficient is identically zero."""
    if stack.kind == "free":
        return True
    if stack.eps_r == 1.0 and stack.tan_d == 0.0 and stack.kind == "half":
        return True
    return (
        stack.kind == "two"
        and stack.eps_r == 1.0
        and stack.tan_d == 0.0
        and stack.eps_r2 == 1.0
        and stack.tan_d2 == 0.0
    )


def _stack_key(stack: Stack) -> tuple[object, ...]:
    return (
        stack.kind,
        stack.eps_r,
        stack.tan_d,
        stack.height_m,
        stack.depth_m,
        stack.eps_r2,
        stack.tan_d2,
    )


def _production_rhos(length_m: float, height_m: float) -> list[float]:
    """ρ samples. Near step tracks the image height; the far tail is coarser."""
    near = min(max(height_m / 5.0, 0.004), 0.012)
    limit = length_m + length_m / N_BASELINE
    rhos = [0.0]
    value = 0.0
    while value < limit - 1.0e-12:
        if value < 0.50:
            value += near
        elif value < 2.0:
            value += 0.05
        else:
            value += 0.25
        rhos.append(min(value, limit))
    unique = [rhos[0]]
    for sample in rhos[1:]:
        if sample > unique[-1] + 1.0e-12:
            unique.append(sample)
    return unique


def _overlap_weight(
    tau: float,
    delta: float,
    a0: float,
    a1: float,
    b0: float,
    b1: float,
) -> float:
    """∫ shape_u shape_v along the diagonal u - v = tau."""
    if tau >= 0.0:
        span = delta - tau
        alpha = a0 + a1 * tau
        return (
            alpha * b0 * span
            + (alpha * b1 + a1 * b0) * span * span / 2.0
            + a1 * b1 * span * span * span / 3.0
        )
    sigma = -tau
    span = delta - sigma
    beta = b0 + b1 * sigma
    return (
        a0 * beta * span
        + (a0 * b1 + a1 * beta) * span * span / 2.0
        + a1 * b1 * span * span * span / 3.0
    )


def _project_kernel(
    kernel: Sequence[complex],
    rhos: Sequence[float],
    n_seg: int,
    length_m: float,
) -> list[complex]:
    """Rooftop Galerkin row of -∫∫ Λ K Λ. K is linearly interpolated in ρ."""
    delta = length_m / n_seg
    n_basis = n_seg - 1
    left_shape = (0.0, 1.0 / delta)
    right_shape = (1.0, -1.0 / delta)
    gl = gauss_legendre(3)

    def interpolated(rho: float) -> complex:
        if rho <= rhos[0]:
            return kernel[0]
        if rho >= rhos[-1]:
            return kernel[-1]
        lo = 0
        hi = len(rhos) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if rhos[mid] <= rho:
                lo = mid
            else:
                hi = mid
        frac = (rho - rhos[lo]) / (rhos[hi] - rhos[lo])
        return kernel[lo] * (1.0 - frac) + kernel[hi] * frac

    def integrate(xi: float, a0: float, a1: float, b0: float, b1: float) -> complex:
        points = {-delta, delta, 0.0}
        kink = -xi
        if -delta <= kink <= delta:
            points.add(kink)
        for rho in rhos:
            for tau in (rho - xi, -rho - xi):
                if -delta <= tau <= delta:
                    points.add(tau)
        ordered = sorted(points)
        acc = 0.0j
        for tau0, tau1 in zip(ordered, ordered[1:]):
            if tau1 - tau0 < 1.0e-14:
                continue
            cell = 0.0j
            half = 0.5 * (tau1 - tau0)
            mid = 0.5 * (tau1 + tau0)
            for node, weight in gl:
                tau = mid + half * node
                cell += weight * half * _overlap_weight(tau, delta, a0, a1, b0, b1) * interpolated(
                    abs(xi + tau)
                )
            acc += cell
        return acc

    row: list[complex] = []
    for lag in range(n_basis):
        acc = 0.0j
        for seg_t, shape_t in ((lag - 1, left_shape), (lag, right_shape)):
            for seg_s, shape_s in ((-1, left_shape), (0, right_shape)):
                xi = (seg_t - seg_s) * delta
                acc += integrate(xi, shape_t[0], shape_t[1], shape_s[0], shape_s[1])
        row.append(-acc)
    return row


_ROW_CACHE: dict[tuple[object, ...], tuple[complex, ...]] = {}


def reflected_toeplitz(
    frequency_hz: float,
    stack: Stack,
    n_seg: int,
    length_m: float,
    n_per_cycle: int = N_PER_CYCLE,
    kernel: str = "fast",
) -> list[complex]:
    """First row of the reflected rooftop matrix, in ohm. Zero in free space."""
    n_seg = _require_odd_segments(n_seg)
    length = _positive("length_m", length_m)
    freq = _positive("frequency_hz", frequency_hz)
    n_basis = n_seg - 1
    if _reflectionless(stack):
        return [0.0j for _ in range(n_basis)]
    key = (freq, _stack_key(stack), n_seg, length, kernel, n_per_cycle)
    cached = _ROW_CACHE.get(key)
    if cached is not None:
        return list(cached)
    if kernel == "dense":
        grid = _rho_grid(length, stack.height_m)
        sampled = reflected_kernel(freq, stack, grid, n_per_cycle=n_per_cycle)
    elif kernel == "fast":
        grid = _production_rhos(length, stack.height_m)
        sampled = reflected_kernel(freq, stack, grid, dk=PROD_DK)
    else:
        raise ValueError("kernel must be fast or dense")
    row = _project_kernel(sampled, grid, n_seg, length)
    _ROW_CACHE[key] = tuple(row)
    return row


def solve_dense(matrix_row: Sequence[complex], rhs: Sequence[complex]) -> list[complex]:
    """Solve a symmetric Toeplitz system given by its first row."""
    n = len(matrix_row)
    if len(rhs) != n:
        raise ValueError("rhs length does not match the matrix")
    matrix = [[matrix_row[abs(i - j)] for j in range(n)] for i in range(n)]
    vector = list(rhs)
    for col in range(n):
        pivot = col
        best = abs(matrix[col][col])
        for row in range(col + 1, n):
            mag = abs(matrix[row][col])
            if mag > best:
                best = mag
                pivot = row
        if best == 0.0:
            raise ValueError("impedance matrix is singular")
        if pivot != col:
            matrix[col], matrix[pivot] = matrix[pivot], matrix[col]
            vector[col], vector[pivot] = vector[pivot], vector[col]
        scale = matrix[col][col]
        for row in range(col + 1, n):
            factor = matrix[row][col] / scale
            if factor == 0:
                continue
            for column in range(col, n):
                matrix[row][column] -= factor * matrix[col][column]
            vector[row] -= factor * vector[col]
    solved = [0.0j] * n
    for row in range(n - 1, -1, -1):
        total = vector[row]
        for column in range(row + 1, n):
            total -= matrix[row][column] * solved[column]
        solved[row] = total / matrix[row][row]
    return solved


def basis_nodes(length_m: float, n_seg: int) -> tuple[tuple[float, ...], float]:
    """Interior node coordinates and the segment length. Ends are not unknowns."""
    delta = length_m / n_seg
    nodes = tuple(-0.5 * length_m + (index + 1) * delta for index in range(n_seg - 1))
    return nodes, delta


def feed_pair(n_seg: int) -> tuple[int, int]:
    """Basis indices that straddle the center gap. n_seg is odd, so no node is at x = 0."""
    return n_seg // 2 - 1, n_seg // 2


def gap_current(currents: Sequence[complex], n_seg: int) -> complex:
    left, right = feed_pair(n_seg)
    return 0.5 * (currents[left] + currents[right])


def current_symmetry(currents: Sequence[complex]) -> float:
    peak = max(abs(value) for value in currents)
    if peak == 0.0:
        return 0.0
    n = len(currents)
    mismatch = max(abs(currents[i] - currents[n - 1 - i]) for i in range(n))
    return mismatch / peak


def _exp_int_u(slope: complex, length: float) -> complex:
    """∫_0^L u exp(slope u) du."""
    if abs(slope) * length < 1.0e-8:
        return 0.5 * length * length
    phase = cmath.exp(slope * length)
    return phase * (slope * length - 1.0) / (slope * slope) + 1.0 / (slope * slope)


def rooftop_spectrum(currents: Sequence[complex], nodes: Sequence[float], delta: float, kx: float) -> complex:
    """∫ I(x) exp(j kx x) dx for the rooftop expansion of I."""
    if abs(kx) * delta < 1.0e-8:
        return sum(currents) * delta
    slope = 1j * kx
    acc = 0.0j
    moment = _exp_int_u(slope, delta)
    for current, node in zip(currents, nodes):
        left = cmath.exp(slope * (node - delta)) * moment / delta
        direct = cmath.exp(slope * node)
        pulse = (cmath.exp(slope * delta) - 1.0) / slope
        right = direct * (pulse - moment / delta)
        acc += current * (left + right)
    return acc


@dataclass(frozen=True)
class Pattern:
    p_in_w: float
    p_sky_w: float
    f_sky: float
    u_zenith: float
    u_peak: float
    symmetry: float
    power_ratio: float
    zenith_factor: float


def _media(frequency_hz: float, stack: Stack) -> tuple[complex, complex, complex, complex, complex, complex]:
    k0 = complex(2.0 * math.pi * frequency_hz / C_M_S, 0.0)
    eps0 = complex(EPS0, 0.0)
    if stack.kind == "free":
        return k0, k0, k0, eps0, eps0, eps0
    k1 = k_medium(frequency_hz, stack.eps_r, stack.tan_d)
    eps1 = EPS0 * complex(stack.eps_r, -stack.eps_r * stack.tan_d)
    if stack.kind == "two":
        k2 = k_medium(frequency_hz, stack.eps_r2, stack.tan_d2)
        eps2 = EPS0 * complex(stack.eps_r2, -stack.eps_r2 * stack.tan_d2)
    else:
        k2 = k1
        eps2 = eps1
    return k0, k1, k2, eps0, eps1, eps2


def zenith_factor(frequency_hz: float, stack: Stack) -> complex:
    """Far-field multiplier at zenith, exp(jkh) + R_para exp(-jkh)."""
    k0, k1, k2, eps0, eps1, eps2 = _media(frequency_hz, stack)
    _rp, r_para, _tp, _ta, _kz = stack_response(
        0.0j, k0, k1, k2, eps0, eps1, eps2, stack.depth_m, stack.kind
    )
    direct = cmath.exp(1j * k0 * stack.height_m)
    image = cmath.exp(-1j * k0 * stack.height_m)
    return direct + r_para * image


def radiate(
    frequency_hz: float,
    stack: Stack,
    currents: Sequence[complex],
    nodes: Sequence[float],
    delta: float,
    n_seg: int,
    n_theta: int = 16,
    n_phi: int = 8,
) -> Pattern:
    """Sky power from the upper-hemisphere far field.

    Over a stack, P_ground = P_in - P_sky. The wire is PEC, so dielectric loss
    and any surface-wave power sit in that remainder. They are not a separate
    far-field flux. In free space the same kernel is integrated over the sphere.
    """
    freq = _positive("frequency_hz", frequency_hz)
    igap = gap_current(currents, n_seg)
    p_in = 0.5 * igap.real
    k0, k1, k2, eps0, eps1, eps2 = _media(freq, stack)
    eta = ETA0_OHM
    height = stack.height_m
    symmetry = current_symmetry(currents)
    theta_hi = math.pi if stack.kind == "free" else 0.5 * math.pi

    def intensity(theta: float, phi: float) -> float:
        cos_t = math.cos(theta)
        sin_t = math.sin(theta)
        k_rho = float(k0.real) * sin_t
        r_perp, r_para, _tp, _ta, _kz = stack_response(
            complex(k_rho, 0.0), k0, k1, k2, eps0, eps1, eps2, stack.depth_m, stack.kind
        )
        spectrum = rooftop_spectrum(currents, nodes, delta, k_rho * math.cos(phi))
        direct = cmath.exp(1j * k0 * height * cos_t)
        image = cmath.exp(-1j * k0 * height * cos_t)
        pref = 1j * eta * k0 * spectrum / (4.0 * math.pi)
        e_theta = pref * cos_t * math.cos(phi) * (direct + r_para * image)
        e_phi = pref * (-math.sin(phi)) * (direct + r_perp * image)
        return 0.5 * (abs(e_theta) ** 2 + abs(e_phi) ** 2) / eta

    def hemisphere(theta_limit: float) -> tuple[float, float]:
        power = 0.0
        peak = 0.0
        for theta, w_theta in _mapped(n_theta, 0.0, theta_limit):
            ring = 0.0
            for phi, w_phi in _mapped(n_phi, 0.0, 0.5 * math.pi):
                value = intensity(theta, phi)
                if value > peak and theta <= 0.5 * math.pi + 1.0e-12:
                    peak = value
                ring += w_phi * value
            power += w_theta * math.sin(theta) * ring * 4.0
        return power, peak

    u_zenith = intensity(0.0, 0.0)
    if stack.kind == "free":
        p_full, u_peak = hemisphere(math.pi)
        p_sky, u_upper = hemisphere(0.5 * math.pi)
        u_peak = max(u_peak, u_upper, u_zenith)
        f_sky = p_sky / p_full if p_full else 0.0
        ratio = p_full / p_in if p_in else 0.0
    else:
        p_sky, u_peak = hemisphere(theta_hi)
        u_peak = max(u_peak, u_zenith)
        f_sky = p_sky / p_in if p_in else 0.0
        ratio = f_sky
    return Pattern(
        p_in,
        p_sky,
        f_sky,
        u_zenith,
        u_peak,
        symmetry,
        ratio,
        abs(zenith_factor(freq, stack)),
    )


_DIRECT_CACHE: dict[tuple[float, int, float, float], tuple[complex, ...]] = {}
_DRIVE_CACHE: dict[tuple[object, ...], "Drive"] = {}
_HELPER_CACHE: dict[tuple[object, ...], object] = {}


def clear_solver_cache() -> None:
    """Drop cached drives and rollup helpers. Matrix rows stay keyed by their inputs."""
    _DRIVE_CACHE.clear()
    _HELPER_CACHE.clear()


def _helper_once(key: tuple[object, ...], factory):
    if key not in _HELPER_CACHE:
        _HELPER_CACHE[key] = factory()
    return _HELPER_CACHE[key]


def cached_direct(frequency_hz: float, n_seg: int, length_m: float, radius: float) -> list[complex]:
    key = (frequency_hz, n_seg, length_m, radius)
    found = _DIRECT_CACHE.get(key)
    if found is None:
        found = tuple(direct_toeplitz(frequency_hz, n_seg, length_m, radius))
        _DIRECT_CACHE[key] = found
    return list(found)


@dataclass(frozen=True)
class Drive:
    frequency_hz: float
    n_seg: int
    z_in: complex
    currents: tuple[complex, ...]
    nodes: tuple[float, ...]
    pattern: Pattern
    stack: Stack


def solve_drive(
    frequency_hz: float,
    stack: Stack,
    n_seg: int = N_BASELINE,
    length_m: float = LENGTH_M,
    radius: float = RADIUS_M,
    n_per_cycle: int = N_PER_CYCLE,
    with_pattern: bool = True,
    kernel: str = "fast",
) -> Drive:
    """Delta-gap rooftop MoM. V = 1 V, shared by the two bases at the center gap."""
    n_seg = _require_odd_segments(n_seg)
    cache_key = (
        frequency_hz,
        _stack_key(stack),
        stack.label,
        n_seg,
        length_m,
        radius,
        n_per_cycle,
        with_pattern,
        kernel,
    )
    cached = _DRIVE_CACHE.get(cache_key)
    if cached is not None:
        return cached
    direct = cached_direct(frequency_hz, n_seg, length_m, radius)
    reflected = reflected_toeplitz(
        frequency_hz,
        stack,
        n_seg,
        length_m,
        n_per_cycle=n_per_cycle,
        kernel=kernel,
    )
    row = [direct[i] + reflected[i] for i in range(len(direct))]
    rhs = [0.0j] * len(row)
    left, right = feed_pair(n_seg)
    rhs[left] = 0.5 + 0.0j
    rhs[right] = 0.5 + 0.0j
    currents = tuple(solve_dense(row, rhs))
    nodes, delta = basis_nodes(length_m, n_seg)
    igap = gap_current(currents, n_seg)
    if igap == 0:
        raise ValueError("gap current is zero")
    z_in = 1.0 / igap
    if with_pattern:
        pattern = radiate(frequency_hz, stack, currents, nodes, delta, n_seg)
    else:
        pattern = Pattern(
            0.5 * igap.real,
            0.0,
            0.0,
            0.0,
            0.0,
            current_symmetry(currents),
            0.0,
            0.0,
        )
    drive = Drive(frequency_hz, n_seg, z_in, currents, nodes, pattern, stack)
    _DRIVE_CACHE[cache_key] = drive
    return drive


def halfwave_hz(length_m: float = LENGTH_M) -> float:
    """Frequency at which the tip-to-tip length is λ/2 in free space."""
    return C_M_S / (2.0 * _positive("length_m", length_m))


def induced_emf_impedance(
    n_seg: int = N_BASELINE,
    length_m: float = LENGTH_M,
    radius: float = RADIUS_M,
) -> complex:
    """Reaction of a unit-feed sinusoidal current on the free-space rooftop matrix.

    This is the induced-EMF quantity compared with the textbook 73.1 + j42.5 ohm.
    The driven delta-gap solution is a different current and a different impedance.
    """
    n_seg = _require_odd_segments(n_seg)
    freq = halfwave_hz(length_m)
    row = direct_toeplitz(freq, n_seg, length_m, radius)
    n = len(row)
    delta = length_m / n_seg
    k = 2.0 * math.pi * freq / C_M_S
    samples = [
        math.sin(k * (0.5 * length_m - abs(-0.5 * length_m + (index + 1) * delta)))
        for index in range(n)
    ]
    acc = 0.0j
    for i in range(n):
        tested = 0.0j
        for j in range(n):
            tested += row[abs(i - j)] * samples[j]
        acc += samples[i] * tested
    igap = gap_current(samples, n_seg)
    return acc / (igap * igap)


RESONANCE_GRID_HZ: tuple[float, ...] = (4.0e6, 8.0e6, 11.0e6, 14.0e6, 17.0e6, 21.0e6, 26.0e6)
BISECT_STEPS = 6
OTHER_BISECT_STEPS = 3


def first_resonance(
    stack: Stack,
    n_seg: int = N_BASELINE,
    samples_hz: Sequence[float] | None = None,
    steps: int = BISECT_STEPS,
) -> tuple[float, complex]:
    """Lowest frequency where X crosses from negative to positive.

    The bracket is bisected `steps` times. The returned frequency is the
    midpoint of the final bracket, not a 1 Hz root.
    """
    grid = list(samples_hz) if samples_hz is not None else list(RESONANCE_GRID_HZ)
    reactances: list[tuple[float, float]] = []
    for freq in grid:
        z_in = solve_drive(freq, stack, n_seg=n_seg, with_pattern=False).z_in
        reactances.append((freq, z_in.imag))
    bracket: tuple[float, float] | None = None
    for (f0, x0), (f1, x1) in zip(reactances, reactances[1:]):
        if x0 < 0.0 <= x1:
            bracket = (f0, f1)
            break
    if bracket is None:
        raise ValueError(f"resonance not bracketed for {stack.label}")
    lo, hi = bracket
    for _ in range(steps):
        mid = 0.5 * (lo + hi)
        x_mid = solve_drive(mid, stack, n_seg=n_seg, with_pattern=False).z_in.imag
        if x_mid >= 0.0:
            hi = mid
        else:
            lo = mid
    return _finish_resonance(stack, lo, hi, n_seg)


def _finish_resonance(
    stack: Stack,
    lo: float,
    hi: float,
    n_seg: int,
) -> tuple[float, complex]:
    found = 0.5 * (lo + hi)
    z_at = solve_drive(found, stack, n_seg=n_seg, with_pattern=False).z_in
    return found, z_at


def _falsi_resonance(
    stack: Stack,
    f_neg: float,
    x_neg: float,
    f_pos: float,
    x_pos: float,
    steps: int,
    n_seg: int = N_BASELINE,
) -> tuple[float, complex]:
    """Regula falsi on a bracket where X(f_neg) < 0 <= X(f_pos).

    Each sample is kept. The returned frequency is the last sample, not an
    unevaluated midpoint.
    """
    found = 0.5 * (f_neg + f_pos)
    z_at = 0.0j
    for _ in range(steps):
        span = x_pos - x_neg
        if span == 0.0:
            mid = 0.5 * (f_neg + f_pos)
        else:
            mid = f_neg - x_neg * (f_pos - f_neg) / span
        if not (min(f_neg, f_pos) < mid < max(f_neg, f_pos)):
            mid = 0.5 * (f_neg + f_pos)
        z_at = solve_drive(mid, stack, n_seg=n_seg, with_pattern=False).z_in
        found = mid
        if z_at.imag >= 0.0:
            f_pos, x_pos = mid, z_at.imag
        else:
            f_neg, x_neg = mid, z_at.imag
    return found, z_at


def pec_image_ex(
    rho_m: float,
    height_m: float,
    frequency_hz: float,
    n_per_cycle: int = N_PER_CYCLE,
) -> tuple[complex, complex]:
    """Spectral Ex with R forced to -1, and the exact negative image field."""
    omega = 2.0 * math.pi * frequency_hz
    k0 = complex(omega / C_M_S, 0.0)
    k_end = 1.40 * abs(k0) + 0.25
    bow = BOW_FRACTION * abs(k0)
    weights0: list[complex] = []
    weights2: list[complex] = []
    samples: list[complex] = []

    def absorb(k_rho: complex, dk: complex) -> None:
        kz0 = csqrt_down(k0 * k0 - k_rho * k_rho)
        gamma = (kz0 * kz0) / (k0 * k0)
        phase = cmath.exp(-1j * kz0 * (2.0 * height_m))
        pref = (-1j * omega * MU0 * phase) / (2j * kz0 * 4.0 * math.pi) * k_rho * dk
        weights0.append(pref * (-1.0 + gamma * -1.0))
        weights2.append(pref * (-1.0 - gamma * -1.0))
        samples.append(k_rho)

    for node, weight in gauss_legendre(BOW_ORDER):
        t = 0.5 * (node + 1.0)
        dt = 0.5 * weight
        k_rho = k_end * t + 1j * bow * math.sin(math.pi * t)
        dk_dt = k_end + 1j * bow * math.pi * math.cos(math.pi * t)
        absorb(k_rho, dk_dt * dt)
    dk = (2.0 * math.pi) / (n_per_cycle * LENGTH_M)
    k_tail = max(k_end + dk, TAIL_NEPERS / (2.0 * height_m))
    k_real = k_end + 0.5 * dk
    while k_real < k_tail:
        absorb(complex(k_real, 0.0), complex(dk, 0.0))
        k_real += dk
    if rho_m == 0.0:
        acc = sum(weights0)
    else:
        acc = 0.0j
        for k_rho, a0, a2 in zip(samples, weights0, weights2):
            j0, j2 = bessel_j0_j2(k_rho * rho_m)
            acc += a0 * j0 + a2 * j2
    exact = -hertzian_ex(rho_m, 2.0 * height_m, complex(omega / C_M_S, 0.0))
    return acc, exact


NA = "na"
RESONANCE_DIGITS = 6


def bedrock_depth_stacks() -> tuple[Stack, ...]:
    """Regolith layers of 3, 5, and 10 m on bedrock eps_r = 7.5.

    These are the same stacks as the depth series in the study. The 5 m rows
    at bedrock eps_r = 7.0 and 8.0 are a separate permittivity span.
    """
    return tuple(
        two_layer(depth, EPS_BEDROCK, f"two_d{int(depth)}_eps7.5")
        for depth in LAYER_DEPTHS_M
    )


def study_stacks() -> tuple[Stack, ...]:
    """Free space, half-space sweeps, then regolith over bedrock. Baseline is half_eps3.00."""
    base = TAN_D_BASELINE
    height = HEIGHT_BASELINE_M
    stacks: list[Stack] = [
        free_space(),
        half_space(EPS_SURFACE, base, height, "half_eps2.05"),
        half_space(EPS_FARSIDE, base, height, "half_eps3.00"),
        half_space(EPS_CHANGE4_UPPER, base, height, "half_eps3.85"),
        half_space(EPS_FARSIDE, 0.001, height, "half_tand0.001"),
        half_space(EPS_FARSIDE, TAN_D_CHANGE4, height, "half_tand0.004"),
        half_space(EPS_FARSIDE, TAN_D_CHANGE6, height, "half_tand0.010"),
        half_space(EPS_FARSIDE, base, 0.01, "half_h0.01"),
        half_space(EPS_FARSIDE, base, 0.10, "half_h0.10"),
    ]
    stacks.extend(bedrock_depth_stacks())
    stacks.append(two_layer(5.0, 7.0, "two_d5_eps7.0"))
    stacks.append(two_layer(5.0, 8.0, "two_d5_eps8.0"))
    return tuple(stacks)


def convergence_frequencies_hz() -> tuple[float, ...]:
    """z = 51 and 30 MHz. Both are study frequencies."""
    return (observed_frequency_hz(Z_EVAL), 30.0e6)


def baseline_stack() -> Stack:
    return half_space(EPS_FARSIDE, TAN_D_BASELINE, HEIGHT_BASELINE_M, "half_eps3.00")


@dataclass(frozen=True)
class Record:
    record: str
    case: str
    kind: str
    eps_r: float
    tan_d: float
    height_m: float
    depth_m: float
    eps_r2: float
    tan_d2: float
    n_seg: int
    frequency_hz: float
    r_ohm: float
    x_ohm: float
    r_sin_ohm: float | None
    x_sin_ohm: float | None
    f_res_hz: float | None
    r_res_ohm: float | None
    x_res_ohm: float | None
    f_sky: float | None
    g_zenith: float | None
    a_eff_sky_m2: float | None
    a_eff_peak_m2: float | None
    t_a_k: float | None
    t_rx_ref_k: float | None
    divider: float | None
    sky_dominated: str
    ds_fullwave_mjy: float | None
    ds_e1_mjy: float | None
    a_e1_m2: float | None
    ds_placeholder_mjy: float | None
    symmetry: float
    power_ratio: float | None
    zenith_factor: float | None
    dr_dense_ohm: float | None
    dx_dense_ohm: float | None
    result_class: str


def _blank_record(**kwargs: object) -> Record:
    base: dict[str, object] = dict(
        record="spectrum",
        case="",
        kind="",
        eps_r=1.0,
        tan_d=0.0,
        height_m=0.0,
        depth_m=0.0,
        eps_r2=1.0,
        tan_d2=0.0,
        n_seg=N_BASELINE,
        frequency_hz=0.0,
        r_ohm=0.0,
        x_ohm=0.0,
        r_sin_ohm=None,
        x_sin_ohm=None,
        f_res_hz=None,
        r_res_ohm=None,
        x_res_ohm=None,
        f_sky=None,
        g_zenith=None,
        a_eff_sky_m2=None,
        a_eff_peak_m2=None,
        t_a_k=None,
        t_rx_ref_k=None,
        divider=None,
        sky_dominated=NA,
        ds_fullwave_mjy=None,
        ds_e1_mjy=None,
        a_e1_m2=None,
        ds_placeholder_mjy=None,
        symmetry=0.0,
        power_ratio=None,
        zenith_factor=None,
        dr_dense_ohm=None,
        dx_dense_ohm=None,
        result_class=RESULT_CLASS,
    )
    base.update(kwargs)
    return Record(**base)  # type: ignore[arg-type]


def _e1_anchors(frequency_hz: float) -> tuple[float, float, float]:
    row = build_row(require_option("E1"), FRONT_HIGH_Z, EPS_FARSIDE, frequency_hz)
    area = row.a_match_sky_lower_m2
    sensitivity = row.ds_highz_eta1_lower_mjy
    if sensitivity is None:
        raise ValueError("E1 high-Z sensitivity is missing")
    sky = system_temperature_k(frequency_hz)
    placeholder = point_source_rms_mjy(
        sky, A_EFF_M2, p32_element_count(), B_PS_HZ, T_INT_S
    )
    return area, sensitivity, placeholder


def _metrics(drive: Drive) -> tuple[float, float, float, float, float, float, str, float]:
    """Gain, areas, temperatures, divider, sky flag, and full-wave mJy."""
    freq = drive.frequency_hz
    resistance = drive.z_in.real
    if drive.pattern.p_in_w == 0.0:
        raise ValueError("accepted power is zero")
    lam = C_M_S / freq
    pin = drive.pattern.p_in_w
    a_sky = lam * lam * drive.pattern.u_zenith / pin
    a_peak = lam * lam * drive.pattern.u_peak / pin
    gain = 4.0 * math.pi * drive.pattern.u_zenith / pin
    sky = system_temperature_k(freq)
    antenna = drive.pattern.f_sky * sky + (1.0 - drive.pattern.f_sky) * T_MOON_K
    divider = divider_power_factor(drive.z_in, receiver_impedance(freq))
    referred = referred_receiver_temperature_k(resistance, divider)
    flag = "yes" if antenna > referred else "no"
    sensitivity = point_source_rms_mjy(
        antenna + referred,
        a_sky,
        p32_element_count(),
        B_PS_HZ,
        T_INT_S,
    )
    return gain, a_sky, a_peak, antenna, referred, divider, flag, sensitivity


def _stack_fields(stack: Stack) -> dict[str, object]:
    return dict(
        case=stack.label,
        kind=stack.kind,
        eps_r=stack.eps_r,
        tan_d=stack.tan_d,
        height_m=stack.height_m,
        depth_m=stack.depth_m if stack.kind == "two" else 0.0,
        eps_r2=stack.eps_r2 if stack.kind == "two" else 0.0,
        tan_d2=stack.tan_d2 if stack.kind == "two" else 0.0,
    )


@dataclass(frozen=True)
class SkyPoint:
    """One baseline-regolith drive reduced to the rollup quantities."""

    frequency_hz: float
    n_seg: int
    z_in: complex
    f_sky: float
    a_eff_sky_m2: float
    ds_fullwave_mjy: float
    sky_dominated: str


@dataclass(frozen=True)
class LayerRms:
    """P32 high-Z rms for one regolith-over-bedrock stack."""

    case: str
    depth_m: float
    frequency_hz: float
    rms_mjy: float


def _driven_record(
    drive: Drive,
    record: str,
    found: float | None = None,
    z_res: complex | None = None,
) -> Record:
    gain, a_sky, a_peak, antenna, referred, divider, flag, sensitivity = _metrics(drive)
    area_e1, ds_e1, ds_placeholder = _e1_anchors(drive.frequency_hz)
    return _blank_record(
        record=record,
        **_stack_fields(drive.stack),
        n_seg=drive.n_seg,
        frequency_hz=drive.frequency_hz,
        r_ohm=drive.z_in.real,
        x_ohm=drive.z_in.imag,
        f_res_hz=found,
        r_res_ohm=None if z_res is None else z_res.real,
        x_res_ohm=None if z_res is None else z_res.imag,
        f_sky=drive.pattern.f_sky,
        g_zenith=gain,
        a_eff_sky_m2=a_sky,
        a_eff_peak_m2=a_peak,
        t_a_k=antenna,
        t_rx_ref_k=referred,
        divider=divider,
        sky_dominated=flag,
        ds_fullwave_mjy=sensitivity,
        ds_e1_mjy=ds_e1,
        a_e1_m2=area_e1,
        ds_placeholder_mjy=ds_placeholder,
        symmetry=drive.pattern.symmetry,
        power_ratio=drive.pattern.power_ratio,
        zenith_factor=drive.pattern.zenith_factor,
    )


def comparison_anchors(frequency_hz: float) -> tuple[float, float, float]:
    """Analytic E1 sky-side area, E1 high-Z rms, and the DEC-005 placeholder rms."""
    frequency = float(frequency_hz)

    def load() -> tuple[float, float, float]:
        return _e1_anchors(frequency)

    return _helper_once(("anchors", frequency), load)


def baseline_point(frequency_hz: float, n_seg: int = N_BASELINE) -> SkyPoint:
    """Cached baseline-regolith drive. Does not run the study sweep."""
    frequency = float(frequency_hz)
    segments = _require_odd_segments(n_seg)

    def load() -> SkyPoint:
        drive = solve_drive(frequency, baseline_stack(), n_seg=segments, with_pattern=True)
        _gain, area, _peak, _antenna, _referred, _divider, flag, sensitivity = _metrics(drive)
        return SkyPoint(
            drive.frequency_hz,
            drive.n_seg,
            drive.z_in,
            drive.pattern.f_sky,
            area,
            sensitivity,
            flag,
        )

    return _helper_once(("baseline_point", frequency, segments), load)


def baseline_resonance(n_seg: int = N_BASELINE) -> tuple[float, complex]:
    """Cached first reactance zero on the baseline regolith. N = 25 uses six bisections."""
    segments = _require_odd_segments(n_seg)

    def load() -> tuple[float, complex]:
        return first_resonance(baseline_stack(), n_seg=segments, steps=BISECT_STEPS)

    return _helper_once(("baseline_resonance", segments, BISECT_STEPS), load)


def two_layer_depth_rms(frequency_hz: float | None = None) -> tuple[LayerRms, ...]:
    """P32 high-Z rms at 3, 5, and 10 m over bedrock eps_r = 7.5."""
    frequency = observed_frequency_hz(Z_EVAL) if frequency_hz is None else float(frequency_hz)

    def load() -> tuple[LayerRms, ...]:
        rows: list[LayerRms] = []
        for stack in bedrock_depth_stacks():
            drive = solve_drive(frequency, stack, n_seg=N_BASELINE, with_pattern=True)
            sensitivity = _metrics(drive)[7]
            rows.append(LayerRms(stack.label, stack.depth_m, frequency, sensitivity))
        return tuple(rows)

    return _helper_once(("two_layer_depth_rms", frequency), load)


def two_layer_rms_span(frequency_hz: float | None = None) -> tuple[LayerRms, LayerRms]:
    """Minimum and maximum of the 3, 5, and 10 m bedrock-eps_r = 7.5 series."""
    rows = two_layer_depth_rms(frequency_hz)
    low = min(rows, key=lambda item: item.rms_mjy)
    high = max(rows, key=lambda item: item.rms_mjy)
    return low, high


def evaluate_study() -> tuple[Record, ...]:
    """Validation rows, the study spectra, then the baseline-regolith mesh table."""
    records: list[Record] = []
    freq_half = halfwave_hz()
    for n_seg in N_MESH:
        drive = solve_drive(freq_half, free_space(), n_seg=n_seg, with_pattern=True)
        reaction = induced_emf_impedance(n_seg)
        gain, a_sky, a_peak, antenna, referred, divider, flag, sensitivity = _metrics(drive)
        _area_e1, ds_e1, ds_placeholder = _e1_anchors(freq_half)
        records.append(
            _blank_record(
                record="validation",
                case="free_halfwave",
                kind="free",
                n_seg=n_seg,
                frequency_hz=freq_half,
                r_ohm=drive.z_in.real,
                x_ohm=drive.z_in.imag,
                r_sin_ohm=reaction.real,
                x_sin_ohm=reaction.imag,
                f_sky=drive.pattern.f_sky,
                g_zenith=gain,
                a_eff_sky_m2=a_sky,
                a_eff_peak_m2=a_peak,
                t_a_k=antenna,
                t_rx_ref_k=referred,
                divider=divider,
                sky_dominated=flag,
                ds_fullwave_mjy=sensitivity,
                ds_e1_mjy=ds_e1,
                a_e1_m2=_area_e1,
                ds_placeholder_mjy=ds_placeholder,
                symmetry=drive.pattern.symmetry,
                power_ratio=drive.pattern.power_ratio,
                zenith_factor=drive.pattern.zenith_factor,
            )
        )

    dense = solve_drive(
        30.0e6,
        baseline_stack(),
        n_seg=N_BASELINE,
        with_pattern=False,
        kernel="dense",
    )
    fast = solve_drive(
        30.0e6,
        baseline_stack(),
        n_seg=N_BASELINE,
        with_pattern=False,
        kernel="fast",
    )
    records.append(
        _blank_record(
            record="quadrature",
            **_stack_fields(baseline_stack()),
            n_seg=N_BASELINE,
            frequency_hz=30.0e6,
            r_ohm=fast.z_in.real,
            x_ohm=fast.z_in.imag,
            symmetry=fast.pattern.symmetry,
            dr_dense_ohm=fast.z_in.real - dense.z_in.real,
            dx_dense_ohm=fast.z_in.imag - dense.z_in.imag,
        )
    )

    frequencies = study_frequencies_hz()

    def append_spectrum(drive: Drive, found: float, z_res: complex) -> None:
        records.append(_driven_record(drive, "spectrum", found, z_res))

    for stack in study_stacks():
        if stack.label in {"free", "half_eps3.00"}:
            found, z_res = first_resonance(stack, steps=BISECT_STEPS)
            for freq in frequencies:
                append_spectrum(solve_drive(freq, stack, with_pattern=True), found, z_res)
            continue
        drives = [solve_drive(freq, stack, with_pattern=True) for freq in frequencies]
        bracket: tuple[Drive, Drive] | None = None
        for left, right in zip(drives, drives[1:]):
            if left.z_in.imag < 0.0 <= right.z_in.imag:
                bracket = (left, right)
                break
        if bracket is None:
            found, z_res = first_resonance(stack, steps=OTHER_BISECT_STEPS)
        else:
            low, high = bracket
            found, z_res = _falsi_resonance(
                stack,
                low.frequency_hz,
                low.z_in.imag,
                high.frequency_hz,
                high.z_in.imag,
                OTHER_BISECT_STEPS,
            )
        for drive in drives:
            append_spectrum(drive, found, z_res)
    # N = 25 hits the production drives cached above. N = 15 and N = 35 are extra.
    baseline = baseline_stack()
    for freq in convergence_frequencies_hz():
        for n_seg in N_MESH:
            drive = solve_drive(freq, baseline, n_seg=n_seg, with_pattern=True)
            records.append(_driven_record(drive, "convergence"))
    return tuple(records)


CSV_HEADERS: tuple[str, ...] = (
    "record",
    "case",
    "kind",
    "eps_r",
    "tan_d",
    "height_m",
    "depth_m",
    "eps_r2",
    "tan_d2",
    "n_seg",
    "frequency_mhz",
    "r_ohm",
    "x_ohm",
    "r_sin_ohm",
    "x_sin_ohm",
    "f_res_mhz",
    "r_res_ohm",
    "x_res_ohm",
    "f_sky",
    "g_zenith",
    "a_eff_sky_m2",
    "a_eff_peak_m2",
    "t_a_k",
    "t_rx_ref_k",
    "divider",
    "sky_dominated",
    "ds_fullwave_mjy",
    "ds_e1_mjy",
    "a_e1_m2",
    "ds_placeholder_mjy",
    "symmetry",
    "power_ratio",
    "zenith_factor",
    "dr_dense_ohm",
    "dx_dense_ohm",
    "result_class",
)


def _fmt_opt(value: float | None, places: int) -> str:
    if value is None:
        return NA
    return format_fixed(value, places)


def _fmt_mhz(frequency_hz: float | None) -> str:
    if frequency_hz is None:
        return NA
    return format_fixed(frequency_hz / 1.0e6, 6)


def csv_cells(row: Record) -> tuple[str, ...]:
    return (
        row.record,
        row.case,
        row.kind,
        format_fixed(row.eps_r, 2),
        format_fixed(row.tan_d, 6),
        format_fixed(row.height_m, 2),
        format_fixed(row.depth_m, 1),
        format_fixed(row.eps_r2, 2),
        format_fixed(row.tan_d2, 6),
        str(row.n_seg),
        _fmt_mhz(row.frequency_hz),
        format_fixed(row.r_ohm, 4),
        format_fixed(row.x_ohm, 4),
        _fmt_opt(row.r_sin_ohm, 4),
        _fmt_opt(row.x_sin_ohm, 4),
        _fmt_mhz(row.f_res_hz),
        _fmt_opt(row.r_res_ohm, 4),
        _fmt_opt(row.x_res_ohm, 4),
        _fmt_opt(row.f_sky, 6),
        _fmt_opt(row.g_zenith, 6),
        _fmt_opt(row.a_eff_sky_m2, 4),
        _fmt_opt(row.a_eff_peak_m2, 4),
        _fmt_opt(row.t_a_k, 3),
        _fmt_opt(row.t_rx_ref_k, 3),
        _fmt_opt(row.divider, 6),
        row.sky_dominated,
        _fmt_opt(row.ds_fullwave_mjy, 4),
        _fmt_opt(row.ds_e1_mjy, 4),
        _fmt_opt(row.a_e1_m2, 4),
        _fmt_opt(row.ds_placeholder_mjy, 4),
        format_sci(row.symmetry) if row.symmetry != 0.0 else "0",
        _fmt_opt(row.power_ratio, 6),
        _fmt_opt(row.zenith_factor, 6),
        _fmt_opt(row.dr_dense_ohm, 4),
        _fmt_opt(row.dx_dense_ohm, 4),
        row.result_class,
    )


def render_csv(rows: Sequence[Record]) -> str:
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


def _select(rows: Sequence[Record], record: str, case: str | None = None) -> list[Record]:
    found = [row for row in rows if row.record == record]
    if case is not None:
        found = [row for row in found if row.case == case]
    return found


def render_markdown(rows: Sequence[Record]) -> str:
    nu = observed_frequency_hz(Z_EVAL)
    baseline = _select(rows, "spectrum", "half_eps3.00")
    validation = _select(rows, "validation")
    quadrature = _select(rows, "quadrature")[0]
    z51 = next(row for row in baseline if abs(row.frequency_hz - nu) < 1.0)
    at30 = next(row for row in baseline if abs(row.frequency_hz - 30.0e6) < 1.0)
    sky_rows = [row for row in baseline if row.sky_dominated == "yes"]
    receiver_rows = [row for row in baseline if row.sky_dominated == "no"]
    sky_list = ", ".join(_fmt_mhz(row.frequency_hz) for row in sky_rows) or "none"
    receiver_list = ", ".join(_fmt_mhz(row.frequency_hz) for row in receiver_rows) or "none"
    lines = [
        "# Full-wave dipole on regolith (v1)",
        "",
        "Calculated quantities use `sim.dipole_em_fullwave`. "
        "They are a thin-wire method-of-moments solution. They are not a measurement. "
        "Every CSV row has result class `calculated`.",
        "",
        (
            f"The wire is {format_fixed(LENGTH_M, 1)} m tip to tip (planning geometry) with radius "
            f"{format_fixed(RADIUS_M * 1.0e3, 1)} mm, the same radius as `sim.dipole_regolith`. "
            f"The baseline height above a flat interface is {format_fixed(HEIGHT_BASELINE_M, 2)} m "
            "(planning estimate, not a buried or touching strip). "
            f"Baseline regolith is eps_r = {format_fixed(EPS_FARSIDE, 1)}, tan d = 0.005/3, "
            "the FARSIDE nominal read as eps'' = 0.005 (Burns et al. 2019, as used in DEC-008). "
            "The DEC-005 30 m^2 placeholder is an input to the comparison and is not replaced."
        ),
        "",
        (
            f"nu21 = {NU21_MHZ} MHz (measured). z = {format_fixed(Z_EVAL, 0)} (planning estimate). "
            f"The z = 51 frequency is {_fmt_mhz(nu)} MHz (calculated). "
            f"P32 has {p32_element_count()} elements (calculated from the pathfinder configuration). "
            f"At that frequency the baseline full-wave high-Z sensitivity is "
            f"{_fmt_opt(z51.ds_fullwave_mjy, 4)} mJy, the E1 analytic high-Z value is "
            f"{_fmt_opt(z51.ds_e1_mjy, 4)} mJy, and the 30 m^2 placeholder is "
            f"{_fmt_opt(z51.ds_placeholder_mjy, 4)} mJy (all calculated). "
            f"Placeholder at three decimal places is {format_fixed(z51.ds_placeholder_mjy or 0.0, 3)} mJy."
        ),
        "",
        "## Validation",
        "",
        (
            "The textbook 73.1 + j42.5 ohm value is the induced-EMF impedance of a sinusoidal "
            "half-wave current (Balanis; Harrington). The column r_sin_ohm is that reaction on "
            "this rooftop matrix. r_ohm is the driven delta-gap solution at the same frequency. "
            "The gap is one segment wide, so the driven reactance moves slowly with N. "
            f"power_ratio is the full-sphere radiated power divided by accepted power. "
            "dr_dense_ohm is the production Sommerfeld step "
            f"(dk = {format_fixed(PROD_DK, 2)} rad/m) "
            "minus the dense uniform trapezoid "
            f"(N_PER_CYCLE = {N_PER_CYCLE}) at 30 MHz on the baseline stack, "
            f"{_fmt_opt(quadrature.dr_dense_ohm, 4)} + j {_fmt_opt(quadrature.dx_dense_ohm, 4)} ohm."
        ),
        "",
        _table(
            ["N", "R_drive", "X_drive", "R_sin", "X_sin", "symmetry", "power_ratio"],
            [
                [
                    str(row.n_seg),
                    format_fixed(row.r_ohm, 4),
                    format_fixed(row.x_ohm, 4),
                    _fmt_opt(row.r_sin_ohm, 4),
                    _fmt_opt(row.x_sin_ohm, 4),
                    format_sci(row.symmetry) if row.symmetry else "0",
                    _fmt_opt(row.power_ratio, 6),
                ]
                for row in validation
            ],
        ),
        "",
        "## Baseline regolith mesh",
        "",
        (
            "Baseline regolith, eps_r = "
            f"{format_fixed(EPS_FARSIDE, 1)}, tan d = 0.005/3, h = "
            f"{format_fixed(HEIGHT_BASELINE_M, 2)} m. "
            "N = 25 repeats the production spectrum at that frequency. "
            "Input impedance near the antiresonance shifts with mesh and cannot be stated as converged. "
            "Sky-side effective area and P32 high-Z rms move only modestly. "
            "A measured Z_in near this antiresonance is not a comparison against a converged calculation. "
            "A physical measurement check of the full-wave or layered-medium sky-side effective area "
            "A_eff(f) (Package 3, impedance and beam measurement on regolith simulant) is required "
            "before reopening DEC-008 or replacing the 30 m^2 placeholder. "
            "The numerical tolerance remains undefined."
        ),
        "",
        _table(
            ["MHz", "N", "R", "X", "f_sky", "A_eff_sky", "dS_fw"],
            [
                [
                    _fmt_mhz(row.frequency_hz),
                    str(row.n_seg),
                    format_fixed(row.r_ohm, 4),
                    format_fixed(row.x_ohm, 4),
                    _fmt_opt(row.f_sky, 6),
                    _fmt_opt(row.a_eff_sky_m2, 4),
                    _fmt_opt(row.ds_fullwave_mjy, 4),
                ]
                for row in _select(rows, "convergence")
            ],
        ),
        "",
        "## Baseline spectrum",
        "",
        (
            "half_eps3.00 is the baseline half-space. A_eff_sky = lambda^2 U_zenith / P_accepted. "
            "It is not multiplied by f_sky again. T_A = f_sky T_sky + (1 - f_sky) T_moon, with "
            f"T_moon = {format_fixed(T_MOON_K, 0)} K (Rotermund et al. 2026 night value, a planning input). "
            "T_sky is the pathfinder sky model. High-Z coupling uses the same Rout, CB, and v_n as "
            "`sim.dipole_regolith`. E1 areas are that analytic model at eps_r = 3, not this solver. "
            f"Sky-dominated study frequencies (T_A > T_rx_ref): {sky_list} MHz. "
            f"Receiver-dominated: {receiver_list} MHz."
        ),
        "",
        (
            f"At 30 MHz, full-wave A_eff_sky = {_fmt_opt(at30.a_eff_sky_m2, 4)} m^2 and "
            f"E1 A_match = {_fmt_opt(at30.a_e1_m2, 4)} m^2 (calculated). "
            f"The placeholder area is {format_fixed(A_EFF_M2, 0)} m^2 and is not replaced."
        ),
        "",
        _table(
            ["MHz", "R", "X", "f_sky", "A_eff_sky", "A_E1", "dS_fw", "dS_E1", "dS_30m2", "sky"],
            [
                [
                    _fmt_mhz(row.frequency_hz),
                    format_fixed(row.r_ohm, 4),
                    format_fixed(row.x_ohm, 4),
                    _fmt_opt(row.f_sky, 4),
                    _fmt_opt(row.a_eff_sky_m2, 4),
                    _fmt_opt(row.a_e1_m2, 4),
                    _fmt_opt(row.ds_fullwave_mjy, 4),
                    _fmt_opt(row.ds_e1_mjy, 4),
                    _fmt_opt(row.ds_placeholder_mjy, 4),
                    row.sky_dominated,
                ]
                for row in baseline
            ],
        ),
        "",
        (
            f"Baseline first half-wave resonance is {_fmt_mhz(baseline[0].f_res_hz)} MHz, "
            f"R = {_fmt_opt(baseline[0].r_res_ohm, 4)} ohm, "
            f"X = {_fmt_opt(baseline[0].x_res_ohm, 4)} ohm "
            f"(calculated). Free space and the baseline use the sample grid "
            "4, 8, 11, 14, 17, 21, and 26 MHz, bisected "
            f"{BISECT_STEPS} times. Other cases are bracketed by the study frequencies "
            f"and refined by {OTHER_BISECT_STEPS} regula-falsi steps. "
            f"Zenith field factor |exp(jkh)+R_para exp(-jkh)| at 30 MHz is "
            f"{_fmt_opt(at30.zenith_factor, 4)} (calculated)."
        ),
        "",
        "## Sensitivity at 30 MHz and at z = 51",
        "",
        (
            "eps_r cases use tan d = 0.005/3 and h = 0.05 m. "
            "tan d cases use eps_r = 3 and h = 0.05 m. "
            "Height cases use eps_r = 3 and tan d = 0.005/3. "
            "Two-layer rows use eps_r1 = 3, tan d1 = 0.005/3, h = 0.05 m, "
            "bedrock tan d2 = 0.010 (the Chang'e-6 regolith loss scale used here as a "
            "planning value for lossy bedrock, not a measured bedrock loss tangent), "
            "and bedrock eps_r in 7.0, 7.5, 8.0. That bracket is the dense mare-basalt "
            "range compiled from Apollo samples in Carrier, Olhoeft, and Mendell 1991 "
            "and used with Chang'e substrate contrast. It is not a new measurement, and "
            "the Lunar Sourcebook tables were not re-read for this package. "
            "A 3 to 10 m layer does not reproduce the half-space: the HF attenuation "
            "length in this regolith is hundreds of metres, so the bedrock still reflects."
        ),
        "",
        _table(
            ["case", "f_res_MHz", "R_30", "X_30", "f_sky_30", "A_sky_30", "dS_z51", "dS_E1_z51"],
            [
                [
                    row30.case,
                    _fmt_mhz(row30.f_res_hz),
                    format_fixed(row30.r_ohm, 4),
                    format_fixed(row30.x_ohm, 4),
                    _fmt_opt(row30.f_sky, 4),
                    _fmt_opt(row30.a_eff_sky_m2, 4),
                    _fmt_opt(row51.ds_fullwave_mjy, 4),
                    _fmt_opt(row51.ds_e1_mjy, 4),
                ]
                for row30, row51 in (
                    (
                        next(
                            item
                            for item in _select(rows, "spectrum", case.case)
                            if abs(item.frequency_hz - 30.0e6) < 1.0
                        ),
                        next(
                            item
                            for item in _select(rows, "spectrum", case.case)
                            if abs(item.frequency_hz - nu) < 1.0
                        ),
                    )
                    for case in _select(rows, "spectrum")
                    if abs(case.frequency_hz - 30.0e6) < 1.0
                )
            ],
        ),
        "",
        "## Limits",
        "",
        "The conductor is a thin PEC wire, not a flat strip on the soil. "
        "The interface is an infinite flat plane, with no rocks and no roughness. "
        "The wire sits at a finite height above that plane. It is not buried and it does not touch the regolith. "
        "Ground power is accepted power minus sky power. It is not a separate integral of a lossy-medium Poynting flux. "
        "No bench measurement has been compared with these impedances or areas. "
        "Package 3, a regolith-simulant bench, stays gated on Nick's explicit hardware go. "
        "Until a measurement check of A_eff(f) exists, DEC-008 does not replace the DEC-005 30 m^2 placeholder.",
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
        prog="python3 -m sim.dipole_em_fullwave",
        description=(
            "Write the full-wave dipole-on-regolith tables (calculated). "
            "The 30 m^2 placeholder is not replaced."
        ),
    )
    parser.add_argument(
        "--output-dir",
        default="results",
        help="Directory for dipole_em_fullwave_v1.csv and dipole_em_fullwave_v1.md. Default: results.",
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
