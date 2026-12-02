"""Enclose baseline errors for the passive model defined by the exported branch weights.
Require normal finite FP64 inputs, extended precision, and a fixed equal-voltage rail.
"""
import math
from pathlib import Path
import re
import numpy as np
from scipy import sparse

def baseline_error(path,voltage,rhs,lu):
    # Decode physical rows again so conductances to clamped nodes enter each row sum.
    j=np.loadtxt(path/'psm_J.txt',usecols=2)
    vals=np.fromstring(re.sub(r'G\[|,|\] =',' ',(path/'psm_G.txt').read_text()),sep=' ').reshape(-1,3)
    col,row,weight=vals.T
    src_pairs=(col!=row)&(weight>0)
    sources=np.setdiff1d(np.arange(len(j)),row[row==col].astype(int))
    clamps=row[np.isin(col,sources)&src_pairs].astype(int)
    keep=np.setdiff1d(np.arange(len(j)),np.r_[clamps,sources])
    assert len(keep)==len(voltage)
    branches=weight<0
    network=sparse.csr_matrix((-weight[branches],(row[branches],col[branches])),shape=(len(j),len(j)))[keep,:].tocoo()
    order=np.argsort(network.row,kind='stable')
    i=network.row[order]; k=network.col[order]; g=network.data[order].astype(np.longdouble)
    begins=np.r_[0,np.flatnonzero(np.diff(i))+1]
    deg=np.diff(np.r_[begins,len(i)])
    assert np.array_equal(i[begins],np.arange(len(keep)))
    eps=np.finfo(np.longdouble).eps
    assert eps<np.finfo(float).eps and np.all(np.isfinite(g)) and np.min(g)>0
    def residual(value,b):
        full=np.zeros(len(j),dtype=np.longdouble)
        full[keep]=value
        terms=g*(full[keep[i]]-full[k])
        rows=np.add.reduceat(terms,begins)
        mag=np.add.reduceat(abs(terms),begins)+abs(b)
        # gamma bound for subtraction, product, sum and final subtraction, enlarged
        # to cover calculation of the magnitude bound itself. No overflow/subnormal terms.
        allowance=(deg+6)*(8*eps)*mag
        return rows-b,allowance
    w=lu.solve(np.ones(len(keep)))
    assert np.all(w>0) and max(w)<1e100
    aw,err=residual(w,0.)
    beta=np.nextafter(np.min(aw-err),-np.longdouble(np.inf))
    if beta<=0:raise ValueError('positive barrier not established')
    r,err=residual(voltage,rhs)
    numerator=np.nextafter(max(abs(r)+err),np.longdouble(np.inf))
    return math.nextafter(float(max(w)*numerator/beta*(1+16*eps)),math.inf)

def operands(dv,alpha,gap,eta):
    up=lambda x:math.nextafter(float(x),math.inf)
    down=lambda x:math.nextafter(float(x),-math.inf)
    # Enclose the old endpoint difference, new conductance ratio and old minimum slack.
    return up(up(abs(dv))+up(2*eta)),abs(alpha),down(1+alpha),max(0.,down(down(gap)-eta))
