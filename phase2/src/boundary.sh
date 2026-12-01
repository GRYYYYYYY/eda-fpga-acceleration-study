#!/usr/bin/env bash
set -eu
source "$(dirname "$0")/../../profiling/scripts/site.sh"
dest=$(realpath -m "$1");mkdir "$dest"
{ hostname; uname -rm; lscpu; taskset -pc $$; cat /sys/fs/cgroup/cpu.max; /opt/xilinx/xrt/bin/xbutil examine; command -v nvidia-smi || true; ls /dev/dri /dev/nvidia0 2>&1 || true; } >"$dest/host.txt" 2>&1
export PYTHONPATH="$STUDY/source_analysis/repos/klayout-python" PYTHONHASHSEED=0
i=0
for f in "$STUDY"/phase2/inputs/layout01/{aes-36000,ibex-36000}.json "$STUDY"/phase2/inputs/real02/router-gcd.json; do
 (
   name=$(basename "$f" .json); export RULE_SET=tech
   if [[ "$name" == router* ]]; then export RULE_SET=nangate;fi
   taskset -c "$((60+i))" python3 "$STUDY/phase2/src/pack_boundary.py" "$f" "$dest/$name.jsonl" 2>"$dest/$name.log"
 ) &
 i=$((i+1))
done
wait
