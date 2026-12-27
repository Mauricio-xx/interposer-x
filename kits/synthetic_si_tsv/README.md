# synthetic_si_tsv: silicon with through vias

**An invented kit. It describes no real process, and nothing drawn with it can be fabricated.**

A passive silicon interposer, 100 um thick, with three copper metals on the front and one on the back.
Copper vias go through the silicon. Dies stand on copper pillars on the front, balls sit on the back.

## What it is for

To test a tool on wiring that uses both faces: a net that starts at a die on the front, goes through the
body and ends at a ball on the back.

| | |
| --- | --- |
| Front metals M1, M2, M3 | 2 um thick, least width and space 4 um |
| Back metal BM1 | 5 um thick, least width and space 10 um |
| Through via TSV (through-silicon via) | 10 um across, at least 40 um apart |
| Pillar | 24 um across, at least 54 um from centre to centre |
| Ball pads | 240 um across, 500 um from centre to centre |

[provenance.json](provenance.json) has 80 rows: 44 values read, 24 calculated, 12 invented. Invented are, among
others, the 10 um that M1 wires of other nets stay away from a through via, and in the table above the width
and space of the back metal. M2 and M3 may cross above a through via, and do so in the example.

The width, space and thickness of the front wires, the rules of their vias and the polymer between them were taken together from one
publication, whose authors had no part in this kit and did not approve it.

The through via is drawn as a square and stands for a round one.

## Layers

| Layer | GDS |
| --- | --- |
| BM1 | 310/0 |
| M1 | 320/0 |
| M2 | 322/0 |
| M3 | 324/0 |
| TSV | 311/0 |
| V1 | 321/0 |
| V2 | 323/0 |
| FrontOpen | 330/0 |
| UBM | 331/0 |
| BackOpen | 332/0 |
| Outline | 333/0 |
| Text | 334/0 |
| PillarBody | 531/36 |

## What ran on it

- The example, 64 nets from a pillar to a ball with one through via each: routed, drawn, all joined, no
  fault found by the kit's own rule deck (34 rules).
- Planted faults on both faces, each found by its rule.
- The assembly checks of IHP-Open-ADK v2026.12.1 on two dies, good and with faults.

## What was not run, and limits

- It did not go through a chiplet design flow, and it is not a complete package; see
  [the page of the three kits](../README.md).
- The assembly checks did not check the distance to a wire-bond pad (ASM.g): the kit has no such pad.
- The back metal has ball pads and no wires in the example.
- The stack file has the front face only, because its format has no place for a back metal. The heights
  of the back are in [facts.json](facts.json).
- The resistance, inductance and capacitance of a through via are values from a publication, for a via
  100 um long. The one of this kit is 105.5 um long, which by its own resistivity gives 0.0232 Ohm instead
  of 0.022. Nothing here was simulated or measured.
- The rule on M1 beside a through via also flags a wire of the via's own net that leaves the 10 um and
  comes back into them.
- Between M1 and the silicon there are 2 um of oxide. The stack file has one insulator only, polyimide, and
  the kit gives no permittivity for the oxide, so a capacitance to the silicon cannot be taken from it.
- The rule deck can refuse a circle that is drawn properly when its corners are turned away from the axes.

How to run it: [the page of the three kits](../README.md#running).
