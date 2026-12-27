# SPDX-License-Identifier: Apache-2.0
"""Run the test: the good layout, two planted faults that are found, and one that the export changes.

    python run.py [<case> ...]

Writes each case to out/<case>, with the board, the exported layouts and the report of the assembly checks,
and compares what came out with the table below. Exits 0 when all of it agrees, 1 when not.
"""
import itertools
import json
import math
import os
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import klayout.db as db

HERE = Path(__file__).resolve().parent
TOOLS = HERE / "tools"
PILLAR_RULES = ["IXN.b.cupillar_opt1", "IXN.e.cupillar_opt1"]  # least space, and least pitch, of these pillars
RULES = ["ASM.b", *PILLAR_RULES]  # ASM.b: least distance between two dies
CLOSED_DIE_LAYERS = ["205/0", "205/25", "206/0"]  # pads, their names, the outline
PILLARS = {"U1": 20, "U2": 58}  # one per pad of the closed die, and of the open die

# Exit code of the export: 0 all good, 3 the files are written, but the assembly checks found something or did not run.
# pillar_errors: what the export finds in its own check of the pillars, which does not change its exit code.
# The export moves a pillar by up to 10 um from its pad to keep the pitch of 75 um: pads planted 45 um apart
# get pillars 65 um apart, and pads planted 70 um apart get pillars 75 um apart.
# case: (gap between the dies, planted distance from PAD07 to PAD11), what must come out
CASES = {
    "good": ((300, None), dict(exit_code=0, rules=[], pillar_errors=0, least_pitch=150, moved=[])),
    "dies_too_near": ((150, None), dict(exit_code=3, rules=["ASM.b"], pillar_errors=0, least_pitch=150, moved=[])),
    "pads_too_near": ((300, 45), dict(exit_code=3, rules=PILLAR_RULES, pillar_errors=2, least_pitch=65,
                                      moved=["PAD07", "PAD11"])),
    "pads_moved_by_the_export": ((300, 70), dict(exit_code=0, rules=[], pillar_errors=0, least_pitch=75,
                                                 moved=["PAD07", "PAD11"])),
}


class Stopped(Exception):
    """A step did not do its work, so the case has no result."""


def call(log, *command, ok=(0,)):
    """Run a Python script in the folder of its log. Returns its exit code, one of ``ok``."""
    env = dict(os.environ, INTERPOSER_PDK_ROOT=str(TOOLS / "OpenIntM4TM2"), GDS_TO_KICAD_ROOT=str(TOOLS / "gds2kicad"),
               INTERCONNECT_PDK_ROOT=str(TOOLS / "IHP-Interconnect-IntM4TM2"), ADK_ROOT=str(TOOLS / "IHP-Open-ADK"),
               KICAD_CHIPLET_PYTHON=sys.executable)
    done = subprocess.run([sys.executable, *map(str, command)], cwd=log.parent, env=env, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log.write_text(done.stdout)
    if done.returncode not in ok:
        raise Stopped(f"{Path(command[0]).name} ended with exit code {done.returncode}, see {log}\n{done.stdout[-800:]}")
    return done.returncode


def closed_die(distance):
    """The description of the closed die; with a ``distance``, PAD11 is moved to that distance from PAD07."""
    die = json.loads((HERE / "closed_die.json").read_text())
    pads = {pad["name"]: pad for pad in die["pads"]}
    if distance is not None:
        pads["PAD11"]["x_um"] = pads["PAD07"]["x_um"] + distance
    return json.dumps(die, indent=1)


def layers(gds):
    layout = db.Layout()
    layout.read(str(gds))
    return sorted(f"{info.layer}/{info.datatype}" for info in layout.layer_infos())


def export_case(folder, gap, distance):
    """Closed die, footprint, board, export with its checks. Returns the exit code of the export."""
    (folder / "closed_die.json").write_text(closed_die(distance))
    call(folder / "layout.log", TOOLS / "gds2kicad/blackbox_chiplet.py", "closed_die.json", "-o", "closed_die.gds")
    found = layers(folder / "closed_die.gds")
    if found != CLOSED_DIE_LAYERS:
        raise Stopped(f"the layout of the closed die holds the layers {found}, not {CLOSED_DIE_LAYERS}")
    call(folder / "footprint.log", TOOLS / "gds2kicad/gds_to_kicad.py", "closed_die.gds", "--flip-chip",
         "--die-outline-layer", "206/0", "--die-thickness-um", "300", "-o", "closed_die.kicad_mod")
    call(folder / "board.log", HERE / "board.py", "two_dies.kicad_pcb", "closed_die.json", "closed_die.kicad_mod", gap, TOOLS)
    return call(folder / "export.log", TOOLS / "Chiplets-KiCad-Plugin/plugins/chiplet_export/chiplet_export_cli.py",
                "--board", "two_dies.kicad_pcb", "--output-dir", "export", ok=(0, 3))


def measured(folder, gap):
    """What the files of the export hold, by the names of the table."""
    layout = folder / "export/layout"
    dies = json.loads((layout / "two_dies_complete.boundaries.json").read_text())["boundaries"]
    left, right = sorted(([x for x, _ in die["polygon_um"]] for die in dies), key=min)
    apart = round(min(right) - max(left), 3)
    if apart != gap:
        raise Stopped(f"the dies stand {apart} um apart in the export, not {gap}")
    pillars = json.loads((layout / "two_dies_complete.pillars.json").read_text())["pillars"]
    found = {die: sum(p["device_ref"] == die for p in pillars) for die in PILLARS}
    if found != PILLARS:
        raise Stopped(f"the export holds the pillars {found}, not {PILLARS}")
    closed = [p for p in pillars if p["device_ref"] == "U1"]
    centres = [(p["x_um"], p["y_um"]) for p in closed]
    report = ET.parse(folder / "export/reports/two_dies_assembly_drc.lyrdb").getroot()
    checked = {name.text for name in report.find("categories").iter("name")}
    if not checked.issuperset(RULES):
        raise Stopped(f"the assembly checks did not run {sorted(set(RULES) - checked)}")
    own_check = json.loads((folder / "export/reports/two_dies_cupillar_drc.json").read_text())
    # The report puts the name of a rule in quotes.
    return dict(rules=sorted({item.findtext("category").strip("'") for item in report.iter("item")}),
                pillar_errors=own_check["summary"]["error"],
                least_pitch=round(min(math.dist(a, b) for a, b in itertools.combinations(centres, 2)), 3),
                moved=sorted(p["pin_name"] for p in closed if p["moved_by_auto_resolve"]))


def one_case(name):
    """Run the case ``name`` and print its line. True when all came out as expected."""
    (gap, distance), expected = CASES[name]
    folder = HERE / "out" / name
    try:
        if folder.exists():
            shutil.rmtree(folder)
        folder.mkdir(parents=True)
        result = dict(exit_code=export_case(folder, gap, distance), **measured(folder, gap))
    except Exception as error:  # whatever went wrong, the other cases still run
        print(f"{name}: NO RESULT; {type(error).__name__}: {error}", flush=True)
        return False
    ok = result == expected
    print(f"{name}: {'as expected' if ok else 'NOT AS EXPECTED'}; dies {gap} um apart; pillars of the closed die: least "
          f"pitch {result['least_pitch']} um, moved by the export: {', '.join(result['moved']) or 'none'}; "
          f"exit code {result['exit_code']}, rules broken: {', '.join(result['rules']) or 'none'}", flush=True)
    if not ok:
        print(f"  expected: {expected}", flush=True)
    return ok


if __name__ == "__main__":
    results = [one_case(name) for name in sys.argv[1:] or CASES]  # every case runs, also after one that failed
    sys.exit(0 if all(results) else 1)
