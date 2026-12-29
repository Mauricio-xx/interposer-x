# SPDX-License-Identifier: Apache-2.0
"""Run the rule deck beside this file on a layout and summarise the report.

    python run_drc.py --path layout.gds [--topcell TOP] [--report out.lyrdb]
    python run_drc.py --path layout.gds --topcell TOP --run_dir folder [--threads N]

The second form is how a design flow calls the runner of a carrier kit: the
report is <folder>/<layout stem>_<TOP>_all.lyrdb and nothing is written
elsewhere.

Exit status: 0 when the layout is clean, 1 when a rule fired, 2 when the deck
could not run, did not come to its end, or its report could not be read.
KLayout must be on PATH. Every kit of this repository with a runner has this same file.
"""

import argparse
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

(DECK,) = Path(__file__).resolve().parent.glob("*.drc")
TIMEOUT_S = 600
#: The deck prints it after its last rule.
COMPLETE = "DRC check complete for interposer backend layers"


def violations(report):
    """Marker count per rule id in a KLayout report database."""
    counts = Counter()
    for item in ET.parse(report).getroot().iter("item"):
        counts[item.findtext("category").strip("'")] += 1
    return counts


def run(path, report, topcell=None, threads=None):
    # KLayout reads a relative report path from the layout's folder, not from here.
    path, report = path.resolve(), report.resolve()
    cmd = ["klayout", "-b", "-r", str(DECK), "-rd", f"input={path}", "-rd", f"report={report}"]
    if topcell:
        cmd += ["-rd", f"topcell={topcell}"]
    if threads:
        cmd += ["-rd", f"threads={threads}"]
    done = subprocess.run(cmd, timeout=TIMEOUT_S, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True)
    print(done.stdout, end="", flush=True)
    done.check_returncode()
    if COMPLETE not in done.stdout.splitlines():
        raise subprocess.SubprocessError("the deck did not come to its end")
    return violations(report)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--path", required=True, type=Path, help="layout to check (GDS or OASIS)")
    parser.add_argument("--topcell", help="top cell (default: the layout's single top cell)")
    where = parser.add_mutually_exclusive_group()
    where.add_argument("--report", type=Path, help="report path (default: <layout stem>_drc.lyrdb)")
    where.add_argument("--run_dir", type=Path, help="existing folder for the report; needs --topcell")
    parser.add_argument("--threads", type=int, help="threads of KLayout (default: one)")
    parser.add_argument("--mp", type=int, help="accepted and not used: the deck runs in one process")
    args = parser.parse_args(argv)
    if args.run_dir and not args.topcell:
        parser.error("--run_dir needs --topcell, which is part of the report's name")
    report = args.report or args.path.with_name(f"{args.path.stem}_drc.lyrdb")
    if args.run_dir:
        report = args.run_dir / f"{args.path.stem}_{args.topcell}_all.lyrdb"
    try:
        counts = run(args.path, report, args.topcell, args.threads)
    except (OSError, subprocess.SubprocessError, ET.ParseError, AttributeError) as error:
        print(f"{DECK.stem} DRC did not run: {error}", file=sys.stderr)
        return 2
    for rule, count in sorted(counts.items()):
        print(f"{rule}: {count}")
    if counts:
        print(f"Violated rules: {sorted(counts)}")
    print(f"{sum(counts.values())} violations, report {report}")
    return 1 if counts else 0


if __name__ == "__main__":
    sys.exit(main())
