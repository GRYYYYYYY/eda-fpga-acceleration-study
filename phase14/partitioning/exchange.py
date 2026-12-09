"""Incremental balanced swaps on packed source/sink hyperedges and native timing paths."""
from collections import defaultdict, Counter
from functools import lru_cache
from pathlib import Path
import sys,random
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from common import *
# Lexicographic keys share a single neighborhood and acceptance rule.
KEYS={'balanced':'','comm':'C','time':'T','tc':'TC','owner':'AC','pressure':'A','tp':'AT','combined':'ATC','forward':'FC','margin':'FMTC'}
def assignment(c,s,g,method,budget):
    start=time.perf_counter();p=OUT/'partitioning'/'assignments'/f'{c}-{s}-{g}-{method}-{budget}.xml'
    d=folder(c,s,'n8-sparse' if g.startswith('n8') else 'frac-sparse','reference')
    if not (d/(c+'.net.gz')).exists():return None
    tree,ws,groups=physical(d,c);names=sorted(groups);idx={n:j for j,n in enumerate(names)}
    owner={a:idx[n] for n,aa in groups.items() for a in aa}
    lut,_,_=read_blif(bench(c));rng=random.Random(s);z=[0]*len(names)
    classes=[[idx[n] for n in sorted(ws)],[idx[n] for n in sorted(set(groups)-ws.keys())]]
    for cls in classes:
        rng.shuffle(cls)
        for j,v in enumerate(cls):z[v]=j%2
    drivers={};loads=defaultdict(set);atoms={};aliases={}
    for b in tree.findall('block'):
        n=b.get('name');u=idx[n]
        if n in ws:
            for leaf in b.iter('block'):
                if leaf.get('instance')=='lut[0]' and leaf.get('name')!='open':aliases[leaf.findtext('outputs/port')]=leaf.get('name')
            for net in ws[n]['opins'].values():drivers[net]=u
            for net in ws[n]['banks'].values():loads[net].add(u)
        elif n.startswith('out:'):
            net=b.findtext('inputs/port').strip();loads[net].add(u)
        else:drivers[n]=u
    edges=[];bits=[];site=[];widths=[];inc=[[] for _ in names]
    for n in names:
        w=ws.get(n,{});aa=sorted(w.get('atoms',{}))
        site.append({a:int(re.search(r'/\w+\[(\d+)\]',w['atoms'][a][0])[1]) for a in aa})
        atoms[idx[n]]=aa;widths.append([set(lut[a]['inputs']) for a in aa])
    for net,u in sorted(drivers.items()):
        atom=aliases.get(net,net);ends=loads[net]-{u}
        if not ends or atom in lut and not lut[atom]['inputs']:continue
        nodes=sorted({u,*ends});k=len(edges);edges.append((u,nodes));bits.append(1<<atoms[u].index(atom) if atoms[u] else 0)
        for v in nodes:inc[v].append(k)
    raw=read(d/'pre_pack.report_timing.setup.rpt.gz').decode()
    connections=Counter();timing_paths=[]
    for sec in re.split(r'^#Path \d+\s*$',raw,flags=re.M)[1:]:
        pts=re.findall(r'^(\S+)\.(?:out|outpad|inpad)\[\d+\] \(\.(?:input|output|names)\)',sec,re.M)
        delay=re.search(r'^data arrival time\s+([\d.]+)',sec,re.M)
        if not pts or not delay:continue
        path=[owner[a] for a in pts if a in owner];weight=round(float(delay[1])*1000);timing_paths.append((weight,path))
        for u,v in zip(path,path[1:]):
            if u!=v:connections[tuple(sorted((u,v)))]+=weight
    assert timing_paths
    adj=[{} for _ in names]
    for (u,v),w in connections.items():adj[u][v]=w;adj[v][u]=w
    graph=json.loads((P/'architectures'/f'{g}.json').read_bytes())
    visible=graph['owners'];alternate=graph['alternative'];pairs=graph['paired_input_union']
    guarded={}
    if method=='guard':
        from guarded import options,unmatched
        pb=json.loads(read(ROOT/'phase12/architectures/n8-pb.json.gz'))
        for n,w in ws.items():guarded[idx[n]]=options(pb,w,set(graph['mask']))
    @lru_cache(None)
    def compact(u,mask):
        if not mask:return 0
        bit=mask&-mask;i=bit.bit_length()-1;tail=mask^bit;other=tail;best=1+compact(u,tail)
        while other:
            b=other&-other;other-=b
            if max(len(widths[u][i]),len(widths[u][b.bit_length()-1]))<=5 and len(widths[u][i]|widths[u][b.bit_length()-1])<=pairs:best=min(best,1+compact(u,tail^b))
        return best
    @lru_cache(None)
    def pressure(u,m):
        if not m or alternate:return (0,0,0)
        n=m.bit_count();simple=max(0,n-visible)
        deficit=max(0,compact(u,m)-visible)
        # Fixed resident-owner permutations preserve the grouping of all outputs.
        used={site[u][a] for j,a in enumerate(atoms[u]) if m>>j&1}
        disturbance=max(0,len(used)-visible)
        if guarded:
            demand=[a for j,a in enumerate(atoms[u]) if m>>j&1]
            disturbance=unmatched(demand,guarded[u])
        return simple,deficit,disturbance
    counts=[sum(z[v] for v in vs) for _,vs in edges]
    def cut(k,count):return 0<count<len(edges[k][1])
    masks=[0]*len(names)
    for k,(u,vs) in enumerate(edges):
        if cut(k,counts[k]):masks[u]|=bits[k]
    def metrics():
        pvals=[pressure(u,m) for u,m in enumerate(masks)]
        return dict(C=sum(cut(k,v) for k,v in enumerate(counts)),T=sum(w for (u,v),w in connections.items() if z[u]!=z[v]),**dict(zip('AFM',map(sum,zip(*pvals)))))
    seed_detail={}
    multi=method.startswith('ml-')
    objective=method[3:] if multi else method.removeprefix('iso-')
    if multi:
        from coarsen import initialize
        def score_seed():
            counts[:]=[sum(z[v] for v in vs) for _,vs in edges];masks[:]=[0]*len(names)
            for k,(u,_) in enumerate(edges):
                if cut(k,counts[k]):masks[u]|=bits[k]
            values=metrics()
            return tuple(values[k] for k in KEYS[objective])
        seed_detail=initialize(classes,edges,connections,z,score_seed)
        score_seed()
    before=metrics();moves=[];trials=0
    if method!='balanced':
        key='MFTC' if method=='guard' else KEYS[objective]
        for sweep in range(4):
            changed=0
            for cls in classes:
                for u in cls:
                    opts=[v for v in cls if z[v]!=z[u] and (not method.startswith('iso-') or len(atoms[v])==len(atoms[u]))]
                    rng.shuffle(opts);winner=None;best=(0,)*len(key)
                    for v in opts[:budget]:
                        trials+=1;diff=Counter();step=1-2*z[u]
                        for k in inc[u]:diff[k]+=step
                        for k in inc[v]:diff[k]-=step
                        toggles=Counter();dc=0
                        for k,delta in diff.items():
                            change=int(cut(k,counts[k]+delta))-int(cut(k,counts[k]))
                            if change:
                                dc+=change;toggles[edges[k][0]]^=bits[k]
                        dt=sum((1 if z[b]==z[a] else -1)*w for a,other in ((u,v),(v,u)) for b,w in adj[a].items() if b!=other)
                        changes=dict(C=dc,T=dt,A=0,F=0,M=0)
                        for a,flags in toggles.items():
                            old=pressure(a,masks[a]);new=pressure(a,masks[a]^flags)
                            for k,x,y in zip('AFM',old,new):changes[k]+=y-x
                        score=tuple(changes[k] for k in key)
                        if score<best:best=score;winner=(v,diff,toggles)
                    if winner:
                        v,diff,toggles=winner;z[u],z[v]=z[v],z[u]
                        for k,delta in diff.items():counts[k]+=delta
                        for a,m in toggles.items():masks[a]^=m
                        moves.append([names[u],names[v],best]);changed+=1
            if not changed:break
    final=metrics();rows=ET.Element('vpr_constraints',tool_name='vpr');parts=ET.SubElement(rows,'partition_list')
    for layer in (0,1):
        b=ET.SubElement(parts,'partition',name=f'die{layer}')
        for n in names:
            if z[idx[n]]==layer:
                for a in groups[n]:ET.SubElement(b,'add_atom',name_pattern=a)
        ET.SubElement(b,'add_region',x_low='0',x_high='11',y_low='0',y_high='11',layer_low=str(layer),layer_high=str(layer))
    p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes(ET.tostring(rows))
    dump(p.with_suffix('.json'),dict(seed_detail=seed_detail,before=before,after=final,groups=groups,layers=dict(zip(names,z)),atom_load=[sum(len(groups[n]) for n in ws if z[idx[n]]==layer) for layer in (0,1)],paths=len(timing_paths),critical_pairs=len(connections),candidates=trials,moves=moves,seconds=time.perf_counter()-start))
    return p
