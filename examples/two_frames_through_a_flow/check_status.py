# SPDX-License-Identifier: Apache-2.0
"""check_status.py STATUS: whether STATUS, written by `packaging-flow verify-status --json`, holds the results that the
README lists. A design rule check that finds something does not stop the flow, so somebody has to look."""
import json
import sys
from collections import Counter

# (check, result): how often. The dies hold no circuit, so their build records say nothing about their LVS.
EXPECTED = Counter({("chiplet.drc", "PASS"): 2, ("chiplet.lvs", "NOT_DECLARED"): 2, ("interposer.drc", "PASS"): 1,
                    ("assembly.drc", "PASS"): 1, ("assembly.lvs", "PASS"): 1})


def differences(status):
    """One line for each result that is missing or was not expected."""
    found = Counter((check["kind"], check["word"]) for check in status["signed"]["checks"] if check["decides"])
    return [f"expected and not there: {kind} {word}" for kind, word in (EXPECTED - found).elements()] + \
        [f"there and not expected: {kind} {word}" for kind, word in (found - EXPECTED).elements()]


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as file:
        lines = differences(json.load(file))
    print("\n".join(lines) or "the checks have the results that the README lists")
    sys.exit(bool(lines))
