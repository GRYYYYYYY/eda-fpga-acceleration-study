"""Read only the stock executable's diagnostics, in an isolated reference run."""
import re
from pathlib import Path
import numpy as np
from scipy import sparse

def export(path):
    wd=Path.cwd()
    nodes=[s.split(': ',1)[1] for s in (wd/'psm_nodes.txt').read_text().splitlines()]
    trip=np.fromstring(re.sub(r'G\[|,|\] =',' ',(wd/'psm_G.txt').read_text()),sep=' ').reshape(-1,3)
    col,row,g=trip.T
    j=np.loadtxt(wd/'psm_J.txt',usecols=2)
    v=np.loadtxt(wd/'psm_V.txt',usecols=2)
    a=sparse.csc_matrix((g,(row,col)),shape=(len(j),len(j)))
    np.savez_compressed(path,names=nodes,ptr=a.indptr,idx=a.indices,data=a.data,j=j,v=v)
