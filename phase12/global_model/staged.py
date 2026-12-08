"""Native pack/place, RR necessary cuts, optional coordinated rebinding, native router."""
import hashlib,json,re,sys,time
from collections import Counter
from functools import lru_cache
from pathlib import Path
import xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from flow import P,H,CACHE,run,read,circuits
from graph import Graph,allocation
sys.path.insert(0,str(H/'oracle'));sys.path.insert(0,str(H/'source'))
from domain import Fabric,original,read_blif,config_bits,qnum
from solver import permute
from checker import verify
from serialize import serialize
@lru_cache(1)
def loadgraph(path):return Graph(path.read_bytes())
def evaluate(graph,net,place,bench):
    assert graph.direct
    lut,ff,users=read_blif(bench);assert not ff
    pos={w[0]:(int(w[1]),int(w[2]),int(w[4])) for l in place.decode().splitlines() if len(w:=l.partition('#')[0].split())==5 and w[4].isdigit()}
    root=ET.fromstring(net);blocks={b.get('name'):b for b in root.findall('block') if b.get('instance').startswith('clb[')}
    packed={c:original(b,{}) for c,b in blocks.items()}
    location={n:c for c,w in packed.items() for n in w['atoms']}
    opts={};pinned={};local={};instances={}
    for c,w in packed.items():
        sinks={n:sorted({location.get(s,s) for s in users.get(n,())}-{c}) for n in w['atoms']}
        sinks={n:v for n,v in sinks.items() if v}
        far={n for n,bs in sinks.items() if lut[n]['inputs'] and any(pos[b][2]!=pos[c][2] for b in bs)}
        i=dict(name=c,xyz=pos[c],atoms={n:lut[n] for n in w['atoms']},ff={},sinks=sinks,far=sorted(far))
        instances[c]=i
        if not far:continue
        def separator(entry):
            successors=graph.adj[entry]
            if len(successors)==1 and graph.nodes[successors[0]][0].startswith('CHAN'):return successors[0]
            return entry
        local[c]={q:{separator(v) for v in graph.choices(pos[c],[f'clb.O[{q}]'])} for q in range(20)}
        for pin,n in w['opins'].items():
            if n in far:
                opts[n]=set().union(*local[c].values());pinned[n]=local[c][qnum(pin)]
        assert far<=opts.keys()
    cap={v:graph.nodes[v][4] for vs in opts.values() for v in vs}
    joint,cut=allocation(opts,cap);identity,pincut=allocation(pinned,cap)
    evidence=dict(demand=len(opts),options={n:sorted(vs) for n,vs in opts.items()},pinned={n:sorted(vs) for n,vs in pinned.items()},
                  relaxed_cut=cut,fixed_cut=pincut,global_assignment=joint,patches=[],unresolved=[])
    if cut or identity is not None:return evidence,None
    f=Fabric('frac');spec=ET.parse(H/'architectures/frac.xml').find(".//complexblocklist/pb_type[@name='clb']")
    for c,lanes in local.items():
        i=instances[c];w=packed[c]
        if all(joint[n] in pinned[n] for n in i['far']):continue
        w['init']=config_bits(i,w)
        # Prefer pins that can realize assigned separators for all signals. The
        # uniform-access mask is a second bounded attempt checked net by net.
        masks=[{q for q,opts in lanes.items() if all(joint[n] in opts for n in i['far'])},
               {q for q,opts in lanes.items() if opts}]
        for mask in masks:
            trial,_=permute(f,i,w,mask)
            if trial is None:continue
            mapped={n:lanes[qnum(p)] for p,n in trial['opins'].items() if n in i['far']}
            if not all(mapped.values()):continue
            verify(f.g,i,trial,mask);serialize(blocks[c],trial,i,spec);pinned.update(mapped)
            evidence['patches'].append([c,w['opins'],trial['opins']]);break
        else:evidence['unresolved'].append(c)
    joint2,cut2=allocation(pinned,cap)
    evidence.update(repaired_assignment=joint2,residual_cut=cut2)
    if cut2 or not evidence['patches']:return evidence,None
    return evidence,ET.tostring(root)
def perform(c,s,arm):
    root=P/'results/staged';root.mkdir(exist_ok=True)
    filename=root/f'{c}-{s}-{arm}.json'
    bench=(P/'benchmarks/pairs.blif' if c=='pairs' else H/('fixtures' if c=='ten' else 'benchmarks')/(c+'.blif'))
    path=CACHE/(('p12-' if c=='pairs' else 'frac-')+arm+'.xml')
    kwargs=dict(blif=bench,rr=path,constraints=P/'experiments/pairs.xml' if c=='pairs' else None)
    receipt=run(c,s,'hybrid',arm,root=root/'packplace',packplace=True,**kwargs)
    rec=dict(packplace_s=receipt['wall_s'],pack=receipt['pack'],place=receipt['place'],arms={})
    if receipt['place']:
        name=f'{c}-{s}-fixed-{arm}-hybrid-128';src=root/'packplace'/name
        original={e:read(src/(c+'.'+e+'.gz')) for e in ['net','place']}
        t=time.perf_counter();graph=loadgraph(path);rec['graph_setup_s']=time.perf_counter()-t
        t=time.perf_counter();ev,changed=evaluate(graph,original['net'],original['place'],bench)
        rec['decision_s']=time.perf_counter()-t;rec['evidence']=ev
        for method in (('filter','repair') if s==1 else ('repair','filter')):
            if ev['relaxed_cut']:
                rec['arms'][method]={'decision':'qualified cut','routed':False};continue
            pair=original.copy()
            if method=='repair' and changed:
                pair['net']=changed;pair['place']=re.sub(rb'Netlist_ID: SHA256:[0-9a-f]{64}',b'Netlist_ID: SHA256:'+hashlib.sha256(changed).hexdigest().encode(),pair['place'])
            flow=run(c,s,'hybrid',arm,root=root/method,reload=pair,**kwargs)
            rec['arms'][method]=dict(decision='native',routed=flow['routed'],route_process_s=flow['wall_s'])
    filename.write_text(json.dumps(rec,separators=(',',':'))+'\n')
if __name__=='__main__':
    for arm in ('negative','positive'):
        for s in (1,7):perform('pairs',s,arm)
    for s in (1,7):
        for c in (circuits if s==1 else circuits[::-1]):perform(c,s,'sparse')
