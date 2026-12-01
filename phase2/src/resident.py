"""Persistent process-per-rule CPU comparator; each worker receives logical edit messages."""
from multiprocessing import get_context
from time import perf_counter_ns as clock
import resource
import geometry
from engine import Engine
def worker(conn,cfg,rule):
    geometry.RULE_FILTER={rule}
    e=Engine(cfg,'delta',1)
    conn.send((e.keys,len(e.raw)))
    while True:
        ops=conn.recv()
        if ops is None: break
        row,born,retired=e.transaction(ops)
        conn.send((born,retired,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    conn.close()
class Shards:
    def __init__(self,cfg):
        self.pairs=[];self.keys=set()
        ctx=get_context('fork')
        for rule in ['width','spacing','cut']:
            parent,child=ctx.Pipe()
            p=ctx.Process(target=worker,args=(child,cfg,rule));p.start();child.close()
            self.pairs.append((p,parent))
        for p,c in self.pairs:
            keys,self.n=c.recv();self.keys.update(keys)
    def transaction(self,ops):
        start=clock()
        for _,c in self.pairs:c.send(ops)
        born=set();retired=set();rss=0
        for _,c in self.pairs:
            b,r,v=c.recv();born.update(b);retired.update(r);rss+=v
        self.keys.difference_update(retired);self.keys.update(born)
        return dict(total_ns=clock()-start,sum_worker_highwater_kib=rss),born,retired
    def close(self):
        for p,c in self.pairs:c.send(None);c.close()
        for p,_ in self.pairs:p.join();assert p.exitcode==0
