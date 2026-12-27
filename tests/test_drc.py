# SPDX-License-Identifier: Apache-2.0
"""The Interposer X DRC deck: silent on a clean layout, and each rule fires,
alone, on the layout that breaks it."""

import re
import xml.etree.ElementTree as ET

import klayout.db as db
import pytest

import layouts
import run_drc
import sources

BAD_CASES = layouts.bad_cases()


def _check(drawing, tmp_path):
    gds = drawing.write(tmp_path / "case.gds")
    return set(run_drc.run(gds, tmp_path / "case.lyrdb"))


def test_clean_layout_is_clean(clean_klayout, tmp_path):
    assert _check(layouts.clean(), tmp_path) == set()


@pytest.mark.parametrize("rule, add", BAD_CASES, ids=[rule for rule, _ in BAD_CASES])
def test_rule_fires_alone(clean_klayout, tmp_path, rule, add):
    drawing = layouts.clean()
    add(drawing)
    assert _check(drawing, tmp_path) == {rule}


def test_the_outline_and_grid_rules_read_every_layer(clean_klayout, tmp_path):
    """One box on each layer of the layer sheet, outside the Outline and with a side off the grid.
    Text holds labels only. A marker names its layer by its place."""
    names = [name for name in layouts.LAYERS if name != "Text"]
    drawing = layouts.clean()
    for row, name in enumerate(names):
        drawing.box(name, 2100.002, 10 * row, 2104, 10 * row + 4)
    run_drc.run(drawing.write(tmp_path / "layers.gds"), tmp_path / "layers.lyrdb")
    found = {"OUT.a": set(), "GRID.a": set()}
    for item in ET.parse(tmp_path / "layers.lyrdb").getroot().iter("item"):
        rule = item.findtext("category").strip("'")
        if rule in found:
            y = re.search(r",([0-9.]+)", item.findtext("values/value")).group(1)
            found[rule].add(names[int(float(y)) // 10])
    assert found == {"OUT.a": set(names) - {"Outline"}, "GRID.a": set(names)}


def test_a_layout_without_outline_breaks_both_outline_rules(clean_klayout, tmp_path):
    drawing = layouts.Drawing()
    drawing.box("M1", 0, 0, 10, 10)
    assert _check(drawing, tmp_path) == {"OUT.a", "OUT.b"}


@pytest.mark.parametrize("layer", [None, (999, 0), (125, 0)], ids=["no shape", "a foreign layer", "the label layer"])
def test_a_layout_with_nothing_to_check_gets_no_verdict(clean_klayout, tmp_path, capfd, layer):
    layout = db.Layout()
    top = layout.create_cell("TOP")
    if layer:
        top.shapes(layout.layer(*layer)).insert(db.Box(0, 0, 10000, 10000))
    layout.write(str(tmp_path / "nothing.gds"))
    assert run_drc.main(["--path", str(tmp_path / "nothing.gds")]) == 2
    assert "no shape on any layer of Interposer X" in capfd.readouterr().out


def test_a_top_cell_that_is_not_there_gets_no_verdict(clean_klayout, tmp_path):
    clean = layouts.clean().write(tmp_path / "clean.gds")
    assert run_drc.main(["--path", str(clean), "--topcell", "MISSING"]) == 2


def test_overlapping_bump_sites_are_not_one_site(clean_klayout, tmp_path):
    drawing = layouts.clean()
    layouts.bump_site(drawing, 1000, 1500)
    layouts.bump_site(drawing, 1010, 1500)
    assert _check(drawing, tmp_path) == {"PAD.e", "PAD.f"}


def test_every_rule_has_a_bad_case():
    assert {rule for rule, _ in BAD_CASES} == sources.deck_rule_ids()


def test_runner_exit_status(clean_klayout, tmp_path):
    clean = layouts.clean().write(tmp_path / "clean.gds")
    assert run_drc.main(["--path", str(clean)]) == 0
    drawing = layouts.clean()
    drawing.box("M1", 100, 1500, 120, 1500.5)
    bad = drawing.write(tmp_path / "bad.gds")
    assert run_drc.main(["--path", str(bad)]) == 1
    assert run_drc.main(["--path", str(tmp_path / "missing.gds")]) == 2


def test_the_runner_as_a_flow_calls_it(clean_klayout, tmp_path, capfd):
    drawing = layouts.clean()
    drawing.box("M1", 100, 1500, 120, 1500.5)
    bad = drawing.write(tmp_path / "bad.gds")
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    before = sorted(tmp_path.iterdir())
    call = ["--path", str(bad), "--topcell", "TOP", "--run_dir", str(run_dir), "--threads", "2", "--mp", "1"]
    assert run_drc.main(call) == 1
    out = capfd.readouterr().out.splitlines()
    assert run_drc.COMPLETE in out and "Violated rules: ['M1.a']" in out
    assert [p.name for p in run_dir.iterdir()] == ["bad_TOP_all.lyrdb"]
    assert sorted(tmp_path.iterdir()) == before
    # Every rule that ran is a category, also the ones with no marker.
    root = ET.parse(run_dir / "bad_TOP_all.lyrdb").getroot()
    assert {c.findtext("name") for c in root.find("categories")} == sources.deck_rule_ids()
    assert root.findtext("top-cell") == "TOP"


def test_relative_paths_are_taken_from_the_folder_of_the_call(clean_klayout, tmp_path, monkeypatch):
    layouts.clean().write(tmp_path / "clean.gds")
    (tmp_path / "run").mkdir()
    monkeypatch.chdir(tmp_path)
    assert run_drc.main(["--path", "clean.gds", "--topcell", "TOP", "--run_dir", "run"]) == 0
    assert (tmp_path / "run/clean_TOP_all.lyrdb").is_file()


def test_a_deck_that_stops_early_gives_no_verdict(clean_klayout, tmp_path, monkeypatch):
    clean = layouts.clean().write(tmp_path / "clean.gds")
    deck = tmp_path / "early.drc"
    deck.write_text('source($input)\nreport("early", $report)\ninput(110, 0).width(1.um).output("M1.a")\n')
    monkeypatch.setattr(run_drc, "DECK", deck)
    assert run_drc.main(["--path", str(clean)]) == 2
