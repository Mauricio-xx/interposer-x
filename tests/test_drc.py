# SPDX-License-Identifier: Apache-2.0
"""The Interposer X DRC deck: silent on a clean layout, and each rule fires,
alone, on the layout that breaks it."""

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


def test_a_layout_without_outline_breaks_both_outline_rules(clean_klayout, tmp_path):
    drawing = layouts.Drawing()
    drawing.box("M1", 0, 0, 10, 10)
    assert _check(drawing, tmp_path) == {"OUT.a", "OUT.b"}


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
