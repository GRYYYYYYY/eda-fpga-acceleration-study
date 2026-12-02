"""Electrical controls independent of the physical journal and the primary frozen queries."""
import csv,json,os
from pathlib import Path
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import splu
from verify import read_grid,stamp,maxabs
from electrical import Rail
from time import perf_counter_ns
results=Path(__file__).resolve().parents[1]/'results'
base=Path(os.environ.get('P6_RUN','/tmp/p6-runs'))
rows=[]
def timed(fn,*args):
    t=perf_counter_ns();ans=fn(*args)
    return ans,(perf_counter_ns()-t)/1e6

def evaluate(name,a,b,pairs,limits,offset):
    lu=splu(a)
    x=lu.solve(b)+offset
    for i,j,d in pairs:
        rhs=np.zeros(len(b));rhs[i]=1;rhs[j]=-1
        z,zms=timed(lu.solve,rhs)
        slope=z*(x[j]-x[i])
        r=z[i]-z[j]; rate=d/(1+d*r)
        mod=stamp(a,[(i,j,d)]).tocsc()
        ref=splu(mod).solve(b)+offset
        projected=x+rate*slope
        for threshold in limits:
            near=min(abs(x-threshold))
            # Phase 5 per-port crossing index with a dense FP64 comparison oracle.
            valid=slope!=0
            ix=np.flatnonzero(valid)
            t=perf_counter_ns()
            with np.errstate(over='ignore',divide='ignore',invalid='raise'):
                cuts=(threshold-x[ix])/slope[ix]
            order=np.argsort(cuts);cuts=cuts[order];ix=ix[order]
            setup=(perf_counter_ns()-t)/1e6
            t=perf_counter_ns()
            lo=cuts.searchsorted(min(0,rate),'left');hi=cuts.searchsorted(max(0,rate),'right')
            hit=ix[lo:hi];flip=hit[(projected[hit]<threshold)!=(x[hit]<threshold)]
            elapsed=(perf_counter_ns()-t)/1e6
            t=perf_counter_ns()
            bound=abs(d*(x[i]-x[j]))/(-a[i,j]+d)
            candidates=np.flatnonzero(abs(x-threshold)<=bound+1e-9)
            mask=x<threshold;mask[candidates]=projected[candidates]<threshold
            screen=(perf_counter_ns()-t)/1e6
            pred=x<threshold;pred[flip]=~pred[flip]
            rows.append(dict(design=name,i=i,j=j,d=d,threshold=threshold,z_ms=zms,setup_ms=setup,
                index_ms=elapsed,index_bytes=ix.nbytes+cuts.nbytes,global_accept=bool(near>bound+1e-9),
                margin_ms=screen,candidates=len(candidates),changed=len(flip),crossing_errors=np.count_nonzero(pred!=(ref<threshold)),
                margin_errors=np.count_nonzero(mask!=(ref<threshold)),max_V=maxabs(ref-projected)))
for name in ('gcd','aes'):
    names,g,j,v=read_grid(base/f'oracle-{name}/0.npz')
    src=np.flatnonzero(g.diagonal()==0);clamps=g[src,:].tocsr().indices
    free=np.setdiff1d(np.arange(len(j)),np.r_[src,clamps])
    index={k:i for i,k in enumerate(free)}
    owners=json.loads((base/f'live-{name}/trace.jsonl').read_text().splitlines()[0])['owners']
    edges=[(index[i],index[k],d) for key in ('1','3','6','8','11','15') for i,k,d,c in owners[key]]
    evaluate(name,g[free,:][:,free],j[free],edges,[1.060,1.080,1.0996,1.100],j[src[0]])
folder=Path(os.environ.get('P6_IBM','/tmp/p5-ibm'))
a=sparse.load_npz(folder/'pg2.npz');b=np.load(folder/'pg2.npy')
old=json.loads((results.parents[1]/'phase5/results/ibmpg2.json').read_text())
evaluate('ibmpg2',a,b,[(v['i'],v['j'],.5*a[v['i'],v['j']]) for v in old['trials']],[1.4],0)
with (results/'indexes.csv').open('w') as f:
    w=csv.DictWriter(f,rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)

def tiny(edges):
    a=np.zeros((5,5))
    for i,j,g in edges:
        a[i,i]+=g;a[j,j]+=g;a[i,j]-=g;a[j,i]-=g
    a[0,4]=a[4,0]=1
    return sparse.csc_matrix(a),np.array([0.,0.,-.001,0.,1.]),4
edges=[(0,1,1.),(1,2,1.),(2,3,1.)]
checks=[]
for label,grid,changes in [
    ('final_branch',edges,{(1,2):-1.}),('almost_floating',edges,{(1,2):-1.+2**-30}),
    ('disconnected',edges[:1]+edges[2:],{}),('shared_port',edges,{(1,2):1.,(2,3):1.}),
    ('mixed_sign',edges,{(1,2):-.5,(2,3):1.})]:
    try:
        matrix,b,n=tiny(grid);rail=Rail(matrix,b,n);state=rail.state(changes)
        v=rail.volts.copy()
        for c,(z,_,_) in zip(state[1],state[0]):v+=c*z
        ref=splu(stamp(matrix,[(i,j,d) for (i,j),d in changes.items()]).tocsc()).solve(b)[:n]
        ids,count,amb=rail.query(state,float(v[2]))
        checks.append(dict(case=label,path='bounded',error=maxabs(v-ref),bound=state[2],near_boundary=amb))
    except ValueError as e:checks.append(dict(case=label,path='refuse_update',reason=str(e)))
assert checks[0]['path']==checks[2]['path']=='refuse_update'
assert all(x.get('error',0)<=x.get('bound',0) for x in checks)
(results/'boundary-controls.json').write_text(json.dumps(checks,indent=2)+'\n')
