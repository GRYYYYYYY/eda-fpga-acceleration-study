"""Hold every sparse RR node, switch and old edge fixed in the native full-access control."""
from collections import defaultdict
from pathlib import Path
import gzip,hashlib,json,re,subprocess,tempfile,time
import xml.etree.ElementTree as ET
from native import P,DEFAULT,BENCH

def ids(graph):
    nodes={}
    clb=next(t.get('id') for t in graph.findall('./block_types/block_type') if t.get('name')=='clb')
    sites={(p.get('x'),p.get('y'),p.get('layer')) for p in graph.findall('./grid/grid_loc') if p.get('block_type_id')==clb}
    for n in graph.findall('./rr_nodes/node'):
        l=n.find('loc')
        nodes[n.get('id')]=(n.get('type'),int(l.get('ptc')),l.get('layer'),(l.get('xlow'),l.get('ylow'),l.get('layer')) in sites)
    return nodes

def extend(stock,full,saved):
    s=ET.parse(stock);f=ET.parse(full)
    fixed=s.getroot();candidate=f.getroot()
    for key in ('channels','switches','segments','block_types','grid','rr_nodes'):
        assert ET.tostring(fixed.find(key))==ET.tostring(candidate.find(key)),key
    nodes=ids(fixed)
    extra=[]
    per_site=defaultdict(set)
    for edge in candidate.findall('./rr_edges/edge'):
        a=edge.get('src_node');b=edge.get('sink_node')
        kind,ptc,z,isclb=nodes[a]
        if isclb and kind=='OPIN' and ptc-40 in {6,7,8,9,16,17,18,19} and z!=nodes[b][2]:
            assert nodes[b][0] in ('CHANX','CHANY')
            extra.append(edge)
    before={tuple(e.attrib.items()) for e in fixed.find('rr_edges')}
    added={tuple(e.attrib.items()) for e in extra}
    assert added and before.isdisjoint(added) and len(extra)==len(added)
    # Preserve original XML byte representation of all existing data. Record only added lines.
    addition=b''.join(ET.tostring(e,encoding='utf-8') for e in extra)
    raw=stock.read_bytes()
    assert raw.count(b'</rr_edges>')==1
    saved.write_bytes(raw.replace(b'</rr_edges>',addition+b'</rr_edges>'))
    return addition,len(before),len(added)

def run(case):
    circuit=case.split('-')[0]
    out=P/'results/paired-rr'/case
    out.mkdir(parents=True)
    seed=case.split('-s')[-1]
    report={}
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        for tag in ('stock','full'):
            d=tmp/tag;d.mkdir()
            archived=P/'results/integration'/(case+'-'+tag+'-bound')
            for name in ['device.xml',circuit+'.net',circuit+'.place']:
                (d/name).write_bytes(gzip.decompress((archived/(name+'.gz')).read_bytes()))
            cmd=[str(DEFAULT),'device.xml',str(BENCH/(circuit+'.blif')),'--route','--analysis','--seed',seed,'--num_workers','1','--route_chan_width','300']
            with (out/(tag+'-export.log')).open('wb') as log:
                subprocess.run(['timeout','300',*cmd,'--write_rr_graph','rr.xml'],cwd=d,stdout=log,stderr=subprocess.STDOUT)
        delta,old,count=extend(tmp/'stock/rr.xml',tmp/'full/rr.xml',tmp/'full/matched.xml')
        (out/'added-edges.xmlfrag.gz').write_bytes(gzip.compress(delta,mtime=0))
        report.update(unchanged_edges=old,added_crossing_edges=count,changed_original_edges=0)
        for tag in ('stock','full'):
            d=tmp/tag
            graph=d/('rr.xml' if tag=='stock' else 'matched.xml')
            cmd=[str(DEFAULT),'device.xml',str(BENCH/(circuit+'.blif')),'--route','--analysis','--seed',seed,'--num_workers','1','--route_chan_width','300','--read_rr_graph',graph.name]
            t=time.monotonic()
            with (out/(tag+'-read.log')).open('wb') as log:
                result=subprocess.run(['timeout','300',*cmd],cwd=d,stdout=log,stderr=subprocess.STDOUT)
            log=(out/(tag+'-read.log')).read_text()
            report[tag]=dict(argv=cmd,exit=result.returncode,seconds=time.monotonic()-t,graph_sha256=hashlib.sha256(graph.read_bytes()).hexdigest(),
                             routed='Completed routing consistency check successfully.' in log and result.returncode==0)
            if tag=='stock':
                (out/'base-rr.xml.gz').write_bytes(gzip.compress(graph.read_bytes(),compresslevel=4,mtime=0))
            for ext in ['route','net.post_routing','net','place']:
                path=d/(circuit+'.'+ext)
                if path.exists():
                    (out/(tag+'.'+ext+'.gz')).write_bytes(gzip.compress(path.read_bytes(),mtime=0))
    for path in out.glob('*.log'):
        (out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes(),mtime=0));path.unlink()
    (out/'receipt.json').write_text(json.dumps(report,indent=2)+'\n')
    print(case,report,flush=True)
    assert report['full']['routed'] and not report['stock']['routed']

if __name__=='__main__':
    for case in ('alu4-dense-s7','apex4-s7'):
        run(case)
