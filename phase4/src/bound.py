"""Per-edit zero-time edge-stage sensitivity. Keep raw merge, fallbacks and publication."""
import json,sys
from collections import defaultdict
from pathlib import Path
from statistics import median
from verify import rows,pct
root=Path(sys.argv[1]);out={}
for name in ('tech','stress'):
    for d in ('fifo1','eth_miim'):
        old=defaultdict(list);rest=defaultdict(list)
        for seed in (1,7,23):
            for r in rows(root/f'final-{name}02'/f'{d}-dependency-{seed}.gz'):
                if r.get('inverse')!=0 or not(r['born'] or r['retired']):continue
                t=r['wall_ns'];s=r['stats'];j=r['index']
                old[j].append(t/1e6);rest[j].append((t-(0 if s['fallback'] else s['edge_commit_ns']))/1e6)
        p=lambda rows:pct([median(v) for v in rows.values()],.95)
        out[name+'-'+d]=dict(cpu_ms=p(old),zero_stage_ms=p(rest),ratio=p(old)/p(rest))
with Path(sys.argv[2]).open('x') as f:json.dump(out,f,indent=1)
