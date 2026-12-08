"""Derive paired access graphs by deleting only selected inter-layer switch edges."""
from collections import Counter,defaultdict
import argparse,gzip,hashlib,json,re
import xml.etree.ElementTree as ET
from native import CACHE,P,read
def inventory(raw):
    root=ET.fromstring(raw)
    labels={int(t.get('id')):{int(p.get('ptc')):p.text for p in t.findall('pin_class/pin')} for t in root.findall('block_types/block_type')}
    grid={(int(p.get('x')),int(p.get('y')),int(p.get('layer'))):int(p.get('block_type_id')) for p in root.findall('grid/grid_loc')}
    nodes={}
    for n in root.find('rr_nodes'):
        l=n.find('loc'); xyz=tuple(int(l.get(k)) for k in ('xlow','ylow','layer'))
        kind=n.get('type')
        label=labels[grid[xyz]].get(int(l.get('ptc'))) if kind in ('OPIN','IPIN') else None
        nodes[int(n.get('id'))]=(kind,xyz,label)
    return nodes,root
def make(tag,arms):
    file=next((P/'results/native').glob(tag+'-*-export/base.xml.gz'))
    raw=read(file);nodes,root=inventory(raw)
    edges=list(root.find('rr_edges'))
    block=next(t for t in root.find('block_types') if t.get('name')=='clb')
    width=len([p for p in block.findall('pin_class/pin') if '.O[' in p.text])
    owners=width//2 if tag=='frac' else width
    sparse=set(range(owners*3//5)) if tag=='frac' else set(range(owners//2))
    if tag=='frac':sparse|={i+owners for i in sparse}
    distributed=set(range(owners))|set(range(owners,owners+len(sparse)-owners)) if tag=='frac' else set(range(0,width,2))
    CACHE.mkdir(exist_ok=True,parents=True)
    for arm in arms:
        keep=(set(range(width)) if arm=='direct' else distributed if arm=='spread' else sparse)
        if arm=='profile':
            keep=set(json.loads((P/'architectures/profile-training.json').read_text())['mask'])
        hist=Counter(); access=defaultdict(set); remove=set()
        for e in edges:
            a,b=int(e.get('src_node')),int(e.get('sink_node'))
            ak,xyz,label=nodes[a];bk,uvw,_=nodes[b]
            if xyz[2]==uvw[2]:continue
            if bk=='IPIN':take=arm=='sink'
            elif ak=='OPIN':
                match=re.fullmatch(r'clb.O\[(\d+)\]',label)
                take=not match or int(match[1]) in keep
                if match and take:access[xyz].add(int(match[1]))
            else:raise ValueError('unqualified crossing '+ak+' '+bk)
            if take:hist[(ak,bk)]+=1
            else:remove.add((a,b,int(e.get('switch_id'))))
        assert all(s==keep for s in access.values()) and len(access)==200
        def filt(m):
            attr=dict(re.findall(rb'(\w+)="(\d+)"',m[0]))
            triple=tuple(int(attr[k]) for k in (b'src_node',b'sink_node',b'switch_id'))
            return b'' if triple in remove else m[0]
        revised=re.sub(rb'<edge\s[^>]+>(?:</edge>)?',filt,raw)
        assert len(re.findall(rb'<edge\s',raw))-len(re.findall(rb'<edge\s',revised))==len(remove)
        (CACHE/(tag+'-'+arm+'.xml')).write_bytes(revised)
        rec=dict(tag=tag,arm=arm,sites=len(access),mask=sorted(keep),base_sha256=hashlib.sha256(raw).hexdigest(),
                 sha256=hashlib.sha256(revised).hexdigest(),base_edges=len(edges),deleted=len(remove),crossing={a+'->'+b:n for (a,b),n in hist.items()})
        (P/'architectures'/(tag+'-'+arm+'.json')).write_text(json.dumps(rec,indent=2)+'\n')
        print(tag,arm,rec['crossing'],flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('tag');p.add_argument('arms',nargs='+');a=p.parse_args();make(a.tag,a.arms)
