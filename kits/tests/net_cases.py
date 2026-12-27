# SPDX-License-Identifier: Apache-2.0
"""Faults of the connections: name -> (how to draw it, the list of nets, what must be found)."""
import copy


def _common(nets, die_metal, ball_metal):
    swapped = copy.deepcopy(nets)
    swapped["n12"]["ball"], swapped["n34"]["ball"] = nets["n34"]["ball"], nets["n12"]["ball"]
    return {
        "nothing planted": (lambda d: None, nets, {"joined": 64}),
        "the metal of a bump taken away": (lambda d: d.take(die_metal, nets["n25"]["die"]), nets, {"joined": 63, "open": ["n25"], "no_metal": ["die of n25"]}),
        "the metal of a ball taken away": (lambda d: d.take(ball_metal, nets["n25"]["ball"]), nets, {"joined": 63, "open": ["n25"], "no_metal": ["ball of n25"]}),
        "the opening at a bump taken away": (lambda d: d.take("FrontOpen", nets["n25"]["die"]), nets, {"joined": 63, "open": ["n25"]}),
        "the UBM of a bump taken away": (lambda d: d.take("UBM", nets["n25"]["die"]), nets, {"joined": 63, "open": ["n25"]}),
        "the opening at a ball taken away": (lambda d: d.take("BackOpen", nets["n25"]["ball"]), nets, {"joined": 63, "open": ["n25"]}),
        # both pieces of metal now carry one end of each net
        "two balls swapped in the list": (lambda d: None, swapped, {"joined": 62, "open": ["n12", "n34"], "shorted": [["n12", "n34"], ["n12", "n34"]]}),
    }


def _bar(nets, metal):
    """A bar of metal from the ball of n00 to that of n01."""
    (x, y0), (_, y1) = nets["n00"]["ball"], nets["n01"]["ball"]
    return lambda d: d.box(metal, x - 5, y0, x + 5, y1), nets, {"joined": 64, "shorted": [["n00", "n01"]]}


def through_vias(nets):
    return {**_common(nets, "M3", "BM1"),
            "a through via taken away": (lambda d: d.take("TSV", nets["n25"]["ball"]), nets, {"joined": 63, "open": ["n25"]}),
            "a bar of M1 between two landings": _bar(nets, "M1")}


def glass(nets):
    return {**_common(nets, "M2", "BM2"),
            "a hole taken away": (lambda d: d.take("TGV", nets["n25"]["ball"]), nets, {"joined": 63, "open": ["n25"]}),
            "the small vias of a ball taken away": (lambda d: d.take("BV1", nets["n52"]["ball"], reach=12), nets, {"joined": 63, "open": ["n52"]}),
            "a bar of BM1 between two landings": _bar(nets, "BM1")}


def organic_layers(nets):
    return {**_common(nets, "M4", "M1"),
            "the vias of a ball taken away": (lambda d: d.take_touching("V1", "M1", nets["n25"]["ball"]), nets, {"joined": 63, "open": ["n25"]}),
            "a bar of M1 between two ball pads": _bar(nets, "M1")}


NET_CASES = {"synthetic_si_tsv": through_vias, "synthetic_glass": glass, "synthetic_rdl": organic_layers}
