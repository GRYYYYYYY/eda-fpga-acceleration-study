#!/usr/bin/env bash
set -eu
source "$(dirname "$0")/site.sh"
export PYTHONPATH="$STUDY/source_analysis/repos/klayout-python"
base=$(realpath "$1"); dir=$(realpath -m "$2"); mkdir "$dir"
for design in gcd aes ibex; do
 export BOXES="$base/rcx-$design-export-0/boxes.tsv" GDS="$dir/$design.gds"
 export DBU=$(awk '/^DBU/{print $2}' "$base/rcx-$design-export-0/stdout")
 export GAP=$((DBU/2))
 (cd "$dir" && ACTION=create taskset -c 8 python3 "$STUDY/profiling/scripts/layout.py" >"$design-create.log" 2>&1)
 for r in 0 1 2 3; do
   mkdir "$dir/$design-$r"
   (cd "$dir/$design-$r" && ACTION=check /usr/bin/time -f '%e %U %S %P %M %I %O' -o usage taskset -c 8 python3 "$STUDY/profiling/scripts/layout.py" >stdout 2>&1)
 done
done
