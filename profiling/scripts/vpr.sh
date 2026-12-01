#!/usr/bin/env bash
set -eu
source "$(dirname "$0")/site.sh"
dir=$(realpath -m "$1")
mkdir "$dir"
for case in diffeq alu4; do
 for r in 0 1 2 3; do
  mkdir "$dir/$case-$r"
  (cd "$dir/$case-$r" && /usr/bin/time -f '%e %U %S %P %M %I %O' -o usage taskset -c 7 "$VTR/build_tileplace_vpr/vpr/vpr" "$VTR/vtr_flow/arch/timing/k6_N10_40nm.xml" "$VTR/vtr_flow/benchmarks/blif/$case.blif" --seed 1 --num_workers 1 --route_chan_width 200 --disp off >stdout 2>&1)
 done
done
