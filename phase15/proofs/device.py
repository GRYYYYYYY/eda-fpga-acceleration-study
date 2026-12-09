"""Check the complete sparse RR edge stream against a separate native unmasked export."""
import hashlib,gzip,json,re,sys,os
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET
P=Path(__file__).resolve().parents[1]
def main():
    base=gzip.decompress((P/'architectures/native/base.xml.gz').read_bytes())
    sparse=gzip.decompress((P/'architectures/large.xml.gz').read_bytes())
    assert base.split(b'<rr_edges>')[0]==sparse.split(b'<rr_edges>')[0]
    assert base.split(b'</rr_edges>')[1]==sparse.split(b'</rr_edges>')[1]
    root=ET.fromstring(base.split(b'<rr_edges>')[0]+b'</rr_graph>')
    grid={(int(loc.get('x')),int(loc.get('y')),int(loc.get('layer'))):int(loc.get('block_type_id')) for loc in root.findall('grid/grid_loc')}
    clb=root.find("block_types/block_type[@name='clb']");clbid=int(clb.get('id'))
    lanes={int(pin.get('ptc')):int(m[1]) for pin in clb.findall('pin_class/pin') if (m:=re.fullmatch(r'clb.O\[(\d+)\]',pin.text))}
    src={}
    for n in root.findall('rr_nodes/node'):
        p=n.find('loc');xy=(int(p.get('xlow')),int(p.get('ylow')),int(p.get('layer','0')))
        src[int(n.get('id'))]=(n.get('type'),xy,int(p.get('ptc')))
    def edges(data):
        import io
        body=data.split(b'<rr_edges>',1)[1].split(b'</rr_edges>',1)[0]
        for _,e in ET.iterparse(io.BytesIO(b'<rr_edges>'+body+b'</rr_edges>'),events=('end',)):
            if e.tag=='edge':
                yield (int(e.get('src_node')),int(e.get('sink_node')),int(e.get('switch_id')));e.clear()
    out=edges(sparse);counts=Counter();sites={};mask={0,1,2,3,4,5,10,11,12,13,14,15}
    for edge in edges(base):
        a,b,_=edge;kind,xyz,ptc=src[a];end,dst,_=src[b]
        if xyz[2]!=dst[2]:
            if end=='IPIN':counts['removed_remote_ipin']+=1;continue
            assert kind=='OPIN'
            if grid[xyz]==clbid:
                lane=lanes[ptc]
                if lane not in mask:counts['removed_hidden_opin']+=1;continue
                sites.setdefault(xyz,set()).add(lane)
        assert next(out)==edge;counts['matched_directed_switch_edges']+=1
    assert next(out,None) is None and len(sites)==648 and all(s==mask for s in sites.values())
    result=dict(counts=counts,rr_nodes=len(src),clbs=len(sites),base=hashlib.sha256(base).hexdigest(),sparse=hashlib.sha256(sparse).hexdigest())
    print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()

