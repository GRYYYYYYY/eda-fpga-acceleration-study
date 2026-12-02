#!/usr/bin/env bash
set -eu
source "$(dirname "$0")/../../profiling/scripts/site.sh"
out=$(realpath -m "${1:?output directory}")
mkdir -p "$out"
export PROBE=$out/probe.so
g++ -std=c++20 -O2 -fPIC -shared -DSPDLOG_COMPILED_LIB -DNDEBUG -D_GLIBCXX_ASSERTIONS -I"$SHARED/ICLR2026/tools/openroad-deps-20260908/include" -I"$OR_SRC/src/utl/include" -I/usr/include/tcl -I"$OR_SRC/src/odb/include" "$STUDY/profiling/scripts/probe.cpp" -ltcl -o "$PROBE"
failed=0
for job in pdn:gcd pdn:aes cts:aes repair:aes activity:mock activity:gcd; do
    IFS=: read -r FAMILY DESIGN <<< "$job"
    export FAMILY DESIGN
    for spec in bench:1:1 bench:4:1 bench:1:2 bench:4:2 bench:1:3 bench:4:3 sample:1:0 export:1:0; do
        IFS=: read -r MODE threads rep <<< "$spec"
        [[ $MODE != export || $FAMILY == pdn ]] || continue
        export MODE
        dir=$out/$FAMILY-$DESIGN-$MODE-$threads-$rep
        mkdir "$dir"
        (cd "$dir" && /usr/bin/time -f '%e %U %S %P %M %I %O %c %w' -o usage taskset -c 4-7 "$OR_BIN" -no_init -no_splash -threads "$threads" -exit "$STUDY/phase5/profiling/native.tcl" >stdout 2>&1) || { tail -3 "$dir/stdout"; failed=1; }
    done
done
python3 "$STUDY/profiling/scripts/symbolize.py" "$out"

exit "$failed"
