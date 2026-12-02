import csv,gzip,hashlib,json,os
from pathlib import Path
import numpy as np
from verify import read_grid,diff
from workload_constants import limits
root=Path(__file__).resolve().parents[1]
wd=Path(os.environ.get('P6_RUN','/tmp/p6-runs'))
rows=[]
for design in ['gcd','aes']:
    oracle=wd/f'topo-{design}-oracle'
    live=wd/f'topo-{design}-live'
    oo=list(map(json.loads,gzip.open(oracle/'events.jsonl.gz','rt')))
    ll=list(map(json.loads,gzip.open(live/'events.jsonl.gz','rt')))
    assert len(oo)==len(ll)==5
    for a,b in zip(oo,ll):
        assert a['edits']==b['edits']
        s=b['service'];gen=a['gen']
        row=dict(design=design,gen=gen,cmd=a['cmd'],objects=len(a['edits']),oracle=a['status'],live=s['path'],
                 ms=s['transaction_ms'])
        if a['status']=='no_solution':
            assert s['path']=='no_solution' and not s.get('published_sha256')
        else:
            new=read_grid(oracle/f'{gen}.npz')
            if gen==0:old=new
            row.update(diff(old,new))
            v=new[3][new[1].diagonal()>0]
            assert [hashlib.sha256(np.flatnonzero(v<t).astype('i4').tobytes()).hexdigest() for t in limits]==s['published_sha256']
            old=new
        rows.append(row)
with (root/'results/topology.csv').open('w') as f:
    w=csv.DictWriter(f,sorted(set().union(*(r.keys() for r in rows))),lineterminator='\n');w.writeheader();w.writerows(rows)
