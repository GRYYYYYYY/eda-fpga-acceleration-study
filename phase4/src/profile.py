"""Isolated CPU sensitivity on the Phase 3 training design; optional Callgrind controls."""
import ctypes,gzip,json,os,random,sys,platform,resource
from pathlib import Path
from time import perf_counter_ns as clock
from model import Model
src,out,arm,backend,pitch=sys.argv[1:6];cfg=json.loads(Path(src).read_text())
data=cfg['rectangles'];ids=list(range(len(cfg['transactions'])));random.Random(1).shuffle(ids)
t=clock();e=Model(data,140,arm,int(pitch),backend);cold=clock()-t
control=ctypes.CDLL(sys.argv[6]) if len(sys.argv)>6 else None
with gzip.open(out,'xt') as f:
    print(json.dumps(dict(cold_ns=cold,rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)),file=f)
    for j in ids[:80 if control else len(ids)]:
        kind,n,ops=cfg['transactions'][j]
        for inv,edits in enumerate((ops,[(k,data.get(k)) for k,v in reversed(ops)])):
            cmd=json.dumps(edits)
            if control:control.start()
            t=clock();st,b,r=e.transaction(json.loads(cmd));wall=clock()-t
            if control:control.stop()
            print(json.dumps(dict(index=j,inverse=inv,wall_ns=wall,born=len(b),retired=len(r),stats=st)),file=f)
