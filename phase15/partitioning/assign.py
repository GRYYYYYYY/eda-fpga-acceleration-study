"""Use the frozen Phase 14 graph extractor for every partitioner."""
import os,sys,subprocess,time,json,re,itertools
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from work import *
import common
sys.path.insert(0,str(ROOT/'phase14/partitioning'))

def external(c,s,g,budget,names,classes,edges,paths,raw):
    d=OUT/'partitioning/inputs'/f'{c}-{s}-{g}-{budget}'
    d.mkdir(parents=True,exist_ok=True)
    slacks=[float(a)*1e-9 for a in re.findall(r'^slack \(\w+\)\s+([-\d.]+)',raw,re.M)]
    assert len(slacks)==len(paths)
    crit=[0.]*len(names);peak=max(abs(x) for x in slacks) or 1
    rows=[]
    for slack,(_,path) in zip(slacks,paths):
        path=[v for v,_ in itertools.groupby(path)]
        for v in path:crit[v]=max(crit[v],max(0,-slack/peak))
        rows.append(' '.join(map(str,[slack,*path])))
    logic=set(classes[0])
    h=[f'{len(edges)} {len(names)} 10']+[' '.join(str(v+1) for v in vs) for _,vs in edges]
    h += [f'{crit[i]:.9g} {int(i in logic)} {int(i not in logic)}' for i in range(len(names))]
    for name,lines in [('graph.hgr',h),('paths',rows),('groups',[str(i) for i in range(len(names))]),('vertices',names)]:
        (d/name).write_text('\n'.join(lines)+'\n')
    exe=os.environ.get('P15_EXTERNAL','/tmp/p15-port/build/fpga-part')
    args=[exe,'graph.hgr','paths',str(s),str(budget),'groups'];start=time.monotonic()
    with (d/'log').open('wb') as f:
        result=subprocess.run(['timeout','120',*args],cwd=d,stdout=f,stderr=subprocess.STDOUT)
    z=list(map(int,(d/'graph.hgr.part.2').read_text().split())) if result.returncode==0 and (d/'graph.hgr.part.2').exists() else []
    valid=len(z)==len(names) and set(z)=={0,1}
    loads=[[sum(z[i]==k for i in cls) for k in (0,1)] for cls in classes] if valid else []
    valid=valid and all(abs(a-b)<=1 for a,b in loads)
    status=dict(argv=args,seconds=time.monotonic()-start,exit=result.returncode,loads=loads,valid=valid)
    dump(d/'status.json',status)
    if len(z)!=len(names) or any(v not in (0,1) for v in z):raise ValueError(str(status))
    # Explicit optional adapter. Fewest group flips, then minimum added native
    # path transitions and cut hyperedges per flip. No output-pressure inputs.
    incidence=[[] for _ in names];neighbors=[{} for _ in names]
    for _,vs in edges:
        for i in vs:incidence[i].append(vs)
    for weight,path in paths:
        for u,v in zip(path,path[1:]):
            if u!=v:
                for i,j in ((u,v),(v,u)):neighbors[i][j]=neighbors[i].get(j,0)+weight
    moves=[]
    for cls in classes:
        while abs(2*sum(z[i] for i in cls)-len(cls))>1:
            side=int(2*sum(z[i] for i in cls)>len(cls))
            def loss(i):
                dt=sum(w*(1 if z[v]==side else -1) for v,w in neighbors[i].items())
                dc=0
                for vs in incidence[i]:
                    others={z[v] for v in vs if v!=i}
                    dc+=(others=={side})-(others=={1-side})
                return dt,dc,i
            i=min((i for i in cls if z[i]==side),key=loss);moves.append([i,*loss(i)[:2]]);z[i]=1-side
    assert all(abs(2*sum(z[i] for i in cls)-len(cls))<=1 for cls in classes)
    dump(d/'projection.json',dict(moves=moves,final=z))

    return z

base=(ROOT/'phase14/partitioning/exchange.py').read_text()
def subst(a,b):
    global base
    assert base.count(a)==1,a
    base=base.replace(a,b)
subst("else 'frac-sparse','reference'","else g,'reference'")
subst("f'{g}.json'","(('frac-sparse' if g=='large' else g)+'.json')")
subst('    counts=[','    if method=="external":z=external(c,s,g,budget,names,classes,edges,timing_paths,raw)\n    counts=[')
subst("if method!='balanced':","if method not in ('balanced','external'):")
subst("x_high='11'","x_high=('19' if g=='large' else '11')")
subst("y_high='11'","y_high=('19' if g=='large' else '11')")
ns=dict(__file__=str(ROOT/'phase14/partitioning/exchange.py'),external=external)
exec(compile(base,ns['__file__'],'exec'),ns)
ns.update(OUT=OUT,bench=bench,folder=folder)
assignment=ns['assignment']

