# SPDX-License-Identifier: Apache-2.0
"""The files of each kit: every number has its origin, and the files agree with each other."""
import hashlib
import json
import shutil

import pytest

from check_numbers import check_numbers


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


@pytest.mark.parametrize("plant, said", [
    (_in_the_facts(lambda facts: facts[0].update(value=12345.0)), "= 12345.0: its row"),
    (_in_the_facts(lambda facts: facts.append({"name": "new", "value": 1.5})), "= 1.5: no row in provenance.json"),
    (_in_the_facts(lambda facts: facts.pop()), "names a place that is not there"),
    (_in_the_adapter, "does not stand in the file"),
    (_in_provenance(lambda rows: rows["bump_space" if "bump_space" in rows else "pillar_space"].update(formula="1 + 1")), "1 + 1 is 2"),
    (_in_provenance(lambda rows: rows["ball"].pop("source")), "ball: read, without a source"),
    (_in_provenance(lambda rows: rows["open"].pop("says")), "open: invented, without a reason"),
    (_in_provenance(lambda rows: rows["open"].update(kind="known")), "open: unknown kind known"),
], ids=["a number changed", "a number without a row", "a row without its number", "a number of a script changed", "a wrong formula",
        "no source", "no reason", "an unknown kind"])
def test_a_wrong_number_is_found(case, tmp_path, plant, said):
    shutil.copytree(case.folder, tmp_path / "kit")
    plant(tmp_path / "kit")
    assert any(said in finding for finding in check_numbers(tmp_path / "kit")[2])


@pytest.mark.parametrize("name, row, value", [("synthetic_glass", "buildup_limit", 70.0), ("synthetic_rdl", "die", 230.0)])
def test_a_broken_limit_is_found(name, row, value, tmp_path):
    from conftest import CASES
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


def test_the_registry_names_both_adapters(case):
    adapters = _json(case.folder / "adk/registry.json")["adapters"]
    assert set(adapters) == {case.name, case.kit.method}
    assert all((case.folder / "adk" / path).exists() for path in adapters.values())


def test_the_package_check_names_what_the_kit_does_not_have(case):
    """The released check of technology packages passes neither of its two sets: six parts are missing, and nothing else is wrong."""
    package = pytest.importorskip("chiplet_format_io.technology_package", reason="chiplet_format_io is not installed")
    result = package.check_package(case.folder)
    said = {(name, finding.line().split(": the manifest")[0]) for name in ("A", "B") for finding in result.findings[name]}
    assert said == {(name, f"PACKAGE_MEMBER_ABSENT: set {name}, {part}") for name, parts in
                    (("A", ("layer_properties", "external", "occupied_pairs")), ("B", ("drc", "fill", "seal_ring"))) for part in parts}
