import itertools
from collections import Counter,defaultdict
sys_path=__import__('sys').path
from pathlib import Path
sys_path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from driver import *
sys.path.insert(0,str(H/'global_model'))
from verify import Inventory
from graph import allocation
def vector(v):return ' '.join(map(str,[len(v),*v]))
def decode(it):return [next(it) for _ in range(next(it))]
def screen(d,c,inv,ip,op,exe,rr):
    _,w,groups=physical(d,c);pos=positions(d,c);src={v:n for n,b in w.items() for v in b['opins'].values()};sinks=defaultdict(set)
    for n,b in w.items():
        for v in b['banks'].values():sinks[v].add(n)
    for n in set(groups)-set(w):
        if n.startswith('out:'):sinks[n[4:]].add(n)
        else:src[n]=n
    lut,_,_=read_blif(bench(c));commands=[];nets={};regions=defaultdict(dict)
    for net in sorted(src):
        n=src[net];xyz=pos[n][:3];remote=sorted(k for k in sinks[net] if pos[k][2]!=xyz[2])
        if not remote or net in lut and not lut[net]['inputs']:continue
        if n in w:
            pin,=[int(p[3:-1]) for p,v in w[n]['opins'].items() if v==net];cur=op[xyz,40+pin];roots=sorted({u for j in range(20) for u in op[xyz,40+j]})
        else:cur=roots=op[xyz,3*pos[n][3]+1]
        ends={}
        for k in remote:
            dest=pos[k][:3];ends[k]=sorted({v for j in (range(40) if k in w else [3*pos[k][3]]) for v in ip[dest,j]})
            assert ends[k]
            for key in [('die',xyz[2]),('quadrant',xyz[2],dest[0]//6,dest[1]//6),('tile',*dest)]:
                regions[key].setdefault(net,ends[k])
        assert roots and cur
        commands.append('P '+vector(cur)+' '+vector(roots)+' '+str(len(ends))+' '+' '.join(vector(v) for v in ends.values()))
        nets[net]=dict(group=n,xyz=xyz,fanout=len(sinks[net]),current=cur,all_sources=roots,ends=ends)
    tests=[]
    # Include every destination class in path tests. For cut search retain all die
    # and quadrant groups and the four highest-demand single tiles per placement.
    chosen=[k for k in sorted(regions) if k[0]!='tile']+sorted((k for k in regions if k[0]=='tile'),key=lambda k:(-len(regions[k]),k))[:4]
    for key in chosen:
        members=regions[key]
        if len(members)<2:continue
        roots=sorted({v for n in members for v in nets[n]['all_sources']});ends=sorted({v for vs in members.values() for v in vs})
        commands.append('C '+str(len(members))+' '+vector(roots)+' '+vector(ends));tests.append(dict(region=key,members=sorted(members),roots=roots,terminals=ends))
    output=subprocess.check_output([exe,rr],input='\n'.join(commands),text=True).splitlines();assert len(output)==len(commands)
    counts=Counter();occupants=defaultdict(set);opts={}
    for (n,item),line in zip(nets.items(),output):
        it=iter(map(int,line.split()[1:]));allowed=decode(it);paths=[decode(it) for _ in item['ends']];item.update(reachable_roots=allowed,individual_paths=paths)
        fixed=bool(set(allowed)&set(item['current']));counts['fixed_unreachable']+=not fixed;counts['relaxed_unreachable']+=not allowed
        for endpoints,path in zip(item['ends'].values(),paths):
            if path:
                assert path[0] in allowed and path[-1] in endpoints
                for u,v in zip(path,path[1:]):assert v in inv.adj[u]
                if fixed:
                    for u in path:occupants[u].add(n)
        opts[n]={v for u in item['all_sources'] for v in inv.adj[u] if inv.vertices[u][2][2]!=inv.vertices[v][2][2]}
    for test,line in zip(tests,output[len(nets):]):
        it=iter(map(int,line.split()[1:]));test['flow_lower_bound']=next(it);cut=decode(it);test['separator']=cut
        if test['flow_lower_bound']<len(test['members']):
            assert sum(inv.vertices[v][1] for v in cut)==test['flow_lower_bound']
            assert not inv.reach(test['roots'],cut).intersection(test['terminals'])
            counts['deficient_groups']+=1
    match,deficit=allocation(opts,{v:inv.vertices[v][1] for vs in opts.values() for v in vs})
    conflicts={u:sorted(ns) for u,ns in occupants.items() if len(ns)>inv.vertices[u][1]}
    return dict(nets=nets,tests=tests,entry_cut=deficit,independent_path_contention=conflicts,counts=counts)
def main(arms):
    graph=CACHE/'frac-sparse.xml';inv=Inventory(graph);ip=defaultdict(list);op=defaultdict(list)
    for v,(kind,cap,xyz,j) in inv.vertices.items():
        if kind in ('OPIN','IPIN'):(ip if kind=='IPIN' else op)[xyz,j].append(v)
    with tempfile.TemporaryDirectory() as tmp:
        exe=Path(tmp)/'paths';rr=Path(tmp)/'rr'
        edges=sorted({(a,b) for a,b,_ in inv.edges if inv.vertices[a][0] in ('OPIN','CHANX','CHANY') and inv.vertices[b][0] in ('CHANX','CHANY','IPIN')})
        rr.write_text(f'{len(inv.vertices)} {len(edges)}\n'+' '.join(str(inv.vertices[i][1]) for i in range(len(inv.vertices)))+'\n'+''.join(f'{a} {b}\n' for a,b in edges))
        subprocess.run(['g++','-std=c++17','-O2',str(P/'global_model/paths.cpp'),'-o',exe],check=True)
        for d in sorted((OUT/'results/native').iterdir()):
            receipt=d/'receipt.json'
            if not receipt.exists():continue
            r=json.loads(receipt.read_text())
            if r['arm'] not in arms or not r['place']:continue
            out=screen(d,r['c'],inv,ip,op,exe,rr);out['rr']=r['rr'];out['place']=r['files'][r['c']+'.place'];dump(OUT/'certificates'/(d.name+'.json.gz'),out)
            print(d.name,len(out['nets']),len(out['tests']),dict(out['counts']),flush=True)
if __name__=='__main__':main(sys.argv[1:])
