# SPDX-License-Identifier: Apache-2.0
"""Compare a new route of the dense design, or of another one, with the wires that are kept, net by net.

    python compare_wires.py <traces.json> [<wires.json>]

<traces.json> is what `interposer-pnr route` writes. <wires.json> are the wires of another design, kept in the
same form. Two nets are the same when
they have the same wires, with layer, ends and width, and the same vias, with
place, layers and size. The order does not count, nor which end of a wire comes
first. A via of the kit's own size is written without a size, by the router and
here; the name the router gives it is not compared. A net that is there twice is
not the same as one that is there once. Exits 0 when every net is the same, 1 when
not.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def wires_of(traces):
    """The nets of a route in the form of wires.json."""
    return [{"name": net["name"], "segments": net["segments"],
             "vias": [{"between": [via["bottom_layer"], via["top_layer"]], "x": via["x"], "y": via["y"],
                       **({"size": via["size"]} if via.get("size") is not None else {})} for via in net["vias"]]}
            for net in traces["nets"]]


def differences(new, kept):
    """The names of the nets that are not the same in both, or are in one only."""
    def wire(shape):
        ends = sorted([(shape["x0"], shape["y0"]), (shape["x1"], shape["y1"])])
        return {**{key: value for key, value in shape.items() if key not in ("x0", "y0", "x1", "y1")}, "ends": ends}

    def by_name(nets):
        found = {}
        for net in nets:
            shapes = [*map(wire, net["segments"]), *net["vias"]]
            found.setdefault(net["name"], []).append(sorted(json.dumps(shape, sort_keys=True) for shape in shapes))
        return found
    new, kept = by_name(new), by_name(kept)
    return sorted(name for name in new.keys() | kept.keys() if new.get(name) != kept.get(name))


if __name__ == "__main__":
    kept = json.loads(Path(sys.argv[2] if len(sys.argv) > 2 else HERE / "wires.json").read_text())["nets"]
    new = wires_of(json.loads(Path(sys.argv[1]).read_text()))
    different = differences(new, kept)
    print(json.dumps({"nets_kept": len(kept), "nets_new": len(new), "different": different}))
    sys.exit(bool(different))
