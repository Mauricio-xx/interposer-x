# SPDX-License-Identifier: Apache-2.0
"""The rule deck of each kit: every rule finds the fault planted for it, and every rule value is read from the kit's files."""
import json
import shutil
import subprocess
import sys

import klayout.db as db
import pytest

from changed_values import changed_values
from kit_faults import FAULTS
from kit_cases import CASES
from rule_check import clean_environment, read_report, rule_check

from planting import Drawing


def test_a_planted_fault(one_kit, fault, tmp_path):
    rules, plant = fault
    drawing = Drawing(one_kit.kit, one_kit.gds)
    plant(drawing)
    _, markers = rule_check(one_kit.folder, drawing.write(tmp_path / "planted.gds"), tmp_path)
    assert set(markers) == set(rules.split())


@pytest.mark.parametrize("case", [case for case in CASES.values() if case.for_a_flow], ids=lambda case: case.name)
@pytest.mark.parametrize("planted", [None, "metal under its least width"], ids=["clean", "a fault"])
def test_the_runner_of_a_flow(case, planted, tmp_path):
    """Called as a design flow calls it: folder and top cell given, pins drawn on the pin layer of a metal."""
    drawing = Drawing(case.kit, case.gds)
    metal = case.kit.tech["routing_layers"][0]
    x, y = 60, 60
    width = metal["min_width_um"] / 2 if planted else metal["min_width_um"]
    drawing.box((metal["gds_layer"], 2), x, y, x + 20, y + width)
    drawing.box(metal["emitter_name"], x, y, x + 20, y + width)
    gds = drawing.write(tmp_path / "carrier.gds")
    layout = db.Layout()
    layout.read(str(gds))
    top = layout.top_cell().name
    run = subprocess.run([sys.executable, str(case.folder / case.manifest["drc"]["runner"]), "--path", str(gds), "--topcell", top,
                          "--run_dir", str(tmp_path), "--threads", "2", "--mp", "1"],
                         env=clean_environment(tmp_path), capture_output=True, text=True, timeout=300)
    assert run.returncode == (1 if planted else 0), run.stdout + run.stderr
    _, markers = read_report(tmp_path / f"carrier_{top}_all.lyrdb")
    assert set(markers) == ({f"{metal['emitter_name']}.a"} if planted else set())


def test_a_changed_value(one_kit, change, tmp_path):
    rule, file, place, value = change
    copy = tmp_path / "kit"
    shutil.copytree(one_kit.folder, copy)
    document = json.loads((copy / file).read_text())
    node = document
    for key in place[:-1]:
        node = node[key]
    assert node[place[-1]] != value
    node[place[-1]] = value
    (copy / file).write_text(json.dumps(document))
    _, markers = rule_check(one_kit.folder, one_kit.gds, tmp_path, values_from=copy)
    assert rule in markers


def test_the_rules_over_everything_see_every_layer(case, tmp_path):
    """One box on each layer, over the edge and with one side off the grid: a marker for each box and for each of its two corners."""
    drawing = Drawing(case.kit, case.gds)
    layers = [name for name in case.kit.layers if name not in ("Outline", "Text")]
    for i, name in enumerate(layers):
        drawing.box(name, -100.002, 100 + 50 * i, -50, 120 + 50 * i)
    _, markers = rule_check(case.folder, drawing.write(tmp_path / "planted.gds"), tmp_path)
    assert (markers["OUT.a"], markers["GRID.a"]) == (len(layers), 2 * len(layers))


@pytest.mark.parametrize("layer, shape", [(None, None), ((999, 0), db.Box(0, 0, 10000, 10000)), ("Text", db.Text("U1", 0, 0)), ("M1", db.Text("U1", 0, 0))],
                         ids=["no shape", "a foreign layer", "a label", "a label on a metal"])
def test_a_layout_with_nothing_to_check_gets_no_verdict(case, tmp_path, layer, shape):
    layout = db.Layout()
    top = layout.create_cell("TOP")
    if layer:
        top.shapes(layout.layer(*case.kit.layers.get(layer, layer))).insert(shape)
    layout.write(str(tmp_path / "nothing.gds"))
    with pytest.raises(RuntimeError, match="nothing to check"):
        rule_check(case.folder, tmp_path / "nothing.gds", tmp_path)


def test_no_rule_is_left_out(case, tmp_path):
    """Every rule of the deck has a planted fault. Rules without a number are the only ones without a changed value."""
    rules, _ = rule_check(case.folder, case.gds, tmp_path)
    planted = {rule for named, _ in FAULTS[case.name](case.kit, case.example).values() for rule in named.split()}
    changed = {rule for rule, *_ in changed_values(case.kit, Drawing(case.kit, case.gds), case.example).values()}
    assert set(rules) == planted
    assert set(rules) - changed <= {"BP.d", "BP.e", "LAY.a", "OUT.a", "OUT.b"}
