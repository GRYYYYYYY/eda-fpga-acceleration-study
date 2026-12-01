#!/usr/bin/env bash
# Build a separate run tree without opening a production repository for writing.
set -euo pipefail
source "$(dirname "$0")/../../profiling/scripts/site.sh"
original=$STUDY
export VTR=$(realpath "$VTR")
dest=$(realpath -m "$1")
mkdir "$dest"
cd "$dest"
mkdir -p profiling/{raw_results,scripts} experiments/{scripts,results} fpga_architecture/{hls,synthesis} source_analysis/repos logs
cp -a "$original/profiling/scripts/." profiling/scripts/
cp -a "$original/experiments/scripts/." experiments/scripts/
cp -a "$original/software_prototypes" .
cp -a "$original/fpga_architecture/hls/." fpga_architecture/hls/
ln -s "$original/source_analysis/repos/klayout-python" source_analysis/repos/klayout-python
source profiling/scripts/site.sh
export PYTHONPATH="$dest/source_analysis/repos/klayout-python"
raw=profiling/raw_results
bash profiling/scripts/run_native.sh "$raw/native02" rcx:gcd:bench rcx:aes:bench rcx:ibex:bench rcx:gcd:export rcx:aes:export rcx:ibex:export rcx:aes:sample rcx:ibex:sample route:gcd:bench route:gcd:sample
bash profiling/scripts/run_native.sh "$raw/native03" sta:gcd:bench sta:aes:bench sta:aes:sample grt:gcd:bench grt:gcd:sample place:ar01:bench place:ar01:sample
bash profiling/scripts/run_native.sh "$raw/native04" sta:tinyRocket:bench
bash profiling/scripts/run_native.sh "$raw/native05" power:gcd:bench power:aes:bench power:aes:sample
python3 profiling/scripts/sta_clean.py "$raw/sta-oracle01"
bash profiling/scripts/vpr.sh "$raw/vpr01"
bash profiling/scripts/abc.sh "$raw/abc01"
bash profiling/scripts/klayout.sh "$raw/native02" "$raw/layout03"
mkdir -p "$raw/ksample01/aes" "$raw/boundary01" "$raw/edit01" "$raw/tiles01"
g++ -std=c++17 -O2 -fPIC -shared -DPY_ONLY -I/usr/include/tcl profiling/scripts/probe.cpp -ltcl -o "$raw/ksample01/hook.so"
(cd "$raw/ksample01/aes" && ACTION=check KHOOK="$dest/$raw/ksample01/hook.so" GDS="$dest/$raw/layout03/aes.gds" GAP=500 taskset -c 8 python3 "$dest/profiling/scripts/layout.py" >stdout)
python3 profiling/scripts/symbolize.py "$raw"/native{02,03,05} "$raw/ksample01"
for design in gcd aes ibex; do
    gap=500
    if [[ $design = gcd ]]; then gap=1000; fi
    taskset -c 8-11 python3 profiling/scripts/boundary.py "$raw/layout03/$design.gds" "$gap" >"$raw/boundary01/$design.jsonl"
    taskset -c 9 python3 profiling/scripts/edit_drc.py "$raw/native02/rcx-$design-export-0/boxes.tsv" "$gap" >"$raw/edit01/$design.jsonl"
done
for threads in 1 4; do
    taskset -c 8-11 python3 profiling/scripts/tiles.py "$raw/layout03/aes.gds" 500 "$threads" >"$raw/tiles01/aes-$threads.jsonl"
done
bash profiling/scripts/hierarchy.sh "$raw/hierarchy03"
PLANE=li1 bash profiling/scripts/hierarchy.sh "$raw/hierarchy04"
bash software_prototypes/run_spatial.sh experiments/results/spatial01
bash software_prototypes/run_updates.sh experiments/results/updates01
bash software_prototypes/local_spacing.sh experiments/results/local01
python3 profiling/scripts/relink_probe.py "$raw/instrumented01"
bash profiling/scripts/replay_rcx.sh "$raw/rc-replay01"
bash experiments/scripts/run_words.sh experiments/results/words01
bash experiments/scripts/wordpack.sh experiments/results/wordpack01
bash experiments/scripts/packs.sh experiments/results/pack01
python3 profiling/scripts/summarize.py profiling/summary02
bash experiments/scripts/hls.sh fpga_architecture/synthesis/hls01
for top in word_run tile_join; do
    report=fpga_architecture/synthesis/hls01/$top-run/$top/solution/sim/report/${top}_cosim.rpt
    rg -q 'Verilog\s*\|\s*Pass' "$report"
done

python3 "$original/experiments/scripts/validate.py" "$dest"
