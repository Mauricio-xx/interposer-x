# Synthetic interposer PDKs

A collection of open design kits (PDKs) for interposers that do not exist. Every kit here is
invented: its process is fictional, its layers, dimensions and limits were chosen for the kit, and
nothing drawn with it can be fabricated. None of them describes the process of a foundry. The
collection is a personal project of its author, not a product or an offer of IHP.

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

Interposer X is the first kit of the collection and, today, the only one. Its files are at the top of
this repository, and [INTERPOSER_X.md](INTERPOSER_X.md) says what each one holds, how to install it
and how to run its checks.

## Versions

The tags `v0.1.0` and `v0.2.0` are versions of Interposer X. [CHANGELOG.md](CHANGELOG.md) says what
changed. To use a kit in a test, name a tag or a commit, so that the result can be repeated.

This repository was called `interposer-x` when those versions were made. The old address leads here.

## Licence

Apache-2.0, see [LICENSE](LICENSE). Parts adapted from other projects are listed in
[NOTICE](NOTICE).
