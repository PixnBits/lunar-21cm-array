"""Lightweight checks for the Phase-1 hardware test-plan documents."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PLAN_DIR = ROOT / "docs" / "test-plans"

PLAN_FILES = (
    "README.md",
    "package-2.md",
    "package-3.md",
    "package-4.md",
    "package-5.md",
    "package-6.md",
)

PACKAGE_FILES = PLAN_FILES[1:]

REQUIRED_HEADINGS = (
    "## Objective and decision link",
    "## Quantities and acceptance criteria",
    "## Setup and equipment class",
    "## Procedure",
    "## Safety and regulatory constraints",
    "## Data products and file formats",
    "## Analysis",
    "## Go/no-go gate",
    "## Cost and schedule",
)

GO_SENTENCE = (
    "This package requires N Oliver's explicit go before any hardware work."
)
GO_README = (
    "Each of Packages 2-6 requires N Oliver's explicit go before any hardware work."
)

CURRENCY = re.compile(r"\$\d")


def _text(name: str) -> str:
    return (PLAN_DIR / name).read_text(encoding="utf-8")


def _cost_section(text: str) -> str:
    marker = "## Cost and schedule"
    start = text.index(marker)
    rest = text[start + len(marker) :]
    next_heading = rest.find("\n## ")
    if next_heading == -1:
        return rest
    return rest[:next_heading]


def test_plan_files_exist():
    for name in PLAN_FILES:
        assert (PLAN_DIR / name).is_file(), name


@pytest.mark.parametrize("name", PACKAGE_FILES)
def test_package_has_required_headings(name: str):
    lines = _text(name).splitlines()
    for heading in REQUIRED_HEADINGS:
        assert heading in lines, f"{name} missing {heading}"


@pytest.mark.parametrize("name", PACKAGE_FILES)
def test_package_go_sentence(name: str):
    assert GO_SENTENCE in _text(name)


def test_readme_go_sentence():
    text = _text("README.md")
    assert GO_README in text or GO_SENTENCE in text


@pytest.mark.parametrize("name", PACKAGE_FILES)
def test_cost_section_is_uncosted_or_tbd(name: str):
    section = _cost_section(_text(name))
    assert "not found / not yet costed" in section or "TBD" in section


@pytest.mark.parametrize("name", PACKAGE_FILES)
def test_package_has_no_currency_amount(name: str):
    assert CURRENCY.search(_text(name)) is None
