# SPDX-License-Identifier: Apache-2.0
"""Readers for the copies of the process rules that are not JSON: the rule rows
of the DRC deck and the tables of docs/technology.md."""

import re

from repository import ROOT

RULE_DECKS = ROOT / "libs.tech/klayout/tech/drc/rule_decks"
DOC = ROOT / "docs/technology.md"

_NUMBER = r"([0-9]+(?:\.[0-9]+)?)"


def deck_metal_rows():
    """{name: (width, space, max width)} from the rows of metal.drc."""
    text = (RULE_DECKS / "metal.drc").read_text(encoding="utf-8")
    row = rf'\[\w+, "(\w+)", {_NUMBER}, {_NUMBER}, {_NUMBER}\]'
    return {name: tuple(map(float, values)) for name, *values in re.findall(row, text)}


def deck_via_rows():
    """{name: (size, space, below, enc below, above, enc above)} from the rows of via.drc."""
    text = (RULE_DECKS / "via.drc").read_text(encoding="utf-8")
    row = rf'\[\w+, "(\w+)", {_NUMBER}, {_NUMBER}, \w+, "(\w+)", {_NUMBER}, \w+, "(\w+)", {_NUMBER}\]'
    return {name: (float(size), float(space), below, float(enc_below), above, float(enc_above))
            for name, size, space, below, enc_below, above, enc_above in re.findall(row, text)}


def deck_rule_ids():
    """Every rule id the decks can write, with the metal and via rows expanded."""
    ids = {f"{name}.{rule}" for name in deck_metal_rows() for rule in "abc"}
    ids |= {f"{name}.{rule}" for name in deck_via_rows() for rule in "abcd"}
    text = "".join(path.read_text(encoding="utf-8") for path in RULE_DECKS.glob("*.drc"))
    return ids | set(re.findall(r'output\("([A-Z]+\.[a-z])"', text))


def numbers(cell):
    """The numbers written in a table cell, in order."""
    return [float(n) for n in re.findall(r"-?[0-9]+(?:\.[0-9]+)?", cell)]


def doc_table(first_header):
    """{first cell: [other cells]} of the docs/technology.md table whose first
    header cell is `first_header`."""
    lines = DOC.read_text(encoding="utf-8").splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith(f"| {first_header} |"))
    rows = {}
    for line in lines[start + 2:]:
        if not line.startswith("|"):
            break
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        rows[cells[0]] = cells[1:]
    return rows
