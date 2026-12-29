# Through vias, glass and organic layers

Three small design kits of interposers that do not exist. Each is invented: it describes no real
process, and nothing drawn with it can be fabricated. Each was made to ask one question of a tool
that [Interposer X](../INTERPOSER_X.md), a silicon interposer with wires on one face, does not ask.

Bumps, or copper pillars, join a die to the front of the interposer. Balls join its back to a board.
"Carrier" is another word for the interposer that carries the dies.

| Kit | The question it asks |
| --- | --- |
| [synthetic_si_tsv](synthetic_si_tsv/README.md) | Can a net go from a die on the front, through the silicon, to a ball on the back? |
| [synthetic_glass](synthetic_glass/README.md) | Does the same work with a thick body that is not silicon, with wide tapered holes and rules at the edge of the glass? |
| [synthetic_rdl](synthetic_rdl/README.md) | What does a tool do with a carrier that has no substrate, only metals in polymer? |

## How far they go

Each kit has one example: 64 bumps of one die, each joined to one ball on the other face. What was
done with it, on each of the three kits:

- [OpenROAD](https://github.com/The-OpenROAD-Project/OpenROAD) routed it, with no rule broken by the
  router's own check;
- it was drawn as a layout, and the nets were read back from the drawing: 64 of 64 joined, none
  shorted;
- the kit's own rule deck, the script of its design rule check, finds nothing in the layout, and finds
  each fault that the tests plant.

It has one die. So for the assembly rules the tests draw small layouts of two dies, with bumps and balls and
without wires. On each of the three kits:

- the assembly checks of [IHP-Open-ADK](https://github.com/IHP-GmbH/IHP-Open-ADK), v2026.12.1 for the first
  two kits and a development version for synthetic_rdl, accept a good assembly of two dies and find the planted
  faults. Six of their seven
  rules ran. The seventh, ASM.g, is the distance from a die to a wire-bond pad; these kits have no such
  pad, and the checks report the rule as not applicable.

What was not done:

- **synthetic_si_tsv and synthetic_glass did not go through a chiplet design flow.**
  [One small design](../examples/two_frames_through_a_flow/README.md) on synthetic_rdl did, with development versions
  of the tools and without its balls. The example in each kit was routed and drawn with the scripts in `tools/`.
- synthetic_si_tsv and synthetic_glass are not complete packages. The package check of
  [chiplet-system-spec](https://github.com/IHP-GmbH/chiplet-system-spec) v2026.12.1 has three sets: for
  geometry and assembly (A), for automated design (B) and for analysis (C). These two pass none of them.
  Seven entries are missing in `technology.json`: the layer sheet, the outer connection (how the
  interposer is joined to the outside) and the occupied layer pairs (the GDS numbers the kit uses) for A;
  the rule deck, the fill (metal added to even out its density) and the seal ring (a closed metal frame along
  the edge) for B; the current limits for C. The rule deck exists, the
  manifest does not name it.
- synthetic_rdl has these entries, without the current limits. It is written in version 2.0 of the package
  format, which no released tool reads yet, and it says of its balls only that they are there.
- A layout export that takes the interposer from its kit, as the KiCad export of the design flow does, refuses
  synthetic_si_tsv and synthetic_glass. It needs the layer sheet, which they could add, and the outer connection.
  Version 1 of the package format knows only wire bonds there, and these kits reach the outside through balls on the
  back. Version 2.0 lets a package say that its outer connection is not described, as synthetic_rdl does, and a
  development version of the export takes that kit.
- The first two have no board template for KiCad, and no layer file for KLayout. Each kit's page lists its layers.
- Their bumps name no die technology, and a flow that looks for one mounts no die on them.
- Nothing was simulated: no signal, no heat, no warpage.
- The assembly checks see the edges of the dies and the bumps under them. They see no through via, no
  wire and no ball. A fault in those is for the kit's own deck or for the net check.
- The rule decks of the three kits come from one another, and so do their tests. They are not three
  independent pieces of work.

## Where the numbers come from

`provenance.json` in each kit has one row for each value: *read* in an open publication, with its
address; *calculated* from other rows, with the formula; or *invented*, with the reason. The list
`publications` in the same file gives the title, the authors and the year of each source, and the rows that
were read from it.

The rules of the front wires of synthetic_si_tsv (width, space, thickness, via, and the polymer between the
metals) were taken together from
one publication, and so were the width, space and vias of synthetic_rdl. The rest of each kit comes from
other publications or is invented, so the whole describes no process that exists. The authors of the
publications had no part in these kits and did not approve them. The kits are invented: no company named in
those lists has anything to do with them, and no kit describes a product of theirs.

`tools/check_numbers.py` holds every number in the kit's JSON files, in the adapter of its bump or pillar
and in the 3D fragment against these rows. Layer numbers are
names and have no row; the tests compare them between the files.

`facts.json` lists what the kit knows and the file formats used here have no place for, such as the
height of a back metal or the length of a through via. It is a list for people, not a format.

## Files of a kit

| Path | What it holds |
| --- | --- |
| `libs.tech/adk/technology.json` | Technology manifest, the entry point |
| `libs.tech/adk/routing/` | Metals, vias, their sizes and GDS layers, for the router |
| `libs.tech/*_stack.json` | Physical stack of the front face |
| `libs.tech/klayout/tech/drc/` | The rule deck and the values that only it needs |
| `libs.tech/klayout/python/` | Python functions that draw the bump site and the ball pad, with its through via or hole where the kit has one |
| `libs.tech/chiplet_studio/stackup_fragments/` | The body of the bump or pillar for a 3D view |
| `interconnect/manifest/` | The bump or pillar and its rules; a path in this file counts from the folder of the kit |
| `adk/` | Two short scripts (adapters) that give the assembly checks the layers and limits of the kit, and their registry |
| `example/` | The nets, the wires as the router wrote them (a DEF file) and the layout |
| `provenance.json`, `facts.json` | See above |

## Running

Set up Python and KLayout as [INTERPOSER_X.md](../INTERPOSER_X.md#installation) says. From the top of
the repository, check the layout that is in a kit:

```
klayout -b -r kits/synthetic_glass/libs.tech/klayout/tech/drc/synthetic_glass.drc \
        -rd input=kits/synthetic_glass/example/layout.gds -rd report=glass.lyrdb
```

KLayout exits 0 whether it finds faults or not; they are in the report, `glass.lyrdb`, in the folder you
are in. To read it, open the layout in KLayout and load the report with Tools > Marker Browser; a layout
without faults has no entry there. A layout without a shape on any layer of the kit is refused.

To route the example again, draw it, read its nets back and run the deck, with OpenROAD on `PATH`:

```
python kits/tools/run_example.py kits/synthetic_glass new_folder
```

It exits 0 when the router leaves no violation, every net is joined, none is shorted and the deck finds
nothing, and says whether the layout is the one in the kit. KLayout warns that it ignores `OUTLINE`; this is
expected, the script draws the outline itself.

Use OpenROAD built from commit `dcf36133`, as was done here. Another version may choose other wires, or
fail: with commit `b16bda7e` the glass example stops in the global routing (GRT-0076). No test needs
OpenROAD.

The tests:

```
pytest kits/tests
```

They plant faults in the layouts and in the data and look for the rule that flags each one. The tests
marked `adk` need a copy of the ADK, named by `ADK_ROOT` as in INTERPOSER_X.md, and are skipped without
one. The whole set takes several minutes; `-k` picks a part, for example `-k synthetic_glass`.
