# SPDX-License-Identifier: Apache-2.0
"""Where the repository is, and the rows of its layer sheet."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAYER_SHEET = ROOT / "libs.tech/klayout/tech/interposer_x_layers.txt"


def layer_sheet():
    """(name, purpose, layer, datatype) rows of the layer sheet."""
    rows = []
    for line in LAYER_SHEET.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            name, purpose, layer, datatype = line.split()
            rows.append((name, purpose, int(layer), int(datatype)))
    return rows
