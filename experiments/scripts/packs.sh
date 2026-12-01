#!/usr/bin/env bash
set -eu
source "$(dirname "$0")/../../profiling/scripts/site.sh"
d=$(realpath -m "$1"); mkdir "$d"
g++ -O3 -march=native -std=c++17 "$STUDY/experiments/scripts/host_tile.cpp" "$STUDY/fpga_architecture/hls/kernels.cpp" -o "$d/host_tile"
for c in gcd aes ibex; do
 gap=500; [[ $c != gcd ]] || gap=1000
 for r in 0 1 2 3; do
   /usr/bin/time -f '%e %U %S %P %M' -o "$d/$c-$r.usage" taskset -c 17 "$d/host_tile" "$STUDY/profiling/raw_results/native02/rcx-$c-export-0/boxes.tsv" "$gap" "$((8*gap))" "$STUDY/experiments/results/spatial01/$c-sweep-1-0/pairs.bin" >"$d/$c-$r.txt"
 done
done
