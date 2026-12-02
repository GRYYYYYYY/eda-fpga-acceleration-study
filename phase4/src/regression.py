import gzip,json,random,sys
from model import Model,clean,k,P3
from cases import cases
from adversary import dataset
from native import g
from pathlib import Path

def run(f,name,data,steps,d=140):
    es=[Model(data,d,arm) for arm in ('dependency','frontier')]
    raw=data.copy();expected=clean(raw,d)
    def compare(s,ops,before):
        want=clean(raw,d)
        for e in es:
            st,b,r=e.transaction(ops) if ops is not None else ({},e.keys,set())
            equal=e.keys==want and b==want-before and r==before-want
            obj=dict(case=name,step=s,arm=e.arm,equal=equal,missing=sorted(want-e.keys),excess=sorted(e.keys-want),born=len(b),retired=len(r),stats=st)
            print(json.dumps(obj),file=f,flush=True)
            if not equal:raise AssertionError((name,s,obj))
        return want
    compare('base',None,set());undo=[]
    for j,ops in enumerate(steps):
        undo.append([(key,raw.get(key)) for key,v in reversed(ops)])
        for key,v in ops:
            if v is None:raw.pop(key,None)
            else:raw[key]=v
        expected=compare(j,ops,expected)
    for j,ops in enumerate(reversed(undo)):
        for key,v in ops:
            if v is None:raw.pop(key,None)
            else:raw[key]=v
        expected=compare('inverse'+str(j),ops,expected)
    assert raw==data

if __name__=='__main__':
    with gzip.open(sys.argv[1],'xt') as f:
        for c in cases:
            cfg,steps=dataset(c);flat=g.Flat(cfg)
            def metal(v):return str(v[1]) if v and v[0]=='met1' else None
            data={id:metal(v) for id,v in flat.all().items() if metal(v)}
            run(f,c['name'],data,[[(id,metal(v)) for id,v in flat.updates(ops).items()] for ops in steps])
        for seed in range(250):
            rnd=random.Random(seed)
            def box():
                x,y=rnd.randrange(-450,450),rnd.randrange(-450,450)
                return (x,y,x+rnd.randrange(10,530),y+rnd.randrange(10,350))
            data={i:box() for i in range(20)}
            steps=[[(rnd.randrange(20),box()),(20+i,box())] for i in range(4)]
            run(f,'random'+str(seed),data,steps)
