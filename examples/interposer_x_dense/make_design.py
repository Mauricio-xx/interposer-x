# SPDX-License-Identifier: Apache-2.0
"""Write the dense design: two dies of 16 x 16 pads on Interposer X, 256 nets, rows reversed so that the nets cross.

    python make_design.py <folder>

Writes the system file ix_dense.chiplet, the pad list of each die as a router
reads it, and pads.json, the same pads where they stand on the interposer. The
dies stand 200 um apart, the least that the ADK's own rules allow. Heights and the
size of the pads come from the files of Interposer X.
"""
import json
import sys
from pathlib import Path

INTERPOSER_X = Path(__file__).resolve().parents[2]
ROWS, PITCH, FIRST, DIE = 16, 150.0, 175.0, 2600.0      # pads per side, um between them, the first from the die edge, the die
CENTRES = {"U1": (1500.0, 1500.0), "U2": (4300.0, 1500.0)}
SIZE = (5800.0, 3000.0)                                 # of the interposer
PADS = [(row, column) for row in range(ROWS) for column in range(ROWS)]

HEAD = """# SPDX-License-Identifier: Apache-2.0
# Two dies of 16 x 16 pads on Interposer X, 256 nets. A system file as described in
# https://github.com/IHP-GmbH/chiplet-system-spec, written by make_design.py.
# The dies are invented. sg13g2 is named only because the bump method must name a die technology.
format_version: "1.0"
assembly:
  name: "ix_dense"
  description: "Two 16 x 16 pad dies on Interposer X, 256 nets, rows reversed so that the nets cross"
  units: um
technologies:
  interposer_x: {{description: "Interposer X, fictional", dbu: 0.001}}
  sg13g2: {{description: "die technology named by the bump method", dbu: 0.001}}
components:
  - id: interposer
    type: interposer
    technology: interposer_x
    anchor: bbox_center
    top_cell: TOP
    position: {{x: {x}, y: {y}, z: 0.0}}
    dimensions: {{width: {width}, height: {height}, thickness: {thickness}}}
    attachment_surface_z: {surface}
"""
DIE_ENTRY = """  - id: {name}
    type: die
    technology: sg13g2
    anchor: bbox_center
    orientation: flip_chip
    connection: x_sbump
    top_cell: {name}_pads
    position: {{x: {x}, y: {y}, z: {z}}}
    dimensions: {{width: {die}, height: {die}, thickness: 750.0}}
    rotation: {{z: 0.0}}
"""
NET = """    - name: {net}
      connections:
        - {{component: U1, pin: {pin1}, layer: TM}}
        - {{component: U2, pin: {pin2}, layer: TM}}
"""


def pin(row, column):
    return f"P{row:02d}{column:02d}"


def pin_list(die):
    nm = 1000
    return {"version": 1, "chiplet_name": die, "source": "make_design.py", "source_type": "hand_authored", "dbu_um": 0.001, "timestamp": "",
            "die_bbox_dbu": {"x_min": 0, "y_min": 0, "x_max": DIE * nm, "y_max": DIE * nm},
            "pins": [{"name": pin(row, column), "type": "passive", "side": "left", "pad_index": i,
                      "center_x_dbu": (FIRST + column * PITCH) * nm, "center_y_dbu": (FIRST + row * PITCH) * nm,
                      "width_dbu": 75 * nm, "height_dbu": 75 * nm} for i, (row, column) in enumerate(PADS)]}


def on_the_interposer(die, row, column):
    """A die stands face down, so its columns run the other way."""
    x, y = CENTRES[die]
    return x + DIE / 2 - FIRST - column * PITCH, y - DIE / 2 + FIRST + row * PITCH


def write(folder):
    stack = json.loads((INTERPOSER_X / "libs.tech/interposer_x_stack.json").read_text())
    ball = json.loads((INTERPOSER_X / "manifest/interconnect_methods.json").read_text())["methods"]["x_sbump"]["connection_stack"]
    surface = stack["beol"]["attachment_surface_z_um"]
    z = round(surface + sum(layer["height"] for layer in ball["layers"]), 6)
    text = HEAD.format(x=SIZE[0] / 2, y=SIZE[1] / 2, width=SIZE[0], height=SIZE[1], thickness=stack["substrate"]["thickness_um"], surface=surface)
    text += "".join(DIE_ENTRY.format(name=die, x=x, y=y, z=z, die=DIE) for die, (x, y) in CENTRES.items()) + "netlist:\n  nets:\n"
    pads = []
    for row, column in PADS:
        net, ends = f"n{row:02d}{column:02d}", {"U1": (row, column), "U2": (ROWS - 1 - row, column)}
        text += NET.format(net=net, pin1=pin(*ends["U1"]), pin2=pin(*ends["U2"]))
        for die, place in ends.items():
            x, y = on_the_interposer(die, *place)
            pads.append(json.dumps({"net": net, "component": die, "pad": pin(*place), "x": x, "y": y}))
    (folder / "ix_dense.chiplet").write_text(text)
    for die in CENTRES:
        (folder / f"{die}.pins.json").write_text(json.dumps(pin_list(die), indent=1) + "\n")
    (folder / "pads.json").write_text('{\n "note": "The 512 pads of the two dies on the interposer, in um, and the net of each.",\n "pads": [\n  '
                                      + ",\n  ".join(pads) + "\n ]\n}\n")


if __name__ == "__main__":
    write(Path(sys.argv[1]))
