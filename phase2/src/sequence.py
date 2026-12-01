"""Cumulative transactions followed by LIFO rollbacks; on-disk input stays pristine."""
import json,sys,random,resource
from pathlib import Path
from time import perf_counter_ns as clock
from geometry import logical,edit,oracle
from bench import digest
from engine import Engine
from resident import Shards
def main(fixture,arm,seed,out):
    cfg=json.loads(fixture.read_text());state=logical(cfg)
    src=list(enumerate(cfg['transactions']))
    random.Random(seed).shuffle(src)
    e=None
    with out.open('x') as log:
        t0=clock()
        e=Shards(cfg) if arm=='shards' else Engine(cfg,arm,1)
        cold=clock()-t0
        baseline=oracle(cfg,[])
        assert e.keys==baseline
        print(json.dumps(dict(cold_ns=cold,objects=e.n if arm=='shards' else len(e.raw),markers=len(baseline))),file=log,flush=True)
        batch=8
        for pos in range(0,len(src),batch):
            history=[];undo=[];last=baseline
            def execute(ops,j,label,rollback):
                nonlocal last
                t=clock()
                row,b,r=e.transaction(ops)
                wall=clock()-t
                history.extend(ops)
                full=oracle(cfg,history)
                exact=full==e.keys and b==full-last and r==last-full
                print(json.dumps(dict(**row,wall_ns=wall,index=j,label=label,rollback=rollback,equal=exact,
                                      born=len(b),retired=len(r),digest=digest(full),rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)),file=log,flush=True)
                if not exact: raise AssertionError((fixture,j,label,full-e.keys,e.keys-full))
                last=full
            for j,(label,ops) in src[pos:pos+batch]:
                safe=[]
                for kind,key,sub,value in ops:
                    bucket=state[kind][key] if kind=='master' else state[kind]
                    if kind=='route' and key.startswith(('new','add')):key=f'{j}-{key}'
                    if value is not None or (sub if kind=='master' else key) in bucket:
                        safe.append([kind,key,sub,value])
                undo.append((edit(state,safe),j,label))
                execute(safe,j,label,0)
            for ops,j,label in reversed(undo):edit(state,ops);execute(ops,j,label,1)
            assert baseline==last
    if arm=='shards': e.close()
if __name__=='__main__':main(Path(sys.argv[1]),sys.argv[2],int(sys.argv[3]),Path(sys.argv[4]))
