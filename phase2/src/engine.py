from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter_ns as clock
import klayout.db as k
from geometry import Flat, LAYERS, RADIUS, anchor, markers
from index import Index, PITCH, tile_box, tiles

def merge(items):
    regions={l:k.Region() for l in LAYERS}
    for layer,p in items: regions[layer].insert(p)
    return [reg.merged() for reg in regions.values()]
def owner(m):
    x,y=anchor(m)
    return x//PITCH,y//PITCH
def group(values):
    groups=defaultdict(set)
    for v in values: groups[owner(v)].add(v)
    return groups
class Engine:
    def __init__(self,cfg,arm,threads):
        self.flat=Flat(cfg)
        self.raw=self.flat.all()
        self.trace=False
        self.arm=arm
        backend='rtree' if arm=='rtree' else 'grid'
        self.workers=threads
        self.pool=ThreadPoolExecutor(threads) if threads>1 else None
        self.raw_idx={l:Index(backend) for l in LAYERS}
        self.comp_idx=Index(backend)
        self.comp={}
        regions=merge(self.raw.values())
        self.keys=markers(regions)
        self.by_tile=group(self.keys)
        if arm=='full':return
        for key,(l,p) in self.raw.items(): self.raw_idx[l].add(key,p.bbox())
        for l,reg in zip(LAYERS,regions):
            for p in reg.each(): self.add((l,str(p)),p)
        self.flush()
    def flush(self):
        for index in [self.comp_idx,*self.raw_idx.values()]: index.commit()
    def add(self,key,p):
        self.comp[key]=p;self.comp_idx.add(key,p.bbox())
    def near(self,keys):
        near=set(keys)
        for key in keys: near.update(self.comp_idx.query(self.comp[key].bbox().enlarged(RADIUS)))
        return near
    def tile_results(self,dirty):
        # Restrict by marker owner after evaluation. Preserve complete polygons,
        # including whole potential blocker polygons on adjacent layers.
        buckets=[set() for _ in range(min(self.workers,len(dirty)))]
        for n,t in enumerate(sorted(dirty)): buckets[n%len(buckets)].add(t)
        jobs=[]
        for subset in buckets:
            seeds=set()
            for t in subset: seeds.update(self.comp_idx.query(tile_box(t)))
            scope=self.near(self.near(seeds))
            jobs.append((subset,[ (l,self.comp[l,s]) for l,s in scope ]))
        def check(job):
            subset,items=job
            return {m for m in markers(merge(items)) if owner(m) in subset}
        return set().union(*(self.pool.map(check,jobs) if self.pool else map(check,jobs)))
    def transaction(self,ops):
        start=clock()
        updates=self.flat.updates(ops)
        t1=clock()
        old={i:self.raw[i] for i in updates if i in self.raw}
        if self.arm in ('full','tiled'):
            self.raw.update({i:v for i,v in updates.items() if v})
            for i,v in updates.items():
                if not v: del self.raw[i]
            regions=merge(self.raw.values())
            t2=clock()
            if self.arm=='tiled':
                self.comp={};self.comp_idx=Index('grid')
                for l,r in zip(LAYERS,regions):
                    for p in r.each(): self.add((l,str(p)),p)
                alltiles=set(self.comp_idx.grid)
                new=self.tile_results(alltiles)
            else: new=markers(regions)
            t3=clock()
            born=new-self.keys; retired=self.keys-new
            self.keys=new
            return dict(total_ns=clock()-start,expand_ns=t1-start,merge_ns=t2-t1,check_ns=t3-t2,
                        commit_ns=clock()-t3,flat_edits=len(updates)),born,retired
        # Conservative old material closure. Seed old AND proposed placements, then
        # traverse touching raw boxes on the same layer without any distance cutoff.
        closure=set()
        queue=[(l,p.bbox()) for l,p in [*old.values(),*(v for v in updates.values() if v)]]
        while queue:
            l,b=queue.pop()
            for i in self.raw_idx[l].query(b)-closure:
                closure.add(i); queue.append((l,self.raw[i][1].bbox()))
        oldreg=merge(self.raw[i] for i in closure)
        left={(l,str(p)):p for l,r in zip(LAYERS,oldreg) for p in r.each()}
        t2=clock()
        for i,(l,p) in old.items(): self.raw_idx[l].remove(i); del self.raw[i]
        for i,v in updates.items():
            if v:
                self.raw[i]=v
                self.raw_idx[v[0]].add(i,v[1].bbox())
        now=(closure|set(updates)) & self.raw.keys() if len(closure)>len(self.raw)//2 else {i for i in closure|set(updates) if i in self.raw}
        newreg=merge(self.raw[i] for i in now)
        right={(l,str(p)):p for l,r in zip(LAYERS,newreg) for p in r.each()}
        gone=left.keys()-right.keys(); borncomp=right.keys()-left.keys()
        dirty=set()
        def mark(keys):
            for key in self.near(keys): dirty.update(tiles(self.comp[key].bbox()))
        diff=self.arm in ('delta','delta4','certified')
        if diff: previous_scope=self.near(self.near(gone))
        else: mark(gone)
        for key in gone: self.comp_idx.remove(key); del self.comp[key]
        for key in borncomp: self.add(key,right[key])
        if diff:
            scope=previous_scope | self.near(self.near(borncomp))
        else: mark(borncomp)
        self.flush()
        t3=clock()
        # A full pass can be cheaper than redundant per-tile preparation.
        fallback=bool(dirty) and self.arm!='local' and len(dirty)>=max(2,len(self.by_tile)//2)
        if diff:
            # Check the same stable background on both sides of the edit. Source
            # polygons remain whole throughout. Bypass metal-only rules on cut edits.
            stable=scope-gone-borncomp
            cut_only=all(key[0]=='mcon' for key in gone|borncomp)
            fallback=len(scope)>0.35*len(self.comp) and not cut_only
            if self.arm=='certified' and (gone or borncomp):
                frontier=set(scope)-gone
                limit=max(1,int(.35*len(self.comp)))
                while frontier and len(scope)<=limit:
                    neighbors=self.near(frontier)
                    frontier=neighbors-scope
                    scope.update(neighbors)
                fallback=len(scope)>limit
                stable=scope-gone-borncomp
            if fallback:
                previous=self.keys
                results=markers(merge((key[0],p) for key,p in self.comp.items()))
            elif not gone and not borncomp: previous=results=set()
            else:
                bg=[(key[0],self.comp[key]) for key in stable]
                def evaluate(side):
                    return markers(merge([*bg,*side]),cut_only)
                before=[(key[0],left[key]) for key in gone]
                after=[(key[0],right[key]) for key in borncomp]
                if self.pool: previous,results=self.pool.map(evaluate,[before,after])
                else: previous,results=evaluate(before),evaluate(after)
        elif fallback:
            results=markers(merge((key[0],p) for key,p in self.comp.items()))
            previous=self.keys
        else:
            previous=set().union(*(self.by_tile.get(t,()) for t in dirty))
            results=self.tile_results(dirty) if dirty else set()
        t4=clock()
        if self.trace:
            # Instrumented replay only. Materialize serialized payloads after CPU timestamps.
            if fallback: packet=[[(key[0],p) for key,p in self.comp.items()]]
            elif not gone and not borncomp: packet=[]
            else: packet=[bg+before,bg+after]
            self.packet=(updates,packet)
        born=results-previous; retired=previous-results
        for m in retired:
            t=owner(m);self.by_tile[t].remove(m)
            if not self.by_tile[t]: del self.by_tile[t]
        for m in born: self.by_tile[owner(m)].add(m)
        self.keys.difference_update(retired); self.keys.update(born)
        end=clock()
        return dict(total_ns=end-start,expand_ns=t1-start,closure_ns=t2-t1,mutation_ns=t3-t2,
                    check_ns=t4-t3,commit_ns=end-t4,closure=len(closure),dirty=len(dirty),scope_polys=len(scope) if diff else None,
                    fallback=int(fallback),flat_edits=len(updates),changed_components=len(gone)+len(borncomp)),born,retired
