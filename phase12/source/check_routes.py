"""Independently join logical packed atoms, final PBs and actual native RR routes."""
import json,sys
from pathlib import Path
from collections import defaultdict
from flow import P,H,CACHE
sys.path.insert(0,str(P/'global_model'));from verify import Inventory
sys.path.insert(0,str(H/'source'));from integration import joined
from domain import cases,Fabric
def main():
    f=Fabric('frac');jobs=defaultdict(list)
    for folder in ['flows','alternative','global','staged/filter','staged/repair','offline/route']:
        for receipt in (P/'results'/folder).glob('*/receipt.json'):
            r=json.loads(receipt.read_text())
            if r['routed']:jobs[r['rr']].append((receipt.parent,r))
    records={};cache={}
    for paths in jobs.values():
        arm=paths[0][1]['arm']
        graph=('p12-positive' if arm in ('joint','positive') else 'frac-'+arm)
        g=Inventory(CACHE/(graph+'.xml'))
        for d,r in paths:
            c=r['circuit'];h=r['hashes']
            key=(r['rr'],*(h[c+'.'+e] for e in ('net','place','route','net.post_routing')))
            if key not in cache:
                bench=P/'benchmarks/pairs.blif' if c=='pairs' else None
                rows=cases('frac',c,r['seed'],d,bench)
                physical=joined('frac',c,r['seed'],d,rows,'sparse' if arm=='sparse' else 'direct',f)
                assert not physical.get('wrong_inputs') and not physical.get('wrong_outputs'),d
                cache[key]=dict(physical=physical,rr=g.route(d/(c+'.route.gz')),clbs=len(rows))
            records[str(d.relative_to(P))]=cache[key]
    (P/'results/route-verification.json').write_text(json.dumps(records,indent=1)+'\n')
    print('validated',len(records),'complete flows;',len(cache),'unique RR/net/place/route/post tuples')
if __name__=='__main__':main()
