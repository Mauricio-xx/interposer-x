# 256 nets on Interposer X

Two dies on [Interposer X](../../INTERPOSER_X.md), an invented interposer, which is a carrier that joins
several dies. Each die has 16 x 16 pads, 150 um apart, with a bump (a solder ball) on every pad, and the dies
stand 200 um apart, the least that the rules of IHP-Open-ADK allow; Interposer X itself allows 120 um. There are 256 nets, each a pair of pads to be
joined, one of each die. The rows are reversed, so the nets cross. Nothing here can be fabricated.

[The example of two dies](../interposer_x_two_dies/README.md) is the small one, with planted faults. This one
is dense enough to be work for a router, and it has the commands to route it again, for a router that is
not public yet.

## What it shows

- A router joined all 256 nets at the widths and spaces of Interposer X, on its four metals, and none is
  shorted. The nets are read back from the drawing.
- The design rule check (DRC), which tests the widths, spaces and overlaps of what is drawn, finds nothing. Its
  rules are the rule deck of Interposer X.
- Every pad has its metal, its opening in the cover and the metal of its bump, one over the other. Without one of
  them its net would count as open.
- The assembly checks of [IHP-Open-ADK](https://github.com/IHP-GmbH/IHP-Open-ADK) find nothing. They
  look at the places of the dies and at their bumps.
- The wires can be made again and compared, net by net, with those kept here.

## What it does not show

- It did not go through a whole chiplet design flow. One router was run on it, and scripts of this repository
  draw and check the result.
- The dies are pads without a circuit, and no net is a supply. `ix_dense.chiplet` names `sg13g2`, a real process,
  as their technology, only because the bump method must name one. They are no dies of that process.
- Only the checks named above were made. Nothing was simulated: no signal, no voltage drop, no heat.
- There are no wire-bond pads (pads for a thin wire instead of a bump), so the assembly rule on them (ASM.g) has
  nothing to look at. There is no seal ring (the closed metal frame along the edge of a chip) and no label.
- One design was routed. Another one may need more rounds of the router, or not be routed at all.

## Files

| File | What it holds |
| --- | --- |
| `make_design.py` | Writes the next three |
| `ix_dense.chiplet` | The system: two dies, their places and the nets |
| `U1.pins.json`, `U2.pins.json` | The pads of each die, as the router reads them |
| `pads.json` | The same pads where they stand on the interposer |
| `wires.json` | The wires and vias that the router gave |
| `compare_wires.py` | Compares a new route with `wires.json`, net by net |
| `test_dense.py` | The checks above |

The layout is not kept here. `draw.py` and `read_nets.py` of the example of two dies draw and read this one too.

## Drawing and checking it

Set up Python and KLayout as [INTERPOSER_X.md](../../INTERPOSER_X.md#installation) says. From the top of the
repository:

```
python examples/interposer_x_two_dies/draw.py dense.gds examples/interposer_x_dense
python examples/interposer_x_two_dies/read_nets.py dense.gds examples/interposer_x_dense
python libs.tech/klayout/tech/drc/run_drc.py --path dense.gds
pytest examples/interposer_x_dense
```

`read_nets.py` prints `{"nets": 256, "no_metal": [], "open": [], "shorted": []}`, and the last line of `run_drc.py`
is `0 violations, report dense_drc.lyrdb`. The test marked `adk` needs a copy of the ADK, named by `ADK_ROOT`, and
is skipped without one.

## Routing it again

**This needs a router that is not public yet.** It is the program `interposer-pnr`, version 0.6.0, which has the
option `--rounds`. It will come with the next release of the ADK tools, a set of programs for chiplet design that
work with IHP-Open-ADK. That release is planned as v2027.01 and is not out yet; you can repeat the route when it is
public. The program calls [OpenROAD](https://github.com/The-OpenROAD-Project/OpenROAD). The wires here were made
with its commit `dcf36133`; another version of OpenROAD may give other wires.

From the top of the repository, with `OPENROAD` set to the path of the program `openroad`:

```
E=examples/interposer_x_dense
interposer-pnr --interposer-pdk-root . --interconnect-pdk-root . bumps \
    --chiplet $E/ix_dense.chiplet --pins U1=$E/U1.pins.json --pins U2=$E/U2.pins.json --out bumps.json
interposer-pnr --interposer-pdk-root . --interconnect-pdk-root . route \
    --chiplet $E/ix_dense.chiplet --tech libs.tech/adk/technology.json --bumps bumps.json \
    --rounds 64 --require-complete --timeout 14400 \
    --work-dir route --out traces.json --report route.json --log openroad.log
python $E/compare_wires.py traces.json
```

1. `bumps` writes where each pad stands on the interposer. It takes a second.
2. `route` took 55 and 64 minutes in two runs, and 450 MB of memory, on two processors of a busy machine. It names 14 places where wires
   were too near each other and says that a second pass of the router removed them. With 5 rounds, which is what
   the program takes without the option, it stopped with 231 violations left.
3. `compare_wires.py` prints `{"nets_kept": 256, "nets_new": 256, "different": []}` when every net has the same wires.
