#!/usr/bin/env bash
set -eu
source profiling/scripts/site.sh
run=${P7_RUN:-/tmp/p7-runs}
for name in gcd aes;do for mode in stock flatline;do
 (export DESIGN="$name" P7_MODE="$mode" P7_WORKERS=4
 dir="$run/edited-$name-$mode";mkdir -p "$dir";cd "$dir"
 bin="$OR_BIN";if [[ "$mode" == flatline ]];then bin="${P7_BUILD:-/tmp/p7-extended}/openroad";fi
 /usr/bin/time -v -o usage taskset -c 64-67 "$bin" -no_init -threads 4 -python -exit "$STUDY/phase7/profiling/edited.py" >stdout 2>&1)
done;done
for i in 1 2 3;do
 (dir="$run/pdngen-$i";mkdir -p "$dir";cd "$dir"; /usr/bin/time -v -o usage "$OR_BIN" -no_init -threads 1 -exit "$STUDY/phase7/profiling/pdngen.tcl" >stdout 2>&1)
done
for design in alu4 diffeq;do for width in 70 200;do
 (dir="$run/vpr-$design-$width";mkdir -p "$dir";cd "$dir"
 /usr/bin/time -v -o usage taskset -c 66 "$VTR/build_tileplace_vpr/vpr/vpr" "$VTR/vtr_flow/arch/timing/k6_N10_40nm.xml" "$VTR/vtr_flow/benchmarks/blif/$design.blif" --seed 1 --num_workers 1 --route_chan_width "$width" --disp off >stdout 2>&1) || true
done;done
