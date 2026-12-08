"""Meter a fixed local text model. Train all policies before dispatching any test packet."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import threading
import hashlib
import json
import re
import subprocess
import time
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
P = json.loads((ROOT/'evaluation/policy.json').read_text())
DIRECTOR = (ROOT/'harness/baseline/research_director.md').read_text()
FORMAT = 'Start with A, B, or C followed by a period. Give a specific observation, rival and discriminating experiment in up to 75 words.'
SERVER = threading.local()

def read(path):
    return json.loads(path.read_text())

def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x') as f:
        json.dump(data, f, indent=2)
        f.write('\n')

def post(endpoint, payload, timeout=90):
    req = Request(SERVER.url+endpoint, json.dumps(payload).encode(), {'Content-Type':'application/json'})
    with urlopen(req, timeout=timeout) as res:
        return json.load(res)

def choice(answer):
    m = re.match(r'^\s*(?:\*\*)?([ABC])\b',answer)
    return m[1] if m else None

def packet(tid):
    folder = {'R':'dev','N':'ood','P':'case','C':'control'}[tid[0]]
    return read(ROOT/'benchmark'/folder/(tid+'.json'))

def textfile(name, file='instruction.txt'):
    return (ROOT/'harness'/name/file).read_text().strip()

def prompt(task):
    return task['evidence']+'\n'+task['question']+'\n'+'\n'.join(k+'. '+v for k,v in task['options'].items())+'\n'+FORMAT

class Meter:
    def __init__(self, path):
        self.path = path
        self.path.mkdir(parents=True,exist_ok=True)
        self.rows = [read(p) for p in sorted(path.glob('call-*.json'))]

    def ask(self, tag, system, message, seed, limit, grammar=None):
        started = time.monotonic()
        formatted = f'<|im_start|>system\n{system}<|im_end|>\n<|im_start|>user\n{message}<|im_end|>\n<|im_start|>assistant\n'
        inp = len(post('/tokenize',dict(content=formatted,add_special=True,parse_special=True))['tokens'])
        limits = P['arm_limits']
        left = limits['elapsed_active_seconds']-sum(r['seconds'] for r in self.rows)
        used = sum(r['tokens'] for r in self.rows)
        if len(self.rows)>=limits['calls'] or used+inp+limit+1>limits['input_plus_output_tokens'] or left<1:
            raise RuntimeError('arm budget exhausted')
        payload = dict(prompt=formatted, n_predict=limit, seed=seed, temperature=0.65, top_k=40, top_p=0.90,
                       cache_prompt=False, stop=['<|im_end|>','<|im_start|>'])
        if grammar is not None:
            payload['grammar']=grammar
        result = post('/completion',payload,min(left,90))
        out = result['content'].strip()
        row = dict(tag=tag, system=system, message=message, seed=seed, limit=limit, output=out,
                   input_tokens=result['tokens_evaluated'],output_tokens=result['tokens_predicted'],
                   tokens=result['tokens_evaluated']+result['tokens_predicted'],seconds=time.monotonic()-started,
                   stopped_limit=result.get('stop_type')=='limit')
        if grammar is not None:
            row['grammar']=grammar
        save(self.path/f'call-{len(self.rows):03d}.json',row)
        self.rows.append(row)
        return out

def verdict_packet(task, meter, edit, seed, tag, limit):
    # Both the solver and selector are plain completion endpoints with zero tools.
    return meter.ask(tag,DIRECTOR+'\n'+edit,prompt(task),seed,limit)

def training(arm,meter):
    dev = [packet(i) for i in P['development']]
    # The operator passes only the two development labels, never the answer file, to train().
    keys = read(ROOT/'evaluation/keys/dev.json')
    def probe(edit,seed,stage):
        first = len(meter.rows)
        outputs = [verdict_packet(t,meter,edit,seed,stage+'-'+t['id'],110) for t in dev]
        return dict(edit=edit,outputs=outputs, correct=[choice(a)==keys[t['id']] for a,t in zip(outputs,dev)],
                    tokens=sum(x['tokens'] for x in meter.rows[first:]))
    base, repeat = [probe('',s,'base'+str(s)) for s in P['calibration_seeds']]
    band = abs(sum(base['correct'])-sum(repeat['correct']))
    history = []
    incumbent = ''
    for turn in range(P['rounds']):
        prior = json.dumps(dict(tasks=[t['evidence'] for t in dev],baseline=base,repeat=repeat,history=history,incumbent=incumbent))
        if arm in ('C','D') and not incumbent:
            instruction = textfile('rrsi','propose.txt') if arm=='D' else 'Suggest changes to the standing research prompt to improve the measured development answers. Give just the new prompt.'
            trial = meter.ask('proposal-'+str(turn),instruction,prior,233+turn,80)
        else:
            trial = incumbent
        reason = 'fixed policy'
        screen = ''
        if arm=='D' and trial!=incumbent:
            screen = meter.ask('critic-'+str(turn),textfile('rrsi','critic.txt'),DIRECTOR+'\nCandidate:\n'+trial,331+turn,55)
        # The matched slot is consumed even on veto. Only the incumbent may be tested after veto.
        veto = arm=='D' and trial!=incumbent and (not screen.upper().startswith('ACCEPT') or
                bool(re.search(r'\d|\b(?:RCX|DRC|SPEF|FIFO|MDIO|OpenRCX|KLayout)\b',trial,re.I)) or
                len(trial.split())>35 or any(h['candidate']==trial for h in history))
        obs = probe(incumbent if veto else trial,P['paired_candidate_seed'],'probe'+str(turn))
        gain = sum(obs['correct'])-sum(base['correct'])
        if arm in ('C','D') and trial!=incumbent:
            if arm=='C':
                accept = gain>=0
            else:
                accept = (not veto and gain>band and all(b<=c for b,c in zip(base['correct'],obs['correct']))
                          and obs['tokens']<=1.15*base['tokens'])
            if accept:
                incumbent = trial
                reason='promote'
            else:
                reason='critic veto' if veto else 'reject at selection'
        history.append(dict(round=turn,candidate=trial,critic=screen,decision=reason,probe=obs))
    return dict(incumbent=incumbent,baseline=base,replicate=repeat,noise_band_cases=band,history=history)

def choose(meter,task,plans,seed):
    if SERVER.selector=='constrained':
        msg=task['evidence']+'\nPlan 1\n'+plans[0]+'\nPlan 2\n'+plans[1]
        out=meter.ask('selector-'+task['id'],'Choose the plan with the better supported claim and causal test. Reply 1 or 2.',
                      msg,seed,1,grammar='root ::= [12]')
        if out not in ('1','2'):
            raise ValueError('invalid constrained selection')
        return int(out)-1
    msg = prompt(task)+'\nPLAN 1\n'+plans[0]+'\nPLAN 2\n'+plans[1]
    out=meter.ask('selector-'+task['id'],'You are the experiment manager. Choose the better supported plan with a discriminating test. Reply with 1 or 2 only.',msg,seed,8)
    return 1 if re.match(r'^\s*2\b',out) else 0

def plan_commit(repo,plan,parent=None):
    def git(*args, data=None):
        return subprocess.check_output(['git','-C',str(repo),'-c','user.name=EDA-RSI','-c','user.email=eda-rsi@localhost',*args],input=data,text=True).strip()
    blob=git('hash-object','-w','--stdin',data=plan)
    tree=git('mktree',data=f'100644 blob {blob}\tplan.txt\n')
    return git('commit-tree',tree,*(['-p',parent] if parent else []),'-m','Scientific plan candidate')

def solve(arm,meter,task,state,repo):
    seed=P['test_seed']
    tid=task['id']
    if arm in ('A','C','D'):
        return verdict_packet(task,meter,state['incumbent'],seed,'answer-'+tid,300),{}
    if arm=='H3':
        memory = [h['probe']['correct'] for h in state['history']]
        inspiration = textfile('vpr_evolve_inspired')+'\nAvailable source and flow notes: '+textfile('vpr_evolve_inspired','evidence.txt')
        return verdict_packet(task,meter,inspiration+'\nDevelopment correct flags: '+str(memory),seed,'answer-'+tid,300),{}
    first=verdict_packet(task,meter,'',seed,'draft-'+tid,134)
    if arm=='B':
        second=verdict_packet(task,meter,'',seed+1,'sample-'+tid,134)
    else:
        msg=prompt(task)+'\nParent plan:\n'+first
        second=meter.ask('child-'+tid,DIRECTOR+'\n'+textfile('autoresearch' if arm=='H1' else 'scientist_tree'),msg,seed+1,134)
    plans=[first,second]
    i=choose(meter,task,plans,seed+2)
    meta=dict(selected=i+1,parents=[None,None if arm=='B' else 1])
    if arm=='H1':
        parent=plan_commit(repo,first)
        child=plan_commit(repo,second,parent)
        for label,commit in [('trial',child),('kept',child if i else parent)]:
            subprocess.run(['git','-C',str(repo),'update-ref','refs/heads/'+tid+'-'+label,commit],check=True)
        meta.update(commits=[parent,child],decision='keep' if i else 'discard')
    elif arm=='H2':
        result=meter.ask('expand-'+tid,DIRECTOR,prompt(task)+'\nExpand the selected branch into a final answer with a sharp falsifier:\n'+plans[i],seed+3,134)
        meta['parents'].append(i+1)
        return result,meta
    return plans[i],meta

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('stage',choices=['train','test'])
    ap.add_argument('run',type=Path)
    ap.add_argument('--selector',choices=['locked-v1','constrained'],default='constrained')
    args=ap.parse_args()
    run=args.run.resolve()
    lock=run/'frozen.json'
    if args.stage=='train':
        run.mkdir(parents=True,exist_ok=False)
        def train_arm(arm):
            SERVER.url = f"http://127.0.0.1:{18750+P['arms'].index(arm)}"
            state=training(arm,Meter(run/arm/'calls'))
            save(run/arm/'state.json',state)
            return arm,state
        with ThreadPoolExecutor(max_workers=len(P['arms'])) as pool:
            states=dict(pool.map(train_arm,P['arms']))
        save(lock,{a:hashlib.sha256((run/a/'state.json').read_bytes()).hexdigest() for a in states})
        return
    frozen=read(lock)
    for a in P['arms']:
        if frozen[a]!=hashlib.sha256((run/a/'state.json').read_bytes()).hexdigest():
            raise ValueError('policy changed after freeze')
    save(run/'test-protocol.json',dict(selector=args.selector))
    repo=run/'scientific-plans.git'
    subprocess.run(['git','init','-q','--bare',str(repo)],check=True)
    def test_arm(a):
        SERVER.selector=args.selector
        SERVER.url = f"http://127.0.0.1:{18750+P['arms'].index(a)}"
        meter=Meter(run/a/'calls')
        state=read(run/a/'state.json')
        for group in ['ood','controlled','retention','case']:
            for tid in P[group]:
                dest=run/a/'answers'/(tid+'.json')
                if dest.exists():
                    raise FileExistsError(dest)
                out,meta=solve(a,meter,packet(tid),state,repo)
                save(dest,dict(id=tid,group=group,answer=out,**meta))
    with ThreadPoolExecutor(max_workers=len(P['arms'])) as pool:
        list(pool.map(test_arm,P['arms']))
    subprocess.run(['git','-C',str(repo),'bundle','create',str(run/'scientific-plans.bundle'),'--all'],check=True)

if __name__=='__main__':
    main()
