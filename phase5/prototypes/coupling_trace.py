"""Temporal coincidence on physically coupled, directly observable scalar pins."""
import bisect
import gzip
import json
import multiprocessing as mp
import os
from collections import defaultdict
from pathlib import Path
import time

def pins_and_changes(path):
    scope=[];pins={};times=defaultdict(list);prev={};timestamp=0
    with gzip.open(path,'rt') as f:
        for line in f:
            a=line.split()
            if not a:continue
            if a[0]=='$scope':scope.append(a[2])
            elif a[0]=='$upscope':scope.pop()
            elif a[0]=='$var' and a[2]=='1' and scope[:2]==['gcd_tb','gcd1']:
                pins['/'.join(scope[2:]+[a[4]])]=a[3]
            elif a[0][0]=='#':timestamp=int(a[0][1:])
            elif a[0][0] in '01xXzZ' and len(a)==1:
                value=a[0][0].upper();code=a[0][1:]
                if code in prev and prev[code]!=value:times[code].append(timestamp)
                prev[code]=value
    return pins,times

def capacitances(path):
    names={}; pairs=set();section=''
    def expand(pin):
        left,_,right=pin.partition(':')
        return names.get(left,left)+('/'+right if right else '')
    for line in path.read_text().splitlines():
        a=line.split()
        if not a:continue
        if a[0].startswith('*') and a[0][1:].isdigit():
            names[a[0]]=a[1]
        elif a[0] in ['*CAP','*RES','*END']:section=a[0]
        elif section=='*CAP' and len(a)==4 and float(a[3])>0:
            pairs.add(tuple(sorted(map(expand,a[1:3]))))
    return sorted(pairs)

def evaluate(job):
    a,b,radius=job
    # Count all event pairs in a closed interval, including events sharing a timestamp.
    return sum(bisect.bisect_right(b,t+radius)-bisect.bisect_left(b,t-radius) for t in a)

def main():
    d=Path(os.environ['OR_SRC'])/'src/sta/examples'
    start=time.perf_counter()
    pins,changes=pins_and_changes(d/'gcd_sky130hd.vcd.gz')
    pairs=capacitances(d/'gcd_sky130hd.spef')
    observed=[(changes[pins[i]],changes[pins[j]]) for i,j in pairs if i in pins and j in pins]
    result=dict(positive_unique_endpoint_pairs=len(pairs),mapped_pairs=len(observed),setup_ms=(time.perf_counter()-start)*1000,tests=[])
    for window in [0,100,500]:
        for fraction in [1,4]:
            jobs=[(a,b,window) for a,b in observed[::fraction]]
            oracle=[sum(abs(x-y)<=window for x in a for y in b) for a,b,_ in jobs]
            for workers in [1,4]:
                start=time.perf_counter()
                if workers==1:counts=list(map(evaluate,jobs))
                else:
                    with mp.Pool(workers) as pool:counts=pool.map(evaluate,jobs)
                elapsed=(time.perf_counter()-start)*1000
                assert counts==oracle
                result['tests'].append(dict(ps=window,workers=workers,pairs=len(jobs),active_pairs=sum(bool(x) for x in counts),event_pairs=sum(counts),ms=elapsed))
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
