"""Solve a frozen native cohort, write replayable success and failure certificates."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
from time import monotonic
from concurrent.futures import ProcessPoolExecutor
from inputs import P, design, original, remote, STOCK, FULL
from check import verify, config_bits
from search import Model
from cut import evaluate
from pysat.solvers import Solver


def save(path,obj):
    path.write_bytes(gzip.compress(json.dumps(obj,sort_keys=True,separators=(',',':')).encode(),mtime=0))


def drup(model,case,key,condition):
    """Certify UNSAT of the ungrounded superset with an external proof checker."""
    with Solver(name='g4',bootstrap_with=model.cnf,with_proof=True) as proofsolver:
        proofsolver.conf_budget(250000)
        if proofsolver.solve_limited() is not False:
            return None
        proof='\n'.join(proofsolver.get_proof())+'\n'
    prefix=P/'proofs'/(case+'-'+hashlib.sha256(key.encode()).hexdigest()[:12]+condition)
    with tempfile.TemporaryDirectory() as d:
        cnf=Path(d)/'model.cnf'
        log=Path(d)/'trace.drat'
        cnf.write_text(f'p cnf {model.pool.top} {len(model.cnf)}\n'+''.join(' '.join(map(str,c))+' 0\n' for c in model.cnf))
        log.write_text(proof)
        res=subprocess.run([os.environ.get('DRAT_TRIM','drat-trim'),cnf,log],capture_output=True,timeout=120)
        if res.returncode or b's VERIFIED' not in res.stdout:
            return None
        for path in (cnf,log):
            prefix.with_suffix('.'+path.name+'.gz').write_bytes(gzip.compress(path.read_bytes(),mtime=0))
        prefix.with_suffix('.log').write_bytes(res.stdout+res.stderr)
    return prefix.name


def one(case):
    rows,_,_,_,_=design(case)
    records=[]
    for cluster,(b,i) in rows.items():
        if i.get('ff'):
            raise ValueError('INCOMPLETE MODEL combinational batch; use realize.py for registered CLBs')
        w=original(b)
        w['init']=config_bits(i,w)
        verify(i,w,FULL)
        far=remote(i)
        bad=sorted(p for p,n in w['opins'].items() if n in far and int(p[3:-1]) not in STOCK)
        base=dict(case=case,cluster=cluster,remote=len(far),atoms=len(i['atoms']),outputs=len(i['sinks']),xyz=i['xyz'],
                  pack=i['pack'],place=i['place'],blif=i['blif'],scalar=len(far)<=12)
        def emit(cond,status,mask,witness=None,**kw):
            r=dict(base,condition=cond,status=status,mask=mask,**kw)
            if witness is not None:
                verify(i,witness,mask)
                r['witness']=witness
            records.append(r)
            return r
        emit('D','SAT',FULL,witness=w)
        if bad:
            emit('A','UNSAT',STOCK,certificate={'kind':'fixed-output-mask','pins':bad})
        else:
            emit('A','SAT',STOCK,reference='D')
        cut=evaluate(i,STOCK) if bad else None
        if not bad or cut:
            for cond in ('B-intact','C'):
                if cut:
                    emit(cond,'UNSAT',STOCK,certificate=cut)
                else:
                    emit(cond,'SAT',STOCK,reference='D')
            continue
        for grouped,cond in [(True,'B-intact'),(False,'C')]:
            if not grouped and records[-1]['status']=='SAT':
                emit(cond,'SAT',STOCK,reference='B-intact')
                break
            stats=[]
            for relay,budget in [(False,1),(True,8)]:
                t=monotonic()
                model=Model(i,STOCK,w,grouped,relay)
                build=monotonic()-t
                status,found,metrics=model.solve(budget)
                stats.append(dict(relays=relay,status=status,build_seconds=build,**metrics))
                if found:
                    emit(cond,'SAT',STOCK,witness=found,search=stats)
                    break
                if relay:
                    proof=drup(model,case,cluster,cond) if status=='UNSAT-unverified' else None
                    if proof:
                        emit(cond,'UNSAT',STOCK,certificate={'kind':'drat','prefix':proof},search=stats)
                    else:
                        emit(cond,'TIMEOUT' if status=='TIMEOUT' else 'UNKNOWN',STOCK,search=stats)
    folder=P/'results/oracle'
    folder.mkdir(exist_ok=True)
    save(folder/(case+'.json.gz'),records)
    from collections import Counter
    print(case,Counter((r['condition'],r['status']) for r in records),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('cases',nargs='+')
    args=parser.parse_args()
    with ProcessPoolExecutor(max_workers=4) as pool:
        list(pool.map(one,args.cases))
