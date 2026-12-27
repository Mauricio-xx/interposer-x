# SPDX-License-Identifier: Apache-2.0
"""two_dies.chiplet against what else is known of the example: the pads, the drawing and the files of Interposer X."""
import json
import sys
from pathlib import Path

import klayout.db as db
import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))

from draw import HERE, INTERPOSER_X  # noqa: E402  (found through the line above)

SYSTEM = HERE / "two_dies.chiplet"


def _json(path):
    return json.loads(path.read_text())


def _disagreements(system):
    """What in the system is not as the other files have it."""
    interposer, *dies = system["components"]
    nets = {net["name"]: {(c["component"], c["pin"]) for c in net["connections"]} for net in system["netlist"]["nets"]}
    pads = {}
    for pad in _json(HERE / "pads.json")["pads"]:
        pads.setdefault(pad["net"], set()).add((pad["component"], pad["pad"]))
    stack = _json(INTERPOSER_X / "libs.tech/interposer_x_stack.json")
    methods = _json(INTERPOSER_X / "manifest/interconnect_methods.json")["methods"]
    surface = stack["beol"]["attachment_surface_z_um"]
    stands_at = {name: round(surface + sum(layer["height"] for layer in method["connection_stack"]["layers"]), 6)
                 for name, method in methods.items()}
    layout = db.Layout()
    layout.read(str(HERE / "layout.gds"))
    agrees = {
        "nets": nets == pads,
        "pads": sum(map(len, nets.values())) == 50
        and all(sorted(component for component, _ in net) == ["U1", "U2"] for net in nets.values()),
        "thickness": interposer["dimensions"]["thickness"] == stack["substrate"]["thickness_um"],
        "surface": interposer["attachment_surface_z"] == surface,
        "method": all(die["connection"] in methods for die in dies),
        "z": all(die["position"]["z"] == stands_at.get(die["connection"]) for die in dies),
        "cells": all(layout.cell(component["top_cell"]) for component in system["components"]),
    }
    return {name for name, good in agrees.items() if not good}


def _swap_two_pins(system):
    a, b = (net["connections"][0] for net in system["netlist"]["nets"][:2])
    a["pin"], b["pin"] = b["pin"], a["pin"]


def _raise_a_die(system):
    system["components"][1]["position"]["z"] += 1


def test_the_system_is_as_the_other_files_have_it():
    assert _disagreements(yaml.safe_load(SYSTEM.read_text())) == set()


@pytest.mark.parametrize("fault, named", [(_swap_two_pins, "nets"), (_raise_a_die, "z")])
def test_a_fault_in_the_system_is_named(fault, named):
    system = yaml.safe_load(SYSTEM.read_text())
    fault(system)
    assert _disagreements(system) == {named}


def test_the_format_accepts_the_system():
    """Its schema holds the structure of the file, its reader the rest."""
    chiplet_format_io = pytest.importorskip("chiplet_format_io", reason="chiplet_format_io is not installed: see INTERPOSER_X.md")
    schema = _json(Path(chiplet_format_io.__file__).parent / "schemas/chiplet.schema.json")
    pytest.importorskip("jsonschema").validate(yaml.safe_load(SYSTEM.read_text()), schema)
    chiplet_format_io.load(SYSTEM)
