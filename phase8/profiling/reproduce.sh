#!/usr/bin/env bash
set -eu
source profiling/scripts/site.sh
export P7_RUN="${P8_RUN:-/tmp/p8-run}/repro" P7_BUILD="${P7_BUILD:-/tmp/p7-extended}"
mkdir -p "$P7_RUN"
python3 phase7/benchmarks/verify.py
for design in gcd aes sky-aes sky-ibex;do
 for mode in stock flatline;do DUMP=1 bash phase7/profiling/run.sh pdn "$design" "$mode" 4 oracle;done
done
for design in macro asap7;do for mode in stock flatline;do
 (dir="$P7_RUN/$design-$mode";mkdir -p "$dir";cd "$dir"
 export DESIGN=$design P7_MODE=$mode P7_WORKERS=4 DUMP=1
 bin="$OR_BIN";if [[ "$mode" == flatline ]];then bin="$P7_BUILD/openroad";fi
 "$bin" -no_init -threads 4 -exit "$STUDY/phase7/profiling/holdout.tcl" >stdout 2>&1)
done;done
for k in 1 2 3;do
 modes='stock flatline';if [[ $k == 2 ]];then modes='flatline stock';fi
 for m in $modes;do bash phase7/profiling/run.sh pdn aes "$m" 4 "$k";done
done
