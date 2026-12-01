#!/usr/bin/env bash
set -eu
source "$(dirname "$0")/site.sh"
abc=${ABC_BIN:-$SHARED/ICLR2026/tools/yosys-install-20260909/bin/yosys-abc}
dir=$(realpath -m "$1")
mkdir "$dir"
for design in alu4 diffeq clma; do
    blif=$VTR/vtr_flow/benchmarks/blif/$design.blif
    for repeat in 0 1 2 3; do
        run=$dir/$design-$repeat
        mkdir "$run"
        (cd "$run"
         /usr/bin/time -f '%e %U %S %P %M' -o prepare.usage taskset -c 7 "$abc" -s -c "read_blif $blif; strash; print_stats; write_aiger start.aig; balance; rewrite; refactor; print_stats; write_aiger end.aig" >prepare.log
         /usr/bin/time -f '%e %U %S %P %M' -o cec.usage taskset -c 7 "$abc" -s -c 'cec start.aig end.aig' >cec.log
         /usr/bin/time -f '%e %U %S %P %M' -o simulation.usage taskset -c 7 "$abc" -s -c 'read_aiger start.aig; sim -m -F 512 -W 64 -v' >simulation.log
        )
    done
done
