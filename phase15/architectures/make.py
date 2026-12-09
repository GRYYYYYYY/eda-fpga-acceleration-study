"""Apply the original physical N10 direct-source edge rule on the larger native grid."""
import gzip,hashlib,json,re,sys
from pathlib import Path
P=Path(__file__).resolve().parents[1];sys.path.insert(0,str(P.parent/'phase11/source'))
from rr import inventory
from collections import defaultdict,Counter
d=Path(sys.argv[1]);raw=(d/'base.xml').read_bytes();nodes,root=inventory(raw)
keep={0,1,2,3,4,5,10,11,12,13,14,15};sites=defaultdict(set);cross=Counter();drops=0
def filter_edge(m):
    global drops
    attrs=dict(re.findall(rb'(\w+)="(\d+)"',m[0]))
    a,b=int(attrs[b'src_node']),int(attrs[b'sink_node'])
    sk,xyz,label=nodes[a];dk,end,_=nodes[b]
    if xyz[2]!=end[2]:
        assert dk=='IPIN' or sk=='OPIN'
        match=re.fullmatch(r'clb.O\[(\d+)\]',label or '')
        if dk=='IPIN' or match and int(match[1]) not in keep:drops+=1;return b''
        if match:sites[xyz].add(int(match[1]))
        cross[sk+'->'+dk]+=1
    return m[0]
out=re.sub(rb'<edge\s[^>]+>(?:</edge>)?',filter_edge,raw)
assert len(sites)==648 and all(v==keep for v in sites.values())
(d/'large.xml').write_bytes(out)
(P/'architectures/large.xml.gz').write_bytes(gzip.compress(out,compresslevel=5,mtime=0))
(P/'architectures/large.json').write_text(json.dumps(dict(sha=hashlib.sha256(out).hexdigest(),base=hashlib.sha256(raw).hexdigest(),sites=len(sites),crossings=cross,removed=drops,mask=sorted(keep)),indent=2))
