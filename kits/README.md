# Through vias, glass and organic layers

Three small design kits of interposers that do not exist. Each is invented: it describes no real
process, and nothing drawn with it can be fabricated. Each was made to ask one question of a tool
that [Interposer X](../INTERPOSER_X.md), a silicon interposer with wires on one face, does not ask.

| Kit | The question it asks |
| --- | --- |
| [synthetic_si_tsv](synthetic_si_tsv/README.md) | Can a net go from a die on the front, through the silicon, to a ball on the back? |
| [synthetic_glass](synthetic_glass/README.md) | Does the same work with a thick body that is not silicon, with wide tapered holes and rules at the edge of the glass? |
| [synthetic_rdl](synthetic_rdl/README.md) | What does a tool do with a carrier that has no substrate, only metals in polymer? |

## How far they go

Each kit has one example: 64 bumps of one die, each joined to one ball on the other face. What was
done with it, on all three kits:

- [OpenROAD](https://github.com/The-OpenROAD-Project/OpenROAD) routed it, with no rule broken by the
  router's own check;
- it was drawn as a layout, and the nets were read back from the drawing: 64 of 64 joined, none
  shorted;
- the kit's own rule deck finds nothing in the layout, and finds each fault that the tests plant;
- the assembly checks of [IHP-Open-ADK](https://github.com/IHP-GmbH/IHP-Open-ADK) v2026.12.1, without
  a change to them, accept a good assembly of two dies and find the planted faults.

What was not done, on any of the three:

- **No kit here went through a chiplet design flow.** The example was routed and drawn with the
  scripts in `tools/`.
- They are not complete packages. The package check of
  [chiplet-system-spec](https://github.com/IHP-GmbH/chiplet-system-spec) v2026.12.1 passes neither its
  set A nor its set B: `technology.json` declares no layer sheet, no outer connection, no occupied layer
  pairs, no rule deck, no fill and no seal ring. The rule deck exists, the manifest does not name it.
- Nothing was simulated: no signal, no heat, no warpage.
- The assembly checks see the edges of the dies and the bumps under them. They see no through via, no
  wire and no ball. A fault in those is for the kit's own deck or for the net check.
- The rule decks of the three kits come from one another, and so do their tests. They are not three
  independent pieces of work.

## Where the numbers come from

`provenance.json` in each kit has one row for each value: *read* in an open publication, with its
address; *calculated* from other rows, with the formula; or *invented*, with the reason. Different
values come from different publications, so together they describe no process that exists.
`tools/check_numbers.py` holds every number in the kit's data files against these rows.

`facts.json` lists what the kit knows and the file formats used here have no place for, such as the
height of a back metal or the length of a through via. It is a list for people, not a format.

## Files of a kit

| Path | What it holds |
| --- | --- |
| `libs.tech/adk/technology.json` | Technology manifest, the entry point |
| `libs.tech/adk/routing/` | Metals, vias, their sizes and GDS layers, for the router |
| `libs.tech/*_stack.json` | Physical stack of the front face |
| `libs.tech/klayout/tech/drc/` | The rule deck and the values that only it needs |
| `libs.tech/klayout/python/` | Bump site, ball pad and via as KLayout cells |
| `interconnect/manifest/` | The bump or pillar and its rules |
| `adk/` | Two adapters for the assembly checks, and their registry |
| `example/` | The nets, the routed DEF file and the layout |
| `provenance.json`, `facts.json` | See above |

## Running

Set up Python and KLayout as [INTERPOSER_X.md](../INTERPOSER_X.md#installation) says. From the top of
the repository, check the layout that is in a kit:

```
klayout -b -r kits/synthetic_glass/libs.tech/klayout/tech/drc/synthetic_glass.drc \
        -rd input=kits/synthetic_glass/example/layout.gds -rd report=glass.lyrdb
```

KLayout exits 0 whether it finds faults or not; they are in the report. To route the example again,
draw it, read its nets back and run the deck, with OpenROAD on `PATH`:

```
python kits/tools/run_example.py kits/synthetic_glass new_folder
```

It exits 0 when every net is joined, none is shorted and the deck finds nothing, and says whether the
layout is the one in the kit. Another version of OpenROAD may choose other wires. The one used here was
built from commit `dcf36133`; no test needs OpenROAD.

The tests:

```
pytest kits/tests
```

They plant faults in the layouts and in the data and look for the rule that names each one. The tests
marked `adk` need a copy of the ADK, named by `ADK_ROOT` as in INTERPOSER_X.md, and are skipped without
one. The whole set takes several minutes; `-k` picks a part, for example `-k synthetic_glass`.
