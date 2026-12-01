import argparse,gzip,json,random,resource,sys,os
from multiprocessing import get_context
from pathlib import Path
from time import perf_counter_ns as clock
from engines import ARMS, Rejoin, Grid, nearby
from oracle import digest
from patch import Tight
ARMS["tight"]=Tight

def shard(conn,data,d,axis,cpu):
    os.sched_setaffinity(0,{cpu})
    e=Rejoin.__new__(Rejoin);e.axes=(axis,);e.__init__(data,d)
    conn.send(e.keys)
    while True:
        ops=conn.recv()
        if ops is None: break
        conn.send(e.transaction(ops))
    conn.close()

class Sharded:
    def __init__(self,data,d):
        cpus=sorted(os.sched_getaffinity(0))
        self.children=[];self.keys=set()
        ctx=get_context('fork')
        for axis in (0,1):
            a,b=ctx.Pipe()
            p=ctx.Process(target=shard,args=(b,data,d,axis,cpus[-2+axis]));p.start();b.close()
            self.children.append((a,p))
        for a,p in self.children:self.keys.update(a.recv())
    def transaction(self,ops,trace=False):
        t=clock()
        for a,p in self.children:a.send(ops)
        results=[a.recv() for a,p in self.children]
        b=set().union(*(v[1] for v in results));r=set().union(*(v[2] for v in results))
        self.keys.difference_update(r);self.keys.update(b)
        row={k:sum(v[0][k] for v in results) for k in ('visited_edges','visited_components','candidate_pairs','exact_evaluations','query_ns','geometry_ns','boundary_ns','commit_ns','mutation_ns','initial','expanded','convert_ns')}
        row.update(reason='two persistent axis workers',fallback=None,descriptor=None,ipc_wall_ns=clock()-t)
        return row,b,r
    def close(self):
        for c,p in self.children:c.send(None);c.close();p.join();assert p.exitcode==0

def replay(fixture,out,seed,arms,trace=False):
    cfg=json.loads(fixture.read_text());d=cfg['distance']
    data={k:tuple(v) for k,v in cfg['rectangles'].items()}
    ids=list(range(len(cfg['transactions'])));random.Random(seed).shuffle(ids)
    idx=Grid(data)
    trials=[]
    for j in ids:
        kind,nets,ops=cfg['transactions'][j]
        boxes=[box for key,val in ops for box in (data.get(key),val) if box]
        local=set().union(*(idx.query(nearby(box,2*d)) for box in boxes))
        trials.append((j,kind,len(local),json.dumps(ops),json.dumps([[k,data.get(k)] for k,v in reversed(ops)])))
    order=arms[:];random.Random(seed+99).shuffle(order)
    for arm in order:
        start=clock();e=(Sharded if arm=='shards' else ARMS[arm])(data,d);cold=clock()-start
        with gzip.open(out/f'{arm}-{seed}.jsonl.gz','xt') as f:
            def write(row):print(json.dumps(row,separators=(',',':')),file=f)
            write(dict(cold_ns=cold,hash=digest(e.keys),objects=len(data),seed=seed,arm=arm,
                       cores=sorted(os.sched_getaffinity(0)),markers=len(e.keys),rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
            for j,kind,local,forward,undo in trials:
                for inverse,command in enumerate((forward,undo)):
                    start=clock();ops=json.loads(command);convert=clock()
                    detail,b,r=e.transaction(ops,trace)
                    wall=clock()-start
                    detail.update(index=j,inverse=inverse,kind=kind,density_count=local,wall_ns=wall,
                                  decode_ns=convert-start,input_bytes=len(command),born=sorted(b),retired=sorted(r),hash=digest(e.keys))
                    write(detail)
        if arm=='shards':e.close()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('fixture',type=Path);p.add_argument('output',type=Path)
    p.add_argument('seeds');p.add_argument('arms');p.add_argument('--trace',action='store_true')
    a=p.parse_args();a.output.mkdir()
    for seed in a.seeds.split(','):replay(a.fixture,a.output,int(seed),a.arms.split(','),a.trace)
