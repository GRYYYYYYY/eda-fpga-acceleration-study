"""Projected model counting. A timeout retains a certified lower bound, never an exact count."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from time import monotonic
from inputs import design,P,STOCK,FULL
from check import verify
from search import Model,Solver
from permutation import permute


def enumerate_projection(model,which,seconds):
    count=0
    start=monotonic()
    with Solver(name='g4',bootstrap_with=model.cnf) as s:
        while seconds is None or monotonic()-start < seconds:
            s.conf_budget(250)
            ok=s.solve_limited()
            if ok is None:continue
            if not ok:return count,'EXACT'
            m=s.get_model()
            w,cut=model.witness(m)
            if cut is not None:
                s.add_clause(cut)
                continue
            verify(model.inst,w,model.mask)
            pos=set(m)
            if which=='Q':
                keep=[model.var('pin',p,n) for n in model.inst['sinks'] for p in range(20) if model.var('pin',p,n) in pos]
            else:
                keep=[];slots=set()
                for n in model.atoms:
                    c=next(c for c in range(20) if model.var('atom',c,n) in pos)
                    keep.append(model.var('atom',c,n))
                    slots.add(c//2)
                for slot in slots:
                    wide=model.var('wide',slot)
                    keep.append(wide if wide in pos else -wide)
            s.add_clause([-lit for lit in keep])
            count+=1
    return count,'TIMEOUT'


def case_counts(arg):
    file,seconds=arg
    case=file.name.split('.')[0]
    instances=design(case)[0]
    data=json.load(gzip.open(file))
    indexed={(r['cluster'],r['condition']):r for r in data}
    output=[]
    for name,(_,i) in instances.items():
        for method,cond,grouped,relays,mask in [
            ('molecule-reassignment','C',False,False,STOCK),('pin-aware-intact','B-intact',True,False,STOCK),
            ('oracle','C',False,True,STOCK),('full-access','D',False,True,FULL)]:
            row=dict(case=case,cluster=name,method=method)
            r=indexed[name,cond]
            witness=None
            if r['status']=='SAT':
                while 'reference' in r:r=indexed[name,r['reference']]
                tmp=r['witness']
                if relays or all(v!='wire' for v in tmp['modes'].values()):
                    witness=tmp
            model=None
            if r['status']!='UNSAT':
                model=Model(i,mask,indexed[name,'D']['witness'],grouped,relays,True)
            for which in ('M','Q'):
                start=monotonic()
                n,status=(0,'EXACT') if model is None else enumerate_projection(model,which,seconds)
                if witness and n==0:
                    assert status!='EXACT'
                    n=1
                row[which]=n;row[which+'_count_status']=status;row[which+'_seconds']=monotonic()-start
            output.append(row)
    print(case,'completed count budgets',flush=True)
    return output


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('cases',nargs='*')
    p.add_argument('--seconds',type=float,default=None,help='per projection; omit to exhaust')
    p.add_argument('--out',required=True)
    args=p.parse_args()
    files=[f for f in sorted((P/'results/oracle').glob('*.gz')) if
           (f.name.split('.')[0] in args.cases if args.cases else 'sector' not in f.name)]
    with ProcessPoolExecutor(max_workers=4) as pool, open(args.out,'w') as dest:
        writer=None
        for rows in pool.map(case_counts,[(f,args.seconds) for f in files]):
            if writer is None:
                writer=csv.DictWriter(dest,fieldnames=rows[0]);writer.writeheader()
            writer.writerows(rows);dest.flush()
