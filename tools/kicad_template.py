# SPDX-License-Identifier: Apache-2.0
"""Write the Interposer X KiCad template from the stack and the routing descriptor.

    python tools/kicad_template.py [--check]

The board's copper layers carry the process metal names (M1 on B.Cu up to TM
on F.Cu, as the descriptor's kicad_copper_layer says), its stackup is the
physical stack in mm, and the rules file holds each metal's minimum width and
space. With --check nothing is written and the exit status says whether the
committed files are the ones this script writes.
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STACK = ROOT / "libs.tech/interposer_x_stack.json"
DESCRIPTOR = ROOT / "libs.tech/adk/routing/interposer_x.routing_tech.json"
KICAD = ROOT / "libs.tech/kicad"
NAME = "interposer_x"
# KiCad layer ids of the copper layers, top to bottom.
COPPER_IDS = {"F.Cu": 0, "In1.Cu": 4, "In2.Cu": 6, "B.Cu": 2}
USER_LAYERS = """\t\t(5 "F.SilkS" user "F.Silkscreen")
\t\t(1 "F.Mask" user)
\t\t(17 "Dwgs.User" user "User.Drawings")
\t\t(19 "Cmts.User" user "User.Comments")
\t\t(25 "Edge.Cuts" user)
\t\t(27 "Margin" user)
\t\t(31 "F.CrtYd" user "F.Courtyard")
\t\t(35 "F.Fab" user)
"""
BOARD_UM = 2000.0


def _mm(um):
    return f"{um / 1000:.7g}"


def _copper():
    """(kicad layer, metal, zmin, zmax), top to bottom."""
    stack = json.loads(STACK.read_text())
    z = {m["name"]: (m["zmin_um"], m["zmax_um"]) for m in stack["beol"]["metals"]}
    layers = json.loads(DESCRIPTOR.read_text())["routing_layers"]
    rows = [(l["kicad_copper_layer"], l["emitter_name"], *z[l["emitter_name"]]) for l in layers]
    return stack, sorted(rows, key=lambda row: -row[2])


def board():
    stack, copper = _copper()
    dielectric = stack["beol"]["dielectric"]
    substrate = stack["substrate"]
    lines = ["(kicad_pcb", "\t(version 20241229)", '\t(generator "interposer_x_kicad_template")',
             "\t(general", f"\t\t(thickness {_mm(substrate['thickness_um'] + stack['beol']['attachment_surface_z_um'])})",
             "\t)", '\t(paper "A4")', "\t(layers"]
    lines += [f'\t\t({COPPER_IDS[kicad]} "{kicad}" signal "{metal}")' for kicad, metal, _, _ in copper]
    lines += [USER_LAYERS.rstrip("\n"), "\t)", "\t(setup", "\t\t(stackup"]
    # Each copper layer sits on the oxide down to the next metal's top, the
    # lowest one on the base oxide down to the substrate.
    tops_below = [row[3] for row in copper[1:]] + [0.0]
    for i, ((kicad, _, zmin, zmax), next_top) in enumerate(zip(copper, tops_below), 1):
        lines += [f'\t\t\t(layer "{kicad}"', '\t\t\t\t(type "copper")', f"\t\t\t\t(thickness {_mm(zmax - zmin)})", "\t\t\t)"]
        lines += [f'\t\t\t(layer "dielectric {i}"', '\t\t\t\t(type "prepreg")', f"\t\t\t\t(thickness {_mm(zmin - next_top)} locked)",
                  f'\t\t\t\t(material "{dielectric["material"]}")', f"\t\t\t\t(epsilon_r {dielectric['epsilon_r']:g})",
                  f"\t\t\t\t(loss_tangent {dielectric['loss_tangent']:g})", "\t\t\t)"]
    lines += [f'\t\t\t(layer "dielectric {len(copper) + 1}"', '\t\t\t\t(type "core")',
              f"\t\t\t\t(thickness {_mm(substrate['thickness_um'])} locked)", f'\t\t\t\t(material "{substrate["material"]}")',
              f"\t\t\t\t(epsilon_r {substrate['epsilon_r']:g})", f"\t\t\t\t(loss_tangent {substrate['loss_tangent']:g})", "\t\t\t)",
              "\t\t\t(copper_finish \"None\")", "\t\t\t(dielectric_constraints no)", "\t\t)",
              "\t\t(pad_to_mask_clearance 0)", "\t\t(allow_soldermask_bridges_in_footprints no)", "\t)",
              '\t(net 0 "")',
              f'\t(gr_rect (start 0 0) (end {_mm(BOARD_UM)} {_mm(BOARD_UM)}) (stroke (width 0.001) (type solid)) (fill no) (layer "Edge.Cuts"))',
              ")"]
    return "\n".join(lines) + "\n"


def rules():
    lines = ["(version 1)", f"# Interposer X (fictional process X): minimum width and space per metal, from {DESCRIPTOR.name}.", ""]
    for layer in json.loads(DESCRIPTOR.read_text())["routing_layers"]:
        kicad, metal = layer["kicad_copper_layer"], layer["emitter_name"]
        lines += [f'(rule "{metal} width"', f'\t(layer "{kicad}")',
                  f"\t(constraint track_width (min {_mm(layer['min_width_um'])}mm)))",
                  f'(rule "{metal} space"', f'\t(layer "{kicad}")',
                  f"\t(constraint clearance (min {_mm(layer['min_spacing_um'])}mm)))", ""]
    return "\n".join(lines)


def project():
    return json.dumps({"board": {"design_settings": {"defaults": {"board_outline_line_width": 0.001}}},
                       "meta": {"filename": f"{NAME}.kicad_pro", "version": 3}}, indent=2) + "\n"


FILES = {f"{NAME}.kicad_pcb": board, f"{NAME}.kicad_dru": rules, f"{NAME}.kicad_pro": project}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="compare, do not write")
    args = parser.parse_args(argv)
    stale = []
    for name, make in FILES.items():
        path, text = KICAD / name, make()
        if args.check:
            if not path.exists() or path.read_text() != text:
                stale.append(name)
        else:
            path.write_text(text)
    for name in stale:
        print(f"{name} is not what tools/kicad_template.py writes", file=sys.stderr)
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())
