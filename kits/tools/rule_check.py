# SPDX-License-Identifier: Apache-2.0
"""Run a kit's own rule deck on a layout with KLayout in batch mode."""
import os
import subprocess
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path


def read_report(path):
    """The rules a KLayout report names, and the markers of each."""
    root = ET.parse(path).getroot()
    rules = [c.findtext("name").strip("'") for c in root.findall("categories/category")]
    return rules, dict(Counter(i.findtext("category").strip("'") for i in root.iter("item")))


def clean_environment(work):
    """KLayout without the user's own configuration, so that nothing but the kit takes part."""
    (work / "klayout_home").mkdir(parents=True, exist_ok=True)
    kept = {name: value for name, value in os.environ.items() if name != "KLAYOUT_PATH"}
    return {**kept, "KLAYOUT_HOME": str(work / "klayout_home")}


def rule_check(folder, gds, work, values_from=None):
    """Rules and markers of the deck of the kit in `folder`. `values_from` names another copy of the kit to read the values from."""
    (deck,) = Path(folder).resolve().glob("libs.tech/klayout/tech/drc/*.drc")
    report = work / "report.lyrdb"
    env = clean_environment(work)
    run = subprocess.run(
        ["klayout", "-b", "-r", str(deck), "-rd", f"input={gds}", "-rd", f"report={report}",
         "-rd", f"package={Path(values_from or folder).resolve()}"],
        env=env, capture_output=True, text=True, timeout=300)
    if run.returncode:
        raise RuntimeError(f"klayout stopped with status {run.returncode}: {(run.stderr or run.stdout)[-600:]}")
    return read_report(report)
