"""Reconstruct the edge-only intervention and join its final routed pins to the PB graph."""
import gzip,hashlib,json,re,tempfile,shutil
from pathlib import Path
import xml.etree.ElementTree as ET
from native import P
from paired_rr import ids
from validate_integration import validate
from route_trees import read_trees

out={}
for folder in sorted((P/'results/paired-rr').iterdir()):
    r=json.loads((folder/'receipt.json').read_text())
    netlists=[]
    placements=[]
    for tag in ('stock','full'):
        net=gzip.decompress((folder/(tag+'.net.gz')).read_bytes())
        place=gzip.decompress((folder/(tag+'.place.gz')).read_bytes())
        assert hashlib.sha256(net).hexdigest().encode() in place.splitlines()[0]
        netlists.append(re.sub(rb'architecture_id="SHA256:[0-9a-f]{64}"',b'',net,count=1))
        placements.append(place.splitlines()[1:])
    assert netlists[0]==netlists[1] and placements[0]==placements[1]
    sparse_log=gzip.decompress((folder/'stock-read.log.gz').read_bytes())
    assert r['stock']['exit']!=0 and not r['stock']['routed'] and b'no possible path' in sparse_log
    assert r['full']['exit']==0 and r['full']['routed']
    raw=gzip.decompress((folder/'base-rr.xml.gz').read_bytes())
    added=gzip.decompress((folder/'added-edges.xmlfrag.gz').read_bytes())
    rebuilt=raw.replace(b'</rr_edges>',added+b'</rr_edges>')
    assert hashlib.sha256(raw).hexdigest()==r['stock']['graph_sha256']
    assert hashlib.sha256(rebuilt).hexdigest()==r['full']['graph_sha256']
    root=ET.fromstring(raw);nodes=ids(root)
    old={(e.get('src_node'),e.get('sink_node'),e.get('switch_id')) for e in root.find('rr_edges')}
    sites={}
    for n in root.find('rr_nodes'):
        typ,ptc,z,clb=nodes[n.get('id')]
        if clb and typ=='OPIN':
            l=n.find('loc')
            sites[n.get('id')]=(l.get('xlow'),l.get('ylow'),z)
    reachable={}
    for a,b,sw in old:
        if a in sites and nodes[a][2]!=nodes[b][2]:
            reachable.setdefault(sites[a],set()).add(nodes[a][1]-40)
    assert set(reachable)==set(sites.values()) and all(s==set(range(6))|set(range(10,16)) for s in reachable.values())
    new_edges=ET.fromstring(b'<edges>'+added+b'</edges>')
    assert len(old)==r['unchanged_edges'] and len(new_edges)==r['added_crossing_edges']
    assert len({(e.get('src_node'),e.get('sink_node'),e.get('switch_id')) for e in new_edges})==len(new_edges)
    for e in new_edges:
        a,b,sw=e.get('src_node'),e.get('sink_node'),e.get('switch_id')
        assert a in sites and nodes[a][1]-40 in (6,7,8,9,16,17,18,19)
        assert nodes[b][0] in ('CHANX','CHANY') and nodes[a][2]!=nodes[b][2] and (a,b,sw) not in old
        reachable[sites[a]].add(nodes[a][1]-40)
    assert all(s==set(range(20)) for s in reachable.values())
    circuit=folder.name.split('-')[0]
    with tempfile.TemporaryDirectory() as d:
        d=Path(d)
        (d/'receipt.json').write_text(json.dumps(dict(case=folder.name,variant='full-bound',route_success=True)))
        for ext in ('route','net.post_routing'):
            shutil.copyfile(folder/('full.'+ext+'.gz'),d/(circuit+'.'+ext+'.gz'))
        metrics=validate(d)
    assert not metrics['failures'] and metrics['input_disagreements']==metrics['output_disagreements']==0
    log=gzip.decompress((folder/'full-read.log.gz').read_bytes()).decode()
    route=gzip.decompress((folder/'full.route.gz').read_bytes())
    route=re.sub(rb'^Net \d+ \([^\n]+\): global net connecting:\n(?:\n|Block [^\n]+\n)*',b'',route,flags=re.M)
    crossings={(a.rr,b.rr) for tree in read_trees(route).values() for (a,*_),(b,*_) in zip(tree,tree[1:]) if a.kind!='SINK' and a.xyz[2]!=b.xyz[2]}
    out[folder.name]=dict(clb_sites=len(reachable),old_edges=len(old),added=r['added_crossing_edges'],vertical_edges=len(crossings),
        cpd_ns=float(re.search(r'Final critical path delay \(least slack\): (\S+)',log)[1]),
        wirelength=int(re.search(r'Total wirelength: (\d+)',log)[1]),peak_channel_use=float(re.search(r'Maximum routing channel utilization:\s*(\S+)',log)[1]),**metrics)
(P/'results/paired-rr-verification.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
