# SPDX-License-Identifier: Apache-2.0
"""The files of each kit: every number has its origin, and the files agree with each other."""
import hashlib
import json
import re
import runpy
import shutil
import xml.etree.ElementTree as ET
from collections import defaultdict

import pytest

from check_numbers import check_numbers

from kit_cases import CASES, KITS

ROOT = KITS.parent
PACKAGES = [case for case in CASES.values() if case.for_a_flow]


@pytest.fixture(params=PACKAGES, ids=lambda case: case.name)
def package(request):
    """A kit whose manifest describes a package a design flow can take."""
    return request.param


def _json(path):
    return json.loads(path.read_text())


def test_every_number_has_its_row(case):
    count, rows, findings = check_numbers(case.folder)
    assert count > 80 and len(rows) > 60 and findings == []


def _change(path, change):
    document = _json(path)
    change(document)
    path.write_text(json.dumps(document))


def _in_provenance(change):
    return lambda folder: _change(folder / "provenance.json", lambda d: change(d["values"]))


def _in_the_facts(change):
    return lambda folder: _change(folder / "facts.json", lambda d: change(d["facts"]))


def _in_the_adapter(folder):
    (path,) = (folder / "adk/interconnect").glob("*.drc")
    path.write_text(path.read_text().replace("IXN_pitch']    = ", "IXN_pitch']    = 1"))


def _with_a_line_in_the_adapter(line):
    def change(folder):
        (path,) = (folder / "adk/interconnect").glob("*.drc")
        path.write_text(path.read_text() + line + "\n")
    return change


def _halved_in_the_adapter(folder):
    (path,) = (folder / "adk/interconnect").glob("*.drc")
    path.write_text(path.read_text().replace(".0  # centre", ".0 / 2  # centre"))


def _in_the_3d_fragment(folder):
    (path,) = (folder / "libs.tech/chiplet_studio/stackup_fragments").glob("*.yaml")
    path.write_text(path.read_text().replace("height: ", "height: 9"))


def _swapped_in_the_adapter(folder):
    (path,) = (folder / "adk/interconnect").glob("*.drc")
    path.write_text(path.read_text().replace("IXN_pitch", "IXN_").replace("IXN_spacing", "IXN_pitch").replace("IXN_']", "IXN_spacing']"))


@pytest.mark.parametrize("plant, said", [
    (_in_the_facts(lambda facts: facts[0].update(value=12345.0)), "= 12345.0: its row"),
    (_in_the_facts(lambda facts: facts.append({"name": "new", "value": 1.5})), "= 1.5: no row in provenance.json"),
    (_in_the_facts(lambda facts: facts.pop()), "names a place that is not there"),
    (_in_the_adapter, "/IXN_pitch = 1"),
    (_swapped_in_the_adapter, "/IXN_spacing = "),
    (_halved_in_the_adapter, "/ 2  # centre"),
    (_with_a_line_in_the_adapter("interconnect_rules['IXN_pitch'] = 1.0"), "sets IXN_pitch a second time"),
    (_with_a_line_in_the_adapter("  interconnect_rules[\"IXN_pitch\"] = 1.0"), "cannot read one number"),
    (_in_the_3d_fragment, "/height = 9"),
    (_in_provenance(lambda rows: rows["bump_space" if "bump_space" in rows else "pillar_space"].update(formula="1 + 1")), "1 + 1 is 2"),
    (_in_provenance(lambda rows: rows["ball"].pop("source")), "ball: read, without a source"),
    (_in_provenance(lambda rows: rows["open"].pop("says")), "open: invented, without a reason"),
    (_in_provenance(lambda rows: rows["open"].update(kind="known")), "open: unknown kind known"),
], ids=["a number changed", "a number without a row", "a row without its number", "a number of an adapter changed", "two numbers of an adapter swapped",
        "a calculation in an adapter", "a value of an adapter set twice", "an adapter line in another form", "a height of the 3D view changed",
        "a wrong formula",
        "no source", "no reason", "an unknown kind"])
def test_a_wrong_number_is_found(case, tmp_path, plant, said):
    shutil.copytree(case.folder, tmp_path / "kit")
    plant(tmp_path / "kit")
    assert any(said in finding for finding in check_numbers(tmp_path / "kit")[2])


@pytest.mark.parametrize("name, row, value", [("synthetic_glass", "buildup_limit", 70.0), ("synthetic_rdl", "die", 230.0)])
def test_a_broken_limit_is_found(name, row, value, tmp_path):
    shutil.copytree(CASES[name].folder, tmp_path / "kit")

    def change(rows):
        rows[row]["value"] = value
        if row == "die":
            rows["die_on"]["value"] = value + rows["bump_h"]["value"]
    _in_provenance(change)(tmp_path / "kit")
    assert any("more than" in finding for finding in check_numbers(tmp_path / "kit")[2])


def test_the_manifest_names_the_files_as_they_are(case):
    manifest = _json(case.folder / "libs.tech/adk/technology.json")
    assert manifest["id"] == case.name
    names = {}
    for variant, member in manifest["routing"]["variants"].items():
        path = case.folder / member["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == member["sha256"]
        names[variant] = _json(path)["identity"]["name"]
    assert names[manifest["routing"]["default_variant"]] == case.name
    assert len(set(names.values())) == len(names)
    assert (case.folder / manifest["stack"]["path"]).exists()
    assert set(manifest["attach"]["methods"]) == set(_json(case.folder / "interconnect/manifest/interconnect_methods.json")["methods"])


def test_the_page_of_the_kit_gives_its_layers_and_counts(case):
    page = (case.folder / "README.md").read_text()
    named = {name: (int(a), int(b)) for name, a, b in re.findall(r"^\| (\w+) \| (\d+)/(\d+) \|", page, re.M)}
    assert named == case.kit.layers
    _, rows, _ = check_numbers(case.folder)
    read, calculated, invented = (sum(row["kind"] == kind for row in rows.values()) for kind in ("read", "calculated", "invented"))
    assert f"has {len(rows)} rows: {read} values read, {calculated} calculated, {invented} invented" in " ".join(page.split())


def test_every_source_is_a_publication_with_its_authors(case):
    document = _json(case.folder / "provenance.json")
    read_from = defaultdict(list)
    for name, row in document["values"].items():
        if row["kind"] == "read":
            read_from[row["source"].split(" ")[0]].append(name)
    assert {address: publication["values"] for address, publication in document["publications"].items()} == read_from
    for publication in document["publications"].values():
        assert publication["title"] and publication["authors"] and publication["year"] and publication["page"].startswith("http")


def test_the_registry_names_both_adapters(case):
    adapters = _json(case.folder / "adk/registry.json")["adapters"]
    assert set(adapters) == {case.name, case.kit.method}
    assert all((case.folder / "adk" / path).exists() for path in adapters.values())


def _pair(text):
    return tuple(int(n) for n in text.split("/"))


def test_every_file_names_the_same_layers(case):
    """The rule deck and the pad cells take the layers from one routing file and the rule file; the others must agree with these."""
    layers = case.kit.layers
    for path in (case.folder / "libs.tech/adk/routing").glob("*.json"):
        routing = _json(path)
        entries = {e["emitter_name"]: (e["gds_layer"], e["gds_datatype"]) for e in routing["routing_layers"] + routing["vias"]}
        assert entries.items() <= layers.items()
        assert {name: _pair(purposes["NET"]) for name, purposes in routing["gds_layermap"].items()} == entries
        metals = {name: _pair(purposes["PIN"]) for name, purposes in routing["gds_layermap"].items() if "PIN" in purposes}
        assert metals == ({m["emitter_name"]: (m["gds_layer"], 2) for m in routing["routing_layers"]} if case.for_a_flow else {})
        assert [_pair(pair) for pair in routing["attachment"]["ubm_opening_layers"]] == [layers["FrontOpen"], layers["UBM"]]
        surface = next(m["emitter_name"] for m in routing["routing_layers"] if m["abstract_name"] == routing["attachment"]["attachment_surface_layer"])
        assert surface == case.kit.die_metal and routing["attachment"]["fab_anchor_id"] == case.kit.bump["fab_anchor"]
        routes = routing["routability"]
        front = [m["abstract_name"] for m in routing["routing_layers"] if m["emitter_name"] in {f["emitter_name"] for f in case.kit.front["routing_layers"]}]
        assert routes["route_layers"] == front and (routes["min_routing_layer"], routes["max_routing_layer"]) == (front[0], front[-1])
        assert routes["pin_layers"] == [routing["attachment"]["attachment_surface_layer"]] and routes["rc_layer"] in front
    adapter = (case.folder / f"adk/interposer/{case.name}.drc").read_text()
    read = {name: (int(a), int(b)) for name, a, b in re.findall(r"^(\w+)\s*= polygons\((\d+), (\d+)\)", adapter, re.M)}
    assert read == {"pad_open": layers["FrontOpen"], "ubm": layers["UBM"]}


def test_the_default_routing_file_is_part_of_the_other(case):
    """Where a kit has two routing files, they say the same of each metal and via that both hold. Each counts its metals (met1, met2) by itself."""
    def by_name(tech):
        name = {metal["abstract_name"]: metal["emitter_name"] for metal in tech["routing_layers"]}
        own = ("name", "abstract_name", "kicad_copper_layer")
        return {e["emitter_name"]: {k: [name[m] for m in v] if k == "connects" else v for k, v in e.items() if k not in own}
                for e in tech["routing_layers"] + tech["vias"]}
    front, whole = by_name(case.kit.front), by_name(case.kit.tech)
    assert front == {name: whole[name] for name in front}
    stack = _json(case.folder / f"libs.tech/{case.name}_stack.json")["beol"]
    assert [metal["name"] for metal in stack["metals"]] == [metal["emitter_name"] for metal in case.kit.front["routing_layers"]]


def test_the_method_and_its_files_agree(case):
    registry, method, layers = _json(case.folder / "interconnect/manifest/interconnect_methods.json"), case.kit.bump, case.kit.layers
    anchor = registry["fab_anchors"][method["fab_anchor"]]
    assert [_pair(anchor["layers"][name]) for name in ("passiv", "ubm")] == [layers["FrontOpen"], layers["UBM"]]
    assert {anchor["adk_attachment_adapter"], method["adapter"]} == {case.name, case.kit.method}
    (body,) = method["connection_stack"]["layers"]
    entry = registry["layer_registry"][body["name"]]
    assert (entry["gds_layer"], entry["gds_datatype"]) in layers.values() and method["layers_3d"] == [body["name"]]
    assert method["body_diameter_um"] == body["diameter"] == case.kit.ubm  # the deck checks the opening through these two
    fragment = (case.folder / method["stackup_fragment"]).read_text()
    said = {key: float(value) for key, value in re.findall(r"^  (index|type|z|height): ([\d.]+)$", fragment, re.M)}
    assert said == {"index": entry["gds_layer"], "type": entry["gds_datatype"], "z": 0, "height": body["height"]}


def _sheet(case):
    """name.purpose of each layer in the kit's layer file, with its GDS pair."""
    sheet = ET.parse(case.folder / case.manifest["layer_properties"]["lyp"]).getroot()
    return {entry.findtext("name"): _pair(entry.findtext("source")) for entry in sheet.findall("properties")}


def test_the_package_names_the_layers_it_uses(package):
    """The layer file has the drawn layers and the pin layer of each metal, and no other; a die may use none of them."""
    sheet = _sheet(package)
    pins = {f"{name}.pin": _pair(purposes["PIN"]) for name, purposes in package.kit.tech["gds_layermap"].items() if "PIN" in purposes}
    assert sheet == {f"{name}.drawing": pair for name, pair in package.kit.layers.items()} | pins
    assert [tuple(pair) for pair in package.manifest["occupied_pairs"]["pairs"]] == sorted(sheet.values())
    assert package.manifest["occupied_pairs"]["measured_by"] == "kits/tests/test_files.py::test_the_package_names_the_layers_it_uses"
    assert f"{package.manifest['outline_layer']}.drawing" in sheet


def test_the_package_states_the_shapes_its_cell_draws(package):
    drawn = {layer: {"square": "square", "round": "circle"}[form] for layer, form, *_ in package.kit.shapes("front_pad")}
    landing = package.manifest["attach"]["landings"][package.kit.method]
    assert landing == {"pad_metal_shape": drawn[package.kit.die_metal], "passivation_opening_shape": drawn["FrontOpen"]}
    assert drawn["UBM"] == drawn["FrontOpen"]  # the package states one shape for both


def test_the_package_names_its_adapters_and_its_root(package):
    assert package.manifest["adapters"] == {"interposer": package.name, "interconnect": package.kit.method}
    root = _json(package.folder / "adk/registry.json")["roots"][package.name]
    assert (package.folder / "adk" / root).resolve() == package.folder


def test_every_kit_with_a_runner_has_the_same_one(package):
    runner = package.folder / package.manifest["drc"]["runner"]
    assert runner.read_bytes() == (ROOT / "libs.tech/klayout/tech/drc/run_drc.py").read_bytes()


def test_the_kicad_template_is_the_one_the_tool_writes(package):
    main = runpy.run_path(str(ROOT / "tools/kicad_template.py"))["main"]
    assert main(["--kit", str(package.folder), "--check"]) == 0
    names = {path.relative_to(package.folder).as_posix() for path in (package.folder / "libs.tech/kicad").iterdir()}
    assert set(package.manifest["kicad_template"].values()) == names


def test_the_package_check_passes_the_sets_a_flow_needs(package):
    """Set C needs current limits, which the kit does not state. The balls are the one thing the check says it did not look at."""
    library = pytest.importorskip("chiplet_format_io.technology_package", reason="chiplet_format_io is not installed")
    if library.SUPPORTED_TECHNOLOGY_PACKAGE_VERSION.startswith("1."):
        pytest.skip("this chiplet_format_io does not read packages of 2.x")
    report = library.check_package(package.folder)
    assert (report.passes("A"), report.passes("B")) == (True, True)
    assert [finding.message_id for finding in report.findings["C"]] == ["PACKAGE_MEMBER_ABSENT"]
    assert [note.message_id for note in report.notes] == ["PACKAGE_EXTERNAL_NOT_DESCRIBED"]


@pytest.mark.parametrize("case", [case for case in CASES.values() if not case.for_a_flow], ids=lambda case: case.name)
def test_the_package_check_names_what_the_kit_does_not_have(case):
    """The released check of technology packages passes none of its three sets: seven parts are missing, and nothing else is wrong."""
    package = pytest.importorskip("chiplet_format_io.technology_package", reason="chiplet_format_io is not installed")
    result = package.check_package(case.folder)
    said = {(name, finding.line().split(": the manifest")[0]) for name in ("A", "B", "C") for finding in result.findings[name]}
    absent = {"A": ("layer_properties", "external", "occupied_pairs"), "B": ("drc", "fill", "seal_ring"), "C": ("em_limits",)}
    assert said == {(name, f"PACKAGE_MEMBER_ABSENT: set {name}, {part}") for name, parts in absent.items() for part in parts}
    assert "PACKAGE_NO_KICAD_VIEW" in " ".join(map(str, result.notes))
