"""Exact combinational construction for uniform fully accessible/inaccessible *sites*."""
from functools import lru_cache
from itertools import combinations
from solver import Cover
def site_classes(f,mask):
    on=[];off=[]
    for s in f.slots:
        exits={t['q'] for t in f.templates.values() if t['slot']==s}
        if exits<=mask:on.append(s)
        elif exits.isdisjoint(mask):off.append(s)
        else:return None
    signature=lambda s:sorted(sorted(t['k'] for t in f.templates.values() if t['slot']==s and t['mode']==m) for m in f.g['modes'][s])
    if any(signature(s)!=signature(f.slots[0]) for s in f.slots):return None
    modes=signature(f.slots[0])
    if max(map(len,modes))>2:return None
    width=max(max(v) for v in modes)
    pair=max((min(v) for v in modes if len(v)==2),default=-1)
    return on,off,width,pair
def decide(f,i,mask):
    classes=site_classes(f,mask)
    if classes is None:return None,None,{}
    on,off,k,kpair=classes
    atoms=sorted(i['atoms']);N=len(atoms);allbits=(1<<N)-1
    inputs=[set(i['atoms'][n]['inputs']) for n in atoms]+[{n} for n in atoms]
    demand=sum(1<<j for j,n in enumerate(atoms) if n in i['far'])
    pairs=[sum(1<<j for j,v in enumerate(inputs) if j!=h and len(u|v)<=kpair) for h,u in enumerate(inputs)]
    @lru_cache(None)
    def cover(bits):
        if bits==0:return 0,()
        first=bits&-bits;h=first.bit_length()-1;rest=bits^first
        n,_=cover(rest);best=(1+n,(h,))
        options=rest&pairs[h]
        while options and best[0]>(bits.bit_count()+1)//2:
            mate=options&-options;options^=mate
            n,_=cover(rest^mate)
            if n+1<best[0]:best=(n+1,(h,mate.bit_length()-1))
        return best
    candidates=0
    for hidden in range(1<<N):
        if hidden.bit_count()>len(off)*2 or cover(hidden)[0]>len(off):continue
        exposed=(allbits^hidden)|((hidden&demand)<<N)
        candidates+=1
        if exposed.bit_count()>len(on)*2 or cover(exposed)[0]>len(on):continue
        jobs=[]
        for sites,bits in [(off,hidden),(on,exposed)]:
            for s in sites:
                if not bits:break
                _,pair=cover(bits)
                opts=next(paths for m in f.g['modes'][s] if len(paths:=[p for p,v in f.templates.items() if v['slot']==s and v['mode']==m])>=len(pair) and all(len(inputs[h])<=f.templates[p]['k'] for h,p in zip(pair,paths)))
                for idx,p in zip(pair,opts):
                    jobs.append(('wire' if idx>=N else 'compute',atoms[idx%N],p));bits^=1<<idx
        model=object.__new__(Cover);model.f=f;model.i=i;model.mask=mask
        return model.witness(jobs),None,dict(nodes=cover.cache_info().currsize,partitions=candidates)
    return None,dict(kind='uniform-site-partition',atoms=atoms,far=sorted(i['far']),mask=sorted(mask)),dict(nodes=cover.cache_info().currsize,partitions=candidates)
def audit(f,i,mask,cert):
    """Enumerate packable hidden sets by building sites in the opposite direction."""
    on,off,k,kpair=site_classes(f,mask)
    atoms=tuple(sorted(i['atoms']));assert cert==dict(kind='uniform-site-partition',atoms=list(atoms),far=sorted(i['far']),mask=sorted(mask))
    inputs={n:frozenset(i['atoms'][n]['inputs']) for n in atoms}
    sets=[frozenset((n,)) for n in atoms]+[frozenset((a,b)) for a,b in combinations(atoms,2) if len(inputs[a]|inputs[b])<=kpair]
    possible={frozenset()}
    for _ in off:possible|={s|t for s in possible for t in sets if s.isdisjoint(t)}
    @lru_cache(None)
    def assign(items,slots):
        if len(items)<=slots:return True
        if len(items)>2*slots:return False
        a,*rest=items
        return assign(tuple(rest),slots-1) or any(len(a|b)<=kpair and assign(tuple(rest[:j]+rest[j+1:]),slots-1) for j,b in enumerate(rest))
    for h in possible:
        jobs=[inputs[n] for n in atoms if n not in h]+[frozenset((n,)) for n in sorted(h.intersection(i['far']))]
        assert not assign(tuple(sorted(jobs,key=lambda v:(-len(v),sorted(v)))),len(on))
