#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Fetch the tools the two designs were run with into tools/, each at the commit named here, and install them there.
# FROM names another place for the repositories, such as a folder of clones. python3 is Python 3.11 or newer.
set -eu
cd "$(dirname "$0")"
FROM=${FROM:-https://github.com/IHP-GmbH}
fetch() {  # <folder> <repository> <commit>
    git init --quiet "tools/$1"
    git -C "tools/$1" fetch --quiet --depth 1 "$FROM/$2.git" "$3"
    git -C "tools/$1" checkout --quiet --detach FETCH_HEAD
    echo "$1 $(git -C "tools/$1" rev-parse HEAD)"
}
fetch chiplet-spec chiplet-system-spec 234afb36335213c5145ce659af49f672eebdb86b
fetch adk IHP-Open-ADK 34f899432f4af433b32ad7897790bcdf5e531acc
fetch chiplet_kicad_plugin Chiplets-KiCad-Plugin 90fdf121962e46e75f2610d3143871b9db7ceae9
fetch adk-tools ADK-Tools 495fb569a840fe0e978b6c308120cf89defa7116
fetch interposer-pnr interposer-pnr 3f150343109217af1af6a959203220d67148383d
fetch packaging-flow packaging-flow bf881d02c57974ff749dae1b04323a6f0b946f16
fetch chiplet-flow chiplet-die-flow 3f80526e4bf565aff5818441d5ce6041af108b02
fetch gds_to_kicad gds2kicad adbfdced31aa54aa5058228816f780c828620320
fetch assembly-lvs assembly-lvs b76234308196b5a24db187ce9468a67605259bf8
T=$PWD/tools
python3 -m venv "$T/venv"
"$T/venv/bin/python3" -m pip install --quiet -e "$T/chiplet-spec/reference/python[strict]" -e "$T/chiplet-spec/description" \
    -e "$T/interposer-pnr" -e "$T/packaging-flow" klayout==0.30.5 z3-solver==4.15.8.0
mkdir "$T/bin" "$T/home"
start() {  # <command> <line>: a command that starts its tool from the checkout
    printf '#!/bin/sh\n%s "$@"\n' "$2" > "$T/bin/$1"
    chmod +x "$T/bin/$1"
}
PY=$T/venv/bin/python3
start adk-drc "exec '$PY' '$T/adk/klayout/drc/run_drc.py'"
start chiplet-export "exec env -u PYTHONPATH '$PY' '$T/chiplet_kicad_plugin/plugins/chiplet_export/chiplet_export_cli.py'"
start assembly-lvs "PYTHONPATH='$T/assembly-lvs/src' exec '$PY' -m assembly_lvs.cli"
start chiplet-die-flow "PYTHONPATH='$T/chiplet-flow/src' exec '$PY' -m chiplet_die_flow.die_cli"
cp "$T/adk-tools/bin/adk-verify-carrier-drc" "$T/bin/"
