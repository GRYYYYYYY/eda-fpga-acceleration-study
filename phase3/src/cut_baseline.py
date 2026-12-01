"""Persistent per-group marker cache versus rebuilding both local epochs."""
from pathlib import Path
import gzip,json,random,sys
from time import perf_counter_ns as clock
from engines import Grid,nearby
from coverage import MARGINS,Coverage,candidate,load_cases
from native import keyhash

class Cached:
    def __init__(self,metal,cuts):
        self.m,self.c=Grid(metal),Grid(cuts)
        self.owner={};self.groups={};self.markers={};self.serial=0
        self.keys=self.build(set(cuts))
    def evaluate(self,items):
        cuts=[self.c.data[k] for k in items];hits=set()
        for b in cuts:hits.update(self.m.query(nearby(b,max(MARGINS))))
        return candidate([self.m.data[k] for k in hits],cuts)
    def build(self,pending):
        result=set()
        while pending:
            first=pending.pop();members={first};queue=[first]
            while queue:
                key=queue.pop()
                more=self.c.query(nearby(self.c.data[key],2*max(MARGINS))) & pending
                pending.difference_update(more);queue.extend(more);members.update(more)
            self.serial+=1;g=self.serial
            self.groups[g]=members;self.markers[g]=self.evaluate(members);result.update(self.markers[g])
            for k in members:self.owner[k]=g
        return result
    def transaction(self,ops):
        affected=set();ed={'c':[],'m':[]}
        for kind,key,v in ops:
            idx=self.m if kind=='m' else self.c;ed[kind].append((key,v))
            for b in (idx.data.get(key),v):
                if b:
                    reach=max(MARGINS)*(1 if kind=='m' else 2)
                    affected.update(self.owner[k] for k in self.c.query(nearby(b,reach)))
        prev=set().union(*(self.markers[g] for g in affected))
        self.c.update(ed['c']);self.m.update(ed['m'])
        if ed['c']:
            members=set().union(*(self.groups.pop(g) for g in affected))
            for g in affected:del self.markers[g]
            for k in members:del self.owner[k]
            members.update(k for k,v in ed['c'] if v)
            now=self.build({k for k in members if k in self.c.data})
        else:
            now=set()
            for g in affected:
                self.markers[g]=self.evaluate(self.groups[g]);now.update(self.markers[g])
        b=now-prev;r=prev-now;self.keys.difference_update(r);self.keys.update(b)
        return b,r
def bench(src,truth,out):
    data,cuts,tx=load_cases(src)
    with gzip.open(truth,'rt') as f:gold=[json.loads(l) for l in f]
    with gzip.open(out,'xt') as f:
        for seed in [1,7,23,41,89]:
            order=list(range(len(tx)));random.Random(seed).shuffle(order)
            arms=[Coverage,Cached] if seed in (1,23,89) else [Cached,Coverage]
            for cls in arms:
                t=clock();e=cls(data,cuts);cold=clock()-t
                for j in order:
                    kind,ops=tx[j]
                    undo=[(l,k,(data if l=='m' else cuts).get(k)) for l,k,v in reversed(ops)]
                    for inv,edits in enumerate((ops,undo)):
                        t=clock();b,r,*_=e.transaction(edits);wall=clock()-t
                        expected=gold[2*j+inv];match=keyhash(e.keys)==expected['hash'] and len(b)==expected['created'] and len(r)==expected['retired']
                        print(json.dumps(dict(arm=cls.__name__,seed=seed,index=j,kind=kind,inverse=inv,active=bool(b or r),cold_ns=cold,wall_ns=wall,equal=match)),file=f)
                        assert match
if __name__=='__main__':bench(*map(Path,sys.argv[1:]))
