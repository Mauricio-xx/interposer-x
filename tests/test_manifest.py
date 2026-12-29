# SPDX-License-Identifier: Apache-2.0
# Parts adapted from OpenIntM4TM2,
# libs.tech/klayout/intm4tm2_tests/test_technology_manifest.py,
# Copyright 2026 IHP PDK Authors, Apache-2.0; modified for Interposer X.
"""The technology manifest, libs.tech/adk/technology.json, against the tree it
describes, and the copies of each process fact against their one source.

Every fact the manifest states is proved here from the file that owns it: the
member paths exist, the routing descriptor is the bytes the manifest binds, the
occupied pairs are recomputed from the layer sheet, the decks and the
descriptor, and the numbers the adapters, the interconnect registry, the
cells and the decks repeat are the same numbers.
"""

import hashlib
import json
import re
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

from repository import ROOT, layer_sheet

ADK = ROOT / "libs.tech/adk"
TECH = ROOT / "libs.tech/klayout/tech"
MANIFEST = ADK / "technology.json"
REGISTRY = ROOT / "manifest/interconnect_methods.json"
PYCELLS = ROOT / "libs.tech/klayout/python/interposer_x_pycells/__init__.py"
RULE_VALUES = ROOT / "libs.tech/klayout/tech/drc/rule_decks/x_sbump_rules.json"
DECK_READ = re.compile(r"\b(?:input|polygons)\s*\(\s*(\d+)\s*,\s*(\d+)\s*\)")

# Every manifest key holding a path of this tree.
PATH_KEYS = [
    ("layer_properties", "lyp"), ("layer_properties", "lyt"), ("stack", "path"),
    ("drc", "main_deck"), ("drc", "deck_folder"), ("drc", "runner"),
    ("kicad_template", "board"), ("kicad_template", "project"), ("kicad_template", "rules"),
    ("em_limits", "path"), ("assembly_rules", "path"),
]


def _json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _manifest():
    return _json(MANIFEST)


def _descriptor():
    return _json(ROOT / _manifest()["routing"]["variants"]["base"]["path"])


def _sheet_pairs():
    return {(layer, datatype) for _, _, layer, datatype in layer_sheet()}


def _lyp():
    root = ET.parse(TECH / "interposer_x.lyp").getroot()
    return {(p.findtext("name"), p.findtext("source")) for p in root.iter("properties")}


def _deck_pairs():
    pairs = set()
    decks = [ROOT / "adk/interposer/interposer_x.drc", *sorted((TECH / "drc").rglob("*.drc"))]
    for deck in decks:
        for line in deck.read_text(encoding="utf-8").splitlines():
            pairs |= {(int(n), int(d)) for n, d in DECK_READ.findall(line.split("#", 1)[0])}
    return pairs


def _pair(text):
    layer, datatype = text.split("/")
    return int(layer), int(datatype)


def _descriptor_pairs():
    descriptor = _descriptor()
    pairs = {_pair(p) for purposes in descriptor["gds_layermap"].values() for p in purposes.values()}
    pairs |= {(s["gds_layer"], s["gds_datatype"]) for s in descriptor["routing_layers"] + descriptor["vias"]}
    return pairs | {_pair(p) for p in descriptor["attachment"]["ubm_opening_layers"]}


def _version():
    return tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]


def _method():
    registry = _json(REGISTRY)
    return registry["methods"]["x_sbump"], registry["fab_anchors"]["x_sbump_anchor"]


def _ruby_numbers(path, name):
    """`<name>['KEY'] = NUMBER` assignments of an adapter."""
    text = path.read_text(encoding="utf-8")
    return {key: float(value) for key, value in
            re.findall(rf"{name}\['(\w+)'\]\s*=\s*([0-9.]+)", text)}


def _deck_constant(name):
    text = (TECH / "drc/rule_decks/pad.drc").read_text(encoding="utf-8")
    return float(re.search(rf"^{name}\s*=\s*([0-9.]+)", text, re.M).group(1))


# The manifest and its tree

def test_every_member_path_names_a_file_of_the_tree():
    manifest = _manifest()
    paths = [manifest[a][b] for a, b in PATH_KEYS] + [_descriptor()["fab"]["layer_set"]]
    paths.append(manifest["occupied_pairs"]["measured_by"].split("::")[0])
    assert [p for p in paths if not (ROOT / p).exists()] == []


def test_the_routing_variant_is_the_bytes_the_manifest_binds():
    variant = _manifest()["routing"]["variants"]["base"]
    assert hashlib.sha256((ROOT / variant["path"]).read_bytes()).hexdigest() == variant["sha256"]


def test_the_metals_to_route_on_are_named_bottom_to_top():
    descriptor = _descriptor()
    assert descriptor["routability"]["route_layers"] == [m["abstract_name"] for m in descriptor["routing_layers"]]


def test_the_scans_find_the_layers_they_must():
    # An empty scan would pass the subset checks below.
    assert {(110, 0), (116, 0), (120, 0), (121, 0), (122, 0)} <= _deck_pairs()
    assert {(110, 2), (115, 0)} <= _descriptor_pairs()


def test_occupied_pairs_are_the_measured_ones():
    sheet, decks, descriptor = _sheet_pairs(), _deck_pairs(), _descriptor_pairs()
    assert decks - sheet == set()
    assert descriptor - sheet == set()
    pairs = _manifest()["occupied_pairs"]
    assert pairs["measured_by"] == f"tests/{Path(__file__).name}::test_occupied_pairs_are_the_measured_ones"
    assert [tuple(p) for p in pairs["pairs"]] == sorted(sheet | decks | descriptor)


def test_the_revision_is_the_version_and_the_newest_changelog_row():
    assert _manifest()["revision"] == _descriptor()["identity"]["version"] == _version()
    rows = re.findall(r"^## (\d+\.\d+\.\d+)\b", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), re.M)
    assert rows[0] == _version()


def test_the_database_unit_and_grid_are_the_technologys():
    lyt = (TECH / "interposer_x.lyt").read_text(encoding="utf-8")
    grid = re.search(r"^GRID\s*=\s*([0-9.]+)", (TECH / "drc/rule_decks/layers.drc").read_text(), re.M)
    for owner in (_manifest(), _descriptor()["identity"]):
        assert owner["dbu_um"] == float(re.search(r"<dbu>([^<]+)</dbu>", lyt).group(1))
        assert owner["manufacturing_grid_um"] == float(grid.group(1))


def test_the_wire_bond_layers_are_on_the_sheet():
    wire_bond = _manifest()["external"]["wire_bond"]
    assert {wire_bond["pad_layer"], wire_bond["opening_layer"]} <= {name for name, *_ in layer_sheet()}


def test_the_pad_cell_is_the_librarys():
    source = PYCELLS.read_text(encoding="utf-8")
    library = re.search(r'^LIBRARY = "([^"]+)"', source, re.M).group(1)
    cells = set(re.findall(r'register_pcell\("([^"]+)"', source))
    manifest = _manifest()
    assert manifest["pcells"]["library"] == library
    assert manifest["pcells"]["bondpad"] in cells


def test_the_profile_names_layers_of_the_sheet_and_the_manifests_pad():
    external = _manifest()["external"]
    profile = _json(ROOT / external["wire_bond"]["profiles"][external["default_profile"]])
    assert profile["id"] == external["default_profile"]
    layers = profile["gds_layers"]
    assert set(layers.values()) <= {name for name, _source in _lyp()}
    assert layers["metal"].split(".")[0] == external["wire_bond"]["pad_layer"]
    assert layers["opening"].split(".")[0] == external["wire_bond"]["opening_layer"]
    assert layers["pad_mark"] == f"{external['wire_bond']['pad_layer']}.pin"
    assert layers["boundary"] == "Outline.drawing"


def test_the_registry_names_this_kit_as_its_root():
    registry = ROOT / "adk/registry.json"
    assert (registry.parent / _json(registry)["roots"][_manifest()["id"]]).resolve() == ROOT


def test_the_attach_methods_are_the_registrys_for_this_carrier():
    registry = _json(REGISTRY)
    ours = {name for name, anchor in registry["fab_anchors"].items()
            if anchor["adk_attachment_adapter"] == _manifest()["id"]}
    methods = sorted(name for name, method in registry["methods"].items() if method["fab_anchor"] in ours)
    assert methods and _manifest()["attach"]["methods"] == methods


def test_the_adapters_are_the_ones_the_registries_name():
    method, anchor = _method()
    assert _manifest()["adapters"] == {"interposer": anchor["adk_attachment_adapter"], "interconnect": method["adapter"]}
    assert list(_manifest()["attach"]["landings"]) == _manifest()["attach"]["methods"]


def test_the_outline_layer_is_the_profiles():
    external = _manifest()["external"]
    profile = _json(ROOT / external["wire_bond"]["profiles"][external["default_profile"]])
    assert f"{_manifest()['outline_layer']}.drawing" == profile["gds_layers"]["boundary"]


def test_the_assembly_rules_are_the_ones_the_document_and_the_descriptor_name():
    rules = _json(ROOT / _manifest()["assembly_rules"]["path"])
    assert set(rules["rule_descriptions"]) == set(rules["rules"]) >= set(_descriptor()["inloop_drc"]["assembly_rule_keys"])
    document = (ROOT / "docs/technology.md").read_text(encoding="utf-8")
    rows = {key: float(value) for key, value in re.findall(r"\((ASM_\w)\) \| ([\d.]+) um", document)}
    assert rows == rules["rules"]


def test_every_attach_method_names_the_dies_it_mounts():
    # A method that states no die process mounts no die: absence never means any process.
    for name, method in _json(REGISTRY)["methods"].items():
        processes = method.get("die_processes")
        assert processes, f"{name} states no die process"
        assert len(set(processes)) == len(processes) and all(processes), name


# One source per fact

def test_the_lyp_is_the_layer_sheet():
    assert _lyp() == {(f"{name}.{purpose}", f"{layer}/{datatype}") for name, purpose, layer, datatype in layer_sheet()}


def test_the_descriptor_layers_are_the_sheets():
    sheet = {(name, purpose): (layer, datatype) for name, purpose, layer, datatype in layer_sheet()}
    descriptor = _descriptor()
    for shape in descriptor["routing_layers"] + descriptor["vias"]:
        assert sheet[(shape["emitter_name"], "drawing")] == (shape["gds_layer"], shape["gds_datatype"])
    for name, purposes in descriptor["gds_layermap"].items():
        for purpose, pair in purposes.items():
            assert sheet[(name, {"NET": "drawing", "VIA": "drawing", "PIN": "pin"}[purpose])] == _pair(pair)


def test_the_stack_metals_are_the_descriptors():
    stack = _json(ROOT / _manifest()["stack"]["path"])
    metals = [m["name"] for m in stack["beol"]["metals"]]
    assert metals == [layer["emitter_name"] for layer in _descriptor()["routing_layers"]]
    assert stack["beol"]["attachment_surface_z_um"] == stack["beol"]["metals"][-1]["zmax_um"]


def test_the_em_limits_name_every_layer_and_via():
    limits = _json(ROOT / _manifest()["em_limits"]["path"])
    descriptor = _descriptor()
    assert set(limits["metal"]) == {layer["emitter_name"] for layer in descriptor["routing_layers"]}
    assert set(limits["cut"]) == {via["emitter_name"] for via in descriptor["vias"]}


def test_the_em_limits_have_the_form_the_supply_check_reads():
    """interposer-pnr takes these keys and no other, and refuses a file that lacks one."""
    limits = _json(ROOT / _manifest()["em_limits"]["path"])
    assert set(limits) == {"schema_version", "conditions", "applicability", "applicability_note", "source",
                           "metal", "cut"}
    assert limits["schema_version"] == "1.0"
    assert set(limits["conditions"]) == {"temperature_c", "lifetime_years", "failure_fraction_percent", "current"}
    assert limits["conditions"]["current"] == "average"
    assert limits["applicability"] == "assumed" and "invented" in limits["applicability_note"]
    assert set(limits["source"]) == {"document", "revision", "section", "page"}
    assert limits["source"]["revision"] == _version()
    assert all(set(row) == {"dc_avg_ma_per_um"} for row in limits["metal"].values())
    assert all(set(row) == {"dc_avg_ma_per_cut"} for row in limits["cut"].values())


def test_the_kicad_template_is_the_one_the_tool_writes():
    import runpy
    tool = runpy.run_path(str(ROOT / "tools/kicad_template.py"))
    assert tool["main"](["--check"]) == 0


def _adapter_reads():
    """The layers the ADK adapter reads for the bump sites, and those it reads
    for the wire-bond pads, which it takes from the source it is given."""
    adapter = (ROOT / "adk/interposer/interposer_x.drc").read_text(encoding="utf-8")
    bumps, _, pads = adapter.partition("wire_bond_pad_input = lambda do |src|")
    assert DECK_READ.findall(pads) == re.findall(r"src\.polygons\((\d+), (\d+)\)", pads)
    return [{(int(n), int(d)) for n, d in DECK_READ.findall(part)} for part in (bumps, pads)]


def test_the_wire_bond_layers_of_the_adapter_are_the_manifests():
    drawing = {name: (layer, datatype) for name, purpose, layer, datatype in layer_sheet() if purpose == "drawing"}
    wire_bond = _manifest()["external"]["wire_bond"]
    _, pads = _adapter_reads()
    assert pads == {drawing[wire_bond["pad_layer"]], drawing[wire_bond["opening_layer"]], drawing["UBM"]}


def test_the_bump_site_layers_agree():
    _, anchor = _method()
    site = {_pair(pair) for pair in anchor["layers"].values()}
    assert site == {_pair(pair) for pair in _descriptor()["attachment"]["ubm_opening_layers"]}
    bumps, _ = _adapter_reads()
    assert bumps == site


def test_the_bump_numbers_agree():
    method, _ = _method()
    adapter = _ruby_numbers(ROOT / "adk/interconnect/x_sbump.drc", "interconnect_rules")
    assert adapter == {**method["pitch_rules"], "IXN_pad_size": method["fab_params"]["passiv_opening_um"]}
    assert _deck_constant("TM_ENCLOSURE_OF_OPENING") == method["fab_params"]["tm2_enclosure_um"]
    assert _deck_constant("UBM_ENCLOSURE_OF_OPENING") == method["fab_params"]["ubm_enclosure_um"]
    assert _deck_constant("BUMP_SITE_SPACE") == method["pitch_rules"]["IXN_spacing"]
    assert _deck_constant("BUMP_OPENING") == method["fab_params"]["passiv_opening_um"]
    assert _deck_constant("BUMP_SEAL_SPACE") == _json(RULE_VALUES)["rules"]["Xbump_d"]
    source = PYCELLS.read_text(encoding="utf-8")
    for name, value in (("BUMP_OPENING", method["fab_params"]["passiv_opening_um"]),
                        ("TM_ENCLOSURE_OF_OPENING", method["fab_params"]["tm2_enclosure_um"]),
                        ("UBM_ENCLOSURE_OF_OPENING", method["fab_params"]["ubm_enclosure_um"])):
        assert float(re.search(rf"^{name} = ([0-9.]+)", source, re.M).group(1)) == value, name


def test_the_bump_stack_is_the_stackup_fragments():
    method, _ = _method()
    fragment = (ROOT / method["stackup_fragment"]).read_text(encoding="utf-8")
    (layer,) = method["connection_stack"]["layers"]
    assert float(re.search(r"height:\s*([0-9.]+)", fragment).group(1)) == layer["height"]
    entry = _json(REGISTRY)["layer_registry"][layer["name"]]
    assert f"index: {entry['gds_layer']}" in fragment and f"type: {entry['gds_datatype']}" in fragment


def test_the_adk_registry_names_both_adapters():
    registry = _json(ROOT / "adk/registry.json")
    method, anchor = _method()
    assert set(registry["adapters"]) == {anchor["adk_attachment_adapter"], method["adapter"]}
    assert all((ROOT / "adk" / path).is_file() for path in registry["adapters"].values())


def test_the_copied_modules_are_the_recorded_bytes():
    folder = ROOT / "libs.tech/klayout/python"
    recorded = dict(re.findall(r"\| `(\w+\.py)` \| `([0-9a-f]{64})` \|", (folder / "COPIED.md").read_text(encoding="utf-8")))
    assert set(recorded) == {path.name for path in folder.glob("*.py")}
    assert {name: hashlib.sha256((folder / name).read_bytes()).hexdigest() for name in recorded} == recorded
