#!/usr/bin/env bash
set -eu
source "$(dirname "$0")/../profiling/scripts/site.sh"
dir=$(realpath -m "$1"); mkdir "$dir"
g++ -O3 -march=native -DNDEBUG -std=c++17 -fopenmp "$STUDY/software_prototypes/source/spatial.cpp" -o "$dir/spatial"
python3 "$STUDY/software_prototypes/benchmarks/generate.py" "$dir/generated"
for design in gcd aes ibex sparse regular dense skew; do
 input="$dir/generated/$design.tsv"; gap=500
 if [[ ! -e $input ]]; then input="$STUDY/profiling/raw_results/native02/rcx-$design-export-0/boxes.tsv"; fi
 [[ $design != gcd ]] || gap=1000
 first=""
 for alg in sweep grid brute; do
   if [[ $alg == brute && $design != gcd && $design != sparse && $design != dense ]]; then continue; fi
   for t in 1 4; do
     for r in 0 1 2 3; do
       out="$dir/$design-$alg-$t-$r"; mkdir "$out"
       (cd "$out" && OMP_PROC_BIND=true OMP_PLACES=cores /usr/bin/time -f '%e %U %S %P %M %I %O' -o usage taskset -c 12-15 "$dir/spatial" "$input" "$gap" "$((gap*8))" "$t" "$alg" >metrics)
       sha256sum "$out/pairs.bin" | cut -d' ' -f1 >"$out/digest"
       if [[ -z $first ]]; then first="$out"; else cmp "$first/pairs.bin" "$out/pairs.bin"; fi
       # Retain a single verified canonical output per design.
       if [[ $out != "$first" ]]; then rm "$out/pairs.bin"; fi
     done
   done
 done
done
