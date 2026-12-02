"""Independent layout reconstruction after every prefix and reverse-prefix edit."""
from bench import apply,digest
from model import Model,clean
import random,gzip,json,sys
from pathlib import Path
cfg=json.loads(Path(sys.argv[1]).read_text());raw=cfg['rectangles'].copy()
seq=[t for t in cfg['transactions'] if t[0]=='native-net'];random.Random(907).shuffle(seq)
es=[Model(raw,140,a) for a in ('dependency','frontier')];hist=[];prev=clean(raw,140)
with gzip.open(sys.argv[2],'xt') as f:
    def step(ops,tag):
        global prev
        apply(raw,ops);want=clean(raw,140)
        for e in es:
            st,b,r=e.transaction(ops)
            ok=e.keys==want and b==want-prev and r==prev-want
            print(json.dumps(dict(step=tag,arm=e.arm,hash=digest(want),equal=ok,born=len(b),retired=len(r),fallback=st['fallback'])),file=f)
            assert ok
        prev=want
    for j,(_,nets,ops) in enumerate(seq):
        hist.append([(k,raw.get(k)) for k,v in reversed(ops)]);step(ops,j)
    for j,ops in enumerate(reversed(hist)):step(ops,-1-j)
    assert raw==cfg['rectangles'] and prev==clean(raw,140)
