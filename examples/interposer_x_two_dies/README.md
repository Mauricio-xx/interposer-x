# Two dies on Interposer X

A layout with its wires on [Interposer X](../../INTERPOSER_X.md), an invented interposer, which is a carrier
that joins several dies. Two dies stand side by side, each on 5 x 5 pads with a bump (a solder ball) on
every pad. There are 25 nets, each a pair of pads to be joined, one of each die. The rows are reversed, so
the nets cross. Nothing here can be fabricated.

## What it shows

- The 25 nets are joined and none is shorted, read back from the drawing by `read_nets.py`.
- The design rule check (DRC), which tests the widths, spaces and overlaps of what is drawn, finds
  nothing. Its rules are the rule deck of Interposer X.
- The assembly checks of [IHP-Open-ADK](https://github.com/IHP-GmbH/IHP-Open-ADK) v2026.12.1, without a
  change to them, find nothing. They look at the places of the dies and at their bumps.
- Each fault that `faults.py` plants is found by its own rule, or by the net check.

## What it does not show

- **It did not go through a chiplet design flow.** The wires come from
  [OpenROAD](https://github.com/The-OpenROAD-Project/OpenROAD), commit `dcf36133`, run by a program that is not
  part of this repository, so you cannot route the example again. You can draw it from the wires and check it.
- The dies are pads without a circuit. In the layout each is an empty cell in its place.
  `two_dies.chiplet` names `sg13g2`, a real process, as their technology, only because the bump method must name
  one. They are no dies of that process.
- The good layout has no wire-bond pads (pads for a thin wire instead of a bump), so the assembly rule on
  them (ASM.g) has nothing to look at there. A planted pad shows that the rule works.
- The wires use three of the four metals, not M1, so the rules on M1 and on V1 have nothing to look at
  here. The tests of Interposer X in `tests/` try them.
- There is no seal ring (the closed metal frame along the edge of a chip) and no label.

## Files

| File | What it holds |
| --- | --- |
| `two_dies.chiplet` | The system: two dies, their places and the nets |
| `pads.json`, `wires.json` | The pads of the dies and what the router gave |
| `draw.py` | Draws the layout from them, with every size read from the files of Interposer X |
| `layout.gds`, `layout.boundaries.json` | The drawn layout and the outlines of the dies |
| `read_nets.py` | Follows the metal in the drawing, from bump to bump, and names pads without metal, open nets and shorted nets |
| `faults.py` | The planted faults |
| `checks.py` | Runs the DRC and the assembly checks for the tests, and reads their reports |
| `test_two_dies.py` | The checks above |
| `test_system_file.py` | Compares `two_dies.chiplet` with the pads, the layout and the files of Interposer X |

## Running

Set up Python and KLayout as [INTERPOSER_X.md](../../INTERPOSER_X.md#installation) says. From the top of
the repository:

```
python examples/interposer_x_two_dies/draw.py new.gds
python examples/interposer_x_two_dies/read_nets.py new.gds
python libs.tech/klayout/tech/drc/run_drc.py --path new.gds
pytest examples/interposer_x_two_dies
```

1. `draw.py` prints nothing and writes two files: the layout `new.gds` and the outlines of the dies,
   `new.boundaries.json`.
2. `read_nets.py` follows the nets in `new.gds` and prints
   `{"nets": 25, "no_metal": [], "open": [], "shorted": []}`: 25 nets, no pad without its metal or
   the metal of its bump, no net in pieces and no two nets joined. A pad without its opening leaves its net open.
3. `run_drc.py` runs the DRC on `new.gds`. Its last line is `0 violations, report new_drc.lyrdb`; KLayout
   opens that report in its marker browser.
4. `pytest` checks the layout kept here, `layout.gds`, and the planted faults.

The tests marked `adk` need a copy of the ADK, named by `ADK_ROOT` as in INTERPOSER_X.md, and are skipped
without one.
