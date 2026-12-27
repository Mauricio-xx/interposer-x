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
| Hole TGV | 50 um across at the front, 29 um at the back, at least 100 um apart |
| Hole to the edge of the glass | at least 300 um; metal at least 160 um |
| Bump | 60 um across, at least 150 um from centre to centre |
| Ball pads | 225 um across, 400 um from centre to centre |

[provenance.json](provenance.json) has 73 rows: 25 values read, 26 calculated, 22 invented. Three of
them need care:

- The 300 um from a hole to the edge come from a simulation of another stack in a publication.
- The limit of 75 um for the layers on both faces together was given for glass 100 um thick.
- The width and space of the wires and the size of the small vias are invented.

## What ran on it

- The example, 64 nets from a bump to a ball with one hole each: routed, drawn, all joined, no marker of
  the kit's own deck (37 rules). It checks the taper of the hole and its distance to the edge too.
- Planted faults on both faces, each found by its rule.
- The assembly checks of IHP-Open-ADK v2026.12.1 on two dies, good and with faults. In the first set 5
  of 8 cases came out as expected: the drawn dies were too narrow for the bumps of this kit. The dies
  were drawn wider, and then all 8 did. The kit and the checks were not changed for it.

## What did not

- It did not go through a chiplet design flow, and it is not a complete package; see
  [the page of the three kits](../README.md).
- The back metals have pads and small vias and no wires in the example.
- A tapered hole has no field in the routing file, which knows one width. The second width is in the
  values of the rule deck and in [facts.json](facts.json).
- Cracking, warpage and heat, which matter for glass, were not looked at.

How to run it: [the page of the three kits](../README.md#running).
