"""Build a human-review packet without method identities or automated ratings."""
import json
import sys
from pathlib import Path
from pilot import ROOT, read
from review import DIMENSIONS

def main():
    run,target=map(Path,sys.argv[1:3])
    cases={t['id']:t['evidence'] for t in read(ROOT/'benchmark/open/packets.json')}
    mapping=read(run/'review-map.json')
    forms={}
    for name,digest in mapping.items():
        if '/calls/' in name:
            continue
        answer=read(run/name)
        forms[digest]=dict(submission=digest, evidence=cases[answer['id']],response=answer['answer'],
                           ratings={d:None for d in DIMENSIONS},nearest_prior=None,
                           counterexample=None,reason=None,reviewer=None)
    with target.open('x') as f:
        for key in sorted(forms):
            print(json.dumps(forms[key],ensure_ascii=False),file=f)
if __name__=='__main__':
    main()
