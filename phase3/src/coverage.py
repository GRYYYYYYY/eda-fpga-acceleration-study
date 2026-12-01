"""Cross-layer certificate for exact missing material and square all-sides enclosure."""
import gzip,json,sys
from collections import Counter,defaultdict
from itertools import chain
from pathlib import Path
from time import perf_counter_ns as clock
import klayout.db as k
from engines import Grid,nearby
from native import g,keyhash

MARGINS=(0,20)
def source(path):
    cuts=defaultdict(Counter)
    for line in path.read_text().splitlines():
        net,l,*coords=line.split()
        if l=='via2':cuts[net][tuple(map(int,coords))]+=1
    return cuts
def region(boxes,m=0):
    r=k.Region()
    for b in boxes:r.insert(k.Box(*b).enlarged(m))
    return r
def candidate(metal,cuts):
    metal=region(metal)
    return {(m,*g.polygon_key(p)) for m in MARGINS for p in (region(cuts,m)-metal).merged().each()}
def oracle(metal,cuts):
    layout=k.Layout();cell=layout.create_cell('FULL');l=layout.layer(1,0);v=layout.layer(2,0)
    for b in metal.values():cell.shapes(l).insert(k.Box(*b))
    for b in cuts.values():cell.shapes(v).insert(k.Box(*b))
    material=k.Region(cell.begin_shapes_rec(l)).merged();cut=k.Region(cell.begin_shapes_rec(v)).merged()
    def loop(points):
        pts=tuple((p.x,p.y) for p in points)
        return min(pts[i:]+pts[:i] for i in range(len(pts)))
    out=set()
    for m in MARGINS:
        # Global Boolean sizing of the merged mask; candidate grows individual boxes.
        grown=cut.sized(m) if m else cut
        for p in (grown-material).merged().each():
            out.add((m,loop(p.each_point_hull()),tuple(sorted(loop(p.each_point_hole(i)) for i in range(p.holes())))))
    return out
class Coverage:
    def __init__(self,metal,cuts):
        self.m=Grid(metal);self.c=Grid(cuts)
        self.keys=candidate(metal.values(),cuts.values())
    def transaction(self,ops):
        d=max(MARGINS);q=[];changes={'m':[],'c':[]}
        for layer,key,v in ops:
            idx=self.m if layer=='m' else self.c
            changes[layer].append((key,v))
            q.extend(nearby(b,d if layer=='m' else 2*d) for b in (idx.data.get(key),v) if b)
        scope=set()
        while q:
            add=self.c.query(q.pop())-scope
            scope.update(add);q.extend(nearby(self.c.data[k],2*d) for k in add)
        def local():
            cuts=[self.c.data[k] for k in scope if k in self.c.data]
            hits=set()
            for b in cuts:hits.update(self.m.query(nearby(b,d)))
            return candidate([self.m.data[k] for k in hits],cuts),len(hits)
        left,h1=local()
        self.c.update(changes['c']);self.m.update(changes['m'])
        scope.update(k for k,b in changes['c'] if b)
        right,h2=local()
        b=right-left;r=left-right
        self.keys.difference_update(r);self.keys.update(b)
        return b,r,len(scope),h1+h2
def load_cases(path):
    cfg=json.loads(path.read_text())
    root=path.parent/cfg['design'];first,last=(source(root/f'{i}.shapes') for i in (0,4))
    base={k:tuple(v) for k,v in cfg['rectangles'].items()};cuts={};cut_edits=defaultdict(list)
    for net in sorted(first.keys()|last.keys()):
        for shape in sorted(first[net].keys()|last[net].keys()):
            for i in range(max(first[net][shape],last[net][shape])):
                key=(net,shape,i)
                if i<first[net][shape]:cuts[key]=shape
                if (i<first[net][shape])!=(i<last[net][shape]):cut_edits[net].append(('c',key,shape if i<last[net][shape] else None))
    tx=[]
    for kind,names,ops in cfg['transactions']:
        diff=list(chain.from_iterable(cut_edits[n] for n in (cut_edits if kind=='native-pass' else names))) if kind.startswith('native-') else []
        tx.append((kind,diff+[('m',k,tuple(v) if v else None) for k,v in ops]))
    # Explicit cut motion in all directions independent of observed marker activity.
    import random
    for i,key in enumerate(random.Random(117).sample(sorted(cuts),min(100,len(cuts)))):
        x,y,u,v=cuts[key];dx,dy=(70,0) if i%2 else (0,70)
        tx.append(('cut-move',[('c',key,(x+dx,y+dy,u+dx,v+dy))]))
    return base,cuts,tx

def run(path,out):
    base,cuts,tx=load_cases(path)
    e=Coverage(base,cuts);baseline=oracle(base,cuts);assert e.keys==baseline
    with gzip.open(out,'xt') as f:
        for j,(kind,ops) in enumerate(tx):
            undo=[(l,k,(base if l=='m' else cuts).get(k)) for l,k,v in reversed(ops)]
            metal=base.copy();via=cuts.copy();prev=baseline
            for inv,edits in enumerate((ops,undo)):
                for layer,key,val in edits:
                    target=metal if layer=='m' else via
                    if val:target[key]=val
                    else:target.pop(key)
                t=clock();expect=oracle(metal,via);full_ns=clock()-t
                t=clock();b,r,n,h=e.transaction(edits);wall=clock()-t
                equal=expect==e.keys and b==expect-prev and r==prev-expect and (not inv or expect==baseline)
                print(json.dumps(dict(index=j,kind=kind,inverse=inv,cut_scope=n,metal_box_hits=h,
                      wall_ns=wall,full_ns=full_ns,equal=equal,created=len(b),retired=len(r),
                      delta_by_margin=[sum(v[0]==m for v in b|r) for m in MARGINS],hash=keyhash(expect))),file=f)
                assert equal,(j,inv,expect^e.keys)
                prev=expect
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
