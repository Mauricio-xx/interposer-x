# SPDX-License-Identifier: Apache-2.0
"""Follow the nets in the drawn layout with KLayout and compare them with the pads.json of the example.

    python read_nets.py <layout.gds> [<folder of the example>]

Each pad must stand on metal, the pads of a net, two or more, on one piece, and
no piece may hold pads of two nets. Exits 0 when so, 1 when not.
"""
import json
import sys
from pathlib import Path

import klayout.db as db

from draw import HERE, Kit


def read_nets(gds, pads=None, folder=HERE):
    kit = Kit()
    pads = pads or json.loads((folder / "pads.json").read_text())["pads"]
    layout = db.Layout()
    layout.read(str(gds))
    extractor = db.LayoutToNetlist(db.RecursiveShapeIterator(layout, layout.top_cell(), []))
    names = [*kit.metals, *(via["emitter_name"] for via in kit.vias.values())]
    region = {name: extractor.make_layer(layout.layer(*kit.layers[name]), name) for name in names}
    for shapes in region.values():
        extractor.connect(shapes)
    for (below, above), via in kit.vias.items():
        cut = region[via["emitter_name"]]
        extractor.connect(region[below], cut)
        extractor.connect(cut, region[above])
    extractor.extract_netlist()

    metal = db.Region(layout.top_cell().begin_shapes_rec(layout.layer(*kit.layers["TM"]))).merged()
    pieces, no_metal = {}, []  # pieces: net -> the piece of metal under each of its pads, or None
    for pad in pads:
        # KLayout also finds the net of a via that stands there without metal, so the metal is looked for first
        spot = db.Region(db.DBox(pad["x"], pad["y"], pad["x"], pad["y"]).enlarged(layout.dbu, layout.dbu).to_itype(layout.dbu))
        piece = extractor.probe_net(region["TM"], db.DPoint(pad["x"], pad["y"])) if metal.covering(spot).count() else None
        if piece is None:
            no_metal.append(f"{pad['component']} {pad['pad']}")
        pieces.setdefault(pad["net"], []).append(piece and piece.cluster_id)
    names = sorted(pieces)
    return {"nets": len(names), "no_metal": no_metal,
            "open": [n for n in names if len(pieces[n]) < 2 or None in pieces[n] or len(set(pieces[n])) > 1],
            "shorted": [[a, b] for i, a in enumerate(names) for b in names[i + 1:] if set(pieces[a]) & set(pieces[b]) - {None}]}


if __name__ == "__main__":
    found = read_nets(Path(sys.argv[1]), folder=Path(sys.argv[2]) if sys.argv[2:] else HERE)
    print(json.dumps(found))
    sys.exit(bool(found["no_metal"] or found["open"] or found["shorted"]))
