# SPDX-License-Identifier: Apache-2.0
"""Hold every number of a kit to its row in provenance.json.

    python check_numbers.py <kit folder>

A row says where a value comes from: read from a public source, calculated from
other rows, or invented. The files are the kit's JSON files, the adapter of its
bump or pillar and the 3D fragment. Nothing may stand in a file without a row, no row may
disagree with a file, and each formula and each limit between two values is
worked out again. Layer numbers are names and are not looked at here.
Exits 1 with findings.
"""
import json
import math
import re
import sys
from pathlib import Path

import yaml

MATHS = {"pi": math.pi, "tan": math.tan, "round": round, "__builtins__": {}}
NAMES = re.compile(r"/(gds_layer|gds_datatype|index|type|major|min_minor|occupied_pairs/pairs/\d+/\d)$")  # numbers that are names or versions, not values
ADAPTER_VALUE = re.compile(r"interconnect_rules\['(\w+)'\]\s*=\s*([\d.]+)\s*(#.*)?")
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


def _adapter(text):
    """The values that an adapter for the assembly checks assigns, and what is wrong with its lines."""
    values, wrong = {}, []
    for line in text.splitlines():
        if "interconnect_rules" in line.split("#")[0]:
            match = ADAPTER_VALUE.fullmatch(line)
            if not match:
                wrong.append(f"cannot read one number from the line '{line.strip()}'; write the value as a plain number, such as 75.0")
            elif match[1] in values:
                wrong.append(f"the line '{line.strip()}' sets {match[1]} a second time; keep one of the two lines")
            else:
                values[match[1]] = float(match[2])
    return values, wrong


def _document(path):
    """What a data file says, and what is wrong with its lines."""
    text = path.read_text()
    if path.suffix == ".json":
        return json.loads(text), []
    return _adapter(text) if path.suffix == ".drc" else (yaml.safe_load(text), [])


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
    for path in sorted([*folder.rglob("*.json"), *folder.glob("adk/interconnect/*.drc"), *folder.glob("libs.tech/chiplet_studio/stackup_fragments/*.yaml")]):
        relative = path.relative_to(folder)
        if path.name == "provenance.json" or relative.parts[0] == EXAMPLE:
            continue
        said, wrong = _document(path)
        findings += [f"{relative.as_posix()}: {text}" for text in wrong]
        for place, number in _numbers(said):
            if path.suffix == ".yaml" and place.endswith("/z") and number == 0:
                continue  # the reference plane of a 3D fragment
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
