# SPDX-License-Identifier: Apache-2.0
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "libs.tech/klayout/tech/drc"))


@pytest.fixture
def clean_klayout(tmp_path, monkeypatch):
    """KLayout with no user configuration: no other technology or macro can
    load into a run."""
    home = tmp_path / "klayout_home"
    home.mkdir()
    monkeypatch.delenv("KLAYOUT_PATH", raising=False)
    monkeypatch.setenv("KLAYOUT_HOME", str(home))
