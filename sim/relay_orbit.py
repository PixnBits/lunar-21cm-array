"""Far-side orbital relay contact, blackout, buffer, and burst rate.

This study supports DEC-010. It does not change that decision, and it does
not close issue #13. Contact duty for a far-side site was not found in the
sources reviewed for DEC-010. The duties here are calculated from the orbit
models below. None of them is a measurement.

Moon-fixed frame: origin at the lunar center, +X toward the mean sub-Earth
point (longitude 0), +Y toward east (longitude 90), +Z toward north. The
anti-Earth direction is longitude 180. Sites are fixed in this frame. The
Earth-Moon eccentricity and physical libration are ignored.

Inertial frame: coincides with the Moon-fixed frame at t = 0. The Moon then
rotates about +Z at the published sidereal rate. Two-body Keplerian orbits
are integrated in that inertial frame. The Earth-Moon L2 halo is integrated
in the rotating frame.

A surface site is in contact when the elevation of a spacecraft is at least
the mask and the site-to-spacecraft segment is not blocked by the lunar
sphere. For a site on the sphere those two statements agree for a
non-negative mask. A constellation is in contact when any spacecraft is.
The evaluation window is one sidereal month, treated as circular when the
longest blackout is measured, so a gap that crosses the endpoint is not
split. The spacecraft state does not in general repeat at that endpoint.

Circular polar contact uses the central-angle condition. With u the
projection of the site onto the orbital radius, contact at a mask is
u >= R cos(gamma_max). |du/dt| is at most the sum of the orbital and
lunar angular rates times the lunar radius, so long blackouts are
stepped in certified jumps and mask crossings are located to the edge
tolerance. Halo and ELFO contact are classified on the coarse time grid:
a segment is settled when the endpoint elevations and an elevation-rate
bound agree, and the remaining segments are bisected to that tolerance.
The fixed-Moon spherical-cap check uses the grid classifier.

The ground buffer has two calculated definitions. The gap buffer is the
correlator volume accumulated over the longest blackout. The peak buffer is
the peak-to-peak depth of a periodic running balance: data arrive
continuously and are drained only during contact, at the minimum average
burst rate (correlator rate divided by the contact duty). The balance is
shifted so its minimum is zero. If the duty is zero, the burst rate and the
running-balance buffer are undefined.

Planning estimates in this module: halo in-plane and out-of-plane amplitudes,
ELFO eccentricity, the 12 h and 24 h periods as trade cases, the use of the
classical critical inclination as a lunar frozen inclination, polar
altitudes, elevation masks, and the equatorial reference point. The linear
L2 halo period is the calculated CR3BP frequency applied as a planning model
to those amplitudes.
"""

from __future__ import annotations

import argparse
import bisect
import csv
import io
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Sequence

from sim.delivery_relay import (
    GB_BYTES,
    RESULT_CALCULATED,
    RESULT_PLANNING,
    RESULT_PUBLISHED,
    burst_mbit_s,
    correlator_rate_mbit_s,
    volume_gb,
)
from sim.halo_link import LUNAR_RADIUS_KM
from sim.night_power_sizing import NIGHT_HOURS_EQUATORIAL
from sim.pathfinder_ref import format_fixed, format_sci

CSV_NAME = "relay_orbit_v1.csv"
MD_NAME = "relay_orbit_v1.md"
CSV_HEADERS: tuple[str, ...] = (
    "record",
    "item",
    "case",
    "quantity",
    "value",
    "unit",
    "result_class",
)

# Published gravitational parameters, Folkner et al., JPL IPN Progress
# Report 42-196, 2014 (DE430). Kilometers and seconds.
GM_MOON_KM3_S2 = 4902.800066
GM_EARTH_KM3_S2 = 398600.435436
# Published mean Earth-Moon distance, NASA GSFC lunar fact sheet.
MEAN_EARTH_MOON_KM = 384400.0
# Published sidereal month and synchronous rotation, NASA GSFC lunar fact sheet.
SIDEREAL_PERIOD_D = 27.321661
SIDEREAL_PERIOD_H = SIDEREAL_PERIOD_D * 24.0
SIDEREAL_PERIOD_S = SIDEREAL_PERIOD_H * 3600.0
# Classical J2 critical inclination: cos^2 i = 1/5. Adopting it as the
# lunar ELFO inclination is a planning estimate. Third-body freezing is
# not modeled.
CRITICAL_INCLINATION_RAD = math.acos(1.0 / math.sqrt(5.0))

# Planning-estimate halo amplitudes about the calculated L2 point.
HALO_AX_KM = 12000.0
HALO_AZ_KM = 20000.0
# Planning-estimate ELFO eccentricity, inside 0.6-0.7, shared by both periods.
ELFO_ECCENTRICITY = 0.65
ELFO_PERIODS_H: tuple[float, ...] = (12.0, 24.0)
POLAR_ALTITUDES_KM: tuple[float, ...] = (100.0, 500.0)
POLAR_COUNTS: tuple[int, ...] = (1, 2, 3)
MASKS_DEG: tuple[float, ...] = (5.0, 10.0, 20.0)
BASELINE_MASK_DEG = 10.0
FARSIDE_DUTY = 0.85
LOW_DUTY = 0.05

COARSE_STEP_S = 60.0
RANGE_STEP_S = 60.0
RESOLVE_S = 1.0e-2
# Multiplier on a proved |df/dt| bound. It covers the Moon-frame velocity
# estimate. find_positive_intervals then allows an interior excursion of
# half a step at that rate.
MARGIN_BOUND_FACTOR = 1.05
EARTH_BOUND_FACTOR = 1.01
MERGE_GAP_S = 1.0e-8
N_ADOPTED = 3
EQUATORIAL_SITE_ID = "EQUATORIAL_180"

REPO_ROOT = Path(__file__).resolve().parents[1]
SITES_PATH = REPO_ROOT / "data" / "candidate_sites_v1.csv"
RANKING_PATH = REPO_ROOT / "results" / "ranking_adopted.csv"

Vec3 = tuple[float, float, float]
Interval = tuple[float, float]
PositionFn = Callable[[float], Vec3]


@dataclass(frozen=True)
class Site:
    site_id: str
    lat_deg: float
    lon_deg: float
    reference: bool
    moon_xyz: Vec3


@dataclass(frozen=True)
class Trajectory:
    """One spacecraft. Positions and speeds are cached on the shared time grid."""

    positions: tuple[Vec3, ...]
    speeds_km_s: tuple[float, ...]
    position_at: PositionFn
    speed_max_km_s: float
    radius_max_km: float
    radius_min_km: float
    frame: str
    peri_period_s: float = 0.0
    mean_motion_rad_s: float = 0.0
    phase_rad: float | None = None


@dataclass(frozen=True)
class OrbitCase:
    orbit_id: str
    label: str
    family: str
    trajectories: tuple[Trajectory, ...]
    detail: tuple[tuple[str, str, str, str], ...]


@dataclass(frozen=True)
class Coverage:
    site_id: str
    orbit_id: str
    mask_deg: float
    duty: float
    joint_duty: float
    blackout_h: float
    buffer_gap_gb: float
    buffer_peak_gb: float | None
    burst_mbit_s: float | None
    slant_min_km: float | None
    slant_max_km: float | None
    continuous: bool
    duty_354: float
    blackout_354_h: float


@dataclass(frozen=True)
class EarthLos:
    orbit_id: str
    duty: float
    continuous: bool
    min_margin_km: float


@dataclass(frozen=True)
class GeometryRow:
    site_id: str
    orbit_id: str
    min_elevation_deg: float


@dataclass(frozen=True)
class Sanity:
    name: str
    passed: bool
    detail: str
    value: str
    unit: str


@dataclass(frozen=True)
class Study:
    sites: tuple[Site, ...]
    orbits: tuple[OrbitCase, ...]
    coverage: tuple[Coverage, ...]
    geometry: tuple[GeometryRow, ...]
    earth: tuple[EarthLos, ...]
    sanity: tuple[Sanity, ...]
    rate_mbit_s: float
    mu: float
    l2_gamma: float
    l2_km: float
    c2: float
    halo_omega_norm: float
    halo_period_d: float
    halo_kappa: float
    halo_ay_km: float
    inclination_deg: float
    window_h: float
    window_s: float
    sane: bool


def _require_radius(radius_km: float, r_orb_km: float) -> None:
    if r_orb_km <= radius_km:
        raise ValueError("orbit radius must exceed the lunar radius")


def solve_kepler(mean_anomaly: float, eccentricity: float) -> float:
    """Eccentric anomaly from a fixed Newton iteration. E=M when e=0."""
    if eccentricity < 0.0 or eccentricity >= 1.0:
        raise ValueError("eccentricity must be in [0, 1)")
    anomaly = math.fmod(mean_anomaly, 2.0 * math.pi)
    if anomaly < 0.0:
        anomaly += 2.0 * math.pi
    if eccentricity == 0.0:
        return anomaly
    eccentric = anomaly + eccentricity * math.sin(anomaly)
    for _ in range(12):
        residual = eccentric - eccentricity * math.sin(eccentric) - anomaly
        eccentric -= residual / (1.0 - eccentricity * math.cos(eccentric))
    return eccentric


def kepler_residual(mean_anomaly: float, eccentricity: float) -> float:
    eccentric = solve_kepler(mean_anomaly, eccentricity)
    wrapped = math.fmod(mean_anomaly, 2.0 * math.pi)
    if wrapped < 0.0:
        wrapped += 2.0 * math.pi
    return abs(eccentric - eccentricity * math.sin(eccentric) - wrapped)


def kepler_max_residual() -> float:
    """Worst |E - e sin E - M| on a fixed grid, including the trade eccentricity."""
    worst = 0.0
    eccentricities = [index / 10.0 for index in range(10)]
    eccentricities.append(ELFO_ECCENTRICITY)
    for eccentricity in eccentricities:
        for index in range(36):
            mean = index * 2.0 * math.pi / 36.0
            worst = max(worst, kepler_residual(mean, eccentricity))
    return worst


def perifocal_to_inertial(
    x_p: float,
    y_p: float,
    inclination: float,
    argument: float,
    raan: float,
) -> Vec3:
    """PQW to IJK. Angles are radians."""
    cos_o = math.cos(raan)
    sin_o = math.sin(raan)
    cos_i = math.cos(inclination)
    sin_i = math.sin(inclination)
    cos_w = math.cos(argument)
    sin_w = math.sin(argument)
    x = (cos_o * cos_w - sin_o * sin_w * cos_i) * x_p + (
        -cos_o * sin_w - sin_o * cos_w * cos_i
    ) * y_p
    y = (sin_o * cos_w + cos_o * sin_w * cos_i) * x_p + (
        -sin_o * sin_w + cos_o * cos_w * cos_i
    ) * y_p
    z = (sin_w * sin_i) * x_p + (cos_w * sin_i) * y_p
    return (x, y, z)


def kepler_position(
    semi_major_km: float,
    eccentricity: float,
    inclination: float,
    argument: float,
    raan: float,
    mean_anomaly: float,
) -> Vec3:
    eccentric = solve_kepler(mean_anomaly, eccentricity)
    x_p = semi_major_km * (math.cos(eccentric) - eccentricity)
    y_p = semi_major_km * math.sqrt(1.0 - eccentricity * eccentricity) * math.sin(eccentric)
    return perifocal_to_inertial(x_p, y_p, inclination, argument, raan)


def site_moon_xyz(lat_deg: float, lon_deg: float, radius_km: float = LUNAR_RADIUS_KM) -> Vec3:
    lat = math.radians(lat_deg)
    lon = math.radians(lon_deg)
    cos_lat = math.cos(lat)
    return (
        radius_km * cos_lat * math.cos(lon),
        radius_km * cos_lat * math.sin(lon),
        radius_km * math.sin(lat),
    )


def rotate_z(vector: Vec3, angle: float) -> Vec3:
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)
    x, y, z = vector
    return (x * cos_a - y * sin_a, x * sin_a + y * cos_a, z)


def elevation_deg(site_xyz: Vec3, sc_xyz: Vec3, radius_km: float = LUNAR_RADIUS_KM) -> float:
    """Elevation of the spacecraft above the local horizontal, in degrees."""
    dx = sc_xyz[0] - site_xyz[0]
    dy = sc_xyz[1] - site_xyz[1]
    dz = sc_xyz[2] - site_xyz[2]
    vertical = (dx * site_xyz[0] + dy * site_xyz[1] + dz * site_xyz[2]) / radius_km
    range2 = dx * dx + dy * dy + dz * dz
    horizontal2 = range2 - vertical * vertical
    if horizontal2 < 0.0:
        horizontal2 = 0.0
    return math.degrees(math.atan2(vertical, math.sqrt(horizontal2)))


def los_geometry(
    site_xyz: Vec3,
    sc_xyz: Vec3,
    radius_km: float = LUNAR_RADIUS_KM,
) -> tuple[float, float]:
    """Vertical component of the line of sight (km) and slant range (km)."""
    dx = sc_xyz[0] - site_xyz[0]
    dy = sc_xyz[1] - site_xyz[1]
    dz = sc_xyz[2] - site_xyz[2]
    vertical = (dx * site_xyz[0] + dy * site_xyz[1] + dz * site_xyz[2]) / radius_km
    slant = math.sqrt(dx * dx + dy * dy + dz * dz)
    return vertical, slant


def contact_margin_km(vertical_km: float, slant_km: float, sin_mask: float) -> float:
    """Non-negative when elevation is at least the mask.

    On the lunar sphere, a negative vertical component means the segment
    enters the body. A positive margin is therefore also an unblocked line
    of sight for a non-negative mask.
    """
    return vertical_km - sin_mask * slant_km


def segment_sphere_margin_km(start: Vec3, end: Vec3, radius_km: float = LUNAR_RADIUS_KM) -> float:
    """Miss distance minus radius, for the open segment. Positive is clear.

    A closest approach outside the open segment is reported from the nearer
    endpoint. Both endpoints of the relays in this study are outside the
    sphere, so that case is clear. A grazing miss of exactly one radius is
    not clear.
    """
    dx = end[0] - start[0]
    dy = end[1] - start[1]
    dz = end[2] - start[2]
    length2 = dx * dx + dy * dy + dz * dz
    if length2 == 0.0:
        return math.sqrt(start[0] ** 2 + start[1] ** 2 + start[2] ** 2) - radius_km
    parameter = -(start[0] * dx + start[1] * dy + start[2] * dz) / length2
    if parameter <= 0.0 or parameter >= 1.0:
        start_r = math.sqrt(start[0] ** 2 + start[1] ** 2 + start[2] ** 2)
        end_r = math.sqrt(end[0] ** 2 + end[1] ** 2 + end[2] ** 2)
        return min(start_r, end_r) - radius_km
    foot_x = start[0] + parameter * dx
    foot_y = start[1] + parameter * dy
    foot_z = start[2] + parameter * dz
    miss = math.sqrt(foot_x * foot_x + foot_y * foot_y + foot_z * foot_z)
    return miss - radius_km


def axial_elevation_deg(
    lat_deg: float,
    lon_deg: float,
    rho_km: float,
    radius_km: float = LUNAR_RADIUS_KM,
) -> float:
    """Closed-form elevation of a point on the anti-Earth axis at distance rho.

    The point is (-rho, 0, 0) in the Moon-fixed frame, rho > 0.
    """
    if rho_km <= 0.0:
        raise ValueError("rho_km must be positive")
    cos_lat = math.cos(math.radians(lat_deg))
    cos_lon = math.cos(math.radians(lon_deg))
    vertical = -rho_km * cos_lat * cos_lon - radius_km
    range2 = (
        rho_km * rho_km
        + radius_km * radius_km
        + 2.0 * rho_km * radius_km * cos_lat * cos_lon
    )
    horizontal2 = range2 - vertical * vertical
    if horizontal2 < 0.0:
        horizontal2 = 0.0
    return math.degrees(math.atan2(vertical, math.sqrt(horizontal2)))


def gamma_max_rad(mask_deg: float, radius_km: float, r_orb_km: float) -> float:
    """Maximum central angle at which elevation is still at least mask_deg.

    Solves sin(e) = (r cos γ - R) / sqrt(R^2 + r^2 - 2 R r cos γ).
    The horizon limit is acos(R / r).
    """
    _require_radius(radius_km, r_orb_km)
    horizon = math.acos(radius_km / r_orb_km)
    if mask_deg <= 0.0:
        return horizon
    if mask_deg >= 90.0:
        return 0.0
    target = math.sin(math.radians(mask_deg))
    low = 0.0
    high = horizon
    for _ in range(80):
        mid = 0.5 * (low + high)
        cosine = math.cos(mid)
        slant = math.sqrt(
            radius_km * radius_km + r_orb_km * r_orb_km - 2.0 * radius_km * r_orb_km * cosine
        )
        sin_el = (r_orb_km * cosine - radius_km) / slant
        if sin_el >= target:
            low = mid
        else:
            high = mid
    return 0.5 * (low + high)


def spherical_cap_fraction(delta_rad: float, gamma_rad: float) -> float:
    """Visible fraction of one circular orbit for a fixed site.

    delta is the angular distance from the orbit plane. The fraction is
    (1/pi) acos(clamp(cos γ_max / cos δ)) when |δ| < γ_max, else 0.
    """
    if gamma_rad <= 0.0:
        return 0.0
    separation = abs(delta_rad)
    if separation >= gamma_rad:
        return 0.0
    cosine = math.cos(separation)
    if cosine <= 0.0:
        return 0.0
    argument = math.cos(gamma_rad) / cosine
    if argument >= 1.0:
        return 0.0
    if argument <= -1.0:
        return 1.0
    return math.acos(argument) / math.pi


def l2_quintic(gamma: float, mu: float) -> float:
    """Collinear L2 quintic in the Earth-Moon mass parameter."""
    return (
        gamma**5
        + (3.0 - mu) * gamma**4
        + (3.0 - 2.0 * mu) * gamma**3
        - mu * gamma**2
        - 2.0 * mu * gamma
        - mu
    )


def solve_l2_gamma(mu: float) -> float:
    """Distance from the Moon to L2, in units of the Earth-Moon separation."""
    if mu <= 0.0 or mu >= 0.5:
        raise ValueError("mu must be in (0, 0.5)")
    gamma = (mu / 3.0) ** (1.0 / 3.0)
    for _ in range(30):
        value = l2_quintic(gamma, mu)
        derivative = (
            5.0 * gamma**4
            + 4.0 * (3.0 - mu) * gamma**3
            + 3.0 * (3.0 - 2.0 * mu) * gamma**2
            - 2.0 * mu * gamma
            - 2.0 * mu
        )
        gamma -= value / derivative
    return gamma


def cr3bp_l2() -> tuple[float, float, float, float, float, float, float]:
    """Return mu, gamma, r_L2 km, c2, omega_norm, period days, kappa.

    omega_norm is the in-plane oscillatory frequency in CR3BP time units
    (lunar mean motion = 1). kappa is the along-track amplitude divided by
    the radial amplitude, from the linear eigenvector.
    """
    mu = GM_MOON_KM3_S2 / (GM_EARTH_KM3_S2 + GM_MOON_KM3_S2)
    gamma = solve_l2_gamma(mu)
    r_l2 = gamma * MEAN_EARTH_MOON_KM
    c2 = (1.0 - mu) / (1.0 + gamma) ** 3 + mu / gamma**3
    discriminant = (2.0 - c2) ** 2 - 4.0 * (1.0 + c2 - 2.0 * c2 * c2)
    if discriminant < 0.0:
        raise RuntimeError("L2 characteristic discriminant is negative")
    zeta = (-(2.0 - c2) - math.sqrt(discriminant)) / 2.0
    if zeta >= 0.0:
        raise RuntimeError("L2 oscillatory eigenvalue is not negative")
    omega = math.sqrt(-zeta)
    u_yy = 1.0 - c2
    kappa = 2.0 * omega / (omega * omega + u_yy)
    period_d = SIDEREAL_PERIOD_D / omega
    return mu, gamma, r_l2, c2, omega, period_d, kappa


def semi_major_from_period_h(period_h: float) -> float:
    period_s = period_h * 3600.0
    return (GM_MOON_KM3_S2 * (period_s / (2.0 * math.pi)) ** 2) ** (1.0 / 3.0)


def periapsis_speed_km_s(semi_major_km: float, eccentricity: float) -> float:
    radius = semi_major_km * (1.0 - eccentricity)
    return math.sqrt(GM_MOON_KM3_S2 * (2.0 / radius - 1.0 / semi_major_km))


def time_grid(duration_s: float, step_s: float) -> tuple[float, ...]:
    if duration_s <= 0.0 or step_s <= 0.0:
        raise ValueError("duration and step must be positive")
    count = int(duration_s // step_s)
    times = [index * step_s for index in range(count + 1)]
    if times[-1] < duration_s - 1.0e-9:
        times.append(duration_s)
    else:
        times[-1] = duration_s
    return tuple(times)


def merge_intervals(spans: Sequence[Interval]) -> list[Interval]:
    if not spans:
        return []
    ordered = sorted(spans)
    merged: list[Interval] = [ordered[0]]
    for start, end in ordered[1:]:
        previous_start, previous_end = merged[-1]
        if start <= previous_end + MERGE_GAP_S:
            merged[-1] = (previous_start, max(previous_end, end))
        else:
            merged.append((start, end))
    return merged


def intersect_intervals(left: Sequence[Interval], right: Sequence[Interval]) -> list[Interval]:
    result: list[Interval] = []
    index_right = 0
    for start, end in left:
        while index_right < len(right) and right[index_right][1] <= start:
            index_right += 1
        probe = index_right
        while probe < len(right) and right[probe][0] < end:
            lo = max(start, right[probe][0])
            hi = min(end, right[probe][1])
            if hi > lo:
                result.append((lo, hi))
            probe += 1
    return result


def union_intervals(groups: Sequence[Sequence[Interval]]) -> list[Interval]:
    flat: list[Interval] = []
    for group in groups:
        flat.extend(group)
    return merge_intervals(flat)


def circular_gaps(intervals: Sequence[Interval], duration_s: float) -> list[float]:
    """Blackout lengths on a circular window. A full contact returns [0]."""
    if not intervals:
        return [duration_s]
    gaps: list[float] = []
    for (_, end), (start, _) in zip(intervals, list(intervals)[1:]):
        gap = start - end
        if gap > MERGE_GAP_S:
            gaps.append(gap)
    wrap = intervals[0][0] + (duration_s - intervals[-1][1])
    if wrap > MERGE_GAP_S:
        gaps.append(wrap)
    if not gaps:
        return [0.0]
    return gaps


def linear_longest_gap(intervals: Sequence[Interval], start_s: float, end_s: float) -> float:
    """Longest blackout on a linear window. Endpoint gaps are not joined."""
    span = end_s - start_s
    clipped: list[Interval] = []
    for begin, finish in intervals:
        lo = max(begin, start_s)
        hi = min(finish, end_s)
        if hi > lo:
            clipped.append((lo, hi))
    if not clipped:
        return span
    longest = clipped[0][0] - start_s
    for (_, end), (begin, _) in zip(clipped, clipped[1:]):
        longest = max(longest, begin - end)
    longest = max(longest, end_s - clipped[-1][1])
    return longest


def contact_duration(intervals: Sequence[Interval]) -> float:
    return sum(end - start for start, end in intervals)


def _bisect_edge(
    margin_at: Callable[[float], float],
    left: float,
    right: float,
    left_value: float,
    right_value: float,
) -> float:
    """Root of a sign change. Fifty bisections past the resolve tolerance."""
    lo, hi = left, right
    lo_value, hi_value = left_value, right_value
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        mid_value = margin_at(mid)
        if (lo_value >= 0.0 and mid_value < 0.0) or (lo_value < 0.0 and mid_value >= 0.0):
            hi, hi_value = mid, mid_value
        else:
            lo, lo_value = mid, mid_value
        if hi - lo <= RESOLVE_S:
            break
    if lo_value >= 0.0:
        return hi
    return lo


def find_positive_intervals(
    margin_at: Callable[[float], float],
    times: Sequence[float],
    values: Sequence[float],
    lipschitz: float | Sequence[float],
) -> list[Interval]:
    """Intervals where margin >= 0.

    ``lipschitz`` is a uniform bound or one bound per coarse segment on
    |d(margin)/dt|. On a segment of length dt the interior can depart from
    the nearer endpoint by at most lipschitz * dt / 2. Uncertified segments
    inherit that bound and are bisected down to RESOLVE_S. A spike narrower
    than that tolerance can be missed.
    """
    if len(times) != len(values):
        raise ValueError("times and values must have the same length")
    scalar = isinstance(lipschitz, float)
    found: list[Interval] = []
    stack: list[tuple[float, float, float, float, float]] = []
    for index in range(len(times) - 1):
        start, end = times[index], times[index + 1]
        left, right = values[index], values[index + 1]
        bound_rate = lipschitz if scalar else lipschitz[index]
        reach = bound_rate * (end - start) * 0.5
        low = left if left < right else right
        high = left if left > right else right
        if left >= 0.0 and right >= 0.0 and low >= reach:
            found.append((start, end))
        elif left < 0.0 and right < 0.0 and high <= -reach:
            continue
        else:
            stack.append((start, end, left, right, bound_rate))
    while stack:
        start, end, left, right, bound_rate = stack.pop()
        dt = end - start
        reach = bound_rate * dt * 0.5
        low = left if left < right else right
        high = left if left > right else right
        if left >= 0.0 and right >= 0.0 and low >= reach:
            found.append((start, end))
            continue
        if left < 0.0 and right < 0.0 and high <= -reach:
            continue
        if dt <= RESOLVE_S:
            if left >= 0.0 and right >= 0.0:
                found.append((start, end))
            elif left >= 0.0 and right < 0.0:
                root = _bisect_edge(margin_at, start, end, left, right)
                if root > start:
                    found.append((start, root))
            elif left < 0.0 and right >= 0.0:
                root = _bisect_edge(margin_at, start, end, left, right)
                if end > root:
                    found.append((root, end))
            else:
                mid = 0.5 * (start + end)
                mid_value = margin_at(mid)
                if mid_value >= 0.0:
                    left_root = _bisect_edge(margin_at, start, mid, left, mid_value)
                    right_root = _bisect_edge(margin_at, mid, end, mid_value, right)
                    if right_root > left_root:
                        found.append((left_root, right_root))
            continue
        mid = 0.5 * (start + end)
        mid_value = margin_at(mid)
        stack.append((mid, end, mid_value, right, bound_rate))
        stack.append((start, mid, left, mid_value, bound_rate))
    return merge_intervals(found)


def running_peak_buffer_gb(
    intervals: Sequence[Interval],
    duration_s: float,
    rate_mbit_s: float,
) -> tuple[float, float | None, float | None]:
    """Return duty, peak buffer GB, and burst Mbit/s.

    Peak buffer and burst are None when the duty is zero.
    """
    if duration_s <= 0.0:
        raise ValueError("duration_s must be positive")
    contact_s = contact_duration(intervals)
    if contact_s >= duration_s - 1.0e-6:
        contact_s = duration_s
    if contact_s < 0.0:
        contact_s = 0.0
    duty = contact_s / duration_s
    if duty <= 0.0:
        return 0.0, None, None
    if duty > 1.0:
        duty = 1.0
    burst = burst_mbit_s(rate_mbit_s, duty)
    if duty >= 1.0:
        return 1.0, 0.0, burst
    level = 0.0
    lowest = 0.0
    highest = 0.0
    cursor = 0.0
    for start, end in intervals:
        if start > cursor:
            level += volume_gb(rate_mbit_s, (start - cursor) / 3600.0)
            lowest = min(lowest, level)
            highest = max(highest, level)
        generated = volume_gb(rate_mbit_s, (end - start) / 3600.0)
        drained = volume_gb(burst, (end - start) / 3600.0)
        level += generated - drained
        lowest = min(lowest, level)
        highest = max(highest, level)
        cursor = end
    if cursor < duration_s:
        level += volume_gb(rate_mbit_s, (duration_s - cursor) / 3600.0)
        lowest = min(lowest, level)
        highest = max(highest, level)
    return duty, highest - lowest, burst


def clip_contact(intervals: Sequence[Interval], start_s: float, end_s: float) -> list[Interval]:
    clipped: list[Interval] = []
    for begin, finish in intervals:
        lo = max(begin, start_s)
        hi = min(finish, end_s)
        if hi > lo:
            clipped.append((lo, hi))
    return clipped


def load_sites() -> tuple[Site, ...]:
    """Top three DEC-003 sites, in adopted rank order, plus the equatorial reference."""
    if not RANKING_PATH.is_file():
        raise FileNotFoundError(f"adopted ranking is missing: {RANKING_PATH}")
    if not SITES_PATH.is_file():
        raise FileNotFoundError(f"candidate catalog is missing: {SITES_PATH}")
    adopted: list[str] = []
    with RANKING_PATH.open(newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            adopted.append(row["site_id"])
            if len(adopted) == N_ADOPTED:
                break
    if len(adopted) != N_ADOPTED:
        raise RuntimeError("adopted ranking does not contain three sites")
    catalog: dict[str, tuple[float, float]] = {}
    with SITES_PATH.open(newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            catalog[row["site_id"]] = (float(row["lat_deg"]), float(row["lon_deg"]))
    sites: list[Site] = []
    for site_id in adopted:
        if site_id not in catalog:
            raise RuntimeError(f"adopted site {site_id} is not in the candidate catalog")
        lat, lon = catalog[site_id]
        sites.append(
            Site(
                site_id=site_id,
                lat_deg=lat,
                lon_deg=lon,
                reference=False,
                moon_xyz=site_moon_xyz(lat, lon),
            )
        )
    sites.append(
        Site(
            site_id=EQUATORIAL_SITE_ID,
            lat_deg=0.0,
            lon_deg=180.0,
            reference=True,
            moon_xyz=site_moon_xyz(0.0, 180.0),
        )
    )
    return tuple(sites)


def _cache_positions(times: Sequence[float], position_at: PositionFn) -> tuple[Vec3, ...]:
    return tuple(position_at(instant) for instant in times)


def _vis_viva_speeds(positions: Sequence[Vec3], semi_major_km: float) -> tuple[float, ...]:
    speeds: list[float] = []
    for x_km, y_km, z_km in positions:
        radius = math.sqrt(x_km * x_km + y_km * y_km + z_km * z_km)
        speeds.append(math.sqrt(max(GM_MOON_KM3_S2 * (2.0 / radius - 1.0 / semi_major_km), 0.0)))
    return tuple(speeds)


def _chord_speeds(positions: Sequence[Vec3], times: Sequence[float]) -> tuple[float, ...]:
    speeds: list[float] = []
    for index in range(len(positions) - 1):
        dt = times[index + 1] - times[index]
        dx = positions[index + 1][0] - positions[index][0]
        dy = positions[index + 1][1] - positions[index][1]
        dz = positions[index + 1][2] - positions[index][2]
        speeds.append(math.sqrt(dx * dx + dy * dy + dz * dz) / dt)
    if not speeds:
        return (0.0,)
    speeds.append(speeds[-1])
    return tuple(speeds)


def _site_grid(
    site: Site,
    times: Sequence[float],
    frame: str,
    omega_moon: float,
) -> tuple[Vec3, ...]:
    if frame == "rotating":
        return tuple(site.moon_xyz for _ in times)
    return tuple(
        rotate_z(site.moon_xyz, omega_moon * instant) for instant in times
    )


def _site_at(site: Site, frame: str, omega_moon: float) -> PositionFn:
    if frame == "rotating":
        fixed = site.moon_xyz

        def rotating(_instant: float, vector: Vec3 = fixed) -> Vec3:
            return vector

        return rotating

    def inertial(instant: float, vector: Vec3 = site.moon_xyz, rate: float = omega_moon) -> Vec3:
        return rotate_z(vector, rate * instant)

    return inertial


def _earth_grid(times: Sequence[float], frame: str, omega_moon: float) -> tuple[Vec3, ...]:
    if frame == "rotating":
        earth = (MEAN_EARTH_MOON_KM, 0.0, 0.0)
        return tuple(earth for _ in times)
    return tuple(
        (
            MEAN_EARTH_MOON_KM * math.cos(omega_moon * instant),
            MEAN_EARTH_MOON_KM * math.sin(omega_moon * instant),
            0.0,
        )
        for instant in times
    )


def _earth_at(frame: str, omega_moon: float) -> PositionFn:
    if frame == "rotating":
        earth = (MEAN_EARTH_MOON_KM, 0.0, 0.0)

        def rotating(_instant: float, vector: Vec3 = earth) -> Vec3:
            return vector

        return rotating

    def inertial(instant: float, rate: float = omega_moon, distance: float = MEAN_EARTH_MOON_KM) -> Vec3:
        angle = rate * instant
        return (distance * math.cos(angle), distance * math.sin(angle), 0.0)

    return inertial


def _moon_frame_speed_km_s(trajectory: Trajectory, omega_moon: float) -> float:
    """Upper bound on Moon-fixed spacecraft speed.

    Inertial orbits pick up the frame term omega cross r. Halo states are
    already written in the rotating frame.
    """
    if trajectory.frame == "rotating":
        return trajectory.speed_max_km_s
    return trajectory.speed_max_km_s + omega_moon * trajectory.radius_max_km


def _contact_rate_km_s(speed_km_s: float, sin_mask: float) -> float:
    """Bound on |d(vertical - sin(mask) * slant)/dt| for a fixed site.

    With the site fixed in the Moon frame, both the vertical component and
    the slant range change at most as fast as the spacecraft speed.
    """
    return MARGIN_BOUND_FACTOR * speed_km_s * (1.0 + abs(sin_mask))


def _earth_rate_km_s(trajectory: Trajectory, omega_moon: float) -> float:
    """Bound on the rate of change of the Earth-segment miss distance.

    Every point of the Earth-spacecraft segment moves no faster than the
    faster endpoint, so the distance from the lunar center to that segment
    is Lipschitz with that speed.
    """
    earth_speed = 0.0 if trajectory.frame == "rotating" else omega_moon * MEAN_EARTH_MOON_KM
    spacecraft = trajectory.speed_max_km_s
    faster = spacecraft if spacecraft > earth_speed else earth_speed
    return EARTH_BOUND_FACTOR * faster


def _los_series(
    positions: Sequence[Vec3],
    sites: Sequence[Vec3],
) -> tuple[list[float], list[float], list[float]]:
    """Vertical km, slant km, and elevation deg on one time grid."""
    verticals: list[float] = []
    slants: list[float] = []
    elevations: list[float] = []
    append_v = verticals.append
    append_s = slants.append
    append_e = elevations.append
    deg = math.degrees
    atan2 = math.atan2
    sqrt = math.sqrt
    radius = LUNAR_RADIUS_KM
    for spacecraft, site in zip(positions, sites):
        sx, sy, sz = site
        dx = spacecraft[0] - sx
        dy = spacecraft[1] - sy
        dz = spacecraft[2] - sz
        vertical = (dx * sx + dy * sy + dz * sz) / radius
        slant = sqrt(dx * dx + dy * dy + dz * dz)
        horizontal2 = slant * slant - vertical * vertical
        if horizontal2 < 0.0:
            horizontal2 = 0.0
        append_v(vertical)
        append_s(slant)
        append_e(deg(atan2(vertical, sqrt(horizontal2))))
    return verticals, slants, elevations


def _golden_minimum(func: Callable[[float], float], start: float, end: float) -> float:
    """Minimum of a unimodal sample on [start, end]. Endpoints are included."""
    if end < start:
        start, end = end, start
    if end - start <= 1.0e-9:
        return func(0.5 * (start + end))
    golden = (math.sqrt(5.0) - 1.0) / 2.0
    left, right = start, end
    probe_c = right - golden * (right - left)
    probe_d = left + golden * (right - left)
    value_c = func(probe_c)
    value_d = func(probe_d)
    best = min(func(start), func(end), value_c, value_d)
    for _ in range(22):
        if value_c < value_d:
            right = probe_d
            probe_d = probe_c
            value_d = value_c
            probe_c = right - golden * (right - left)
            value_c = func(probe_c)
        else:
            left = probe_c
            probe_c = probe_d
            value_c = value_d
            probe_d = left + golden * (right - left)
            value_d = func(probe_d)
        if value_c < best:
            best = value_c
        if value_d < best:
            best = value_d
    return best


def _golden_maximum(func: Callable[[float], float], start: float, end: float) -> float:
    return -_golden_minimum(lambda instant: -func(instant), start, end)


def _strict_local_min_indices(values: Sequence[float]) -> list[int]:
    """Indices strictly below at least one neighbor and not above either."""
    last = len(values) - 1
    found: list[int] = []
    for index, value in enumerate(values):
        previous = values[index - 1] if index > 0 else None
        nxt = values[index + 1] if index < last else None
        not_above_left = previous is None or value <= previous
        not_above_right = nxt is None or value <= nxt
        below_left = previous is None or value < previous
        below_right = nxt is None or value < nxt
        if not_above_left and not_above_right and (below_left or below_right):
            found.append(index)
    return found


def _refined_minimum(
    times: Sequence[float],
    values: Sequence[float],
    func: Callable[[float], float],
    rate_per_s: float,
    slacks: Sequence[float] | None = None,
    slack_of: Callable[[int], float] | None = None,
) -> float:
    """Grid minimum, lowered by golden search on valleys that can beat it.

    ``rate_per_s`` bounds |df/dt|. A local-minimum sample can undercut its
    value by at most half a step at that rate, because both neighbors are
    at least as high. ``slacks`` or ``slack_of`` overrides that excursion.
    """
    if not values:
        raise ValueError("values must not be empty")
    best = min(values)
    last = len(times) - 1

    def slack_at(index: int) -> float:
        if slack_of is not None:
            return slack_of(index)
        if slacks is not None:
            return slacks[index]
        step = 0.0
        if index > 0:
            step = times[index] - times[index - 1]
        if index < last:
            forward = times[index + 1] - times[index]
            if forward > step:
                step = forward
        return rate_per_s * step * 0.5

    candidates = _strict_local_min_indices(values)
    candidates.sort(key=lambda index: values[index] - slack_at(index))
    for index in candidates:
        if values[index] - slack_at(index) >= best:
            break
        left = times[index - 1] if index > 0 else times[index]
        right = times[index + 1] if index < last else times[index]
        refined = _golden_minimum(func, left, right)
        if refined < best:
            best = refined
    return best


def _slant_between(
    instant: float,
    position_at: PositionFn,
    site_at: PositionFn,
) -> float:
    spacecraft = position_at(instant)
    site = site_at(instant)
    dx = spacecraft[0] - site[0]
    dy = spacecraft[1] - site[1]
    dz = spacecraft[2] - site[2]
    return math.sqrt(dx * dx + dy * dy + dz * dz)


def _slant_extrema_km(
    times: Sequence[float],
    slants: Sequence[float],
    intervals: Sequence[Interval],
    position_at: PositionFn,
    site_at: PositionFn,
) -> tuple[float, float] | None:
    """Minimum and maximum slant range during contact, in km."""
    if not intervals:
        return None
    lowest = math.inf
    highest = -math.inf

    def slant_at(instant: float) -> float:
        return _slant_between(instant, position_at, site_at)

    for start, end in intervals:
        opening = slant_at(start)
        closing = slant_at(end)
        if opening < lowest:
            lowest = opening
        if closing < lowest:
            lowest = closing
        if opening > highest:
            highest = opening
        if closing > highest:
            highest = closing
        first = bisect.bisect_right(times, start)
        last = bisect.bisect_left(times, end) - 1
        chain_t = [start]
        chain_s = [opening]
        for index in range(first, last + 1):
            chain_t.append(times[index])
            chain_s.append(slants[index])
            sample = slants[index]
            if sample < lowest:
                lowest = sample
            if sample > highest:
                highest = sample
        chain_t.append(end)
        chain_s.append(closing)
        if len(chain_s) < 3:
            valley = _golden_minimum(slant_at, start, end)
            peak = _golden_maximum(slant_at, start, end)
            if valley < lowest:
                lowest = valley
            if peak > highest:
                highest = peak
            continue
        for index in range(1, len(chain_s) - 1):
            sample = chain_s[index]
            previous = chain_s[index - 1]
            nxt = chain_s[index + 1]
            left = chain_t[index - 1]
            right = chain_t[index + 1]
            if sample <= previous and sample <= nxt and (sample < previous or sample < nxt):
                valley = _golden_minimum(slant_at, left, right)
                if valley < lowest:
                    lowest = valley
            if sample >= previous and sample >= nxt and (sample > previous or sample > nxt):
                peak = _golden_maximum(slant_at, left, right)
                if peak > highest:
                    highest = peak
    if math.isinf(lowest) or math.isinf(highest):
        return None
    return lowest, highest


def _build_halo_trajectory(
    times: Sequence[float],
    r_l2: float,
    a_x: float,
    a_y: float,
    a_z: float,
    omega_physical: float,
    southern: bool,
) -> Trajectory:
    sign = -1.0 if southern else 1.0

    def position_at(instant: float) -> Vec3:
        angle = omega_physical * instant
        return (
            -r_l2 + a_x * math.cos(angle),
            a_y * math.sin(angle),
            sign * a_z * math.cos(angle),
        )

    amplitude = math.sqrt(a_x * a_x + a_y * a_y + a_z * a_z)
    speed = omega_physical * amplitude
    positions = _cache_positions(times, position_at)
    return Trajectory(
        positions=positions,
        speeds_km_s=_chord_speeds(positions, times),
        position_at=position_at,
        speed_max_km_s=speed,
        radius_max_km=r_l2 + amplitude,
        radius_min_km=r_l2 - amplitude,
        frame="rotating",
    )


def _build_elfo_trajectory(
    times: Sequence[float],
    period_h: float,
    argument_deg: float,
) -> Trajectory:
    semi_major = semi_major_from_period_h(period_h)
    mean_motion = 2.0 * math.pi / (period_h * 3600.0)
    inclination = CRITICAL_INCLINATION_RAD
    argument = math.radians(argument_deg)
    eccentricity = ELFO_ECCENTRICITY

    def position_at(instant: float) -> Vec3:
        return kepler_position(
            semi_major,
            eccentricity,
            inclination,
            argument,
            0.0,
            mean_motion * instant,
        )

    speed = periapsis_speed_km_s(semi_major, eccentricity)
    positions = _cache_positions(times, position_at)
    return Trajectory(
        positions=positions,
        speeds_km_s=_vis_viva_speeds(positions, semi_major),
        position_at=position_at,
        speed_max_km_s=speed,
        radius_max_km=semi_major * (1.0 + eccentricity),
        radius_min_km=semi_major * (1.0 - eccentricity),
        frame="inertial",
        peri_period_s=period_h * 3600.0,
    )


def _build_polar_trajectory(
    times: Sequence[float],
    altitude_km: float,
    phase_rad: float,
) -> Trajectory:
    radius = LUNAR_RADIUS_KM + altitude_km
    mean_motion = math.sqrt(GM_MOON_KM3_S2 / radius**3)

    def position_at(
        instant: float,
        motion: float = mean_motion,
        offset: float = phase_rad,
        radial: float = radius,
    ) -> Vec3:
        angle = motion * instant + offset
        return (radial * math.cos(angle), 0.0, radial * math.sin(angle))

    positions = _cache_positions(times, position_at)
    speed = mean_motion * radius
    return Trajectory(
        positions=positions,
        speeds_km_s=tuple(speed for _ in positions),
        position_at=position_at,
        speed_max_km_s=speed,
        radius_max_km=radius,
        radius_min_km=radius,
        frame="inertial",
        mean_motion_rad_s=mean_motion,
        phase_rad=phase_rad,
    )


def _orbit_cases(times: Sequence[float], l2_km: float, a_y: float, omega_physical: float) -> tuple[OrbitCase, ...]:
    north = _build_halo_trajectory(times, l2_km, HALO_AX_KM, a_y, HALO_AZ_KM, omega_physical, False)
    south = _build_halo_trajectory(times, l2_km, HALO_AX_KM, a_y, HALO_AZ_KM, omega_physical, True)
    cases: list[OrbitCase] = [
        OrbitCase(
            "l2_halo_north",
            "L2 halo, northern",
            "l2_halo",
            (north,),
            (
                ("frame", "rotating", "1", RESULT_PLANNING),
                ("amplitude_x_km", format_fixed(HALO_AX_KM, 0), "km", RESULT_PLANNING),
                ("amplitude_y_km", format_fixed(a_y, 4), "km", RESULT_CALCULATED),
                ("amplitude_z_km", format_fixed(HALO_AZ_KM, 0), "km", RESULT_PLANNING),
            ),
        ),
        OrbitCase(
            "l2_halo_south",
            "L2 halo, southern",
            "l2_halo",
            (south,),
            (
                ("frame", "rotating", "1", RESULT_PLANNING),
                ("amplitude_x_km", format_fixed(HALO_AX_KM, 0), "km", RESULT_PLANNING),
                ("amplitude_y_km", format_fixed(a_y, 4), "km", RESULT_CALCULATED),
                ("amplitude_z_km", format_fixed(-HALO_AZ_KM, 0), "km", RESULT_PLANNING),
            ),
        ),
    ]
    for period_h in ELFO_PERIODS_H:
        for argument, hemisphere, tag in (
            (90.0, "apoapsis south", "apo_south"),
            (270.0, "apoapsis north", "apo_north"),
        ):
            semi_major = semi_major_from_period_h(period_h)
            peri = semi_major * (1.0 - ELFO_ECCENTRICITY)
            apo = semi_major * (1.0 + ELFO_ECCENTRICITY)
            trajectory = _build_elfo_trajectory(times, period_h, argument)
            period_tag = format_fixed(period_h, 0)
            cases.append(
                OrbitCase(
                    f"elfo_{period_tag}h_{tag}",
                    f"ELFO {period_tag} h, {hemisphere}",
                    "elfo",
                    (trajectory,),
                    (
                        ("period_h", format_fixed(period_h, 0), "h", RESULT_PLANNING),
                        ("eccentricity", format_fixed(ELFO_ECCENTRICITY, 2), "1", RESULT_PLANNING),
                        (
                            "inclination_deg",
                            format_fixed(math.degrees(CRITICAL_INCLINATION_RAD), 6),
                            "deg",
                            RESULT_CALCULATED,
                        ),
                        ("argument_deg", format_fixed(argument, 0), "deg", RESULT_PLANNING),
                        ("semi_major_km", format_fixed(semi_major, 4), "km", RESULT_CALCULATED),
                        ("periapsis_km", format_fixed(peri, 4), "km", RESULT_CALCULATED),
                        ("apoapsis_km", format_fixed(apo, 4), "km", RESULT_CALCULATED),
                    ),
                )
            )
    phase_sets = {
        1: (0.0,),
        2: (0.0, math.pi),
        3: (0.0, 2.0 * math.pi / 3.0, 4.0 * math.pi / 3.0),
    }
    for altitude in POLAR_ALTITUDES_KM:
        bank: dict[float, Trajectory] = {}
        for phases in phase_sets.values():
            for phase in phases:
                if phase not in bank:
                    bank[phase] = _build_polar_trajectory(times, altitude, phase)
        radius = LUNAR_RADIUS_KM + altitude
        period_s = 2.0 * math.pi * math.sqrt(radius**3 / GM_MOON_KM3_S2)
        altitude_tag = format_fixed(altitude, 0)
        for count in POLAR_COUNTS:
            cases.append(
                OrbitCase(
                    f"polar{altitude_tag}_n{count}",
                    f"Polar {altitude_tag} km, {count} sat",
                    "polar",
                    tuple(bank[phase] for phase in phase_sets[count]),
                    (
                        ("altitude_km", altitude_tag, "km", RESULT_PLANNING),
                        ("inclination_deg", format_fixed(90.0, 0), "deg", RESULT_PLANNING),
                        ("count", str(count), "count", RESULT_PLANNING),
                        ("radius_km", format_fixed(radius, 4), "km", RESULT_CALCULATED),
                        ("period_h", format_fixed(period_s / 3600.0, 6), "h", RESULT_CALCULATED),
                        ("phasing", "equal mean anomaly, one plane", "1", RESULT_PLANNING),
                    ),
                )
            )
    return tuple(cases)


def _earth_intervals_for(
    trajectory: Trajectory,
    times: Sequence[float],
    earth_grid: Sequence[Vec3],
    earth_at: PositionFn,
    omega_moon: float,
) -> tuple[list[Interval], float]:
    values = [
        segment_sphere_margin_km(spacecraft, earth)
        for spacecraft, earth in zip(trajectory.positions, earth_grid)
    ]

    def margin_at(
        instant: float,
        fn: PositionFn = trajectory.position_at,
        earth_fn: PositionFn = earth_at,
    ) -> float:
        return segment_sphere_margin_km(fn(instant), earth_fn(instant))

    speeds = _segment_moon_speeds(trajectory, times, omega_moon)
    earth_speed = 0.0 if trajectory.frame == "rotating" else omega_moon * MEAN_EARTH_MOON_KM
    if isinstance(speeds, float):
        faster = speeds if speeds > earth_speed else earth_speed
        rate: float | list[float] = EARTH_BOUND_FACTOR * faster
    else:
        rate = [
            EARTH_BOUND_FACTOR * (speed if speed > earth_speed else earth_speed)
            for speed in speeds
        ]
    intervals = find_positive_intervals(margin_at, times, values, rate)
    # Valley search uses the fastest segment rate, which is a valid bound.
    if isinstance(rate, float):
        rate_max = rate
    else:
        rate_max = max(rate)
    minimum = _refined_minimum(times, values, margin_at, rate_max)
    return intervals, minimum


def fixed_moon_polar_duty(altitude_km: float, mask_deg: float, delta_rad: float) -> float:
    """Contact duty of one circular polar orbit with lunar rotation disabled.

    The orbit lies in the inertial x-z plane. The site is on the equator at
    longitude delta, which is its angular distance from that plane.
    """
    radius = LUNAR_RADIUS_KM + altitude_km
    period = 2.0 * math.pi * math.sqrt(radius**3 / GM_MOON_KM3_S2)
    times = time_grid(period, COARSE_STEP_S)
    mean_motion = 2.0 * math.pi / period

    def position_at(instant: float, motion: float = mean_motion, radial: float = radius) -> Vec3:
        angle = motion * instant
        return (radial * math.cos(angle), 0.0, radial * math.sin(angle))

    site = site_moon_xyz(0.0, math.degrees(delta_rad))
    positions = _cache_positions(times, position_at)
    sites = tuple(site for _ in times)
    _verticals, slants, elevations = _los_series(positions, sites)
    speed = mean_motion * radius
    # Frame "rotating" keeps the speed bound equal to the orbital speed.
    # The site is fixed, so there is no Moon-rate term.
    trajectory = Trajectory(
        positions=positions,
        speeds_km_s=tuple(speed for _ in positions),
        position_at=position_at,
        speed_max_km_s=speed,
        radius_max_km=radius,
        radius_min_km=radius,
        frame="rotating",
    )

    def site_fn(_instant: float, fixed: Vec3 = site) -> Vec3:
        return fixed

    intervals = _contact_intervals(
        trajectory,
        times,
        elevations,
        slants,
        mask_deg,
        0.0,
        site_fn,
    )
    return contact_duration(intervals) / period


def spherical_cap_errors() -> tuple[float, bool, tuple[tuple[float, float, float, float], ...]]:
    """Compare fixed-Moon polar duties with the spherical-cap formula.

    Returns the maximum absolute error, whether it is within 1e-4, and the
    rows (altitude km, mask deg, delta rad, error).
    """
    rows: list[tuple[float, float, float, float]] = []
    worst = 0.0
    for altitude in POLAR_ALTITUDES_KM:
        radius = LUNAR_RADIUS_KM + altitude
        for mask in (0.0,) + MASKS_DEG:
            gamma = gamma_max_rad(mask, LUNAR_RADIUS_KM, radius)
            deltas = (0.0, 0.3 * gamma, 0.8 * gamma, min(gamma * 1.05, math.pi / 2.0))
            for delta in deltas:
                analytical = spherical_cap_fraction(delta, gamma)
                simulated = fixed_moon_polar_duty(altitude, mask, delta)
                error = abs(simulated - analytical)
                worst = max(worst, error)
                rows.append((altitude, mask, delta, error))
    return worst, worst <= 1.0e-4, tuple(rows)


def horizon_gamma_error() -> float:
    worst = 0.0
    for altitude in POLAR_ALTITUDES_KM:
        radius = LUNAR_RADIUS_KM + altitude
        worst = max(worst, abs(gamma_max_rad(0.0, LUNAR_RADIUS_KM, radius) - math.acos(LUNAR_RADIUS_KM / radius)))
    return worst


def l2_axis_elevation_error(rho_km: float) -> float:
    """Maximum |numeric - closed form| elevation, degrees, for on-axis points."""
    spacecraft = (-rho_km, 0.0, 0.0)
    samples = (
        (0.0, 180.0),
        (0.0, 0.0),
        (-17.5, 147.9),
        (27.7, 151.6),
        (-22.3, 128.8),
        (0.0, math.degrees(math.acos(-LUNAR_RADIUS_KM / rho_km))),
    )
    worst = 0.0
    for lat, lon in samples:
        numeric = elevation_deg(site_moon_xyz(lat, lon), spacecraft)
        closed = axial_elevation_deg(lat, lon, rho_km)
        worst = max(worst, abs(numeric - closed))
    return worst


def _segment_moon_speeds(
    trajectory: Trajectory,
    times: Sequence[float],
    omega_moon: float,
) -> float | list[float]:
    """Per-segment Moon-frame speed cap.

    Between periapses the vis-viva speed is monotone, so the faster endpoint
    bounds the segment. A segment that contains periapsis uses the periapsis
    speed. Halo and circular orbits use the stored maximum.
    """
    extra = 0.0 if trajectory.frame == "rotating" else omega_moon * trajectory.radius_max_km
    period = trajectory.peri_period_s
    if period <= 0.0:
        return trajectory.speed_max_km_s + extra
    speeds = trajectory.speeds_km_s
    bounds: list[float] = []
    for index in range(len(times) - 1):
        start = times[index]
        end = times[index + 1]
        multiple = (math.floor(start / period) + 1.0) * period
        if start < multiple < end:
            speed = trajectory.speed_max_km_s
        else:
            left = speeds[index]
            right = speeds[index + 1]
            speed = left if left > right else right
        bounds.append(speed + extra)
    return bounds


def _elevation_drop_deg(slant_a: float, slant_b: float, speed: float, dt: float) -> float:
    """Upper bound on the elevation change, in degrees, over an interval.

    Slant can fall by at most speed*dt/2, and elevation then changes at most
    at speed/slant_floor. The reported drop is the half-step excursion below
    the lower endpoint, multiplied by the bound factor.
    """
    if dt <= 0.0 or speed < 0.0:
        return 0.0
    floor = min(slant_a, slant_b) - speed * dt * 0.5
    if floor < 1.0:
        return 180.0
    return math.degrees((speed / floor) * dt * 0.5) * MARGIN_BOUND_FACTOR


def _contact_polar_masks(
    trajectory: Trajectory,
    times: Sequence[float],
    omega_moon: float,
    site_xyz: Vec3,
    masks: Sequence[float] = MASKS_DEG,
) -> dict[float, list[Interval]]:
    """Contact intervals for one circular polar spacecraft.

    ``u`` is the spacecraft position dotted with the rotating site, divided
    by the orbital radius. Contact at a mask is ``u >= R cos(gamma_max)``.
    The derivative bound is the sum of the orbital and site angular rates.
    """
    if trajectory.phase_rad is None:
        raise ValueError("polar contact requires a stored phase")
    if not times:
        raise ValueError("times must not be empty")
    orbital_radius = trajectory.radius_min_km
    motion = trajectory.mean_motion_rad_s
    phase = trajectory.phase_rad
    sx, sy, sz = site_xyz
    rho = math.hypot(sx, sy)
    rate = motion * LUNAR_RADIUS_KM + omega_moon * rho
    if rate <= 0.0:
        raise RuntimeError("polar contact rate is not positive")
    mask_tuple = tuple(masks)
    u_mins = tuple(
        LUNAR_RADIUS_KM * math.cos(gamma_max_rad(mask_deg, LUNAR_RADIUS_KM, orbital_radius))
        for mask_deg in mask_tuple
    )
    found: list[list[Interval]] = [[] for _ in mask_tuple]
    cos = math.cos
    sin = math.sin
    t_end = times[-1]
    t = times[0]
    steps = 0
    while t < t_end - 1.0e-12:
        steps += 1
        if steps > 2_000_000:
            raise RuntimeError("polar contact search did not advance")
        theta = motion * t + phase
        angle = omega_moon * t
        sx_i = sx * cos(angle) - sy * sin(angle)
        u_now = cos(theta) * sx_i + sin(theta) * sz
        remaining = t_end - t
        jump = remaining
        above: list[bool] = []
        for u_min in u_mins:
            margin = u_now - u_min
            above.append(margin >= 0.0)
            tau = abs(margin) / rate
            if tau < jump:
                jump = tau
        if jump < RESOLVE_S:
            window = RESOLVE_S if remaining > RESOLVE_S else remaining
            t_right = t + window
            theta_r = motion * t_right + phase
            angle_r = omega_moon * t_right
            sx_r = sx * cos(angle_r) - sy * sin(angle_r)
            u_right = cos(theta_r) * sx_r + sin(theta_r) * sz
            for index, u_min in enumerate(u_mins):
                left_on = above[index]
                right_on = u_right >= u_min
                if left_on and right_on:
                    found[index].append((t, t_right))
                elif left_on != right_on:
                    lo, hi = t, t_right
                    lo_on = left_on
                    for _ in range(40):
                        mid = 0.5 * (lo + hi)
                        mid_theta = motion * mid + phase
                        mid_angle = omega_moon * mid
                        mid_sx = sx * cos(mid_angle) - sy * sin(mid_angle)
                        mid_on = cos(mid_theta) * mid_sx + sin(mid_theta) * sz >= u_min
                        if mid_on == lo_on:
                            lo = mid
                            lo_on = mid_on
                        else:
                            hi = mid
                        if hi - lo <= RESOLVE_S * 0.01:
                            break
                    if left_on:
                        found[index].append((t, hi))
                    elif hi < t_right:
                        found[index].append((hi, t_right))
            t = t_right
            continue
        destination = t + jump
        for index, is_above in enumerate(above):
            if is_above:
                found[index].append((t, destination))
        t = destination
    return {
        mask_deg: merge_intervals(spans) for mask_deg, spans in zip(mask_tuple, found)
    }


def _contact_all_masks(
    trajectory: Trajectory,
    times: Sequence[float],
    elevations: Sequence[float],
    slants: Sequence[float],
    omega_moon: float,
    site_fn: PositionFn,
    masks: Sequence[float] = MASKS_DEG,
) -> dict[float, list[Interval]]:
    """Contact intervals for every mask on one spacecraft.

    Endpoint elevations and one elevation-rate bound settle a coarse segment
    when they can. The remaining segments are bisected to RESOLVE_S.
    """
    mask_tuple = tuple(masks)
    found: list[list[Interval]] = [[] for _ in mask_tuple]
    speeds = _segment_moon_speeds(trajectory, times, omega_moon)
    scalar = isinstance(speeds, float)
    speed_cap = trajectory.speed_max_km_s
    if trajectory.frame != "rotating":
        speed_cap += omega_moon * trajectory.radius_max_km
    slant_floor = trajectory.radius_min_km - LUNAR_RADIUS_KM
    if slant_floor < 1.0:
        slant_floor = 1.0
    uniform_drop = (
        math.degrees(speed_cap / slant_floor * COARSE_STEP_S * 0.5) * MARGIN_BOUND_FACTOR
    )
    position_at = trajectory.position_at
    radius = LUNAR_RADIUS_KM
    atan2 = math.atan2
    sqrt = math.sqrt
    degrees = math.degrees
    n_masks = len(mask_tuple)

    def sample(instant: float) -> tuple[float, float]:
        site = site_fn(instant)
        spacecraft = position_at(instant)
        sx, sy, sz = site
        dx = spacecraft[0] - sx
        dy = spacecraft[1] - sy
        dz = spacecraft[2] - sz
        vertical = (dx * sx + dy * sy + dz * sz) / radius
        slant = sqrt(dx * dx + dy * dy + dz * dz)
        horizontal2 = slant * slant - vertical * vertical
        if horizontal2 < 0.0:
            horizontal2 = 0.0
        return degrees(atan2(vertical, sqrt(horizontal2))), slant

    def root(left: float, right: float, left_e: float, right_e: float, mask_deg: float) -> float:
        lo, hi = left, right
        lo_e, hi_e = left_e, right_e
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            mid_e, _slant = sample(mid)
            if (lo_e >= mask_deg) == (mid_e >= mask_deg):
                lo, lo_e = mid, mid_e
            else:
                hi, hi_e = mid, mid_e
            if hi - lo <= RESOLVE_S * 0.01:
                break
        if lo_e >= mask_deg:
            return hi
        return lo

    stack: list[tuple[float, float, float, float, float, float, float, tuple[int, ...]]] = []
    for index in range(len(times) - 1):
        start = times[index]
        end = times[index + 1]
        left_e = elevations[index]
        right_e = elevations[index + 1]
        left_s = slants[index]
        right_s = slants[index + 1]
        low = left_e if left_e < right_e else right_e
        high = left_e if left_e > right_e else right_e
        pending: list[int] = []
        for mask_index in range(n_masks):
            mask_deg = mask_tuple[mask_index]
            if low - uniform_drop >= mask_deg:
                found[mask_index].append((start, end))
            elif high + uniform_drop < mask_deg:
                continue
            else:
                pending.append(mask_index)
        if not pending:
            continue
        speed = speeds if scalar else speeds[index]
        drop = _elevation_drop_deg(left_s, right_s, speed, end - start)
        still: list[int] = []
        for mask_index in pending:
            mask_deg = mask_tuple[mask_index]
            if low - drop >= mask_deg:
                found[mask_index].append((start, end))
            elif high + drop < mask_deg:
                continue
            else:
                still.append(mask_index)
        if still:
            stack.append((start, end, left_e, left_s, right_e, right_s, speed, tuple(still)))

    while stack:
        start, end, left_e, left_s, right_e, right_s, speed, pending = stack.pop()
        dt = end - start
        drop = _elevation_drop_deg(left_s, right_s, speed, dt)
        low = left_e if left_e < right_e else right_e
        high = left_e if left_e > right_e else right_e
        still = []
        for mask_index in pending:
            mask_deg = mask_tuple[mask_index]
            if low - drop >= mask_deg:
                found[mask_index].append((start, end))
            elif high + drop < mask_deg:
                continue
            else:
                still.append(mask_index)
        if not still:
            continue
        if dt <= RESOLVE_S:
            for mask_index in still:
                mask_deg = mask_tuple[mask_index]
                if left_e >= mask_deg and right_e >= mask_deg:
                    found[mask_index].append((start, end))
                elif left_e >= mask_deg and right_e < mask_deg:
                    crossing = root(start, end, left_e, right_e, mask_deg)
                    if crossing > start:
                        found[mask_index].append((start, crossing))
                elif left_e < mask_deg and right_e >= mask_deg:
                    crossing = root(start, end, left_e, right_e, mask_deg)
                    if end > crossing:
                        found[mask_index].append((crossing, end))
                else:
                    mid = 0.5 * (start + end)
                    mid_e, _mid_s = sample(mid)
                    if mid_e >= mask_deg:
                        left_root = root(start, mid, left_e, mid_e, mask_deg)
                        right_root = root(mid, end, mid_e, right_e, mask_deg)
                        if right_root > left_root:
                            found[mask_index].append((left_root, right_root))
            continue
        mid = 0.5 * (start + end)
        mid_e, mid_s = sample(mid)
        pending_left = tuple(still)
        stack.append((mid, end, mid_e, mid_s, right_e, right_s, speed, pending_left))
        stack.append((start, mid, left_e, left_s, mid_e, mid_s, speed, pending_left))
    return {
        mask_deg: merge_intervals(found[index]) for index, mask_deg in enumerate(mask_tuple)
    }


def _contact_intervals(
    trajectory: Trajectory,
    times: Sequence[float],
    elevations: Sequence[float],
    slants: Sequence[float],
    mask_deg: float,
    omega_moon: float,
    site_fn: PositionFn,
) -> list[Interval]:
    """Contact intervals for one mask. Used by the fixed-Moon cap check."""
    return _contact_all_masks(
        trajectory,
        times,
        elevations,
        slants,
        omega_moon,
        site_fn,
        (mask_deg,),
    )[mask_deg]

def _constellation_min_elevation(
    times: Sequence[float],
    packs: Sequence[tuple[list[float], list[float], list[float]]],
    trajectories: Sequence[Trajectory],
    site_fn: PositionFn,
    omega_moon: float,
) -> float:
    count = len(packs[0][2])
    if len(packs) == 1:
        series = packs[0][2]
    else:
        series = list(packs[0][2])
        for pack in packs[1:]:
            elevations = pack[2]
            for index in range(count):
                if elevations[index] > series[index]:
                    series[index] = elevations[index]
    speed = max(_moon_frame_speed_km_s(trajectory, omega_moon) for trajectory in trajectories)
    last = len(times) - 1

    def slack_of(index: int) -> float:
        step = 0.0
        if index > 0:
            backward = times[index] - times[index - 1]
            if backward > step:
                step = backward
        if index < last:
            forward = times[index + 1] - times[index]
            if forward > step:
                step = forward
        min_slant = packs[0][1][index]
        for pack in packs[1:]:
            if pack[1][index] < min_slant:
                min_slant = pack[1][index]
        floor = min_slant - speed * step
        if floor < 1.0:
            floor = 1.0
        return math.degrees(speed / floor) * step * 0.5 * MARGIN_BOUND_FACTOR

    functions = tuple(trajectory.position_at for trajectory in trajectories)

    def sample(instant: float, site_time: PositionFn = site_fn, fns: tuple[PositionFn, ...] = functions) -> float:
        site = site_time(instant)
        best = elevation_deg(site, fns[0](instant))
        for fn in fns[1:]:
            value = elevation_deg(site, fn(instant))
            if value > best:
                best = value
        return best

    return _refined_minimum(times, series, sample, 0.0, slack_of=slack_of)


def _coverage_for_mask(
    site: Site,
    orbit: OrbitCase,
    mask_deg: float,
    times: Sequence[float],
    duration_s: float,
    night_s: float,
    rate: float,
    per_sat: Sequence[list[Interval]],
    joint_groups: Sequence[list[Interval]],
    slant: tuple[float, float] | None,
) -> Coverage:
    contact = union_intervals(per_sat)
    joint = union_intervals(joint_groups)
    duty, peak, burst = running_peak_buffer_gb(contact, duration_s, rate)
    gaps = circular_gaps(contact, duration_s)
    longest_s = max(gaps)
    gap_gb = volume_gb(rate, longest_s / 3600.0)
    night_contact = clip_contact(contact, 0.0, night_s)
    night_duty = contact_duration(night_contact) / night_s
    night_gap_h = linear_longest_gap(contact, 0.0, night_s) / 3600.0
    joint_duty = contact_duration(joint) / duration_s
    continuous = longest_s <= RESOLVE_S
    return Coverage(
        site_id=site.site_id,
        orbit_id=orbit.orbit_id,
        mask_deg=mask_deg,
        duty=duty,
        joint_duty=joint_duty,
        blackout_h=0.0 if continuous else longest_s / 3600.0,
        buffer_gap_gb=0.0 if continuous else gap_gb,
        buffer_peak_gb=0.0 if continuous and duty >= 1.0 else peak,
        burst_mbit_s=burst,
        slant_min_km=None if slant is None else slant[0],
        slant_max_km=None if slant is None else slant[1],
        continuous=continuous,
        duty_354=night_duty,
        blackout_354_h=night_gap_h,
    )


def _monotonicity_failures(coverage: Sequence[Coverage]) -> list[str]:
    failures: list[str] = []
    by_key: dict[tuple[str, str, float], float] = {}
    for row in coverage:
        by_key[(row.site_id, row.orbit_id, row.mask_deg)] = row.duty
    sites = []
    orbits = []
    for row in coverage:
        if row.site_id not in sites:
            sites.append(row.site_id)
        if row.orbit_id not in orbits:
            orbits.append(row.orbit_id)
    for site_id in sites:
        for orbit_id in orbits:
            duties = [by_key[(site_id, orbit_id, mask)] for mask in MASKS_DEG]
            if not (duties[0] + 1.0e-9 >= duties[1] and duties[1] + 1.0e-9 >= duties[2]):
                failures.append(f"mask {site_id} {orbit_id}")
    for altitude in POLAR_ALTITUDES_KM:
        tag = format_fixed(altitude, 0)
        for site_id in sites:
            for mask in MASKS_DEG:
                duties = [
                    by_key[(site_id, f"polar{tag}_n{count}", mask)]
                    for count in POLAR_COUNTS
                ]
                if not (duties[2] + 1.0e-9 >= duties[1] and duties[1] + 1.0e-9 >= duties[0]):
                    failures.append(f"constellation {site_id} polar{tag} mask {mask}")
    return failures


def _build_sanity(
    l2_km: float,
    coverage: Sequence[Coverage],
) -> tuple[Sanity, ...]:
    kepler_residual_max = kepler_max_residual()
    gamma_error = horizon_gamma_error()
    axis_error = l2_axis_elevation_error(l2_km)
    cap_error, cap_pass, _rows = spherical_cap_errors()
    mono = _monotonicity_failures(coverage)
    blocked = segment_sphere_margin_km((-l2_km, 0.0, 0.0), (MEAN_EARTH_MOON_KM, 0.0, 0.0))
    clear = segment_sphere_margin_km((-l2_km, HALO_AZ_KM, 0.0), (MEAN_EARTH_MOON_KM, 0.0, 0.0))
    checks = (
        Sanity(
            "kepler_residual",
            kepler_residual_max < 1.0e-12,
            "max |E - e sin E - M| on the fixed grid",
            format_sci(kepler_residual_max),
            "rad",
        ),
        Sanity(
            "horizon_gamma",
            gamma_error < 1.0e-12,
            "gamma_max(0 deg) minus acos(R / r_orb)",
            format_sci(gamma_error),
            "rad",
        ),
        Sanity(
            "l2_axis_elevation",
            axis_error < 1.0e-6,
            "max |numeric elevation - axial closed form|",
            format_sci(axis_error),
            "deg",
        ),
        Sanity(
            "l2_axis_earth_block",
            blocked < 0.0 and clear > 0.0,
            "on-axis L2 is occulted; a 20000 km offset is clear",
            format_fixed(blocked, 4),
            "km",
        ),
        Sanity(
            "spherical_cap",
            cap_pass,
            "max |fixed-Moon duty - spherical cap|; tolerance 1e-4",
            format_sci(cap_error),
            "1",
        ),
        Sanity(
            "mask_monotonicity",
            not any(item.startswith("mask ") for item in mono),
            "D(5 deg) >= D(10 deg) >= D(20 deg)",
            "0" if not any(item.startswith("mask ") for item in mono) else str(len(mono)),
            "count",
        ),
        Sanity(
            "constellation_monotonicity",
            not any(item.startswith("constellation ") for item in mono),
            "D(3 sat) >= D(2 sat) >= D(1 sat) for polar cases",
            "0" if not any(item.startswith("constellation ") for item in mono) else str(len(mono)),
            "count",
        ),
    )
    return checks


def evaluate_study() -> Study:
    """Propagate every case and reduce contact, buffer, and sanity metrics."""
    mu, gamma, l2_km, c2, omega_norm, halo_period_d, kappa = cr3bp_l2()
    if abs(l2_quintic(gamma, mu)) > 1.0e-10:
        raise RuntimeError("L2 quintic residual is above 1e-10")
    a_y = kappa * HALO_AX_KM
    omega_moon = 2.0 * math.pi / SIDEREAL_PERIOD_S
    omega_halo = omega_norm * omega_moon
    times = time_grid(SIDEREAL_PERIOD_S, COARSE_STEP_S)
    sites = load_sites()
    orbits = _orbit_cases(times, l2_km, a_y, omega_halo)
    rate = correlator_rate_mbit_s()
    night_s = NIGHT_HOURS_EQUATORIAL * 3600.0
    frames = ("rotating", "inertial")
    site_grids = {
        frame: {
            site.site_id: _site_grid(site, times, frame, omega_moon) for site in sites
        }
        for frame in frames
    }
    site_fns = {
        frame: {site.site_id: _site_at(site, frame, omega_moon) for site in sites}
        for frame in frames
    }
    earth_grids = {frame: _earth_grid(times, frame, omega_moon) for frame in frames}
    earth_fns = {frame: _earth_at(frame, omega_moon) for frame in frames}
    earth_by_traj: dict[int, tuple[list[Interval], float]] = {}
    los_by_pair: dict[tuple[int, str], tuple[list[float], list[float], list[float]]] = {}
    contact_by_pair: dict[tuple[int, str], dict[float, list[Interval]]] = {}
    slant_by_key: dict[tuple[int, str, float], tuple[float, float] | None] = {}
    coverage_rows: list[Coverage] = []
    geometry_rows: list[GeometryRow] = []
    earth_rows: list[EarthLos] = []
    for orbit in orbits:
        frame = orbit.trajectories[0].frame
        per_traj_earth: list[list[Interval]] = []
        margins: list[float] = []
        for trajectory in orbit.trajectories:
            key = id(trajectory)
            if key not in earth_by_traj:
                earth_by_traj[key] = _earth_intervals_for(
                    trajectory,
                    times,
                    earth_grids[frame],
                    earth_fns[frame],
                    omega_moon,
                )
            intervals, minimum = earth_by_traj[key]
            per_traj_earth.append(intervals)
            margins.append(minimum)
        any_earth = union_intervals(per_traj_earth)
        earth_duty = contact_duration(any_earth) / SIDEREAL_PERIOD_S
        earth_rows.append(
            EarthLos(
                orbit_id=orbit.orbit_id,
                duty=earth_duty,
                continuous=earth_duty >= 1.0 - 1.0e-9,
                min_margin_km=min(margins),
            )
        )
        for site in sites:
            site_fn = site_fns[frame][site.site_id]
            packs: list[tuple[list[float], list[float], list[float]]] = []
            for trajectory in orbit.trajectories:
                pair = (id(trajectory), site.site_id)
                if pair not in los_by_pair:
                    los_by_pair[pair] = _los_series(
                        trajectory.positions,
                        site_grids[frame][site.site_id],
                    )
                packs.append(los_by_pair[pair])
            geometry_rows.append(
                GeometryRow(
                    site.site_id,
                    orbit.orbit_id,
                    _constellation_min_elevation(
                        times,
                        packs,
                        orbit.trajectories,
                        site_fn,
                        omega_moon,
                    ),
                )
            )
            by_masks: list[dict[float, list[Interval]]] = []
            for trajectory, pack in zip(orbit.trajectories, packs):
                pair = (id(trajectory), site.site_id)
                cached = contact_by_pair.get(pair)
                if cached is None:
                    if trajectory.phase_rad is not None:
                        cached = _contact_polar_masks(
                            trajectory,
                            times,
                            omega_moon,
                            site_fn(0.0),
                        )
                    else:
                        cached = _contact_all_masks(
                            trajectory, times, pack[2], pack[1], omega_moon, site_fn
                        )
                    contact_by_pair[pair] = cached
                    position_at = trajectory.position_at
                    slants = pack[1]
                    for mask, intervals in cached.items():
                        slant_by_key[(pair[0], pair[1], mask)] = _slant_extrema_km(
                            times,
                            slants,
                            intervals,
                            position_at,
                            site_fn,
                        )
                by_masks.append(cached)
            for mask in MASKS_DEG:
                per_sat: list[list[Interval]] = []
                joint_groups: list[list[Interval]] = []
                slant: tuple[float, float] | None = None
                for by_mask, earth_intervals, trajectory in zip(
                    by_masks, per_traj_earth, orbit.trajectories
                ):
                    intervals = by_mask[mask]
                    per_sat.append(intervals)
                    joint_groups.append(intersect_intervals(intervals, earth_intervals))
                    found = slant_by_key[(id(trajectory), site.site_id, mask)]
                    if found is None:
                        continue
                    if slant is None:
                        slant = found
                    else:
                        slant = (min(slant[0], found[0]), max(slant[1], found[1]))
                coverage_rows.append(
                    _coverage_for_mask(
                        site,
                        orbit,
                        mask,
                        times,
                        SIDEREAL_PERIOD_S,
                        night_s,
                        rate,
                        per_sat,
                        joint_groups,
                        slant,
                    )
                )
    sanity = _build_sanity(l2_km, coverage_rows)
    return Study(
        sites=sites,
        orbits=orbits,
        coverage=tuple(coverage_rows),
        geometry=tuple(geometry_rows),
        earth=tuple(earth_rows),
        sanity=sanity,
        rate_mbit_s=rate,
        mu=mu,
        l2_gamma=gamma,
        l2_km=l2_km,
        c2=c2,
        halo_omega_norm=omega_norm,
        halo_period_d=halo_period_d,
        halo_kappa=kappa,
        halo_ay_km=a_y,
        inclination_deg=math.degrees(CRITICAL_INCLINATION_RAD),
        window_h=SIDEREAL_PERIOD_H,
        window_s=SIDEREAL_PERIOD_S,
        sane=all(item.passed for item in sanity),
    )


def _fmt_num(value: float | None, places: int) -> str:
    if value is None:
        return "undefined"
    return format_fixed(value, places)


def _fmt_flag(value: bool) -> str:
    return "yes" if value else "no"


def _row(
    record: str,
    item: str,
    case: str,
    quantity: str,
    value: str,
    unit: str,
    result_class: str,
) -> tuple[str, ...]:
    return (record, item, case, quantity, value, unit, result_class)


def _coverage_case(row: Coverage) -> str:
    return f"orbit={row.orbit_id};mask_deg={format_fixed(row.mask_deg, 0)}"


def csv_rows(study: Study) -> tuple[tuple[str, ...], ...]:
    rows: list[tuple[str, ...]] = []
    burst_high = burst_mbit_s(study.rate_mbit_s, FARSIDE_DUTY)
    burst_low = burst_mbit_s(study.rate_mbit_s, LOW_DUTY)
    constants: tuple[tuple[str, str, str, str, str], ...] = (
        ("gm_moon", format_fixed(GM_MOON_KM3_S2, 6), "km^3/s^2", RESULT_PUBLISHED, "DE430 lunar GM"),
        ("gm_earth", format_fixed(GM_EARTH_KM3_S2, 6), "km^3/s^2", RESULT_PUBLISHED, "DE430 terrestrial GM"),
        ("mean_distance", format_fixed(MEAN_EARTH_MOON_KM, 0), "km", RESULT_PUBLISHED, "mean Earth-Moon distance"),
        ("sidereal_period", format_fixed(SIDEREAL_PERIOD_D, 6), "d", RESULT_PUBLISHED, "sidereal month"),
        ("sidereal_period", format_fixed(study.window_h, 6), "h", RESULT_CALCULATED, "sidereal month in hours"),
        ("lunar_radius", format_fixed(LUNAR_RADIUS_KM, 1), "km", RESULT_PUBLISHED, "sim.halo_link.LUNAR_RADIUS_KM"),
        ("night_hours", format_fixed(NIGHT_HOURS_EQUATORIAL, 0), "h", RESULT_PUBLISHED, "equatorial lunar night"),
        ("gb_bytes", format_fixed(GB_BYTES, 0), "byte", RESULT_CALCULATED, "GB is 1e9 bytes"),
        ("correlator_rate", format_fixed(study.rate_mbit_s, 6), "Mbit/s", RESULT_CALCULATED, "P32"),
        ("mu", format_fixed(study.mu, 12), "1", RESULT_CALCULATED, "GM_M / (GM_E + GM_M)"),
        ("l2_gamma", format_fixed(study.l2_gamma, 12), "1", RESULT_CALCULATED, "CR3BP L2 distance in Earth-Moon units"),
        ("l2_distance", format_fixed(study.l2_km, 4), "km", RESULT_CALCULATED, "from the lunar center, anti-Earth axis"),
        ("l2_c2", format_fixed(study.c2, 6), "1", RESULT_CALCULATED, "CR3BP curvature at L2"),
        ("halo_omega", format_fixed(study.halo_omega_norm, 6), "1", RESULT_CALCULATED, "linear in-plane frequency, mean motion = 1"),
        ("halo_period", format_fixed(study.halo_period_d, 6), "d", RESULT_CALCULATED, "linear CR3BP period"),
        ("halo_kappa", format_fixed(study.halo_kappa, 6), "1", RESULT_CALCULATED, "along-track over radial amplitude"),
        ("critical_inclination", format_fixed(study.inclination_deg, 6), "deg", RESULT_CALCULATED, "cos^2 i = 1/5"),
        ("coarse_step", format_fixed(COARSE_STEP_S, 0), "s", RESULT_PLANNING, "coarse sample"),
        ("resolve", format_fixed(RESOLVE_S, 4), "s", RESULT_PLANNING, "edge resolution"),
        ("elfo_eccentricity", format_fixed(ELFO_ECCENTRICITY, 2), "1", RESULT_PLANNING, "shared ELFO eccentricity"),
        ("halo_ax", format_fixed(HALO_AX_KM, 0), "km", RESULT_PLANNING, "radial amplitude"),
        ("halo_ay", format_fixed(study.halo_ay_km, 4), "km", RESULT_CALCULATED, "kappa times radial amplitude"),
        ("halo_az", format_fixed(HALO_AZ_KM, 0), "km", RESULT_PLANNING, "out-of-plane amplitude"),
    )
    for item, value, unit, klass, note in constants:
        rows.append(_row("constant", item, note, "value", value, unit, klass))
    rows.append(_row("scope", "dec010", "", "status", "adopted", "flag", RESULT_PUBLISHED))
    rows.append(_row("scope", "issue_13", "", "status", "open", "flag", RESULT_PUBLISHED))
    for index, site in enumerate(study.sites, start=1):
        klass = RESULT_PLANNING if site.reference else RESULT_PUBLISHED
        case = "planning reference" if site.reference else f"adopted_rank={index}"
        rows.append(_row("site", site.site_id, case, "lat_deg", format_fixed(site.lat_deg, 4), "deg", klass))
        rows.append(_row("site", site.site_id, case, "lon_deg", format_fixed(site.lon_deg, 4), "deg", klass))
    for orbit in study.orbits:
        for quantity, value, unit, klass in orbit.detail:
            rows.append(_row("orbit", orbit.orbit_id, orbit.family, quantity, value, unit, klass))
    for earth in study.earth:
        rows.append(_row(
            "earth_los", earth.orbit_id, "", "duty", format_fixed(earth.duty, 6), "1", RESULT_CALCULATED,
        ))
        rows.append(_row(
            "earth_los", earth.orbit_id, "", "continuous", _fmt_flag(earth.continuous), "flag", RESULT_CALCULATED,
        ))
        rows.append(_row(
            "earth_los",
            earth.orbit_id,
            "",
            "min_margin_km",
            format_fixed(earth.min_margin_km, 4),
            "km",
            RESULT_CALCULATED,
        ))
    for row in study.geometry:
        rows.append(_row(
            "geometry",
            row.site_id,
            f"orbit={row.orbit_id}",
            "min_elevation_deg",
            format_fixed(row.min_elevation_deg, 4),
            "deg",
            RESULT_CALCULATED,
        ))
    for row in study.coverage:
        case = _coverage_case(row)
        rows.append(_row("coverage", row.site_id, case, "duty", format_fixed(row.duty, 6), "1", RESULT_CALCULATED))
        rows.append(_row("coverage", row.site_id, case, "joint_duty", format_fixed(row.joint_duty, 6), "1", RESULT_CALCULATED))
        rows.append(_row("coverage", row.site_id, case, "continuous", _fmt_flag(row.continuous), "flag", RESULT_CALCULATED))
        rows.append(_row("coverage", row.site_id, case, "blackout_h", format_fixed(row.blackout_h, 6), "h", RESULT_CALCULATED))
        rows.append(_row("coverage", row.site_id, case, "buffer_gap_gb", format_fixed(row.buffer_gap_gb, 4), "GB", RESULT_CALCULATED))
        rows.append(_row("coverage", row.site_id, case, "buffer_peak_gb", _fmt_num(row.buffer_peak_gb, 4), "GB", RESULT_CALCULATED))
        rows.append(_row("coverage", row.site_id, case, "burst_mbit_s", _fmt_num(row.burst_mbit_s, 6), "Mbit/s", RESULT_CALCULATED))
        rows.append(_row("coverage", row.site_id, case, "slant_min_km", _fmt_num(row.slant_min_km, 4), "km", RESULT_CALCULATED))
        rows.append(_row("coverage", row.site_id, case, "slant_max_km", _fmt_num(row.slant_max_km, 4), "km", RESULT_CALCULATED))
        rows.append(_row("coverage", row.site_id, case, "duty_354", format_fixed(row.duty_354, 6), "1", RESULT_CALCULATED))
        rows.append(_row("coverage", row.site_id, case, "blackout_354_h", format_fixed(row.blackout_354_h, 6), "h", RESULT_CALCULATED))
    rows.append(_row("reference", "farside_gateway", "duty=0.85", "duty", format_fixed(FARSIDE_DUTY, 2), "1", RESULT_PUBLISHED))
    rows.append(_row("reference", "farside_gateway", "duty=0.85", "burst_mbit_s", format_fixed(burst_high, 6), "Mbit/s", RESULT_CALCULATED))
    rows.append(_row("reference", "low_duty", "duty=0.05", "duty", format_fixed(LOW_DUTY, 2), "1", RESULT_PLANNING))
    rows.append(_row("reference", "low_duty", "duty=0.05", "burst_mbit_s", format_fixed(burst_low, 6), "Mbit/s", RESULT_CALCULATED))
    for item in study.sanity:
        rows.append(_row(
            "sanity",
            item.name,
            item.detail,
            "status",
            "pass" if item.passed else "fail",
            "flag",
            RESULT_CALCULATED,
        ))
        rows.append(_row(
            "sanity",
            item.name,
            item.detail,
            "metric",
            item.value,
            item.unit,
            RESULT_CALCULATED,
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


def _orbit_label(study: Study, orbit_id: str) -> str:
    for orbit in study.orbits:
        if orbit.orbit_id == orbit_id:
            return orbit.label
    raise KeyError(orbit_id)


def _site_label(site: Site) -> str:
    if site.site_id == "ISAEV":
        return "Isaev"
    if site.site_id == "MARE_MOSCOVIENSE":
        return "Mare Moscoviense"
    if site.site_id == "TSIOLKOVSKY":
        return "Tsiolkovsky"
    if site.site_id == EQUATORIAL_SITE_ID:
        return "Equatorial 180"
    return site.site_id


def render_markdown(study: Study) -> str:
    """Generated tables. Narrative lives in docs/relay-orbit-v1.md."""
    burst_high = burst_mbit_s(study.rate_mbit_s, FARSIDE_DUTY)
    burst_low = burst_mbit_s(study.rate_mbit_s, LOW_DUTY)
    lines: list[str] = []
    lines.append("# Far-side relay contact duty (v1)")
    lines.append("")
    lines.append(
        "Calculated quantities use `sim.relay_orbit`. The P32 rate and the burst "
        f"identities use `sim.delivery_relay`. The lunar radius is "
        f"{format_fixed(LUNAR_RADIUS_KM, 1)} km from `sim.halo_link`. The "
        f"{format_fixed(NIGHT_HOURS_EQUATORIAL, 0)} h night is "
        "`sim.night_power_sizing.NIGHT_HOURS_EQUATORIAL`. No contact duty in this "
        "file is measured. DEC-010 remains the adopted decision. Issue #13 remains open."
    )
    lines.append("")
    lines.append(
        f"The evaluation window is one sidereal month, {format_fixed(study.window_h, 6)} h "
        "(calculated from the published 27.321661 d period). Blackouts on that window are "
        "circular. The 354 h columns in the CSV are a linear prefix from the stated epoch "
        "and are not wrapped. The coarse step is "
        f"{format_fixed(COARSE_STEP_S, 0)} s. Edges are resolved to "
        f"{format_fixed(RESOLVE_S, 4)} s. Libration is ignored."
    )
    lines.append("")
    lines.append("## Constants")
    lines.append("")
    lines.append(
        _table(
            ("Item", "Value", "Unit", "Label"),
            (
                ("Lunar GM", format_fixed(GM_MOON_KM3_S2, 6), "km^3/s^2", "published, DE430"),
                ("Terrestrial GM", format_fixed(GM_EARTH_KM3_S2, 6), "km^3/s^2", "published, DE430"),
                ("Mean Earth-Moon distance", format_fixed(MEAN_EARTH_MOON_KM, 0), "km", "published"),
                ("Sidereal period", format_fixed(SIDEREAL_PERIOD_D, 6), "d", "published"),
                ("Sidereal period", format_fixed(study.window_h, 6), "h", "calculated"),
                ("Lunar radius", format_fixed(LUNAR_RADIUS_KM, 1), "km", "published"),
                ("Equatorial night", format_fixed(NIGHT_HOURS_EQUATORIAL, 0), "h", "published"),
                ("P32 correlator rate", format_fixed(study.rate_mbit_s, 6), "Mbit/s", "calculated"),
                ("Mass parameter mu", format_fixed(study.mu, 12), "1", "calculated"),
                ("L2 distance from the Moon", format_fixed(study.l2_km, 4), "km", "calculated"),
                ("Linear halo period", format_fixed(study.halo_period_d, 6), "d", "calculated"),
                ("Halo kappa", format_fixed(study.halo_kappa, 6), "1", "calculated"),
                ("Halo A_y", format_fixed(study.halo_ay_km, 4), "km", "calculated"),
                ("Critical inclination", format_fixed(study.inclination_deg, 6), "deg", "calculated"),
                ("FARSIDE Gateway duty", format_fixed(FARSIDE_DUTY, 2), "1", "published"),
                ("Burst at duty 0.85", format_fixed(burst_high, 6), "Mbit/s", "calculated"),
                ("Low duty", format_fixed(LOW_DUTY, 2), "1", "planning estimate"),
                ("Burst at duty 0.05", format_fixed(burst_low, 6), "Mbit/s", "calculated"),
            ),
        )
    )
    lines.append("")
    lines.append("## Sites")
    lines.append("")
    site_body = []
    for index, site in enumerate(study.sites, start=1):
        kind = "planning reference point" if site.reference else f"adopted rank {index}"
        label = "planning estimate" if site.reference else "published catalog coordinate"
        site_body.append((
            _site_label(site),
            site.site_id,
            format_fixed(site.lat_deg, 4),
            format_fixed(site.lon_deg, 4),
            kind,
            label,
        ))
    lines.append(_table(
        ("Site", "ID", "Latitude (deg)", "Longitude (deg)", "Role", "Label"),
        site_body,
    ))
    lines.append("")
    lines.append("## Baseline at 10 deg")
    lines.append("")
    lines.append(
        "Duty D is the fraction of the sidereal month with site contact. Joint D "
        "requires the same spacecraft to see the site and to keep a clear line of "
        "sight to Earth. The gap buffer is the correlator volume over the longest "
        "circular blackout. The peak buffer is the running-balance depth at burst "
        "rate 7.936/D. Both are undefined in the burst column when D is 0, and the "
        "peak is then undefined. GB is 1e9 bytes."
    )
    lines.append("")
    baseline = [
        row for row in study.coverage if row.mask_deg == BASELINE_MASK_DEG
    ]
    base_body = []
    for row in baseline:
        site = next(item for item in study.sites if item.site_id == row.site_id)
        base_body.append((
            _site_label(site),
            _orbit_label(study, row.orbit_id),
            format_fixed(row.duty, 6),
            format_fixed(row.joint_duty, 6),
            _fmt_flag(row.continuous),
            format_fixed(row.blackout_h, 6),
            format_fixed(row.buffer_gap_gb, 4),
            _fmt_num(row.buffer_peak_gb, 4),
            _fmt_num(row.burst_mbit_s, 6),
        ))
    lines.append(_table(
        (
            "Site",
            "Orbit",
            "D",
            "Joint D",
            "Continuous",
            "Blackout (h)",
            "Gap buffer (GB)",
            "Peak buffer (GB)",
            "Burst (Mbit/s)",
        ),
        base_body,
    ))
    lines.append("")
    lines.append("## Slant range and minimum elevation")
    lines.append("")
    lines.append(
        "Minimum elevation is the lowest elevation of the best spacecraft over the "
        "sidereal month. It does not depend on the mask. Slant range is evaluated "
        "only while that orbit is in contact at the 10 deg mask."
    )
    lines.append("")
    geo = {(row.site_id, row.orbit_id): row for row in study.geometry}
    slant_body = []
    for row in baseline:
        site = next(item for item in study.sites if item.site_id == row.site_id)
        elevation = geo[(row.site_id, row.orbit_id)]
        slant_body.append((
            _site_label(site),
            _orbit_label(study, row.orbit_id),
            format_fixed(elevation.min_elevation_deg, 4),
            _fmt_num(row.slant_min_km, 4),
            _fmt_num(row.slant_max_km, 4),
        ))
    lines.append(_table(
        ("Site", "Orbit", "Minimum elevation (deg)", "Slant min (km)", "Slant max (km)"),
        slant_body,
    ))
    lines.append("")
    lines.append("## Elevation-mask sensitivity")
    lines.append("")
    lines.append("Duty at 5, 10, and 20 deg. The 10 deg column repeats the baseline.")
    lines.append("")
    mask_index = {
        (row.site_id, row.orbit_id, row.mask_deg): row.duty for row in study.coverage
    }
    mask_body = []
    for site in study.sites:
        for orbit in study.orbits:
            mask_body.append((
                _site_label(site),
                orbit.label,
                format_fixed(mask_index[(site.site_id, orbit.orbit_id, 5.0)], 6),
                format_fixed(mask_index[(site.site_id, orbit.orbit_id, 10.0)], 6),
                format_fixed(mask_index[(site.site_id, orbit.orbit_id, 20.0)], 6),
            ))
    lines.append(_table(
        ("Site", "Orbit", "D at 5 deg", "D at 10 deg", "D at 20 deg"),
        mask_body,
    ))
    lines.append("")
    lines.append("## Earth line of sight")
    lines.append("")
    lines.append(
        "Earth-LOS duty is the fraction of the sidereal month on which at least one "
        "spacecraft has a line of sight to Earth that misses the lunar sphere. "
        "Minimum margin is the smallest miss-distance surplus of any one spacecraft. "
        "A negative margin means that spacecraft is occulted on part of the window. "
        "The union duty can still be 1."
    )
    lines.append("")
    earth_body = []
    for earth in study.earth:
        earth_body.append((
            _orbit_label(study, earth.orbit_id),
            format_fixed(earth.duty, 6),
            _fmt_flag(earth.continuous),
            format_fixed(earth.min_margin_km, 4),
        ))
    lines.append(_table(
        ("Orbit", "Earth-LOS duty", "Continuous", "Minimum margin (km)"),
        earth_body,
    ))
    lines.append("")
    lines.append("## Reference burst rates")
    lines.append("")
    lines.append(_table(
        ("Duty", "Meaning", "Burst (Mbit/s)", "Label"),
        (
            (
                format_fixed(FARSIDE_DUTY, 2),
                "published FARSIDE Gateway visibility",
                format_fixed(burst_high, 6),
                "burst calculated",
            ),
            (
                format_fixed(LOW_DUTY, 2),
                "planning-estimate low duty",
                format_fixed(burst_low, 6),
                "burst calculated",
            ),
        ),
    ))
    lines.append("")
    lines.append("## Sanity checks")
    lines.append("")
    sanity_body = tuple(
        (
            item.name,
            "pass" if item.passed else "fail",
            item.value,
            item.unit,
            item.detail,
        )
        for item in study.sanity
    )
    lines.append(_table(("Check", "Status", "Metric", "Unit", "Meaning"), sanity_body))
    lines.append("")
    return "\n".join(lines) + "\n"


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
        prog="python3 -m sim.relay_orbit",
        description=(
            "Write far-side relay contact, blackout, buffer, and burst tables. "
            "DEC-010 stays the adopted decision. Issue #13 stays open."
        ),
    )
    parser.add_argument(
        "--output-dir",
        default="results",
        help="Directory for relay_orbit_v1.csv and relay_orbit_v1.md. Default: results.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        study = evaluate_study()
        csv_path, md_path = write_results(args.output_dir, study)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    sys.stdout.write(f"{csv_path}\n{md_path}\n")
    if not study.sane:
        print("error: sanity checks failed", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
