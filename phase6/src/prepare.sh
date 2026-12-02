#!/usr/bin/env bash
set -eu
cd "$(git rev-parse --show-toplevel)"
source profiling/scripts/site.sh
target="${P6_BUILD:-/tmp/p6-final}"
python3 phase6/src/build.py "$target"
g++ -O3 -std=c++17 -fopenmp -shared -fPIC phase6/src/{bridge,scan}.cpp -o "$target/bridge.so"
