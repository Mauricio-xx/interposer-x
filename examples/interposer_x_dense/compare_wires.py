# SPDX-License-Identifier: Apache-2.0
"""Compare a new route of the dense design with the wires kept here, net by net.

    python compare_wires.py <traces.json>

<traces.json> is what `interposer-pnr route` writes. Two nets are the same when
they have the same wires, with layer, ends and width, and the same vias, with
place and layers. The order does not count. Exits 0 when every net is the same,
1 when not.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def wires_of(traces):
    """The nets of a route in the form of wires.json."""
    return [{"name": net["name"], "segments": net["segments"],
             "vias": [{"between": [via["bottom_layer"], via["top_layer"]], "x": via["x"], "y": via["y"]} for via in net["vias"]]}
            for net in traces["nets"]]


def differences(new, kept):
    """The names of the nets that are not the same in both, or are in one only."""
    def by_name(nets):
        return {net["name"]: [sorted(json.dumps(shape, sort_keys=True) for shape in net[kind]) for kind in ("segments", "vias")] for net in nets}
    new, kept = by_name(new), by_name(kept)
    return sorted(name for name in new.keys() | kept.keys() if new.get(name) != kept.get(name))


if __name__ == "__main__":
    kept = json.loads((HERE / "wires.json").read_text())["nets"]
    new = wires_of(json.loads(Path(sys.argv[1]).read_text()))
    different = differences(new, kept)
    print(json.dumps({"nets_kept": len(kept), "nets_new": len(new), "different": different}))
    sys.exit(bool(different))
