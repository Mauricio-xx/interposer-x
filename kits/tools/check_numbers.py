# SPDX-License-Identifier: Apache-2.0
"""Hold every number of a kit to its row in provenance.json.

    python check_numbers.py <kit folder>

A row says where a value comes from: read from a public source, calculated from
other rows, or invented. Nothing may stand in a file without a row, no row may
disagree with a file, and each formula and each limit between two values is
worked out again. Layer numbers are names and are not looked at here.
Exits 1 with findings.
"""
import json
import math
import re
import sys
from pathlib import Path

MATHS = {"pi": math.pi, "tan": math.tan, "round": round, "__builtins__": {}}
NAMES = re.compile(r"/(gds_layer|gds_datatype|major|min_minor)$")  # numbers that are names or versions, not values
ADAPTER_VALUE = re.compile(r"^interconnect_rules\['(\w+)'\]\s*=\s*([\d.]+)", re.M)
EXAMPLE = "example"


def _numbers(node, place=""):
    """(place, number) of every number in a JSON document."""
    if isinstance(node, dict):
        for key, value in node.items():
            yield from _numbers(value, f"{place}/{key}")
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from _numbers(value, f"{place}/{index}")
    elif isinstance(node, (int, float)) and not isinstance(node, bool) and not NAMES.search(place):
        yield place, node


def _document(path):
    """A JSON file, or the values that an adapter for the assembly checks assigns."""
    text = path.read_text()
    return json.loads(text) if path.suffix == ".json" else {key: float(value) for key, value in ADAPTER_VALUE.findall(text)}


def _check_row(key, row, rows):
    kind = row["kind"]
    if kind == "read":
        if not (row.get("source", "").startswith("http") and row.get("says")):
            yield f"{key}: read, without a source"
    elif kind == "calculated":
        try:
            value = eval(row["formula"], MATHS, {name: r["value"] for name, r in rows.items()})
        except NameError as error:
            yield f"{key}: {error.name} in its formula has no row"
        else:
            if abs(value - row["value"]) > 2e-6:
                yield f"{key}: {row['formula']} is {value}, the row says {row['value']}"
    elif kind == "invented":
        if not row.get("says"):
            yield f"{key}: invented, without a reason"
    else:
        yield f"{key}: unknown kind {kind}"


def check_numbers(folder):
    """(how many numbers the files hold, the rows, the findings)"""
    folder = Path(folder).resolve()
    document = json.loads((folder / "provenance.json").read_text())
    rows = document["values"]
    findings = [text for key, row in rows.items() for text in _check_row(key, row, rows)]
    for limit in document.get("limits", []):
        value, most = rows[limit["value"]]["value"], rows[limit["at_most"]]["value"]
        if value > most:
            findings.append(f"{limit['value']} is {value}, more than {limit['at_most']} {most}: {limit['says']}")

    row_of = {place: key for key, row in rows.items() for place in row["used_in"]}
    found = set()
    for path in sorted([*folder.rglob("*.json"), *folder.glob("adk/interconnect/*.drc")]):
        relative = path.relative_to(folder)
        if path.name == "provenance.json" or relative.parts[0] == EXAMPLE:
            continue
        for place, number in _numbers(_document(path)):
            place = f"{relative.as_posix()}#{place}"
            found.add(place)
            if place not in row_of:
                findings.append(f"{place} = {number}: no row in provenance.json")
            elif rows[row_of[place]]["value"] != number:
                findings.append(f"{place} = {number}: its row {row_of[place]} says {rows[row_of[place]]['value']}")
    for place, key in row_of.items():
        if place not in found:
            findings.append(f"{place}: row {key} names a place that is not there")
    return len(found), rows, findings


if __name__ == "__main__":
    count, rows, findings = check_numbers(sys.argv[1])
    kinds = ", ".join(f"{sum(r['kind'] == kind for r in rows.values())} {kind}" for kind in ("read", "calculated", "invented"))
    print(f"{count} numbers in the files, {len(rows)} rows ({kinds}), {len(findings)} findings")
    print("\n".join(findings))
    sys.exit(bool(findings))
