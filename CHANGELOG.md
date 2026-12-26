# Changelog

## Not yet in a version

The repository is now a collection, `synthetic-interposer-pdks`. Interposer X is its first kit and
keeps its files where they were; its description moved from `README.md` to `INTERPOSER_X.md`. No layer,
rule or value changed.

The versions below are versions of Interposer X.

## 0.2.0

The routing descriptor now names the metals to route on, M1 to TM
(`routability.route_layers`). Without that list a router may fall back to the
top metal alone. No layer, rule or value changed.

## 0.1.0

First public version. Interposer X, the passive silicon interposer of the
fictional process X: the layer set, the physical stack, the routing
descriptor, a DRC deck with a test per rule, the InterposerX cells (bond pad,
bump pad, seal ring), a KiCad template, the adapters for the assembly design
kit (ADK), and the x_sbump solder-bump method in its own interconnect method
registry, all described by the technology manifest
`libs.tech/adk/technology.json`.
