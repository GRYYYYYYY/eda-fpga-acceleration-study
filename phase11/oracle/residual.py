"""Supplementary deterministic cover enumeration of the frozen TIMEOUT, preserving the primary record."""
import gzip,json
from functools import lru_cache
from itertools import combinations,product
from time import monotonic
from domain import P,Fabric,cases
from solver import Cover
from checker import verify
def assign(f,i,mask):
    atoms=sorted(i['atoms']);far=sorted(i['far']);examined=0;nodes=0
    for size in range(len(far)+1):
        for forwarded in combinations(far,size):
            examined+=1
            jobs=[('compute',n,set(i['atoms'][n]['inputs']),n in far and n not in forwarded) for n in atoms]+[('wire',n,{n},True) for n in forwarded]
            options={};back={}
            for s in f.slots:
                mode_options={}
                for m in f.g['modes'][s]:
                    paths=[p for p,v in f.templates.items() if v['slot']==s and v['mode']==m]
                    for p in paths:
                        a=f.templates[p]
                        for j,(_,n,u,r) in enumerate(jobs):
                            if len(u)>a['k'] or r and a['q'] not in mask:continue
                            mode_options[1<<j]=[(j,p)]
                            for q in paths:
                                if q==p:continue
                                for k in range(j):
                                    _,other,v,remote=jobs[k]
                                    if len(u|v)<=a['k'] and (not remote or f.templates[q]['q'] in mask):
                                        mode_options[(1<<j)|(1<<k)]=[(j,p),(k,q)]
                signature=tuple(sorted(mode_options))
                options.setdefault(signature,[]).append(s);back[s]=mode_options
            types=list(options)
            @lru_cache(None)
            def dfs(bits,counts):
                nonlocal nodes
                nodes+=1
                if not bits:return ()
                if bits.bit_count()>2*sum(counts):return None
                j=(bits&-bits).bit_length()-1
                for t,patterns in enumerate(types):
                    if not counts[t]:continue
                    cs=list(counts);cs[t]-=1
                    for b in patterns:
                        if b&(1<<j) and b&bits==b:
                            tail=dfs(bits^b,tuple(cs))
                            if tail is not None:return ((options[types[t]][cs[t]],b),)+tail
                return None
            solution=dfs((1<<len(jobs))-1,tuple(map(len,options.values())))
            if solution is not None:
                selected=[(jobs[j][0],jobs[j][1],p) for s,b in solution for j,p in back[s][b]]
                model=object.__new__(Cover);model.f=f;model.i=i;model.mask=mask
                return model.witness(selected),dict(nodes=nodes,relay_subsets=examined)
    return None,dict(nodes=nodes,relay_subsets=examined)
def refute_saturated(f,i,mask,k):
    """Separate bound. Allow unrestricted input routing and arbitrary eligible atom pairing."""
    big={n for n,a in i['atoms'].items() if len(a['inputs'])>=k}
    small_remote=set(i['far'])-big
    possible_modes=0
    for assignment in product(*(f.g['modes'][s] for s in f.slots)):
        active=[v for v in f.templates.values() if v['mode']==dict(zip(f.slots,assignment))[v['slot']]]
        wide=[v for v in active if v['k']>=k]
        if len(active)<len(i['atoms']) or len(wide)<len(big):continue
        # Every available computing cell must be occupied and every large cell
        # must be claimed by a large atom. Thus no identity relay is possible.
        if len(active)!=len(i['atoms']) or len(wide)!=len(big):return None
        if sum(v['q'] in mask for v in active if v['k']<k)>=len(small_remote):return None
        possible_modes+=1
    return dict(kind='saturated-small-exits',threshold=k,big=sorted(big),small_remote=sorted(small_remote),surviving_mode_vectors=possible_modes)
if __name__=='__main__':
    data=[]
    for file in sorted((P/'results/local').glob('frac-*-spread.json.gz')):
        tag,c,ss,arm=file.name.split('.')[0].split('-');f=Fabric(tag)
        for r in json.load(gzip.open(file)):
            if r['status']!='TIMEOUT':continue
            i=cases(tag,c,int(ss))[r['cluster']][0];t=monotonic();v,stats=assign(f,i,f.mask[arm])
            if v:verify(f.g,i,v,f.mask[arm])
            cert=None if v else refute_saturated(f,i,f.mask[arm],max(len(a['inputs']) for a in i['atoms'].values()))
            data.append(dict(certificate=cert,case=file.name,cluster=i['name'],status='SAT' if v else 'UNSAT' if cert else 'UNKNOWN',witness=v,stats=stats,seconds=monotonic()-t))
            print(data[-1]['status'],stats,flush=True)
    (P/'results/residual.json.gz').write_bytes(gzip.compress(json.dumps(data).encode(),mtime=0))
