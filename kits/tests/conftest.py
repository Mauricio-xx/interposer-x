# SPDX-License-Identifier: Apache-2.0
import json
import os
import sys
from pathlib import Path

import pytest

KITS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KITS / "tools"))

from kit import load  # noqa: E402  (found through the line above)


class Case:
    """One kit with its example."""

    def __init__(self, name):
        self.name = name
        self.folder = KITS / name
        self.kit = load(self.folder)
        self.example = json.loads((self.folder / "example/nets.json").read_text())
        self.gds = self.folder / "example/layout.gds"


CASES = {name: Case(name) for name in ("synthetic_si_tsv", "synthetic_glass", "synthetic_rdl")}


@pytest.fixture(params=CASES, scope="session")
def case(request):
    return CASES[request.param]


@pytest.fixture(scope="session")
def adk():
    if not os.environ.get("ADK_ROOT"):
        pytest.skip("ADK_ROOT names no checkout of IHP-Open-ADK")
    return Path(os.environ["ADK_ROOT"]).resolve()


def pytest_generate_tests(metafunc):
    """One test per planted fault, changed value and net case of each kit."""
    from changed_values import changed_values
    from faults import FAULTS
    from net_cases import NET_CASES
    from planting import Drawing
    tables = {
        "fault": lambda c: FAULTS[c.name](c.kit, c.example),
        "change": lambda c: changed_values(c.kit, Drawing(c.kit, c.gds), c.example),
        "net_case": lambda c: NET_CASES[c.name](c.example["nets"]),
    }
    for argument, table in tables.items():
        if argument in metafunc.fixturenames:
            rows = [(c, entry, f"{c.name}-{name}") for c in CASES.values() for name, entry in table(c).items()]
            metafunc.parametrize(("one_kit", argument), [row[:2] for row in rows], ids=[row[2] for row in rows])
