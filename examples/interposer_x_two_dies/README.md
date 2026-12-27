# Two dies on Interposer X

A routed layout on [Interposer X](../../INTERPOSER_X.md), an invented interposer: two dies side by side,
5 x 5 pads each, joined by 25 nets. The rows are reversed, so the nets cross. Nothing here can be
fabricated.

## What it shows

- The 25 nets are joined and none is shorted, read back from the drawing by `read_nets.py`.
- The rule deck of Interposer X finds nothing.
- The assembly checks of [IHP-Open-ADK](https://github.com/IHP-GmbH/IHP-Open-ADK) v2026.12.1, without a
  change to them, find nothing.
- Each fault that `faults.py` plants is found by its own rule, or by the net check.

## What it does not show

- **It did not go through a chiplet design flow.** The wires come from a router whose repository is not
  public, so you cannot route the example again. You can draw it from the wires and check it.
- The dies are pads without a circuit. In the layout each is an empty cell in its place.
- The good layout has no wire-bond pads, so the assembly rule on them (ASM.g) has nothing to look at
  there. A planted pad shows that the rule works.
- The wires use three of the four metals, not M1, so the rules on M1 and on V1 have nothing to look at
  here. The tests of Interposer X in `tests/` try them.
- There is no seal ring and no label.

## Files

| File | What it holds |
| --- | --- |
| `two_dies.chiplet` | The system: two dies, their places and the nets |
| `pads.json`, `wires.json` | The pads of the dies and what the router gave |
| `draw.py` | Draws the layout from them, with every size read from the files of Interposer X |
| `layout.gds`, `layout.boundaries.json` | The drawn layout and the outlines of the dies |
| `read_nets.py` | Follows the metal in the drawing and names open and shorted nets |
| `faults.py` | The planted faults |
| `test_two_dies.py` | The checks above |

## Running

Set up Python and KLayout as [INTERPOSER_X.md](../../INTERPOSER_X.md#installation) says. From the top of
the repository:

```
python examples/interposer_x_two_dies/draw.py new.gds
pytest examples/interposer_x_two_dies
```

The tests marked `adk` need a copy of the ADK, named by `ADK_ROOT` as in INTERPOSER_X.md, and are skipped
without one.
