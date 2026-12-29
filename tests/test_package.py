# SPDX-License-Identifier: Apache-2.0
"""The repository is a technology package that passes the validator for geometry
and assembly (A), automated design (B) and analysis (C), with its own
interconnect method registry, and leaves nothing unchecked.

Needs chiplet_format_io, the technology package validator of the chiplet
format reference implementation, installed in the environment, in a version that
reads packages of 2.x; without it the test is skipped and the reason says so.
"""

import pytest

technology_package = pytest.importorskip(
    "chiplet_format_io.technology_package",
    reason="chiplet_format_io is not installed: see Installation in INTERPOSER_X.md")

from repository import ROOT


@pytest.mark.skipif(technology_package.SUPPORTED_TECHNOLOGY_PACKAGE_VERSION.startswith("1."), reason="this chiplet_format_io does not read packages of 2.x")
def test_the_package_passes_every_set_with_nothing_left_unchecked():
    report = technology_package.check_package(ROOT, methods=ROOT / "manifest/interconnect_methods.json")
    for name in ("A", "B", "C"):
        assert report.passes(name), (name, report.findings[name])
        assert report.findings[name] == [], name
    assert report.notes == []
