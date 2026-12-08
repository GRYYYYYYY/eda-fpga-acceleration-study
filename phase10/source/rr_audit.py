"""Count every directed inter-layer edge and CLB class edge in a native RR export."""
import argparse
from collections import Counter,defaultdict
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET


def audit(path):
    nodes={}
    types={}
    grid={}
    crossings=Counter()
    cross=defaultdict(set)
    local=defaultdict(set)
    classes=defaultdict(set)
    edges=0
    for _,e in ET.iterparse(path,events=['end']):
        if e.tag=='block_type':
            types[e.get('id')]=e.get('name')
        elif e.tag=='grid_loc':
            k=tuple(int(e.get(i)) for i in ('x','y','layer'))
            grid[k]=types[e.get('block_type_id')]
        elif e.tag=='node':
            p=e.find('loc')
            xyz=tuple(int(p.get(i)) for i in ('xlow','ylow','layer'))
            nodes[int(e.get('id'))]=(e.get('type'),xyz,int(p.get('ptc')))
            e.clear()
        elif e.tag=='edge':
            a,x,p=nodes[int(e.get('src_node'))]
            b,y,q=nodes[int(e.get('sink_node'))]
            edges+=1
            if x[2]!=y[2]:
                crossings[a+'->'+b]+=1
            if grid[x]=='clb':
                if (a,b)==('SOURCE','OPIN'):
                    assert p==4 and x==y
                    classes[x].add(q-40)
                if a=='OPIN' and b in ('CHANX','CHANY'):
                    (cross if x[2]!=y[2] else local)[x].add(p-40)
            e.clear()
    sites=[xyz for xyz,t in grid.items() if t=='clb']
    summarize=lambda mapping:dict(Counter(','.join(map(str,sorted(mapping[x]))) for x in sites))
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),nodes=len(nodes),edges=edges,
                interlayer=crossings,clb_sites=len(sites),clb_source_pins=summarize(classes),
                clb_direct_cross=summarize(cross),clb_same_layer=summarize(local))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('xml',type=Path)
    args=p.parse_args()
    print(json.dumps(audit(args.xml),indent=2))
