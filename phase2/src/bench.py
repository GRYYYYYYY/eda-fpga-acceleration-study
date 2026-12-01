import argparse,hashlib,json,os,resource,sys
from pathlib import Path
from time import perf_counter_ns as clock
from geometry import oracle,edit,logical
from engine import Engine
def digest(values):
    return hashlib.sha256('\n'.join(map(repr,sorted(values))).encode()).hexdigest()
def run(cfg,arm,threads,log):
    start=clock()
    base=oracle(cfg,[])
    init=clock()
    eng=Engine(cfg,arm,threads)
    init_ns=clock()-init
    cold=clock()-start
    assert eng.keys==base
    print(json.dumps(dict(cold_ns=init_ns,cold_with_oracle_ns=cold,markers=len(base),objects=len(eng.raw),digest=digest(base))),file=log,flush=True)
    for j,(label,forward) in enumerate(cfg['transactions']):
        inverse=edit(logical(cfg),forward)
        prev=base
        for backwards,ops in enumerate([forward,inverse]):
            full=oracle(cfg,forward+inverse if backwards else forward)
            t0=clock()
            row,born,retired=eng.transaction(ops)
            elapsed=clock()-t0
            exact=(eng.keys==full and born==full-prev and retired==prev-full and (not backwards or full==base))
            row.update(index=j,label=label,rollback=backwards,born=len(born),retired=len(retired),equal=exact,
                       wall_ns=elapsed,rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,digest=digest(full),
                       missing=len(full-eng.keys),extra=len(eng.keys-full))
            print(json.dumps(row),file=log,flush=True)
            if not exact: raise AssertionError((j,label,backwards,list(full-eng.keys)[:2],list(eng.keys-full)[:2]))
            prev=full
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('fixture',type=Path);p.add_argument('arm');p.add_argument('threads',type=int);p.add_argument('out',type=Path)
    a=p.parse_args()
    cfg=json.loads(a.fixture.read_text())
    with a.out.open('x') as log: run(cfg,a.arm,a.threads,log)
