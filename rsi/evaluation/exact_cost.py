"""Equalize realized input + output tokens inclusive of each arm's original search."""
import hashlib
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pilot

TOTAL=12000
NOTE='Begin with your choice A, B or C and a period. Develop the strongest case and its rival, work through counterexamples and possible tests. Use the available scratch space.'
def tok(s):
    return pilot.post('/tokenize',dict(content=s,add_special=False))['tokens']

def run_arm(arm, parent, output, cases):
    pilot.SERVER.url=f"http://127.0.0.1:{18750+'ABCD'.index(arm)}"
    state=parent/arm/'state.json'
    assert hashlib.sha256(state.read_bytes()).hexdigest()==pilot.read(parent/'frozen.json')[arm]
    edit=pilot.read(state)['incumbent']
    training=[pilot.read(p) for p in sorted((parent/arm/'calls').glob('*.json'))]
    training=[r for r in training if r['tag'].startswith(('base','proposal','critic','probe'))]
    spent=sum(r['tokens'] for r in training)
    elapsed=sum(r['seconds'] for r in training)
    rows=[]
    def gen(ids,limit,seed,grammar,tag):
        nonlocal spent,elapsed
        if limit<1 or spent+len(ids)+limit>TOTAL or elapsed>=1800:
            raise RuntimeError('budget preflight failed')
        payload=dict(prompt=ids,n_predict=limit,return_tokens=True,grammar=grammar,
                     temperature=0.65,top_k=40,top_p=0.90,seed=seed,cache_prompt=False,
                     ignore_eos=True,logit_bias=[[i,False] for i in (151643,151644,151645)])
        t=time.monotonic()
        res=pilot.post('/completion',payload,min(180,1800-elapsed))
        dt=time.monotonic()-t
        elapsed+=dt
        row=dict(tag=tag,seed=seed,prompt_ids=ids,output=res['content'],output_ids=res['tokens'],
                 input_tokens=res['tokens_evaluated'],output_tokens=res['tokens_predicted'],seconds=dt)
        rows.append(row)
        pilot.save(output/arm/('call-%02d.json'%len(rows)),row)
        if row['input_tokens']!=len(ids) or row['output_tokens']!=limit or len(res['tokens'])!=limit or res['truncated']:
            raise ValueError('accounting mismatch on '+tag)
        spent+=len(ids)+limit
        return row
    for j,card in enumerate(cases):
        allocation=(TOTAL-spent)//(len(cases)-j)
        facts=card['evidence']+'\n'+'\n'.join(k+'. '+v for k,v in card['options'].items())
        base=tok('<|im_start|>system\n'+pilot.DIRECTOR+'\n'+edit+'<|im_end|>\n<|im_start|>user\n'+facts+'\n'+NOTE+'<|im_end|>\n<|im_start|>assistant\n')
        n=2 if arm=='B' else 1
        context=tok('<|im_start|>user\n'+facts+'\nResearch notes follow.\n')
        separator=tok('\nAlternative notes:\n') if n==2 else []
        instruction='Choose the better set of notes. Reply 1 or 2.' if n==2 else 'Conclude which claim is supported. Reply A, B or C.'
        end=tok('\n'+instruction+'<|im_end|>\n<|im_start|>assistant\n')
        # Each scratch token is charged twice, once generated and once read at selection.
        available=allocation-n*len(base)-len(context)-len(separator)-len(end)-1
        if available%2:
            end+=tok('\n')
        notes=available//2
        candidates=[]
        for i in range(n):
            count=notes//n+int(i<notes%n)
            candidates.append(gen(base,count,591+i,'root ::= [ABC] "." [^\\x00]*',card['id']+'-notes'))
        ids=context+candidates[0]['output_ids']
        if n==2:
            ids+=separator+candidates[1]['output_ids']
        final=gen(ids+end,1,593,'root ::= '+('[12]' if n==2 else '[ABC]'),card['id']+'-decision')
        answer=candidates[int(final['output'])-1]['output'][0] if n==2 else final['output']
        pilot.save(output/arm/(card['id']+'.json'),dict(id=card['id'],choice=answer,allocation=allocation))
    assert spent==TOTAL
    pilot.save(output/arm/'cost.json',dict(total=spent,training=sum(r['tokens'] for r in training),
        total_calls=len(training)+len(rows),active_seconds=elapsed,dev_label_slots=8,test_label_slots=len(cases)))
def main():
    parent,out=map(Path,sys.argv[1:3])
    cases=pilot.read(pilot.ROOT/'benchmark/exact/packets.json')
    out.mkdir(parents=True,exist_ok=False)
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda a:run_arm(a,parent,out,cases),'ABCD'))
if __name__=='__main__':
    main()
