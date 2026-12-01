"""Exact native rule path. Empty physical collar or identical union, else full check."""
import gzip,json,sys
from pathlib import Path
from time import perf_counter_ns as clock
import klayout.db as k
P2=Path(__file__).resolve().parents[2]/'phase2/src'
sys.path.append(str(P2))
import geometry as g
from engine import merge,Engine
from index import Index
import hashlib

def keyhash(s):
    return hashlib.sha256(repr(sorted(s)).encode()).hexdigest()

def configure(mode):
    g.ASAP=mode=='asap';g.NANGATE=mode in ('m2','nangate');g.TECH_ONLY=mode=='tech'
    g.WIDTH=72 if g.ASAP else 140;g.SPACE=72 if g.ASAP else (130 if mode=='nangate' else 140)
    g.RADIUS=max(g.WIDTH,g.SPACE) if mode!='stress' else 500
    import engine
    engine.RADIUS=g.RADIUS

class NativeBoundary:
    def __init__(self,cfg):
        self.flat=g.Flat(cfg);self.data=self.flat.all();self.idx=Index('grid')
        for key,(_,p) in self.data.items():self.idx.add(key,p.bbox())
        self.keys=g.markers(merge(self.data.values()))
    def transaction(self,ops):
        t=clock();updates=self.flat.updates(ops)
        values=[v for key,val in updates.items() for v in (self.data.get(key),val) if v]
        area=k.Box()
        for _,p in values:area+=p.bbox()
        prev=after=set();reason='empty edit';attempts=[]
        if values:
            d=g.RADIUS+2
            # The changed figures are strictly inside the outer window.
            # Read complete records. Clip only after merging all layers.
            for extra in (1,4):
                inner=area.enlarged(extra*d);outer=inner.enlarged(d)
                ids=self.idx.query(outer)|set(updates)
                previous=merge(self.data[key] for key in ids if key in self.data)
                current=merge(v for key in ids for v in [updates.get(key,self.data.get(key))] if v)
                if all((a^b).is_empty() for a,b in zip(previous,current)):
                    reason='identical material';attempts.append((str(outer),len(ids),None));break
                ring=k.Region(outer)-k.Region(inner)
                # Difference with open boundaries is regularized on integer polygons.
                # Even a zero-area contact on the ring border leaves gap >= d.
                occupied=[(reg&ring).area() for reg in [*previous,*current]]
                attempts.append((str(outer),len(ids),occupied))
                if not any(occupied):
                    clip=k.Region(inner)
                    prev,after=[g.markers([(r&clip).merged() for r in regs]) for regs in (previous,current)]
                    reason='empty multilayer collar';break
            else:reason='fallback full'
        for key,val in updates.items():
            if key in self.data:self.idx.remove(key);del self.data[key]
            if val:self.data[key]=val;self.idx.add(key,val[1].bbox())
        if reason=='fallback full':prev=self.keys;after=g.markers(merge(self.data.values()))
        b=after-prev;r=prev-after
        self.keys.difference_update(r);self.keys.update(b)
        return dict(wall_ns=clock()-t,reason=reason,boundary_attempts=attempts,initial=len(values)),b,r

def real_cfg(p):
    raw=json.loads(p.read_text())
    def val(b):return ['met1',str(k.Polygon(k.Box(*b)))] if b else None
    return dict(routes={key:val(v) for key,v in raw['rectangles'].items()},masters={},instances={},
                transactions=[(kind,[['route',key,'',val(v)] for key,v in ops]) for kind,_,ops in raw['transactions']])

def replay(cfg,path,arms=('native',)):
    base=g.oracle(cfg,[])
    engines={a:NativeBoundary(cfg) if a=='native' else Engine(cfg,a,1) for a in arms}
    assert all(e.keys==base for e in engines.values())
    with gzip.open(path,'xt') as f:
        for j,(name,forward) in enumerate(cfg['transactions']):
            undo=g.edit(g.logical(cfg),forward)
            before=base
            for inv,ops in enumerate((forward,undo)):
                expect=g.oracle(cfg,forward+undo if inv else forward)
                if inv:assert expect==base
                for arm,e in engines.items():
                    t=clock();row,b,r=e.transaction(ops);wall=clock()-t
                    exact=e.keys==expect and b==expect-before and r==before-expect
                    print(json.dumps(dict(metrics=row,index=j,kind=name,inverse=inv,arm=arm,equal=exact,
                          born=len(b),retired=len(r),expected=keyhash(expect),actual=keyhash(e.keys),
                          wall_ns=wall)),file=f)
                before=expect
if __name__=='__main__':
    mode,source,dest=sys.argv[1:4];configure(mode)
    p=Path(source)
    replay(real_cfg(p) if mode=='m2' else json.loads(p.read_text()),Path(dest),sys.argv[4:] or ('native',))
