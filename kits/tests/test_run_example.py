# SPDX-License-Identifier: Apache-2.0
"""run_example.py with a stand-in for OpenROAD, which hands over the routed file of the kit and prints a line."""
import subprocess
import sys

import pytest

from kit_cases import CASES, KITS

SILICON = CASES["synthetic_si_tsv"]


def _run(case, folder, program):
    command = [sys.executable, str(KITS / "tools/run_example.py"), str(case.folder), str(folder), "--openroad", str(program)]
    done = subprocess.run(command, capture_output=True, text=True, timeout=120)
    return done.returncode, done.stdout + done.stderr


def _stand_in(folder, *lines):
    program = folder / "stand_in"
    program.write_text("\n".join(["#!/bin/sh", *lines, ""]))
    program.chmod(0o755)
    return program


def _hands_over(case):
    return f"cp '{case.folder / 'example/routed.def'}' routed.def"


def test_a_clean_run_passes(case, tmp_path):
    program = _stand_in(tmp_path, _hands_over(case), "echo 'ROUTER: 0 violations left, 0 named by its own check'")
    code, said = _run(case, tmp_path / "run", program)
    assert code == 0, said
    assert "nets joined from die to ball: 64 of 64, open [], shorted []" in said
    assert "markers none" in said and "the same on every layer" in said


@pytest.mark.parametrize("line", [
    "echo 'ROUTER: 3 violations left, 0 named by its own check'",
    "echo 'ROUTER: 0 violations left, 2 named by its own check'",
    ":",
], ids=["violations left", "named by its check", "no count"])
def test_a_run_whose_router_is_not_clean_does_not_pass(line, tmp_path):
    code, said = _run(SILICON, tmp_path / "run", _stand_in(tmp_path, _hands_over(SILICON), line))
    assert code == 1
    assert "The router left violations, or did not say how many. This run does not pass. Read its messages in" in said


def test_a_router_that_fails_ends_the_run(tmp_path):
    code, said = _run(SILICON, tmp_path / "run", _stand_in(tmp_path, "echo '[ERROR X] no'", "exit 1"))
    assert code == 1
    assert "[ERROR X] no" in said and "OpenROAD did not finish the example. Its messages are in" in said


def test_a_program_that_is_not_there(tmp_path):
    code, said = _run(SILICON, tmp_path / "run", "no-such-program")
    assert code == 1 and "There is no program no-such-program." in said
    assert not (tmp_path / "run").exists()


def test_a_folder_that_is_there(tmp_path):
    code, said = _run(SILICON, tmp_path, _stand_in(tmp_path))
    assert code == 1 and "exists already" in said
