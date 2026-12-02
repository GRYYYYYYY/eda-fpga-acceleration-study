"""Compare native physical stamps under several independent sparse solution algorithms."""
import ctypes as ct
import csv
import json
import os
from pathlib import Path
from time import perf_counter_ns
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import splu,cg,LinearOperator
from verify import read_grid,stamp,maxabs

lib=ct.CDLL(os.environ.get('P6_CHOL','/tmp/p6-chol.so'))
P=ct.c_void_p; I=ct.c_int
lib.factor_new.argtypes=[I,P,P,P];lib.factor_new.restype=P
lib.numeric.argtypes=[P,I,P,P,P];lib.modify.argtypes=[P,I,I,P,P,P]
lib.solve.argtypes=[P,I,P,P];lib.release.argtypes=[P]
def ptr(x):return x.ctypes.data

def timed(fn,*args):
    t=perf_counter_ns();v=fn(*args);return v,(perf_counter_ns()-t)/1e6

def matargs(a):
    a.sort_indices()
    return (a.shape[0],ptr(a.indptr),ptr(a.indices),ptr(a.data))

def trial(design):
    wd=Path(os.environ.get('P6_RUN','/tmp/p6-runs'))
    records=[json.loads(s) for s in (wd/f'live-{design}/trace.jsonl').read_text().splitlines()]
    names,g,j,native=read_grid(wd/f'oracle-{design}/0.npz')
    src=np.flatnonzero(g.diagonal()==0); clamp=g[src,:].tocsr().indices
    keep=np.setdiff1d(np.arange(len(j)),np.r_[src,clamp])
    n=len(keep)
    mapped=np.full(len(j),-1);mapped[keep]=np.arange(n)
    base=g[keep,:][:,keep].tocsc();b=j[keep];v0=j[src[0]]
    chol,order_ms=timed(lib.factor_new,*matargs(base))
    assert chol
    ok,initial_ms=timed(lib.numeric,chol,*matargs(base));assert ok
    reusable=lib.factor_new(*matargs(base))
    lu=splu(base)
    x0=lu.solve(b)
    old=x0.copy();zs={};active={};prior={}
    for rec in records[:22]:
        gen=rec['gen']
        for e in rec['edits']:
            sign=1 if e['op'] in ('add','restore') else -1
            for i,h,d,_ in records[0]['owners'][str(e['slot'])]:
                key=(int(mapped[i]),int(mapped[h]))
                active[key]=active.get(key,0.)+sign*d
        active={edge:d for edge,d in active.items() if abs(d)>1e-14}
        assert all(min(edge)>=0 for edge in active)
        edges=list(active)
        a=stamp(base,[(i,h,d) for (i,h),d in active.items()]).tocsc()
        a.sort_indices()
        diff={k:active.get(k,0)-prior.get(k,0) for k in active.keys()|prior.keys()}
        diff={k:d for k,d in diff.items() if d}
        u=np.array([p[0] for p in diff],'i4');v=np.array([p[1] for p in diff],'i4');d=np.array(list(diff.values()))
        ok,up=timed(lib.modify,chol,n,len(u),ptr(u),ptr(v),ptr(d));assert ok
        x=np.empty(n)
        ok,tri=timed(lib.solve,chol,n,ptr(b),ptr(x));assert ok
        ok,symbolic=timed(lib.numeric,reusable,*matargs(a));assert ok
        reuse=np.empty(n)
        ok,reuse_s=timed(lib.solve,reusable,n,ptr(b),ptr(reuse));assert ok
        full,full_ms=timed(splu,a)
        independent,solve_ms=timed(full.solve,b)
        t=perf_counter_ns()
        for i,h in edges:
            if (i,h) not in zs:
                rhs=np.zeros(n);rhs[i]=1;rhs[h]=-1
                zs[i,h]=lu.solve(rhs)
        resp_ms=(perf_counter_ns()-t)/1e6
        t=perf_counter_ns()
        wood=x0.copy()
        if edges:
            z=np.column_stack([zs[e] for e in edges])
            idx,hidx=map(list,zip(*edges))
            coeff=np.linalg.solve(np.diag([1/active[e] for e in edges])+z[idx,:]-z[hidx,:],x0[hidx]-x0[idx])
            wood+=z@coeff
        wood_ms=(perf_counter_ns()-t)/1e6
        t=perf_counter_ns()
        seq=x0.copy();ports=[]
        for e in edges:
            i,h=e
            response=zs[e].copy()
            for i0,j0,z0,r0 in ports:response-=z0*(r0*(response[i0]-response[j0]))
            rate=active[e]/(1+active[e]*(response[i]-response[h]))
            seq-=response*(rate*(seq[i]-seq[h]))
            ports.append((i,h,response,rate))
        seq_ms=(perf_counter_ns()-t)/1e6
        steps=[]
        t=perf_counter_ns()
        pc,info=cg(a,b,x0=old,M=LinearOperator(a.shape,matvec=lu.solve),rtol=1e-10,atol=1e-14,
                   callback=lambda _:steps.append(1),maxiter=100)
        pc_ms=(perf_counter_ns()-t)/1e6
        old=pc;prior=active.copy()
        _,_,_,fresh=read_grid(wd/f'oracle-{design}/{gen}.npz')
        err=max(maxabs(y+v0-fresh[keep]) for y in (wood,seq,x,pc,reuse,independent))
        yield dict(design=design,gen=gen,rank=len(edges),update_columns=len(u),ord_ms=order_ms,initial_numeric_ms=initial_ms,
                   cholupdate_ms=up,tri_ms=tri,reused_numeric_ms=symbolic,reused_solve_ms=reuse_s,
                   refactor_ms=full_ms,solve_ms=solve_ms,response_ms=resp_ms,woodbury_ms=wood_ms,sequential_ms=seq_ms,
                   warm_pcg_ms=pc_ms,iterations=len(steps),info=info,max_native_V=err,
                   residual_A=maxabs(a@wood-b))
        assert err<1e-7 and not info
    lib.release(reusable);lib.release(chol)

if __name__=='__main__':
    rows=[r for d in ['gcd','aes'] for r in trial(d)]
    with (Path(__file__).resolve().parents[1]/'results/numeric.csv').open('w') as f:
        w=csv.DictWriter(f,rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
