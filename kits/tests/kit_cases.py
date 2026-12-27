# SPDX-License-Identifier: Apache-2.0
"""The three kits, each with its example."""
import json
import sys
from pathlib import Path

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
