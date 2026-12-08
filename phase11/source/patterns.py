"""Count named remote-demand patterns on saturated, mutually pairable K6 clusters."""
import csv
from collections import Counter, defaultdict
from itertools import combinations
import json
from math import comb, factorial, prod
import sys
from native import P
sys.path.insert(0,str(P/'oracle'))
from domain import Fabric

def support(sites,wide_count):
    # Assign the wide atoms first. Remaining sites each contain two narrow atoms.
    # Every site is filled and no relay is available.
    limits=set()
    for wide in combinations(range(len(sites)),wide_count):
        wide=set(wide)
        limits.add((sum(sites[j][0] for j in wide),
                    sum(sum(pins) for j,pins in enumerate(sites) if j not in wide)))
    narrow_count=2*(len(sites)-wide_count)
    return sum(comb(wide_count,w)*comb(narrow_count,n)
               for w in range(wide_count+1) for n in range(narrow_count+1)
               if any(w<=a and n<=b for a,b in limits))

def main():
    f=Fabric('frac');ports=[]
    for site in f.slots:
        cells=[v for v in f.templates.values() if v['slot']==site]
        wide=max(cells,key=lambda v:v['k']);other={v['q'] for v in cells}-{wide['q']}
        assert len(other)==1 and len(cells)==3
        ports.append((wide['q'],other.pop()))
    m=len(ports);budget=len(f.mask['sparse'])
    configurations={}
    for both in range(m+1):
        for first in range(m+1-both):
            second=budget-2*both-first
            empty=m-both-first-second
            if second<0 or empty<0:continue
            types=(empty,first,second,both)
            layout=[v for v,n in zip(((0,0),(1,0),(0,1),(1,1)),types) for _ in range(n)]
            configurations[types]=dict(count=factorial(m)//prod(factorial(j) for j in types),
                                       patterns=[support(layout,w) for w in range(m+1)])
    assert sum(c['count'] for c in configurations.values())==comb(2*m,budget)
    measured={}
    for arm in ('sparse','profile','spread'):
        mask=f.mask[arm]
        layout=[(a in mask,b in mask) for a,b in ports]
        types=tuple(layout.count(v) for v in ((0,0),(1,0),(0,1),(1,1)))
        measured[arm]=configurations[types]['patterns']
    adaptable=defaultdict(Counter)
    with (P/'results/flows.csv').open() as fp:
        for r in csv.DictReader(fp):
            if r['method']=='exact' and r['decision']=='routed':
                adaptable[r['circuit']][r['arm']]+=1
    result=dict(budget=budget,slots=m,wide_counts=list(range(m+1)),measured=measured,
                classes=[dict(empty=t[0],first_only=t[1],second_only=t[2],both=t[3],**c)
                         for t,c in configurations.items()],
                best_static_per_circuit={name:max(r.values()) for name,r in adaptable.items()},
                best_static_total=sum(max(r.values()) for r in adaptable.values()))
    (P/'results/ownership-patterns.json').write_text(json.dumps(result,indent=2)+'\n')
    print(len(configurations),'owner classes,',comb(2*m,budget),'pin subsets,',measured,result['best_static_total'])
if __name__=='__main__':main()
