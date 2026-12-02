#!/usr/bin/env bash
set -eu
cd "$(git rev-parse --show-toplevel)"
source profiling/scripts/site.sh
export FAMILY="$1" DESIGN="$2" P7_MODE="$3" P7_WORKERS="$4" ADJUST="${6:-0}"
id="$FAMILY-$DESIGN-$P7_MODE-$P7_WORKERS-$5-$ADJUST"
wd="${P7_RUN:-/tmp/p7-runs}/$id"
mkdir -p "$wd"
cd "$wd"
exec 9>run.lock
flock 9
if [[ -f complete ]];then exit 0;fi
printf "%s\n" "${P7_CPUS:-4-7}" >affinity
bin="$OR_BIN"
if [[ "$P7_MODE" != stock ]];then bin="${P7_BUILD:-/tmp/p7-build}/openroad";fi
/usr/bin/time -f '%e %U %S %P %M %I %O %c %w' -o usage taskset -c "${P7_CPUS:-4-7}" "$bin" -no_init -threads "$P7_WORKERS" -exit "$STUDY/phase7/profiling/native.tcl" >stdout 2>&1
touch complete
