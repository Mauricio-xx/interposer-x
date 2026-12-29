# Interposer X technology

Interposer X is the passive silicon interposer of process X, written as an open design kit so that
a chiplet design flow can be tested on a second interposer technology. In the files of this
repository, "carrier" means the interposer that carries the dies.

Process X is fictional and illustrative only. This document is the whole of its definition; it
describes no real process, and nothing drawn with it can be fabricated. It is a personal
demonstrator of its author, not a product or an offer of IHP. The files of this repository follow
this document; the tests compare its tables of rules, vias, current limits, film heights and bump
values with them.

## What it is

The general shape (aluminium routing metals, a thick top metal, passivation with pad openings)
is common to many processes, among them the public open PDKs gf180mcu and sky130.

- Technology id: `interposer_x`.
- Roles: `carrier` only. No devices, no TSVs, no backside processing.
- Licence: Apache-2.0.
- Database unit 0.001 um, manufacturing grid 0.005 um.

## Physical stack

z = 0 at the substrate top. The dimensions were chosen for this example, to be plausible; the
material constants are textbook values.

| Film | Material | z bottom (um) | z top (um) | Thickness (um) |
|---|---|---|---|---|
| Substrate | Si, eps_r 11.9 | -300.0 | 0.0 | 300.0 |
| Base oxide | SiO2, eps_r 4.0 | 0.0 | 1.0 | 1.0 |
| M1 | Al | 1.0 | 1.6 | 0.6 |
| M2 | Al | 2.4 | 3.0 | 0.6 |
| M3 | Al | 3.8 | 4.6 | 0.8 |
| TM (top metal) | Al | 5.6 | 8.6 | 3.0 |
| Passivation oxide | SiO2, eps_r 4.0 | 8.6 | 9.1 | 0.5 |
| Passivation nitride | SiN, eps_r 7.0 | 9.1 | 9.8 | 0.7 |

The attach plane, on which the bumps stand (`beol.attachment_surface_z_um`), is the top of TM,
8.6 um. The interposer body is the substrate plus everything up to that plane, 308.6 um. It is not
a value of its own: tools compute it from the stack file, and the KiCad board gets it from
`tools/kicad_template.py`. Oxide fills every gap between metals.

## Layers

The GDS numbers of the mask layers lie between 110 and 125 and were chosen for this example. They are
not unique: SG13G2, whose dies `x_sbump` mounts, uses 110/0 to 116/0 and 125/0 for other layers. Run
the rule deck of this repository on the interposer layout alone, not on one with the dies merged in.

| Name | Purpose | GDS | Used for |
|---|---|---|---|
| M1 | drawing, pin | 110/0, 110/2 | routing |
| V1 | drawing | 111/0 | M1 to M2 |
| M2 | drawing, pin | 112/0, 112/2 | routing |
| V2 | drawing | 113/0 | M2 to M3 |
| M3 | drawing, pin | 114/0, 114/2 | routing |
| TV | drawing | 115/0 | M3 to TM |
| TM | drawing, pin | 116/0, 116/2 | routing, bump pads, wire-bond pads |
| PadOpen | drawing | 120/0 | passivation opening over TM |
| UBM | drawing | 121/0 | under-bump metal, marks a bump site |
| Outline | drawing | 122/0 | interposer outline |
| SealRing | drawing | 123/0 | seal ring marker |
| Text | drawing | 125/0 | labels |

The solder ball has the number 530/36, `XSolderBall`, for 3D views only; it is not a mask layer.

## Routing rules

| Layer | Min width | Min space | Max width | Sheet resistance |
|---|---|---|---|---|
| M1 | 1.0 | 1.0 | 30 | 0.047 ohm/sq |
| M2 | 1.0 | 1.0 | 30 | 0.047 ohm/sq |
| M3 | 1.5 | 1.5 | 30 | 0.035 ohm/sq |
| TM | 4.0 | 4.0 | 100 | 0.0093 ohm/sq |

Sheet resistances follow from aluminium resistivity (2.8e-8 ohm m) over the thickness above.
Routing pitch is minimum width plus minimum space.

| Via | Cut size (exact) | Min cut space | Enclosure below | Enclosure above | Resistance |
|---|---|---|---|---|---|
| V1 | 1.0 x 1.0 | 1.0 | 0.3 | 0.3 | 0.4 ohm/cut |
| V2 | 1.0 x 1.0 | 1.0 | 0.3 | 0.3 | 0.4 ohm/cut |
| TV | 2.0 x 2.0 | 2.0 | 0.5 | 1.0 | 0.1 ohm/cut |

Electromigration limits, for checks of the current. They hold for the average direct current at 100 degrees
Celsius, for a life of 10 years with 0.1 percent failures. The limits and these conditions are invented:

| Layer or via | Current limit |
|---|---|
| M1 | 1.0 mA/um |
| M2 | 1.0 mA/um |
| M3 | 1.3 mA/um |
| TM | 5.0 mA/um |
| V1 | 0.5 mA/cut |
| V2 | 0.5 mA/cut |
| TV | 2.0 mA/cut |

## Attachment: the process X solder bump

One fictional attach method, `x_sbump`, a 90 um solder ball on a UBM pad, registered in the
repository's own interconnect method registry. The registry has the format of
[IHP-Interconnect-IntM4TM2](https://github.com/IHP-GmbH/IHP-Interconnect-IntM4TM2), in its version
1.1. Its entry `x_sbump_anchor` (a "fab anchor" in that format) says which layers of this interposer the bump
stands on, and names the ADK adapter `interposer_x`.
It lists one die technology, `sg13g2` (`die_processes`), the open IHP SG13G2 process, so that the
example has a real die technology to name. That is a setting of the example and does not say that
such a die can be mounted on a real interposer. A method that names no die technology mounts no
die, so a die of another technology needs its id added there first.

| Fact | Value |
|---|---|
| Bump site | UBM (121/0) and PadOpen (120/0) overlap, on TM |
| Passivation opening | 75 um square |
| TM enclosure of the opening | 10 um, so a 95 um TM pad |
| UBM enclosure of the opening | 5 um |
| Ball diameter, height as drawn | 90 um, 70 um |
| Min pitch (IXN_pitch) | 150 um |
| Min edge-to-edge space (IXN_spacing) | 75 um |
| Pad size for the pitch check (IXN_pad_size) | 75 um |
| Min space to the seal ring (Xbump_d) | 50 um |

The space to the seal ring is edge to edge, from the edge of the bump site (the opening, not the
TM pad) to the SealRing marker; a site on the ring breaks it too. It is the one rule value of the
bump site that the method registry does not carry, so it has a file of its own,
`libs.tech/klayout/tech/drc/rule_decks/x_sbump_rules.json`, under the rule name `Xbump_d`: a tool
that draws the pads under the bumps reads it there, and the deck's PAD.g checks the same value.

The material is called "XSolder" so that nothing reads as a real alloy datasheet.

## External connection

Wire bond: a TM pad with a PadOpen opening and no UBM, a 70 um opening in a 90 um square TM pad
(PAD.a holds every opening to 10 um of TM, bump or wire bond).
The manifest declares `external.wire_bond` with pad layer TM and opening layer PadOpen.
The ADK adapter declares the same pads for the rule on their distance from a die, ASM.g.

## Rule deck

A small KLayout deck for the design rule check, with its own runner. It has 34 rules, each with a test layout
that breaks it:

- least width, least space and largest width of M1, M2, M3 and TM (M1.a to M1.c, and so on to TM.c);
- exact cut size, cut space and both enclosures on V1, V2, TV (V1.a to V1.d, and so on to TV.d);
- PadOpen enclosed by TM by 10 um (PAD.a); every PadOpen opening square (PAD.f); UBM only over PadOpen (PAD.b),
  and exactly PadOpen grown by 5 um (PAD.c);
- a bump site (PadOpen and UBM) is a 75 um square (PAD.e), and bump sites are 75 um apart edge to edge,
  the 150 um pitch (PAD.d);
- a bump site is at least 50 um from the seal ring, edge to edge (PAD.g);
- exactly one shape on Outline (OUT.b), every other shape inside it (OUT.a), and all on the 5 nm
  grid (GRID.a), on every polygon layer, pin layers included. Text carries labels only and is not checked.

No density rule and no fill (`fill: none`).

## Cells

A small KLayout Python library, `InterposerX`, with three parameterised cells:

- `bondpad`, a wire-bond pad. Its parameter `size` is the side of the square TM pad, 90 um by
  default, held between 30 and 100 um (the smallest pad with a 10 um opening, and the widest TM);
  the opening is the 10 um enclosure inside it.
- `bumppad`, TM, PadOpen and UBM for one bump site. Its parameters `opening`, `tm_enclosure` and
  `ubm_enclosure` take the method's `passiv_opening_um`, `tm2_enclosure_um` and
  `ubm_enclosure_um`, and default to those of `x_sbump`. The names of the method's values come from
  the shared format: `tm2_enclosure_um` is the enclosure by the top metal, here TM.
- `sealring`, a closed ring on M1 to TM with stacked vias, plus the SealRing marker.

The manifest names the library and the bond pad in `pcells`. Its `seal_ring` is `none`: a flow adds no
ring by itself, and the cell is there for a layout drawn by hand.

## Adapters for the assembly design kit (ADK)

The [IHP-Open-ADK](https://github.com/IHP-GmbH/IHP-Open-ADK) holds the assembly rules. These files tell
it about Interposer X, and give it the distances of this kit in place of its own:

- `libs.tech/adk/assembly_rules.json`: the three numbers of the table below. The ADK's checks take the file with
  `--assembly-rules`. The adapter stops them when they are started without it, so the ADK's own 200 um between two dies
  is never used in its place. IHP-Open-ADK v2026.12.1 does not know that option and stops.
- `adk/interposer/interposer_x.drc`: `chiplet_attachment_input` = UBM and PadOpen intersection. It
  sets no limit itself. `wire_bond_pad_input` = PadOpen without UBM, for the rule ASM.g.
- `adk/interconnect/x_sbump.drc`: the three IXN keys from the table above.
- `adk/registry.json`: an `adk-registry` 1.0 file that registers both ids and the folder of this kit, for
  `$ADK_REGISTRY_DIR`, so the ADK itself changes nothing.

| Rule | Value |
|---|---|
| Smallest distance between two dies (ASM_b) | 120 um, invented |
| Smallest area of a die (ASM_e) | 10000 um2, the number the ADK uses |
| Smallest distance from the edge of a die to a wire-bond pad (ASM_g) | 200 um, the number the ADK uses |

## What the tests prove

1. The technology package validator of
   [chiplet-system-spec](https://github.com/IHP-GmbH/chiplet-system-spec) accepts the repository, with
   its own method registry, for its three uses: geometry and assembly (A), automated design (B) and
   analysis (C). It reports no findings and no notes.
2. Every DRC rule fires on its known-bad layout and stays silent on the known-good one. The outline and
   grid rules read every layer of the layer sheet that holds shapes.
3. The layer sheet, the `.lyp`, the descriptor and the decks agree, and the manifest's occupied
   pairs are recomputed by a test in the repository, which `measured_by` names.
4. The ADK assembly DRC, selected with `--interposer-adapter interposer_x` and
   `--interconnect-adapter x_sbump` through `$ADK_REGISTRY_DIR`, and with the kit's `--assembly-rules`, gives the
   expected verdicts on
   good two-die layouts and on four with one fault each. The test draws them, each with the file that
   lists the die outlines. The deck of this repository, on a good one and on the three without a
   wire-bond pad fault, reports only the bumps that are too close, because it knows no dies.
5. The rule values agree wherever they are written: the routing descriptor, the deck rows, the
   test layouts and the tables of this document, and the bump values of the interconnect
   registry, the rule values file, the deck, the cells and this document.
6. The pytest suite runs from a clean clone in a venv with KLayout and the chiplet format
   reference implementation; the package and ADK tests say so when they skip.
