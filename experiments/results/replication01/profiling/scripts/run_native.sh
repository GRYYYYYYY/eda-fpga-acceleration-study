#!/usr/bin/env bash
set -eu
source "$(dirname "$0")/site.sh"
run=$1
shift
mkdir "$run"
run=$(realpath "$run")
g++ -std=c++20 -O2 -fPIC -shared -DSPDLOG_COMPILED_LIB -DNDEBUG -D_GLIBCXX_ASSERTIONS -I"$SHARED/ICLR2026/tools/openroad-deps-20260908/include" -I"$OR_SRC/src/utl/include" -I/usr/include/tcl -I"$OR_SRC/src/odb/include" "$STUDY/profiling/scripts/probe.cpp" -ltcl -o "$run/probe.so"
export PROBE=$run/probe.so
failed=0
for job in "$@"; do
 IFS=: read -r FAMILY CASE MODE <<<"$job"
 export FAMILY CASE MODE
 for r in $(seq 0 $([[ $MODE == bench ]] && echo 3 || echo 0)); do
    dir="$run/$FAMILY-$CASE-$MODE-$r"
    mkdir "$dir"
    (cd "$dir" && /usr/bin/time -f '%e %U %S %P %M %I %O' -o usage taskset -c 4 "$OR_BIN" -no_init -no_splash -threads 1 -exit "$STUDY/profiling/scripts/native.tcl" >stdout 2>&1) || { echo "$dir failed"; tail -4 "$dir/stdout"; failed=1; }
 done
done

exit "$failed"
