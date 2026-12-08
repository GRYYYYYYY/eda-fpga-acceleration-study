"""Extract calibrated local resources, native packing and actual per-net RR terminals."""
from collections import defaultdict,deque
from functools import lru_cache
import json,re,sys,xml.etree.ElementTree as ET
from pathlib import Path
P=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(P/'source'))
sys.path.insert(0,str(P.parent/'phase10/oracle'))
from native import read
from inputs import original,read_blif
from check import config_bits
sys.path.remove(str(P.parent/'phase10/oracle'))
from route_trees import read_trees
def slot(path):return '/'+path.partition(':')[0].strip('/').split('/')[0]
def qnum(p):return int(p.split('[')[-1][:-1])
class Fabric:
    def __init__(self,tag):
        self.tag=tag
        self.g=g=json.loads((P/'architectures'/tag/'local_fabric_graph.json').read_text())
        self.slots=sorted(p for p in g['modes'] if p.count('/')==1)
        self.root_in=[p for p,v in g['pins'].items() if p.startswith(':') and v['direction']=='input']
        self.owners={qnum(b):a for a,b,*_ in g['arcs'] if b.startswith(':O[')}
        self.outnum={s:i for i,s in self.owners.items()}
        self.adj=defaultdict(list)
        for a,b,sw,guards,_ in g['arcs']:self.adj[a].append((b,sw,guards))
        self.inports={s:sorted(p for p,v in g['pins'].items() if p.split(':')[0]==s and v['direction']=='input') for s in self.slots}
        for s in self.slots:
            for dest in self.inports[s]:
                sources={a for a,b,*_ in g['arcs'] if b==dest}
                assert sources==set(self.root_in)|set(self.owners.values()),'INCOMPLETE_MODEL partial feedback'
        self.templates={}
        for path,entry in g['sites'].items():
            if entry['model']!='.names':continue
            modes=dict(entry['guards']);s=slot(path)
            phys=sorted(p for p,v in g['pins'].items() if p.split(':')[0]==path and v['direction']=='input')
            output=next(p for p,v in g['pins'].items() if p.split(':')[0]==path and v['direction']=='output')
            def routes(start,allow):
                seen={start:[]};queue=deque([start])
                while queue:
                    a=queue.popleft()
                    for b,sw,guards in self.adj[a]:
                        if b in seen or not allow(b) or any(modes.get(p)!=m for p,m in guards):continue
                        seen[b]=seen[a]+[(a,b,sw)];queue.append(b)
                return seen
            outs=routes(output,lambda b:b not in self.inports[s] and (b.startswith(s+'/') or b.startswith(s+':') or b.startswith(':O[')))
            qs=[qnum(q) for q in outs if q.startswith(':O[')]
            assert len(qs)==1,'INCOMPLETE_MODEL output selector'
            ipaths=[]
            for pin in phys:
                choices=[(inp,rr[pin]) for inp in self.inports[s] if pin in (rr:=routes(inp,lambda b:b.startswith(s+'/')))]
                assert len(choices)==1
                ipaths.append(choices[0])
            q=qs[0]
            self.templates[path]=dict(slot=s,mode=modes[s],guards=modes,k=len(phys),q=q,inputs=ipaths,output=outs[f':O[{q}]'])
        for s in self.slots:
            for mode in g['modes'][s]:
                t=[x for x in self.templates.values() if x['slot']==s and x['mode']==mode]
                assert t and len({tuple(p for p,_ in x['inputs']) for x in t})==1
                assert len({x['q'] for x in t})==len(t)
        self.mask={a:set(e['mask']) for a,e in g['root_access'].items()}
        for name in ('spread','profile'):
            other=P/'architectures'/(tag+'-'+name+'.json')
            if other.exists():self.mask[name]=set(json.loads(other.read_text())['mask'])
def cases(tag,c,seed,folder=None,circuit_file=None):
    base=folder or P/'results/native'/f'{tag}-{c}-{seed}-direct'
    net=ET.fromstring(read(base/(c+'.net.gz')))
    blif=circuit_file or next(p for p in [P/'benchmarks'/tag/(c+'.blif'),P/'benchmarks'/(c+'.blif'),P/'fixtures'/(c+'.blif')] if p.exists())
    import hashlib
    for prop,path in [('atom_netlist_id',blif),('architecture_id',P/'architectures'/(tag+'.xml'))]:
        assert net.get(prop)=='SHA256:'+hashlib.sha256(path.read_bytes()).hexdigest(),prop
    luts,regs,users=read_blif(blif)
    place={v[0]:(int(v[1]),int(v[2]),int(v[4])) for ln in read(base/(c+'.place.gz')).decode().splitlines() if len(v:=ln.split('#')[0].split())==5 and v[-1].isdigit()}
    route=read(base/(c+'.route.gz'))
    ideal={n.decode() for n in re.findall(rb'^Net \d+ \((.+?)\): global net connecting:',route,re.M)}
    ordinary=re.sub(rb'^Net \d+ \([^\n]+\): global net connecting:\n(?:\n|Block [^\n]+\n)*',b'',route,flags=re.M)
    trees=read_trees(ordinary)
    blocks={b.get('name'):b for b in net.findall('block') if b.get('instance').startswith('clb[')}
    pbs={name:original(b,regs) for name,b in blocks.items()}
    owners={n:name for name,w in pbs.items() for n in set(w['atoms'])|set(w.get('ff',{}))}
    rows={}
    for name,w in pbs.items():
        atoms={n:luts[n] for n in w['atoms']}
        ff={n:regs[n] for n in w.get('ff',{})}
        sinks={n:sorted({owners.get(u,u) for u in users.get(n,[])}-{name}) for n in set(atoms)|set(ff)}
        sinks={n:sites for n,sites in sinks.items() if sites}
        far=sorted(n for n,sites in sinks.items() if n not in ideal and any(place[x][2]!=place[name][2] for x in sites))
        ends={}
        for n in sinks.keys()-ideal:
            tr=trees[n]
            ends[n]=sorted({node.rr for node,*_ in tr if node.kind=='IPIN'})
            assert {node.xyz for node,*_ in tr if node.kind=='IPIN'}=={place[x] for x in sinks[n]} or {node.xyz for node,*_ in tr if node.kind=='IPIN'}=={place[x] for x in sinks[n]+[name]}
        inst=dict(name=name,xyz=place[name],atoms=atoms,ff=ff,far=far,sinks=sinks,ends=ends,ideal=sorted(ideal&set(sinks)))
        w['init']=config_bits(inst,w)
        rows[name]=(inst,w,blocks[name])
    return rows
