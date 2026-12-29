# SPDX-License-Identifier: Apache-2.0
"""The InterposerX cells: each is DRC clean in a layout of its own, and draws
the sizes docs/technology.md gives."""

import json
import sys

import klayout.db as db
import pytest

import layouts
import run_drc
from repository import ROOT

sys.path.insert(0, str(ROOT / "libs.tech/klayout/python"))
import interposer_x_pycells as cells  # noqa: E402


def _place(name, params, at=(0.0, 0.0)):
    drawing = layouts.Drawing()
    cell = drawing.layout.create_cell(name, cells.LIBRARY, params)
    assert cell is not None, f"{cells.LIBRARY} has no cell {name}"
    drawing.top.insert(db.DCellInstArray(cell.cell_index(), db.DTrans(*at)))
    return drawing, cell


def _bbox(drawing, cell, layer):
    return cell.dbbox_per_layer(drawing.layout.layer(*layouts.LAYERS[layer]))


@pytest.mark.parametrize("name, params, at, outline", [
    ("bondpad", {}, (500.0, 500.0), (0, 0, 1000, 1000)),
    ("bondpad", {"size": 100.0}, (500.0, 500.0), (0, 0, 1000, 1000)),
    ("bondpad", {"size": 200.0}, (500.0, 500.0), (0, 0, 1000, 1000)),
    ("bondpad", {"size": 53.333}, (500.0, 500.0), (0, 0, 1000, 1000)),
    ("bumppad", {}, (500.0, 500.0), (0, 0, 1000, 1000)),
    ("sealring", {}, (0.0, 0.0), (0, 0, 1000, 1000)),
    ("sealring", {"width": 2500.0, "height": 1200.0, "ring": 12.0}, (0.0, 0.0), (0, 0, 2500, 1200)),
    ("sealring", {"width": 1234.567, "height": 987.653, "ring": 40.0}, (0.0, 0.0), (0, 0, 1300, 1000)),
], ids=["bondpad", "bondpad-100", "bondpad-too-wide", "bondpad-off-grid", "bumppad", "sealring",
        "sealring-2500x1200", "sealring-off-grid-wide-ring"])
def test_cell_is_drc_clean(clean_klayout, tmp_path, name, params, at, outline):
    drawing, _ = _place(name, params, at)
    drawing.box("Outline", *outline)
    gds = drawing.write(tmp_path / f"{name}.gds")
    assert run_drc.run(gds, tmp_path / f"{name}.lyrdb") == {}


def test_the_pad_cell_of_the_manifest_is_the_wire_bond_pad():
    assert cells.BOND_PAD_SIZE == layouts.BOND_OPENING + 2 * layouts.TM_ENCLOSURE
    manifest = json.loads((ROOT / "libs.tech/adk/technology.json").read_text(encoding="utf-8"))
    drawing, cell = _place(manifest["pcells"]["bondpad"], {})
    assert _bbox(drawing, cell, "UBM").empty()
    assert _bbox(drawing, cell, "PadOpen").width() == layouts.BOND_OPENING
    assert _bbox(drawing, cell, "TM").width() == layouts.BOND_OPENING + 2 * layouts.TM_ENCLOSURE


@pytest.mark.parametrize("size, drawn", [(100.0, 100.0), (200.0, 100.0), (5.0, 30.0), (53.333, 53.33)],
                         ids=["largest", "too-wide", "too-small", "off-grid"])
def test_bondpad_size_is_the_tm_pad(size, drawn):
    drawing, cell = _place("bondpad", {"size": size})
    assert _bbox(drawing, cell, "TM").width() == pytest.approx(drawn)
    assert _bbox(drawing, cell, "PadOpen").width() == pytest.approx(drawn - 2 * layouts.TM_ENCLOSURE)


def test_the_seal_ring_cuts_are_the_via_rules():
    assert {name: (size, space) for name, size, space in cells.RING_CUTS} == {
        name: (via.size, via.space) for name, via in layouts.VIAS.items()}


@pytest.mark.parametrize("key, layer", [("pad_metal_shape", "TM"), ("passivation_opening_shape", "PadOpen")])
def test_bumppad_draws_the_shapes_the_package_states(key, layer):
    manifest = json.loads((ROOT / "libs.tech/adk/technology.json").read_text(encoding="utf-8"))
    drawing, cell = _place("bumppad", {})
    drawn = db.Region(cell.begin_shapes_rec(drawing.layout.layer(*layouts.LAYERS[layer]))).merged()
    box = drawn.bbox()
    assert drawn.count() == 1 and drawn.is_box() and box.width() == box.height()
    assert manifest["attach"]["landings"]["x_sbump"][key] == "square"


def test_bumppad_is_one_bump_site():
    drawing, cell = _place("bumppad", {})
    assert _bbox(drawing, cell, "PadOpen").width() == layouts.BUMP_OPENING
    assert _bbox(drawing, cell, "TM").width() == layouts.BUMP_OPENING + 2 * layouts.TM_ENCLOSURE
    assert _bbox(drawing, cell, "UBM").width() == layouts.BUMP_OPENING + 2 * layouts.BUMP_UBM


@pytest.mark.parametrize("params, opening, tm, ubm", [
    ({"opening": 60.0, "tm_enclosure": 12.0, "ubm_enclosure": 4.0}, 60.0, 12.0, 4.0),
    ({"opening": 60.003, "tm_enclosure": 12.002, "ubm_enclosure": 4.004}, 60.0, 12.0, 4.005),
], ids=["given", "snapped"])
def test_bumppad_draws_the_site_it_is_given(params, opening, tm, ubm):
    drawing, cell = _place("bumppad", params)
    assert _bbox(drawing, cell, "PadOpen").width() == pytest.approx(opening)
    assert _bbox(drawing, cell, "TM").width() == pytest.approx(opening + 2 * tm)
    assert _bbox(drawing, cell, "UBM").width() == pytest.approx(opening + 2 * ubm)


def test_sealring_fills_its_outer_size():
    drawing, cell = _place("sealring", {"width": 2500.0, "height": 1200.0})
    for layer in ("M1", "M2", "M3", "TM", "SealRing"):
        box = _bbox(drawing, cell, layer)
        assert (box.left, box.bottom, box.right, box.top) == (0, 0, 2500, 1200), layer
