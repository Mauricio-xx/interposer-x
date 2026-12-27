# SPDX-License-Identifier: Apache-2.0
"""The example of each kit: 64 nets from the bumps of a die to the balls, routed and drawn."""
import klayout.db as db
import layout
from kit_nets import read_nets
from rule_check import rule_check

from planting import Drawing


def test_the_layout_is_what_the_routed_file_and_the_cells_give(case, tmp_path):
    drawn = tmp_path / "drawn.gds"
    layout.draw(case.kit, case.example, case.folder / "example/routed.def", drawn, tmp_path)
    assert layout.differing_layers(drawn, case.gds) == []
    assert drawn.read_bytes() == case.gds.read_bytes()


def test_two_drawings_are_the_same_file(case, tmp_path):
    files = [tmp_path / name / "drawn.gds" for name in ("one", "other")]
    for file in files:
        file.parent.mkdir()
        layout.draw(case.kit, case.example, case.folder / "example/routed.def", file, file.parent)
    assert files[0].read_bytes() == files[1].read_bytes()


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


def test_pads_without_wires_are_open_and_not_shorted(case, tmp_path):
    """The pads are cells here: a net inside a cell must not count as one for all its places."""
    drawn = db.Layout()
    top = drawn.create_cell("TOP")
    for name, end in (("front_pad", "die"), ("back_pad", "ball")):
        cell = drawn.create_cell(name)
        case.kit.fill(drawn, cell, name)
        for place in case.example["nets"].values():
            top.insert(db.DCellInstArray(cell.cell_index(), db.DTrans(*place[end])))
    drawn.write(str(tmp_path / "pads.gds"))
    nets = case.example["nets"]
    assert read_nets(case.kit, tmp_path / "pads.gds", nets) == {"joined": 0, "open": sorted(nets), "shorted": [], "no_metal": []}


def test_the_pad_cells_have_their_size_in_any_database_unit(case):
    coarse = db.Layout()
    coarse.dbu = 0.005
    cell = coarse.create_cell("front_pad")
    case.kit.fill(coarse, cell, "front_pad")
    assert cell.dbbox().width() == case.kit.die_pad
