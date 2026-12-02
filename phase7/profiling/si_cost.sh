#!/usr/bin/env bash
set -eu
source profiling/scripts/site.sh
export P7_RUN="${P7_RUN:-/tmp/p7-runs}" PYTHONPATH="${P7_PY:-/tmp/phase5-py/pkg}" OPENBLAS_NUM_THREADS=1
export SPICE="${SPICE:-/tmp/p7-spice/usr/bin/ngspice}" LD_LIBRARY_PATH="/tmp/p7-spice/usr/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}"
/usr/bin/time -v taskset -c 68-71 python3 phase7/profiling/refine.py
/usr/bin/time -v taskset -c 68-71 python3 phase7/profiling/linear_cost.py
(cd phase7/profiling; python3 -c 'import cProfile,os; from pathlib import Path;from linear_cost import parse,work; p=cProfile.Profile();p.enable(); models,_=parse(Path(os.environ["OR_SRC"])/"src/sta/examples/gcd_sky130hd.spef"); [work((m,1)) for m in models];p.disable();p.dump_stats(os.environ["P7_RUN"]+"/linear.prof")')
