"""Paired local methods with exact restricted counts and explicit count bounds."""
import csv
import gzip
import json
import sys
from pathlib import Path
from time import monotonic
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'oracle'))
from inputs import P,STOCK,FULL,design,remote
from check import verify
from permutation import permute
from search import Model


def compare(bundle):
    rows=design(bundle.name.split('.')[0])[0]
    records=json.load(gzip.open(bundle))
    lookup={(r['cluster'],r['condition']):r for r in records}
    data=[]
    for name,(b,inst) in rows.items():
        w=lookup[name,'D']['witness']
        feasible=lookup[name,'C']['status']
        def add(method,status,maps,pins,kind,t=0,nodes=0,conflicts=0,unit='evaluated',witness=None):
            data.append(dict(case=records[0]['case'],cluster=name,method=method,status=status,oracle=feasible,
                             legal_mappings=maps,output_assignments=pins,count_type=kind,seconds=t,
                             search_nodes=nodes,backtrack_conflicts=conflicts,search_unit=unit))
        ok=lookup[name,'A']['status']=='SAT'
        add('original', 'SAT' if ok else 'FIXED_FAIL',int(ok),int(ok),'exact')
        # Whole BLE5 lane swap moves both local and routed copies. In wide
        # mode either external mux can select the single LUT.
        split=len({path.split('/')[1] for path,rot in w['atoms'].values() if len(rot)==5})
        outputs=len({int(p[3:-1])//2 for p in w['opins']})
        add('lanes','SAT' if ok else 'FIXED_FAIL',2**split if ok else 0,2**outputs if ok else 0,'exact')
        start=monotonic()
        per,stats=permute(w,inst)
        if per:
            verify(inst,per,STOCK)
        add('FLE-permutation','SAT' if per else 'RESTRICTED_FAIL',stats['slot_maps'],stats['opin_assignments'],
            'exact',monotonic()-start,stats['states'],unit='DP states')
        # Starting with identity is part of the search, so common witnesses
        # need no SAT invocation. Run the same identity fast path in both methods.
        for method,grouped in [('molecule-reassignment',False),('pin-aware-intact',True)]:
            start=monotonic()
            met={}
            if ok or (grouped and per):
                status='SAT'
            elif feasible=='UNSAT':
                status='UNSAT'
            else:
                model=Model(inst,STOCK,w,grouped,False)
                status,found,met=model.solve(1)
                if found:
                    verify(inst,found,STOCK)
                if status=='UNSAT-unverified':
                    status='RESTRICTED_FAIL'
            sat=int(status=='SAT')
            add(method,status,sat,sat,'exact' if status=='UNSAT' else 'lower bound',
                monotonic()-start,met.get('decisions',0),met.get('conflicts',0),'SAT decisions')
        r=lookup[name,'C']
        search=r.get('search',[])
        if r.get('reference')=='B-intact':
            search=lookup[name,'B-intact'].get('search',[])
        add('oracle',feasible,int(feasible=='SAT'),int(feasible=='SAT'),'exact' if feasible=='UNSAT' else 'lower bound',
            sum(s['seconds']+s['build_seconds'] for s in search),sum(s['decisions'] for s in search),
            sum(s['conflicts'] for s in search),'SAT decisions')
        add('full-access','SAT',1,1,'lower bound')
    return data

if __name__=='__main__':
    cases=sorted((P/'results/oracle').glob('*.json.gz'))
    with ProcessPoolExecutor(max_workers=4) as pool:
        sets=list(pool.map(compare,cases))
    with (P/'results/algorithms.csv').open('w') as f:
        wr=csv.DictWriter(f,fieldnames=sets[0][0]);wr.writeheader()
        for rows in sets:
            wr.writerows(rows)
