#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Fetch the tools the two designs were run with into tools/ and install them there. FROM names another place for the
# repositories, by its address or as the full path of a folder with bare clones, such as ADK-Tools.git. python3 is Python
# 3.11 or newer.
set -eu
cd "$(dirname "$0")"
[ ! -e tools ] || { echo "$PWD/tools is there already. Remove it first to fetch the tools again." >&2; exit 2; }
FROM=${FROM:-https://github.com/IHP-GmbH}
# The folder in which the flow looks for the tool, the repository, the commit to fetch and the git tree in it. The tree
# names the content of all files. When a repository gives the same files under another commit, write that commit here and
# leave the tree: the check below then tells whether it is the same tool.
TOOLS="
chiplet-spec chiplet-system-spec 234afb36335213c5145ce659af49f672eebdb86b 21be8a64b6d55d098df8694e84d0ac8cc532446e
adk IHP-Open-ADK 34f899432f4af433b32ad7897790bcdf5e531acc dfc8e9f6e924f2d423d40f53d0ee68d48edebed4
chiplet_kicad_plugin Chiplets-KiCad-Plugin 90fdf121962e46e75f2610d3143871b9db7ceae9 9f5412fce20373438569a1ed89387063fd63727f
adk-tools ADK-Tools 495fb569a840fe0e978b6c308120cf89defa7116 09b899fb615f3a8378f27c9710db9d81d0ec432f
interposer-pnr interposer-pnr 3f150343109217af1af6a959203220d67148383d c693d7b0d76bb622b6ca445c609207d5f0144d9a
packaging-flow packaging-flow bf881d02c57974ff749dae1b04323a6f0b946f16 ebbc644e13786a7c3d7ad61afd21530737dd5bc1
chiplet-flow chiplet-die-flow 3f80526e4bf565aff5818441d5ce6041af108b02 0a16be18eaf9707b35960a09c8ab187f7c90b243
gds_to_kicad gds2kicad adbfdced31aa54aa5058228816f780c828620320 9176759f9eb74f6bd49ef155c71ee3f9775e6b8d
assembly-lvs assembly-lvs b76234308196b5a24db187ce9468a67605259bf8 0a4fd92d6063716b4c605b54d71a70ea9e66bca4
"
while read -r folder repository commit tree; do
    [ -n "$folder" ] || continue
    git init --quiet "tools/$folder"
    git -C "tools/$folder" fetch --quiet --depth 1 "$FROM/$repository.git" "$commit"
    git -C "tools/$folder" checkout --quiet --detach FETCH_HEAD
    found=$(git -C "tools/$folder" rev-parse 'HEAD^{tree}')
    [ "$found" = "$tree" ] || {
        echo "$repository at $commit is not the tool the designs were run with: its tree is $found, not $tree" >&2
        exit 1
    }
    echo "$folder: tree $tree"
done <<< "$TOOLS"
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
start assembly-lvs "PYTHONPATH='$T/assembly-lvs/src' exec '$PY' -m assembly_lvs"
start chiplet-die-flow "PYTHONPATH='$T/chiplet-flow/src' exec '$PY' -m chiplet_die_flow.die_cli"
install -m 755 "$T/adk-tools/bin/adk-verify-carrier-drc" "$T/bin/"
