# SPDX-License-Identifier: Apache-2.0
"""The system files against the dies, the kits, the wires that are kept and the README."""
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from check_run import EXPECTED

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


def _run(folder, status=(), finding=None, moved=False, wires=True):
    """A run folder as run.sh leaves it, good but for: the results (row, new result or None for no such row), a problem
    that a step found, a wire that was moved."""
    checks = [{"kind": kind, "origin": origin, "word": word, "decides": True} for kind, origin, word in EXPECTED.elements()]
    checks.append({"kind": "chiplet.drc", "origin": "declared", "word": "NOT_DECLARED", "decides": False})
    for kind, word in status:
        next(check for check in checks if check["kind"] == kind)["word"] = word
    nets = _json(HERE / "wires" / f"{DESIGNS[0]}.json")["nets"]
    nets[3]["segments"][0]["x1"] += moved
    for net in nets:
        net["vias"] = [{**via, "bottom_layer": via["between"][0], "top_layer": via["between"][1]} for via in net["vias"]]
    files = {"status.json": {"signed": {"checks": [check for check in checks if check["word"]]}},
             "design/runs/one/run/manifest.json": {"stages": [{"id": "spec"}, {"id": "gds", "design_finding": finding}]},
             "design/runs/one/run/pnr/traces.json": {"nets": nets}}
    for name, content in files.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(json.dumps(content), encoding="utf-8")
    return subprocess.run([sys.executable, "-B", HERE / "check_run.py", folder, DESIGNS[0] if wires else "new"],
                          capture_output=True, text=True, check=False)


def test_a_good_run_is_accepted(tmp_path):
    result = _run(tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    assert _json(tmp_path / "wires.json")["nets"] == _json(HERE / "wires" / f"{DESIGNS[0]}.json")["nets"]


@pytest.mark.parametrize("change, told", [
    ({"status": [("chiplet.drc", "FAIL")]}, "chiplet.drc run_here FAIL"),
    ({"status": [("chiplet.lvs", "FAIL")]}, "chiplet.lvs declared FAIL"),
    ({"status": [("interposer.drc", "FAIL")]}, "interposer.drc run_here FAIL"),
    ({"status": [("assembly.drc", None)]}, "expected and not there: assembly.drc run_here PASS"),
    ({"status": [("assembly.lvs", "NOT_DECLARED")]}, "assembly.lvs run_here NOT_DECLARED"),
    ({"finding": "gds: a bump was moved"}, "a step found a problem: gds: a bump was moved"),
    ({"moved": True}, "other wires than those kept"),
    ({"wires": False}, "other wires than those kept")])
def test_a_bad_run_is_refused(tmp_path, change, told):
    result = _run(tmp_path, **change)
    assert result.returncode == 1 and told in result.stdout


def test_run_sh_ends_as_the_judge_does():
    """`set -e` and the judge as the last command: the exit code of run.sh is the judge's."""
    lines = (HERE / "run.sh").read_text(encoding="utf-8").splitlines()
    assert "set -eu" in lines and lines[-1] == 'python3 -B "$HERE/check_run.py" "$OUT" "$DESIGN"'
