"""Decode the stored selector response under a more permissive syntax, without re-querying the model."""
import json
import re
import sys
from pathlib import Path
from pilot import P, ROOT, choice, read

def main():
    run=Path(sys.argv[1])
    keys=read(ROOT/'evaluation/keys/answers.json')
    rows=[]
    for arm in ('B','H1','H2'):
        calls={r['tag']:r for r in (read(f) for f in (run/arm/'calls').glob('*.json'))}
        for tid in P['ood']+P['controlled']+P['retention']+P['case']:
            raw=calls['selector-'+tid]['output']
            old=read(run/arm/'answers'/(tid+'.json'))['selected']
            match=re.match(r'^\s*(?:plan\s+)?([12])\b',raw,re.I)
            revised=int(match[1]) if match else None
            candidates=[calls['draft-'+tid]['output'],calls[('sample-' if arm=='B' else 'child-')+tid]['output']]
            rows.append(dict(arm=arm,id=tid,raw=raw,recorded=old,decoded=revised,
                decoded_plan_correct=choice(candidates[revised-1])==keys[tid]['choice'] if revised else None))
    print(json.dumps(rows,indent=2))
if __name__=='__main__':
    main()
