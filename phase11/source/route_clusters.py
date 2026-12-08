"""Certify local egress up to *actual* receiving RR pins; keep each signal's tree."""
from collections import defaultdict
import argparse,gzip,json,subprocess,sys
from pathlib import Path
from native import P,CACHE,read
from rr import inventory
sys.path.insert(0,str(P/'oracle'))
from domain import cases,qnum
def run(tag,arm):
    label=tag+'-'+arm
    raw=(CACHE/(label+'.xml')).read_bytes()
    nodes,root=inventory(raw);adj=[set() for _ in nodes]
    output=defaultdict(list)
    for v,(kind,site,pin) in nodes.items():
        if kind=='OPIN' and pin and pin.startswith('clb.O['):output[site,qnum(pin)].append(v)
    for e in root.find('rr_edges'):adj[int(e.get('src_node'))].add(int(e.get('sink_node')))
    del root,raw
    path=CACHE/(label+'.adj')
    with path.open('w') as f:
        f.write(f'{len(nodes)} {sum(map(len,adj))}\n')
        f.write(' '.join(str(int(nodes[i][0] in ('CHANX','CHANY'))) for i in range(len(nodes)))+'\n')
        f.writelines(f'{a} {b}\n' for a,bs in enumerate(adj) for b in sorted(bs))
    queries=[];groups=[];plans=[]
    names=sorted((P/'results/local').glob(tag+'-*-'+(arm if arm in ('spread','profile') else 'sparse')+'.json.gz'))
    for file in names:
        _,c,ss,_=file.name.split('.')[0].split('-');seed=int(ss)
        records=json.loads(read(file));instances=cases(tag,c,seed)
        for row in records:
            i,w,_=instances[row['cluster']]
            if arm in ('sparse','spread','profile'):
                if row['status']!='SAT':continue
                w=row['witness'] or w
            opin={n:qnum(p) for p,n in w['opins'].items()}
            nets=sorted(i['ends'],key=lambda n:(-len(i['ends'][n]),n))
            plan=[]
            queries.append(str(len(nets)))
            for n in nets:
                roots=output[tuple(i['xyz']),opin[n]];ends=i['ends'][n]
                assert roots and ends
                queries.append(' '.join(map(str,[len(roots),len(ends),*roots,*ends])))
                plan.append((n,roots,ends))
            plans.append(plan);groups.append((c,seed,i['name']))
    binary=CACHE/'paths'
    proc=subprocess.run([binary,path],input='\n'.join(queries)+'\n',capture_output=True,text=True,check=True)
    lines=iter(proc.stdout.splitlines())
    rows=[]
    for (c,seed,cluster),plan in zip(groups,plans):
        assert int(next(lines))==len(plan)
        trees={};failed=[];occupied=set();cross=defaultdict(int)
        for name,roots,ends in plan:
            n,*pairs=map(int,next(lines).split())
            if n<0:failed.append(name);continue
            prev=dict(zip(pairs[::2],pairs[1::2]));assert len(prev)==n
            assert not occupied.intersection(prev);occupied.update(prev)
            for v,p in prev.items():
                if p<0:assert v in roots
                else:
                    assert p in prev and v in adj[p]
                    if nodes[p][1][2]!=nodes[v][1][2]:cross[nodes[p][0]+'->'+nodes[v][0]]+=1
            for end in ends:
                v=end;seen=set()
                while v>=0:
                    assert v not in seen;seen.add(v);v=prev[v]
            trees[name]=pairs
        rows.append(dict(circuit=c,seed=seed,cluster=cluster,failed=failed,trees=trees,crossing=dict(cross)))
    assert list(lines)==[]
    dest=P/'results/paths';dest.mkdir(exist_ok=True)
    (dest/(label+'.json.gz')).write_bytes(gzip.compress(json.dumps(rows,separators=(',',':')).encode(),mtime=0))
    print(label,len(rows),'checked',sum(bool(r['failed']) for r in rows),'unresolved',flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('tag');p.add_argument('arms',nargs='+');a=p.parse_args()
    for arm in a.arms:run(a.tag,arm)
