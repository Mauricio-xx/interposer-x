# synthetic_glass: a glass interposer

**An invented kit. It describes no real process, and nothing drawn with it can be fabricated.**

A passive interposer of glass, 300 um thick, with two copper metals on each face. Tapered copper holes
go through the glass. Dies stand on solder bumps on the front, balls sit on the back.

## What it is for

To test a tool on a body that is not silicon: thick, an insulator, with holes much wider than a via, and
with rules that keep holes and metal away from the edge of the glass.

| | |
| --- | --- |
| Metals M1, M2 on the front, BM1, BM2 on the back | 5 um thick, least width and space 10 um |
| Hole TGV (through-glass via) | 50 um across at the front, 29 um at the back, at least 100 um apart |
| Hole to the edge of the glass | at least 300 um; metal at least 160 um |
| Bump | 60 um across, at least 150 um from centre to centre |
| Ball pads | 225 um across, 400 um from centre to centre |

[provenance.json](provenance.json) has 73 rows: 28 values read, 26 calculated, 19 invented. Some of
them need care:

- The 300 um from a hole to the edge come from a simulation of another stack in a publication.
- The limit of 75 um for the layers on both faces together was given for glass 100 um thick.
- Invented are, among others, in the table above the width, space and thickness of the wires, the 50 um of the
  hole and the 160 um from metal to the edge, and besides them the size of the small vias, the opening of a bump,
  the thickness of the polymer, and the permittivity, loss and expansion of the glass.
- The hole is 6 times as deep as it is wide at the front, and 10.3 times at its narrow end. The limit of
  10 in the kit is held against the front; with the narrow end the hole would not keep it.

## Layers

| Layer | GDS |
| --- | --- |
| BM2 | 410/0 |
| BM1 | 412/0 |
| M1 | 420/0 |
| M2 | 422/0 |
| BV1 | 411/0 |
| TGV | 413/0 |
| V1 | 421/0 |
| TGVBack | 414/0 |
| FrontOpen | 430/0 |
| UBM | 431/0 |
| BackOpen | 432/0 |
| Outline | 433/0 |
| Text | 434/0 |
| BumpBody | 541/36 |

## What ran on it

- The example, 64 nets from a bump to a ball with one hole each: routed, drawn, all joined, no fault
  found by the kit's own rule deck (38 rules). It checks the taper of the hole and its distance to the edge too.
- Planted faults on both faces, each found by its rule.
- The assembly checks of IHP-Open-ADK v2026.12.1 on two dies, good and with faults.

## What was not run, and limits

- It did not go through a chiplet design flow, and it is not a complete package; see
  [the page of the three kits](../README.md).
- The assembly checks did not check the distance to a wire-bond pad (ASM.g): the kit has no such pad.
- The back metals have pads and small vias and no wires in the example.
- A tapered hole has no field in the routing file, which knows one width. The second width is in the
  values of the rule deck and in [facts.json](facts.json).
- Cracking, warpage and heat, which matter for glass, were not looked at.
- The rule deck can refuse a circle that is drawn properly when its corners are turned away from the axes.

How to run it: [the page of the three kits](../README.md#running).
