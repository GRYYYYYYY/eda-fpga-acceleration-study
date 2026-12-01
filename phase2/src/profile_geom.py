"""Instrument the executable certified transaction; independently check each epoch."""
from collections import Counter
from pathlib import Path
from time import perf_counter_ns as tick
import sys,json
import engine,geometry
from geometry import edit,logical,oracle
from index import Index
stats=Counter()
def wrap(obj,attr,label):
    native=getattr(obj,attr)
    def timed(*a,**kw):
        t=tick();result=native(*a,**kw);stats[label+'_ns']+=tick()-t;stats[label+'_calls']+=1
        return result
    setattr(obj,attr,timed)
for attr in ['query','add','remove','commit']:wrap(Index,attr,'index_'+attr)
wrap(engine,'merge','merge')
def detailed(regions,cut_only=False):
    met,via=regions;out=set()
    jobs=[]
    if not cut_only:jobs=[('width'+str(geometry.WIDTH),lambda:met.width_check(geometry.WIDTH)),
                          ('space'+str(geometry.SPACE),lambda:met.space_check(geometry.SPACE))]
    if not geometry.NANGATE:jobs.append(('enclose30',lambda:met.enclosing_check(via,30)))
    for label,fn in jobs:
        t=tick();pairs=fn();stats['evaluated_markers']+=pairs.size();stats['native_distance_ns']+=tick()-t
        t=tick()
        for pair in pairs.each():
            a,b=geometry.edge(pair.first),geometry.edge(pair.second)
            out.add((label,a,b) if label=='enclose30' or a<=b else (label,b,a))
        stats['canonicalize_ns']+=tick()-t
    t=tick();uncovered=(via-met).merged();stats['uncovered_polys']+=uncovered.size();stats['native_boolean_ns']+=tick()-t
    t=tick()
    for p in uncovered.each():out.add(('uncovered',*geometry.polygon_key(p)))
    stats['canonicalize_ns']+=tick()-t
    return out
engine.markers=detailed
def main(f,out):
    cfg=json.loads(f.read_text())
    e=engine.Engine(cfg,'certified',1);base=oracle(cfg,[])
    with out.open('x') as log:
        for i,(label,ops) in enumerate(cfg['transactions']):
            inverse=edit(logical(cfg),ops)
            for rb,changes in enumerate([ops,inverse]):
                stats.clear();t=tick();_,b,r=e.transaction(changes);end=tick()
                assert e.keys==(base if rb else oracle(cfg,ops))
                print(json.dumps(dict(stats,wall_ns=end-t,index=i,rollback=rb,born=len(b),retired=len(r))),file=log,flush=True)
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
