# SPDX-License-Identifier: Apache-2.0
"""The system files against the dies, the kits, the wires that are kept and the README."""
import json
import re
from pathlib import Path

import pytest
import yaml
from check_status import EXPECTED, differences

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
README = (HERE / "README.md").read_text(encoding="utf-8")
DESIGNS = sorted(path.stem for path in HERE.glob("*.chiplet"))
ADK_DISTANCE_UM = 200  # what IHP-Open-ADK asks for between two dies when the kit states no distance


@pytest.fixture(params=DESIGNS)
def design(request):
    return request.param


@pytest.fixture
def kit(design):
    """The folder of the design's kit, found as run.sh finds it."""
    folder = ROOT / "kits" / design
    return folder if folder.is_dir() else ROOT


def _json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _system(design):
    return yaml.safe_load((HERE / f"{design}.chiplet").read_text(encoding="utf-8"))["system"]


def _frame(die):
    return _json(HERE / "frames" / f"{Path(die['die']).name}.frame.json")


def _nets(system):
    return {**{link["net"]: {link["a"], link["b"]} for link in system["links"]},
            **{rail["name"]: set(rail["ports"]) for rail in system["rails"]}}


def _distance(system):
    left, right = ((die["at"][0], float(_frame(die)["die_um"][0])) for die in system["dies"])
    return right[0] - left[0] - (left[1] + right[1]) / 2


def _least_distance(kit):
    return _json(kit / _json(kit / "libs.tech/adk/technology.json")["assembly_rules"]["path"])["rules"]["ASM_b"]


def test_every_pad_is_in_one_net(design):
    system = _system(design)
    joined = [pad for net in _nets(system).values() for pad in net]
    assert sorted(joined) == sorted(f"{die['id']}.{pad['name']}" for die in system["dies"] for pad in _frame(die)["pads"])


def test_all_designs_join_the_same_pads(design):
    assert _nets(_system(design)) == _nets(_system(DESIGNS[0]))


def test_the_dies_stand_where_only_the_kit_allows(design, kit):
    assert _least_distance(kit) <= _distance(_system(design)) < ADK_DISTANCE_UM


def test_the_names_are_those_of_the_kit(design, kit):
    system = _system(design)
    package = _json(kit / "libs.tech/adk/technology.json")
    interconnect = kit / "interconnect" if (kit / "interconnect").is_dir() else kit
    methods = _json(interconnect / "manifest/interconnect_methods.json")["methods"]
    assert system["carrier"]["technology"] == package["id"] == design
    assert {die["method"] for die in system["dies"]} <= methods.keys() & set(package["attach"]["methods"])
    assert all("sg13g2" in methods[die["method"]]["die_processes"] for die in system["dies"])


def test_every_net_has_wires_on_metals_of_the_kit(design, kit):
    package = _json(kit / "libs.tech/adk/technology.json")["routing"]
    metals = {layer["emitter_name"]: layer["min_width_um"]
              for layer in _json(kit / package["variants"][package["default_variant"]]["path"])["routing_layers"]}
    nets = _json(HERE / "wires" / f"{design}.json")["nets"]
    assert sorted(net["name"] for net in nets) == sorted(_nets(_system(design)))
    assert all(net["segments"] for net in nets)
    assert all(wire["width"] >= metals[wire["layer"]] for net in nets for wire in net["segments"])


def test_the_readme_gives_the_numbers_of_the_design(design, kit):
    system = _system(design)
    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in README.splitlines() if line.startswith("|")]
    column = next(row for row in rows if row[0] == "")[1:].index(f"`{design}`") + 1
    told = {row[0]: row[column] for row in rows if len(row) > column}
    assert told["Nets, two of them supplies"] == str(len(_nets(system)))
    assert told["Distance between the dies"] == f"{_distance(system):g} um"
    assert told["The least the kit allows"] == f"{_least_distance(kit):g} um"


def test_the_readme_names_the_tools_that_are_fetched():
    """When a repository gives the same files under another commit, get_tools.sh takes that one and the README keeps the
    commit of the runs. Then name that repository here."""
    fetched = re.findall(r"^\S+ (\S+) ([0-9a-f]{40}) [0-9a-f]{40}$", (HERE / "get_tools.sh").read_text(encoding="utf-8"), re.M)
    assert len(fetched) == 9
    assert sorted(re.findall(r"^\| (\S+) \| `([0-9a-f]{40})` \|", README, re.M)) == sorted(fetched)


def _status(*changes):
    """A status with the expected results, but for (check, old result, new result or None for no such row)."""
    checks = [{"kind": kind, "word": word, "decides": True} for kind, word in EXPECTED.elements()]
    for kind, old, new in changes:
        row = next(check for check in checks if (check["kind"], check["word"]) == (kind, old))
        row["word"] = new
    return {"signed": {"checks": [check for check in checks if check["word"]]}}


def test_the_expected_results_are_accepted():
    assert differences(_status()) == []


@pytest.mark.parametrize("change", [("chiplet.drc", "PASS", "FAIL"), ("interposer.drc", "PASS", "FAIL"),
                                    ("assembly.drc", "PASS", None), ("assembly.lvs", "PASS", "FAIL"),
                                    ("assembly.lvs", "PASS", "NOT_DECLARED"), ("chiplet.lvs", "NOT_DECLARED", "FAIL")])
def test_another_result_is_named(change):
    kind, _, _ = change
    lines = differences(_status(change))
    assert lines and all(kind in line for line in lines)


def test_a_row_that_does_not_decide_is_not_judged():
    status = _status()
    status["signed"]["checks"].append({"kind": "chiplet.drc", "word": "NOT_DECLARED", "decides": False})
    assert differences(status) == []
