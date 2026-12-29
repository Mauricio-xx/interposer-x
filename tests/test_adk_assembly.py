# SPDX-License-Identifier: Apache-2.0
"""The ADK assembly DRC on Interposer X, through this repository's adapters.

The adapters are selected by id through ``$ADK_REGISTRY_DIR`` pointing at
``adk/``, and the distances come from the kit's own file, so the ADK itself is
used unchanged. A known-good two-die assembly is clean, and each known-bad one
breaks the rules it is drawn to break, no others.
Interposer X's own deck runs on the same layouts, to show what it cannot see.
These tests need an ADK checkout that takes such a file, named by ``ADK_ROOT``;
without one they are skipped and say so.
"""

import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import klayout.db as db
import pytest

import layouts
import run_drc
from repository import ROOT

ADK_ROOT = Path(os.environ["ADK_ROOT"]) if os.environ.get("ADK_ROOT") else None
RUNNER = "klayout/drc/run_drc.py"
TAKES_OWN_RULES = ADK_ROOT is not None and "--assembly-rules" in (ADK_ROOT / RUNNER).read_text()
pytestmark = [pytest.mark.adk,
              pytest.mark.skipif(ADK_ROOT is None, reason="ADK_ROOT names no ADK checkout")]
needs_own_rules = pytest.mark.skipif(
    not TAKES_OWN_RULES, reason="the ADK at ADK_ROOT does not take the distances of a kit")
RULES = ROOT / json.loads((ROOT / "libs.tech/adk/technology.json").read_text())["assembly_rules"]["path"]

DIE = 1000.0
INTERPOSER = (0.0, 0.0, 3000.0, 1600.0)


def _asm_b():
    return json.loads(RULES.read_text())["rules"]["ASM_b"]


def _asm_g():
    return json.loads(RULES.read_text())["rules"]["ASM_g"]


def _bond_pad(d, cx, cy):
    size = layouts.BOND_OPENING
    d.square("PadOpen", cx, cy, size)
    d.square("TM", cx, cy, size + 2 * layouts.TM_ENCLOSURE)


def _assembly(gap, close_bump=False, straddling_bump=False, bond_pad_space=None):
    """Two dies side by side, `gap` apart, each over a 2 x 2 array of bump
    sites at the method pitch; returns the drawing and the die boundaries.
    With `bond_pad_space`, the opening of a wire-bond pad that far to the right
    of the second die, edge to edge."""
    d = layouts.Drawing()
    d.box("Outline", *INTERPOSER)
    left = (200.0, 300.0, 200.0 + DIE, 300.0 + DIE)
    right = (left[2] + gap, left[1], left[2] + gap + DIE, left[3])
    for x0, y0, x1, y1 in (left, right):
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        for dx in (-0.5, 0.5):
            for dy in (-0.5, 0.5):
                layouts.bump_site(d, cx + dx * layouts.BUMP_PITCH, cy + dy * layouts.BUMP_PITCH)
    if close_bump:
        cx, cy = (left[0] + left[2]) / 2, (left[1] + left[3]) / 2
        layouts.bump_site(d, cx - 0.5 * layouts.BUMP_PITCH, cy - 1.3 * layouts.BUMP_PITCH)
    if straddling_bump:
        layouts.bump_site(d, right[2], (right[1] + right[3]) / 2)
    if bond_pad_space is not None:
        _bond_pad(d, right[2] + bond_pad_space + layouts.BOND_OPENING / 2, (right[1] + right[3]) / 2)
    return d, [left, right]


def _place_die(drawing, name, box, pad_openings=()):
    """A cell for one die, as an assembly layout has it: the ADK takes these
    cells out before it reads the interposer's wire-bond pads. The dies are not
    drawn; `pad_openings` gives one pads on the interposer's own layers."""
    layout = drawing.layout
    die = layout.create_cell(name)
    for cx, cy in pad_openings:
        for layer, size in (("PadOpen", layouts.BOND_OPENING), ("TM", layouts.BOND_OPENING + 2 * layouts.TM_ENCLOSURE)):
            die.shapes(layout.layer(*layouts.LAYERS[layer])).insert(
                db.DBox(cx - size / 2, cy - size / 2, cx + size / 2, cy + size / 2))
    drawing.top.insert(db.DCellInstArray(die, db.DTrans(box[0], box[1])))


def _start(tmp_path, drawing, boundaries, interconnect=True, die_pads=(), own_rules=True):
    """The finished run of the ADK, and the report it was told to write."""
    for i, box in enumerate(boundaries):
        _place_die(drawing, f"die{i}_plain", box, die_pads)
    gds = drawing.write(tmp_path / "assembly.gds")
    dbu = drawing.layout.dbu
    manifest = {"schema": "adk-boundary-manifest", "version": "1.0.0", "dbu_um": dbu, "top_cell": "TOP",
                "boundaries": [{"instance": f"die{i}", "source_die": "plain", "polygon_dbu": [
                    [round(x / dbu), round(y / dbu)] for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]}
                    for i, (x0, y0, x1, y1) in enumerate(boundaries)]}
    (tmp_path / "assembly.boundaries.json").write_text(json.dumps(manifest))
    report = tmp_path / "assembly_adk.lyrdb"
    cmd = [sys.executable, str(ADK_ROOT / RUNNER), "--path", str(gds),
           "--interposer-adapter", "interposer_x", "--report", str(report),
           "--run_dir", str(tmp_path / "run"), "--threads", "1"]
    if own_rules:
        cmd += ["--assembly-rules", str(RULES)]
    if interconnect:
        cmd += ["--interconnect-adapter", "x_sbump"]
    env = {**os.environ, "ADK_REGISTRY_DIR": str(ROOT / "adk"), "XDG_CONFIG_HOME": str(tmp_path / "xdg")}
    return subprocess.run(cmd, env=env, timeout=600, capture_output=True, text=True), report


def _run(*args, **kwargs):
    """Marker count per rule. Fails when ASM.g was reported as not applicable."""
    # The runner exits 0 when clean and 1 with findings, but 1 also when it
    # refuses its inputs, so a report must exist and agree with the status.
    run, report = _start(*args, **kwargs)
    assert report.exists(), run.stderr
    root = ET.parse(report).getroot()
    rules = {c.findtext("name").strip("'"): c.findtext("description") for c in root.findall("categories/category")}
    assert "not applicable" not in rules["ASM.g"]
    counts = Counter(item.findtext("category").strip("'") for item in root.iter("item"))
    assert run.returncode == (1 if counts else 0), run.stderr
    return counts


def test_the_registry_resolves_both_adapters(clean_klayout, tmp_path):
    env = {**os.environ, "ADK_REGISTRY_DIR": str(ROOT / "adk"), "XDG_CONFIG_HOME": str(tmp_path / "xdg")}
    listed = subprocess.run([sys.executable, str(ADK_ROOT / "klayout/drc/run_drc.py"), "--list-adapters"],
                            env=env, check=True, timeout=60, capture_output=True, text=True).stdout
    for adapter in ("interposer_x", "x_sbump"):
        assert f"{adapter}\t{ROOT / 'adk'}" in listed, listed


@needs_own_rules
def test_a_good_assembly_is_clean(clean_klayout, tmp_path):
    assert _run(tmp_path, *_assembly(gap=2 * _asm_b())) == {}


@needs_own_rules
@pytest.mark.parametrize("gap, expected", [(_asm_b() - 1, {"ASM.b"}), (_asm_b(), set())],
                         ids=["1 um too close", "at the smallest distance"])
def test_two_dies_at_the_distance_of_the_kit(clean_klayout, tmp_path, gap, expected):
    assert set(_run(tmp_path, *_assembly(gap=gap))) == expected


def test_the_distances_of_the_kit_are_never_left_out_in_silence(clean_klayout, tmp_path):
    """Started without the kit's file, an ADK of any version stops and names what is missing."""
    run, report = _start(tmp_path, *_assembly(gap=2 * _asm_b()), own_rules=False)
    assert run.returncode != 0 and "--assembly-rules" in run.stdout + run.stderr
    # v2026.12.1 leaves a report behind; it names no rule, so nobody can take it for a clean one.
    assert not report.exists() or not ET.parse(report).getroot().findall("categories/category")


@needs_own_rules
def test_a_wire_bond_pad_too_close_to_a_die(clean_klayout, tmp_path):
    assert set(_run(tmp_path, *_assembly(gap=2 * _asm_b(), bond_pad_space=_asm_g() - 1))) == {"ASM.g"}


@needs_own_rules
def test_a_wire_bond_pad_at_the_least_distance(clean_klayout, tmp_path):
    assert _run(tmp_path, *_assembly(gap=2 * _asm_b(), bond_pad_space=_asm_g())) == {}


@needs_own_rules
def test_wire_bond_pads_are_not_held_to_the_bump_pitch(clean_klayout, tmp_path):
    drawing, dies = _assembly(gap=2 * _asm_b())
    for y in (800, 800 + 0.7 * layouts.BUMP_PITCH):
        _bond_pad(drawing, dies[1][2] + 1.5 * _asm_g(), y)
    assert _run(tmp_path, drawing, dies) == {}


@needs_own_rules
def test_a_pad_of_a_die_is_not_a_pad_of_the_interposer(clean_klayout, tmp_path):
    assert _run(tmp_path, *_assembly(gap=2 * _asm_b()), die_pads=[(100.0, 100.0)]) == {}


@needs_own_rules
def test_bumps_closer_than_the_method_pitch(clean_klayout, tmp_path):
    assert set(_run(tmp_path, *_assembly(gap=2 * _asm_b(), close_bump=True))) == {"IXN.b", "IXN.e"}


@needs_own_rules
def test_without_the_interconnect_adapter_the_bump_pitch_is_not_checked(clean_klayout, tmp_path):
    assert _run(tmp_path, *_assembly(gap=2 * _asm_b(), close_bump=True), interconnect=False) == {}


@needs_own_rules
def test_a_bump_across_a_die_edge(clean_klayout, tmp_path):
    assert set(_run(tmp_path, *_assembly(gap=2 * _asm_b(), straddling_bump=True))) == {"ASM.f"}


@pytest.mark.parametrize("gap_in_asm_b, fault, expected", [
    (2, {}, {}),
    (0.5, {}, {}),
    (2, {"close_bump": True}, {"PAD.d": 1}),
    (2, {"straddling_bump": True}, {}),
], ids=["good", "dies_too_close", "bumps_too_close", "bump_across_die_edge"])
def test_the_own_deck_sees_the_bumps_but_no_dies(clean_klayout, tmp_path, gap_in_asm_b, fault, expected):
    """The four layouts above under the deck of this repository. The die
    boundaries are not in the layout, so the two faults of a die go unseen."""
    drawing, _ = _assembly(gap=gap_in_asm_b * _asm_b(), **fault)
    gds = drawing.write(tmp_path / "assembly.gds")
    assert run_drc.run(gds, tmp_path / "own.lyrdb") == expected
