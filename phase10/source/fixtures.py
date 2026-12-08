"""Trace native endpoints and test the exact OPINs selected on minimum examples."""
import gzip
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'oracle'))
from inputs import P,design,original,remote,STOCK,FULL,validate_routes
from check import verify,config_bits
from search import Model

out=[]
for circuit in ('zero','one','pair','multiple'):
    for tag,mask in [('stock',STOCK),('full',FULL)]:
        case=circuit+'-'+tag
        rows,pack,loc,folder,raw=design(case)
        trees=validate_routes(raw('route'),pack,loc)
        post=ET.fromstring(raw('net.post_routing'))
        for name,(b,i) in rows.items():
            pre=original(b)
            after=original(next(x for x in post.findall('block') if x.get('name')==name))
            rec={}
            m=Model(i,mask,relays=False,explicit_pins=True)
            for n in i['sinks']:
                opins=list(trees[n]['pins'])
                assert len(opins)==1
                m.cnf.append([m.var('pin',opins[0],n)])
                rec[n]=dict(driver=pre['atoms'][n][0],packed=pack.outputs[n],routed=opins,
                            post=[p for p,v in after['opins'].items() if v==n],sinks=i['sinks'][n])
            status,w,stats=m.solve(10)
            assert w is not None,(case,status,rec,stats)
            verify(i,w,mask)
            out.append(dict(case=case,cluster=name,xyz=i['xyz'],remote=sorted(remote(i)),nets=rec,
                            physical_binding=status,mask=mask,witness=w,search=stats))
(P/'results/minimal.json.gz').write_bytes(gzip.compress(json.dumps(out,sort_keys=True).encode(),mtime=0))
for r in out:
    print(r['case'],r['remote'],[(n,v['packed'],v['routed']) for n,v in r['nets'].items()])
