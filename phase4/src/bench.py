import argparse,gzip,hashlib,json,random,resource,sys
from pathlib import Path
from time import perf_counter_ns as clock
from service import Service
from model import Model,clean,shape,k
from native import configure,real_cfg,Engine,NativeBoundary
from engines import Grid,nearby

def digest(s):
    return hashlib.sha256(repr(sorted(s)).encode()).hexdigest()

def apply(raw,ops):
    for key,v in ops:
        if v is None:raw.pop(key,None)
        else:raw[key]=v

def pack(markers):
    return {(1 if m[0].startswith('width') else 2,*m[1],*m[2]) for m in markers}

def legacy(ops):
    return [('route',key,'',['met1',str(k.Polygon(shape(v)))] if v else None) for key,v in ops]

def run(src,dest,arm,seed,pitch=512,backend='grid'):
    cfg=json.loads(src.read_text());raw=cfg['rectangles'];d=cfg['distance']
    ids=list(range(len(cfg['transactions'])));random.Random(seed).shuffle(ids)
    grid=Grid({k:tuple(v) for k,v in raw.items()})
    oldarm=arm in ('certified','empirical','collar')
    if oldarm:
        from native import g
        import engine
        configure('m2');g.WIDTH=g.SPACE=g.RADIUS=engine.RADIUS=d
        parameters=real_cfg(src)
    t=clock()
    if oldarm:model=NativeBoundary(parameters) if arm=='collar' else Engine(parameters,'delta' if arm=='empirical' else arm,1)
    elif arm!='oracle':model=(Service if backend=='published' else Model)(raw,d,arm,pitch,'compiled' if backend=='published' else backend)
    cold=clock()-t
    ref=clean(raw,d)
    with gzip.open(dest,'xt') as f:
        def write(v):print(json.dumps(v,separators=(',',':')),file=f)
        def canonical(keys):return pack(keys) if oldarm else keys
        initial=ref if arm=='oracle' else canonical(model.keys)
        write(dict(arm=arm,seed=seed,cold_ns=cold,rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                   initial=sorted(initial),equal=initial==ref))
        if initial!=ref:raise AssertionError(('initial',sorted(initial^ref)[:4]))
        for j in ids:
            kind,nets,ops=cfg['transactions'][j]
            density=set()
            for key,v in ops:
                for box in (raw.get(key),v):
                    if box:density.update(grid.query(nearby(box,2*d)))
            forward=json.dumps(ops);undo=json.dumps([(k,raw.get(k)) for k,v in reversed(ops)])
            prev=ref;state=raw.copy() if arm=='oracle' else None
            for inv,cmd in enumerate((forward,undo)):
                t=clock();updates=json.loads(cmd)
                if arm=='oracle':
                    apply(state,updates);keys=clean(state,d);b=keys-prev;r=prev-keys;st={}
                else:
                    st,b,r=model.transaction(legacy(updates) if oldarm else updates)
                    keys=model.keys
                wall=clock()-t
                if oldarm:b,r,keys=map(pack,(b,r,keys))
                write(dict(index=j,kind=kind,inverse=inv,batch=len(ops),density=len(density),wall_ns=wall,stats=st,
                           hash=digest(keys),born=sorted(b),retired=sorted(r)))
                if arm=='oracle':prev=keys
            if arm=='oracle':assert state==raw and prev==ref
        write(dict(final_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('out',type=Path);p.add_argument('arm')
    p.add_argument('seed',type=int);p.add_argument('--pitch',type=int,default=512);p.add_argument('--backend',default='grid')
    a=p.parse_args();run(a.input,a.out,a.arm,a.seed,a.pitch,a.backend)
