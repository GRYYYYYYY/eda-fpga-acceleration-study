#!/usr/bin/env bash
set -eu
source "$(dirname "$0")/../../profiling/scripts/site.sh"
dir=$(realpath -m "$1"); mkdir "$dir"; cd "$dir"
export FIX=$dir
python3 "$STUDY/experiments/scripts/fixtures.py" "$FIX"
export PATH="$SHARED/Xilinx/Vivado/2022.2/bin:$PATH"
failed=0
for TOP in word_run tile_join; do
 export TOP
 mkdir "$TOP-run"
 (cd "$TOP-run" && "$SHARED/Xilinx/Vitis_HLS/2022.2/bin/vitis_hls" -f "$STUDY/experiments/scripts/hls.tcl" >flow.log 2>&1) || { echo "$TOP failed"; failed=1; }
done

exit "$failed"
