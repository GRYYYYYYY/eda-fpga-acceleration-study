#!/usr/bin/env bash
set -eu
suite="${P6_SUITE:-/tmp/p6-suite}/usr"
lib="$suite/lib/x86_64-linux-gnu"
export LD_LIBRARY_PATH="$lib:$lib/blas:$lib/lapack:${LD_LIBRARY_PATH:-}"
export P6_CHOL="${P6_CHOL:-/tmp/p6-chol.so}"
g++ -std=c++17 -O3 -fPIC -shared -I"$suite/include/suitesparse" phase6/src/cholesky.cpp -L"$lib" -lcholmod -o "$P6_CHOL"
OPENBLAS_NUM_THREADS=1 PYTHONPATH="${P6_PY:-/tmp/phase5-py/pkg}" python3 phase6/src/numeric.py
