"""Return a physical witness, a checked certificate or an explicit unresolved status."""
import argparse,gzip,hashlib,json,signal
from xml.etree.ElementTree import ParseError
from collections import Counter,defaultdict,deque
from pathlib import Path
from domain import P,Fabric,cases,qnum
from native import CACHE
from rr import inventory
from study import solve_one
from checker import verify
def paths(i,w,nodes,root):
    adj=defaultdict(list)
    for e in root.find('rr_edges'):adj[int(e.get('src_node'))].append(int(e.get('sink_node')))
    used=set();trees={}
    for n,ends in sorted(i['ends'].items(),key=lambda p:(-len(p[1]),p[0])):
        p=next(qnum(q) for q,v in w['opins'].items() if v==n)
        roots=[a for a,x in nodes.items() if x==('OPIN',tuple(i['xyz']),f'clb.O[{p}]')]
        todo=deque(roots);pred={v:-1 for v in roots};target=set(ends)
        while todo and target:
            v=todo.popleft()
            for b in adj[v]:
                if b in used or b in pred:continue
                if b in target:target.remove(b);pred[b]=v
                elif nodes[b][0] in ('CHANX','CHANY'):pred[b]=v;todo.append(b)
        if target:return None
        tree={}
        for v in ends:
            while v>=0 and v not in tree:tree[v]=pred[v];v=pred[v]
        assert used.isdisjoint(tree);used.update(tree);trees[n]=tree
    return trees,adj
def run(a):
    if a.fabric not in ('frac','simple'):return dict(status='INCOMPLETE_MODEL',reason='uncalibrated local fabric')
    tag=a.fabric;f=Fabric(tag);arm=a.arm
    if arm not in set(f.mask)|({'sb'} if tag=='frac' else set()):return dict(status='INCOMPLETE_MODEL',reason='unqualified crossing mechanism')
    from audit import case,net_paths
    from fabric import expand,check_echo
    from native import read
    fresh=expand(P/'architectures'/(tag+'.xml'))
    assert all(fresh[key]==f.g[key] for key in fresh),'local graph differs from XML'
    echo=next((P/'results/native').glob(tag+'-*-base-export/pb_graph.echo.gz'))
    assert check_echo(fresh,read(echo))==f.g['verification']
    rows,post,coords,pads=case(tag,a.circuit,a.seed,a.case_dir,a.blif)
    i,w,_=rows[a.cluster]
    meta=json.loads((P/'architectures'/f'{tag}-{arm}.json').read_text())
    rr=(CACHE/f'{tag}-{arm}.xml').read_bytes()
    assert hashlib.sha256(rr).hexdigest()==meta['sha256'],'RR digest'
    verify(f.g,i,w,f.mask['direct'])
    result=dict(instance=i,rr_sha256=meta['sha256'],fabric=tag,arm=arm)
    mask=f.mask[arm] if arm in ('sparse','spread','profile') else f.mask['direct']
    if i['ff'] and any(n in i['far'] and qnum(q) not in mask for q,n in w['opins'].items()):
        if not a.case_dir and a.circuit=='tenff' and arm=='sparse':
            from registered import check
            _,_,proof=check(a.seed)
            return dict(result,status='UNSAT',certificate=dict(kind='saturated-registered-Q',**{k:proof[k] for k in ('wide','remote','wide_accessible')}))
        return dict(result,status='INCOMPLETE_MODEL',reason='unqualified sequential repacking')
    if not i['ff'] and arm in ('sparse','spread','profile'):
        rec=solve_one(f,i,w,arm,'public-'+hashlib.sha256(json.dumps(i,sort_keys=True).encode()).hexdigest()[:20])
        if rec['status'] in ('UNKNOWN','TIMEOUT') and i['atoms']:
            from residual import assign,refute_saturated
            k=max(len(atom['inputs']) for atom in i['atoms'].values())
            cert=refute_saturated(f,i,mask,k)
            if cert and assign(f,i,mask)[0] is None:return dict(result,status='UNSAT',certificate=cert)
        if rec['status']!='SAT':return dict(result,status=rec['status'],certificate=rec['certificate'])
        w=rec['witness'] or w
    verify(f.g,i,w,mask)
    from input_boundary import bind,terminals
    folder=a.case_dir or P/'results/native'/f'{tag}-{a.circuit}-{a.seed}-direct'
    arrivals,ideal=terminals(folder,a.circuit)
    w,incoming=bind(f,i,w,post[a.cluster],arrivals,ideal)
    verify(f.g,i,w,mask)
    nodes,root=inventory(rr)
    for pin,v in incoming.items():
        if v!='ideal':assert nodes[v]==('IPIN',tuple(i['xyz']),'clb.'+pin[1:])
    built=paths(i,w,nodes,root)
    if built is None:return dict(result,status='UNKNOWN',reason='no checked physical path assignment')
    trees,adj=built
    cross=Counter(nodes[b][0]+'->'+nodes[v][0] for tree in trees.values() for v,b in tree.items()
                  if b>=0 and nodes[b][1][2]!=nodes[v][1][2])
    recorded={n:[v for pair in tree.items() for v in pair] for n,tree in trees.items()}
    net_paths(i,w,dict(failed=[],trees=recorded,crossing=dict(cross)),nodes,adj,post,coords,pads)
    return dict(result,status='SAT',witness=w,incoming_rr=incoming,rr_trees=trees)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['fabric','circuit','cluster','arm']:p.add_argument('--'+k,required=True)
    p.add_argument('--seed',type=int,default=1);p.add_argument('--case-dir',type=Path);p.add_argument('--blif',type=Path)
    p.add_argument('--timeout',type=int,default=120);p.add_argument('--out',type=Path)
    a=p.parse_args()
    def expired(*args):raise TimeoutError()
    signal.signal(signal.SIGALRM,expired)
    try:
        if a.timeout<=0:raise ValueError('timeout must be positive')
        signal.alarm(a.timeout);res=run(a)
    except TimeoutError:res=dict(status='TIMEOUT')
    except (FileNotFoundError,gzip.BadGzipFile,EOFError,ParseError,ValueError,KeyError,IndexError,StopIteration,AssertionError) as exc:
        res=dict(status='INCOMPLETE_MODEL' if 'INCOMPLETE' in str(exc) else 'INVALID_INPUT',reason=str(exc))
    finally:signal.alarm(0)
    text=json.dumps(res,indent=2)+'\n'
    if a.out:a.out.write_text(text)
    else:print(text,end='')
