"""Recompute endpoints and realized costs from immutable receipts; no inference."""
import csv
import json
import math
import re
import sys
from pathlib import Path
from statistics import mean
from pilot import P, ROOT, choice, read
from review import DIMENSIONS

def write_csv(path,rows):
    with path.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

def sign(gains,losses):
    n=gains+losses
    return min(1,2*sum(math.comb(n,i) for i in range(min(gains,losses)+1))/2**n)

def summarize(core,opened,exact,out):
    out.mkdir(parents=True,exist_ok=True)
    keys=read(ROOT/'evaluation/keys/answers.json')
    scores={}
    dims=[]
    receipts=[]
    items=[]
    results={}
    for run in [core,opened]:
        is_core=run==core
        mapping=read(run/'review-map.json')
        arms=P['arms'] if is_core else read(ROOT/'evaluation/open/preregister.json')['arms']
        for arm in arms:
            d=run/arm
            records=[read(f) for f in sorted((d/'calls').glob('*.json'))]
            train=[r for r in records if is_core and r['tag'].startswith(('base','proposal','probe','critic'))]
            total=sum(r['tokens'] for r in records)
            receipts.append(dict(study=run.name,arm=arm,calls=len(records),input=sum(r['input_tokens'] for r in records),
                output=sum(r['output_tokens'] for r in records),total=total,search_and_calibration=sum(r['tokens'] for r in train),
                active_seconds=round(sum(r['seconds'] for r in records),3),tool_calls=0,eda_seconds=0,
                at_output_limit=sum(r['stopped_limit'] for r in records)))
            files=sorted((d/'answers').glob('*.json')) if is_core else sorted(d.glob('O*.json'))
            ratings=[]
            arm_scores={}
            for f in files:
                item=read(f)
                tid=item['id']
                digest=mapping[str(f.relative_to(run))]
                reviewed=read(run/'review'/(digest+'.json'))
                codes=reviewed['dimensions']
                ratings.append((tid,codes))
                # A reason containing only digits or markup cannot explain an experimental contrast.
                reason=' '.join(reviewed['output'].splitlines()[1:])
                coherent_format=len(re.findall(r'[A-Za-z]{3,}',reason))>=3
                correct=choice(item['answer'])==keys[tid]['choice'] if is_core else None
                if is_core:
                    arm_scores[tid]=correct
                items.append(dict(study=run.name,arm=arm,id=tid,group=item.get('group','open'),
                    selected_choice=choice(item['answer']) if is_core else '',key=keys[tid]['choice'] if is_core else '',
                    correct=correct,review_has_words=coherent_format,review_id=digest,**codes))
            for group in (['ood','controlled','retention','case'] if is_core else ['open']):
                wanted=set(P[group]) if is_core else {t for t,_ in ratings}
                for dim in DIMENSIONS:
                    values=[scores[dim] for tid,scores in ratings if tid in wanted and scores[dim] is not None]
                    dims.append(dict(study=run.name,arm=arm,group=group,dimension=dim,n=len(values),
                                     mean=round(mean(values),3) if values else None))
            if is_core:
                scores[arm]=arm_scores
                results[arm]={g:sum(arm_scores[i] for i in P[g]) for g in ('ood','controlled','retention','case')}
    contrasts=[]
    for arm in P['arms']:
        for ref in ('A','B'):
            diffs=[int(scores[arm][i])-int(scores[ref][i]) for i in P['ood']]
            wins,losses=diffs.count(1),diffs.count(-1)
            contrasts.append(dict(arm=arm,reference=ref,wins=wins,losses=losses,ties=diffs.count(0),
                                  paired_delta=sum(diffs)/len(diffs),two_sided_sign_p=sign(wins,losses)))
    exact_keys=read(ROOT/'evaluation/keys/exact.json')
    matched={}
    for a in 'ABCD':
        f=read(exact/a/'cost.json')
        calls=[read(p) for p in (exact/a).glob('call-*.json')]
        assert f['training']+sum(x['input_tokens']+x['output_tokens'] for x in calls)==f['total']==12000
        ans={k:read(exact/a/(k+'.json'))['choice'] for k in exact_keys}
        matched[a]=dict(**f,answers=ans,correct=sum(v==exact_keys[k] for k,v in ans.items()))
    first_draw={r['tag'].split('-')[-1]:choice(r['output']) for r in
                (read(f) for f in (core/'B/calls').glob('*.json')) if r['tag'].startswith('draft-')}
    second_draw={r['tag'].split('-')[-1]:choice(r['output']) for r in
                (read(f) for f in (core/'B/calls').glob('*.json')) if r['tag'].startswith('sample-')}
    best=dict(first=sum(first_draw[t]==keys[t]['choice'] for t in P['ood']),
              selected=results['B']['ood'],oracle_upper_bound=sum(keys[t]['choice'] in (first_draw[t],second_draw[t]) for t in P['ood']))
    reviewer_cost={}
    for run in (core,opened):
        rows=[read(f) for f in (run/'review').glob('*.json')]
        reviewer_cost[run.name]=dict(unique_submissions=len(rows),input=sum(r['input_tokens'] for r in rows),
            output=sum(r['output_tokens'] for r in rows),seconds=round(sum(r['seconds'] for r in rows),3))
    summary=dict(core=results,contrast=contrasts,realized_match=matched,best_of_two=best,reviewer_cost=reviewer_cost)
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    write_csv(out/'paired-items.csv',items)
    write_csv(out/'dimension-means.csv',dims)
    write_csv(out/'cost.csv',receipts)

if __name__=='__main__':
    summarize(*map(Path,sys.argv[1:5]))
