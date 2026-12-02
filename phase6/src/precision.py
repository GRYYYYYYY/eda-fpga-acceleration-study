import csv,os
from pathlib import Path
import numpy as np
from scipy.sparse.linalg import splu
from verify import read_grid,maxabs
from workload_constants import limits
rows=[]
for design in ['gcd','aes']:
    folder=Path(os.environ.get('P6_RUN','/tmp/p6-runs'))/f'oracle-{design}'
    for gen in [0,3,7,10,28,29]:
        _,g,j,v=read_grid(folder/f'{gen}.npz')
        src=np.flatnonzero(g.diagonal()==0)
        clamps=g[src,:].tocsr().indices
        keep=np.setdiff1d(np.arange(len(j)),np.r_[src,clamps])
        a=g[keep,:][:,keep];b=j[keep]
        lu=splu(a.astype('f'));x=lu.solve(b.astype('f')).astype(float)
        for step in range(5):
            res=b-a@x
            volts=x+j[src[0]]
            fp=sum(np.count_nonzero((volts<t)&(v[keep]>=t)) for t in limits)
            fn=sum(np.count_nonzero((volts>=t)&(v[keep]<t)) for t in limits)
            rows.append(dict(design=design,gen=gen,refinements=step,max_V=maxabs(volts-v[keep]),KCL_A=maxabs(res),fp=fp,fn=fn))
            x+=lu.solve(res.astype('f')).astype(float)
with (Path(__file__).resolve().parents[1]/'results/precision.csv').open('w') as f:
    w=csv.DictWriter(f,rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
