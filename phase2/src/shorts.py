"""Exact positive-area shorts between routed signal nets on metal2, using true net identities."""
import collections,itertools,json,os,random,re,sys,resource
from pathlib import Path
from time import perf_counter_ns as clock
import klayout.db as k
from geometry import polygon_key
from index import Index
from bench import digest
phase=Path(__file__).resolve().parent.parent
def data(path):
    result=collections.defaultdict(set)
    for row in path.read_text().splitlines():
        n,l,*b=row.split()
        if l=='metal2':result[n].add(tuple(map(int,b)))
    return result
def material(boxes):
    reg=k.Region()
    for b in boxes:reg.insert(k.Box(*b))
    return reg.merged()
def full(state):
    # Independent clean layout with a layer per net. Sweep by net envelope,
    # materialize entire intersection for each pair. Candidate uses shape indexing.
    lay=k.Layout();lay.dbu=.0005;c=lay.create_cell('oracle')
    nets=[]
    for j,(n,raw) in enumerate(sorted(state.items())):
        if not raw:continue
        l=lay.layer(j+1,0)
        for box in raw:c.shapes(l).insert(k.Box(*box))
        reg=k.Region(c.begin_shapes_rec(l)).merged()
        nets.append((reg.bbox().left,n,reg.bbox(),reg))
    nets.sort(key=lambda r:r[:2]);active=[];markers=set()
    for left,n,b,reg in nets:
        active=[r for r in active if r[0].right>left]
        for bb,m,other in active:
            if not bb.overlaps(b):continue
            for p in (reg&other).merged().each():
                # Independent representation of polygon contours for this oracle.
                def ring(it):
                    pts=tuple((a.x,a.y) for a in it)
                    return min(pts[i:]+pts[:i] for i in range(len(pts)))
                markers.add((*sorted([n,m]),ring(p.each_point_hull()),tuple(sorted(ring(p.each_point_hole(i)) for i in range(p.holes())))))
        active.append((b,n,reg))
    return markers
class Checker:
    def __init__(self,state,arm):
        self.arm=arm;self.raw=dict(state);self.index=Index('rtree' if arm=='rtree' else 'grid')
        self.reg={n:material(s) for n,s in self.raw.items()}
        for n,shapes in self.raw.items():
            for b in shapes:self.index.add((n,b),k.Box(*b))
        self.index.commit()
        # Enumerate initial candidates using the mutable shape index.
        allpairs=set()
        for n,shapes in self.raw.items():allpairs.update(self.partners(n,shapes))
        self.cache={};self.keys=set()
        for pair in allpairs:self.install(pair)
    def partners(self,n,boxes):
        return {tuple(sorted([n,m])) for b in boxes for m,_ in self.index.query(k.Box(*b)) if m!=n}
    def install(self,pair):
        n,m=pair;keys={(*pair,*polygon_key(p)) for p in (self.reg[n]&self.reg[m]).merged().each()}
        if keys:self.cache[pair]=keys;self.keys.update(keys)
        return keys
    def apply(self,edits):
        t=clock();pairs=set();adds={};removes={}
        for n,target in edits.items():
            old=self.raw[n];adds[n]=target-old;removes[n]=old-target
            if self.arm=='net':pairs.update(self.partners(n,old))
            else:pairs.update(self.partners(n,removes[n]))
        first=clock()
        for n,target in edits.items():
            for b in removes[n]:self.index.remove((n,b))
            for b in adds[n]:self.index.add((n,b),k.Box(*b))
            self.raw[n]=target
            self.reg[n]=material(target)
        self.index.commit();second=clock()
        for n,target in edits.items():pairs.update(self.partners(n,target if self.arm=='net' else adds[n]))
        third=clock()
        before=set();after=set()
        for pair in pairs:
            old=self.cache.pop(pair,set());self.keys.difference_update(old);before.update(old)
            after.update(self.install(pair))
        born=after-before;retired=before-after;end=clock()
        return dict(total_ns=end-t,prequery_ns=first-t,mutation_ns=second-first,postquery_ns=third-second,
                    check_commit_ns=end-third,candidate_pairs=len(pairs),born=len(born),retired=len(retired)),born,retired
def main(dst,arm):
    base=data(phase/'runs/rcgeom02/base.txt')
    post=data(phase/'runs/route-diff01/final.txt')
    nets=sorted(k for k in base.keys()|post.keys() if base[k]!=post[k])
    start=clock();e=Checker(base,arm) if arm!='full' else None
    state=dict(base);ref=full(base)
    if e:assert e.keys==ref
    else:keys=ref
    cold=clock()-start
    groups=[[n] for n in nets]+[nets[i:i+8] for i in range(0,len(nets),8)]+[nets]
    with dst.open('x') as f:
        print(json.dumps(dict(cold_with_validation_ns=cold,nets=len(base),rectangles=sum(map(len,base.values())),begin=len(ref),final=len(full(post)),edits=len(nets))),file=f,flush=True)
        for j,group in enumerate(groups):
            prev=ref
            for rb,newstate in enumerate([post,base]):
                t=clock();updates={n:newstate[n] for n in group}
                if e: row,b,r=e.apply(updates); keys=e.keys
                else:
                    state.update(updates);fresh=full(state);b=fresh-keys;r=keys-fresh;keys=fresh
                    row={}
                wall=clock()-t
                oracle=full({**base,**updates})
                assert keys==oracle and b==oracle-prev and r==prev-oracle and (not rb or keys==ref)
                print(json.dumps(dict(**{k:v for k,v in row.items() if k not in ('born','retired')},index=j,rollback=rb,n=len(group),
                                 wall_ns=wall,born=len(b),retired=len(r),equal=True,digest=digest(oracle),
                                 rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)),file=f,flush=True)
                prev=oracle
if __name__=='__main__':main(Path(sys.argv[1]),sys.argv[2])
