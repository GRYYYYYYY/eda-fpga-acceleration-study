#!/usr/bin/env bash
set -eu
export P6_BUILD="${P6_BUILD:-/tmp/p6-final}" P6_STEPS=10
lib="${P6_SUITE:-/tmp/p6-suite}/usr/lib/x86_64-linux-gnu"
export LD_LIBRARY_PATH="$lib:$lib/blas:$lib/lapack:${LD_LIBRARY_PATH:-}"
PYTHONPATH="${P6_PY:-/tmp/phase5-py/pkg}" python3 - <<'PY'
import numpy as np,json,os
from pathlib import Path
base=Path(os.environ.get('P6_RUN','/tmp/p6-runs'))
for d in ['gcd','aes']:
    v=np.load(base/f'oracle-{d}/0.npz')['v']
    ports=json.loads((base/f'live-{d}/trace.jsonl').read_text().splitlines()[0])['owners']
    thresholds=sorted({v[k]+s for port in ports.values() for i,j,*_ in port for k in (i,j) for s in [-1e-8,1e-8]})
    Path(f'phase6/results/limits-{d}.json').write_text(json.dumps(thresholds)+'\n')
PY
lane(){
    local mode="$1" cpus="$2" threads="$3"
    for d in gcd aes;do
        for k in 1 4 16 32; do
            P6_QCOUNT="$k" SCAN_THREADS="$threads" taskset -c "$cpus" bash phase6/src/run.sh "$mode" "$d" "count$k" || return
        done
        P6_LIMITFILE="$PWD/phase6/results/limits-$d.json" SCAN_THREADS="$threads" taskset -c "$cpus" bash phase6/src/run.sh "$mode" "$d" active || return
    done
}
lane indexed 62 1 & a=$!
lane stock 63 1 & b=$!
lane prepared 64-67 4 & c=$!
lane chol 68-71 4 & d=$!
rc=0
for pid in "$a" "$b" "$c" "$d";do wait "$pid" || rc=1;done
exit "$rc"
