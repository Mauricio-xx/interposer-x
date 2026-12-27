# SPDX-License-Identifier: Apache-2.0
"""The example of a kit as input for OpenROAD: LEF files, a DEF file and a Tcl script.

Widths, spaces, vias and pads come from the kit's files, the places from its
example/nets.json. The router sees the front metals and, of a ball, only the
landing it has to reach; what lies below belongs to the pad cell.
"""

HEAD = 'VERSION 5.8 ;\nBUSBITCHARS "[]" ;\nDIVIDERCHAR "/" ;\n'

SCRIPT = """read_lef tech.lef
read_lef pads.lef
read_def example.def
make_tracks
set_routing_layers -signal {lowest}-{highest}
global_route -allow_congestion

proc named {{file}} {{
  set f [open $file]
  set n [regexp -all {{violation type}} [read $f]]
  close $f
  return $n
}}
proc route_and_check {{}} {{
  detailed_route -output_drc left.rpt -droute_end_iter 64 -verbose 1
  ::drt::check_drc -output_file check.rpt
  return "[named left.rpt] violations left, [named check.rpt] named by its own check"
}}

set result [route_and_check]
puts "ROUTER: $result"
if {{[named left.rpt] == 0 && [named check.rpt] > 0}} {{
  puts "ROUTER, second pass: [route_and_check]"
}}
write_def routed.def
exit
"""


def _square(half):
    return f"RECT {-half} {-half} {half} {half} ;"


def tech_lef(kit):
    tech = kit.front
    name = {metal["abstract_name"]: metal["emitter_name"] for metal in tech["routing_layers"]}
    lines = ["UNITS DATABASE MICRONS 1000 ; END UNITS", f"MANUFACTURINGGRID {kit.grid} ;"]
    for i, metal in enumerate(tech["routing_layers"]):
        n = metal["emitter_name"]
        lines.append(f"LAYER {n} TYPE ROUTING ; DIRECTION {metal['preferred_direction']} ; WIDTH {metal['min_width_um']} ; "
                     f"SPACING {metal['min_spacing_um']} ; PITCH {metal['pitch_um']} ; END {n}")
        if i < len(tech["vias"]):
            via = tech["vias"][i]
            n = via["emitter_name"]
            lines.append(f"LAYER {n} TYPE CUT ; WIDTH {via['min_cut_width_um']} ; SPACING {via['min_cut_spacing_um']} ; END {n}")
    for via in tech["vias"]:
        n, half = via["emitter_name"], via["min_cut_width_um"] / 2
        below, above = (name[metal] for metal in via["connects"])
        lines.append(f"VIA {n}_C DEFAULT LAYER {below} ; {_square(half + via['enclosure_bottom_um'])} LAYER {n} ; {_square(half)} "
                     f"LAYER {above} ; {_square(half + via['enclosure_top_um'])} END {n}_C")
    return HEAD + "\n".join(lines) + "\nEND LIBRARY\n"


def pads_lef(kit):
    return HEAD + "".join(kit.lef(cell)[0] for cell in ("front_pad", "back_pad")) + "END LIBRARY\n"


def example_def(kit, example):
    dbu = lambda um: round(um * 1000)
    side = {cell: kit.lef(cell)[1] for cell in ("front_pad", "back_pad")}
    components, nets = [], []
    for net, place in example["nets"].items():
        for end, cell in (("die", "front_pad"), ("ball", "back_pad")):
            x, y = (dbu(v - side[cell] / 2) for v in place[end])
            components.append(f" - {end}_{net} {cell} + FIXED ( {x} {y} ) N ;")
        nets.append(f" - {net} ( die_{net} PAD ) ( ball_{net} PAD ) + USE SIGNAL ;")
    size = dbu(example["size"])
    return HEAD + "\n".join([
        "DESIGN example ;", "UNITS DISTANCE MICRONS 1000 ;", f"DIEAREA ( 0 0 ) ( {size} {size} ) ;",
        f"COMPONENTS {len(components)} ;", *components, "END COMPONENTS",
        f"NETS {len(nets)} ;", *nets, "END NETS", "END DESIGN", ""])


def script(kit):
    name = {metal["abstract_name"]: metal["emitter_name"] for metal in kit.front["routing_layers"]}
    use = kit.front["routability"]
    return SCRIPT.format(lowest=name[use["min_routing_layer"]], highest=name[use["max_routing_layer"]])


def write(kit, example, folder):
    (folder / "tech.lef").write_text(tech_lef(kit))
    (folder / "pads.lef").write_text(pads_lef(kit))
    (folder / "example.def").write_text(example_def(kit, example))
    (folder / "route.tcl").write_text(script(kit))
