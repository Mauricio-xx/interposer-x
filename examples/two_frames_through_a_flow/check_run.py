# SPDX-License-Identifier: Apache-2.0
"""check_run.py OUT DESIGN: judge the run that run.sh made in OUT. Exits 0 when its checks have the results that the
README lists, no step of it found a problem, and every net has the wires kept in wires/. Writes the wires of the run,
in the form of wires/, to OUT/wires.json.

The flow itself goes on when a check finds something, so its exit code does not tell.
"""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "interposer_x_dense"))
from compare_wires import differences, wires_of  # noqa: E402

# (check, who gave the result, result): how often. The flow measured all but the LVS of the dies: they hold no circuit,
# and their build records say nothing about it.
EXPECTED = Counter({("chiplet.drc", "run_here", "PASS"): 2, ("chiplet.lvs", "declared", "NOT_DECLARED"): 2,
                    ("interposer.drc", "run_here", "PASS"): 1, ("assembly.drc", "run_here", "PASS"): 1,
                    ("assembly.lvs", "run_here", "PASS"): 1})


def problems(status, manifest, new, kept):
    """One line for everything that is not as expected."""
    found = Counter((row["kind"], row["origin"], row["word"]) for row in status["signed"]["checks"] if row["decides"])
    return [f"expected and not there: {' '.join(row)}" for row in (EXPECTED - found).elements()] + \
        [f"there and not expected: {' '.join(map(str, row))}" for row in (found - EXPECTED).elements()] + \
        [f"a step found a problem: {step['design_finding']}" for step in manifest["stages"] if step.get("design_finding")] + \
        [f"other wires than those kept: {net}" for net in differences(new, kept)]


def main(out, design):
    run, = Path(out).glob("design/runs/*/run")
    status, manifest, traces = (json.loads(path.read_text(encoding="utf-8")) for path in
                                (Path(out, "status.json"), run / "manifest.json", run / "pnr/traces.json"))
    new = wires_of(traces)
    Path(out, "wires.json").write_text(json.dumps({"nets": new}, indent=1) + "\n", encoding="utf-8")
    kept = HERE / "wires" / f"{design}.json"
    lines = problems(status, manifest, new, json.loads(kept.read_text(encoding="utf-8"))["nets"] if kept.exists() else [])
    print("\n".join(lines) or f"the checks have the results that the README lists, and all {len(new)} nets the wires kept here")
    return bool(lines)


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
