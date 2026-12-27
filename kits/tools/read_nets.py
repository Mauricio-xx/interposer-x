# SPDX-License-Identifier: Apache-2.0
"""Follow the nets in a layout with KLayout and compare them with a list.

The layout holds no net names. Each net of the list has two places, a bump at a
die and a ball; both must stand on one piece of metal, and no piece may join
two nets. Through vias and holes are followed like any other via, so this is
the check that goes from the die to the ball.
"""
from collections import defaultdict

import klayout.db as db


def read_nets(kit, gds, nets):
    layout = db.Layout()
    layout.read(str(gds))
    extractor = db.LayoutToNetlist(db.RecursiveShapeIterator(layout, layout.top_cell(), []))
    region = {}
    for entry in kit.tech["routing_layers"] + kit.tech["vias"]:
        name = entry["emitter_name"]
        region[name] = extractor.make_layer(layout.layer(*kit.layers[name]), name)
        extractor.connect(region[name])
    emitter = {metal["abstract_name"]: metal["emitter_name"] for metal in kit.tech["routing_layers"]}
    for via in kit.tech["vias"]:
        for metal in via["connects"]:
            extractor.connect(region[via["emitter_name"]], region[emitter[metal]])
    extractor.extract_netlist()

    ends_on = defaultdict(set)  # piece of metal -> the ends that stand on it
    no_metal = []
    for net, place in nets.items():
        for end, metal in (("die", kit.die_metal), ("ball", kit.ball_metal)):
            piece = extractor.probe_net(region[metal], db.DPoint(*place[end]))
            if piece is None:
                no_metal.append(f"{end} of {net}")
            else:
                ends_on[(piece.circuit().name, piece.cluster_id)].add((net, end))
    joined = {net for ends in ends_on.values() for net in nets if {(net, "die"), (net, "ball")} <= ends}
    shorted = sorted(sorted({net for net, _ in ends}) for ends in ends_on.values() if len({net for net, _ in ends}) > 1)
    return {"joined": len(joined), "open": sorted(set(nets) - joined), "shorted": shorted, "no_metal": no_metal}
