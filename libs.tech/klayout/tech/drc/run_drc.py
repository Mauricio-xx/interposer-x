# SPDX-License-Identifier: Apache-2.0
"""Run the Interposer X DRC deck on a layout and summarise the report.

    python run_drc.py --path layout.gds [--topcell TOP] [--report out.lyrdb]

Exit status: 0 when the layout is clean, 1 when a rule fired, 2 when the deck
could not run or its report could not be read. KLayout must be on PATH.
"""

import argparse
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

DECK = Path(__file__).resolve().parent / "interposer_x.drc"
TIMEOUT_S = 600


def violations(report):
    """Marker count per rule id in a KLayout report database."""
    counts = Counter()
    for item in ET.parse(report).getroot().iter("item"):
        counts[item.findtext("category").strip("'")] += 1
    return counts


def run(path, report, topcell=None):
    cmd = ["klayout", "-b", "-r", str(DECK), "-rd", f"input={path}", "-rd", f"report={report}"]
    if topcell:
        cmd += ["-rd", f"topcell={topcell}"]
    subprocess.run(cmd, check=True, timeout=TIMEOUT_S, stdout=subprocess.DEVNULL)
    return violations(report)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--path", required=True, type=Path, help="layout to check (GDS or OASIS)")
    parser.add_argument("--topcell", help="top cell (default: the layout's single top cell)")
    parser.add_argument("--report", type=Path, help="report path (default: <layout stem>_drc.lyrdb)")
    args = parser.parse_args(argv)
    report = args.report or args.path.with_name(f"{args.path.stem}_drc.lyrdb")
    try:
        counts = run(args.path, report, args.topcell)
    except (OSError, subprocess.SubprocessError, ET.ParseError, AttributeError) as error:
        print(f"interposer_x DRC did not run: {error}", file=sys.stderr)
        return 2
    for rule, count in sorted(counts.items()):
        print(f"{rule}: {count}")
    print(f"{sum(counts.values())} violations, report {report}")
    return 1 if counts else 0


if __name__ == "__main__":
    sys.exit(main())
