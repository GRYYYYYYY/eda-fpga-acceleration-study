"""Audit physical buffer insertion, PG hookup and relocation against native snapshots."""
import csv,gzip,hashlib,json,os
from pathlib import Path
import numpy as np
from verify import read_grid,diff
from workload_constants import limits
wd=Path(os.environ.get('P6_RUN','/tmp/p6-runs'))
records=[]
for stem in ('tool-aes','tool-aes-connected'):
    folder=wd/stem;live=wd/(stem+'-live')
    old=None
    for ref,test in zip(map(json.loads,gzip.open(folder/'events.jsonl.gz','rt')),
                        map(json.loads,gzip.open(live/'events.jsonl.gz','rt')),strict=True):
        assert ref['edits']==test['edits']
        service=test.get('service')
        if not service:continue
        row=dict(workload=stem,gen=ref['gen'],cmd=ref['cmd'],objects=len(ref['edits']),
                 status=ref['status'],mode=service['path'],ms=service['transaction_ms'])
        wired=lambda x:x is not None and any(name=='VDD' and net=='VDD' for name,net in x[4])
        row['newly_power_connected']=sum(wired(e['new']) and not wired(e['old']) for e in ref['edits'] if e['key'].startswith('inst'))
        if ref['status']=='solved':
            new=read_grid(folder/f"{ref['gen']}.npz")
            row.update(diff(old or new,new))
            v=new[3][new[1].diagonal()>0]
            assert [hashlib.sha256(np.flatnonzero(v<t).astype('i4').tobytes()).hexdigest() for t in limits]==service['published_sha256']
            old=new
        else:
            assert service['path']=='no_solution' and not service.get('published_sha256')
        records.append(row)
out=Path(__file__).resolve().parents[1]/'results/buffer-ecos.csv'
with out.open('w') as f:
    w=csv.DictWriter(f,sorted(set().union(*(r.keys() for r in records))),lineterminator='\n');w.writeheader();w.writerows(records)
