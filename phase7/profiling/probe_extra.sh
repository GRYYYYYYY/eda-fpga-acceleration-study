#!/usr/bin/env bash
set -eu
source profiling/scripts/site.sh
export P7_BUILD=${P7_BUILD:-/tmp/p7-extended} P7_CPUS=72-75
dir=${P7_RUN:-/tmp/p7-runs}
gcc -O2 -shared -fPIC -I/usr/include/tcl phase7/profiling/alloc_stage.c -ltcl -o "$dir/alloc_stage.so"
for job in 'pdn aes stock 1' 'pdn aes flatline 1' 'pdn aes flatline 4' 'route gcd native 1';do
 read -r fam name m w <<<"$job";adj=0;if [[ $fam == route ]];then adj=.85;fi
 ALLOCSTAGE="$dir/alloc_stage.so" LD_PRELOAD="$dir/alloc_stage.so" bash phase7/profiling/run.sh $job stagealloc "$adj"
done
SAMPLE=1 PROBE="$dir/probe.so" bash phase7/profiling/run.sh pdn aes flatline 4 prof
python3 profiling/scripts/symbolize.py "$dir"
