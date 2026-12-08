"""Time standalone policies on identical fixed proposals; heuristics may defer."""
import csv,gzip,json,re,resource,sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from time import monotonic
from native import P,read
sys.path.insert(0,str(P/'oracle'))
from domain import Fabric,cases,qnum,slot
from checker import verify
from solver import capacity,permute,Cover
from partition import decide
def measure(file):
    _,c,seed_s,_=file.name.split('.')[0].split('-');seed=int(seed_s)
    records=json.loads(read(file));start=monotonic();f=Fabric('frac');instances=cases('frac',c,seed);setup=monotonic()-start
    mask=f.mask['sparse'];base=P/'results/native'/f'frac-{c}-{seed}-direct'
    log=read(base/'console.log.gz').decode()
    pack_s=float(re.search(r'# Packing took ([.\d]+)',log)[1]);native=json.loads((base/'receipt.json').read_text())
    out=[]
    for r in records:
        i,w,_=instances[r['cluster']];truth=r['status'];far=set(i['far'])
        methods=['scalar','grouped','owner','permutation','molecules','local-routing','exact','hybrid']
        for method in (methods if seed==1 else methods[::-1]):
            t=monotonic();nodes=conflicts=0;v=None;timeout=False;checked=0.;fallback=False
            if method=='scalar':result='PASS' if len(far)<=len(mask) else 'REJECT'
            elif method=='grouped':
                demand=Counter(slot(f.owners[qnum(p)]) for p,n in w['opins'].items() if n in far)
                limits=Counter(slot(f.owners[q]) for q in mask)
                result='PASS' if all(a<=b for a,b in zip(sorted(demand.values(),reverse=True),sorted([limits[s] for s in f.slots],reverse=True))) else 'REJECT'
            elif method=='owner':result='REJECT' if capacity(f,i,mask) else 'PASS'
            elif method=='permutation':
                v,stats=permute(f,i,w,mask);nodes=stats['nodes'];result='SAT' if v else 'DEFER'
            elif method in ('molecules','local-routing'):
                status,v,stats=Cover(f,i,mask,relay=(method=='local-routing')).solve(.07)
                nodes=stats.get('decisions',0);conflicts=stats.get('conflicts',0);timeout=status=='TIMEOUT'
                result='SAT' if v else 'DEFER'
            elif method=='exact':
                v,cert,stats=decide(f,i,mask);nodes=stats['nodes'];result='SAT' if v else 'REJECT'
                assert bool(v)==(truth=='SAT') and (v or cert)
            else:
                m=r['metrics'];result='SAT' if truth=='SAT' else 'REJECT';fallback=r['method'] in ('partition','exact')
                elapsed=m['seconds'];nodes=sum(m.get(k,{}).get('nodes',m.get(k,{}).get('decisions',0)) for k in ('permutation','bounded','exact'))
                conflicts=sum(m.get(k,{}).get('conflicts',0) for k in ('bounded','exact'))
            if method!='hybrid':elapsed=monotonic()-t
            if v:
                t0=monotonic();verify(f.g,i,v,mask);checked=monotonic()-t0
            out.append(dict(circuit=c,seed=seed,cluster=i['name'],method=method,truth=truth,result=result,
                false_reject=int(result=='REJECT' and truth=='SAT'),false_accept=int(result in ('PASS','SAT') and truth=='UNSAT'),
                rejected_unsat=int(result=='REJECT' and truth=='UNSAT'),timeout=int(timeout),fallback=int(fallback),
                repair=int(result=='SAT' and not r['metrics']['fixed']),search_nodes=nodes,backtracking=conflicts,seconds=elapsed,
                witness_check_seconds=checked,process_peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                case_setup_seconds=setup,native_pack_seconds=pack_s,native_full_seconds=native['seconds']))
    print(c,seed,len(out),flush=True)
    return out
if __name__=='__main__':
    files=sorted((P/'results/local').glob('frac-*-sparse.json.gz'))
    with ProcessPoolExecutor(4) as ex, (P/'results/methods.csv').open('w') as fp:
        writer=None
        for batch in ex.map(measure,files):
            if writer is None:writer=csv.DictWriter(fp,fieldnames=batch[0]);writer.writeheader()
            writer.writerows(batch)
