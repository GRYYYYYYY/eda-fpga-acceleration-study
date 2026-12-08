"""Replay every condition from raw inputs, verify references and independently refute the cut."""
import argparse
from collections import defaultdict
from functools import lru_cache
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
from inputs import P,STOCK,FULL,design,original,remote
from check import verify,need,config_bits


def verify_drat(inst, mask, native, case, cluster, condition, certificate):
    """Regenerate the ungrounded relaxation and independently check its proof."""
    from search import Model
    prefix = case + '-' + hashlib.sha256(cluster.encode()).hexdigest()[:12] + condition
    need(certificate['prefix'] == prefix, 'DRAT instance key')
    model = Model(inst, mask, native, grouped=condition == 'B-intact', relays=True)
    dimacs = f'p cnf {model.pool.top} {len(model.cnf)}\n'
    dimacs += ''.join(' '.join(map(str, clause)) + ' 0\n' for clause in model.cnf)
    base = P / 'proofs' / prefix
    archived = gzip.decompress(base.with_suffix('.model.cnf.gz').read_bytes())
    need(archived == dimacs.encode(), 'DRAT formula differs from reconstructed model')
    with tempfile.TemporaryDirectory() as directory:
        cnf = Path(directory) / 'model.cnf'
        trace = Path(directory) / 'trace.drat'
        cnf.write_bytes(archived)
        trace.write_bytes(gzip.decompress(base.with_suffix('.trace.drat.gz').read_bytes()))
        result = subprocess.run([os.environ.get('DRAT_TRIM', 'drat-trim'), cnf, trace],
                                capture_output=True, timeout=120)
        need(result.returncode == 0 and b's VERIFIED' in result.stdout, 'invalid DRAT proof')


def refute(inst,mask):
    good=sum(1 for j in range(10) if 2*j in mask)
    need(all((p in mask)==((p^1) in mask) for p in range(20)),'mask')
    atoms=inst['atoms']
    far=remote(inst)
    atoms0=tuple(sorted(atoms))
    # Enumerate *packable* inaccessible subclusters by adding one entire site
    # at a time. Then try to construct the accessible sites in descending
    # input-size order. This checker does not read the generator's DP table.
    choices=[frozenset([a]) for a in atoms0]
    for j,a in enumerate(atoms0):
        for b in atoms0[:j]:
            if len(set(atoms[a]['inputs']+atoms[b]['inputs']))<=5:
                choices.append(frozenset((a,b)))
    reachable={frozenset()}
    for _ in range(10-good):
        reachable.update({s|pair for s in reachable for pair in choices if s.isdisjoint(pair)})
    @lru_cache(None)
    def fits(items,slots):
        if len(items)<=slots:
            return True
        if len(items)>2*slots:
            return False
        a,*others=items
        if fits(tuple(others),slots-1):
            return True
        return any(len(a|b)<=5 and fits(tuple(others[:j]+others[j+1:]),slots-1) for j,b in enumerate(others))
    for s in reachable:
        items=[frozenset(atoms[a]['inputs']) for a in atoms0 if a not in s]
        items.extend(frozenset([a]) for a in s&far)
        if fits(tuple(sorted(items,key=lambda x:(-len(x),sorted(x)))),good):
            raise ValueError('counterexample to optimistic infeasibility cut')
    return len(reachable)


def replay(path):
    data=json.loads(gzip.decompress(path.read_bytes()))
    cases={r['case'] for r in data}
    need(len(cases)==1,'mixed cases')
    case=next(iter(cases))
    rows=design(case)[0]
    grouped=defaultdict(dict)
    for r in data:
        grouped[r['cluster']][r['condition']]=r
    need(len(data)==4*len(rows) and grouped.keys()==rows.keys(),'inventory')
    proofs=[]
    for name,records in grouped.items():
        b,i=rows[name]
        native=original(b)
        native['init']=config_bits(i,native)
        need(records.keys()=={'A','B-intact','C','D'},'condition set')
        for cond in ('D','A','B-intact','C'):
            r=records[cond]
            mask=FULL if cond=='D' else STOCK
            need(tuple(r['mask'])==mask and r['pack']==i['pack'] and r['place']==i['place'] and r['blif']==i['blif'],'input identity')
            if r['status']=='SAT':
                obj=r
                seen=set()
                while 'reference' in obj:
                    need(obj['condition'] not in seen,'circular witness')
                    seen.add(obj['condition'])
                    obj=records[obj['reference']]
                w=obj['witness']
                verify(i,w,mask)
                if cond in ('A','D'):
                    need(w==native,'fixed witness')
                if cond=='B-intact':
                    def groups(w):
                        d=defaultdict(set)
                        for a,(p,rot) in w['atoms'].items():
                            d[p.split('/')[1]].add((a,len(rot)))
                        return {frozenset(g) for g in d.values()}
                    need(groups(w)==groups(native),'changed intact group')
            elif r['status']=='UNSAT':
                cert=r['certificate']
                if cond=='A':
                    bad=sorted(p for p,n in native['opins'].items() if n in remote(i) and int(p[3:-1]) not in mask)
                    need(bad and cert==dict(kind='fixed-output-mask',pins=bad),'fixed certificate')
                elif cond=='C' or cert!=records['C'].get('certificate'):
                    if cert['kind']=='fracture-and-relay-cut':
                        need(cert['atoms']==sorted(i['atoms']) and cert['remote']==sorted(remote(i)) and cert['mask']==list(mask),'cut key')
                        count=refute(i,mask)
                        proofs.append(dict(case=case,cluster=name,reachable_inaccessible_subsets=count,**cert))
                    elif cert['kind']=='physical-pin-capacity':
                        need(len(remote(i))>len(mask) and cert==dict(kind='physical-pin-capacity',
                             required=len(remote(i)),available=len(mask)),'scalar bound')
                    elif cert['kind']=='drat':
                        verify_drat(i,mask,native,case,name,cond,cert)
                    else:
                        raise ValueError('unqualified certificate')
            else:
                need(r['status'] in ('TIMEOUT','UNKNOWN','INCOMPLETE MODEL'),'invalid outcome')
    return proofs


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('paths',nargs='+',type=Path)
    args=p.parse_args()
    for path in args.paths:
        proofs=replay(path)
        (P/'proofs'/(path.stem+'.cuts.json')).write_text(json.dumps(proofs,indent=2)+'\n')
        print(path.name,len(proofs),'verified sparse cuts',flush=True)
