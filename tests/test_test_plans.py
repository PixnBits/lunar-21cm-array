"""Checks for the Phase-1 hardware test-plan documents.

The citation checks read the plan text. A changed digit, unit, or label in a
plan file fails here when the cited source no longer contains that text.
"""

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
LABEL = re.compile(
    r"\b(?:measured|calculated|planning[ -]estimates?|published|TBD)\b",
    re.IGNORECASE,
)
PATH_RE = re.compile(r"`((?:docs|results|data)/[^`]+\.(?:md|csv))`")
# A following '.' ends a sentence. A following '.digit' or exponent continues the number.
_NUM_END = r"(?![\d])(?!\.\d)(?![eE][+\-]?\d)"
# Optional j covers engineering form j1331.2898. The captured token is the digits.
NUMBER_RE = re.compile(
    r"(?<![\w.])[+\u2212-]?j?("
    r"\d+\.\d+(?:[eE][+\u2212-]?\d+)?"
    r"|\d+[eE][+\u2212-]?\d+"
    r"|\d+"
    rf"){_NUM_END}"
)
POWER_RE = re.compile(rf"(?<![\w.])\d+\^[\u2212-]\d+{_NUM_END}")
SECTION_RE = re.compile(
    r"Sections?\s+\d+(?:\.\d+)*(?:(?:\s*,\s*|\s+and\s+)\d+(?:\.\d+)*)*",
    re.IGNORECASE,
)

# Longest first so m^2 is not read as m, and m/s is not read as m.
_UNIT_LIST = (
    "dBµV/m",
    "nV/√Hz",
    "V/√Hz",
    "kg/W",
    "Wh/kg",
    "m^2",
    "mJy",
    "Mbit/s",
    "m/s",
    "°C",
    "dB",
    "mK",
    "kHz",
    "MHz",
    "GHz",
    "Hz",
    "nF",
    "pF",
    "mm",
    "km",
    "M\u03a9",
    "ohm",
    "deg",
    "GB",
    "bar",
    "Pa",
    "Wh",
    "W",
    "kg",
    "m",
    "s",
    "h",
    "K",
    "V",
    "%",
)
_UNIT_ALT = "|".join(re.escape(unit) for unit in _UNIT_LIST)
UNIT_RE = re.compile(rf"(?<![\w/^])(?:{_UNIT_ALT})(?![\w/^])")
QTY_RE = re.compile(
    rf"(?<![\w.])[+\u2212-]?(?:\d+\.\d+(?:[eE][+\u2212-]?\d+)?|\d+[eE][+\u2212-]?\d+|\d+)"
    rf"(?:\s*[\u2013\u2212-]\s*(?:\d+\.\d+(?:[eE][+\u2212-]?\d+)?|\d+[eE][+\u2212-]?\d+|\d+))?"
    rf"\s*(?:{_UNIT_ALT})(?![\w/^])"
)

# Citation phrase -> heading text in the cited file.
_NAMED_SECTIONS = (
    ("unknown-offset calibration", "Unknown-offset calibration"),
    ("allowable unknown sigma", "Allowable unknown sigma"),
    ("re-placement", "Re-placement"),
    ("dipole orientation", "Dipole orientation"),
    ("night power ledger", "Night power"),
    ("pathfinder ledger", "Pathfinder"),
    ("emissions ledger", "Emissions"),
    ("headline table", "Headline"),
    ("5 mhz section", "5 MHz"),
    ("gate 4", "Gate 4"),
    ("definitions", "Definitions"),
    ("summary", "Summary"),
    ("results", "Results"),
)

_LOCATORS = (
    r"https?://\S+",
    r"`[^`]+`",
    r"\b(?:CISPR|EN)\s+\d+\b",
    r"\bNSPM-\d+\b",
    r"\bMIL-STD-\d+G?\b",
    r"\bRA\.\d+-\d+\b",
    r"\bITU-R\b",
    r"\bSections?\s+\d+(?:\.\d+)*(?:(?:\s*,\s*|\s+and\s+)\d+(?:\.\d+)*)*",
    r"\bDEC-\d+\b",
    r"\bitems?\s+\d+\b",
    r"\bsteps?\s+\d+(?:\s*(?:through|to|and|[-–])\s*\d+)*\b",
    r"\bissues?\s+#\d+\b",
    r"\bPR\s+#\d+\b",
    r"\bPackages?\s+\d+\b",
    r"\bCriterion\s+\d+\b",
    r"\bTable\s+(?:[IVX]+|\d+)\b",
    r"\bet al\.?\s+\d{4}\b",
    r"\d{4}-\d{2}-\d{2}",
)
_LOCATOR_RE = re.compile("|".join(_LOCATORS), re.IGNORECASE)

_SOURCE_CACHE: dict[str, str] = {}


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


def _norm(text: str) -> str:
    return (
        text.replace("\u2212", "-")
        .replace("\u2013", "-")
        .replace("\u00d7", "x")
    )


def _has_label(line: str) -> bool:
    for match in LABEL.finditer(line):
        prefix = line[: match.start()]
        if re.search(r"\bnot\s+$", prefix, re.IGNORECASE):
            continue
        return True
    return False


def _heading_number(title: str) -> str | None:
    """Numbered section id, or None for a title such as '5 MHz'."""
    dotted = re.match(r"^(\d+(?:\.\d+)*)\.\s+\S", title)
    if dotted:
        return dotted.group(1)
    nested = re.match(r"^(\d+\.\d+(?:\.\d+)*)\s+\S", title)
    if nested:
        return nested.group(1)
    return None


def _is_child(number: str, parent: str) -> bool:
    return number == parent or number.startswith(parent + ".")


def _section_text(path: Path, ident: str) -> str:
    """Body of a numbered section, a DEC entry, or a named heading.

    A top-level '## N.' span keeps unnumbered headings until the next
    numbered section with a different integer. That is how phase1 Section 2
    holds the summary ledgers. A '### N.M' span stops at the next numbered
    heading that is not N.M or a child of it.
    """
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    headings: list[tuple[int, int, str]] = []
    for index, line in enumerate(lines):
        match = re.match(r"^(#{1,6})\s+(.*?)\s*$", line)
        if match:
            headings.append((index, len(match.group(1)), match.group(2).strip()))

    ident_key = ident.lower()
    start: int | None = None
    start_level = 0
    numbered = bool(re.fullmatch(r"\d+(?:\.\d+)*", ident))
    for index, level, title in headings:
        if numbered:
            number = _heading_number(title)
            if number == ident:
                start = index
                start_level = level
                break
            continue
        if ident.upper().startswith("DEC-"):
            if title.startswith(ident + ":") or title.startswith(ident + " "):
                start = index
                start_level = level
                break
            continue
        number = _heading_number(title)
        bare = title if number is None else title[len(number) :].lstrip(". ").strip()
        bare_key = bare.lower()
        if (
            bare_key == ident_key
            or bare_key.startswith(ident_key + " ")
            or bare_key.startswith(ident_key + ":")
        ):
            start = index
            start_level = level
            break
    if start is None:
        raise AssertionError(f"{path.relative_to(ROOT)} has no section {ident!r}")

    end = len(lines)
    if numbered:
        for index, _level, title in headings:
            if index <= start:
                continue
            number = _heading_number(title)
            if number is not None and not _is_child(number, ident):
                end = index
                break
    else:
        for index, level, _title in headings:
            if index <= start:
                continue
            if level <= start_level:
                end = index
                break
    return "".join(lines[start:end])


def _source_text(rel: str) -> str:
    if rel not in _SOURCE_CACHE:
        path = ROOT / rel
        assert path.is_file(), rel
        _SOURCE_CACHE[rel] = path.read_text(encoding="utf-8")
    return _SOURCE_CACHE[rel]


def _named_in(fragment: str) -> list[str]:
    found: list[str] = []
    lowered = fragment.lower()
    for phrase, heading in _NAMED_SECTIONS:
        if re.search(rf"\b{re.escape(phrase)}\b", lowered):
            found.append(heading)
    return found


def _section_ids(fragment: str) -> list[str]:
    ids: list[str] = []
    for match in SECTION_RE.finditer(fragment):
        ids.extend(re.findall(r"\d+(?:\.\d+)*", match.group(0)))
    ids.extend(_named_in(fragment))
    return ids


def _targets(source_cell: str) -> list[tuple[str, list[str]]] | None:
    """In-repo files and the sections named with each file.

    Return None when the cell says 'Same sources'. DEC-NNN always cites
    docs/decision-log.md, including when it sits beside another file.
    """
    if source_cell.lower().startswith("same sources"):
        return None
    matches = list(PATH_RE.finditer(source_cell))
    targets: list[tuple[str, list[str]]] = []
    if not matches:
        decisions = re.findall(r"DEC-\d+", source_cell)
        if decisions:
            return [("docs/decision-log.md", decisions)]
        return []
    prefix = source_cell[: matches[0].start()]
    prefix_decisions = re.findall(r"DEC-\d+", prefix)
    if prefix_decisions:
        targets.append(("docs/decision-log.md", prefix_decisions))
    for index, match in enumerate(matches):
        stop = matches[index + 1].start() if index + 1 < len(matches) else len(source_cell)
        chunk = source_cell[match.end() : stop]
        targets.append((match.group(1), _section_ids(chunk)))
        for decision in re.findall(r"DEC-\d+", chunk):
            targets.append(("docs/decision-log.md", [decision]))
    return targets


def _strip_locators(text: str) -> str:
    return _LOCATOR_RE.sub(" ", text)


def _tokens(fragment: str) -> list[str]:
    """Cited numeric tokens, excluding section numbers and standard identifiers."""
    cleaned = _strip_locators(_norm(fragment))
    found: list[str] = []
    masked = cleaned
    for match in POWER_RE.finditer(cleaned):
        token = _norm(match.group(0)).lstrip("+")
        found.append(token)
        masked = masked[: match.start()] + (" " * len(match.group(0))) + masked[match.end() :]
    for match in NUMBER_RE.finditer(masked):
        token = _norm(match.group(1)).lstrip("+")
        found.append(token)
    return found


def _boundary(token: str) -> re.Pattern[str]:
    return re.compile(r"(?<![\w.])j?" + re.escape(_norm(token)) + _NUM_END)


def _spans_for(rel: str, idents: list[str]) -> list[str]:
    if not idents:
        return [_source_text(rel)]
    path = ROOT / rel
    return [_section_text(path, ident) for ident in idents]


def _column_header_units(text: str, match: re.Match[str]) -> set[str]:
    """Units in the markdown header of the cell that holds this match."""
    line_start = text.rfind("\n", 0, match.start()) + 1
    line_end = text.find("\n", match.start())
    if line_end == -1:
        line_end = len(text)
    line = text[line_start:line_end]
    if not line.lstrip().startswith("|"):
        return set()
    pipes = line[: match.start() - line_start].count("|")
    cursor = line_start
    header: str | None = None
    while cursor > 0:
        prev_end = cursor - 1
        prev_start = text.rfind("\n", 0, prev_end) + 1
        prev = text[prev_start:prev_end]
        if re.match(r"^\s*\|?\s*-{3,}", prev):
            if prev_start == 0:
                return set()
            header_start = text.rfind("\n", 0, prev_start - 1) + 1
            header = text[header_start : prev_start - 1]
            break
        if not prev.lstrip().startswith("|"):
            return set()
        cursor = prev_start
    if header is None or not header.lstrip().startswith("|"):
        return set()
    cells = header.split("|")
    if pipes >= len(cells):
        return set()
    return {unit.group(0) for unit in UNIT_RE.finditer(cells[pipes])}


def _adjacent_units(span: str, token: str) -> set[str]:
    """Units written on the value, in the preceding cell, or in its column header.

    '| sigma_phi (deg) | 11.5171 |' and '| 720.000 |' under 'Per element (Mbit/s)'
    both count. A unit earlier on the line, after another number, does not.
    """
    units: set[str] = set()
    text = _norm(span)
    for match in _boundary(token).finditer(text):
        line_end = text.find("\n", match.end())
        if line_end == -1:
            line_end = len(text)
        rest = text[match.end() : line_end].lstrip(" \t|")
        unit = UNIT_RE.match(rest)
        if unit:
            units.add(unit.group(0))
        line_start = text.rfind("\n", 0, match.start()) + 1
        before = text[line_start : match.start()].rstrip(" \t|")
        back = re.search(rf"(?:^|[\s|(])({_UNIT_ALT})\)?\s*$", before)
        if back:
            units.add(back.group(1))
        units |= _column_header_units(text, match)
    return units


def _plan_units(unit_cell: str) -> list[str]:
    return [unit.group(0) for unit in UNIT_RE.finditer(unit_cell)]


def _quantity_rows(text: str) -> list[tuple[int, list[str]]]:
    rows: list[tuple[int, list[str]]] = []
    in_section = False
    seen_header = False
    for number, line in enumerate(text.splitlines(), 1):
        if line.startswith("## Quantities and acceptance criteria"):
            in_section = True
            continue
        if in_section and line.startswith("## "):
            break
        if not in_section or not line.startswith("|"):
            continue
        if re.match(r"^\|\s*---", line):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if not seen_header:
            seen_header = True
            continue
        assert len(cells) == 5, f"line {number} has {len(cells)} cells"
        rows.append((number, cells))
    return rows


def _row_targets(cells: list[str], previous: list[tuple[str, list[str]]]) -> list[tuple[str, list[str]]]:
    parsed = _targets(cells[3])
    if parsed is None:
        assert previous, "Same sources has no previous citation"
        return previous
    return parsed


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


@pytest.mark.parametrize("name", PACKAGE_FILES)
def test_cited_quantity_values_trace_to_source(name: str):
    """Every numeric token in a quantity-table source cell is in the cited text.

    The token is read from the plan file. 'Same sources' keeps the previous
    row's files and sections. A boundary match rejects a token that is only a
    prefix of a longer number.
    """
    previous: list[tuple[str, list[str]]] = []
    for line_no, cells in _quantity_rows(_text(name)):
        targets = _row_targets(cells, previous)
        if targets:
            previous = targets
        tokens = _tokens(cells[3])
        if not tokens or not targets:
            continue
        located: list[tuple[str, str, str]] = []
        for rel, idents in targets:
            texts = _spans_for(rel, idents)
            labels = idents or ["(whole file)"]
            located.extend((rel, label, span) for label, span in zip(labels, texts))
        plan_units = _plan_units(cells[1])
        covered: set[str] = set()
        for token in tokens:
            hits = [
                (rel, label, _adjacent_units(span, token))
                for rel, label, span in located
                if _boundary(token).search(_norm(span))
            ]
            assert hits, (
                f"{name}:{line_no} cites {token!r} but it is not in "
                + ", ".join(f"{rel} {label}" for rel, label, _span in located)
            )
            # The plan line itself must contain the token the source was searched for.
            assert _boundary(token).search(_norm(cells[3])), (
                f"{name}:{line_no} lost {token!r} from the plan source cell"
            )
            for _rel, _label, units in hits:
                covered |= units
        for unit in plan_units:
            assert unit in covered, (
                f"{name}:{line_no} unit {unit!r} is not next to a cited value in the cited section"
            )
        if not plan_units and "%" in covered:
            raise AssertionError(
                f"{name}:{line_no} source writes a value with % and the unit cell does not"
            )


@pytest.mark.parametrize("name", PACKAGE_FILES)
def test_quantity_rows_have_provenance_label(name: str):
    """Each quantities-table data row carries an accepted provenance label."""
    for line_no, cells in _quantity_rows(_text(name)):
        line = " | ".join(cells)
        assert _has_label(line), f"{name}:{line_no} has no provenance label: {cells[0]}"


@pytest.mark.parametrize("name", PLAN_FILES)
def test_to_be_confirmed_lines_have_no_digits(name: str):
    for line_no, line in enumerate(_text(name).splitlines(), 1):
        if re.search(r"to be confirmed", line, re.IGNORECASE):
            assert not re.search(r"\d", line), f"{name}:{line_no} {line}"


@pytest.mark.parametrize("name", PLAN_FILES)
def test_physical_quantity_lines_are_labeled(name: str):
    """A prose line that states a number with a unit carries a provenance label."""
    for line_no, line in enumerate(_text(name).splitlines(), 1):
        if line.lstrip().startswith("#"):
            continue
        if re.match(r"^\|\s*---", line):
            continue
        if not QTY_RE.search(_norm(line)):
            continue
        # A section title such as '5 MHz section' is a heading name, not a quantity.
        quantities = [
            match.group(0)
            for match in QTY_RE.finditer(_norm(line))
            if not re.match(r"\s+section\b", _norm(line)[match.end() :], re.IGNORECASE)
        ]
        if not quantities:
            continue
        assert _has_label(line), f"{name}:{line_no} unlabeled quantity: {line.strip()}"


def _sentences(line: str) -> list[str]:
    return re.split(r"(?<=[.!?])\s+(?=[A-Z`])", line)


def _prose_tokens(sentence: str) -> list[str]:
    """Decimals, powers, and integers that carry a unit. Locators are removed."""
    cleaned = _strip_locators(_norm(sentence))
    kept: list[str] = []
    masked = cleaned
    for match in POWER_RE.finditer(cleaned):
        kept.append(_norm(match.group(0)).lstrip("+"))
        masked = masked[: match.start()] + (" " * len(match.group(0))) + masked[match.end() :]
    for match in NUMBER_RE.finditer(masked):
        token = _norm(match.group(1)).lstrip("+")
        if re.search(r"[.eE^]", token):
            kept.append(token)
            continue
        rest = cleaned[match.end() : match.end() + 48].lstrip(" \t|")
        if UNIT_RE.match(rest):
            kept.append(token)
    return kept


@pytest.mark.parametrize("name", PLAN_FILES)
def test_prose_cited_values_trace_to_source(name: str):
    """A cited decimal, power, or number-with-unit outside a table cell is in the cited section."""
    text = _text(name)
    in_quantity_table = False
    seen_header = False
    for line_no, line in enumerate(text.splitlines(), 1):
        if line.startswith("## Quantities and acceptance criteria"):
            in_quantity_table = True
            seen_header = False
            continue
        if in_quantity_table and line.startswith("## "):
            in_quantity_table = False
        if in_quantity_table and line.startswith("|"):
            if seen_header or "Quantity" in line:
                seen_header = True
                continue
        for sentence in _sentences(line):
            targets = _targets(sentence)
            if targets is None or not targets:
                decisions = re.findall(r"DEC-\d+", sentence)
                if decisions and not PATH_RE.search(sentence):
                    targets = [("docs/decision-log.md", decisions)]
                else:
                    continue
            tokens = _prose_tokens(sentence)
            if not tokens:
                continue
            located: list[tuple[str, str, str]] = []
            for rel, idents in targets:
                texts = _spans_for(rel, idents)
                labels = idents or ["(whole file)"]
                located.extend((rel, label, span) for label, span in zip(labels, texts))
            for token in tokens:
                assert any(_boundary(token).search(_norm(span)) for _rel, _label, span in located), (
                    f"{name}:{line_no} cites {token!r} but it is not in "
                    + ", ".join(f"{rel} {label}" for rel, label, _span in located)
                )
