"""Supplementary shared-master transaction latency including occurrence expansion."""
import gzip,json,sys
from pathlib import Path
from time import perf_counter_ns as clock
from service import Service
from model import k
from native import g
from bench import digest

def rectangle(b):return ['met1',str(k.Polygon(k.Box(*b)))]
with gzip.open(sys.argv[1],'xt') as f:
    g.NANGATE=True;g.TECH_ONLY=False;g.ASAP=False;g.WIDTH=g.SPACE=140
    for fan in (1,8,64,256):
        cfg={'instances':{},'masters':{'cell':{'p':rectangle([0,0,600,180])}},'routes':{}}
        for i in range(fan):
            x=2000*i;cfg['instances'][str(i)]=['cell',4 if i%2 else 0,x,0]
            cfg['routes'][str(i)]=rectangle([x,250,x+600,410] if i%2==0 else [x,-410,x+600,-250])
        initial=g.oracle(cfg,[])
        for arm in ('dependency','frontier'):
            flat=g.Flat(cfg);e=Service({k:str(v[1]) for k,v in flat.all().items()},140,arm)
            def names(ms):return {(('width140' if m[0]==1 else 'space140'),m[1:5],m[5:9]) for m in ms}
            assert names(e.keys)==initial
            for n in range(32):
                ops=[['master','cell','p',rectangle([0,0,600-n,75+n])]]
                undo=g.edit(g.logical(cfg),ops);prev=initial
                for inv,command in enumerate([ops,undo]):
                    payload=json.dumps(command);t=clock()
                    ed=flat.updates(json.loads(payload))
                    st,b,r=e.transaction([(key,str(v[1]) if v else None) for key,v in ed.items()])
                    wall=clock()-t;expected=g.oracle(cfg,ops+undo if inv else ops)
                    ok=names(e.keys)==expected and names(b)==expected-prev and names(r)==prev-expected
                    print(json.dumps(dict(fanout=fan,index=n,inverse=inv,arm=arm,actual=len(ed),wall_ns=wall,
                          equal=ok,hash=digest(expected),born=len(b),retired=len(r),fallback=st['fallback'])),file=f)
                    assert ok;prev=expected
