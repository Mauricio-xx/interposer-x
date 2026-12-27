# synthetic_rdl: organic layers without a substrate

**An invented kit. It describes no real process, and nothing drawn with it can be fabricated.**

Four copper metals in polymer, 51 um thick in all, under dies that are held by a mold body. There is no
silicon and no glass below the wires. Dies stand on copper pillars on the top metal, balls sit on the
lowest one.

## What it is for

To test a tool on a carrier that has no substrate, and whose ball side is its own lowest metal.

| | |
| --- | --- |
| Metals M1 to M4 | 4 um thick, least width and space 4 um |
| Vias V1 to V3 | 8 um across, at least 4 um apart |
| Pillar | 20 um across, at least 55 um from centre to centre |
| Ball pads, on M1 | 240 um across, 500 um from centre to centre |
| Metal to the edge of the package | at least 50 um |

[provenance.json](provenance.json) has 65 rows: 28 values read, 29 calculated, 8 invented. The values
read come from several publications. The line widths come from one with thinner copper than this kit has.

## The substrate that is not there

The format of the stack file asks for a substrate. This technology has none, so the polymer under the
lowest metal, 7 um thick, takes its place in
[synthetic_rdl_stack.json](libs.tech/synthetic_rdl_stack.json). **This is a way around a gap in the
format, not a feature.** A tool that reads the file sees a substrate of polymer; it must not treat it as
a body that carries the wires.

## What ran on it

- The example, 64 nets from a pillar to a ball, with wires on all four metals: routed, drawn, all
  joined, no marker of the kit's own deck (32 rules).
- Planted faults, each found by its rule.
- The assembly checks of IHP-Open-ADK v2026.12.1 on two dies, good and with faults.

## What did not

- It did not go through a chiplet design flow, and it is not a complete package; see
  [the page of the three kits](../README.md).
- The mold body is in no file but [facts.json](facts.json): no format used here has a place for it.
- The shift of dies in the mold, warpage and heat were not looked at.
- There is no rule for vias on top of each other.

How to run it: [the page of the three kits](../README.md#running).
