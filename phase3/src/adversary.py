"""Differential checks on every intermediate state and independently reconstructed inverse."""
import gzip,json,random,sys
from pathlib import Path
import klayout.db as k
from native import NativeBoundary,configure,g,keyhash
from oracle import contour_oracle
from engines import ARMS
from patch import Tight
from cases import spec,op

def item(v):
    if v is None:return None
    return [v[0],str(k.Polygon(k.Box(*v[1])))]
def convert(c):
    return dict(routes={n:item(v) for n,v in c['routes'].items()},masters={n:{s:item(v) for s,v in shapes.items()} for n,shapes in c['masters'].items()},instances=c['instances'])

def dataset(c):
    cfg=convert(c)
    steps=[[[kind,key,sub,value if kind=='inst' else item(value)] for kind,key,sub,value in step] for step in c['steps']]
    return cfg,steps

def scene(cfg,history):
    # Independent hierarchy, all transforms explicitly mapped. The merged regions
    # carry holes and shared-master occurrences without candidate membership.
    state=g.logical(cfg);g.edit(state,history)
    lay=k.Layout();top=lay.create_cell('top')
    ls={name:lay.layer(i+1,0) for i,name in enumerate(('met1','mcon'))}
    def insert(cell,shapes):
        for l,p in shapes.values(): cell.shapes(ls[l]).insert(k.Polygon.from_s(p))
    insert(top,state['route']);defs={}
    for name,shapes in state['master'].items():
        cell=lay.create_cell(name);insert(cell,shapes);defs[name]=cell.cell_index()
    for name,rot,x,y in state['inst'].values():
        orientation=(k.Trans.R0,k.Trans.R90,k.Trans.R180,k.Trans.R270,k.Trans.M0,k.Trans.M45,k.Trans.M90,k.Trans.M135)[rot]
        top.insert(k.CellInstArray(defs[name],k.Trans(x,y)*orientation))
    return [k.Region(top.begin_shapes_rec(idx)).merged() for idx in ls.values()]

def parts(v):
    if v is None or v[0]!='met1':return []
    # Orthogonal polygon decomposition overload also covers historical controls.
    boxes=[]
    for part in v[1].decompose_trapezoids(k.Polygon.TD_htrapezoids):
        b=part.bbox()
        if part.area()!=b.area():raise ValueError('projection adapter needs orthogonal input')
        boxes.append((b.left,b.bottom,b.right,b.top))
    return boxes

def outside(m,w):
    axis,_,a,b,l,h=m
    x,y,u,v=(a,l,b,h) if axis else (l,a,h,b)
    return not(w.left<=x and w.bottom<=y and u<=w.right and v<=w.top)
def replay(c,f,verbose):
    cfg,steps=dataset(c)
    flat=g.Flat(cfg);subshape={key:parts(v) for key,v in flat.all().items()}
    raw={(key,i):b for key,boxes in subshape.items() for i,b in enumerate(boxes)}
    eng={name:klass(raw,140) for name,klass in {**ARMS,'tight':Tight}.items()}
    native=NativeBoundary(cfg)
    logical=g.logical(cfg);hist=[];stack=[]
    for step in steps:stack.append(g.edit(logical,step))
    base=prev=contour_oracle(scene(cfg,[])[0],140)
    nbase=nprev=g.oracle(cfg,[])
    window=k.Box(*c['probe']);rim=k.Region(window.enlarged(1))-k.Region(window)
    before=scene(cfg,[])
    assert all(e.keys==base for e in eng.values()) and native.keys==nbase
    for j,ops in enumerate(steps+stack[::-1]):
        hist.extend(ops);regions=scene(cfg,hist)
        expected=contour_oracle(regions[0],140);ne=g.oracle(cfg,hist)
        updates=[]
        for key,v in flat.updates(ops).items():
            old=subshape.get(key,[]);new=parts(v)
            for i in range(max(len(old),len(new))):
                updates.append(((key,i),new[i] if i<len(new) else None))
            subshape[key]=new
        metrics,b,r=native.transaction(ops)
        ok=native.keys==ne and b==ne-nprev and r==nprev-ne
        arms={}
        for name,e in eng.items():
            row,bb,rr=e.transaction(updates)
            arms[name]=dict(equal=e.keys==expected and bb==expected-prev and rr==prev-expected,
                         missing=len(expected-e.keys),extra=len(e.keys-expected),edges=row['visited_edges'])
        reset=(j==len(steps)*2-1)
        assert not reset or (base==expected and nbase==ne)
        row=dict(case=c['name'],epoch=j,undo=j>=len(steps),final_reset=reset,projection=keyhash(expected),
             native=keyhash(ne),native_equal=ok,native_reason=metrics['reason'],arms=arms,
             born=len(expected-prev),retired=len(prev-expected),native_born=len(ne-nprev),native_retired=len(nprev-ne),
             outside_delta=sum(outside(m,window) for m in prev^expected),
             identical_rim=all(((a^b)&rim).is_empty() for a,b in zip(before,regions)))
        if verbose:row.update(created=sorted(expected-prev),retired_keys=sorted(prev-expected),native_created=sorted(ne-nprev),
                          native_retired_keys=sorted(nprev-ne),descriptor=metrics['boundary_attempts'])
        print(json.dumps(row,separators=(',',':')),file=f)
        assert ok and all(arms[a]['equal'] for a in ('closure','boundary','rejoin','full','tight')),row
        prev,nprev,before=expected,ne,regions

def fuzz(seed):
    rng=random.Random(seed);origin=rng.choice([-4096,-2048,-50,500,2048])
    def box():
        x=origin+rng.randrange(-20,21)*60;y=rng.randrange(-10,11)*45
        return [x,y,x+rng.choice([25,75,140,400,2500]),y+rng.choice([30,90,140,800])]
    boxes={f'b{i}':box() for i in range(14)}
    steps=[]
    for j in range(5):
        keys=rng.sample(sorted(boxes),rng.choice([1,1,2,4]))
        steps.append([op(key,box()) for key in keys]+[op('new'+str(j),box())])
    return spec('fuzz-'+str(seed),boxes,steps,[origin,-500,origin+300,500])

if __name__=='__main__':
    configure('tech')
    cases=json.loads(Path(sys.argv[1]).read_text())
    with gzip.open(sys.argv[2],'xt') as f:
        for c in cases:replay(c,f,True)
        for seed in range(int(sys.argv[3])):replay(fuzz(seed),f,False)
