#!/usr/bin/env bash
set -eu
source "$(dirname "$0")/../../profiling/scripts/site.sh"
out=$(realpath -m "$1")
mkdir "$out"
g++ -std=c++17 -O3 -march=native "$STUDY/experiments/scripts/host_word.cpp" "$STUDY/fpga_architecture/hls/kernels.cpp" -o "$out/host_word"
for design in gcd aes ibex; do
    for rep in 0 1 2 3; do
        /usr/bin/time -f '%e %U %S %P %M' -o "$out/$design-$rep.usage" taskset -c 17 "$out/host_word" "$STUDY"/profiling/raw_results/rc-replay01/"$design"-trace-*/words.bin >"$out/$design-$rep.txt"
    done
done
