"""Independently replay archived deltas and compare complete queryable identities each epoch."""
from collections import defaultdict,Counter
from pathlib import Path
from statistics import median
from math import ceil
import json,gzip,sys
from hashlib import sha256

def rows(p):
    with gzip.open(p,'rt') as f:yield from map(json.loads,f)

def pct(a,v):return sorted(a)[max(0,ceil(len(a)*v)-1)] if a else None
def qs(a):return [pct(a,i) for i in (.5,.95,.99)]
def keys(values):return set(map(tuple,values))
def digest(s):return sha256(repr(sorted(s)).encode()).hexdigest()
def run(root,out,oracle_root=None,arms=None):
    summary={}
    for d in ('fifo1','eth_miim'):
        g=list(rows((oracle_root or root)/f'{d}-oracle-1.gz'));base=keys(g[0]['initial'])
        truth={(r['index'],r['inverse']):r for r in g[1:-1]}
        active={j for (j,inv),r in truth.items() if not inv and (r['born'] or r['retired'])}
        summary[d]=dict(active=len(active),total=len(truth)//2,by_kind=dict(Counter(truth[j,0]['kind'] for j in active)),arm={})
        for arm in (arms or ('dependency','frontier','full','certified','empirical','collar')):
            times=defaultdict(list);fails=[];cold=[];rss=[];fbs=[];stages=defaultdict(list);epochs=0;tails=[]
            for seed in (1,7,23):
                src=iter(rows(root/f'{d}-{arm}-{seed}.gz'));header=next(src);live=keys(header['initial'])
                assert live==base;cold.append(header['cold_ns']/1e6);forward=[];seen=set()
                for r in src:
                    if 'final_rss_kib' in r:rss.append(r['final_rss_kib']);continue
                    j=r['index'];k=(j,r['inverse']);assert k not in seen;seen.add(k)
                    ref=truth[k];b,ret=keys(r['born']),keys(r['retired']);eb,er=keys(ref['born']),keys(ref['retired'])
                    well=ret<=live and not (b&live);live.difference_update(ret);live.update(b)
                    want=base if k[1] else (base-er)|eb
                    ok=live==want and b==eb and ret==er and digest(live)==r['hash']==ref['hash'] and well
                    if not ok:fails.append([seed,*k,len(live^want),len(b^eb),len(ret^er)])
                    epochs+=1;times[k].append(r['wall_ns']/1e6)
                    if not k[1] and j in active:
                        forward.append(r['wall_ns']/1e6)
                        fbs.append(int(bool(r['stats'].get('fallback')) or r['stats'].get('reason')=='fallback full'))
                        for key,v in r['stats'].items():
                            if isinstance(v,(int,float)):stages[key].append(v)
                assert seen==truth.keys()
                tails.append(pct(forward,.95))
            def subgroup(js,inv=0):return qs([median(times[j,inv]) for j in js])
            allj={j for j,inv in truth if not inv}
            summary[d]['arm'][arm]=dict(active_ms=subgroup(active),quiet_ms=subgroup(allj-active),inverse_active_ms=subgroup(active,1),
                grouped={kind:subgroup([j for j in active if truth[j,0]['kind']==kind]) for kind in summary[d]['by_kind']},
                tails_ms=tails,cold_ms=median(cold),rss_kib=max(rss),mismatches=fails,epochs=epochs,fallback_active=sum(fbs)//3,
                stages_p50_p95={k:[pct(v,.5),pct(v,.95)] for k,v in stages.items()})
    with out.open('x') as f:json.dump(summary,f,indent=1)
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]) if len(sys.argv)>3 else None,sys.argv[4:] or None)
