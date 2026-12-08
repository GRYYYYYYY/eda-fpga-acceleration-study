"""Join each successfully routed physical output and input back to the final packed arcs."""
import gzip
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'oracle'))
from inputs import P,design,original,STOCK,FULL
from check import verify,config_bits
from route_trees import read_trees


def validate(folder):
    meta=json.loads((folder/'receipt.json').read_text())
    if not meta['route_success']:
        return {}
    case=meta['case']
    variant=meta['variant']
    rows,_,loc,_,_=design(case)
    circuit=case.split('-')[0]
    get=lambda ext:gzip.decompress((folder/(circuit+'.'+ext+'.gz')).read_bytes())
    route=re.sub(rb'^Net \d+ \([^\n]+\): global net connecting:\n(?:\n|Block [^\n]+\n)*',b'',get('route'),flags=re.M)
    trees=read_trees(route)
    byloc={xyz[:3]:name for name,xyz in loc.items() if name in rows}
    pin_nets={}
    for n,tree in trees.items():
        for node,*_ in tree:
            if node.xyz in byloc and node.kind in ('IPIN','OPIN'):
                p=node.label.split('.')[-1]
                prev=pin_nets.setdefault((byloc[node.xyz],':'+p),n)
                assert prev==n
    stats=dict(input_pins=0,input_disagreements=0,output_pins=0,output_disagreements=0,
               clbs=0,failures=[])
    for b in ET.fromstring(get('net.post_routing')).findall('block'):
        name=b.get('name')
        if name not in rows:
            continue
        stats['clbs']+=1
        i=rows[name][1]
        try:
            w=original(b)
            w['init']=config_bits(i,w)
            verify(i,w,FULL if 'full' in variant else STOCK)
        except (AssertionError,ValueError,KeyError) as exc:
            stats['failures'].append([name,str(exc)])
        for (owner,pin),n in pin_nets.items():
            if owner==name:
                out=pin.startswith(':O')
                stats['output_pins' if out else 'input_pins']+=1
                stats['output_disagreements' if out else 'input_disagreements']+=w['opins' if out else 'banks'].get(pin)!=n
    return stats

if __name__=='__main__':
    report={p.parent.name:validate(p.parent) for p in sorted((P/'results/integration').glob('*/receipt.json'))}
    (P/'results/physical-route-check.json').write_text(json.dumps(report,indent=2)+'\n')
    for k,s in report.items():
        if s:
            print(k,s['input_disagreements'],s['output_disagreements'],len(s['failures']))
