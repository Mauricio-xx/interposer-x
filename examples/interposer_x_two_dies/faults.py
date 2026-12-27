# SPDX-License-Identifier: Apache-2.0
"""One planted fault for each rule that this route can break: name -> a change of a `draw.Drawing`.

The names are those of the rules, of Interposer X's own deck or, from ASM on, of
the assembly checks. Each fault sits at an object of the route itself.
"""
import klayout.db as db

from draw import nm

STEP = 0.005


def longest(d, layer):
    return max((s for s in d.wires if s["layer"] == layer), key=lambda s: abs(s["x1"] - s["x0"]) + abs(s["y1"] - s["y0"]))


def thin(d, layer):
    longest(d, layer)["width"] -= 2 * STEP


def beside(d, layer, space):
    """A 10 um piece of wire beside the middle of the longest wire, `space` away, where nothing else of the metal is near."""
    s, w = longest(d, layer), d.kit.metals[layer]["min_width_um"]
    along_x = s["y0"] == s["y1"]
    a, b, c = (sorted((s["x0"], s["x1"])) + [s["y0"]]) if along_x else (sorted((s["y0"], s["y1"])) + [s["x0"]])
    near = s["width"] / 2 + space
    metal = d.region(layer)
    for k in range(5, 95):
        m = round(a + (b - a) * k / 100)
        for lo in (c + near, c - near - w):
            box = (m, lo, m + 10, lo + w) if along_x else (lo, m, lo + w, m + 10)
            free = metal.interacting(db.Region(db.Box(*(nm(v) for v in box)).enlarged(nm(5.0), nm(5.0))))
            if free.count() == 1:
                d.boxes.append((layer, *box))
                return
    raise SystemExit(f"no free place beside a {layer} wire")


def wide(d, layer):
    side = d.kit.metals[layer]["max_width_um"] + 1
    box = (1300.0, 60.0, 1300.0 + side, 60.0 + side)
    assert d.region(layer).interacting(db.Region(db.Box(*(nm(v) for v in box)).enlarged(10000, 10000))).is_empty(), "place not free"
    d.boxes.append((layer, *box))


def a_via(d, cut):
    return next(v for v in d.vias if v["cut"] == cut)


def cut_size(d, cut):
    v = a_via(d, cut)
    for k in ("half", "below", "above"):
        v[k] += 0.1


def cut_space(d, cut):
    """A second cut one step too near the first, with both landings around it."""
    v = a_via(d, cut)
    space = next(r for r in d.kit.vias.values() if r["emitter_name"] == cut)["min_cut_spacing_um"]
    dy = round(2 * v["half"] + space - STEP, 3)
    d.vias.append(dict(v, y=v["y"] + dy))
    for layer, h in ((v["pair"][0], v["below"]), (v["pair"][1], v["above"])):
        d.boxes.append((layer, v["x"] - h, v["y"] - h, v["x"] + h, v["y"] + dy + h))


def cut_enclosure(d, cut, side):
    """The cut moved 0.1 um to a side where the metal `side` (0 below, 1 above) ends; the other metal grows with it."""
    r = next(r for r in d.kit.vias.values() if r["emitter_name"] == cut)
    enc = (r["enclosure_bottom_um"], r["enclosure_top_um"])[side]
    for v in d.vias:
        if v["cut"] != cut:
            continue
        metal = d.region(v["pair"][side])
        for dx, dy in ((0.1, 0), (-0.1, 0), (0, 0.1), (0, -0.1)):
            x, y, h = round(v["x"] + dx, 3), round(v["y"] + dy, 3), v["half"] + enc
            if (db.Region(db.Box(*(nm(c) for c in (x - h, y - h, x + h, y + h)))) - metal).is_empty():
                continue
            other, o = v["pair"][1 - side], (v["above"], v["below"])[side]
            h = v["half"]
            d.boxes += [(v["cut"], x - h, y - h, x + h, y + h), (other, x - o, y - o, x + o, y + o),
                        (v["pair"][side], v["x"] - (h + enc), v["y"] - (h + enc), v["x"] + h + enc, v["y"] + h + enc),
                        (other, v["x"] - o, v["y"] - o, v["x"] + o, v["y"] + o)]
            d.vias.remove(v)
            return
    raise SystemExit("no via to move")


def close_bump(d):
    """A bump site 120 um below the lowest right one of U1, inside the die."""
    p = max((p for p in d.pads if p["x"] < 1200), key=lambda p: (p["x"], -p["y"]))
    d.pads.append(dict(p, y=p["y"] - 120))


def bond_pad(d):
    """A wire-bond pad, an opening on TM without bump metal, 150 um above U1."""
    x0, _, x1, y1 = d.dies["U1"]
    x, y, half = (x0 + x1) / 2, y1 + 150 + 35, 35.0
    for layer, e in (("PadOpen", 0.0), ("TM", d.kit.tm_enc)):
        d.boxes.append((layer, x - half - e, y - half - e, x + half + e, y + half + e))


def off_grid(d):
    """A piece of M3 in a free place, one corner off the 0.005 um grid."""
    d.boxes.append(("M3", 1300.002, 60.0, 1320.0, 62.0))


def short(d):
    """A piece of M3 from the longest M3 wire to the nearest M3 wire of another net."""
    s = longest(d, "M3")
    assert s["y0"] == s["y1"]
    mid = round((s["x0"] + s["x1"]) / 2)
    t = min((t for t in d.wires if t["layer"] == "M3" and t["net"] != s["net"] and t["y0"] == t["y1"]
             and min(t["x0"], t["x1"]) < mid < max(t["x0"], t["x1"])), key=lambda t: abs(t["y0"] - s["y0"]))
    d.boxes.append(("M3", mid - 0.75, min(s["y0"], t["y0"]), mid + 0.75, max(s["y0"], t["y0"])))


def via_without_metal(d):
    """A pad that has lost its TM, with a via and its lower landing left under it."""
    pad, via = d.pads[0], next(v for v in d.vias if v["cut"] == "TV")
    pad.update(tm=None)
    d.vias.append(dict(via, net=pad["net"], x=pad["x"], y=pad["y"], above=0.0))


FAULTS = {
    **{f"{m}.a": lambda d, m=m: thin(d, m) for m in ("M2", "M3", "TM")},
    **{f"{m}.b": lambda d, m=m: beside(d, m, d.kit.metals[m]["min_spacing_um"] - STEP) for m in ("M2", "M3", "TM")},
    **{f"{m}.c": lambda d, m=m: wide(d, m) for m in ("M2", "M3", "TM")},
    **{f"{c}.a": lambda d, c=c: cut_size(d, c) for c in ("V2", "TV")},
    **{f"{c}.b": lambda d, c=c: cut_space(d, c) for c in ("V2", "TV")},
    **{f"{c}.c": lambda d, c=c: cut_enclosure(d, c, 0) for c in ("V2", "TV")},
    **{f"{c}.d": lambda d, c=c: cut_enclosure(d, c, 1) for c in ("V2", "TV")},
    "PAD.a": lambda d: d.pads[0].update(tm=d.pads[0]["tm"] - 0.5),
    "PAD.b": lambda d: d.pads[0].update(open=False),
    "PAD.c": lambda d: d.pads[0].update(ubm=d.pads[0]["ubm"] + 0.5),
    "PAD.d": close_bump,
    "PAD.e": lambda d: d.pads[0].update(w=74.0, h=74.0),
    "PAD.f": lambda d: d.pads[0].update(w=74.0),
    "OUT.a": lambda d: d.boxes.append(("M3", 2790.0, 60.0, 2801.0, 62.0)),
    "OUT.b": lambda d: d.boxes.append(("Outline", 3000.0, 0.0, 3100.0, 100.0)),
    "GRID.a": off_grid,
    # faults of the assembly: a die outline moved or added, the wires and bumps stay as they are
    "ASM.a": lambda d: d.dies.update(extra=[1150.0, 700.0, 1350.0, 900.0]),
    "ASM.b": lambda d: d.dies["U2"].__setitem__(0, 1390.0),
    "ASM.e": lambda d: d.dies.update(extra=[100.0, 1505.0, 190.0, 1595.0]),
    "ASM.f": lambda d: d.dies["U1"].__setitem__(2, 1000.0),
    # and a pad added on the interposer
    "ASM.g": bond_pad,
    # faults of a net
    "no_metal": lambda d: d.pads[0].update(tm=None),
    "no_metal, via": via_without_metal,
    "open": lambda d: d.vias.__setitem__(0, dict(d.vias[0], half=0.0)),
    "short": short,
}
