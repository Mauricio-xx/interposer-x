# SPDX-License-Identifier: Apache-2.0
"""Route the example of a kit with OpenROAD, draw it, follow its nets and check its rules.

    python run_example.py <kit folder> <new folder> [--openroad PROGRAM]

Exits 0 when all nets are joined, none is shorted and the rule deck finds nothing.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import layout
import lefdef
from kit import load
from read_nets import read_nets
from rule_check import rule_check


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("kit", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--openroad", default="openroad", help="the OpenROAD program, when it is not on PATH")
    options = parser.parse_args()

    kit = load(options.kit)
    example = json.loads((options.kit / "example/nets.json").read_text())
    folder = options.folder.resolve()
    folder.mkdir(parents=True)
    lefdef.write(kit, example, folder)
    with open(folder / "openroad.log", "w") as log:
        run = subprocess.run([options.openroad, "-no_init", "-exit", "route.tcl"], cwd=folder, stdout=log, stderr=subprocess.STDOUT, timeout=600)
    said = [line for line in (folder / "openroad.log").read_text().splitlines() if line.startswith(("EXAMPLE", "[ERROR"))]
    print("\n".join(said))
    if run.returncode or not (folder / "routed.def").exists():
        sys.exit(f"OpenROAD did not finish, see {folder / 'openroad.log'}")

    gds = folder / "layout.gds"
    layout.draw(kit, example, folder / "routed.def", gds, folder)
    nets = read_nets(kit, gds, example["nets"])
    print(f"nets joined from die to ball: {nets['joined']} of {len(example['nets'])}, open {nets['open']}, shorted {nets['shorted']}")
    rules, markers = rule_check(options.kit, gds, folder)
    print(f"rule deck: {len(rules)} rules, markers {markers or 'none'}")
    differ = layout.differing_layers(gds, options.kit / "example/layout.gds")
    print(f"against the layout in the kit: {'differs on ' + str(differ) if differ else 'the same on every layer'}")
    sys.exit(bool(nets["open"] or nets["shorted"] or markers))


if __name__ == "__main__":
    main()
