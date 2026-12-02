"""Independent stamp and alarm audit against the stock binary's reconstruction."""
from pathlib import Path
import json
import csv
import os
import numpy as np
from scipy import sparse
from workload_constants import limits

def read_grid(path):
    with np.load(path) as f:
        return (f['names'],sparse.csc_matrix((f['data'],f['idx'],f['ptr'])),f['j'],
                f['v'] if 'v' in f.files else None)

def stamp(g,edges):
    rows=[]; cols=[]; data=[]
    for i,j,d in edges:
        rows.extend([i,i,j,j]);cols.extend([i,j,i,j]);data.extend([d,-d,-d,d])
    return g+sparse.csc_matrix((data,(rows,cols)),shape=g.shape)

def maxabs(x):return np.max(abs(x),initial=0.)

def diff(old,new):
    na,a,j=old[:3]; nb,b,k=new[:3]
    names=np.union1d(na,nb)
    def expand(n,m,rhs):
        ids=np.searchsorted(names,n)
        c=m.tocoo()
        r=np.zeros(len(names));r[ids]=rhs
        return sparse.csc_matrix((c.data,(ids[c.row],ids[c.col])),shape=(len(names),len(names))),r
    a,j=expand(na,a,j); b,k=expand(nb,b,k)
    c=sparse.triu(b-a,k=1).tocoo()
    changed=abs(c.data)>1e-10
    return dict(nodes_added=len(nb)-len(np.intersect1d(na,nb)),nodes_removed=len(na)-len(np.intersect1d(na,nb)),
                pairs_changed=int(changed.sum()),rhs_changes=int(np.count_nonzero(abs(k-j)>1e-13)))

def verify(design,base,out):
    live=base/f'live-{design}'; oracle=base/f'oracle-{design}'
    trace=[json.loads(s) for s in (live/'trace.jsonl').read_text().splitlines()]
    previous=None
    records=[]
    for row in trace:
        gen=row['gen']
        ref=read_grid(oracle/f'{gen}.npz')
        names,g,j,v=ref
        if gen==0 or row['path']!='ports':seed=read_grid(live/f'grid{gen}.npz')
        sn,sg,sj,_=seed
        assert len(np.unique(sn))==len(sn) and len(np.unique(names))==len(names) and np.array_equal(sn,names)
        q=stamp(sg,row.get('stamps',[]))
        err_g=maxabs((q-g).data)
        assert err_g<1e-9 and maxabs(sj-j)<1e-12,(design,gen,err_g,maxabs(sj-j))
        phys=np.flatnonzero(g.diagonal()>0); src=np.flatnonzero(g.diagonal()==0)
        clamps=g[src,:].tocsr().indices
        a=np.load(live/f'answer{gen}.npz')
        pred=a['v']; actual=v[phys]
        error=pred-actual
        full=v.copy();full[phys]=pred
        r=g@full-j
        summary=dict(design=design,gen=gen,label=row['label'],path=row['path'],physical=len(phys),
              stamp_max_S=err_g,rhs_max_A=maxabs(sj-j),max_V=maxabs(error),rms_V=np.sqrt(np.mean(error**2)),
              residual_KCL_A=maxabs(r[phys]),source_V=maxabs(pred[clamps]-j[src]),
              **diff(previous or ref,ref))
        # Evaluate the independent historical original-via owner hypothesis even on rebuilds.
        if row['label'].startswith('delete'):
            slot=row['edits'][0]['slot']
            edges=[(i,k,-value) for i,k,value,cuts in trace[0]['owners'][str(slot)]]
            hyp=stamp(first[1],edges)
            summary['shadow_original_stamp_S']=maxabs((hyp-g).data) if np.array_equal(first[0],names) else None
        if not gen:first=ref
        for k,t in enumerate(limits):
            ids=a[f'q{k}']
            oracle_ids=np.flatnonzero(actual<t)
            fp=np.setdiff1d(ids,oracle_ids);fn=np.setdiff1d(oracle_ids,ids)
            change=0
            if previous:
                pn,pg,pj,pv=previous
                pi=np.flatnonzero(pg.diagonal()>0)
                change=len(np.setxor1d(names[oracle_ids],pn[pi[pv[pi]<t]]))
            records.append(dict(summary,limit=t,fp=len(fp),fn=len(fn),changed_ids=change,alarms=len(ids),
                            evaluated=row['queries'][k]['evaluated'],ambiguous=row['queries'][k]['ambiguous']))
            assert not len(fp) and not len(fn),(design,gen,t,len(fp),len(fn))
        previous=ref
    with (out/f'verify-{design}.csv').open('w') as f:
        w=csv.DictWriter(f,sorted(set().union(*(r.keys() for r in records))),lineterminator='\n')
        w.writeheader();w.writerows(records)

if __name__=='__main__':
    out=Path(__file__).resolve().parents[1]/'results'
    for d in ('gcd','aes'):verify(d,Path(os.environ.get('P6_RUN','/tmp/p6-runs')),out)
