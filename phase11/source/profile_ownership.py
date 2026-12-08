"""Exploratory equal-budget ownership trained only on original bindings in development circuits."""
from collections import Counter
import json,sys
from native import P
from rr import make
sys.path.insert(0,str(P/'oracle'))
from domain import cases,Fabric,qnum,slot
from study import run
from cohort import dev,held
f=Fabric('frac');counts=Counter()
for c in dev:
    if c=='ten':continue
    for seed in (1,7):
        for i,w,_ in cases('frac',c,seed).values():
            for p,n in w['opins'].items():
                if n in i['far']:counts[slot(f.owners[qnum(p)])]+=1
nslots=len({slot(f.owners[q]) for q in f.mask['sparse']})
owners=sorted(f.slots,key=lambda s:(-counts[s],s))[:nslots]
mask=sorted(q for q,p in f.owners.items() if slot(p) in owners)
(P/'architectures/profile-training.json').write_text(json.dumps(dict(circuits=dev[1:],counts=counts,mask=mask),indent=2)+'\n')
make('frac',['profile'])
for seed in (1,7):
    for c in (dev+held if seed==1 else (dev+held)[::-1]):run('frac',c,seed,'profile')
