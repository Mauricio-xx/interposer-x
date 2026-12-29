# SPDX-License-Identifier: Apache-2.0
"""The two system files against the dies, the kits and the wires that are kept."""
import json
import sys
from pathlib import Path

import pytest
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
KITS = {"interposer_x": (ROOT, ROOT / "manifest"),
        "synthetic_rdl": (ROOT / "kits/synthetic_rdl", ROOT / "kits/synthetic_rdl/interconnect/manifest")}

pytestmark = pytest.mark.parametrize("design", KITS)


def _json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _system(design):
    return yaml.safe_load((HERE / f"{design}.chiplet").read_text(encoding="utf-8"))["system"]


def _frame(die):
    return _json(HERE / "frames" / f"{Path(die['die']).name}.frame.json")


def _nets(system):
    return {**{link["net"]: {link["a"], link["b"]} for link in system["links"]},
            **{rail["name"]: set(rail["ports"]) for rail in system["rails"]}}


def test_every_pad_is_in_one_net(design):
    system = _system(design)
    joined = [pad for net in _nets(system).values() for pad in net]
    assert sorted(joined) == sorted(f"{die['id']}.{pad['name']}" for die in system["dies"] for pad in _frame(die)["pads"])


def test_the_dies_stand_where_the_kit_allows(design):
    """Apart by the kit's own distance or more, and nearer than the ADK allows without the kit's word."""
    system, (kit, _) = _system(design), KITS[design]
    left, right = ((die["at"][0], float(_frame(die)["die_um"][0])) for die in system["dies"])
    distance = right[0] - left[0] - (left[1] + right[1]) / 2
    assert _json(kit / "libs.tech/adk/assembly_rules.json")["rules"]["ASM_b"] <= distance < 200


def test_the_names_are_those_of_the_kit(design):
    system, (kit, manifest) = _system(design), KITS[design]
    package = _json(kit / "libs.tech/adk/technology.json")
    methods = _json(manifest / "interconnect_methods.json")["methods"]
    assert system["carrier"]["technology"] == package["id"]
    assert {die["method"] for die in system["dies"]} <= methods.keys() & set(package["attach"]["methods"])
    assert all("sg13g2" in methods[die["method"]]["die_processes"] for die in system["dies"])


def test_the_wires_join_the_nets_on_metals_of_the_kit(design):
    kit, _ = KITS[design]
    package = _json(kit / "libs.tech/adk/technology.json")["routing"]
    metals = {layer["emitter_name"]: layer["min_width_um"]
              for layer in _json(kit / package["variants"][package["default_variant"]]["path"])["routing_layers"]}
    nets = _json(HERE / "wires" / f"{design}.json")["nets"]
    assert sorted(net["name"] for net in nets) == sorted(_nets(_system(design)))
    assert all(wire["width"] >= metals[wire["layer"]] for net in nets for wire in net["segments"])


def test_a_moved_wire_is_named(design):
    sys.path.insert(0, str(ROOT / "examples/interposer_x_dense"))
    from compare_wires import differences
    kept = _json(HERE / "wires" / f"{design}.json")["nets"]
    moved = json.loads(json.dumps(kept))
    moved[3]["segments"][0]["x1"] += 1
    assert differences(kept, kept) == [] and differences(moved, kept) == [kept[3]["name"]]
