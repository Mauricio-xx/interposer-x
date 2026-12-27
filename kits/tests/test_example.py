# SPDX-License-Identifier: Apache-2.0
"""The example of each kit: 64 nets from the bumps of a die to the balls, routed and drawn."""
import layout
from read_nets import read_nets
from rule_check import rule_check

from planting import Drawing


def test_the_layout_is_what_the_routed_file_and_the_cells_give(case, tmp_path):
    drawn = tmp_path / "drawn.gds"
    layout.draw(case.kit, case.example, case.folder / "example/routed.def", drawn, tmp_path)
    assert layout.differing_layers(drawn, case.gds) == []


def test_the_comparison_can_tell_two_layouts_apart(case, tmp_path):
    drawing = Drawing(case.kit, case.gds)
    drawing.box("M1", 100, 1000, 120, 1010)  # a free place in all three
    assert layout.differing_layers(drawing.write(tmp_path / "other.gds"), case.gds) == [case.kit.layers["M1"]]


def test_the_layout_breaks_no_rule(case, tmp_path):
    rules, markers = rule_check(case.folder, case.gds, tmp_path)
    assert rules and markers == {}


def test_the_nets(one_kit, net_case, tmp_path):
    plant, nets, found = net_case
    drawing = Drawing(one_kit.kit, one_kit.gds)
    plant(drawing)
    wanted = {"open": [], "shorted": [], "no_metal": [], **found}
    assert read_nets(one_kit.kit, drawing.write(tmp_path / "planted.gds"), nets) == wanted
