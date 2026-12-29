# SPDX-License-Identifier: Apache-2.0
"""Write the KiCad template of a kit from the stack and the routing descriptor its manifest names.

    python tools/kicad_template.py [--kit FOLDER] [--check]

The kit is Interposer X unless --kit names the folder of another one. The board's
copper layers carry the process metal names (the lowest on B.Cu up to the top one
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


def _copper_id(kicad):
    """The number KiCad gives a copper layer: F.Cu 0, B.Cu 2, In1.Cu 4, In2.Cu 6 and so on."""
    return {"F.Cu": 0, "B.Cu": 2}.get(kicad) if not kicad.startswith("In") else 2 * int(kicad[2:-3]) + 2


class Kit:
    """What the template takes from the kit in ``folder``."""

    def __init__(self, folder):
        manifest = json.loads((folder / "libs.tech/adk/technology.json").read_text())
        routing = manifest["routing"]
        self.name, self.title = manifest["id"], manifest["description"].split(",")[0]
        self.descriptor = folder / routing["variants"][routing["default_variant"]]["path"]
        self.stack = json.loads((folder / manifest["stack"]["path"]).read_text())
        self.metals = json.loads(self.descriptor.read_text())["routing_layers"]


def _copper(kit):
    """(kicad layer, metal, zmin, zmax), top to bottom."""
    stack = kit.stack
    z = {m["name"]: (m["zmin_um"], m["zmax_um"]) for m in stack["beol"]["metals"]}
    rows = [(l["kicad_copper_layer"], l["emitter_name"], *z[l["emitter_name"]]) for l in kit.metals]
    return sorted(rows, key=lambda row: -row[2])


def board(kit):
    stack, copper = kit.stack, _copper(kit)
    dielectric = stack["beol"]["dielectric"]
    substrate = stack["substrate"]
    lines = ["(kicad_pcb", "\t(version 20241229)", f'\t(generator "{kit.name}_kicad_template")',
             "\t(general", f"\t\t(thickness {_mm(substrate['thickness_um'] + stack['beol']['attachment_surface_z_um'])})",
             "\t)", '\t(paper "A4")', "\t(layers"]
    lines += [f'\t\t({_copper_id(kicad)} "{kicad}" signal "{metal}")' for kicad, metal, _, _ in copper]
    lines += [USER_LAYERS.rstrip("\n"), "\t)", "\t(setup", "\t\t(stackup"]
    # Each copper layer sits on the dielectric down to the next metal's top, the
    # lowest one on what is left down to the substrate.
    tops_below = [row[3] for row in copper[1:]] + [0.0]
    for i, ((kicad, _, zmin, zmax), next_top) in enumerate(zip(copper, tops_below), 1):
        lines += [f'\t\t\t(layer "{kicad}"', '\t\t\t\t(type "copper")', f"\t\t\t\t(thickness {_mm(zmax - zmin)})", "\t\t\t)"]
        if zmin == next_top:
            continue  # the lowest metal may lie on the substrate itself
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


def rules(kit):
    lines = ["(version 1)", f"# {kit.title}: minimum width and space per metal, from {kit.descriptor.name}.", ""]
    for layer in kit.metals:
        kicad, metal = layer["kicad_copper_layer"], layer["emitter_name"]
        lines += [f'(rule "{metal} width"', f'\t(layer "{kicad}")',
                  f"\t(constraint track_width (min {_mm(layer['min_width_um'])}mm)))",
                  f'(rule "{metal} space"', f'\t(layer "{kicad}")',
                  f"\t(constraint clearance (min {_mm(layer['min_spacing_um'])}mm)))", ""]
    return "\n".join(lines)


def project(kit):
    return json.dumps({"board": {"design_settings": {"defaults": {"board_outline_line_width": 0.001}}},
                       "meta": {"filename": f"{kit.name}.kicad_pro", "version": 3}}, indent=2) + "\n"


FILES = {"kicad_pcb": board, "kicad_dru": rules, "kicad_pro": project}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--kit", type=Path, default=ROOT, help="folder of the kit (default: Interposer X)")
    parser.add_argument("--check", action="store_true", help="compare, do not write")
    args = parser.parse_args(argv)
    kit, folder, stale = Kit(args.kit), args.kit / "libs.tech/kicad", []
    folder.mkdir(exist_ok=True)
    for suffix, make in FILES.items():
        name = f"{kit.name}.{suffix}"
        path, text = folder / name, make(kit)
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
