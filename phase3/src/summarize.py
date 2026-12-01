"""Derive matched design/stratum percentiles from all the committed raw files."""
import csv,gzip,json,math,statistics,sys
from collections import defaultdict,Counter
from pathlib import Path
P=Path(__file__).resolve().parents[1]
R=P/'results'
def records(f):
    with gzip.open(f,'rt') as handle: return list(map(json.loads,handle))
def perc(x,q):
    v=sorted(x)
    return v[math.ceil(len(v)*q)-1]
def save(dir,name,rows):
    with (dir/(name+'.csv')).open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
def main(out):
    out.mkdir()
    tables=[];summary=[];stages=[];checks=[];native=[];valid=[];models=[]
    for design in ('uart','spi','spi-extra'):
        truth=records(R/f'{design}-truth01.jsonl.gz');base=truth[0];gold=truth[1:]
        fixture=json.loads((P/f'fixtures/{design}.json').read_text())
        samples=defaultdict(list);inits=defaultdict(list)
        for f in sorted([*(R/f'{design}-timed01').glob('*.gz'),*(R/f'{design}-tight01').glob('*.gz')]):
            data=records(f);header=data.pop(0);arm=header['arm'];seed=header['seed']
            assert header['hash']==base['hash'] and len(data)==2*len(gold)
            inits[arm].append(header['cold_ns'])
            failures=0
            for v in data:
                j=v['index'];inv=v['inverse'];g=gold[j]
                witness=g['rollback' if inv else 'hash']
                failures+=not (v['hash']==witness and v['born']==g['retired' if inv else 'born'] and v['retired']==g['born' if inv else 'retired'])
                samples[arm,j,inv].append(v)
            checks.append(dict(design=design,arm=arm,seed=seed,epochs=len(data),mismatches=failures))
        for arm,init in inits.items():
            groups=defaultdict(list);prof=[];sweep_model=[];res_model=[]
            for j,g in enumerate(gold):
                active=bool(g['born'] or g['retired']);kind=g['kind']
                for inv in [0,1]:
                    reps=samples[arm,j,inv];assert len(reps)==5
                    dens=reps[0]['density_count'];direction='inverse' if inv else 'forward'
                    short='active' if active else 'quiet'
                    groups[short,direction].append(reps)
                    groups[short+'-'+kind,direction].append(reps)
                    groups[short+'-density-'+('low' if dens<=10 else 'medium' if dens<=50 else 'high'),direction].append(reps)
                    if active and not inv:
                        prof.extend(reps)
                        if arm=='boundary':
                            pkt=packets[design,j]
                            # Model one serialized dispatch at 8 GB/s effective, 10 us fixed.
                            # Keep all CPU work outside the nominated device region.
                            sweep_model.append(statistics.median((v['wall_ns']-v['geometry_ns']+pkt['packing_ns']+10000+(pkt['shape_bytes']+pkt['fragment_bytes'])/8+statistics.median(init)/len(gold)) for v in reps)/1e6)
                            res_model.append(statistics.median((v['decode_ns']+v['convert_ns']+v['commit_ns']+10000+pkt['resident_pack_ns']+pkt['resident_bytes']/8+statistics.median(init)/len(gold)) for v in reps)/1e6)
            for (group,direction),data in groups.items():
                med=[statistics.median(x['wall_ns'] for x in reps)/1e6 for reps in data]
                byseed=defaultdict(list)
                for reps in data:
                    for i,v in enumerate(reps):byseed[i].append(v['wall_ns']/1e6)
                per_seed=[perc(v,.95) for v in byseed.values()]
                tables.append(dict(design=design,arm=arm,group=group,direction=direction,n=len(med),
                     p50_ms=perc(med,.5),p95_ms=perc(med,.95),p99_ms=perc(med,.99),
                     seed_p95_min=min(per_seed),seed_p95_max=max(per_seed),cold_median_ms=statistics.median(init)/1e6))
            total=sum(v['wall_ns'] for v in prof)
            for key in ('decode_ns','convert_ns','boundary_ns','query_ns','mutation_ns','geometry_ns','commit_ns','visited_edges','candidate_pairs','exact_evaluations','expanded'):
                stages.append(dict(design=design,arm=arm,field=key,p50=perc([v[key] for v in prof],.5),p95=perc([v[key] for v in prof],.95),share=sum(v[key] for v in prof)/total if key.endswith('_ns') else ''))
            if sweep_model:models.append(dict(design=design,query_p95_ms=perc(sweep_model,.95),resident_p95_ms=perc(res_model,.95),transactions=len(sweep_model)))
        counts=Counter((g['kind'],bool(g['born'] or g['retired']),bool(g['native_born'] or g['native_retired'])) for g in gold)
        summary.extend(dict(design=design,kind=k,projected_active=p,native_active=n,n=v) for (k,p,n),v in sorted(counts.items()))
        q=records(R/f'{design}-validate01.jsonl.gz')
        for seq in sorted({v['seq'] for v in q}):
            subset=[v for v in q if v['seq']==seq]
            for arm in subset[0]['match']:
                valid.append(dict(design=design,sequence=seq,arm=arm,epochs=len(subset),mismatches=sum(not all(v['match'][arm]) for v in subset)))
    for f in sorted(R.glob('*-native01.jsonl.gz')):
        v=records(f)
        for arm in {k['arm'] for k in v}:
            for mode in ['all','active-forward','quiet-forward']:
                sub=[x for x in v if x['arm']==arm and (mode=='all' or (not x['inverse'] and bool(x['born'] or x['retired'])==(mode=='active-forward')))]
                if not sub:continue
                times=[x['wall_ns']/1e6 for x in sub]
                native.append(dict(design=f.name[:-len('-native01.jsonl.gz')],arm=arm,group=mode,n=len(sub),p50_ms=perc(times,.5),p95_ms=perc(times,.95),p99_ms=perc(times,.99),errors=sum(not x['equal'] for x in sub),reasons=json.dumps(dict(Counter(x['metrics'].get('reason','native engine') for x in sub)),sort_keys=True)))
    for label,rows in [('latency',tables),('activity',summary),('stages',stages),('checks',checks),('native',sorted(native,key=lambda x:(x['design'],x['arm'],x['group']))),('whole_sets',valid),('bounds',models)]:save(out,label,rows)
if __name__=='__main__':
    packets={}
    for design in ('uart','spi','spi-extra'):
        for v in records(R/f'{design}-pack01.jsonl.gz'):packets[design,v['index']]=v
    main(Path(sys.argv[1]))
