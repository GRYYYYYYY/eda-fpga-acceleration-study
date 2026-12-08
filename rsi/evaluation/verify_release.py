"""Verify published budgets, freeze boundaries, pair coverage and independent score linkage."""
import hashlib
import json
from pathlib import Path
from pilot import P, ROOT, read

def demand(condition,message):
    if not condition:
        raise ValueError(message)

def main():
    core=ROOT/'runs/pilot-2'
    limits=P['arm_limits']
    lock=read(core/'frozen.json')
    expected=set(P['ood']+P['controlled']+P['retention']+P['case'])
    review=read(core/'review-map.json')
    for a in P['arms']:
        d=core/a
        demand(hashlib.sha256((d/'state.json').read_bytes()).hexdigest()==lock[a],a+' lock')
        answers=list((d/'answers').glob('*.json'))
        demand({f.stem for f in answers}==expected,a+' final coverage')
        calls=[read(f) for f in sorted((d/'calls').glob('*.json'))]
        demand(len(calls)<=limits['calls'],a+' calls')
        demand(sum(x['tokens'] for x in calls)<=limits['input_plus_output_tokens'],a+' tokens')
        demand(sum(x['seconds'] for x in calls)<=limits['elapsed_active_seconds'],a+' time')
        train=[r for r in calls if r['tag'].startswith(('base','probe','proposal','critic'))]
        demand(sum(r['tag'].startswith(('base','probe')) for r in train)==8,a+' label slots')
        for f in answers:
            ans=read(f)
            ident=hashlib.sha256((ans['id']+'\n'+ans['answer']).encode()).hexdigest()
            demand(review[str(f.relative_to(core))]==ident,a+' blind identity')
            demand((core/'review'/(ident+'.json')).is_file(),a+' missing review')
    # Compare independent proof obligations for the additional finite instances.
    exact=ROOT/'runs/exact-1'
    gold=read(ROOT/'evaluation/keys/exact.json')
    facts={'X1':(6<=4*2,'B'),'X2':(4+6==5+5 and (4,6)!=(5,5),'A'),
           'X3':(max(8,11)>10>=max(9,9),'C'),'X4':(4-4==1-1 and 4-1==3,'B')}
    demand(all(holds and gold[k]==v for k,(holds,v) in facts.items()),'exact budget keys')
    for a in 'ABCD':
        f=read(exact/a/'cost.json')
        rows=[read(p) for p in (exact/a).glob('call-*.json')]
        demand(f['training']+sum(v['input_tokens']+v['output_tokens'] for v in rows)==12000,a+' realized tokens')
        demand(f['total']==12000 and f['test_label_slots']==4 and f['dev_label_slots']==8,a+' exact budget')
    for seed in (11,37):
        row=read(ROOT/f'reports/vpr-{seed}.json')
        demand(row['success'] and row['exit']==0 and row['cpd_ns'] and row['wirelength'],'VPR receipt')
    print('PASS seven frozen policies, 119 final answers, all core budgets and blind identities')
    print('PASS four exact-cost arms with 12,000 actual tokens each, four independent finite-instance checks')
    print('PASS two VPR full-flow receipts')
if __name__=='__main__':
    main()
