"""Passive equal-source rail with rigorous residual enclosures and small-port repair."""
from fractions import Fraction
import math
import numpy as np
from scipy import sparse
from scipy.sparse import csgraph
from scipy.sparse.linalg import splu

def up(value):return math.nextafter(float(value),math.inf)

class Rail:
    def __init__(self,g,j,n,factor=True):
        if (g-g.T).nnz or np.any(~np.isfinite(g.data)) or np.any(~np.isfinite(j)):
            raise ValueError('non-finite or asymmetric matrix')
        src=g[n:,:n].tocsr()
        if not (src.shape[0] and np.all(np.diff(src.indptr)==1) and np.all(src.data==1)
                and np.all(j[n:]==j[n]) and g[n:,n:].nnz==0):
            raise ValueError('unsupported source constraints')
        self.supply=j[n]
        self.clamps=src.indices.copy()
        self.free=np.setdiff1d(np.arange(n),self.clamps)
        self.index=np.full(n,-1,int)
        self.index[self.free]=np.arange(len(self.free))
        self.n=n
        off=g[:n,:n].tocsr()
        off.setdiag(0)
        off.eliminate_zeros()
        if not np.all(off.data<0):raise ValueError('nonpassive')
        count,labels=csgraph.connected_components(off,directed=False)
        if len(np.unique(labels[self.clamps]))!=count:raise ValueError('floating grid')
        self.off=off
        # Define diagonal by the sum of the positive physical branch conductances.
        weights=-off[self.free].tocsr()
        self.starts=weights.indptr[:-1]
        self.deg=np.diff(weights.indptr)
        self.rr=np.repeat(self.free,self.deg)
        self.cc=weights.indices
        self.gg=weights.data.astype(np.longdouble)
        self.a=g[self.free,:][:,self.free].tocsc()
        self.b=j[self.free].copy()  # signed deviation from fixed supply
        if not factor:return
        self.lu=splu(self.a)
        self.w=self.lu.solve(np.ones(len(self.free)))
        if min(self.w)<=0:raise ValueError('invalid barrier')
        aw,pad=self.action(self.w,0.)
        self.beta=np.nextafter(np.min(aw-pad),-np.longdouble(np.inf))
        if self.beta<=0:raise ValueError('uncertified barrier')
        self.base=self.lu.solve(self.b)
        self.eta=self.error(self.base,self.b)
        self.volts=np.full(n,self.supply)
        self.volts[self.free]+=self.base
        self.order=np.argsort(self.volts,kind='stable')
        self.sorted=self.volts[self.order]
        self.cache={}
        self.alarm_cache={}

    def action(self,x,b):
        # Extended precision signed edge currents with allowance for each row reduction.
        eps=np.finfo(np.longdouble).eps
        if eps>=np.finfo(float).eps:raise ValueError('extended precision required')
        full=np.zeros(self.n,dtype=np.longdouble)
        full[self.free]=x
        terms=self.gg*(full[self.rr]-full[self.cc])
        sums=np.add.reduceat(terms,self.starts)
        magnitude=np.add.reduceat(abs(terms),self.starts)+abs(b)
        return sums-b,(self.deg+8)*(16*eps)*magnitude

    def error(self,x,b):
        residual,pad=self.action(x,b)
        e=np.max(abs(residual)+pad)*max(self.w)/self.beta
        if not np.isfinite(e):raise ValueError('nonfinite enclosure')
        return up(e*(1+32*np.finfo(np.longdouble).eps))

    def port(self,i,j):
        key=(i,j)
        if key not in self.cache:
            b=np.zeros(len(self.free))
            if self.index[i]>=0:b[self.index[i]]+=1
            if self.index[j]>=0:b[self.index[j]]-=1
            z=self.lu.solve(b)
            v=np.zeros(self.n)
            v[self.free]=z
            self.cache[key]=(v,self.error(z,b),up(max(abs(v))))
        return self.cache[key]

    def state(self,delta):
        edges=list(delta)
        zs=[self.port(*edge) for edge in edges]
        coeff=np.empty(0)
        if edges:
            gain=np.array([delta[e] for e in edges])
            cross=np.array([[z[0][i]-z[0][j] for z in zs] for i,j in edges])
            rhs=np.array([self.volts[j]-self.volts[i] for i,j in edges])
            coeff=np.linalg.solve(np.diag(1/gain)+cross,rhs)
        # Trial coefficients need only be finite. Bound their residual at the actual ports.
        F=Fraction.from_float
        nominal=F(up(self.eta+4*np.finfo(float).eps*max(1,abs(self.supply))))
        extent=Fraction(0)
        for c,(_,ez,norm) in zip(coeff,zs):
            nominal+=abs(F(c))*F(ez)
            extent+=abs(F(c))*F(norm)
        extra=Fraction(0)
        for edge,c in zip(edges,coeff):
            i,j=edge
            d=F(delta[edge])
            new_g=F(float(-self.off[i,j]))+d
            # Enclose native divide/reciprocal and per-owner aggregation rounding
            # for the restricted small batches of identical retained cuts.
            dg=F(64*np.finfo(float).eps)*(F(float(-self.off[i,j]))+abs(d))
            if new_g<=dg:raise ValueError('lost retained edge')
            diff=F(self.volts[i])-F(self.volts[j])
            for k,(z,_,_) in zip(coeff,zs):
                diff+=F(k)*(F(z[i])-F(z[j]))
            extra+=(abs(F(c)+d*diff)+2*abs(d)*nominal+dg*(abs(diff)+2*nominal))/(new_g-dg)
        rounding=F(float((len(edges)+4)*8*np.finfo(float).eps))*(1+abs(F(self.supply))+extent)
        eta=up(nominal+extra+rounding)
        return zs,coeff,eta,up(extent+F(eta))

    def query(self,state,t,dense=False):
        zs,coeff,eta,bound=state
        lo=self.sorted.searchsorted(math.nextafter(t-bound,-math.inf),'left')
        hi=self.sorted.searchsorted(math.nextafter(t+bound,math.inf),'right')
        ids=np.arange(self.n) if dense else self.order[lo:hi]
        v=self.volts[ids].copy()
        for c,(z,_,_) in zip(coeff,zs):v+=c*z[ids]
        fixed=self.index[ids]<0
        ambiguous=(abs(v-t)<=up(eta+4*np.finfo(float).eps*max(1,abs(t)))) & ~fixed
        alarms=ids[v<t]
        if not dense:
            if t not in self.alarm_cache:
                self.alarm_cache[t]=np.flatnonzero(self.volts<t)
            old=self.volts[ids]<t
            flips=ids[(v<t)!=old]
            if len(flips):
                mask=self.volts<t
                mask[flips]=~mask[flips]
                alarms=np.flatnonzero(mask)
            else:alarms=self.alarm_cache[t]
        return alarms,len(ids),int(ambiguous.sum())
