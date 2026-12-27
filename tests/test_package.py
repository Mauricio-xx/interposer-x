# SPDX-License-Identifier: Apache-2.0
"""The repository is a technology package that passes the validator for geometry
and assembly (A), automated design (B) and analysis (C), with its own
interconnect method registry, and leaves nothing unchecked.

Needs chiplet_format_io, the technology package validator of the chiplet
format reference implementation, installed in the environment; without it the
test is skipped and the reason says what to install.
"""

import pytest

technology_package = pytest.importorskip(
    "chiplet_format_io.technology_package",
    reason="chiplet_format_io is not installed: see Installation in INTERPOSER_X.md")

from conftest import ROOT


def test_the_package_passes_every_set_with_nothing_left_unchecked():
    report = technology_package.check_package(ROOT, methods=ROOT / "interconnect/manifest/interconnect_methods.json")
    for name in ("A", "B", "C"):
        assert report.passes(name), (name, report.findings[name])
        assert report.findings[name] == [], name
    assert report.notes == []
