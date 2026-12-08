"""Run local decisions. Physical RR terminal paths are checked by a separate stage."""
import argparse,gzip,hashlib,json,os,resource,subprocess,tempfile
from pathlib import Path
from time import monotonic
from domain import P,Fabric,cases,qnum,slot
from solver import Cover,capacity,permute,Solver
from checker import refute,verify
from partition import decide,audit,site_classes
def encode(obj):return json.dumps(obj,sort_keys=True,separators=(',',':')).encode()
def digest(obj):return hashlib.sha256(encode(obj)).hexdigest()
def drat(model,tag):
    with Solver(name='g4',bootstrap_with=model.cnf,with_proof=True) as s:
        s.conf_budget(300000)
        if s.solve_limited() is not False:return None
        proof='\n'.join(s.get_proof())+'\n'
    dimacs=f'p cnf {model.pool.top} {len(model.cnf)}\n'+''.join(' '.join(map(str,line))+' 0\n' for line in model.cnf)
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp);(d/'cnf').write_text(dimacs);(d/'proof').write_text(proof)
        res=subprocess.run([os.environ.get('DRAT_TRIM','drat-trim'),d/'cnf',d/'proof'],capture_output=True,timeout=120)
        if res.returncode or b's VERIFIED' not in res.stdout:return None
    for ext,data in [('cnf',dimacs.encode()),('drat',proof.encode()),('log',res.stdout+res.stderr)]:
        (P/'proofs'/(tag+'.'+ext+'.gz')).write_bytes(gzip.compress(data,mtime=0))
    return dict(kind='drat',prefix=tag,cnf_sha256=hashlib.sha256(dimacs.encode()).hexdigest())
def mismatch(i,w,mask):return sum(n in i['far'] and qnum(p) not in mask for p,n in w['opins'].items())
def solve_one(f,i,w,arm,ident):
    start=monotonic()
    mask=f.mask[arm];full=f.mask['direct'];verify(f.g,i,w,full)
    t=monotonic();bad=mismatch(i,w,mask);far=set(i['far'])
    demanded={}
    for p,n in w['opins'].items():
        if n in far:
            s=slot(f.owners[qnum(p)]);demanded[s]=demanded.get(s,0)+1
    counts=sorted((sum(q in mask and slot(v)==s for q,v in f.owners.items()) for s in f.slots),reverse=True)
    grouped=all(d<=k for d,k in zip(sorted(demanded.values(),reverse=True),counts))
    cert=capacity(f,i,mask)
    metrics=dict(filter_seconds=monotonic()-t,grouped=grouped,scalar=len(far)<=len(mask),hard_reject=bool(cert),fixed=bad==0)
    v=None;label=None
    if not bad:v=w;label='identity'
    elif cert:
        refute(f,i,mask,cert);label='cut'
    else:
        t=monotonic();v,m=permute(f,i,w,mask)
        metrics.update(permutation_seconds=monotonic()-t,permutation=m)
        if v:label='permutation'
        for role,relay,budget in [('bounded',False,0.12),('exact',True,8)]:
            if v:break
            if role=='exact' and site_classes(f,mask) is not None:
                t=monotonic();v,cert,details=decide(f,i,mask)
                metrics['exact']=dict(seconds=monotonic()-t,result='SAT' if v else 'UNSAT',**details)
                if cert:audit(f,i,mask,cert)
                label='partition'
                break
            t=monotonic();model=Cover(f,i,mask,relay);res,v,stats=model.solve(budget)
            metrics[role]=dict(seconds=monotonic()-t,result=res,**stats)
            label=role
            if role=='exact' and res=='UNSAT-unverified':
                cert=drat(model,ident)
    if v:verify(f.g,i,v,mask)
    metrics.update(seconds=monotonic()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    if v:
        metrics.update(moved_atoms=sum(v['atoms'][n][0]!=w['atoms'][n][0] for n in i['atoms']),
                       changed_arcs=sum(w['arcs'].get(p)!=x for p,x in v['arcs'].items())+len(w['arcs'].keys()-v['arcs'].keys()),
                       changed_bindings=sum(w['opins'].get(p)!=n for p,n in v['opins'].items()),
                       wire_luts=sum(m=='wire' for m in v['modes'].values()))
    return dict(status='SAT' if v else 'UNSAT' if cert else 'TIMEOUT' if metrics.get('exact',{}).get('result')=='TIMEOUT' else 'UNKNOWN',
        method=label,metrics=metrics,certificate=cert,witness=None if not v or v is w else v)
def run(tag,c,seed,arm):
    f=Fabric(tag);rows=[];name=f'{tag}-{c}-{seed}-{arm}'
    folder=P/'results/local';folder.mkdir(exist_ok=True)
    for k,(n,(i,w,_)) in enumerate(cases(tag,c,seed).items()):
        if i['ff']:r=dict(status='INCOMPLETE_MODEL',reason='sequential cohort')
        else:r=solve_one(f,i,w,arm,name+'-'+str(k))
        r.update(cluster=n,atoms=len(i['atoms']),far=len(i['far']),exports=len(i['sinks']),xyz=i['xyz'],
                 original_mapping=digest(w['atoms']),original_binding=digest(w['opins']),obligations=digest([i['sinks'],i['far'],i['xyz'][2]]))
        rows.append(r)
    (folder/(name+'.json.gz')).write_bytes(gzip.compress(encode(rows),mtime=0))
    from collections import Counter
    print(name,Counter((r['status'],r.get('method')) for r in rows),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['dev','held','spread']);p.add_argument('--jobs',type=int,default=4);a=p.parse_args()
    from concurrent.futures import ProcessPoolExecutor
    from cohort import dev,held
    todo=[]
    for seed in (1,7):
        order=dev if a.stage=='dev' else held if a.stage=='held' else dev+held
        for c in (order if seed==1 else order[::-1]):todo.append(('frac',c,seed,'spread' if a.stage=='spread' else 'sparse'))
        if a.stage=='dev':todo.append(('simple','four',seed,'sparse'))
    with ProcessPoolExecutor(a.jobs) as ex:
        futures=[ex.submit(run,*t) for t in todo]
        for job in futures:job.result()
