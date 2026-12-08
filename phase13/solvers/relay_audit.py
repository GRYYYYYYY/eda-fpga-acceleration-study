"""Count all no-relay site partitions in the qualified homogeneous N10 domain."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from driver import *
from functools import lru_cache
from partition import site_classes
from domain import Fabric
def audit(i,f):
    on,off,wide,pair=site_classes(f,f.mask['sparse'])
    names=sorted(i['atoms']);inputs=[set(i['atoms'][n]['inputs']) for n in names]
    assert all(len(v)<=wide for v in inputs)
    far=sum(1<<j for j,n in enumerate(names) if n in i['far'])
    @lru_cache(None)
    def sites(bits):
        if not bits:return 0
        bit=bits&-bits;k=bit.bit_length()-1;rest=bits^bit
        best=1+sites(rest);others=rest
        while others:
            mate=others&-others;others-=mate
            if len(inputs[k]|inputs[mate.bit_length()-1])<=pair:best=min(best,1+sites(rest^mate))
        return best
    allbits=(1<<len(names))-1
    return sum(1 for hidden in range(allbits+1) if not hidden&far and sites(hidden)<=len(off) and sites(allbits^hidden)<=len(on))
def main():
    f=Fabric('frac');out={}
    for src in sorted((OUT/'certificates').glob('diag-hybrid-*.json.gz')):
        out[src.stem]={r['cluster']:audit(r['instance'],f) for r in json.loads(read(src)) if r['blocked']}
    dump(OUT/'results/no-relay.json',out)
    print([(n,len(v),sum(k==0 for k in v.values())) for n,v in out.items()])
if __name__=='__main__':main()
