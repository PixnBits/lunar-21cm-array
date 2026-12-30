"""Tests for lunar-night storage and radioisotope sizing."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from sim.night_power_sizing import (
    DEFAULT_LOADS_W,
    LI_ION_SOA_WH_PER_KG,
    LUSEE_DISCHARGE_EFFICIENCY,
    LUSEE_PACK_WH_PER_KG,
    LUSEE_USABLE_FRACTION,
    MMRTG_BOL_W,
    MMRTG_EOL_W,
    MMRTG_MASS_KG,
    NIGHT_HOURS_EQUATORIAL,
    URFC_ANALYSIS_WH_PER_KG,
    night_energy_wh,
    rtg_count,
    rtg_mass_kg,
    storage_mass_kg,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
TRADE_STUDY = REPO_ROOT / "docs" / "night-power-trade-v1.md"


def _run_cli(args: list[str] | None = None) -> subprocess.CompletedProcess[str]:
    command = [sys.executable, "-m", "sim.night_power_sizing"]
    if args:
        command.extend(args)
    return subprocess.run(
        command,
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def _section_4_table() -> str:
    lines = TRADE_STUDY.read_text(encoding="utf-8").splitlines()
    start = next(
        index
        for index, line in enumerate(lines)
        if line.startswith("| Night load (planning estimate) |")
    )
    table: list[str] = []
    for line in lines[start:]:
        if not line.startswith("|"):
            break
        table.append(line)
    if len(table) != 6:
        raise AssertionError(f"expected 6 Section 4 table lines, found {len(table)}")
    return "\n".join(table) + "\n"


def test_braces_nameplate_mass_matches_published_comparison() -> None:
    # 10 kW x 354 h / 160 Wh/kg = 22,125 kg (calculated; BRACES-TP comparison).
    assert storage_mass_kg(10000, 354, 160) == 22125


def test_section_4_spot_checks() -> None:
    assert storage_mass_kg(20, NIGHT_HOURS_EQUATORIAL, LI_ION_SOA_WH_PER_KG) == pytest.approx(
        44.25, abs=0.05
    )
    assert storage_mass_kg(
        20,
        NIGHT_HOURS_EQUATORIAL,
        LI_ION_SOA_WH_PER_KG,
        usable_fraction=LUSEE_USABLE_FRACTION,
        discharge_efficiency=LUSEE_DISCHARGE_EFFICIENCY,
    ) == pytest.approx(66.54, abs=0.05)
    assert storage_mass_kg(500, NIGHT_HOURS_EQUATORIAL, LI_ION_SOA_WH_PER_KG) == pytest.approx(
        1106.25, abs=0.05
    )
    assert storage_mass_kg(
        500, NIGHT_HOURS_EQUATORIAL, URFC_ANALYSIS_WH_PER_KG
    ) == pytest.approx(217.44, abs=0.05)
    assert storage_mass_kg(20, NIGHT_HOURS_EQUATORIAL, LUSEE_PACK_WH_PER_KG) == pytest.approx(
        49.44, abs=0.05
    )


def test_night_energy_is_power_times_duration() -> None:
    assert night_energy_wh(20, 354) == 7080
    assert night_energy_wh(500, 354) == 177000


def test_rtg_count_boundaries() -> None:
    assert rtg_count(100, MMRTG_BOL_W) == 1
    assert rtg_count(100, MMRTG_EOL_W) == 2
    assert rtg_count(500, MMRTG_BOL_W) == 5
    assert rtg_count(500, MMRTG_EOL_W) == 7
    assert rtg_count(110, MMRTG_BOL_W) == 1
    assert rtg_count(0, MMRTG_BOL_W) == 0
    assert rtg_count(220, 110) == 2
    assert rtg_count(72, 72) == 1


def test_rtg_mass_is_count_times_unit_mass() -> None:
    assert rtg_mass_kg(500, MMRTG_BOL_W, MMRTG_MASS_KG) == 225
    assert rtg_mass_kg(500, MMRTG_EOL_W, MMRTG_MASS_KG) == 315
    assert rtg_mass_kg(0, MMRTG_BOL_W, MMRTG_MASS_KG) == 0


def test_full_usable_fraction_and_efficiency_are_accepted() -> None:
    mass = storage_mass_kg(
        20,
        354,
        160,
        usable_fraction=1.0,
        discharge_efficiency=1.0,
    )
    assert mass == pytest.approx(44.25, abs=0.05)


def test_default_loads_are_illustrative_planning_estimates() -> None:
    assert DEFAULT_LOADS_W == (20.0, 50.0, 100.0, 500.0)


@pytest.mark.parametrize(
    "invoke",
    [
        lambda: night_energy_wh(0, 354),
        lambda: night_energy_wh(-20, 354),
        lambda: night_energy_wh(20, 0),
        lambda: night_energy_wh(20, -1),
        lambda: night_energy_wh(float("nan"), 354),
        lambda: night_energy_wh(float("inf"), 354),
        lambda: storage_mass_kg(0, 354, 160),
        lambda: storage_mass_kg(20, 0, 160),
        lambda: storage_mass_kg(20, 354, 0),
        lambda: storage_mass_kg(20, 354, -10),
        lambda: storage_mass_kg(20, 354, 160, 0),
        lambda: storage_mass_kg(20, 354, 160, -0.1),
        lambda: storage_mass_kg(20, 354, 160, 1.01),
        lambda: storage_mass_kg(20, 354, 160, 1, 0),
        lambda: storage_mass_kg(20, 354, 160, 1, 1.01),
        lambda: storage_mass_kg(20, 354, 160, usable_fraction=float("nan")),
        lambda: rtg_count(-1, 110),
        lambda: rtg_count(10, 0),
        lambda: rtg_count(10, -5),
        lambda: rtg_count(float("nan"), 110),
        lambda: rtg_mass_kg(-1, 110, 45),
        lambda: rtg_mass_kg(10, 0, 45),
        lambda: rtg_mass_kg(10, 110, 0),
        lambda: rtg_mass_kg(10, 110, -45),
    ],
)
def test_invalid_inputs_raise_value_error(invoke) -> None:
    with pytest.raises(ValueError):
        invoke()


def test_cli_default_matches_section_4() -> None:
    result = _run_cli()
    assert result.returncode == 0
    assert "1,106.3" in result.stdout
    assert "66.5" in result.stdout
    assert result.stdout == _section_4_table()


def test_cli_help_exits_zero() -> None:
    result = _run_cli(["--help"])
    assert result.returncode == 0
    assert "--night-hours" in result.stdout
    assert "--loads" in result.stdout
    assert "--usable-fraction" in result.stdout
    assert "--discharge-efficiency" in result.stdout
    assert "30%" in result.stdout
