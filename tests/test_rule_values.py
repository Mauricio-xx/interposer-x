# SPDX-License-Identifier: Apache-2.0
"""Each rule value is written in several places, and every place says the same.

The routing descriptor owns the metal and via rules, the interconnect method
registry the bump, the stack file the films and em_limits.json the current
limits. The DRC deck rows, the test layouts and the tables of
docs/technology.md are checked against them here, so loosening a rule in one
place alone fails a test.
"""

import json

import layouts
import sources
from conftest import ROOT


def _json(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def _method():
    return _json("interconnect/manifest/interconnect_methods.json")["methods"]["x_sbump"]


def test_the_deck_metal_rows_are_the_descriptors():
    assert sources.deck_metal_rows() == {name: tuple(metal) for name, metal in layouts.METALS.items()}


def test_the_deck_via_rows_are_the_descriptors():
    assert sources.deck_via_rows() == {name: tuple(via) for name, via in layouts.VIAS.items()}


def test_the_doc_routing_table_is_the_descriptors():
    table = sources.doc_table("Layer")
    descriptor = _json("libs.tech/adk/routing/interposer_x.routing_tech.json")
    assert {name: [sources.numbers(cell)[0] for cell in cells] for name, cells in table.items()} == {
        layer["emitter_name"]: [layer["min_width_um"], layer["min_spacing_um"], layer["max_width_um"],
                                layer["resistance_ohm_per_sq"]]
        for layer in descriptor["routing_layers"]}
    for layer in descriptor["routing_layers"]:
        assert layer["pitch_um"] == layer["min_width_um"] + layer["min_spacing_um"], layer["emitter_name"]


def test_the_doc_via_table_is_the_descriptors():
    table = sources.doc_table("Via")
    descriptor = _json("libs.tech/adk/routing/interposer_x.routing_tech.json")
    assert {name: [n for cell in cells for n in sources.numbers(cell)] for name, cells in table.items()} == {
        via["emitter_name"]: [via["min_cut_width_um"], via["min_cut_width_um"], via["min_cut_spacing_um"],
                              via["enclosure_bottom_um"], via["enclosure_top_um"], via["resistance_ohm_per_cut"]]
        for via in descriptor["vias"]}


def test_the_doc_current_limits_are_the_em_limits():
    table = sources.doc_table("Layer or via")
    limits = _json("libs.tech/adk/em_limits.json")
    expected = {name: limit["j_max_ma_per_um"] for name, limit in limits["layers"].items()}
    expected |= {name: limit["i_max_ma_per_cut"] for name, limit in limits["vias"].items()}
    assert {name: sources.numbers(cells[0])[0] for name, cells in table.items()} == expected


def test_the_doc_stack_table_is_the_stack():
    table = {name: sources.numbers(cells[1]) + sources.numbers(cells[2]) + sources.numbers(cells[3])
             for name, cells in sources.doc_table("Film").items()}
    stack = _json("libs.tech/interposer_x_stack.json")
    beol = stack["beol"]
    substrate = stack["substrate"]["thickness_um"]
    expected = {"Substrate": [-substrate, 0.0, substrate]}
    first = beol["metals"][0]["zmin_um"]
    expected["Base oxide"] = [0.0, first, first]
    for metal in beol["metals"]:
        name = "TM (top metal)" if metal["name"] == "TM" else metal["name"]
        expected[name] = [metal["zmin_um"], metal["zmax_um"], round(metal["zmax_um"] - metal["zmin_um"], 6)]
    z = beol["attachment_surface_z_um"]
    for film in beol["passivation"]:
        top = round(z + film["thickness_um"], 6)
        expected[f"Passivation {film['name']}"] = [z, top, film["thickness_um"]]
        z = top
    assert table == expected


def test_the_doc_bump_table_is_the_registrys():
    table = {fact: sources.numbers(cells[0]) for fact, cells in sources.doc_table("Fact").items()}
    method = _method()
    params, pitch = method["fab_params"], method["pitch_rules"]
    (ball,) = method["connection_stack"]["layers"]
    assert table["Passivation opening"] == [params["passiv_opening_um"]]
    assert table["TM enclosure of the opening"] == [params["tm2_enclosure_um"],
                                                    params["passiv_opening_um"] + 2 * params["tm2_enclosure_um"]]
    assert table["UBM enclosure of the opening"] == [params["ubm_enclosure_um"]]
    assert table["Ball diameter, height as drawn"] == [method["body_diameter_um"], ball["height"]]
    assert table["Min pitch (IXN_pitch)"] == [pitch["IXN_pitch"]]
    assert table["Min edge-to-edge space (IXN_spacing)"] == [pitch["IXN_spacing"]]
    assert table["Pad size for the pitch check (IXN_pad_size)"] == [params["passiv_opening_um"]]
    assert table["Min space to the seal ring (Xbump_d)"] == [layouts.BUMP_SEAL_SPACE]


def test_the_rule_values_file_holds_only_what_the_registry_does_not():
    # Of the bump rules a (opening), b (space), c (enclosure) and e (pitch) are
    # the method's; a second copy here could disagree with it.
    for name in _json("libs.tech/klayout/tech/drc/rule_decks/x_sbump_rules.json")["rules"]:
        prefix, suffix = name.split("_", 1)
        assert prefix == "Xbump" and suffix not in ("a", "b", "c", "e"), name


def test_the_bump_numbers_are_one_bump():
    method = _method()
    (ball,) = method["connection_stack"]["layers"]
    assert ball["diameter"] == method["body_diameter_um"]
    assert method["pitch_rules"]["IXN_spacing"] == (method["pitch_rules"]["IXN_pitch"]
                                                    - method["fab_params"]["passiv_opening_um"])
