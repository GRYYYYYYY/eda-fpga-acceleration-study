"""Exact counts for slot permutations that retain every chosen local mux."""
from functools import lru_cache
import re
from inputs import remote,STOCK
from search import LOCAL


def permute(w,inst):
    far=remote(inst)
    mask=set(STOCK)
    occupied=[i for i in range(10) if '/fle['+str(i)+']' in w['modes']]
    permitted={}
    exposed=set()
    for i in occupied:
        letters={ord(dst.split(':in_')[1][0])-65 for dst,(src,sw) in w['arcs'].items() if sw in ('lutA','lutB','lutC','lutD','lutE','lutF') and src.startswith(f'/fle[{i}]:out_local')}
        pins=[(int(p[3:-1])%2,n) for p,n in w['opins'].items() if int(p[3:-1])//2==i]
        if pins:
            exposed.add(i)
        permitted[i]=[j for j in range(10) if all(j in LOCAL[l] for l in letters) and
                      all(n not in far or 2*j+k in mask for k,n in pins)]
    order=sorted(occupied,key=lambda i:(i not in exposed,len(permitted[i])))
    @lru_cache(None)
    def count(k,used):
        if k==len(order):
            return 1,1
        maps=pins=0
        i=order[k]
        for j in permitted[i]:
            if not (used>>j)&1:
                a,b=count(k+1,used|(1<<j))
                maps+=a
                pins+=b
        return maps,pins if i in exposed else int(bool(maps))
    mappings,assignments=count(0,0)
    atomslots={int(p.split('[')[1].split(']')[0]) for p,_ in w['atoms'].values()}
    if atomslots!=set(occupied):
        order.sort(key=lambda i:i not in atomslots)
        count.cache_clear()
        @lru_cache(None)
        def project(k,used):
            if k==len(atomslots):
                return int(count(k,used)[0]>0)
            return sum(project(k+1,used|(1<<j)) for j in permitted[order[k]] if not used&(1<<j))
        mappings=project(0,0)
    stats=dict(slot_maps=mappings,opin_assignments=assignments,states=count.cache_info().currsize)
    if not mappings:
        return None,stats
    assignment={}
    used=0
    for k,i in enumerate(order):
        j=next(j for j in permitted[i] if not used&(1<<j) and count(k+1,used|(1<<j))[0])
        assignment[i]=j
        used|=1<<j
    def ren(s):
        if s.startswith(':O['):
            p=int(s[3:-1])
            return f':O[{2*assignment[p//2]+p%2}]'
        return re.sub(r'^/fle\[(\d+)\]',lambda m:f'/fle[{assignment[int(m[1])]}]',s)
    return dict(modes={ren(k):v for k,v in w['modes'].items()},
                atoms={n:[ren(p),rot] for n,(p,rot) in w['atoms'].items()},banks=w['banks'],init=w['init'],
                arcs={ren(p):[ren(src),'clbouts'+str(1+assignment[int(sw[7:])-1]) if sw.startswith('clbouts') else sw]
                      for p,(src,sw) in w['arcs'].items()},opins={ren(p):n for p,n in w['opins'].items()}),stats
