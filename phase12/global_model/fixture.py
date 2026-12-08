"""Freeze two individually reachable sources and intervene on the receiving cross-layer track."""
from pathlib import Path
import hashlib,json,os,re,sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from graph import Graph,allocation
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from flow import P,H,CACHE,run,read
from time import monotonic
sys.path.insert(0,str(H/'oracle'));sys.path.insert(0,str(H/'source'))
from domain import cases,Fabric
from solver import permute
from checker import verify
from serialize import serialize
from native import save
from integration import joined
def main():
    name='pairs';bench=P/'benchmarks'/'pairs.blif';folder=P/'results/global';folder.mkdir(exist_ok=True)
    bench.write_text('.model pairs\n.inputs x0 x1 x2 x3 x4 x5\n.outputs a b z\n.names x0 x1 x2 x3 x4 x5 a\n101010 1\n.names x0 x1 x2 x3 x4 x5 b\n010101 1\n.names a b z\n11 1\n.end\n')
    raw=(CACHE/'frac-direct.xml').read_bytes();g=Graph(raw);assert g.direct
    key='clb.O[9]'
    coords=sorted(c for c,k in g.opins if k==key and c[2]==0 and 3<=c[0]<=8 and 3<=c[1]<=8)
    # Direct entrances are private to a CLB. Find the first shared downstream track.
    via=defaultdict(list)
    for coord in coords:
        for entry in sorted(g.choices(coord,[key])):
            for dest in sorted(g.adj[entry]):
                if g.nodes[dest][0].startswith('CHAN'):via[dest].append((coord,entry))
    t,A,x,B,y=next((dest,a,x,b,y) for dest,paths in sorted(via.items())
                   for a,x in paths for b,y in paths if a<b and len({dest,x,y})==3)
    entrance={A:x,B:y}
    spec=ET.Element('vpr_constraints',tool_name='vpr');parts=ET.SubElement(spec,'partition_list')
    for names,(rx,ry,z) in [(['a'],A),(['b'],B),(['z'],(7,7,1)),(['out:a','out:b','out:z'],(-1,-1,1)),([f'x{i}' for i in range(6)],(-1,-1,0))]:
        part=ET.SubElement(parts,'partition',name=names[0])
        for n in names:ET.SubElement(part,'add_atom',name_pattern=n)
        ET.SubElement(part,'add_region',x_low=str(max(rx,0)),x_high=str(11 if rx<0 else rx),y_low=str(max(ry,0)),y_high=str(11 if ry<0 else ry),layer_low=str(z),layer_high=str(z))
    constraints=P/'experiments/pairs.xml';constraints.write_bytes(ET.tostring(spec))
    # The negative permits every physically incident OPIN to reach the shared t.
    # The positive adds one alternate wide output q's crossing to a distinct channel u.
    q,u=next((q,min(xs)) for q in range(9) if (xs:=g.choices(A,[f'clb.O[{q}]'])-{t,x,y}))
    def restrict(positive):
        def edge(m):
            a,b,sw=[int(re.search(k+rb'="(\d+)"',m[0])[1]) for k in (b'src_node',b'sink_node',b'switch_id')]
            if a in (x,y) and b!=t:return b''
            if b in g.far.get(a,()) and g.nodes[a][1] in (A,B) and b!=entrance[g.nodes[a][1]]:
                if not(positive and g.nodes[a][1]==A and g.nodes[a][3]==f'clb.O[{q}]' and b==u):return b''
            return m[0]
        return re.sub(rb'<edge\s[^>]+>(?:</edge>)?',edge,raw)
    manifest=dict(parent=hashlib.sha256(raw).hexdigest(),A=A,B=B,shared=t,entrances=[x,y],alternate=u,alternate_opin=q,graphs={})
    graphs={}
    for arm in ['negative','positive']:
        data=restrict(arm=='positive');path=CACHE/('p12-'+arm+'.xml');path.write_bytes(data);h=Graph(data)
        assert g.nodes==h.nodes and h.edges<=g.edges
        removed=g.edges-h.edges
        assert all(a in (x,y) or g.nodes[a][1] in (A,B) and g.nodes[b][1][2]==1 for a,b,_ in removed)
        manifest['graphs'][arm]=dict(sha256=hashlib.sha256(data).hexdigest(),deleted=len(removed),edges=len(h.edges),nodes=len(h.nodes))
        graphs[arm]=h
    (P/'architectures/global.json').write_text(json.dumps(manifest,indent=2)+'\n')
    f=Fabric('frac');spec=ET.parse(H/'architectures/frac.xml').find(".//complexblocklist/pb_type[@name='clb']")
    for seed in (1,7):
        def execute(policy,arm,rr,packed=None):
            return run(name,seed,policy,arm,root=folder,rr=rr,blif=bench,constraints=constraints,reload=packed)
        base=execute('stock','direct',CACHE/'frac-direct.xml')
        d=folder/f'pairs-{seed}-fixed-direct-stock-128'
        rows=cases('frac',name,seed,d,bench)
        original={ext:read(d/(name+'.'+ext+'.gz')) for ext in ('net','place')}
        obligations={}
        for atom,xyz in [('a',A),('b',B)]:
            i,w,_=rows[atom];assert i['xyz']==xyz and atom in i['far']
            obligations[atom]=i['ends'][atom]
        proof=dict(terminals=obligations)
        for arm in ('negative','positive'):
            h=graphs[arm];labels=[f'clb.O[{j}]' for j in range(20)]
            entries={n:h.choices(coord,labels) for n,coord in [('a',A),('b',B)]}
            assert entries['b']=={y} and entries['a']==({x} if arm=='negative' else {x,u})
            opts={n:({t}|({u} if u in es else set())) for n,es in entries.items()}
            cap={v:h.nodes[v][4] for vs in opts.values() for v in vs}
            assert opts['b']=={t} and opts['a']==({t} if arm=='negative' else {u,t})
            assignment,cut=allocation(opts,cap)
            trees={}
            for n,coord in [('a',A),('b',B)]:
                # Both native single-LUT sources can use their wide output on FLE9.
                tr=h.tree(h.opins[coord,key],obligations[n]);assert tr
                trees[n]=tr
                roots=[v for label in labels for v in h.opins[coord,label]]
                assert h.tree(roots,obligations[n],opts[n]) is None
            proof[arm]=dict(choices={k:sorted(s) for k,s in opts.items()},individual=trees,certificate=cut,assignment=assignment)
            rr=CACHE/('p12-'+arm+'.xml')
            stock=execute('stock',arm,rr,original);proof[arm]['native_stock']=stock['routed']
            if arm=='positive':
                pack=ET.fromstring(original['net']);modified=0
                for tile in pack.findall('block'):
                    n=tile.get('name')
                    if n not in opts:continue
                    i,w,_=rows[n];desired=q if assignment[n]==u else 9
                    v,_=permute(f,i,w,{desired,desired+10});assert v;verify(f.g,i,v,{desired,desired+10})
                    serialize(tile,v,i,spec);modified+=v['opins']!=w['opins']
                net=ET.tostring(pack)
                place=re.sub(rb'Netlist_ID: SHA256:[a-f0-9]{64}',b'Netlist_ID: SHA256:'+hashlib.sha256(net).hexdigest().encode(),original['place'])
                joint=execute('stock','joint',rr,dict(net=net,place=place));assert joint['routed']
                dest=folder/f'pairs-{seed}-fixed-joint-stock-128'
                proof['joint']=dict(changed=modified,physical=joined('frac',name,seed,dest,rows,'direct',f))
                assert not proof['joint']['physical'].get('wrong_inputs') and not proof['joint']['physical'].get('wrong_outputs')
            else:assert cut and not stock['routed']
        (P/'proofs'/f'global-{seed}.json').write_text(json.dumps(proof,indent=2)+'\n')
        print('checked global pair',seed,proof['negative']['certificate'],proof['joint'],flush=True)
if __name__=='__main__':main()
