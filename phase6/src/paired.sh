#!/usr/bin/env bash
set -eu
export P6_STEPS=10 P6_BUILD="${P6_BUILD:-/tmp/p6-final}"
lib="${P6_SUITE:-/tmp/p6-suite}/usr/lib/x86_64-linux-gnu"
export LD_LIBRARY_PATH="$lib:$lib/blas:$lib/lapack:${LD_LIBRARY_PATH:-}"
run(){
 local mode="$1" design="$2" rep="$3" threads="$4"
 SCAN_THREADS="$threads" taskset -c 28-31 bash phase6/src/run.sh "$mode" "$design" "paired$rep"
}
for design in gcd aes;do
 for rep in 1 2 3;do
   if [[ "$rep" == 2 ]];then run chol "$design" "$rep" 4;fi
   run indexed "$design" "$rep" 1
   run prepared "$design" "$rep" 4
   if [[ "$rep" != 2 ]];then run chol "$design" "$rep" 4;fi
 done
done
