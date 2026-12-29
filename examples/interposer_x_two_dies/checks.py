# SPDX-License-Identifier: Apache-2.0
"""Run the rule deck of Interposer X, or the assembly checks of the ADK, on a layout and read the report."""
import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from draw import INTERPOSER_X


ADK_RUNNER = Path(os.environ["ADK_ROOT"]).resolve() / "klayout/drc/run_drc.py" if os.environ.get("ADK_ROOT") else None
# Why the assembly checks cannot run here, or None.
NO_ASSEMBLY_CHECKS = ("ADK_ROOT names no ADK checkout" if ADK_RUNNER is None else
                      None if "--assembly-rules" in ADK_RUNNER.read_text() else
                      "the ADK at ADK_ROOT does not take the distances of a kit")


def _check(runner, gds, folder, *options, **environment):
    """The rules a runner reports, and the markers of each. Its exit status must agree with them."""
    kept = {name: value for name, value in os.environ.items() if name not in ("KLAYOUT_PATH", "ADK_REGISTRY_DIR")}
    (folder / "klayout_home").mkdir()
    env = {**kept, "KLAYOUT_HOME": str(folder / "klayout_home"), "XDG_CONFIG_HOME": str(folder / "xdg"), **environment}
    report = folder / "report.lyrdb"
    run = subprocess.run([sys.executable, str(runner), "--path", str(gds), "--report", str(report), *options],
                         env=env, cwd=folder, capture_output=True, text=True, timeout=300)
    assert report.exists(), run.stdout + run.stderr
    root = ET.parse(report).getroot()
    rules = {c.findtext("name").strip("'"): c.findtext("description") for c in root.findall("categories/category")}
    markers = dict(Counter(item.findtext("category").strip("'") for item in root.iter("item")))
    assert run.returncode == (1 if markers else 0), run.stdout + run.stderr
    return rules, markers


def own_deck(gds, folder):
    return _check(INTERPOSER_X / "libs.tech/klayout/tech/drc/run_drc.py", gds, folder)


def assembly_checks(gds, folder):
    """The copy of the ADK is the one ADK_ROOT names, the distances are those of Interposer X."""
    package = json.loads((INTERPOSER_X / "libs.tech/adk/technology.json").read_text())
    return _check(ADK_RUNNER, gds, folder, "--assembly-rules", str(INTERPOSER_X / package["assembly_rules"]["path"]),
                  "--interposer-adapter", "interposer_x", "--interconnect-adapter", "x_sbump",
                  "--run_dir", str(folder / "run"), "--threads", "1", ADK_REGISTRY_DIR=str(INTERPOSER_X / "adk"))
