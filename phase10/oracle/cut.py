"""Checkable optimistic cut. Enumerate the set of atoms behind inaccessible OPIN pairs."""
from functools import lru_cache
from collections import Counter
from inputs import remote


def evaluate(inst,mask):
    # One tile-level equivalence class does not add any pb_graph edges.
    assert all((p in mask)==((p^1) in mask) for p in range(20))
    good=len(mask)//2
    bad=10-good
    atoms=sorted(inst['atoms'])
    far=remote(inst)
    if len(far)>2*good:
        return dict(kind='physical-pin-capacity',required=len(far),available=2*good)
    if len(far)<=good:
        return None
    # Ids [0,n) are LUTs, [n,2n) their optimistic single-input relay copies.
    n=len(atoms)
    req=[set(inst['atoms'][a]['inputs']) for a in atoms]+[{a} for a in atoms]
    compat=[sum(1<<j for j,other in enumerate(req) if j!=i and len(s|other)<=5) for i,s in enumerate(req)]
    @lru_cache(None)
    def slots(bits):
        if not bits:
            return 0
        i=(bits & -bits).bit_length()-1
        rest=bits^(1<<i)
        best=1+slots(rest)
        pairs=rest&compat[i]
        while pairs and best>(bits.bit_count()+1)//2:
            bit=pairs&-pairs
            best=min(best,1+slots(rest^bit))
            pairs-=bit
        return best
    histogram=Counter()
    all_bits=(1<<n)-1
    demand=sum(1<<i for i,a in enumerate(atoms) if a in far)
    for outside in range(1<<n):
        if outside.bit_count()>2*bad:
            histogram['inaccessible capacity']+=1
            continue
        if slots(outside)>bad:
            histogram['inaccessible modes']+=1
            continue
        inside=(all_bits^outside)|((outside&demand)<<n)
        if inside.bit_count()>2*good or slots(inside)>good:
            histogram['accessible modes including relays']+=1
            continue
        return None
    return dict(kind='fracture-and-relay-cut',atoms=atoms,remote=sorted(far),mask=list(mask),
                subsets=1<<n,rejections=dict(histogram))
