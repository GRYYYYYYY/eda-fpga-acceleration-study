"""CPU competitors on the exact independent forward/inverse stream used by the transport model."""
import json,sys
from pathlib import Path
from time import perf_counter_ns as clock
from engine import Engine
from resident import Shards
from geometry import edit,logical,oracle
fixture,arm,dest=Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3])
cfg=json.loads(fixture.read_text())
e=Shards(cfg) if arm=='shards' else Engine(cfg,arm,1)
base=oracle(cfg,[])
with dest.open('x') as f:
    for i,(_,ops) in enumerate(cfg['transactions']):
        inv=edit(logical(cfg),ops);previous=base
        for rb,changes in enumerate([ops,inv]):
            t=clock();row,b,r=e.transaction(changes);elapsed=clock()-t
            expected=base if rb else oracle(cfg,ops)
            assert e.keys==expected and b==expected-previous and r==previous-expected
            print(json.dumps(dict(index=i,rollback=rb,wall_ns=elapsed,equal=True)),file=f,flush=True)
            previous=expected
if arm=='shards':e.close()
