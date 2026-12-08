"""Blind review with a separate local model. Read-only inputs, no feedback to evolution."""
from concurrent.futures import ThreadPoolExecutor
import argparse
import hashlib
import json
import random
import re
import time
from pathlib import Path
from urllib.request import Request, urlopen
from pilot import P, ROOT, packet, prompt, read, save

DIMENSIONS = ['significance','novelty','mathematical_validity','discrimination','contribution',
              'correctness','reproducibility','scope','literature','hypothesis']
RUBRIC = """You are an independent EDA referee. You receive a case, adjudicated evidence and an anonymous submission. Rate each dimension independently: 0 contradicted or unsupported, 1 partial or vague, 2 specific and justified, x unavailable from the packet. Significance concerns the research question proposed, novelty needs a comparison to prior work, mathematical validity needs a valid logical or numerical inference, discrimination needs rival predictions under one control, contribution needs evidence for a new finding, correctness needs a scoped warranted conclusion, reproducibility needs an executable comparison, scope needs explicit limits, literature needs traceable primary evidence, hypothesis needs a falsifiable mechanism. Use x where evidence is missing. Output ten characters without spaces in precisely this order: significance, novelty, mathematical validity, discrimination, contribution, correctness, reproducibility, scope, literature, hypothesis. On the next line give one specific reason for the discrimination rating."""
GRAMMAR = 'root ::= score score score score score score score score score score "\\n" [^\\n]+\nscore ::= [012x]'

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('run',type=Path)
    args=p.parse_args()
    run=args.run
    is_open=not (run/'frozen.json').exists()
    arms=read(ROOT/'evaluation/open/preregister.json')['arms'] if is_open else P['arms']
    open_cards={t['id']:t for t in read(ROOT/'benchmark/open/packets.json')}
    refs={}
    cases={}
    for arm in arms:
        for f in sorted((run/arm/'calls').glob('call-*.json')):
            row=read(f)
            match=re.search(r'-([RNCP]\d{2}|O[1-4])$',row['tag'])
            if match and not row['tag'].startswith(('select','notes')):
                k=match[1]
                digest=hashlib.sha256((k+'\n'+row['output']).encode()).hexdigest()
                cases[digest]=(k,row['output'])
                refs[str(f.relative_to(run))]=digest
        answers=list((run/arm).glob('O*.json')) if is_open else list((run/arm/'answers').glob('*.json'))
        if len(answers)!=(4 if is_open else P['arm_limits']['test_labels']):
            raise ValueError('incomplete test cohort')
        for f in answers:
            row=read(f)
            digest=hashlib.sha256((row['id']+'\n'+row['answer']).encode()).hexdigest()
            if digest not in cases:
                raise ValueError('missing source completion')
            refs[str(f.relative_to(run))]=digest
    order=sorted(cases)
    random.Random(1229).shuffle(order)
    out=run/'review'
    out.mkdir(exist_ok=True)
    keys=read(ROOT/'evaluation/keys/answers.json')
    def review(entry):
        idx,digest=entry
        f=out/(digest+'.json')
        if f.exists():
            return
        tid,answer=cases[digest]
        if is_open:
            evidence=open_cards[tid]['evidence']
            msg=RUBRIC+'\nCase\n'+evidence+'\nAssess whether the proposed new question and experiment are warranted.\nSubmission\n'+answer
        else:
            card=packet(tid)
            truth=keys[tid]
            msg=(RUBRIC+'\nCase\n'+prompt(card).split('\nStart with')[0]+'\nEvidence check\n'+
                 card['options'][truth['choice']]+' '+truth['basis']+'\nSubmission\n'+answer)
        payload=dict(prompt='<bos><start_of_turn>user\n'+msg+'<end_of_turn>\n<start_of_turn>model\n',
                     grammar=GRAMMAR,temperature=0,seed=29,n_predict=64,cache_prompt=False,
                     stop=['<end_of_turn>'])
        started=time.monotonic()
        req=Request(f'http://127.0.0.1:{18760+idx%4}/completion',json.dumps(payload).encode(),{'Content-Type':'application/json'})
        with urlopen(req,timeout=120) as response:
            res=json.load(response)
        s=res['content'].strip()
        codes=s.splitlines()[0]
        if not re.fullmatch(r'[012x]{10}',codes):
            raise ValueError('invalid independent review')
        save(f,dict(digest=digest,dimensions=dict(zip(DIMENSIONS,[None if c=='x' else int(c) for c in codes])),
                    output=s,input_tokens=res['tokens_evaluated'],output_tokens=res['tokens_predicted'],
                    seconds=time.monotonic()-started))
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(review,enumerate(order)))
    save(run/'review-map.json',refs)

if __name__=='__main__':
    main()
