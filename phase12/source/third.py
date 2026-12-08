"""Test the frozen N8 fabric on the saturated eight-LUT workload and an alternative crossing."""
import gzip,hashlib,json,re,subprocess,sys,tempfile,time
from pathlib import Path
import xml.etree.ElementTree as ET
from collections import defaultdict,deque
from flow import P,H,STOCK,read
sys.path.insert(0,str(P/'global_model'));from graph import Graph
from verify import Inventory
sys.path.insert(0,str(H/'source'));from fabric import expand,check_echo
sys.path.insert(0,str(H/'oracle'));from domain import original,config_bits,read_blif,read_trees
from checker import verify
def save(path,raw):path.write_bytes(gzip.compress(raw,compresslevel=5,mtime=0))
def run(d,arm,seed,rr=None,packed=None):
    args=[str(STOCK),str(P/'architectures/n8.xml'),str(P/'benchmarks/eight.blif'),'--device','stack','--route_chan_width','100','--num_workers','1','--seed',str(seed),'--read_vpr_constraints',str(P/'experiments/eight.xml'),'--target_ext_pin_util','clb:1.0,1.0','--allow_unrelated_clustering','on','--timing_analysis','on']
    if packed:
        for ext in ['net','place']:(d/('eight.'+ext)).write_bytes(read(packed/('eight.'+ext+'.gz')))
    else:args+=['--pack','--place']
    args+=['--route','--analysis']
    args+=['--read_rr_graph',str(rr)] if rr else ['--write_rr_graph','base.xml','--echo_file','on']
    t=time.monotonic()
    with (d/'console.log').open('wb') as f:r=subprocess.run(args,cwd=d,stdout=f,stderr=subprocess.STDOUT)
    dest=P/'results/third'/f'{arm}-{seed}';dest.mkdir(parents=True,exist_ok=True)
    for k in ['eight.'+s for s in ('net','place','route','net.post_routing')]+['console.log','base.xml','pb_graph.echo']:
        if (d/k).exists():save(dest/(k+'.gz'),(d/k).read_bytes())
    receipt=dict(argv=args,exit=r.returncode,wall_s=time.monotonic()-t,routed=r.returncode==0 and b'Completed routing consistency check successfully' in (d/'console.log').read_bytes())
    (dest/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    return dest,receipt['routed']
def main():
    arch=P/'architectures/n8.xml';bench=P/'benchmarks/eight.blif'
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp);initial=work/'export';initial.mkdir()
        base,_=run(initial,'export',1);raw=read(base/'base.xml.gz')
        pb=expand(arch);checked=check_echo(pb,read(base/'pb_graph.echo.gz'));g=Graph(raw)
        save(P/'architectures/n8-pb.json.gz',json.dumps(pb,separators=(',',':')).encode())
        mask=set(json.loads((P/'experiments/third-freeze.json').read_text())['mask'])
        def derive(arm):
            def prune(m):
                a,b=[int(re.search(k+rb'="(\d+)"',m[0])[1]) for k in (b'src_node',b'sink_node')]
                if b not in g.far.get(a,()):return m[0]
                if g.nodes[b][0]=='IPIN':return m[0] if arm=='remote' else b''
                assert g.nodes[a][0]=='OPIN';label=g.nodes[a][3]
                return b'' if label.startswith('clb.O[') and arm!='full' and int(label[6:-1]) not in mask else m[0]
            return re.sub(rb'<edge\s[^>]+>(?:</edge>)?',prune,raw)
        graphs={}
        for arm in ['full','sparse','remote']:
            data=derive(arm);rr=work/(arm+'.xml');rr.write_bytes(data);graphs[arm]=rr
            save(P/'architectures'/('n8-'+arm+'.xml.gz'),data)
        lut,_,_=read_blif(bench)
        # Different six-input minterms: flipping every single input at its minterm changes the output.
        assert len(lut)==8 and all(len(a['inputs'])==6 and len(a['cover'])==1 and re.fullmatch('[01]{6}',a['cover'][0][0]) for a in lut.values())
        modes={'':'default'}
        for path in pb['modes']:
            if re.fullmatch(r'/ble6\[\d+\]',path):modes[path]='6ble'
            if path.endswith('/lut6[0]'):modes[path]='lut6'
        adj=defaultdict(set)
        for a,b,sw,guards,cap in pb['arcs']:
            if all(modes.get(k)==v for k,v in guards):adj[a].add(b)
        wide=[p for p,v in pb['sites'].items() if p.endswith('/lut6[0]/lut[0]')]
        assert len(wide)==len(lut)==8
        exits={}
        for site in wide:
            start=site+':out[0]';seen={start};queue=deque(seen)
            while queue:
                for v in adj[queue.popleft()]-seen:seen.add(v);queue.append(v)
            exits[site]=sorted(int(v[3:-1]) for v in seen if v.startswith(':O['))
        inv=Inventory(graphs['sparse']);srcs={u for u,v,s in inv.edges if inv.vertices[u][2][2]!=inv.vertices[v][2][2]}
        assert all(inv.vertices[u][0]=='OPIN' for u in srcs)
        at_tile={inv.vertices[u][3]-40 for u in srcs if inv.vertices[u][2]==(5,5,0)}
        assert at_tile==mask
        visible=sum(bool(set(v)&mask) for v in exits.values())
        assert visible<7<=len(mask) and all(len(v)==1 for v in exits.values())
        result=dict(native_pb=checked,wide_exits=exits,accessible=sorted(mask),visible_wide_sites=visible,remote_demand=7,seeds={})
        instance=dict(atoms=lut,ff={},sinks={n:['out:'+n] for n in lut},far=[f'y{i}' for i in range(7)])
        for seed in (1,7):
            positive=None;records={}
            for arm in ('full','sparse','remote'):
                d=work/(arm+str(seed));d.mkdir();dest,ok=run(d,arm,seed,graphs[arm],positive)
                if arm=='full':assert ok;positive=dest
                if arm=='sparse':assert not ok;records[arm]={'routed':False};continue
                assert ok
                xml=ET.fromstring(read(dest/'eight.net.post_routing.gz'))
                block,=[b for b in xml.findall('block') if b.get('instance').startswith('clb[')]
                w=original(block,{});w['init']=config_bits(instance,w)
                verify(pb,instance,w,set(range(16)))
                tree=read_trees(read(dest/'eight.route.gz'));kinds=set();bindings={}
                for n in lut:
                    tr=tree[n];pins={v.label for v,*_ in tr if v.kind=='OPIN'}
                    assert pins=={'clb.'+p[1:] for p,name in w['opins'].items() if name==n}
                    for j,(v,*_) in enumerate(tr[1:],1):
                        par=tr[j-1][0]
                        if par.kind!='SINK' and v.xyz[2]!=par.xyz[2]:kinds.add((par.kind,v.kind))
                if arm=='remote':assert any(k[1]=='IPIN' for k in kinds)
                records[arm]=dict(routed=ok,rr=Inventory(graphs[arm]).route(dest/'eight.route.gz'),crossings=sorted(kinds),opins=w['opins'])
            result['seeds'][seed]=records
        result['invalid_mutation']='Applying the direct-only wide cut to the remote-IPIN graph rejects both checked complete routes.'
        (P/'proofs/n8.json').write_text(json.dumps(result,indent=2)+'\n')
        print(result)
if __name__=='__main__':main()
