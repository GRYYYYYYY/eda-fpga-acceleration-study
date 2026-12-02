import gzip,json,sys,random
from pathlib import Path
from time import perf_counter_ns as clock
from model import P3
from engines import Boundary,Closure,Fixed,Rejoin,Full
from oracle import digest
from coverage import load_cases,Coverage,oracle
from cut_baseline import Cached

def run(src,dest,mode,seed):
    cfg=json.loads(src.read_text());base={k:tuple(b) for k,b in cfg['rectangles'].items()}
    if mode.startswith('cut'):
        base,cuts,tx=load_cases(src);ctor=Cached if mode=='cut-cached' else Coverage
        t=clock();e=ctor(base,cuts);cold=clock()-t
    else:
        tx=[(kind,ops) for kind,names,ops in cfg['transactions']]
        t=clock();e={'axis-boundary':Boundary,'axis-closure':Closure,'axis-fixed':Fixed,'axis-rejoin':Rejoin,'axis-full':Full}[mode](base,140);cold=clock()-t
    ids=list(range(len(tx)));random.Random(seed).shuffle(ids)
    initial=e.keys.copy()
    with gzip.open(dest,'xt') as f:
        def line(v):print(json.dumps(v,separators=(',',':')),file=f)
        line(dict(cold_ns=cold,initial=digest(initial),arm=mode))
        for j in ids:
            kind,ops=tx[j]
            if mode.startswith('cut'):
                undo=[(l,k,(base if l=='m' else cuts).get(k)) for l,k,v in reversed(ops)]
            else:undo=[(k,base.get(k)) for k,v in reversed(ops)]
            for inv,edits in enumerate([ops,undo]):
                # cut identifiers include tuples, serialize the value edits for both variants
                if mode.startswith('cut'):
                    payload=json.dumps([(l,k,v) for l,k,v in edits])
                    t=clock();cmd=[(l,(k[0],tuple(k[1]),k[2]) if l=='c' else k,tuple(v) if v else None) for l,k,v in json.loads(payload)]
                    b,r,*_=e.transaction(cmd)
                else:
                    payload=json.dumps(edits);t=clock();_,b,r=e.transaction(json.loads(payload))
                wall=clock()-t
                line(dict(index=j,inverse=inv,kind=kind,wall_ns=wall,born=len(b),retired=len(r),
                          bh=digest(b),rh=digest(r),hash=digest(e.keys),rollback=not inv or e.keys==initial))
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],int(sys.argv[4]))
