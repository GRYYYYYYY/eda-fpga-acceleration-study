#!/usr/bin/env bash
set -eu
source profiling/scripts/site.sh
root="$STUDY/phase7"
run="${P7_RUN:-/tmp/p7-runs}"
export PROBE="$run/probe.so"
g++ -std=c++20 -O2 -fPIC -shared -DSPDLOG_COMPILED_LIB -DNDEBUG -D_GLIBCXX_ASSERTIONS -I"$SHARED/ICLR2026/tools/openroad-deps-20260908/include" -I"$OR_SRC/src/utl/include" -I/usr/include/tcl -I"$OR_SRC/src/odb/include" "$STUDY/profiling/scripts/probe.cpp" -ltcl -o "$PROBE"
gcc -O2 -shared -fPIC "$STUDY/phase5/profiling/alloc.c" -o "$run/alloc.so"
for job in 'pdn aes stock 1' 'pdn aes fused 4' 'route aes stock 1';do
 read -r family name mode t <<<"$job"
 adj=0
 if [[ "$family" == route ]];then adj=.85;fi
 SAMPLE=1 P7_CPUS=32-35 bash "$root/profiling/run.sh" $job sample "$adj"
 LD_PRELOAD="$run/alloc.so" P7_CPUS=32-35 bash "$root/profiling/run.sh" $job alloc "$adj"
done
python3 "$STUDY/profiling/scripts/symbolize.py" "$run"
for adj in 0 .5;do for m in stock packed;do DRT=1 P7_CPUS=32-35 bash "$root/profiling/run.sh" route gcd "$m" 1 drt "$adj" || true;done;done
