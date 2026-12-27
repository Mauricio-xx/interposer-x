# SPDX-License-Identifier: Apache-2.0
"""The checks of the routed two-die example: its nets, the rule deck of Interposer X and the assembly checks of IHP-Open-ADK.

The good layout passes all of them, and each planted fault is named by its own
rule. The assembly checks need a checkout of the ADK, named by ADK_ROOT.
"""
import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import klayout.db as db
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from draw import HERE, INTERPOSER_X, Drawing, Kit  # noqa: E402  (found through the line above)
from faults import FAULTS  # noqa: E402
from read_nets import read_nets  # noqa: E402

# What is found for a fault in a net: how many pads without metal, nets not joined and pairs of shorted nets.
NET_FAULTS = {"open": {"no_metal": 0, "open": 1, "shorted": 0}, "short": {"no_metal": 0, "open": 0, "shorted": 1},
              "no_metal": {"no_metal": 1, "open": 1, "shorted": 0}, "no_metal, via": {"no_metal": 1, "open": 1, "shorted": 0}}
# What the assembly checks count. A bump too near its neighbour also breaks PAD.d of the interposer's own deck.
ASSEMBLY = {None: {}, "ASM.a": {"ASM.a": 1}, "ASM.b": {"ASM.b": 1}, "ASM.e": {"ASM.e": 1}, "ASM.f": {"ASM.f": 5}, "ASM.g": {"ASM.g": 1},
            "PAD.d": {"IXN.b": 1, "IXN.e": 1}}
OWN = [name for name in FAULTS if name not in NET_FAULTS and not name.startswith("ASM")]
ALSO = {"PAD.f": {"PAD.e"}}  # an opening that is not square has the wrong size too


def _draw(folder, fault=None):
    drawing = Drawing(Kit())
    if fault:
        FAULTS[fault](drawing)
    drawing.write(folder / "layout.gds")
    return folder / "layout.gds"


def _check(runner, gds, folder, *options, **environment):
    """The rules a runner reports, and the markers of each. Its exit status must agree with them."""
    kept = {name: value for name, value in os.environ.items() if name not in ("KLAYOUT_PATH", "ADK_REGISTRY_DIR")}
    (folder / "klayout_home").mkdir()
    env = {**kept, "KLAYOUT_HOME": str(folder / "klayout_home"), "XDG_CONFIG_HOME": str(folder / "xdg"), **environment}
    report = folder / "report.lyrdb"
    run = subprocess.run([sys.executable, str(runner), "--path", str(gds), "--report", str(report), *options],
                         env=env, cwd=folder, capture_output=True, text=True, timeout=300)
    assert report.exists(), run.stdout + run.stderr
    root = ET.parse(report).getroot()
    rules = {c.findtext("name").strip("'"): c.findtext("description") for c in root.findall("categories/category")}
    markers = dict(Counter(item.findtext("category").strip("'") for item in root.iter("item")))
    assert run.returncode == (1 if markers else 0), run.stdout + run.stderr
    return rules, markers


def _own_deck(gds, folder):
    return _check(INTERPOSER_X / "libs.tech/klayout/tech/drc/run_drc.py", gds, folder)


def test_the_layout_kept_here_is_what_draw_writes(tmp_path):
    drawn, kept = db.Layout(), db.Layout()
    drawn.read(str(_draw(tmp_path)))
    kept.read(str(HERE / "layout.gds"))
    layers = {(info.layer, info.datatype) for layout in (drawn, kept) for info in layout.layer_infos()}
    assert len(layers) == 8
    for layer in layers:
        areas = [db.Region(layout.top_cell().begin_shapes_rec(layout.layer(*layer))) for layout in (drawn, kept)]
        assert (areas[0] ^ areas[1]).is_empty(), layer
    for name in ("layout.gds", "layout.boundaries.json"):
        assert (tmp_path / name).read_bytes() == (HERE / name).read_bytes(), name


def test_all_nets_are_joined():
    assert read_nets(HERE / "layout.gds") == {"nets": 25, "no_metal": [], "open": [], "shorted": []}


@pytest.mark.parametrize("fault", NET_FAULTS)
def test_a_fault_in_a_net(fault, tmp_path):
    found = read_nets(_draw(tmp_path, fault))
    assert found.pop("nets") == 25
    assert {name: len(entries) for name, entries in found.items()} == NET_FAULTS[fault]


def test_a_net_with_one_pad_is_not_joined():
    pads = json.loads((HERE / "pads.json").read_text())["pads"]
    assert read_nets(HERE / "layout.gds", pads[1:]) == {"nets": 25, "no_metal": [], "open": [pads[0]["net"]], "shorted": []}


def test_the_rule_deck_finds_nothing(tmp_path):
    rules, markers = _own_deck(HERE / "layout.gds", tmp_path)
    assert markers == {} and set(OWN) <= set(rules)


@pytest.mark.parametrize("fault", OWN)
def test_the_rule_deck_names_a_planted_fault(fault, tmp_path):
    _, markers = _own_deck(_draw(tmp_path, fault), tmp_path)
    assert set(markers) == {fault} | ALSO.get(fault, set())


def test_the_rule_deck_does_not_see_an_open_net(tmp_path):
    """Which is why the nets are followed by a check of their own."""
    assert _own_deck(_draw(tmp_path, "open"), tmp_path)[1] == {}


@pytest.mark.adk
@pytest.mark.skipif(not os.environ.get("ADK_ROOT"), reason="ADK_ROOT names no ADK checkout")
@pytest.mark.parametrize("fault", ASSEMBLY)
def test_the_assembly_checks(fault, tmp_path):
    gds = _draw(tmp_path, fault)
    rules, markers = _check(Path(os.environ["ADK_ROOT"]).resolve() / "klayout/drc/run_drc.py", gds, tmp_path,
                        "--interposer-adapter", "interposer_x", "--interconnect-adapter", "x_sbump",
                        "--run_dir", str(tmp_path / "run"), "--threads", "1", ADK_REGISTRY_DIR=str(INTERPOSER_X / "adk"))
    assert markers == ASSEMBLY[fault]
    assert not [rule for rule, text in rules.items() if "not applicable" in text]
