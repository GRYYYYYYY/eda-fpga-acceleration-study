"""Distance on complete labelled boxes, checked against independent lattice witnesses."""
import itertools,json,random,sys
from pathlib import Path
from engines import Grid,nearby

def axis(a,b,l,h):
    if b<l:return (b,b,l,l)
    if h<a:return (a,a,h,h)
    x=max(a,l);y=min(b,h)
    return (x,y,x,y)
def marker(i,j,boxes,d):
    a=boxes[i];b=boxes[j]
    x=axis(a[0],a[2],b[0],b[2]);y=axis(a[1],a[3],b[1],b[3])
    dx=abs(x[0]-x[2]);dy=abs(y[0]-y[2])
    return {(metric,i,j,x,y) for metric,value,threshold in [('L1',dx+dy,d),('L2',dx*dx+dy*dy,d*d)] if value<threshold}
def brute(boxes,d):
    pts={key:list(itertools.product(range(a,c+1),range(b,h+1))) for key,(a,b,c,h) in boxes.items()}
    out=set()
    for i,j in itertools.combinations(sorted(pts),2):
        costs=[(p,q,abs(p[0]-q[0])+abs(p[1]-q[1]),(p[0]-q[0])**2+(p[1]-q[1])**2) for p in pts[i] for q in pts[j]]
        for k,m,lim in [(2,'L1',d),(3,'L2',d*d)]:
            minimum=min(v[k] for v in costs)
            if minimum>=lim:continue
            winners=[v for v in costs if v[k]==minimum]
            def bounds(axis):
                return tuple(z for obj in (0,1) for coord in [[v[obj][axis] for v in winners]] for z in (min(coord),max(coord)))
            out.add((m,i,j,bounds(0),bounds(1)))
    return out
def run(seed):
    r=random.Random(seed)
    def rect():
        x,y=r.randrange(-15,16),r.randrange(-15,16)
        return x,y,x+r.randrange(1,5),y+r.randrange(1,5)
    boxes={str(i):rect() for i in range(9)}
    base=brute(boxes,7);keys=base.copy();index=Grid(boxes);previous=base
    ops=[(i,rect()) for i in r.sample(sorted(boxes),2)]
    undo=[(i,boxes[i]) for i,_ in ops]
    rows=[]
    for edits in (ops,undo):
        touched={i for i,_ in edits}
        old={p for p in keys if p[1] in touched or p[2] in touched}
        index.update(edits)
        candidates={tuple(sorted((i,j))) for i,b in edits for j in index.query(nearby(b,7)) if i!=j}
        new=set().union(*(marker(i,j,index.data,7) for i,j in candidates))
        keys.difference_update(old);keys.update(new)
        oracle=brute(index.data,7)
        assert keys==oracle and old-new==previous-oracle and new-old==oracle-previous
        rows.append(dict(equal=True,retired=len(old-new),born=len(new-old),pairs=len(candidates)))
        previous=oracle
    assert keys==base
    return rows
if __name__=='__main__':
    with Path(sys.argv[1]).open('x') as f:
        for seed in range(128):print(json.dumps(dict(seed=seed,edits=run(seed))),file=f)
