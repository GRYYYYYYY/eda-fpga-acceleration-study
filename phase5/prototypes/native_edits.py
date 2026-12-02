"""Verify actual OpenDB via removals and instance-current edits, including scope checks."""
import csv
import sys
from pathlib import Path
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import splu
from rail import load_grid, timed

root=Path(__file__).resolve().parents[1]
def same_nodes(x,y):
    return (x/'psm_nodes.txt').read_bytes()==(y/'psm_nodes.txt').read_bytes()

def test():
    results=[]
    for design in ('gcd','aes'):
        before=root/'profiling/override'/design/'before'
        (a,b,native,_),read_ms=timed(load_grid,before)
        lu,factor_ms=timed(splu,a)
        v=lu.solve(b)
        # Validate a positive barrier for the printed matrix (a symmetric Z-matrix).
        # Use wider arithmetic to enclose each sparse dot product and its subtraction.
        wide=a.tocsr().astype(np.longdouble)
        abs_wide=abs(wide)
        w=lu.solve(np.ones(len(v))).astype(np.longdouble)
        degree=max(np.diff(wide.indptr))
        unit=np.finfo(np.longdouble).eps
        gamma=4*(degree+2)*unit
        lower=min(wide@w-gamma*(abs_wide@abs(w)))
        upper=max(abs(b-wide@v)+gamma*(abs_wide@abs(v)+abs(b)))
        if lower<=0 or min(w)<=0:raise ValueError('M-matrix comparison failed')
        base_error=float(np.nextafter(max(w)*upper/lower,np.longdouble(np.inf)))
        for after in [before.parent/'after',root/'profiling/via'/design,*sorted((root/'profiling/via-series').glob(design+'-*'))]:
            if not (after/'psm_G.txt').exists():
                results.append([design,after.name,'native rejected or unavailable'])
                continue
            if not same_nodes(before,after):
                results.append([design,after.name,'node identity changed: rebuild'])
                continue
            (a2,b2,v2,_),_=timed(load_grid,after)
            delta=(a2-a).tocoo()
            upper_entries=delta.row<delta.col
            indices=np.flatnonzero(upper_entries)
            if len(indices)>1 or (len(indices) and np.any(b2!=b)):
                results.append([design,after.name,'multiple stamps: rebuild'])
                continue
            bound=float('nan')
            if delta.nnz==0:
                guess,ms=timed(lu.solve,b2)
                kind='RHS'
            elif len(indices)==1:
                k=indices[0]; i,j=delta.row[k],delta.col[k]
                dg=-delta.data[k]
                gnew=-a2[i,j]
                if gnew<=0:
                    results.append([design,after.name,'deleted edge: unbounded simple guard'])
                    continue
                d=np.zeros(len(v)); d[i]=1;d[j]=-1
                stamp=(delta.tocsr()-dg*( sparse.csc_matrix(d[:,None]) @ sparse.csc_matrix(d[None,:]) )).tocoo()
                # Printed diagonals round independently. Validate the rounded stamp separately.
                if stamp.nnz and max(abs(stamp.data))>1e-10:raise ValueError('stamp mismatch')
                def update():
                    z=lu.solve(d)
                    return v-z*(dg*(v[i]-v[j])/(1+dg*(z[i]-z[j])))
                guess,ms=timed(update)
                bound=abs(dg/gnew)*(abs(v[i]-v[j])+2*base_error)
                kind='rank-one'
            else:
                results.append([design,after.name,'unrecognized stamp: rebuild'])
                continue
            maximum_change=np.max(abs(v2-native))
            error=np.max(abs(guess-v2))
            if error>=2e-8:raise ValueError((after,error))
            changed_nodes=np.count_nonzero(abs(v2-native)>1e-8)
            results.append([design,after.name,kind,len(indices),np.count_nonzero(b2!=b),base_error,bound,maximum_change,changed_nodes,np.count_nonzero((v2>=.02)!=(native>=.02)),ms,error,factor_ms,read_ms])
    with (root/'results/native_edits.csv').open('w') as f:
        w=csv.writer(f)
        w.writerow('design edit action offdiag_pairs changed_rhs base_enclosure_V physical_edge_bound_V native_max_change_V nodes_over_10nV changed_20mV_flags response_ms native_max_error_V setup_factor_ms offline_parse_ms'.split())
        w.writerows(results)
if __name__=='__main__':test()
