# Two designs through a chiplet design flow

Two pad frames side by side, once on [Interposer X](../../INTERPOSER_X.md) and once on
[synthetic_rdl](../../kits/synthetic_rdl/README.md), an interposer of organic layers without a substrate. Both kits
are invented, and nothing here can be fabricated. A pad frame is a die with pads and no circuit; these two are drawn
with the bond pads of ihp-sg13g2, a real process.

The other examples were drawn with scripts of this repository. These two designs went through the steps of a
flow, from one system file to the comparison of the drawn connections with the intended ones (assembly LVS).

**You cannot run this yet.** Some of the tools are not public, and those that are public do not have these commits
in a release. When they are open, this page will say so, and the commands below run the designs again.

## What was run

| | `interposer_x` | `synthetic_rdl` |
| --- | --- | --- |
| Nets, two of them supplies | 17 | 17 |
| Distance between the dies | 150 um | 120 um |
| The least the kit allows | 120 um | 100 um |
| Metals with wires | M2, M3 and TM | M2, M3 and M4 |

On each of them:

- the router joined all 17 nets, with no rule broken by its own check;
- the rules of ihp-sg13g2 found nothing on the two dies;
- the kit's own rule deck found nothing on the interposer: 34 rules for Interposer X, 33 for synthetic_rdl;
- the assembly checks of [IHP-Open-ADK](https://github.com/IHP-GmbH/IHP-Open-ADK), with the distance that the kit
  states, found nothing. The 200 um that they ask for when a kit states no distance would refuse both designs;
- the assembly LVS found the connections of the system file, and no others.

## What it does not show

- **Development versions.** None of the tools was at a release; [their commits](#the-tools) are below.
- Nobody reviewed or signed the runs.
- For the outline layer and the shape of the pads, the tools were extended with synthetic_rdl in mind. So its run does
  not show that a kit goes through with data alone. The kits also bring scripts: the rule deck and the adapter.
- No net leaves the interposer. There are no wire-bond pads, and no net reaches a ball of synthetic_rdl.
- The pads of a die are 150 um apart, so the smallest distance of pillars on synthetic_rdl, 55 um, is not used.
- The comparison of a die with its circuit has no result, because the dies hold no circuit. The density and antenna
  rules of the dies were not run. No metal fill and no seal ring were drawn, and there are no files for a fab.
- Nothing was simulated.

## Files

| File | What it holds |
| --- | --- |
| `interposer_x.chiplet`, `synthetic_rdl.chiplet` | The systems: the interposer, the two dies, their places and the nets |
| `frames/` | Size and pads of the two dies, from which a tool draws them |
| `admission.json` | Why these two dies may be used although no circuit was checked |
| `wires/` | The wires and vias that the router gave |
| `get_tools.sh` | Fetches the tools at their commits and installs them in `tools/` |
| `run.sh` | Takes one design through the flow and compares its results with those kept here |
| `check_run.py` | Judges a run: its checks, its steps and its wires |
| `test_two_frames.py` | Compares the system files with the dies, the kits, the wires and this page |

`pytest examples/two_frames_through_a_flow` runs the tests. They need none of the tools.

## The tools

The runs were made with these commits:

| Repository | Commit | What it does here |
| --- | --- | --- |
| chiplet-system-spec | `234afb36335213c5145ce659af49f672eebdb86b` | The format of the system file and its reader |
| packaging-flow | `bf881d02c57974ff749dae1b04323a6f0b946f16` | The flow, which starts all the others |
| chiplet-die-flow | `3f80526e4bf565aff5818441d5ce6041af108b02` | Draws the pad frames |
| interposer-pnr | `3f150343109217af1af6a959203220d67148383d` | The router, on top of OpenROAD |
| Chiplets-KiCad-Plugin | `90fdf121962e46e75f2610d3143871b9db7ceae9` | Writes the layout of the interposer and of the assembly |
| gds2kicad | `adbfdced31aa54aa5058228816f780c828620320` | Draws the schematic of the system |
| IHP-Open-ADK | `34f899432f4af433b32ad7897790bcdf5e531acc` | The assembly checks |
| assembly-lvs | `b76234308196b5a24db187ce9468a67605259bf8` | Compares the drawn connections with the intended ones |
| ADK-Tools | `495fb569a840fe0e978b6c308120cf89defa7116` | Names the versions of OpenROAD, KLayout and the design kit, and starts the interposer's DRC |

`get_tools.sh` also names the git tree of each, which stands for the content of all its files, and stops when what it
fetched has another tree. When a repository gives the same files under another commit, that commit goes into
`get_tools.sh`, and the tree still tells that the tool is the one of these runs.

## Running

You need Linux, git, Python 3.11 or newer with its `venv` module, and [Nix](https://nixos.org), a package manager.
`get_tools.sh` fetches the router and the other tools of the flow. OpenROAD, KLayout 0.30.5 and the design kit of
ihp-sg13g2 come from Nix, in the versions that ADK-Tools names.

OpenROAD comes ready built from the binary cache of the FOSSi Foundation. Nix uses that cache only when it is allowed
to; otherwise it builds OpenROAD itself, which takes long. An administrator adds these two lines to `/etc/nix/nix.conf`
and restarts the Nix daemon:

```
extra-substituters = https://nix-cache.fossi-foundation.org
extra-trusted-public-keys = nix-cache.fossi-foundation.org:3+K59iFwXqKsL7BNu6Guy0v+uTlwsxYQxjspXzqLYQs=
```

If Nix says that `nix-command` or `flakes` is disabled, add the line `experimental-features = nix-command flakes` to
`~/.config/nix/nix.conf`.

From the top of the repository:

```
examples/two_frames_through_a_flow/get_tools.sh
A=$PWD/examples/two_frames_through_a_flow/tools/adk-tools
export OPENROAD=$(nix build --no-link --print-out-paths "$A#openroad")/bin/openroad
export PDK_ROOT=$(nix build --no-link --print-out-paths "$A#sg13g2-pdk")
export PATH=$(nix build --no-link --print-out-paths "$A#klayout")/bin:$PATH
examples/two_frames_through_a_flow/run.sh interposer_x out_x
examples/two_frames_through_a_flow/run.sh synthetic_rdl out_rdl
```

`run.sh` first prints which OpenROAD, KLayout, router and design kit it uses. It stops with a sentence when one of them
is missing or is not the one that the tools name; of KLayout it compares the version only. Each run takes one to two minutes and writes everything into the new
folder it is given. Then it should print:

1. `the flow ended with exit 26`: the run is finished, without a review, and not every check has a result;
2. a table of the checks. PASS for the DRC of both dies, of the interposer and of the assembly, and for the LVS of the
   assembly. NOT_DECLARED for the LVS of both dies, for the reason above;
3. `the checks have the results that the README lists, and all 17 nets the wires kept here`.

`run.sh` ends with exit 0 only then. Otherwise it names each result that is not as expected, each problem that a step
found and each net with other wires.

To run these dies on another kit, put a system file here under the name of the kit's folder in `kits/`. The first run
finds no wires to compare with, and writes its own to `wires.json` in its folder. Look at them, copy the file to
`wires/` under the name of the design, and add a column to the table above.
