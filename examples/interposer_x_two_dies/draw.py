# SPDX-License-Identifier: Apache-2.0
"""Draw a routed two-die example as a layout.

    python draw.py <out.gds> [<folder of the example>]

The folder is this one unless another is named. Writes <out.gds> with one cell TOP
and, beside it, <out>.boundaries.json with the outlines of the dies, which the
assembly checks read. Each die is an empty cell in its place: the checks ask for
the cell, and the dies themselves are not part of the example. No size is entered
here: the wires come from wires.json, the pads from pads.json, and cuts, landings,
openings and layer numbers from the files of Interposer X. Drawn are wires,
vias, one bump site for each pad and the outline. Not drawn: seal ring, labels
and wire-bond pads.
"""
import json
import sys
from pathlib import Path

import klayout.db as db
import yaml

HERE = Path(__file__).resolve().parent
INTERPOSER_X = HERE.parents[1]
DBU = 0.001
SOURCE_DIE = "pads"


def nm(um):
    v = round(um / DBU)
    assert abs(v * DBU - um) < 1e-7, f"{um} um is not on the database unit"
    return v


class Kit:
    def __init__(self, ix=INTERPOSER_X):
        tech = json.loads((ix / "libs.tech/adk/routing/interposer_x.routing_tech.json").read_text())
        name = {m["abstract_name"]: m["emitter_name"] for m in tech["routing_layers"]}
        self.metals = {m["emitter_name"]: m for m in tech["routing_layers"]}
        self.vias = {tuple(name[c] for c in v["connects"]): v for v in tech["vias"]}
        fab = json.loads((ix / "manifest/interconnect_methods.json").read_text())["methods"]["x_sbump"]["fab_params"]
        self.opening, self.tm_enc, self.ubm_enc = fab["passiv_opening_um"], fab["tm2_enclosure_um"], fab["ubm_enclosure_um"]
        self.layers = {}
        for line in (ix / "libs.tech/klayout/tech/interposer_x_layers.txt").read_text().splitlines():
            f = line.split("#")[0].split()
            if len(f) == 4 and f[1] == "drawing":
                self.layers[f[0]] = (int(f[2]), int(f[3]))


class Drawing:
    def __init__(self, kit, folder=HERE):
        self.kit = kit
        system = yaml.safe_load(next(folder.glob("*.chiplet")).read_text())
        pads = json.loads((folder / "pads.json").read_text())["pads"]
        wires = json.loads((folder / "wires.json").read_text())
        self.wires = [dict(s, net=n["name"]) for n in wires["nets"] for s in n["segments"]]
        self.vias = []
        for n in wires["nets"]:
            for v in n["vias"]:
                pair = tuple(v["between"])
                r = kit.vias[pair]
                h = r["min_cut_width_um"] / 2
                self.vias.append(dict(net=n["name"], pair=pair, cut=r["emitter_name"], x=v["x"], y=v["y"], half=h,
                                      below=h + r["enclosure_bottom_um"], above=h + r["enclosure_top_um"]))
        self.pads = [dict(net=b["net"], x=b["x"], y=b["y"], w=kit.opening, h=kit.opening, tm=kit.tm_enc, ubm=kit.ubm_enc,
                          open=True) for b in pads]
        self.boxes = []  # (layer, x0, y0, x1, y1)
        self.dies = {}
        for c in system["components"]:
            p, d = c["position"], c["dimensions"]
            box = [p["x"] - d["width"] / 2, p["y"] - d["height"] / 2, p["x"] + d["width"] / 2, p["y"] + d["height"] / 2]
            if c["type"] == "interposer":
                self.boxes.append(("Outline", *box))
            else:
                self.dies[c["id"]] = box

    def shapes(self):
        """(layer name, box in database units) of everything drawn. The routes hold only straight wires along x or y."""
        for s in self.wires:
            x0, x1 = sorted((s["x0"], s["x1"]))
            y0, y1 = sorted((s["y0"], s["y1"]))
            assert x0 == x1 or y0 == y1, f"slanted wire {s}"
            h = s["width"] / 2
            yield s["layer"], (x0 - h, y0 - h, x1 + h, y1 + h)
        for v in self.vias:
            for layer, h in ((v["cut"], v["half"]), (v["pair"][0], v["below"]), (v["pair"][1], v["above"])):
                if h:
                    yield layer, (v["x"] - h, v["y"] - h, v["x"] + h, v["y"] + h)
        for p in self.pads:
            def around(e):
                return (p["x"] - p["w"] / 2 - e, p["y"] - p["h"] / 2 - e, p["x"] + p["w"] / 2 + e, p["y"] + p["h"] / 2 + e)
            if p["tm"] is not None:
                yield "TM", around(p["tm"])
            if p["ubm"] is not None:
                yield "UBM", around(p["ubm"])
            if p["open"]:
                yield "PadOpen", around(0)
        for layer, *b in self.boxes:
            yield layer, tuple(b)

    def region(self, layer):
        r = db.Region()
        for name, b in self.shapes():
            if name == layer:
                r.insert(db.Box(*(nm(v) for v in b)))
        return r.merged()

    def write(self, gds):
        layout = db.Layout()
        layout.dbu = DBU
        top = layout.create_cell("TOP")
        for name, b in self.shapes():
            top.shapes(layout.layer(*self.kit.layers[name])).insert(db.Box(*(nm(v) for v in b)))
        for die, (x0, y0, _, _) in self.dies.items():
            cell = layout.create_cell(f"{die}_{SOURCE_DIE}")  # the name the assembly checks look for
            top.insert(db.DCellInstArray(cell, db.DTrans(x0, y0)))
        options = db.SaveLayoutOptions()
        options.gds2_write_timestamps = False  # the same drawing gives the same bytes
        layout.write(str(gds), options)
        doc = {"schema": "adk-boundary-manifest", "version": "1.0.0", "dbu_um": DBU, "top_cell": "TOP", "boundaries": [
            {"instance": i, "source_die": SOURCE_DIE, "polygon_dbu": [[nm(x), nm(y)] for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]}
            for i, (x0, y0, x1, y1) in self.dies.items()]}
        gds.with_suffix(".boundaries.json").write_text(json.dumps(doc, indent=1) + "\n")


if __name__ == "__main__":
    Drawing(Kit(), *map(Path, sys.argv[2:3])).write(Path(sys.argv[1]))
