# SPDX-License-Identifier: Apache-2.0
"""Place the two dies side by side on an empty IntM4TM2 board and draw one wire. Needs KiCad's Python module.

    python board.py <out.kicad_pcb> <closed die .json> <closed die .kicad_mod> <gap in um> <tools folder>

The board starts as the template of the interposer kit, without its example wires. The gap is the distance
between the outlines of the dies. The fields of a die say which layout it stands for, on which layer its outline
is, how thick it is and how it is attached. The footprint of the closed die brings the first three.
"""
import json
import re
import shutil
import sys
from pathlib import Path

import pcbnew

ATTACHED_BY = "cupillar_opt1"  # the copper pillar both dies stand on
CENTRE = 100000.0  # um, where the closed die stands, well inside KiCad's sheet
MARGIN = 500.0  # um, from the dies to the edge of the interposer
OPEN_WIDTH, OPEN_HEIGHT = 778.0, 2660.0  # um, the outline of the open die in its layout, centred
WIRE_WIDTH = 10.0  # um


def nm(um):
    return round(um * 1000)


def point(x, y):
    return pcbnew.VECTOR2I(nm(x), nm(y))


def position_um(pad):
    at = pad.GetPosition()
    return at.x / 1000, at.y / 1000


def empty_board(template, out):
    """Write the template without its wires, vias and groups, each a block that starts and ends one tab deep."""
    text = Path(f"{template}.kicad_pcb").read_text()
    out.write_text(re.sub(r"(?ms)^\t\((?:segment|via|arc|generated|group)\b.*?^\t\)\n", "", text))
    shutil.copy(f"{template}.kicad_pro", out.with_suffix(".kicad_pro"))
    board = pcbnew.LoadBoard(str(out))
    if list(board.GetTracks()) or list(board.GetFootprints()):
        sys.exit("the template still holds wires or dies")
    return board


def add_die(board, footprint, reference, x, **fields):
    die = pcbnew.FootprintLoad(str(footprint.parent), footprint.stem)
    if not die:
        sys.exit(f"no footprint {footprint}")
    board.Add(die)
    die.SetReference(reference)
    die.SetPosition(point(x, CENTRE))
    for name, value in fields.items():
        die.SetField(name, str(value))
    return die


def add_wire(board, start, end, bend):
    """Join two pads by a wire that steps from the y of one to the y of the other at x = ``bend``, between the dies."""
    net = pcbnew.NETINFO_ITEM(board, "wire")
    board.Add(net)
    start.SetNet(net)
    end.SetNet(net)
    (x0, y0), (x1, y1) = position_um(start), position_um(end)
    corners = [(x0, y0), (bend, y0), (bend, y1), (x1, y1)]
    for a, b in zip(corners, corners[1:]):
        wire = pcbnew.PCB_TRACK(board)
        wire.SetStart(point(*a))
        wire.SetEnd(point(*b))
        wire.SetWidth(nm(WIRE_WIDTH))
        wire.SetLayer(pcbnew.F_Cu)  # TopMetal2 in this kit
        wire.SetNet(net)
        board.Add(wire)


def main(out, description, closed_footprint, gap, tools):
    closed_width = json.loads(description.read_text())["die"]["width_um"]
    left, right = CENTRE - closed_width / 2, CENTRE + closed_width / 2
    board = empty_board(tools / "OpenIntM4TM2/libs.tech/kicad/interposer_template", out)
    example = tools / "ADK-Tools/examples/two_die_interposer"
    closed_die = add_die(board, closed_footprint, "U1", CENTRE, CONNECTION=ATTACHED_BY)
    open_die = add_die(board, example / "kicad/two_die_interposer.pretty/metal_test_chiplet.kicad_mod", "U2",
                       right + gap + OPEN_WIDTH / 2, CONNECTION=ATTACHED_BY, DIE_THICKNESS_UM=750,
                       GDS_FILE=example / "chiplets/Metal_Test.gds", DIE_OUTLINE_LAYER="39/4")
    # From a pad on the right edge of the closed die to the nearest pad of the open die.
    start = max(closed_die.Pads(), key=position_um)
    end = min(open_die.Pads(), key=lambda pad: (pad.GetPosition() - start.GetPosition()).EuclideanNorm())
    add_wire(board, start, end, right + gap / 2)
    edge = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_RECT)
    edge.SetLayer(pcbnew.Edge_Cuts)
    edge.SetWidth(nm(50))  # of the drawn line only
    edge.SetStart(point(left - MARGIN, CENTRE - OPEN_HEIGHT / 2 - MARGIN))
    edge.SetEnd(point(right + gap + OPEN_WIDTH + MARGIN, CENTRE + OPEN_HEIGHT / 2 + MARGIN))
    board.Add(edge)
    if not pcbnew.SaveBoard(str(out), board):
        sys.exit("KiCad did not save the board")


if __name__ == "__main__":
    out, description, footprint, gap, tools = sys.argv[1:]
    main(Path(out).resolve(), Path(description), Path(footprint).resolve(), float(gap), Path(tools).resolve())
