# SPDX-License-Identifier: Apache-2.0
"""The assembly checks of IHP-Open-ADK on each kit, without a change to them.

They see the edges of the dies and the bumps under them. They see no through
via, no metal and no ball, and they have no wire-bond pads to check (ASM.g). The kit gives them its registry and two adapters.
A kit that states its own distances needs an ADK that takes them.
Needs a checkout of the ADK, named by ADK_ROOT.
"""
import json
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

import klayout.db as db
import pytest

from kit_cases import CASES
from rule_check import clean_environment, read_report

pytestmark = pytest.mark.adk
BUMPS, GAP, AT = 8, 400.0, 400.0  # bumps on a side of a die; space between the dies; lower left corner of the first


class Assembly:
    """Two dies, each over 8 x 8 bump sites, and 18 balls below them."""

    def __init__(self, kit):
        self.kit, self.layout = kit, db.Layout()
        self.layout.dbu = 0.001
        self.top = self.layout.create_cell("ASSEMBLY")
        side = BUMPS * kit.pitch + 250
        self.left = (AT, AT, AT + side, AT + side)
        self.right = (self.left[2] + GAP, AT, self.left[2] + GAP + side, AT + side)
        self.middle = AT + side / 2
        self.dies = [self.left, self.right]
        self.balls = [(AT + 200 + i * kit.ball_pitch, AT + j * kit.ball_pitch) for i in range(6) for j in range(3)]

    def site(self, x, y):
        self.kit.fill(self.layout, self.top, "front_pad", x, y)

    def draw_dies_and_balls(self, balls=True):
        for x0, y0, x1, y1 in self.dies:
            for i in range(BUMPS):
                for j in range(BUMPS):
                    self.site((x0 + x1) / 2 + (i - 3.5) * self.kit.pitch, (y0 + y1) / 2 + (j - 3.5) * self.kit.pitch)
        for x, y in self.balls if balls else ():
            self.kit.fill(self.layout, self.top, "back_pad", x, y)

    def write(self, folder):
        self.layout.write(str(folder / "assembly.gds"))
        corners = lambda x0, y0, x1, y1: [[round(x * 1000), round(y * 1000)] for x, y in ((x0, y0), (x0, y1), (x1, y1), (x1, y0))]
        boundaries = [{"instance": f"U{i + 1}", "polygon_dbu": corners(*die)} for i, die in enumerate(self.dies)]
        (folder / "assembly.boundaries.json").write_text(json.dumps(
            {"schema": "adk-boundary-manifest", "version": "1.0.0", "dbu_um": 0.001, "boundaries": boundaries}))
        return folder / "assembly.gds"


OWN = [case for case in CASES.values() if case.assembly_rules]


def _takes_own_rules(adk):
    return "--assembly-rules" in (adk / "klayout/drc/run_drc.py").read_text()


@pytest.fixture
def case(case, adk):
    if case.assembly_rules and not _takes_own_rules(adk):
        pytest.skip(f"{case.name} states its own distances between dies, and the ADK at ADK_ROOT does not take them")
    return case


def _least_distance(case):
    """The smallest distance between two dies that the checks take for this kit."""
    return json.loads(case.assembly_rules.read_text())["rules"]["ASM_b"] if case.assembly_rules else 200.0


def _run(adk, folder, kit, gds, work, *more):
    env = {**clean_environment(work), "ADK_REGISTRY_DIR": str(folder / "adk"), "XDG_CONFIG_HOME": str(work / "xdg")}
    command = [sys.executable, str(adk / "klayout/drc/run_drc.py"), "--path", str(gds), "--interposer-adapter", kit.name,
               "--report", str(work / "assembly.lyrdb"), "--run_dir", str(work / "run"), "--threads", "1", *more]
    return subprocess.run(command, env=env, cwd=work, capture_output=True, text=True, timeout=300)


def assembly_check(adk, folder, kit, gds, work, interconnect=True):
    rules = json.loads((folder / "libs.tech/adk/technology.json").read_text()).get("assembly_rules")
    more = ["--interconnect-adapter", kit.method] if interconnect else []
    more += ["--assembly-rules", str(folder / rules["path"])] if rules else []
    run = _run(adk, folder, kit, gds, work, *more)
    assert (work / "assembly.lyrdb").exists(), run.stdout + run.stderr
    _, markers = read_report(work / "assembly.lyrdb")
    assert run.returncode == (1 if markers else 0), run.stdout + run.stderr
    described = {c.findtext("name").strip("'"): c.findtext("description") for c in ET.parse(work / "assembly.lyrdb").getroot().findall("categories/category")}
    applied = {rule for rule, text in described.items() if "not applicable" not in text}
    assert "ASM.g" in described and "ASM.g" not in applied  # no wire-bond pads in these kits
    assert ("IXN.b" in applied) == interconnect
    return markers


@pytest.fixture
def assembly(case):
    return Assembly(case.kit)


def _close_bump(assembly):
    """A site one row up and 4 um nearer than a whole pitch to the last column of the first die."""
    pitch = assembly.kit.pitch
    last = assembly.middle + 3.5 * pitch
    assembly.draw_dies_and_balls()
    assembly.site(last + pitch - 4, assembly.middle + pitch / 2)
    return last


def test_a_good_assembly_is_clean(adk, case, assembly, tmp_path):
    assembly.draw_dies_and_balls()
    assert assembly_check(adk, case.folder, case.kit, assembly.write(tmp_path), tmp_path) == {}


@pytest.mark.parametrize("space, markers", [(lambda least: -least, {"ASM.a": 1}), (lambda least: least - 1, {"ASM.b": 1}), (lambda least: least, {})],
                         ids=["dies overlap", "dies too close", "dies at the smallest distance"])
def test_two_dies(adk, case, assembly, tmp_path, space, markers):
    shift = GAP - space(_least_distance(case))
    x0, y0, x1, y1 = assembly.right
    assembly.dies = [assembly.left, (x0 - shift, y0, x1 - shift, y1)]
    assembly.draw_dies_and_balls()
    assert assembly_check(adk, case.folder, case.kit, assembly.write(tmp_path), tmp_path) == markers


@pytest.mark.parametrize("own", OWN, ids=lambda case: case.name)
def test_own_distances_are_never_left_out_in_silence(adk, own, tmp_path):
    """Started without the kit's file, an ADK of any version stops and names what is missing."""
    assembly = Assembly(own.kit)
    assembly.draw_dies_and_balls()
    run = _run(adk, own.folder, own.kit, assembly.write(tmp_path), tmp_path, "--interconnect-adapter", own.kit.method)
    assert run.returncode != 0 and "--assembly-rules" in run.stdout + run.stderr
    # v2026.12.1 leaves a report behind; it names no rule, so nobody can take it for a clean one.
    report = tmp_path / "assembly.lyrdb"
    assert not report.exists() or not ET.parse(report).getroot().findall("categories/category")


def test_a_die_too_small(adk, case, assembly, tmp_path):
    assembly.draw_dies_and_balls()
    x = assembly.right[2] + 300
    assembly.dies.append((x, AT, x + 90, AT + 90))
    assert assembly_check(adk, case.folder, case.kit, assembly.write(tmp_path), tmp_path) == {"ASM.e": 1}


def test_a_bump_across_a_die_edge(adk, case, assembly, tmp_path):
    assembly.draw_dies_and_balls()
    assembly.site(assembly.right[2], assembly.middle)
    assert assembly_check(adk, case.folder, case.kit, assembly.write(tmp_path), tmp_path) == {"ASM.f": 1}


def test_under_bump_metal_without_an_opening_is_no_bump(adk, case, assembly, tmp_path):
    assembly.draw_dies_and_balls()
    assembly.top.shapes(assembly.layout.layer(*case.kit.layers["UBM"])).insert(case.kit.polygon("round", case.kit.ubm, assembly.right[2], assembly.middle))
    assert assembly_check(adk, case.folder, case.kit, assembly.write(tmp_path), tmp_path) == {}


def test_bumps_too_close(adk, case, assembly, tmp_path):
    """Space and pitch are the same distance here, so both rules fire, and only beside the extra site."""
    last = _close_bump(assembly)
    assert set(assembly_check(adk, case.folder, case.kit, assembly.write(tmp_path), tmp_path)) == {"IXN.b", "IXN.e"}
    kit, reach = case.kit, case.kit.ubm / 2 + 0.01
    text = (tmp_path / "assembly.lyrdb").read_text()
    places = [(float(x), float(y)) for value in re.findall(r"<value>(.*?)</value>", text) for x, y in re.findall(r"(-?[\d.]+),(-?[\d.]+)", value)]
    assert places
    for x, y in places:
        assert last - reach <= x <= last + kit.pitch - 4 + reach and abs(y - assembly.middle) <= kit.pitch / 2 + reach + kit.pitch / 2


def test_without_the_interconnect_adapter_the_pitch_is_not_checked(adk, case, assembly, tmp_path):
    _close_bump(assembly)
    assert assembly_check(adk, case.folder, case.kit, assembly.write(tmp_path), tmp_path, interconnect=False) == {}


def test_balls_drawn_as_bumps_are_found(adk, case, assembly, tmp_path):
    """The balls stand below the dies and are not bumps. Drawn as bumps they cross the die edges, which shows that the checks tell them apart."""
    assembly.draw_dies_and_balls(balls=False)
    kit, radius, crossing = case.kit, case.kit.back_pad / 2, 0
    for x, y in assembly.balls:
        for layer in (kit.die_metal, "FrontOpen", "UBM"):
            assembly.top.shapes(assembly.layout.layer(*kit.layers[layer])).insert(kit.polygon("round", kit.back_pad, x, y))
        for x0, y0, x1, y1 in assembly.dies:
            touches = x + radius > x0 and x - radius < x1 and y + radius > y0 and y - radius < y1
            inside = x - radius >= x0 and x + radius <= x1 and y - radius >= y0 and y + radius <= y1
            crossing += touches and not inside
    markers = assembly_check(adk, case.folder, kit, assembly.write(tmp_path), tmp_path)
    assert markers["ASM.f"] == crossing > 0
    assert set(markers) <= {"ASM.f", "IXN.b", "IXN.e"}


def test_the_values_come_from_the_kit(adk, case, assembly, tmp_path):
    """With larger numbers in a copy of the kit's adapter the good assembly is too tight."""
    copy = tmp_path / "kit"
    shutil.copytree(case.folder, copy)
    adapter = copy / f"adk/interconnect/{case.kit.method}.drc"
    raised, count = re.subn(r"(IXN_(?:spacing|pitch)'\]\s*= )([\d.]+)", lambda m: f"{m[1]}{float(m[2]) + 1}", adapter.read_text())
    assert count == 2
    adapter.write_text(raised)
    assembly.draw_dies_and_balls()
    assert set(assembly_check(adk, copy, case.kit, assembly.write(tmp_path), tmp_path)) == {"IXN.b", "IXN.e"}
