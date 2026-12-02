"""Repeated strengths at one physical branch; exact crossing-set oracle in FP64 tests."""
import csv
from pathlib import Path
import sys
from time import perf_counter_ns
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import splu
from rail import load_grid

def run(a,b,v,limit,out):
    lu=splu(a)
    e=sparse.triu(a,k=1).tocoo()
    candidates=np.linspace(0,len(e.data)-1,12,dtype=int)
    with out.open('w') as f:
        writer=csv.writer(f)
        writer.writerow('edge alpha init_ms response_setup_ms lookup_us cached_scan_us direct_ms ids cache_bytes'.split())
        for k in candidates:
            i,j=e.row[k],e.col[k];g=-e.data[k]
            start=perf_counter_ns()
            d=np.zeros(len(v));d[i]=1;d[j]=-1
            z=lu.solve(d); resistance=z[i]-z[j]
            slope=-z*(v[i]-v[j])
            response_setup=(perf_counter_ns()-start)/1e6
            live=np.flatnonzero(slope!=0)
            with np.errstate(over='ignore'):
                roots=(limit-v[live])/slope[live]
            order=np.argsort(roots)
            cuts=roots[order]; ids=live[order]
            size=cuts.nbytes+ids.nbytes
            init=(perf_counter_ns()-start)/1e6
            for alpha in [-.99,-.75,-.5,-.1,.1,.5,1.,4.]:
                dg=alpha*g
                start=perf_counter_ns()
                t=dg/(1+dg*resistance)
                lo=cuts.searchsorted(min(0,t),'left')
                hi=cuts.searchsorted(max(0,t),'right')
                # Include both boundaries; resolve equality using the actual predicate.
                found=ids[lo:hi]
                active=found[((v[found]+t*slope[found])>=limit)!=(v[found]>=limit)]
                lookup=(perf_counter_ns()-start)/1e3
                start=perf_counter_ns()
                scanned=np.flatnonzero(((v+t*slope)>=limit)!=(v>=limit))
                scan=(perf_counter_ns()-start)/1e3
                start=perf_counter_ns()
                stamp=sparse.csc_matrix(([dg,-dg,-dg,dg],([i,i,j,j],[i,j,i,j])),shape=a.shape)
                new=splu(a+stamp).solve(b)
                expected=np.flatnonzero((new>=limit)!=(v>=limit))
                direct=(perf_counter_ns()-start)/1e6
                if not np.array_equal(scanned,expected) or not np.array_equal(np.sort(active),expected):raise ValueError((i,j,alpha))
                writer.writerow([int(k),alpha,init,response_setup,lookup,scan,direct,len(active),size])

if __name__=='__main__':
    source=Path(sys.argv[1])
    if source.is_dir():
        a,b,_,_=load_grid(source)
    else:
        a=sparse.load_npz(source)
        b=np.load(source.with_suffix('.npy'))
    v=splu(a).solve(b)
    run(a,b,v,float(sys.argv[2]),Path(sys.argv[3]))
