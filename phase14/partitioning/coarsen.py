"""Timing-driven heavy-edge grouping and exact balanced four-chunk bisection."""
from itertools import combinations,product
from collections import defaultdict
def initialize(classes,edges,timing,z,evaluate):
    affinity=defaultdict(float)
    for src,vs in edges:
        for v in vs:
            if v!=src:affinity[tuple(sorted((src,v)))]+=1/(len(vs)-1)
    # Use path incidence as the primary clustering affinity, with fanout-normalized net ties.
    levels=[];parts=[]
    for cls in classes:
        groups=[(v,) for v in cls]
        while len(groups)>4:
            labels={v:i for i,gg in enumerate(groups) for v in gg};score=defaultdict(lambda:[0,0.0])
            for e,w in affinity.items():
                u,v=e
                if u in labels and v in labels and labels[u]!=labels[v]:
                    k=tuple(sorted((labels[u],labels[v])));score[k][1]+=w
            for (u,v),w in timing.items():
                if u in labels and v in labels and labels[u]!=labels[v]:
                    k=tuple(sorted((labels[u],labels[v])));score[k][0]+=w
            free=set(range(len(groups)));new=[]
            for i,j in sorted(score,key=lambda k:(-score[k][0],-score[k][1],k)):
                if i in free and j in free:free.remove(i);free.remove(j);new.append(groups[i]+groups[j])
            rest=sorted(free)
            new.extend(tuple(v for i in rest[k:k+2] for v in groups[i]) for k in range(0,len(rest),2))
            levels.append([len(groups),len(new)]);groups=new
        order=[v for gg in groups for v in gg];q=len(order)//4
        chunks=[order[j*q:(j+1)*q] for j in range(4)];rem=order[4*q:]
        for j,v in enumerate(rem):z[v]=j%2
        parts.append(chunks)
    best=None;winner=z[:];nodes=0
    for splits in product(combinations(range(4),2),repeat=len(parts)):
        for chunks,ones in zip(parts,splits):
            for j,chunk in enumerate(chunks):
                for v in chunk:z[v]=int(j in ones)
        val=evaluate();nodes+=1
        if best is None or val<best:best=val;winner=z[:]
    z[:]=winner
    return dict(levels=levels,coarse_nodes=nodes)
