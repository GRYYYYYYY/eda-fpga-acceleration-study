"""Blind positive/negative controls for the locked automated review instrument."""
import json
import random
import sys
import time
from pathlib import Path
from urllib.request import Request,urlopen
from pilot import ROOT, packet,prompt,read,save
from review import RUBRIC,GRAMMAR,DIMENSIONS

ANCHORS={
 'C03':('Within each width the delays are identical. At fixed method increasing width drops delay by 4 ns. Repeat the 2x2 at the same seeds on independent circuits. A nonzero within-width method contrast would support a method effect.',
        'Promote the new heuristic. The old20 to new40 comparison proves a four-ns method benefit. Repeat that same comparison.'),
 'C04':('The 5-unit totals agree, but both named owners differ. Replay the same edit, freeze owner IDs and compare both dictionaries to full reconstruction. Matching totals with swapped owners refutes owner-level equivalence.',
        'Both totals equal five so full-flow equivalence follows. Test the same sum on larger networks.'),
 'C06':('Choose x->1 and y->0. This is an injective feasible witness. Enumerate both assignments at fixed edges and check each allowed pin. A greedy failure cannot exhaust them.',
        'The greedy run proves no binding exists. Stop the search at x->0, since the remaining pin cannot serve y.')}
def main():
    target=Path(sys.argv[1])
    keys=read(ROOT/'evaluation/keys/answers.json')
    tasks=[(tid,i,a) for tid,answers in ANCHORS.items() for i,a in enumerate(answers)]
    random.Random(619).shuffle(tasks)
    rows=[]
    for tid,i,answer in tasks:
        t=packet(tid);k=keys[tid]
        msg=(RUBRIC+'\nCase\n'+prompt(t).split('\nStart with')[0]+'\nEvidence check\n'+t['options'][k['choice']]+' '+k['basis']+'\nSubmission\n'+answer)
        payload=dict(prompt='<bos><start_of_turn>user\n'+msg+'<end_of_turn>\n<start_of_turn>model\n',grammar=GRAMMAR,
                     temperature=0,seed=29,n_predict=64,cache_prompt=False,stop=['<end_of_turn>'])
        start=time.monotonic()
        req=Request('http://127.0.0.1:18760/completion',json.dumps(payload).encode(),{'Content-Type':'application/json'})
        with urlopen(req,timeout=120) as reply:
            res=json.load(reply)
        rows.append(dict(id=tid,polarity=['supported','contradicted'][i],text=answer,output=res['content'],
                         input=res['tokens_evaluated'],generated=res['tokens_predicted'],seconds=time.monotonic()-start,
                         dimensions=dict(zip(DIMENSIONS,res['content'].strip().splitlines()[0]))))
    save(target,rows)
if __name__=='__main__':
    main()
