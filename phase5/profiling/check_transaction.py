import csv
import sys
import time
from pathlib import Path
import numpy as np
from scipy.sparse.linalg import splu
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'prototypes'))
from rail import load_grid
root=Path(__file__).resolve().parents[1]
with (root/'results/edit_transaction.csv').open('w') as out:
    w=csv.writer(out)
    w.writerow('design rep native_us dump native_stage_us verify_and_apply_us total_us worst_error_V changed_flags scope'.split())
    for design in ('gcd','aes'):
        before=root/'profiling/override'/design/'before'
        a,b,_,_=load_grid(before)
        lu=splu(a);v=lu.solve(b);ids=(before/'psm_nodes.txt').read_bytes()
        clean=root/'profiling/via'/design
        reference=load_grid(clean)[2]
        for rep in range(1,4):
            def directory(mode):return root/'profiling/transactions'/f'{design}-{mode}-{rep}'
            def edit_us(p):return int(next(l.split()[1] for l in (p/'stdout').read_text().splitlines() if l.startswith('EDIT_US')))
            native=edit_us(directory(0))
            folder=directory(1)
            t=time.perf_counter_ns()
            new,j,_,_=load_grid(folder)
            assert ids==(folder/'psm_nodes.txt').read_bytes() and np.array_equal(b,j)
            diff=(new-a).tocoo();idx=np.flatnonzero(diff.row<diff.col)
            if not len(idx):
                predicted=v;scope='unchanged native matrix'
            else:
                assert len(idx)==1
                k=idx[0];i,j=diff.row[k],diff.col[k];dg=-diff.data[k]
                d=np.zeros(len(v));d[i]=1;d[j]=-1
                z=lu.solve(d);predicted=v-z*(dg*(v[i]-v[j])/(1+dg*(z[i]-z[j])))
                scope='rank-one'
            changes=np.count_nonzero((predicted>=.02)!=(v>=.02))
            stop=(time.perf_counter_ns()-t)/1000
            error=max(abs(predicted-reference))
            if error>=2e-8 or scope!="rank-one":raise ValueError((design,rep,error,scope))
            w.writerow([design,rep,native,1,edit_us(folder),round(stop,2),round(edit_us(folder)+stop,2),error,changes,scope])
