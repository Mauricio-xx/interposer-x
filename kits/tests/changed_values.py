# SPDX-License-Identifier: Apache-2.0
"""One change for every rule value of a kit: name -> (rule, file, place in the file, new value).

Each new value is just past what the example holds, so the example then breaks
that rule. If it did not, the deck would not take the value from the file.
"""
import klayout.db as db

METHODS = "interconnect/manifest/interconnect_methods.json"
MORE_THAN_ANY_PAD = 120.0  # an enclosure no metal of the examples gives
STEPS = (4, 6, 8, 10, 15, 20, 25, 30, 40, 60, 100, 200, 400, 700)

# rules that only one kit has, by their key in its rule file
RULE_OF = {"back_opening": "BP.b", "back_opening_enclosure": "BP.a", "back_opening_space": "BP.c", "metal_to_edge": "EDGE.a",
           "tsv_keepout": "TSV.e", "hole_back": "TGV.e", "hole_step": "TGV.f", "hole_to_edge": "TGV.g"}


def _least_space(region):
    """A whole number of um just over the least space between two shapes."""
    for step in STEPS:
        if region.space_check(step * 1000 + 1000, False, db.Region.Euclidian).count():
            return step + 1.0
    raise AssertionError("no two shapes within the largest step")


def _narrowest(region):
    return min(min(p.bbox().width(), p.bbox().height()) for p in region.each()) / 1000


def _to_edge(regions, size):
    """The least distance of any shape to the edge of the square carrier."""
    boxes = [region.bbox() for region in regions]
    edge = round(size * 1000)
    return min(min(b.left, b.bottom, edge - b.right, edge - b.top) for b in boxes) / 1000


def changed_values(kit, drawing, example):
    routing = kit.routing_file
    rules_file = f"libs.tech/klayout/tech/drc/{kit.name}_rules.json"
    region = {name: drawing.region(name).merged() for name in kit.layers}
    routed = {metal["emitter_name"] for metal in kit.front["routing_layers"]}
    changes = {}
    for i, metal in enumerate(kit.tech["routing_layers"]):
        n = metal["emitter_name"]
        width = metal["min_width_um"] if n in routed else _narrowest(region[n])  # the router uses the least width
        changes[f"{n} width"] = (f"{n}.a", routing, ["routing_layers", i, "min_width_um"], width + 1)
        changes[f"{n} space"] = (f"{n}.b", routing, ["routing_layers", i, "min_spacing_um"], _least_space(region[n]))
    for i, via in enumerate(kit.tech["vias"]):
        n = via["emitter_name"]
        for key, rule, value in (("min_cut_width_um", "a", via["min_cut_width_um"] + 1), ("min_cut_spacing_um", "b", _least_space(region[n])),
                                 ("enclosure_bottom_um", "c", MORE_THAN_ANY_PAD), ("enclosure_top_um", "d", MORE_THAN_ANY_PAD)):
            changes[f"{n} {key}"] = (f"{n}.{rule}", routing, ["vias", i, key], value)

    past = {"metal_to_edge": lambda: _to_edge([region[m["emitter_name"]] for m in kit.tech["routing_layers"]], example["size"]) + 1,
            "hole_to_edge": lambda: _to_edge([region["TGV"]], example["size"]) + 1,
            "tsv_keepout": lambda: 200.0}
    for key, value in kit.extra["rules"].items():
        if key != "round_allowance":  # what a round shape of 64 corners loses, not a rule
            changes[key] = (RULE_OF[key], rules_file, ["rules", key], past.get(key, lambda: value + 1)())
    for group, key, rule in (("fab_params", "tm2_enclosure_um", "PAD.a"), ("fab_params", "ubm_enclosure_um", "PAD.b"),
                             ("fab_params", "passiv_opening_um", "PAD.e"), ("pitch_rules", "IXN_spacing", "PAD.c")):
        changes[key] = (rule, METHODS, ["methods", kit.method, group, key], kit.bump[group][key] + 1)
    changes["body_diameter_um"] = ("PAD.d", METHODS, ["methods", kit.method, "body_diameter_um"], kit.bump["body_diameter_um"] + 1)
    changes["manufacturing_grid_um"] = ("GRID.a", routing, ["identity", "manufacturing_grid_um"], 0.05)
    return changes
