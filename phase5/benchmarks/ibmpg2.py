"""Reduced nodal DC assembly for the published IBM PG2 deck and solution."""
import bz2
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import splu

def run(folder):
    def lines(ext):
        return bz2.open(folder/f'ibmpg2.{ext}.bz2','rt')
    parent={}
    def root(p):
        while parent.setdefault(p,p)!=p:
            parent[p]=parent[parent[p]]
            p=parent[p]
        return p
    elements=[]
    start=time.perf_counter()
    for line in lines('spice'):
        if line[0].lower() in 'vri':
            label,i,j,value=line.split()
            kind=label[0].lower()
            x=float(value)
            if x==0 and kind in 'rv':
                parent[root(i)]=root(j)
            else:
                elements.append((kind,i,j,x))
    pins={root('0'):0.}
    for k,i,j,x in elements:
        if k=='v':
            assert root(j)==root('0')
            p=root(i)
            assert p not in pins or pins[p]==x
            pins[p]=x
    ids={}
    for _,i,j,_ in elements:
        for p in (root(i),root(j)):
            if p not in pins:ids.setdefault(p,len(ids))
    b=np.zeros(len(ids))
    rows=[];cols=[];values=[]
    for k,i,j,x in elements:
        i,j=root(i),root(j)
        if k=='i':
            if i in ids:b[ids[i]]-=x
            if j in ids:b[ids[j]]+=x
        if k=='r' and i!=j:
            g=1/x
            for p,q in [(i,j),(j,i)]:
                if p not in ids:continue
                row=ids[p]
                rows.append(row);cols.append(row);values.append(g)
                if q in ids:rows.append(row);cols.append(ids[q]);values.append(-g)
                else:b[row]+=g*pins[q]
    a=sparse.csc_matrix((values,(rows,cols)),shape=(len(b),len(b)))
    if len(sys.argv)>2:
        target=Path(sys.argv[2]); sparse.save_npz(target,a); np.save(target.with_suffix(".npy"),b)
    setup=time.perf_counter()-start
    start=time.perf_counter()
    factor=splu(a)
    v=factor.solve(b)
    solve=time.perf_counter()-start
    errors=[]
    for line in lines('solution'):
        p,val=line.split()
        p=root('0' if p=='G' else p)
        predicted=v[ids[p]] if p in ids else pins[p]
        errors.append(abs(predicted-float(val)))
    assert max(errors)<1e-5
    rng=np.random.default_rng(1908)
    edges=sparse.triu(a,k=1).tocoo()
    trials=[]
    # Threshold for absolute nodal voltage. This deck includes both supply and ground.
    threshold=1.4
    gap=min(abs(v-threshold))
    for e in rng.choice(len(edges.data),32,replace=False):
        i,j=edges.row[e],edges.col[e]
        dg=-.5*(-edges.data[e])
        edit=a+sparse.csc_matrix(([dg,-dg,-dg,dg],([i,i,j,j],[i,j,i,j])),shape=a.shape)
        ref=splu(edit).solve(b)
        bound=abs(v[i]-v[j])
        error=max(abs(ref-v))
        flips=np.count_nonzero((ref>=threshold)!=(v>=threshold))
        passed=bound+2e-8<gap
        assert error<=bound+2e-8 and not (passed and flips)
        trials.append(dict(i=int(i),j=int(j),upper_V=bound,actual_V=error,flags=int(flips),accepted=bool(passed)))
    return dict(free=len(b),nnz=a.nnz,reference_values=len(errors),max_error_V=max(errors),assemble_s=setup,factor_solve_s=solve,threshold_V=threshold,gap_V=gap,trials=trials,sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.glob('ibmpg2.*.bz2')})

if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1])),indent=2))
