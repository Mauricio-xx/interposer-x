# SPDX-License-Identifier: Apache-2.0
"""The two pad cells of the synthetic silicon kit with through vias, an invented process.

front_pad: the place of a copper pillar on M3. back_pad: the pad of a ball on BM1,
the through via above it and its landing on M1.
Every size comes from the kit's JSON files.
"""
import json
import math
from pathlib import Path

import klayout.db as db

ROOT = Path(__file__).resolve().parents[3]


class Kit:
    name, method = "synthetic_si_tsv", "v_pillar"
    die_metal, ball_metal = "M3", "BM1"          # where a pillar and a ball stand
    pins = {"front_pad": "M3", "back_pad": "M1"}  # what the router sees of each cell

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
        self.back_pad, self.ball_pitch, self.landing = cells["back_pad"], cells["ball_pitch"], 2 * cells["tsv_landing_half"]
        self.back_open = rules["back_opening"]
        self.tsv = next(v["min_cut_width_um"] for v in self.tech["vias"] if v["emitter_name"] == "TSV")

    def shapes(self, cell):
        """(layer, form, size, x, y) of a cell, from its origin."""
        return {"front_pad": [("M3", "square", self.die_pad, 0, 0), ("FrontOpen", "round", self.opening, 0, 0), ("UBM", "round", self.ubm, 0, 0)],
                "back_pad": [("BM1", "round", self.back_pad, 0, 0), ("BackOpen", "round", self.back_open, 0, 0),
                             ("TSV", "square", self.tsv, 0, 0), ("M1", "square", self.landing, 0, 0)]}[cell]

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
