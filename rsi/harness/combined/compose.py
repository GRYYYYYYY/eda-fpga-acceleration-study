"""Compose only replicated, independently reviewed components for a new cohort."""
import argparse
import hashlib
import json
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('registrations',type=Path,help='JSON map from component name to reviewed evidence paths')
    p.add_argument('output',type=Path)
    args=p.parse_args()
    gate=json.loads(Path(__file__).with_name('eligibility.json').read_text())
    regs=json.loads(args.registrations.read_text())
    merged=[]
    for component in gate['construction_order']:
        evidence=regs.get(component,[])
        families=set()
        text=None
        for file in evidence:
            record=json.loads((args.registrations.parent/file).read_text())
            if (record['component']==component and record['independent_verdict']=='approve'
                and record['lower_paired_gain_bound']>0 and record['within_budget'] and record['retention_pass']):
                prompt=(args.registrations.parent/record['prompt']).read_bytes()
                if hashlib.sha256(prompt).hexdigest()!=record['prompt_sha256'] or (text is not None and prompt!=text):
                    raise ValueError('inconsistent component identity')
                text=prompt
                families.add(record['family'])
        if len(families)<2:
            raise SystemExit('Insufficient independent evidence for '+component)
        merged.append(text.decode().strip())
    with args.output.open('x') as f:
        f.write('\n\n'.join(merged)+'\n')
if __name__=='__main__':
    main()
