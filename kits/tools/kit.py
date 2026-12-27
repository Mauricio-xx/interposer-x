# SPDX-License-Identifier: Apache-2.0
"""Load the pad cells of a kit: `load(folder)` gives the `Kit` object of its own cell file."""
import importlib.util
from pathlib import Path


def load(folder):
    folder = Path(folder).resolve()
    (cells,) = (folder / "libs.tech/klayout/python").glob("*_cells.py")
    spec = importlib.util.spec_from_file_location(cells.stem, cells)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Kit(folder)
