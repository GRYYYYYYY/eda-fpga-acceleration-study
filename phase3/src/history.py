"""Evaluate the restricted certificate on Phase 2 physical/hierarchical fixtures."""
from pathlib import Path
import gzip,json,sys
from adversary import scene,parts
from oracle import contour_oracle,digest
from native import g
from engines import Boundary
from patch import Tight
def run(path,out,d):
    cfg=json.loads(path.read_text())
    flat=g.Flat(cfg);decomp={key:parts(v) for key,v in flat.all().items()}
    data={(key,i):b for key,boxes in decomp.items() for i,b in enumerate(boxes)}
    engines=[Boundary(data,d),Tight(data,d)]
    base=contour_oracle(scene(cfg,[])[0],d)
    assert all(e.keys==base for e in engines)
    with gzip.open(out,'xt') as f:
        for j,(kind,forward) in enumerate(cfg['transactions']):
            inverse=g.edit(g.logical(cfg),forward);prev=base
            for inv,ops in enumerate([forward,inverse]):
                full=contour_oracle(scene(cfg,forward+inverse if inv else forward)[0],d)
                changes=[]
                for key,v in flat.updates(ops).items():
                    old=decomp.get(key,[]);new=parts(v)
                    changes.extend(((key,i),new[i] if i<len(new) else None) for i in range(max(len(old),len(new))))
                    decomp[key]=new
                for eng in engines:
                    row,b,r=eng.transaction(changes)
                    equal=full==eng.keys and b==full-prev and r==prev-full and (not inv or full==base)
                    print(json.dumps(dict(index=j,kind=kind,inverse=inv,arm=type(eng).__name__,equal=equal,
                           hash=digest(full),born=len(b),retired=len(r),metrics=row)),file=f)
                    assert equal
                prev=full
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3]))
