# SPDX-License-Identifier: Apache-2.0
"""The rule deck of each kit: every rule finds the fault planted for it, and every rule value is read from the kit's files."""
import json
import shutil

from changed_values import changed_values
from faults import FAULTS
from rule_check import rule_check

from planting import Drawing


def test_a_planted_fault(one_kit, fault, tmp_path):
    rules, plant = fault
    drawing = Drawing(one_kit.kit, one_kit.gds)
    plant(drawing)
    _, markers = rule_check(one_kit.folder, drawing.write(tmp_path / "planted.gds"), tmp_path)
    assert set(markers) == set(rules.split())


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


def test_no_rule_is_left_out(case, tmp_path):
    """Every rule of the deck has a planted fault. Rules without a number are the only ones without a changed value."""
    rules, _ = rule_check(case.folder, case.gds, tmp_path)
    planted = {rule for named, _ in FAULTS[case.name](case.kit, case.example).values() for rule in named.split()}
    changed = {rule for rule, *_ in changed_values(case.kit, Drawing(case.kit, case.gds), case.example).values()}
    assert set(rules) == planted
    assert set(rules) - changed <= {"BP.d", "BP.e", "LAY.a", "OUT.a", "OUT.b"}
