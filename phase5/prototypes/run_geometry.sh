#!/usr/bin/env bash
set -eu
root=$(cd "$(dirname "$0")/.." && pwd)
bin=$(mktemp)
trap 'rm -f "$bin"' EXIT
source "$root/../profiling/scripts/site.sh"
g++ -I"$SHARED/ICLR2026/tools/openroad-deps-20260908/include" -std=c++17 -DNDEBUG -O3 -fopenmp "$root/prototypes/incidence.cpp" -o "$bin"
for input in "$root"/profiling/raw/*/incidence.txt; do
    design=$(basename "$(dirname "$input")")
    for t in 1 4; do for rep in 1 2 3 4; do
        OMP_NUM_THREADS=$t taskset -c 8-11 "$bin" "$input" "$root/results/$design-row.txt" >"$root/results/$design-geometry-$t-$rep.csv"
    done; done
done
