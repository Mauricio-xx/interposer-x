#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# run.sh interposer_x|synthetic_rdl NEW_FOLDER: write the two dies, take the design through the flow in NEW_FOLDER and
# compare its wires with those kept here. The README says what has to be there before.
set -eu
[ $# = 2 ] || { sed -n '3,4s/^# //p' "$0"; exit 2; }
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../.." && pwd)
T=$HERE/tools
DESIGN=$1
case $DESIGN in
    interposer_x) KIT=$REPO; INTERCONNECT=$REPO ;;
    synthetic_rdl) KIT=$REPO/kits/synthetic_rdl; INTERCONNECT=$KIT/interconnect ;;
    *) echo "no design $DESIGN: interposer_x or synthetic_rdl" >&2; exit 2 ;;
esac
[ -d "$T/bin" ] || { echo "$T is not there: start get_tools.sh first" >&2; exit 2; }
stop() { echo "$1. The README says how to get it." >&2; exit 2; }
[ -x "${OPENROAD:-}" ] || stop "OPENROAD has to name the program openroad, and it is '${OPENROAD:-}'"
[ -d "${PDK_ROOT:-}/ihp-sg13g2" ] || stop "PDK_ROOT has to name the folder that holds ihp-sg13g2, and it is '${PDK_ROOT:-}'"
for program in git nix klayout; do
    command -v "$program" > /dev/null || stop "The program $program is not on PATH"
done
[ "$(klayout -v)" = "KLayout 0.30.5" ] || stop "KLayout 0.30.5 is needed, and $(command -v klayout) is $(klayout -v)"
for tool in venv/bin/interposer-pnr venv/bin/packaging-flow bin/chiplet-die-flow bin/chiplet-export bin/adk-verify-carrier-drc \
    bin/adk-drc bin/assembly-lvs; do
    [ -x "$T/$tool" ] || stop "$T/$tool is not there or cannot be started"
done
echo "openroad  $(readlink -f "$OPENROAD")  $("$OPENROAD" -version)"
echo "klayout  $(readlink -f "$(command -v klayout)")  $(klayout -v)"
echo "router  $T/venv/bin/interposer-pnr  commit $(git -C "$T/interposer-pnr" rev-parse HEAD)"
echo "design kit  $PDK_ROOT"
mkdir "$2"
OUT=$(cd "$2" && pwd)

export INTERPOSER_PDK_ROOT=$KIT INTERCONNECT_PDK_ROOT=$INTERCONNECT ADK_REGISTRY_DIR=$KIT/adk
export HCDP_ROOT=$T ADK_ROOT=$T/adk CHIPLET_SPEC_ROOT=$T/chiplet-spec CHIPLET_FLOW_ROOT=$T/chiplet-flow
export CHIPLET_FLOW_ASSEMBLY_LVS=$T/bin/assembly-lvs PYTHONPATH=$T/chiplet-flow/src:$T/chiplet-flow
export PATH=$T/bin:$T/venv/bin:$PATH PYTHONDONTWRITEBYTECODE=1 LC_ALL=C.UTF-8
export KLAYOUT_HOME=$T/home XDG_CONFIG_HOME=$T/home  # no settings of the user's own
unset KLAYOUT_PATH PDK ADK_TOOLS_ROOT

# The flow writes into its records which programs it ran. This is the list it takes them from.
grep -E '^NIX_(OPENROAD|SG13G2_PDK)_OUTPATH=' "$T/adk-tools/staging.pin" > "$OUT/pins"
KLAYOUT=$(readlink -f "$(command -v klayout)")
KLAYOUT_MODULE=$(python3 -c 'import klayout.dbcore as m; print(m.__file__)')
python3 -I -B "$T/adk-tools/nix/tool_identity.py" host --pin "$OUT/pins" \
    --tool "git=$(git --version):$(command -v git)" \
    --tool "klayout=$(klayout -v):$KLAYOUT:$(dirname "$KLAYOUT")" \
    --tool "klayout-python=0.30.5:$KLAYOUT_MODULE:$(dirname "$KLAYOUT_MODULE")" \
    --tool "python=$(python3 -V):$T/venv/bin/python3:$T/venv" \
    --tool "adk-verify-carrier-drc=commit $(git -C "$T/adk-tools" rev-parse HEAD):$T/bin/adk-verify-carrier-drc" \
    --tool "adk-drc=commit $(git -C "$T/adk" rev-parse HEAD):$T/bin/adk-drc:$T/adk" \
    --tracked-tool "assembly-lvs=$T/bin/assembly-lvs:$T/assembly-lvs" --out "$OUT/table.json"
export ADK_TOOLS_TABLE=$OUT/table.json
ADK_TOOLS_CLOSURE=sha256:$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["closure_sha256"])' "$OUT/table.json")
export ADK_TOOLS_CLOSURE

mkdir -p "$OUT/design/inputs/dies"
cp "$HERE/$DESIGN.chiplet" "$HERE/admission.json" "$OUT/design/"
for die in IX_FRAME_A IX_FRAME_B; do
    chiplet-die-flow pad-frame --spec "$HERE/frames/$die.frame.json" --out "$OUT/design/inputs/dies/$die" \
        --pad-gds "$T/chiplet-flow/ip/bondpad_70x70_novias_cf/gds/bondpad_70x70_novias.gds"
done
cd "$OUT/design"
code=0
packaging-flow run "$DESIGN.chiplet" --workspace "$OUT" --tier full --no-review --admitted-by reviewer > "$OUT/run.log" 2>&1 || code=$?
echo "the flow ended with exit $code (26: finished without review, not every check held); its log is $OUT/run.log"
[ $code = 26 ] || exit 1
RUN=$(echo "$OUT"/design/runs/*/run)
code=0
packaging-flow verify-status "$RUN" || code=$?
echo "verify-status ended with exit $code (13: a check without a result)"
python3 -B "$REPO/examples/interposer_x_dense/compare_wires.py" "$RUN/pnr/traces.json" "$HERE/wires/$DESIGN.json"
