# Changelog

The versions below are releases of this repository and of Interposer X. The kits in `kits/` have a revision of
their own.

## Not released yet

- Interposer X states its own distance between two dies, 120 um, invented like its other values. Before, the 200 um of
  IHP-Open-ADK held. It also states its adapters, its outline layer and the shape of its pads, in version 2.0 of the
  package format, which no released tool reads yet.
- synthetic_rdl, revision 0.1.0, is described as a package that a design flow can take: layer file, KiCad template,
  runner of its rule deck, pin layers, outline layer, the shape of its pads, and its own distance between dies,
  100 um. Its manifest uses version 2.0 of the package format; no released tool reads it yet.
- The assembly checks must take the kit's distances, so IHP-Open-ADK v2026.12.1 refuses synthetic_rdl
  and Interposer X.
- `examples/two_frames_through_a_flow`: two designs, one on Interposer X and one on synthetic_rdl, that went through
  the steps of a chiplet design flow, with the commits of its tools and the commands. The tools are not released yet.
- One DRC runner and one tool for the KiCad template serve every kit. For Interposer X nothing changes but the
  comment on top of its KiCad rules file.

## 0.3.1

No layer, rule or limit changed.

- `libs.tech/adk/em_limits.json`, the current limits of Interposer X, has the form that the supply check of the
  router reads. That check refuses the file of 0.3.0. The limits now state the temperature and the life they hold
  for, invented like the limits.
- `kits/README.md` says that a layout export which takes the interposer from its kit refuses the three kits.

## 0.3.0

Files a design flow needs to start on Interposer X. No layer, rule or value changed.

- The DRC runner takes `--run_dir`, `--threads` and `--mp`, passes KLayout's output on, and gives no
  verdict when the deck did not come to its end. The report lists every rule that ran, OUT.b included.
- The rule deck refuses a layout without a shape on any layer of Interposer X. In 0.1.0 and 0.2.0 it calls
  a layout without any shape clean.
- The manifest names a wire-bond profile. Its `seal_ring` is now `none`: the cell `sealring` stays in the
  library, but no flow draws it.
- The method registry moved to `manifest/`, with the two modules that read it for an export beside the
  cells, so one folder serves as the interposer and as the interconnect kit. The ADK registry names it.
- The ADK adapter declares the wire-bond pads, so the assembly rule ASM.g, from a die edge to such a pad,
  is now checked. Before, the ADK reported it as not applicable. Every die that the boundary file names
  must now have its cell in the layout; the ADK stops when one is missing.

The repository became a collection, `synthetic-interposer-pdks`. Interposer X is its first kit and
keeps its files where they were; its description moved from `README.md` to `INTERPOSER_X.md`. New beside it:

- `examples/interposer_x_two_dies`, a routed layout of two dies on Interposer X, with its checks;
- `examples/interposer_x_dense`, two dies with 256 nets on Interposer X, with their wires and the commands of the
  route, for a router that is not public yet;
- `kits/`, three more invented kits, each with a routed example: `synthetic_si_tsv`, `synthetic_glass` and
  `synthetic_rdl`;
- `examples/closed_die_on_intm4tm2`, a test of public tools with a closed die on IntM4TM2, an interposer kit of
  IHP that is not part of this repository;
- `AUTHORS` and `CITATION.cff`, and in `NOTICE` the two modules copied from another repository.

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
