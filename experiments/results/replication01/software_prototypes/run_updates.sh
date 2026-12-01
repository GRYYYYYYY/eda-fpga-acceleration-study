#!/usr/bin/env bash
set -eu
source "$(dirname "$0")/../profiling/scripts/site.sh"
dir=$(realpath -m "$1"); mkdir "$dir"
g++ -O3 -march=native -DNDEBUG -std=c++17 -fopenmp "$STUDY/software_prototypes/source/eco.cpp" -o "$dir/eco"
for d in gcd aes ibex; do
 gap=500; [[ $d != gcd ]] || gap=1000
 for k in 1 32 512; do
   /usr/bin/time -f '%e %U %S %P %M %I %O' -o "$dir/$d-$k.usage" taskset -c 18 "$dir/eco" "$STUDY/profiling/raw_results/native02/rcx-$d-export-0/boxes.tsv" "$gap" "$k" > "$dir/$d-$k.txt"
 done
done
for d in diffeq alu4 clma; do
 PYTHONHASHSEED=0 taskset -c 18 python3 "$STUDY/software_prototypes/source/cones.py" "$VTR/vtr_flow/benchmarks/blif/$d.blif" >"$dir/$d.jsonl"
done
