#!/usr/bin/env bash
# From a clean branch checkout; Python must import NumPy and SciPy.
set -euo pipefail
p5=$(cd "$(dirname "$0")/.." && pwd)
dst=$(realpath -m "${1:?fresh replay directory}")
mkdir "$dst"
python3 "$p5/benchmarks/raw_store.py" restore "$dst"
export OPENBLAS_NUM_THREADS=1
g++ -std=c++17 -O3 "$p5/prototypes/sweep.cpp" -o "$dst/sweep"
g++ -std=c++17 -O3 -march=native -fopenmp -I/usr/include/eigen3 "$p5/prototypes/cpu_solver.cpp" -o "$dst/ldlt"
for design in pdn-gcd-export-1-0 pdn-aes-export-1-0 sky-aes sky-ibex; do
    dir=$dst/profiling/raw/$design
    label=${design#pdn-}
    label=${label%-export-1-0}
    result=$dst/$label
    "$dst/sweep" "$dir/incidence.txt" "$dst/$label-sweep.txt" >"$dst/$label-sweep.csv"
    python3 "$p5/prototypes/rail.py" "$dir" "$result"
    python3 "$p5/prototypes/cpu_fixture.py" "$dir" "$result/edits.csv" "$dst/solver.txt"
    "$dst/ldlt" "$dst/solver.txt" >"$result/compiled.csv"
done
g++ -O3 -std=c++14 -DGEOMETRY "$p5/fpga/tops.cpp" "$p5/fpga/check.cpp" -o "$dst/check_geometry"
g++ -O3 -std=c++14 "$p5/fpga/tops.cpp" "$p5/fpga/check.cpp" -o "$dst/check_screen"
cp "$dst/aes-sweep.txt" "$dst/sweep.txt"
cp "$dst/aes/screen.txt" "$dst/screen.txt"
(cd "$dst" && ./check_geometry && ./check_screen)
