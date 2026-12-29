#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# run.sh DESIGN NEW_FOLDER: write the two dies, take DESIGN.chiplet through the flow in NEW_FOLDER, and compare the results
# of its checks and its wires with those kept here. The README says what has to be there before.
set -eu
[ $# = 2 ] || { sed -n '3,4s/^# //p' "$0"; exit 2; }
# The tools read many variables, some of which put another program or folder in the place of the one fetched here. So
# this script starts itself again with these few alone.
[ "${ONLY_THESE:-}" = "$0" ] || exec env -i ONLY_THESE="$0" HOME="$HOME" PATH="$PATH" TMPDIR="${TMPDIR:-/tmp}" \
    XDG_CACHE_HOME="${XDG_CACHE_HOME:-$HOME/.cache}" OPENROAD="${OPENROAD:-}" PDK_ROOT="${PDK_ROOT:-}" bash "$0" "$@"
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../.." && pwd)
T=$HERE/tools
DESIGN=$1
[ -f "$HERE/$DESIGN.chiplet" ] || { echo "there is no design $HERE/$DESIGN.chiplet" >&2; exit 2; }
KIT=$REPO/kits/$DESIGN  # a design has the name of its kit; Interposer X is the repository itself
[ -d "$KIT" ] || KIT=$REPO
INTERCONNECT=$KIT/interconnect
[ -d "$INTERCONNECT" ] || INTERCONNECT=$KIT
ID=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["id"])' "$KIT/libs.tech/adk/technology.json")
[ "$ID" = "$DESIGN" ] || { echo "no kit is named $DESIGN: $KIT/libs.tech/adk/technology.json names $ID" >&2; exit 2; }
[ -d "$T" ] || { echo "$T is not there: start get_tools.sh first" >&2; exit 2; }
stop() { echo "$1. The README says how to get it." >&2; exit 2; }
pinned() { sed -n "s/^NIX_$1_OUTPATH=\"\(.*\)\"$/\1/p" "$T/adk-tools/staging.pin"; }
for tool in venv/bin/interposer-pnr venv/bin/packaging-flow bin/chiplet-die-flow bin/chiplet-export bin/adk-verify-carrier-drc \
    bin/adk-drc bin/assembly-lvs; do
    [ -x "$T/$tool" ] || { echo "$T/$tool is not there or cannot be started: remove $T and start get_tools.sh again" >&2; exit 2; }
done
OPENROAD=$(readlink -f "${OPENROAD:-}" || true)
PDK_ROOT=$(readlink -f "${PDK_ROOT:-}" || true)
[ "$OPENROAD" = "$(pinned OPENROAD)/bin/openroad" ] || stop "OPENROAD has to name $(pinned OPENROAD)/bin/openroad, and it is '$OPENROAD'"
[ "$PDK_ROOT" = "$(pinned SG13G2_PDK)" ] || stop "PDK_ROOT has to name $(pinned SG13G2_PDK), and it is '$PDK_ROOT'"
[ -x "$OPENROAD" ] && [ -d "$PDK_ROOT/ihp-sg13g2" ] || stop "$OPENROAD or $PDK_ROOT/ihp-sg13g2 is not there"
export OPENROAD PDK_ROOT
for program in git nix klayout; do
    command -v "$program" > /dev/null || stop "The program $program is not on PATH"
done
KLAYOUT_VERSION=$("$T/venv/bin/python3" -c 'import klayout.db as db; print(db.__version__)')  # get_tools.sh names it
[ "$(klayout -v)" = "KLayout $KLAYOUT_VERSION" ] || stop "KLayout $KLAYOUT_VERSION is needed, and $(command -v klayout) is $(klayout -v)"
echo "openroad  $OPENROAD  $("$OPENROAD" -version)"
echo "klayout  $(readlink -f "$(command -v klayout)")  $(klayout -v)"
echo "router  $T/venv/bin/interposer-pnr  commit $(git -C "$T/interposer-pnr" rev-parse HEAD)"
echo "design kit  $PDK_ROOT"
mkdir "$2"
OUT=$(cd "$2" && pwd)

# Where the tools look for the kit and for each other.
export INTERPOSER_PDK_ROOT=$KIT INTERCONNECT_PDK_ROOT=$INTERCONNECT ADK_REGISTRY_DIR=$KIT/adk
export HCDP_ROOT=$T ADK_ROOT=$T/adk CHIPLET_SPEC_ROOT=$T/chiplet-spec CHIPLET_FLOW_ROOT=$T/chiplet-flow
export CHIPLET_FLOW_ASSEMBLY_LVS=$T/bin/assembly-lvs PYTHONPATH=$T/chiplet-flow/src:$T/chiplet-flow
export PATH=$T/bin:$T/venv/bin:$PATH PYTHONDONTWRITEBYTECODE=1 LC_ALL=C.UTF-8
export KLAYOUT_HOME=$T/home XDG_CONFIG_HOME=$T/home  # no settings of the user's own
export NIX_CONFIG="extra-experimental-features = nix-command"  # the line above hides the user's nix.conf, which may hold this

# The flow writes into its records which programs it ran. This is the list it takes them from.
grep -E '^NIX_(OPENROAD|SG13G2_PDK)_OUTPATH=' "$T/adk-tools/staging.pin" > "$OUT/pins"
KLAYOUT=$(readlink -f "$(command -v klayout)")
KLAYOUT_MODULE=$(python3 -c 'import klayout.dbcore as m; print(m.__file__)')
python3 -I -B "$T/adk-tools/nix/tool_identity.py" host --pin "$OUT/pins" \
    --tool "git=$(git --version):$(command -v git)" \
    --tool "klayout=$(klayout -v):$KLAYOUT:$(dirname "$KLAYOUT")" \
    --tool "klayout-python=$KLAYOUT_VERSION:$KLAYOUT_MODULE:$(dirname "$KLAYOUT_MODULE")" \
    --tool "python=$(python3 -V):$T/venv/bin/python3:$T/venv" \
    --tool "adk-verify-carrier-drc=commit $(git -C "$T/adk-tools" rev-parse HEAD):$T/bin/adk-verify-carrier-drc" \
    --tool "adk-drc=commit $(git -C "$T/adk" rev-parse HEAD):$T/bin/adk-drc:$T/adk" \
    --tracked-tool "assembly-lvs=$T/bin/assembly-lvs:$T/assembly-lvs" --out "$OUT/table.json"
export ADK_TOOLS_TABLE=$OUT/table.json
ADK_TOOLS_CLOSURE=sha256:$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["closure_sha256"])' "$OUT/table.json")
export ADK_TOOLS_CLOSURE

mkdir -p "$OUT/design/inputs/dies"
cp "$HERE/$DESIGN.chiplet" "$HERE/admission.json" "$OUT/design/"
for frame in "$HERE"/frames/*.frame.json; do
    chiplet-die-flow pad-frame --spec "$frame" --out "$OUT/design/inputs/dies/$(basename "$frame" .frame.json)" \
        --pad-gds "$T/chiplet-flow/ip/bondpad_70x70_novias_cf/gds/bondpad_70x70_novias.gds"
done
cd "$OUT/design"
code=0
# The flow asks which role let the two dies in, also in a run that nobody reviews.
packaging-flow run "$DESIGN.chiplet" --workspace "$OUT" --tier full --no-review --admitted-by reviewer > "$OUT/run.log" 2>&1 || code=$?
echo "the flow ended with exit $code; its log is $OUT/run.log"
[ $code = 26 ] || { echo "exit 26 was expected: finished without a review, and not every check has a result" >&2; exit 1; }
RUN=$(echo "$OUT"/design/runs/*/run)
packaging-flow verify-status "$RUN" || true  # for the reader; the last line judges
packaging-flow verify-status "$RUN" --json > "$OUT/status.json" || true
python3 -B "$HERE/check_run.py" "$OUT" "$DESIGN"
