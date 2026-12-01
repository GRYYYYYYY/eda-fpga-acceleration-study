#!/usr/bin/env bash
set -eu
source "$(dirname "$0")/../../profiling/scripts/site.sh"
dir=$(realpath -m "$1"); mkdir "$dir"
g++ -O3 -march=native -std=c++17 -fopenmp "$STUDY/software_prototypes/source/words.cpp" -o "$dir/words"
for d in gcd aes ibex; do
 for t in 1 4; do
   OMP_PROC_BIND=true OMP_PLACES=cores /usr/bin/time -f '%e %U %S %P %M %I %O' -o "$dir/$d-$t.usage" taskset -c 20-23 "$dir/words" "$STUDY"/profiling/raw_results/rc-replay01/"$d"-trace-*/words.bin "$t" >"$dir/$d-$t.txt"
 done
done
