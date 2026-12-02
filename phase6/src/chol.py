"""CHOLMOD factor owned by one live, explicitly grounded grid."""
import ctypes as ct
import os
import numpy as np
class Cholesky:
    def __init__(self,rail):
        self.lib=ct.CDLL(os.environ.get('P6_CHOL','/tmp/p6-chol.so'))
        lib=self.lib;P=ct.c_void_p;I=ct.c_int
        lib.factor_new.argtypes=[I,P,P,P];lib.factor_new.restype=P
        lib.numeric.argtypes=[P,I,P,P,P];lib.modify.argtypes=[P,I,I,P,P,P]
        lib.solve.argtypes=[P,I,P,P];lib.release.argtypes=[P]
        a=rail.a;a.sort_indices()
        self.args=(a.shape[0],a.indptr.ctypes.data,a.indices.ctypes.data,a.data.ctypes.data)
        self.ptr=lib.factor_new(*self.args)
        if not self.ptr or not lib.numeric(self.ptr,*self.args):raise ValueError('CHOLMOD baseline failed')
        self.rail=rail
        self.w=np.empty(len(rail.free));self.ones=np.ones_like(self.w)
        self.positions={}
        weights=-rail.off[rail.free].tocsr()
        self.g=weights.data.copy()
        self.uncertainty=np.zeros_like(self.g)
        self.starts=weights.indptr
        self.cols=rail.index[weights.indices].astype('i4')
        self.physcols=weights.indices
    def step(self,changes):
        r=self.rail
        i=np.array([r.index[e[0]] for e,d in changes],dtype='i4')
        j=np.array([r.index[e[1]] for e,d in changes],dtype='i4')
        gain=np.array([d for e,d in changes],dtype='f8')
        n=len(r.free)
        if not self.lib.modify(self.ptr,n,len(i),i.ctypes.data,j.ctypes.data,gain.ctypes.data):
            raise ValueError('CHOLMOD update failed')
        x=np.empty(n)
        if not self.lib.solve(self.ptr,n,r.b.ctypes.data,x.ctypes.data):raise ValueError('CHOLMOD solve failed')
        self.x=x
        v=np.full(r.n,r.supply)
        v[r.free]+=x
        return v
    def bound(self,changes,bridge,threads):
        r=self.rail
        n=len(r.free)
        for (i,j),d in changes:
            for a,b in [(i,j),(j,i)]:
                ia=r.index[a]
                if ia<0:continue
                if (a,b) not in self.positions:
                    lo,hi=self.starts[ia:ia+2]
                    hits=np.flatnonzero(self.physcols[lo:hi]==b)
                    if len(hits)!=1:raise ValueError('missing branch')
                    self.positions[a,b]=lo+hits[0]
                k=self.positions[a,b];self.g[k]+=d
                self.uncertainty[k]+=64*np.finfo(float).eps*(abs(d)+self.g[k])
        if not self.lib.solve(self.ptr,n,self.ones.ctypes.data,self.w.ctypes.data):
            raise ValueError('CHOLMOD barrier failed')
        fn=bridge.p6_check
        fn.argtypes=[ct.c_int]+[ct.c_void_p]*7+[ct.c_int];fn.restype=ct.c_double
        args=[self.starts,self.cols,self.g,self.uncertainty,self.x,self.w,r.b]
        result=fn(n,*[a.ctypes.data for a in args],threads)
        if not np.isfinite(result):raise ValueError('positive residual barrier failed')
        return np.nextafter(result+8*np.finfo(float).eps*(abs(r.supply)+np.max(np.abs(self.x))),np.inf)
    def close(self):
        if self.ptr:self.lib.release(self.ptr);self.ptr=None
