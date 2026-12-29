# SPDX-License-Identifier: Apache-2.0
"""The checks of the dense example: the design, its wires, the rule deck of Interposer X and the assembly checks of IHP-Open-ADK.

They draw the layout from the wires kept here. None of them runs the router.
"""
import copy
import json
import sys
from pathlib import Path

import pytest
import yaml

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "interposer_x_two_dies")]

from checks import NO_ASSEMBLY_CHECKS, assembly_checks, own_deck  # noqa: E402  (found through the line above)
from compare_wires import differences, wires_of  # noqa: E402
from draw import Drawing, Kit  # noqa: E402
from make_design import write  # noqa: E402
from read_nets import read_nets  # noqa: E402

WIRES = json.loads((HERE / "wires.json").read_text())["nets"]


@pytest.fixture(scope="module")
def layout(tmp_path_factory):
    gds = tmp_path_factory.mktemp("dense") / "layout.gds"
    Drawing(Kit(), HERE).write(gds)
    return gds


def test_the_design_kept_here_is_what_the_script_writes(tmp_path):
    write(tmp_path)
    names = sorted(path.name for path in tmp_path.iterdir())
    assert names == ["U1.pins.json", "U2.pins.json", "ix_dense.chiplet", "pads.json"]
    for name in names:
        assert (tmp_path / name).read_bytes() == (HERE / name).read_bytes(), name


def test_the_system_and_the_wires_have_the_same_nets():
    system = yaml.safe_load((HERE / "ix_dense.chiplet").read_text())
    names = [net["name"] for net in system["netlist"]["nets"]]
    assert len(names) == 256 and sorted(names) == sorted(net["name"] for net in WIRES)


def test_the_format_accepts_the_system():
    pytest.importorskip("chiplet_format_io", reason="chiplet_format_io is not installed: see INTERPOSER_X.md").load(HERE / "ix_dense.chiplet")


def test_all_nets_are_joined(layout):
    assert read_nets(layout, folder=HERE) == {"nets": 256, "no_metal": [], "open": [], "shorted": []}


def test_a_net_without_its_wires_is_open(tmp_path):
    drawing = Drawing(Kit(), HERE)
    drawing.wires = [wire for wire in drawing.wires if wire["net"] != "n0708"]
    drawing.vias = [via for via in drawing.vias if via["net"] != "n0708"]
    drawing.write(tmp_path / "layout.gds")
    found = read_nets(tmp_path / "layout.gds", folder=HERE)
    assert (found["open"], found["shorted"]) == (["n0708"], [])


@pytest.mark.parametrize("change, no_metal", [({"open": False}, []), ({"ubm": None}, ["U1 P0000"])], ids=["without its opening", "without the metal of its bump"])
def test_a_pad_that_reaches_no_bump_leaves_its_net_open(change, no_metal, tmp_path):
    drawing = Drawing(Kit(), HERE)
    drawing.pads[0].update(change)
    drawing.write(tmp_path / "layout.gds")
    assert read_nets(tmp_path / "layout.gds", folder=HERE) == {"nets": 256, "no_metal": no_metal, "open": ["n0000"], "shorted": []}


def test_two_bumps_joined_by_their_own_metal_are_shorted(tmp_path):
    drawing = Drawing(Kit(), HERE)
    a, b = drawing.pads[0], min((p for p in drawing.pads if p["net"] != drawing.pads[0]["net"] and p["y"] == drawing.pads[0]["y"]), key=lambda p: abs(p["x"] - drawing.pads[0]["x"]))
    left, right = sorted((a["x"], b["x"]))
    drawing.boxes.append(("UBM", left, a["y"] - 5, right, a["y"] + 5))
    drawing.write(tmp_path / "layout.gds")
    assert read_nets(tmp_path / "layout.gds", folder=HERE)["shorted"] == [sorted((a["net"], b["net"]))]


def test_the_rule_deck_finds_nothing(layout, tmp_path):
    rules, markers = own_deck(layout, tmp_path)
    assert markers == {} and len(rules) == 34


@pytest.mark.adk
@pytest.mark.skipif(NO_ASSEMBLY_CHECKS is not None, reason=str(NO_ASSEMBLY_CHECKS))
def test_the_assembly_checks_find_nothing(layout, tmp_path):
    assert assembly_checks(layout, tmp_path)[1] == {}


def _as_traces():
    """The kept wires in the form in which the router writes them."""
    return {"nets": [{"name": net["name"], "segments": net["segments"],
                      "vias": [{"via": "any", "x": via["x"], "y": via["y"], "bottom_layer": via["between"][0], "top_layer": via["between"][1], "size": None}
                               for via in net["vias"]]} for net in WIRES]}


def test_the_comparison_finds_equal_wires_equal_in_any_order():
    traces = _as_traces()
    traces["nets"].reverse()
    wires = traces["nets"][0]["segments"]
    traces["nets"][0]["segments"] = [dict(wires[-1], x0=wires[-1]["x1"], y0=wires[-1]["y1"], x1=wires[-1]["x0"], y1=wires[-1]["y0"]), *wires[-2::-1]]
    assert differences(wires_of(traces), WIRES) == []


@pytest.mark.parametrize("change", ["a wire moved", "a wire wider", "a wire on another metal", "a wire twice", "a via moved", "a via between other metals",
                                    "a via of another size", "a via gone", "a net gone", "a net twice", "a net twice, once with other wires"])
def test_the_comparison_names_a_net_that_differs(change):
    traces = copy.deepcopy(_as_traces())
    net = traces["nets"][7]
    if change == "a wire moved":
        net["segments"][0]["y0"] += 0.005
    elif change == "a wire wider":
        net["segments"][0]["width"] += 0.01
    elif change == "a wire on another metal":
        net["segments"][0]["layer"] = "M3"
    elif change == "a wire twice":
        net["segments"].append(net["segments"][0])
    elif change == "a via moved":
        net["vias"][0]["x"] += 0.005
    elif change == "a via between other metals":
        net["vias"][0].update(bottom_layer="M1", top_layer="TM")
    elif change == "a via of another size":
        net["vias"][0]["size"] = 9.0
    elif change == "a via gone":
        net["vias"].pop()
    elif change == "a net twice":
        traces["nets"].append(net)
    elif change == "a net twice, once with other wires":
        traces["nets"].insert(0, {**net, "segments": net["segments"][1:]})
    else:
        traces["nets"].remove(net)
    assert differences(wires_of(traces), WIRES) == [net["name"]]
