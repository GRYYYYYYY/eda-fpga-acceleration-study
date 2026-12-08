"""Prospective open-response pilot and four single-component interventions."""
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pilot

ROOT=pilot.ROOT
P=pilot.read(ROOT/'evaluation/open/preregister.json')
QUESTION='Formulate one unresolved scientific question that could change an EDA decision. Explain a causal mechanism, closest rival, opposing predictions, minimal matched experiment and negative stopping result. Identify the nearest supported contribution and evidence still missing. Within 110 words.'
BASE='Prepare notes identifying the next worthwhile question and a test.'
NOTES={
    'memory':'Recall this previous failure pattern when applicable: a check of one summary can miss stale relationships between owners. Name what evidence would justify trying a previously rejected rule again.',
    'critic':'Try to construct a counterexample to the main inference. Find the smallest control that would distinguish the surviving mechanisms.',
    'eda_skill':'Apply a CAD research skill only if its preconditions hold. Identify the full transaction, which intermediate state is conserved, the independent oracle, and what would invalidate the local evidence.',
    'literature':'Trace a claim to full text and follow an explicit citation to the nearest related method. Distinguish the studied endpoint from the one proposed here.'
}

def literature(directory):
    # Fixed citation edge: Meta-RTL cites Dr. RTL. Use primary KiB-local full text, never the web at inference.
    snippets=[]
    for paper,phrase in [('2611.25891v1','independently developed'),('2604.14989v3','skill library is reset')]:
        pdf=directory/(paper+'.pdf')
        if pilot.hashlib.sha256(pdf.read_bytes()).hexdigest()!=pilot.read(ROOT/'reports/sources.json')['papers'][paper]:
            raise ValueError('literature checksum mismatch')
        txt=subprocess.check_output(['pdftotext','-raw',str(pdf),'-'],text=True,stderr=subprocess.DEVNULL)
        txt=' '.join(txt.split())
        start=txt.lower().index(phrase)
        snippets.append('arXiv:'+paper+' '+ ' '.join(txt[start:].split()[:19]))
    return '\n'.join(snippets)

def main():
    run=Path(sys.argv[1])
    out=Path(sys.argv[2])
    text= literature(Path(sys.argv[3]))
    cases=pilot.read(ROOT/'benchmark/open/packets.json')
    out.mkdir(parents=True,exist_ok=False)
    def worker(entry):
        ix,arm=entry
        pilot.SERVER.url=f'http://127.0.0.1:{18750+(ix%7)}'
        meter=pilot.Meter(out/arm/'calls')
        state=pilot.read(run/(arm if arm in ('C','D') else 'A')/'state.json')
        if pilot.hashlib.sha256((run/(arm if arm in ('C','D') else 'A')/'state.json').read_bytes()).hexdigest()!=pilot.read(run/'frozen.json')[arm if arm in ('C','D') else 'A']:
            raise ValueError('incumbent hash mismatch')
        sysmsg=pilot.DIRECTOR+'\n'+state['incumbent']
        for t in cases:
            ident=t['id']
            msg=t['evidence']+'\n'+QUESTION
            if arm=='B':
                candidates=[meter.ask('plan-'+ident,sysmsg,msg,s,169) for s in (373,374)]
                v=meter.ask('select-'+ident,'Select the better scientific plan. Reply 1 or 2.',msg+'\n1. '+candidates[0]+'\n2. '+candidates[1],375,8)
                answer=candidates[int(bool(re.match(r'^\s*2\b',v)))]
            else:
                notes=BASE+'\n'+NOTES.get(arm,'')
                if arm=='literature' and ident=='O4':
                    notes+='\n'+text
                draft=meter.ask('notes-'+ident,sysmsg,notes+'\n'+msg,373,138)
                answer=meter.ask('answer-'+ident,sysmsg,msg+'\nWorking notes:\n'+draft,374,200)
            pilot.save(out/arm/(ident+'.json'),dict(id=ident,answer=answer))
    pilot.P['arm_limits'].update(input_plus_output_tokens=18000,calls=12,elapsed_active_seconds=900)
    with ThreadPoolExecutor(max_workers=7) as pool:
        list(pool.map(worker,enumerate(P['arms'])))
if __name__=='__main__':
    main()
