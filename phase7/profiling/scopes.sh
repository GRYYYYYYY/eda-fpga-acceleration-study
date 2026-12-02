#!/usr/bin/env bash
set -eu
source profiling/scripts/site.sh
export P7_BUILD=${P7_BUILD:-/tmp/p7-scopes} P7_CPUS=72-75
dir=${P7_RUN:-/tmp/p7-runs}
gcc -O2 -shared -fPIC -I/usr/include/tcl phase7/profiling/alloc_stage.c -ltcl -o "$dir/scopes.so"
for m in native flatline;do LD_PRELOAD="$dir/scopes.so" bash phase7/profiling/run.sh pdn aes "$m" 1 scopes;done
d="$dir/pdngen-scopes";mkdir -p "$d"
(cd "$d";LD_PRELOAD="$dir/scopes.so" "$P7_BUILD/openroad" -no_init -exit "$STUDY/phase7/profiling/pdngen.tcl" >stdout 2>&1)
python3 - <<'PY'
import csv,os,re
from pathlib import Path
root=Path(os.environ.get('P7_RUN','/tmp/p7-runs'))
with Path('phase7/results/scope-allocations.csv').open('w') as f:
 w=csv.writer(f,lineterminator='\n');w.writerow(['run','scope','calls','requested_bytes'])
 for p in sorted(root.glob('*scopes*/stdout')):
  for n,b,label in re.findall(r'^SCOPE_ALLOC (\d+) (\d+) (.+)$',p.read_text(),re.M):
   w.writerow([p.parent.name,label,n,b])
PY
