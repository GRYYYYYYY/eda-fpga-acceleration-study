"""Aggregate strata and cross-check the Phase 3 contracts against separate full oracles."""
from pathlib import Path
import json,gzip,sys
from statistics import median
from collections import defaultdict,Counter
from verify import rows,pct,qs
def analyze(root,d):
    out={};src=root/'variants01';arms=('axis-fixed','axis-closure','axis-boundary','axis-rejoin','axis-full','cut-certified','cut-cached')
    for a in arms:
        contract=a.split('-')[0]
        gold={(r['index'],r['inverse']):r for p in (root/'side-truth01').glob(f'{d}-{contract}-*.gz') for r in rows(p)}
        assert len(gold)==2*(len(json.load(open(f'phase4/inputs/{d}.json'))['transactions'])+(100 if contract=='cut' else 0))
        times=defaultdict(list);mismatches=[];cold=[]
        for s in (1,7,23):
            log=iter(rows(src/f'{d}-{a}-{s}.gz'));cold.append(next(log)['cold_ns']/1e6);visited=set()
            for r in log:
                key=r['index'],r['inverse'];g=gold[key]
                if any(r[k]!=g[k] for k in ('hash','bh','rh','born','retired')) or not r['rollback']:mismatches.append([s,*key])
                visited.add(key)
                if not r['inverse']:times[r['index']].append(r['wall_ns']/1e6)
            assert visited==gold.keys()
        active=[j for j in times if gold[j,0]['born'] or gold[j,0]['retired']]
        out[a]=dict(active=len(active),active_ms=qs([median(times[j]) for j in active]),failures=mismatches,cold_ms=median(cold))
    return out

def stratify(root,d,stress):
    ds=d+('-stress' if stress else '')
    stats=list(rows(root/'records02'/f'{ds}.gz'));models=stats[:4];info={v['index']:v for v in stats[4:]}
    logs=root/('final-stress01' if stress else 'final-tech01')
    truth=root/('stress01' if stress else 'paired01')
    gold={v['index']:v for v in rows(truth/f'{d}-oracle-1.gz') if v.get('inverse')==0}
    cfg=json.load(open(f'phase4/inputs/{ds}.json'));groups=defaultdict(list)
    for j,r in gold.items():
        h=info[j];groups['all'].append(j)
        groups['active' if r['born'] or r['retired'] else 'quiet'].append(j)
        groups['density '+('<=10' if r['density']<=10 else '11-50' if r['density']<=50 else '>50')].append(j)
        groups['objects '+('1' if r['batch']==1 else '2-8' if r['batch']<=8 else '>8')].append(j)
        groups['blocker incidence '+('0' if h['blockers']==0 else '1-4' if h['blockers']<=4 else '>4')].append(j)
        groups['partial candidates '+('0' if h['fragmented']==0 else '1-4' if h['fragmented']<=4 else '>4')].append(j)
        groups['operation '+r['kind']].append(j)
        groups['marker delta '+('0' if not (r['born'] or r['retired']) else '1-4' if len(r['born'])+len(r['retired'])<=4 else '>4')].append(j)
    timers={}
    for arm in ('dependency','frontier'):
        t=defaultdict(list)
        for seed in (1,7,23):
            for r in rows(logs/f'{d}-{arm}-{seed}.gz'):
                if r.get('inverse')==0:t[r['index']].append(r['wall_ns']/1e6)
        timers[arm]=t
    results={}
    for tag,ids in groups.items():
        active=[j for j in ids if j in set(groups['active'])]
        results[tag]=dict(n=len(ids),active=len(active),active_ms={a:qs([median(t[j]) for j in active]) for a,t in timers.items()},
                          invalid_p50_p95_p99_max={a:[*qs([info[j]['invalid'][a][0] for j in ids]),max(info[j]['invalid'][a][0] for j in ids)] for a in 'ABCD'},
                          lookup_ns_p50={a:median(info[j]['invalid'][a][1] for j in ids) for a in 'ABCD'})
    unique=len({json.dumps(cfg['transactions'][j][2],sort_keys=True) for j in groups['active']})
    return dict(models=models,strata=results,unique_active_commands=unique,distinct_active_deltas=len({(str(gold[j]['born']),str(gold[j]['retired'])) for j in groups['active']}))
if __name__=='__main__':
    root,out=map(Path,sys.argv[1:]);data={}
    for design in ('fifo1','eth_miim'):
        data[design]=dict(side=analyze(root,design),tech=stratify(root,design,False),stress=stratify(root,design,True))
    with out.open('x') as f:json.dump(data,f,indent=1)
