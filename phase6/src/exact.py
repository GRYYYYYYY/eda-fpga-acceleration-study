"""A posteriori certification for a freshly reconstructed passive network.

All residual products and comparisons use Python integers. FP64 supplies trial vectors.
"""
from fractions import Fraction
import numpy as np

def dyadic(x):
    a,b=float(x).as_integer_ratio()
    return a,b.bit_length()-1

def scale(seq,bits):
    def integer(x):
        n,k=dyadic(x)
        # Rounding a trial correction only changes the trial vector.
        return n<<(bits-k) if bits>=k else n>>(k-bits)
    return [integer(x) for x in seq]

class Exact:
    def __init__(self,rail):
        self.rail=rail
        values=np.unique(rail.gg.astype(float))
        self.eg=max(dyadic(g)[1] for g in values)
        self.q=max(160,max(dyadic(v)[1] for v in rail.b)-self.eg,
                   max(dyadic(v)[1] for v in rail.w),dyadic(rail.supply)[1])
        gain=dict(zip(values,scale(values,self.eg)))
        loc=rail.index[rail.cc]
        self.rows=[[(int(loc[k]),gain[float(rail.gg[k])]) for k in range(start,start+degree)]
                   for start,degree in zip(rail.starts,rail.deg)]
        self.loads=scale(rail.b,self.eg+self.q)
        w=scale(rail.w,self.q)+[0]
        self.beta=min(self.product(w))
        if self.beta<=0:raise ValueError('exact positive barrier unavailable')
        self.wmax=max(w)
        self.x=scale(rail.base,self.q)+[0]
        self.supply=scale([rail.supply],self.q)[0]

    def product(self,val):
        # The sentinel at index -1 is the fixed zero voltage deviation.
        return [sum(g*(val[i]-val[j]) for j,g in row) for i,row in enumerate(self.rows)]

    def classify(self,threshold):
        limit=Fraction.from_float(threshold)*(1<<self.q)
        for step in range(7):
            res=[b-r for b,r in zip(self.loads,self.product(self.x))]
            err=Fraction(max(map(abs,res))*self.wmax,self.beta)  # voltage units 2^-q
            # Strict threshold comparison using integer cutoffs.
            high=limit+err-self.supply
            low=limit-err-self.supply
            cut_low,cut_high=low.__ceil__(),high.__ceil__()
            alarm=np.fromiter((x<cut_low for x in self.x[:-1]),bool,len(res))
            safe=np.fromiter((x>=cut_high for x in self.x[:-1]),bool,len(res))
            uncertain=np.flatnonzero(~(alarm|safe))
            fixed=self.rail.clamps if self.rail.supply<threshold else []
            if not len(uncertain) or step==6:
                ids=np.sort(np.r_[self.rail.free[alarm],np.asarray(fixed,dtype=int)])
                return ids,self.rail.free[uncertain],step,float(err/(1<<self.q))
            small=np.fromiter((r/(1<<(self.eg+self.q)) for r in res),float,len(res))
            corr=scale(self.rail.lu.solve(small),self.q)
            self.x=[x+y for x,y in zip(self.x,corr)]+[0]
