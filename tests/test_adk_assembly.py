# SPDX-License-Identifier: Apache-2.0
"""The ADK assembly DRC on Interposer X, through this repository's adapters.

The adapters are selected by id through ``$ADK_REGISTRY_DIR`` pointing at
``adk/``, so the ADK itself is used unchanged. A known-good two-die assembly is
clean, and each known-bad one breaks the rules it is drawn to break, no others.
Interposer X's own deck runs on the same layouts, to show what it cannot see.
These tests need an ADK checkout, named by ``ADK_ROOT``; without one they are
skipped and say so.
"""

import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import pytest

import layouts
import run_drc
from conftest import ROOT

ADK_ROOT = Path(os.environ["ADK_ROOT"]) if os.environ.get("ADK_ROOT") else None
pytestmark = [pytest.mark.adk,
              pytest.mark.skipif(ADK_ROOT is None, reason="ADK_ROOT names no ADK checkout")]

DIE = 1000.0
INTERPOSER = (0.0, 0.0, 3000.0, 1600.0)


def _asm_b():
    return json.loads((ADK_ROOT / "config/rule_params.json").read_text())["rules"]["ASM_b"]


def _assembly(gap, close_bump=False, straddling_bump=False):
    """Two dies side by side, `gap` apart, each over a 2 x 2 array of bump
    sites at the method pitch; returns the drawing and the die boundaries."""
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
    return d, [left, right]


def _run(tmp_path, drawing, boundaries, interconnect=True):
    gds = drawing.write(tmp_path / "assembly.gds")
    dbu = drawing.layout.dbu
    manifest = {"schema": "adk-boundary-manifest", "version": "1.0.0", "dbu_um": dbu, "top_cell": "TOP",
                "boundaries": [{"instance": f"die{i}", "polygon_dbu": [
                    [round(x / dbu), round(y / dbu)] for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]}
                    for i, (x0, y0, x1, y1) in enumerate(boundaries)]}
    (tmp_path / "assembly.boundaries.json").write_text(json.dumps(manifest))
    report = tmp_path / "assembly_adk.lyrdb"
    cmd = [sys.executable, str(ADK_ROOT / "klayout/drc/run_drc.py"), "--path", str(gds),
           "--interposer-adapter", "interposer_x", "--report", str(report),
           "--run_dir", str(tmp_path / "run"), "--threads", "1"]
    if interconnect:
        cmd += ["--interconnect-adapter", "x_sbump"]
    env = {**os.environ, "ADK_REGISTRY_DIR": str(ROOT / "adk"), "XDG_CONFIG_HOME": str(tmp_path / "xdg")}
    # The runner exits 0 when clean and 1 with findings, but 1 also when it
    # refuses its inputs, so a report must exist and agree with the status.
    run = subprocess.run(cmd, env=env, timeout=600, capture_output=True, text=True)
    assert report.exists(), run.stderr
    counts = Counter(item.findtext("category").strip("'") for item in ET.parse(report).getroot().iter("item"))
    assert run.returncode == (1 if counts else 0), run.stderr
    return counts


def test_the_registry_resolves_both_adapters(clean_klayout, tmp_path):
    env = {**os.environ, "ADK_REGISTRY_DIR": str(ROOT / "adk"), "XDG_CONFIG_HOME": str(tmp_path / "xdg")}
    listed = subprocess.run([sys.executable, str(ADK_ROOT / "klayout/drc/run_drc.py"), "--list-adapters"],
                            env=env, check=True, timeout=60, capture_output=True, text=True).stdout
    for adapter in ("interposer_x", "x_sbump"):
        assert f"{adapter}\t{ROOT / 'adk'}" in listed, listed


def test_a_good_assembly_is_clean(clean_klayout, tmp_path):
    assert _run(tmp_path, *_assembly(gap=2 * _asm_b())) == {}


def test_dies_too_close(clean_klayout, tmp_path):
    assert set(_run(tmp_path, *_assembly(gap=_asm_b() / 2))) == {"ASM.b"}


def test_bumps_closer_than_the_method_pitch(clean_klayout, tmp_path):
    assert set(_run(tmp_path, *_assembly(gap=2 * _asm_b(), close_bump=True))) == {"IXN.b", "IXN.e"}


def test_without_the_interconnect_adapter_the_bump_pitch_is_not_checked(clean_klayout, tmp_path):
    assert _run(tmp_path, *_assembly(gap=2 * _asm_b(), close_bump=True), interconnect=False) == {}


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
