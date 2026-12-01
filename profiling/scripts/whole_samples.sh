#!/usr/bin/env bash
set -eu
source "$(dirname "$0")/site.sh"
d=$(realpath -m "$1")
mkdir "$d"
g++ -std=c++17 -O2 -fPIC -shared -DPY_ONLY -I/usr/include/tcl "$STUDY/profiling/scripts/probe.cpp" "$STUDY/profiling/scripts/process_hook.cpp" -o "$d/hook.so"
abc=$SHARED/ICLR2026/tools/yosys-install-20260909/bin/yosys-abc
for name in diffeq alu4; do
    mkdir "$d/vpr-$name"
    (cd "$d/vpr-$name" && taskset -c 7 env LD_PRELOAD="$d/hook.so" "$VTR/build_tileplace_vpr/vpr/vpr" "$VTR/vtr_flow/arch/timing/k6_N10_40nm.xml" "$VTR/vtr_flow/benchmarks/blif/$name.blif" --seed 1 --num_workers 1 --route_chan_width 200 --disp off >stdout)
done
for mode in cec sim; do
    mkdir "$d/abc-$mode"
    a=$STUDY/profiling/raw_results/abc01/clma-1/start.aig
    b=$STUDY/profiling/raw_results/abc01/clma-1/end.aig
    command="cec $a $b"
    if [[ $mode == sim ]]; then command="read_aiger $a; sim -m -F 512 -W 64 -v"; fi
    (cd "$d/abc-$mode" && taskset -c 7 env LD_PRELOAD="$d/hook.so" "$abc" -s -c "$command" >stdout)
done
python3 "$STUDY/profiling/scripts/symbolize.py" "$d"
