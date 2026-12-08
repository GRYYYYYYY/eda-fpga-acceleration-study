"""Compare corresponding physical RR resources and directed edges for the paired control."""
import hashlib,json
import gzip
from pathlib import Path
import subprocess,tempfile
import xml.etree.ElementTree as ET
from native import P,DEFAULT,BENCH,FULL

def load(path):
    nodes={}
    switches={}
    edges=[set(),set()]
    for _,e in ET.iterparse(path,events=['end']):
        if e.tag=='switch' and e.get('id') is not None:
            switches[int(e.get('id'))]=e.get('name')
        if e.tag=='node':
            loc=e.find('loc')
            nodes[int(e.get('id'))]=(e.get('type'),int(loc.get('layer')),tuple(sorted(loc.attrib.items())),e.get('direction'),e.get('capacity'))
            e.clear()
        if e.tag=='edge':
            a,b,sw=map(int,(e.get('src_node'),e.get('sink_node'),e.get('switch_id')))
            edges[int(nodes[a][1]!=nodes[b][1])].add((a,b,switches[sw]))
            e.clear()
    return nodes,edges
with tempfile.TemporaryDirectory() as tmp:
    tmp=Path(tmp)
    stock=tmp/'stock.xml'
    stock.write_bytes(gzip.decompress((P/'results/rr-alu4-stock.xml.gz').read_bytes()))
    args=[str(DEFAULT),str(FULL),str(BENCH/'alu4.blif'),'--num_workers','1','--route_chan_width','300','--seed','7','--target_ext_pin_util','clb:1.0,1.0','--write_rr_graph','full.xml']
    with (tmp/'native.log').open('wb') as log:
        subprocess.run(args,cwd=tmp,stdout=log,stderr=subprocess.STDOUT,check=True)
    (P/'logs/mask-diff.log.gz').write_bytes(gzip.compress((tmp/'native.log').read_bytes(),mtime=0))
    a,ea=load(stock);b,eb=load(tmp/'full.xml')
    assert a==b
    result=dict(same_nodes=len(a),argv=args)
    for key,x,y in zip(('same_layer','cross_layer'),ea,eb):
        result[key]=dict(common=len(x&y),stock_only=len(x-y),full_only=len(y-x))
    print(json.dumps(result,indent=2))
