# synthetic_rdl: organic layers without a substrate

**An invented kit. It describes no real process, and nothing drawn with it can be fabricated.**

Four copper metals in polymer (redistribution layers, RDL), 51 um thick in all, under dies that are held
by a mold body. There is no silicon and no glass below the wires. Dies stand on copper pillars on the top
metal, balls sit on the lowest one.

## What it is for

To test a tool on a carrier that has no substrate, and whose ball side is its own lowest metal.

| | |
| --- | --- |
| Metals M1 to M4 | 4 um thick, least width and space 4 um |
| Vias V1 to V3 | 8 um across, at least 4 um apart |
| Pillar | 20 um across, at least 55 um from centre to centre |
| Ball pads, on M1 | 240 um across, 500 um from centre to centre |
| Metal to the edge of the package | at least 50 um |
| Two dies | at least 100 um apart |

[provenance.json](provenance.json) has 67 rows: 29 values read, 29 calculated, 9 invented. The values
read come from several publications. The width and space of the wires and the size, space and enclosure of
the vias were taken together from one, with thinner copper than this kit has; its authors had no part in
this kit and did not approve it. Invented are, in the table above, the size of the ball pad, the distance of
metal to the edge and the distance of two dies.

The vias are drawn as squares.

## The substrate that is not there

The format of the stack file asks for a substrate. This technology has none, so the polymer under the
lowest metal, 7 um thick, takes its place in
[synthetic_rdl_stack.json](libs.tech/synthetic_rdl_stack.json). **This is a way around a gap in the
format, not a feature.** A tool that reads the file sees a substrate of polymer; it must not treat it as
a body that carries the wires.

## Its own distance between dies

[assembly_rules.json](libs.tech/adk/assembly_rules.json) states how near two dies may stand on this kit, and
how small a die may be. Without it the assembly checks of IHP-Open-ADK take 200 um, a number that says nothing
about this kit. The adapter of the kit asks for the file, so a version of the checks that does not know it
stops and does not use the wrong number. The version v2026.12.1 is such a one.

## Layers

| Layer | GDS |
| --- | --- |
| M1 | 610/0 |
| M2 | 612/0 |
| M3 | 614/0 |
| M4 | 616/0 |
| V1 | 611/0 |
| V2 | 613/0 |
| V3 | 615/0 |
| FrontOpen | 630/0 |
| UBM | 631/0 |
| BackOpen | 632/0 |
| Outline | 633/0 |
| Text | 634/0 |
| PillarBody | 551/36 |

The pins of M1 to M4 are on datatype 2 of the metal, such as 610/2. In KLayout,
[synthetic_rdl.lyp](libs.tech/klayout/tech/synthetic_rdl.lyp) names all layers.

## What ran on it

- The example, 64 nets from a pillar to a ball, with wires on all four metals: routed, drawn, all
  joined, no fault found by the kit's own rule deck (33 rules).
- Planted faults, each found by its rule.
- The assembly checks of IHP-Open-ADK on two dies, good and with faults. They ran with a development version
  that takes the kit's own distances. Two dies 100 um apart pass, and 99 um apart they do not.
- [Two dies joined by 17 nets](../../examples/two_frames_through_a_flow/README.md), through the steps of a chiplet
  design flow, with development versions of its tools: no fault found by the kit's rule deck and by the assembly
  checks, and all nets as intended.

## What was not run, and limits

- In that design flow no net reached a ball. No tool of the flow knows a pad on the lowest metal yet.
- Its manifest is written in version 2.0 of the package format, which no released tool reads yet. The pillar is
  said to fit dies of ihp-sg13g2; this is invented too. There are no current limits, and the balls are named
  in one sentence, because the format has no place for them. See [the page of the three kits](../README.md).
- The assembly checks did not check the distance to a wire-bond pad (ASM.g): the kit has no such pad.
- The mold body is in no file but [facts.json](facts.json): no format used here has a place for it.
- The shift of dies in the mold, warpage and heat were not looked at.
- There is no rule for vias on top of each other.
- The rule deck can refuse a circle that is drawn properly when its corners are turned away from the axes.

How to run it: [the page of the three kits](../README.md#running).
