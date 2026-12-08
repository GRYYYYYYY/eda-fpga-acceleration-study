"""Produce per-cluster paired outcomes and aggregate at the circuit and placement levels."""
import csv,gzip,hashlib,json,re,statistics,sys
from collections import Counter,defaultdict
from functools import lru_cache
from native import P,read
sys.path.insert(0,str(P/'oracle'))
from domain import Fabric,cases,slot
def digest(o):return hashlib.sha256(json.dumps(o,sort_keys=True).encode()).hexdigest()
def write(name,rows):
    with (P/'results'/name).open('w') as fp:
        w=csv.DictWriter(fp,fieldnames=list(dict.fromkeys(k for r in rows for k in r)));w.writeheader();w.writerows(rows)
def quart(x):
    if not x:return {}
    q=statistics.quantiles(x,n=4,method='inclusive') if len(x)>1 else [x[0]]*3
    return dict(median=statistics.median(x),q1=q[0],q3=q[-1])
@lru_cache(None)
def paths(tag,arm):
    return {(r['circuit'],r['seed'],r['cluster']):r for r in json.loads(read(P/'results/paths'/f'{tag}-{arm}.json.gz'))}
def main():
    out=[];groups=[];sols=[]
    for tag in ('frac','simple'):
        fabric=Fabric(tag);mask=fabric.mask['sparse']
        for file in sorted((P/'results/local').glob(tag+'-*-sparse.json.gz')):
            _,c,ss,_=file.name.split('.')[0].split('-');seed=int(ss);rows=cases(tag,c,seed)
            xy={}
            for l in read(P/'results/native'/f'{tag}-{c}-{seed}-direct'/(c+'.place.gz')).decode().splitlines():
                w=l.partition('#')[0].split()
                if len(w)==5 and w[-1].isdigit():xy[w[0]]=int(w[4])
            own={a:{r['cluster']:r for r in json.loads(read(file.with_name(f'{tag}-{c}-{seed}-{a}.json.gz')))} for a in (['spread','profile'] if tag=='frac' else ['spread'])}
            for r in json.loads(read(file)):
                n=r['cluster'];i,w,_=rows[n];k=(c,seed,n);m=r['metrics'];key=(tag,c,seed)
                def has(arm):return k in paths(tag,arm) and not paths(tag,arm)[k]['failed']
                assert has('direct') and has('sink') and (has('sparse')==(r['status']=='SAT'))
                sr=own['spread'][n]
                extra=next((v for v in json.loads(read(P/'results/residual.json.gz')) if v['cluster']==n and v['case']==f'{tag}-{c}-{seed}-spread.json.gz'),None)
                row=dict(fabric=tag,circuit=c,seed=seed,cluster=n,source_die=i['xyz'][2],atoms=len(i['atoms']),far=len(i['far']),exports=len(i['sinks']),
                    scalar=m['scalar'],original_sparse=m['fixed'],fixed_molecules=r['status'],sparse=r['status'],full='SAT',remote_sink='SAT',
                    switchbox='SAT' if tag=='frac' and has('sb') else 'unmeasured',direct_category='A' if r['status']=='SAT' else 'B',
                    alternative_category='D' if r['status']=='UNSAT' else 'A',proof=(r['certificate'] or {}).get('kind',''),
                    method=r['method'],moved=m.get('moved_atoms',''),changed_bindings=m.get('changed_bindings',''),wires=m.get('wire_luts',''),
                    original_fles=len({p.split('/')[1] for p,_ in w['atoms'].values()}),input_pins=len(w['banks']),local_arcs=len(w['arcs']),
                    mapping=digest({a:p for a,(p,rot) in w['atoms'].items()}),binding=digest(w['opins']),
                    obligations=digest({a:[(v,xy[v]) for v in sinks] for a,sinks in i['sinks'].items()}|{'__die__':i['xyz'][2]}),
                    vertical_owners=len({slot(fabric.owners[q]) for q in mask}),
                    accessible_pins=len(mask),sparse_seconds=m['seconds'],
                    spread_primary=sr['status'],spread_checked=extra['status'] if extra else sr['status'],
                    profile=own['profile'][n]['status'] if 'profile' in own else '')
                out.append(row)
            subset=[r for r in out if (r['fabric'],r['circuit'],r['seed'])==key]
            groups.append(dict(fabric=tag,circuit=c,seed=seed,clbs=len(subset),scalar_pass=sum(r['scalar'] for r in subset),
                sparse_feasible=sum(r['sparse']=='SAT' for r in subset),sparse_infeasible=sum(r['sparse']=='UNSAT' for r in subset),
                rescued=sum(not r['original_sparse'] and r['sparse']=='SAT' for r in subset),full_feasible=len(subset),far=sum(r['far'] for r in subset),
                spread_infeasible=sum(r['spread_checked']=='UNSAT' for r in subset),sink_rescue=sum(r['direct_category']=='B' for r in subset),
                design_mapping=digest(sorted(r['mapping'] for r in subset)),design_binding=digest(sorted(r['binding'] for r in subset)),
                design_obligation=digest(sorted(r['obligations'] for r in subset))))
    write('clusters.csv',out);write('designs.csv',groups)
    by=defaultdict(list)
    for r in csv.DictReader((P/'results/methods.csv').open()):by[r['method']].append(r)
    for name,rs in by.items():
        sols.append(dict(method=name,clbs=len(rs),feasible=sum(r['truth']=='SAT' for r in rs),infeasible=sum(r['truth']=='UNSAT' for r in rs),
            **{k:sum(int(r[k]) for r in rs) for k in ['false_reject','false_accept','rejected_unsat','timeout','fallback','repair','search_nodes','backtracking']},
            defer=sum(r['result']=='DEFER' for r in rs),**quart([float(r['seconds'])*1000 for r in rs])))
    write('method-summary.csv',sols)
    flow=[]
    for file in sorted((P/'results/flows').glob('*.json')):
        r=json.loads(file.read_text());p=r.get('pins',{});b=P/'results/native'/f"frac-{r['circuit']}-{r['seed']}-direct"
        log=read(b/'console.log.gz').decode()
        prefix=lambda s:float(re.search(r'# '+s+r' took ([.\d]+)',log)[1])
        flow.append(dict(circuit=r['circuit'],seed=r['seed'],arm=r['arm'],method=r['method'],decision=r['decision'],pack_ok=True,place_ok=True,
            repacked=r['repaired'],rejected_or_deferred=len(r['rejections']),source_pins=p.get('outputs',''),input_pins=p.get('inputs',''),
            pin_disagreements=p.get('wrong_inputs',0)+p.get('wrong_outputs',0) if p else '',cpd_ns=p.get('cpd_ns',''),wirelength=p.get('wirelength',''),
            vertical_edges=sum(p.get('crossing',{}).values()) if p else '',peak_channel=p.get('peak_utilization',''),pack_seconds=prefix('Packing'),place_seconds=prefix('Placement'),
            full_baseline_wall=r['original_full_flow_seconds'],prepare_seconds=r['prepare_seconds'],offline_seconds=r['offline_recorded_seconds'],native_reload_seconds=r.get('native_seconds',''),
            measured_stage_sum_seconds=r['original_full_flow_seconds']+(r.get('native_seconds',0) if r['method']!='full' else 0)+r['offline_recorded_seconds']+r['prepare_seconds']))
    write('flows.csv',flow)
    free=json.loads((P/'results/free-compile.json').read_text())
    result=dict(methods=sols,free={arm:sum(r['routed'] for k,r in free.items() if '-'+arm+'_' in k) for arm in ('sparse','spread')})
    for tag in ('frac','simple'):
        rs=[r for r in out if r['fabric']==tag];gs=[r for r in groups if r['fabric']==tag]
        result[tag]=dict(observations=len(rs),circuits=len({r['circuit'] for r in rs}),independent_benchmarks=len({r['circuit'] for r in rs}-{'four','ten'}),
            feasible=sum(r['sparse']=='SAT' for r in rs),scalar=sum(r['scalar'] for r in rs),fixed=sum(r['original_sparse'] for r in rs),
            spread=sum(r['spread_checked']=='SAT' for r in rs),
            distinct={k:len({(r['circuit'],r[k]) for r in rs}) for k in ('mapping','binding','obligations')},
            distinct_design={k:len({(r['circuit'],r[k]) for r in gs}) for k in ('design_mapping','design_binding','design_obligation')})
    (P/'results/summary.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
