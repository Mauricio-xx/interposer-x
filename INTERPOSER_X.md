# Interposer X

Interposer X is an open design kit for a silicon interposer that does not exist. Its process,
"process X", is fictional: its layers, dimensions and limits were chosen for this example. It
describes no real process, and nothing drawn with it can be fabricated. It is a personal
demonstrator of its author, not a product or an offer of IHP, the research institute whose open design
kits are mentioned here.

## Why it exists

An assembly design kit (ADK) holds the rules for placing several dies on one interposer. Such rules
should work for more than one interposer. With a single interposer at hand, nobody can tell whether
they do.

Interposer X is a second technology to test this with. It has its own layers, stack, rules, cells
and rule deck (the script of its design rule check, DRC), in the same open file formats as [OpenIntM4TM2](https://github.com/IHP-GmbH/OpenIntM4TM2),
the public design kit of a real interposer. A tool with the layer names, layer numbers or limits of
one interposer built in fails here or gives a wrong result, and so the assumption can be found.

It is useful for:

- checking that the assembly rules of [IHP-Open-ADK](https://github.com/IHP-GmbH/IHP-Open-ADK) run
  on another interposer without a change to the ADK;
- finding places where a design tool depends on one technology;
- seeing, in a small example, which files describe an interposer technology to a design flow;
- teaching, where a small kit that can be shared freely is needed.

## What it does not show

- It is not a second real process. A check that passes here says something about the tools,
  and nothing about manufacturing.
- The package is not made of data only. The rule deck, the ADK adapters and the cell library are
  scripts; the layers, limits, stack and routing description are data.
- [One system](examples/two_frames_through_a_flow/README.md) went through a chiplet design flow on it, with
  development versions of the tools that are not released, so you cannot repeat that run yet. The system was two dies
  with pads and no circuit, joined by 17 nets. The run went from the system file to the comparison of the drawn connections with the intended ones
  (assembly LVS), and nobody reviewed or signed it. It had no metal fill, no seal ring, no wire-bond pads and no
  files for a fab, so it says nothing about those.
- The other two examples, [two dies](examples/interposer_x_two_dies/README.md)
  and [a denser one](examples/interposer_x_dense/README.md), were drawn with scripts of this repository, and only
  single steps of a flow were run on them.
- It is the same kind of interposer as OpenIntM4TM2: silicon, with four aluminium metals on one face
  and no through vias. It does not show whether a tool works with another number of layers, another
  substrate, or wiring on both faces.
- Its values are plausible, not optimized or measured. Some are the same as in public design kits,
  for example the 10 um of metal around a bump opening and the 50 um from a bump to the seal ring (a closed
  ring of metal along the edge). Do not use them as a reference for a real design.
- It has metals, vias, pads, bump sites and a seal ring: no devices, no through-silicon vias and no
  backside processing.

The whole definition is [docs/technology.md](docs/technology.md). The tests compare its tables of
rules, vias, current limits, film heights and bump values with the files that use them, and those
files with each other.

## Contents

| Path | What it holds |
| --- | --- |
| `libs.tech/adk/technology.json` | Technology manifest, the entry point of the package |
| `libs.tech/adk/routing/` | Routing descriptor: metals, vias, GDS layer map, and the layers a die is joined to |
| `libs.tech/adk/profiles/` | Wire-bond profile: the layers of an outer pad and of the outline |
| `libs.tech/adk/em_limits.json` | Electromigration current limits per metal and via |
| `libs.tech/interposer_x_stack.json` | Physical stack: substrate, metals, dielectric, passivation |
| `libs.tech/klayout/tech/` | Layer sheet, `.lyp`, `.lyt` and the rule deck with its runner |
| `libs.tech/klayout/python/interposer_x_pycells/` | `InterposerX` cell library: bondpad, bumppad, sealring |
| `libs.tech/klayout/python/*.py` | Two modules for a tool that writes a layout from a board, copied unchanged, see `COPIED.md` there; nothing in this repository uses them |
| `libs.tech/kicad/` | KiCad board, project and rules template, written by `tools/kicad_template.py`, which does the same for another kit with `--kit` |
| `libs.tech/chiplet_studio/stackup_fragments/` | 3D stack fragment of the solder bump, for the viewer Chiplet Studio |
| `manifest/interconnect_methods.json` | The ways to join a die to the interposer; here one, the `x_sbump` solder bump |
| `libs.tech/adk/assembly_rules.json` | How near two dies may stand, how small a die may be, and how near a die a wire-bond pad may stand |
| `adk/` | Two short scripts (adapters) that give the assembly rules the layers and limits of this kit, and their registry |
| `examples/interposer_x_two_dies/` | Two dies, routed and drawn, with their checks |
| `examples/interposer_x_dense/` | Two dies with 256 nets, their wires, and the commands that route them again with a router that is not public yet |
| `tests/` | The pytest suite |

## Installation

You need Python 3.11 or newer and [KLayout](https://www.klayout.de) 0.30 or newer, with its `klayout`
program on `PATH` (the pip package alone does not bring it). From a clone of this repository:

```
python3 -m venv .venv
. .venv/bin/activate
pip install "klayout>=0.30" pytest jsonschema pyyaml
pip install "git+https://github.com/IHP-GmbH/chiplet-system-spec@v2026.12.1#subdirectory=reference/python"
```

The last line installs `chiplet_format_io`, whose technology package validator the tests run. It also reads
the system files of the examples. Without it those tests are skipped. The validator of v2026.12.1 does not read
this package, which is written in version 2.0 of the format, so the test of the package is skipped with it too.

## Using it in KLayout and KiCad

From the top of the repository, start KLayout with the technology and the cells of this kit:

```
KLAYOUT_PATH="$PWD/libs.tech/klayout" klayout -e \
    -rm libs.tech/klayout/python/interposer_x_pycells/__init__.py
```

In File > New Layout, choose the technology `interposer_x`. The new layout then has the layers of the kit, and
the library `InterposerX` offers the cells `bondpad`, `bumppad` and `sealring`.

For a board in KiCad 9 or newer, copy the three files of `libs.tech/kicad/` together into a new folder and open
`interposer_x.kicad_pro`. The board has the four metals under their names and the rules for their width and
space.

## Running the DRC

Draw a layout that breaks no rule, and check it:

```
PYTHONPATH=tests python -c "import layouts; layouts.clean().write('clean.gds')"
python libs.tech/klayout/tech/drc/run_drc.py --path clean.gds
```

The runner calls `klayout` in batch mode. It exits 0 on a clean layout, 1 with violations and 2 when
there is no verdict: KLayout cannot run, or the layout has no shape on any layer of Interposer X.

## Tests

```
pytest
```

This runs the tests of Interposer X in `tests/`. The examples of [two dies](examples/interposer_x_two_dies/README.md)
and of [256 nets](examples/interposer_x_dense/README.md), and
[the three other kits](kits/README.md#running), have their own.

The tests isolate KLayout from any user configuration, so the cells and decks under test are always
the ones in this tree.

The tests marked `adk` run the assembly rules of the ADK on small two-die layouts that the tests
draw. Some are good, one of them with wire-bond pads nearer to each other than bumps may be. The others have
one fault each: dies too close, bumps too close, a bump across a die edge, a wire-bond pad too close to a
die. They need a copy of the ADK that takes the distances of a kit, and are skipped without one. No released
version does yet. With v2026.12.1 one test runs, and shows that the checks stop there and do not go on with the ADK's
own distances:

```
git clone --branch v2026.12.1 https://github.com/IHP-GmbH/IHP-Open-ADK ../IHP-Open-ADK
ADK_ROOT=../IHP-Open-ADK pytest -m adk
```

The good layout and the first three faults also go through the rule deck of Interposer X. It finds only the
bumps that are too close: it checks the interposer alone and knows no dies.

The tests name this repository's adapters through `ADK_REGISTRY_DIR`, so the ADK itself stays as it
is. For its rule on the distance from a die to a wire-bond pad (ASM.g) the ADK must tell the pads of
the interposer from those of a die, so every die in the boundary file needs its cell in the layout.

## Licence

Copyright 2026 The Interposer X Authors, except the parts copied or adapted from other projects, which
[NOTICE](NOTICE) lists.

Apache-2.0, see [LICENSE](LICENSE). It covers every file, also those that cannot hold a licence line.
