"""Public denominators, paired design rows, diagnostics and cost accounting."""
from collections import Counter,defaultdict
from statistics import median
from driver import *
def main():
    result=OUT/'results'
    rows=[];screen=[];elig=['free','hash','comm','local-stock','local','joint']
    for p in sorted((result/'native').glob('*/receipt.json')):
        r=json.loads(p.read_bytes());c=r['c'];s=r['seed'];arm=r['arm'];d=p.parent
        if arm not in elig:continue
        base=json.loads((folder(c,s,'free')/'receipt.json').read_bytes())
        method='local' if arm in ['local-stock','joint'] else arm
        part=json.loads((OUT/'partitions'/f'{c}-{s}-{method}.json').read_bytes()) if method!='free' else None
        log=read(d/'console.log.gz').decode(errors='replace');info={k:r[k] for k in ('c','seed','arm','pack','place','route','cpd','wl','util','rss','wall')}
        wall=r['wall']
        if part:
            wall+=part['seconds']+base['wall']
            if arm=='joint':
                wall+=json.loads((folder(c,s,'local')/'receipt.json').read_bytes())['wall']+json.loads(read(result/f'feedback-{c}-{s}.json.gz'))['seconds']
            _,w,groups=physical(d,c);loc=positions(d,c)
            contracted={a:part['group_layers'][n] for n,atoms in part['groups'].items() for a in atoms}
            assert all(contracted[a]==loc[n][2] for n,atoms in groups.items() for a in atoms),(c,s,arm)
            info.update(moves=len(part['exchanges']),before=part['before'],after=part['after'],groups=len(groups),contract_matches=sum(map(len,groups.values())),partition_s=part['seconds'])
        info['as_run_pipeline_s']=wall
        rows.append(info)
    for p in sorted((OUT/'certificates').glob('*.json.gz')):
        data=json.loads(read(p))
        if not isinstance(data,dict) or 'nets' not in data:continue
        r=json.loads((result/'native'/p.name[:-8]/'receipt.json').read_bytes())
        screen.append(dict(c=r['c'],seed=r['seed'],arm=r['arm'],place=data['place'],rr=data['rr'],nets=len(data['nets']),cuts=len(data['tests']),deficient=sum(len(t['members'])>t['flow_lower_bound'] for t in data['tests']),hall=int(bool(data['entry_cut'])),overloaded=len(data['independent_path_contention']),**data['counts']))
    dump(result/'compilations.json',rows);dump(result/'screens.json',screen)
    for arm in elig:
        subset=[r for r in rows if r['arm']==arm];print(arm,len(subset),sum(r['route'] for r in subset),'new holdout',sum(r['route'] for r in subset if r['c'] in ['C3540','dalu','i9','apex2']),median(r['as_run_pipeline_s'] for r in subset))
    print('screens',len(screen),len({r['place'] for r in screen}),{k:sum(r[k] for r in screen) for k in ['nets','cuts','hall','deficient','fixed_unreachable','relaxed_unreachable']})
if __name__=='__main__':main()
