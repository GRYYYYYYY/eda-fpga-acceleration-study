"""Single-writer synchronous transactions. Each arm maintains its own mutable state."""
from bisect import bisect_left
from collections import defaultdict
from itertools import chain
from time import perf_counter_ns as clock
from p3scan import scan

PITCH=2048
INF=1<<50
def turn(b,axis):
    x,y,u,v=b
    return (y,x,v,u) if axis else b

def cells(b):
    x,y,u,v=b
    for i in range(x//PITCH,u//PITCH+1):
        for j in range(y//PITCH,v//PITCH+1):
            yield i,j

def nearby(b,d):
    x,y,u,v=b
    return x-d,y-d,u+d,v+d

class Grid:
    def __init__(self,data):
        self.data={}
        self.bins=defaultdict(set)
        for k,b in data.items(): self.add(k,b)
    def add(self,k,b):
        self.data[k]=b
        for tile in cells(b):self.bins[tile].add(k)
    def remove(self,k):
        for tile in cells(self.data.pop(k)):
            bucket=self.bins[tile];bucket.remove(k)
            if not bucket: del self.bins[tile]
    def query(self,b):
        touched=set()
        for tile in cells(b):touched.update(self.bins.get(tile,()))
        l,a,h,c=b
        return {k for k in touched for x,y,u,v in [self.data[k]] if x<=h and u>=l and y<=c and v>=a}
    def update(self,ops):
        for k,v in ops:
            if k in self.data:self.remove(k)
            if v is not None:self.add(k,v)

def prepare(ops):
    return [(key,tuple(box) if box is not None else None) for key,box in ops]

def geom(boxes,d,row,axis=None,limits=(-INF,INF,-INF,INF)):
    results=set()
    for a in (0,1) if axis is None else (axis,):
        pieces,edges,pairs,evals=scan(boxes,a,d,*limits)
        results.update(pieces)
        row['visited_edges']+=edges
        row['candidate_pairs']+=pairs
        row['exact_evaluations']+=evals
    return results

def counts():
    return dict(visited_edges=0,visited_components=0,candidate_pairs=0,exact_evaluations=0,
                fallback=None,descriptor=None,query_ns=0,geometry_ns=0,boundary_ns=0,mutation_ns=0)

def install(keys,old,new):
    retire=old-new;born=new-old
    keys.difference_update(retire);keys.update(born)
    return born,retire

class Full:
    def __init__(self,data,d):
        self.data=data.copy();self.d=d
        self.keys=geom(list(data.values()),d,counts())
    def transaction(self,raw,trace=False):
        t=clock();ops=prepare(raw);row=counts();u=clock()
        row['convert_ns']=u-t
        for k,b in ops:
            if b is None:del self.data[k]
            else:self.data[k]=b
        v=clock();row['mutation_ns']=v-u
        new=geom(list(self.data.values()),self.d,row)
        s=clock();row['geometry_ns']=s-v
        b,r=new-self.keys,self.keys-new;self.keys=new
        row.update(commit_ns=clock()-s,initial=len(ops),expanded=len(self.data),reason='full')
        return row,b,r

class SpatialScope:
    def __init__(self,data,d):
        self.index=Grid(data);self.d=d
        self.keys=geom(list(data.values()),d,counts())
    def transaction(self,raw,trace=False):
        t=clock();ops=prepare(raw); row=counts();u=clock();row['convert_ns']=u-t
        seeds=[b for k,v in ops for b in (self.index.data.get(k),v) if b]
        ids=self.scope(seeds)
        old=[self.index.data[k] for k in ids]
        v=clock();row['query_ns']=v-u
        self.index.update(ops)
        ids.update(k for k,_ in ops)
        new=[self.index.data[k] for k in ids if k in self.index.data]
        s=clock();row['mutation_ns']=s-v
        previous=geom(old,self.d,row);results=geom(new,self.d,row)
        end=clock();row['geometry_ns']=end-s
        b,r=install(self.keys,previous,results)
        row.update(commit_ns=clock()-end,initial=len(seeds),expanded=len(ids),reason=self.reason,
                   descriptor=sorted(ids) if trace else None)
        return row,b,r

class Fixed(SpatialScope):
    reason='two raw-box expansions'
    def scope(self,seeds):
        first=set().union(*(self.index.query(nearby(b,self.d)) for b in seeds))
        result=first.copy()
        for k in first: result.update(self.index.query(nearby(self.index.data[k],self.d)))
        return result

class Closure(SpatialScope):
    reason='raw interaction frontier exhausted'
    def scope(self,seeds):
        pending=seeds[:];seen=set()
        while pending:
            hits=self.index.query(nearby(pending.pop(),self.d))-seen
            seen.update(hits)
            pending.extend(self.index.data[k] for k in hits)
        return seen

def coalesce(intervals):
    runs=[]
    for a,b in sorted(intervals):
        if runs and a<=runs[-1][1]: runs[-1]=(runs[-1][0],max(runs[-1][1],b))
        else: runs.append((a,b))
    return runs

def dirty(boxes,d,axes=(0,1)):
    out=set()
    for b in boxes:
        for axis in axes:
            x,y,u,v=turn(b,axis)
            for i in range(x//PITCH,(u-1)//PITCH+1):
                for j in range((y-d-1)//PITCH,(v+1)//PITCH+1):
                    out.add((axis,i,j))
    return out

class Boundary:
    axes=(0,1)
    reason='support intervals spliced at certified seams'
    def __init__(self,data,d):
        self.d=d;self.index=Grid(data);self.cache={};self.spans=defaultdict(list);self.keys=set()
        self.reverse=defaultdict(dict)
        row=counts()
        for tile in dirty(data.values(),d,self.axes):
            frags=self.tile(tile,row)
            if frags:self.cache[tile]=frags
            for frag in frags:self.spans[frag[:4]].append(frag[4:])
        for label,spans in self.spans.items():
            self.spans[label]=coalesce(spans)
            self.keys.update((*label,*p) for p in self.spans[label])
    def tile(self,tile,row):
        axis,i,j=tile;x=i*PITCH;y=j*PITCH
        t=clock();ids=self.index.query(turn((x,y-1,x+PITCH,y+PITCH+self.d+1),axis))
        boxes=[self.index.data[k] for k in ids]
        u=clock();row['query_ns']+=u-t
        frags=geom(boxes,self.d,row,axis,(x,x+PITCH,y,y+PITCH))
        row['geometry_ns']+=clock()-u
        return frags
    def repair(self,label,changes):
        # Only intervals overlapping/touching the edit endpoints can change identity.
        runs=self.spans[label]
        old=set();new=set()
        for tile,before,after in sorted(changes):
            start=tile[1]*PITCH;end=start+PITCH
            i=bisect_left(runs,(start,))
            if i and runs[i-1][1]>=start:i-=1
            j=i
            while j<len(runs) and runs[j][0]<=end:j+=1
            prev=runs[i:j];parts=list(after)
            for l,h in prev:
                if l<start:parts.append((l,min(h,start)))
                if h>end:parts.append((max(l,end),h))
            fixed=coalesce(parts)
            runs[i:j]=fixed
            # A later changed tile may retire a marker created by an earlier splice.
            old.update(set(prev)-new)
            new.difference_update(prev);new.update(fixed)
        if not runs:del self.spans[label]
        return old-new,new-old
    def transaction(self,raw,trace=False):
        t=clock();ops=prepare(raw);row=counts();u=clock();row['convert_ns']=u-t
        boxes=[b for k,v in ops for b in (self.index.data.get(k),v) if b]
        todo=dirty(boxes,self.d,self.axes)
        v=clock();row['boundary_ns']=v-u
        self.index.update(ops);row['mutation_ns']=clock()-v
        changed=defaultdict(list); details=[]
        for tile in sorted(todo):
            prev=self.cache.get(tile,set());new=self.tile(tile,row)
            if prev==new:continue
            if new:self.cache[tile]=new
            else:self.cache.pop(tile,None)
            labels={p[:4] for p in prev^new}
            for label in labels:
                left=[p[4:] for p in prev if p[:4]==label]
                right=[p[4:] for p in new if p[:4]==label]
                changed[label].append((tile,left,right))
                if trace:details.append((tile,label,left,right))
        s=clock();row['boundary_ns']+=s-v-row['mutation_ns']-row['query_ns']-row['geometry_ns']
        born=set();retired=set()
        for label,changes in changed.items():
            old,new=self.repair(label,changes)
            retired.update((*label,*p) for p in old)
            born.update((*label,*p) for p in new)
        self.keys.difference_update(retired);self.keys.update(born)
        row.update(commit_ns=clock()-s,initial=len(boxes),expanded=len(todo),changed_supports=len(changed),
                   reason=self.reason,descriptor=dict(tiles=sorted(todo),splices=details) if trace else None)
        return row,born,retired

class Rejoin(Boundary):
    reason='all fragments for each changed support recombined'
    def __init__(self,data,d):
        super().__init__(data,d)
        for tile,fs in self.cache.items():
            for frag in fs:self.reverse[frag[:4]].setdefault(tile,set()).add(frag[4:])
    def repair(self,label,changes):
        owner=self.reverse[label]
        for tile,left,right in changes:
            if right:owner[tile]=set(right)
            else:owner.pop(tile,None)
        old=set(self.spans[label]);runs=coalesce(chain.from_iterable(owner.values()))
        if runs:self.spans[label]=runs
        else:del self.spans[label];del self.reverse[label]
        return old-set(runs),set(runs)-old

ARMS=dict(fixed=Fixed,closure=Closure,boundary=Boundary,rejoin=Rejoin,full=Full)
