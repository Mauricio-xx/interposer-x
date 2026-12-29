# Synthetic interposer PDKs

A collection of open design kits (PDKs) for interposers that do not exist. Every kit here is
invented: its process is fictional, its layers, dimensions and limits were chosen for the kit, and
nothing drawn with it can be fabricated. None of them describes the process of a foundry. One example uses a
real interposer kit instead, IntM4TM2, with [an invented die](#a-test-on-another-interposer).

The kits in `kits/` take some of their values from open publications, which each kit names; in
synthetic_si_tsv and synthetic_rdl these include rules of the wires. The authors of the publications had no
part in the kits and did not approve them. The collection is a personal project of its author, not a product
or an offer of IHP, the research institute whose open design kits are mentioned here.

## Why it exists

A design flow for chiplets has to work with more than one kind of interposer. Design kits of real
interposers are few, and most cannot be shared. An invented kit can be shared freely, and it can be
made to have exactly the feature a tool must learn to handle.

The kits here are for:

- testing whether a tool reads an interposer technology from its files, or has one built in;
- developing support for a kind of interposer before a real kit of that kind is at hand;
- examples and teaching.

A result obtained with one of these kits says something about the tools, and nothing about
manufacturing. Do not take a value from here as a reference for a real design.

## The kits

| Kit | What it is | Read |
| --- | --- | --- |
| Interposer X | A passive silicon interposer with four metals on one face and no through vias | [INTERPOSER_X.md](INTERPOSER_X.md) |
| synthetic_si_tsv | Silicon with vias through it, metals on both faces | [README](kits/synthetic_si_tsv/README.md) |
| synthetic_glass | Glass with holes through it, metals on both faces | [README](kits/synthetic_glass/README.md) |
| synthetic_rdl | Four metals in polymer, without a substrate | [README](kits/synthetic_rdl/README.md) |

Interposer X is the first kit of the collection and the most complete one. Its files are at the top of
this repository, and [INTERPOSER_X.md](INTERPOSER_X.md) says what each one holds, how to use it
in KLayout and KiCad and how to run its checks. [Two dies on it](examples/interposer_x_two_dies/README.md)
are routed and drawn as an example, and [a denser one](examples/interposer_x_dense/README.md)
has 256 nets. The commands that route it again are there too, for a router that is not public yet.

The other three are in `kits/`. Each asks something of a tool that Interposer X does not, and each has
its own rule deck (the script of its design rule check, DRC) and one routed example.
[kits/README.md](kits/README.md) says what was run and what was not.

[Two small designs](examples/two_frames_through_a_flow/README.md), one on Interposer X and one on synthetic_rdl, went
through the steps of a chiplet design flow, with development versions of its tools. synthetic_si_tsv and
synthetic_glass did not.

## A test on another interposer

[A closed die beside an open one](examples/closed_die_on_intm4tm2/README.md) uses none of the kits here. Its
interposer is drawn with [IntM4TM2](https://github.com/IHP-GmbH/OpenIntM4TM2), the open design kit of an
interposer of IHP. The closed die, of which only a name, a size and a list of pads are known, is invented.

## Versions

The collection begins with version 0.3.0, and Interposer X has the number of the collection. The tags
`v0.1.0` and `v0.2.0` hold Interposer X alone. The kits in `kits/` have their own revision, in their
`technology.json`; it is 0.1.0 for synthetic_rdl and 0.0.1 for the other two. [CHANGELOG.md](CHANGELOG.md) says what changed. To use a kit in a
test, name a tag or a commit, so that the result can be repeated.

In v0.1.0 and v0.2.0 the rule deck of Interposer X calls an empty layout clean. Version 0.3.0 refuses it.

Up to v0.2.0 this repository was called `interposer-x`. The old address leads here.

## Licence

Apache-2.0, see [LICENSE](LICENSE). Parts copied or adapted from other projects are listed in
[NOTICE](NOTICE). The authors are in [AUTHORS](AUTHORS), and [CITATION.cff](CITATION.cff) says how to
cite this repository.
