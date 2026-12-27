# SPDX-License-Identifier: Apache-2.0
"""Test layouts for the Interposer X DRC deck, drawn with klayout.db.

`clean()` draws one of everything the process has, each at its rule values, so
the deck reports nothing on it. Each bad case adds one shape group to it that
breaks one rule. All coordinates are in um.
"""

import json
from pathlib import Path
from typing import NamedTuple

import klayout.db as db

ROOT = Path(__file__).resolve().parents[1]
DESCRIPTOR = ROOT / "libs.tech/adk/routing/interposer_x.routing_tech.json"
REGISTRY = ROOT / "interconnect/manifest/interconnect_methods.json"
RULE_VALUES = ROOT / "libs.tech/klayout/tech/drc/rule_decks/x_sbump_rules.json"

LAYERS = {
    "M1": (110, 0), "V1": (111, 0), "M2": (112, 0), "V2": (113, 0), "M3": (114, 0),
    "TV": (115, 0), "TM": (116, 0), "PadOpen": (120, 0), "UBM": (121, 0),
    "Outline": (122, 0), "SealRing": (123, 0), "M1.pin": (110, 2),
}


class Metal(NamedTuple):
    width: float
    space: float
    max_width: float


class Via(NamedTuple):
    size: float
    space: float
    below: str
    enc_below: float
    above: str
    enc_above: float


def _rules():
    """Metal and via rules, read from the routing descriptor, their one source."""
    descriptor = json.loads(DESCRIPTOR.read_text(encoding="utf-8"))
    names = {layer["abstract_name"]: layer["emitter_name"] for layer in descriptor["routing_layers"]}
    metals = {layer["emitter_name"]: Metal(layer["min_width_um"], layer["min_spacing_um"], layer["max_width_um"])
              for layer in descriptor["routing_layers"]}
    vias = {via["emitter_name"]: Via(via["min_cut_width_um"], via["min_cut_spacing_um"],
                                     names[via["connects"][0]], via["enclosure_bottom_um"],
                                     names[via["connects"][1]], via["enclosure_top_um"])
            for via in descriptor["vias"]}
    return metals, vias


def _bump():
    """The x_sbump site and pitch, read from the interconnect method registry."""
    method = json.loads(REGISTRY.read_text(encoding="utf-8"))["methods"]["x_sbump"]
    params = method["fab_params"]
    return (params["passiv_opening_um"], params["tm2_enclosure_um"], params["ubm_enclosure_um"],
            method["pitch_rules"]["IXN_pitch"])


METALS, VIAS = _rules()

OUTLINE = (0.0, 0.0, 2000.0, 2000.0)
# Bump site: opening, TM enclosure, UBM enclosure, pitch. TM encloses every
# PadOpen opening by the same amount, bump site or wire-bond pad (PAD.a).
BUMP_OPENING, TM_ENCLOSURE, BUMP_UBM, BUMP_PITCH = _bump()
# Bump site to seal ring, edge to edge, from the rule values file, its one source.
BUMP_SEAL_SPACE = json.loads(RULE_VALUES.read_text(encoding="utf-8"))["rules"]["Xbump_d"]
# Wire-bond pad: the 70 um opening of the bondpad cell's default 90 um pad.
BOND_OPENING = 70.0


class Drawing:
    """A one-cell layout at the process database unit."""

    def __init__(self):
        self.layout = db.Layout()
        self.layout.dbu = 0.001
        self.top = self.layout.create_cell("TOP")

    def box(self, layer, x0, y0, x1, y1):
        index = self.layout.layer(*LAYERS[layer])
        self.top.shapes(index).insert(db.DBox(x0, y0, x1, y1))

    def square(self, layer, cx, cy, size):
        self.box(layer, cx - size / 2, cy - size / 2, cx + size / 2, cy + size / 2)

    def write(self, path):
        self.layout.write(str(path))
        return path


def via(drawing, name, x, y, cut_h=None, gap=None, enc_below=None, enc_above=None):
    """A cut with its lower left at (x, y) and its two metals. With `gap`, a
    second cut sits that far above the first, in the same metals. An enclosure
    given here replaces the rule value on the left side only; each metal stays
    at least its minimum width."""
    size, _, below, rule_below, above, rule_above = VIAS[name]
    h = cut_h or size
    drawing.box(name, x, y, x + size, y + h)
    top = y + h
    if gap is not None:
        drawing.box(name, x, top + gap, x + size, top + gap + size)
        top += gap + size
    for metal, rule, left in ((below, rule_below, enc_below), (above, rule_above, enc_above)):
        min_width = METALS[metal].width
        x0 = x - (rule if left is None else left)
        x1 = max(x + size + rule, x0 + min_width)
        grow = max(rule, (min_width - (top - y)) / 2)
        drawing.box(metal, x0, y - grow, x1, top + grow)


def bump_site(drawing, cx, cy, tm=TM_ENCLOSURE, ubm=BUMP_UBM, opening=BUMP_OPENING,
              with_ubm=True, with_opening=True):
    drawing.square("TM", cx, cy, opening + 2 * tm)
    if with_opening:
        drawing.square("PadOpen", cx, cy, opening)
    if with_ubm:
        drawing.square("UBM", cx, cy, opening + 2 * ubm)


# x of the inner edge of the clean layout's left seal ring side.
SEAL_INNER_EDGE = 20.0


def clean():
    d = Drawing()
    d.box("Outline", *OUTLINE)
    d.box("SealRing", 10, 10, 1990, 20)
    d.box("SealRing", 10, 1980, 1990, 1990)
    d.box("SealRing", 10, 20, 20, 1980)
    d.box("SealRing", 1980, 20, 1990, 1980)
    for row, (metal, (width, space, max_width)) in enumerate(METALS.items()):
        y = 100 + 100 * row
        d.box(metal, 100, y, 400, y + width)
        d.box(metal, 100, y + width + space, 400, y + 2 * width + space)
        d.box(metal, 500, y, 500 + max_width, y + max_width)
    for column, name in enumerate(VIAS):
        via(d, name, 1000 + 50 * column, 100)
        via(d, name, 1000 + 50 * column, 200, gap=VIAS[name].space)
    bump_site(d, 1000, 1000)
    bump_site(d, 1000 + BUMP_PITCH, 1000)
    # A bump site exactly the seal-ring space from the ring's inner edge.
    bump_site(d, SEAL_INNER_EDGE + BUMP_SEAL_SPACE + BUMP_OPENING / 2, 1800)
    d.square("TM", 1500, 1000, BOND_OPENING + 2 * TM_ENCLOSURE)
    d.square("PadOpen", 1500, 1000, BOND_OPENING)
    d.square("M1.pin", 150, 150, 1.0)
    return d


def _metal_cases():
    for metal, (width, space, max_width) in METALS.items():
        yield f"{metal}.a", lambda d, m=metal, w=width: d.box(m, 100, 1500, 120, 1500 + w / 2)
        yield f"{metal}.b", lambda d, m=metal, w=width, s=space: (
            d.box(m, 100, 1500, 120, 1500 + w), d.box(m, 100, 1500 + w + s / 2, 120, 1500 + 2 * w + s / 2))
        yield f"{metal}.c", lambda d, m=metal, mw=max_width: d.box(m, 100, 1500, 100 + 1.5 * mw, 1500 + 1.5 * mw)


def _pad_cases():
    yield "PAD.a", lambda d: bump_site(d, 1000, 1500, tm=BUMP_UBM)
    yield "PAD.b", lambda d: bump_site(d, 1000, 1500, with_opening=False)
    yield "PAD.c", lambda d: bump_site(d, 1000, 1500, ubm=BUMP_UBM / 2)
    yield "PAD.c", lambda d: bump_site(d, 1000, 1500, ubm=2 * BUMP_UBM)
    yield "PAD.d", lambda d: (bump_site(d, 1000, 1500), bump_site(d, 1000 + 0.8 * BUMP_PITCH, 1500))
    yield "PAD.e", lambda d: bump_site(d, 1000, 1500, opening=0.8 * BUMP_OPENING)
    yield "PAD.f", lambda d: (d.box("TM", 1400, 1500, 1400 + BOND_OPENING + 2 * TM_ENCLOSURE, 1560),
                              d.box("PadOpen", 1400 + TM_ENCLOSURE, 1500 + TM_ENCLOSURE,
                                    1400 + TM_ENCLOSURE + BOND_OPENING, 1560 - TM_ENCLOSURE))
    # Just inside the seal-ring space, and straddling the ring's inner edge.
    yield "PAD.g", lambda d: bump_site(d, SEAL_INNER_EDGE + BUMP_SEAL_SPACE - 0.01 + BUMP_OPENING / 2, 1500)
    yield "PAD.g", lambda d: bump_site(d, SEAL_INNER_EDGE - 2.5 + BUMP_OPENING / 2, 1500)


def _other_cases():
    yield "OUT.a", lambda d: d.box("M1", 1990, 1500, 2010, 1502)
    yield "OUT.b", lambda d: d.box("Outline", 3000, 0, 3100, 100)
    yield "OUT.a", lambda d: d.box("M1.pin", 1990, 1500, 2010, 1502)
    yield "GRID.a", lambda d: d.box("M1", 100.002, 1500, 120, 1502)
    yield "GRID.a", lambda d: d.box("M1.pin", 100.002, 1500, 120, 1502)


def bad_cases():
    """(rule id, function adding the violation to a clean drawing)."""
    cases = list(_metal_cases())
    for name, (size, space, *_rest) in VIAS.items():
        cases += [
            (f"{name}.a", lambda d, n=name, s=size: via(d, n, 100, 1500, cut_h=1.5 * s)),
            (f"{name}.b", lambda d, n=name, sp=space: via(d, n, 100, 1500, gap=sp / 2)),
            (f"{name}.c", lambda d, n=name: via(d, n, 100, 1500, enc_below=0.1)),
            (f"{name}.d", lambda d, n=name: via(d, n, 100, 1500, enc_above=0.1)),
        ]
    return cases + list(_pad_cases()) + list(_other_cases())
