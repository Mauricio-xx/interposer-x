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
| Through via TSV | 10 um across, at least 40 um apart |
| Pillar | 24 um across, at least 54 um from centre to centre |
| Ball pads | 240 um across, 500 um from centre to centre |

[provenance.json](provenance.json) has 81 rows: 44 values read, 23 calculated, 14 invented. Invented are, among
others, the 10 um that wires of other nets stay away from a through via, and the width and space of the
back metal.

## What ran on it

- The example, 64 nets from a pillar to a ball with one through via each: routed, drawn, all joined, no
  marker of the kit's own deck (33 rules).
- Planted faults on both faces, each found by its rule.
- The assembly checks of IHP-Open-ADK v2026.12.1 on two dies, good and with faults.

## What did not

- It did not go through a chiplet design flow, and it is not a complete package; see
  [the page of the three kits](../README.md).
- The back metal has ball pads and no wires in the example.
- The stack file has the front face only, because its format has no place for a back metal. The heights
  of the back are in [facts.json](facts.json).
- The resistance, inductance and capacitance of a through via are values from a publication. Nothing
  here was simulated or measured.

How to run it: [the page of the three kits](../README.md#running).
