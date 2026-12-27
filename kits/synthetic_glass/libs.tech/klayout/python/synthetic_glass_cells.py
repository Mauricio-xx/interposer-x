# SPDX-License-Identifier: Apache-2.0
"""The two pad cells of the synthetic glass kit, an invented process.

front_pad: the place of a solder bump. back_pad: the pad of a ball on BM2, four
small vias to BM1, the tapered hole through the glass and its landing on M1.
Every size comes from the kit's JSON files.
"""
import json
import math
from pathlib import Path

import klayout.db as db

ROOT = Path(__file__).resolve().parents[3]


class Kit:
    name, method = "synthetic_glass", "g_bump"
    die_metal, ball_metal = "M2", "BM2"        # where a bump and a ball stand
    pins = {"front_pad": "M2", "back_pad": "M1"}  # what the router sees of each cell

    def __init__(self, root=ROOT):
        read = lambda p: json.loads((Path(root) / p).read_text(encoding="utf-8"))
        self.routing_file = f"libs.tech/adk/routing/{self.name}.both_faces.routing_tech.json"
        self.tech = read(self.routing_file)
        self.front = read(f"libs.tech/adk/routing/{self.name}.front.routing_tech.json")
        self.extra = read(f"libs.tech/klayout/tech/drc/{self.name}_rules.json")
        self.bump = read("interconnect/manifest/interconnect_methods.json")["methods"][self.method]
        self.grid = self.tech["identity"]["manufacturing_grid_um"]
        self.layers = {l["emitter_name"]: (l["gds_layer"], l["gds_datatype"]) for l in self.tech["routing_layers"] + self.tech["vias"]}
        self.layers |= {n: tuple(map(int, g.split("/"))) for n, g in self.extra["layers"].items()}
        fab, cells, rules = self.bump["fab_params"], self.extra["cells"], self.extra["rules"]
        self.opening = fab["passiv_opening_um"]
        self.die_pad = self.opening + 2 * fab["tm2_enclosure_um"]
        self.ubm = self.opening + 2 * fab["ubm_enclosure_um"]
        self.pitch = self.bump["pitch_rules"]["IXN_pitch"]
        self.back_pad, self.ball_pitch, self.landing = cells["back_pad"], cells["ball_pitch"], cells["landing"]
        self.back_open, self.hole_back, self.step = rules["back_opening"], rules["hole_back"], cells["small_via_step"]
        cut = {v["emitter_name"]: v["min_cut_width_um"] for v in self.tech["vias"]}
        self.hole, self.small = cut["TGV"], cut["BV1"]

    def shapes(self, cell):
        """(layer, form, size, x, y) of a cell, from its origin."""
        s = self.step
        return {"front_pad": [("M2", "square", self.die_pad, 0, 0), ("FrontOpen", "round", self.opening, 0, 0), ("UBM", "round", self.ubm, 0, 0)],
                "back_pad": [("BM2", "round", self.back_pad, 0, 0), ("BackOpen", "round", self.back_open, 0, 0),
                             *[("BV1", "square", self.small, x, y) for x in (-s, s) for y in (-s, s)], ("BM1", "square", self.landing, 0, 0),
                             ("TGV", "round", self.hole, 0, 0), ("TGVBack", "round", self.hole_back, 0, 0), ("M1", "square", self.landing, 0, 0)]}[cell]

    def polygon(self, form, size, x=0.0, y=0.0):
        step = round(self.grid / self.tech["identity"]["dbu_um"])
        snap = lambda v: round(v / self.grid) * step
        if form == "square":
            return db.Polygon(db.Box(snap(x - size / 2), snap(y - size / 2), snap(x + size / 2), snap(y + size / 2)))
        return db.Polygon([db.Point(snap(x + size / 2 * math.cos(math.pi * i / 32)), snap(y + size / 2 * math.sin(math.pi * i / 32))) for i in range(64)])

    def fill(self, layout, cell, name, x=0.0, y=0.0):
        """The shapes of the cell called name, into a cell of the layout."""
        for layer, form, size, dx, dy in self.shapes(name):
            cell.shapes(layout.layer(*self.layers[layer])).insert(self.polygon(form, size, x + dx, y + dy).to_dtype(self.tech["identity"]["dbu_um"]))

    def lef(self, name):
        """The cell for the router: its pin alone, on a front metal. CLASS PAD,
        since the router's abutment test looks at no layer for a block."""
        size = next(s[2] for s in self.shapes(name) if s[0] == self.pins[name])
        return (f"MACRO {name}\n CLASS PAD ;\n ORIGIN 0 0 ;\n SIZE {size} BY {size} ;\n PIN PAD\n  DIRECTION INOUT ;\n  USE SIGNAL ;\n"
                f"  PORT\n   LAYER {self.pins[name]} ;\n   RECT 0 0 {size} {size} ;\n  END\n END PAD\nEND {name}\n"), size
