"""Apply the pinned upstream selector to the observed development edit slate."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('upstream',type=Path)
    p.add_argument('run',type=Path)
    args=p.parse_args()
    rev=subprocess.check_output(['git','-C',str(args.upstream),'rev-parse','HEAD'],text=True).strip()
    if rev!='be50316e1db05914068a973f322770ef08ed7ba1':
        raise ValueError('wrong upstream revision')
    sys.path.insert(0,str(args.upstream.resolve()))
    from rrsi.config import RRSIConfig
    from rrsi.selection import Candidate, select_round
    from rrsi.calibrate import calibrate
    from rrsi.schedule import budget_table
    from rrsi.evaluate import aggregate, TaskResult
    def observed(row,label):
        records={str(i):TaskResult([int(v)],tokens=[row['tokens']/2]) for i,v in enumerate(row['correct'])}
        return aggregate(label,1,records)
    results={}
    for arm in ['C','D']:
        st=json.loads((args.run/arm/'state.json').read_text())
        base=observed(st['baseline'],'base')
        noise=calibrate([base,observed(st['replicate'],'repeat')])
        rows=[]
        for h in st['history']:
            if h['decision']=='fixed policy':
                continue
            failed=h['decision']=='critic veto'
            candidate=Candidate(str(h['round']),[{'component':'prompt','hypothesis':h['candidate']}],
                                None if failed else observed(h['probe'],'trial'),gate_failure='critic_reject' if failed else None)
            _,decisions=select_round([candidate],base,base.S,noise['delta'],RRSIConfig(),{})
            rows.append(decisions[0].to_json())
        results[arm]=dict(calibration=noise,upstream=rows)
    print(json.dumps(dict(revision=rev,default_schedule=budget_table(20,1,4),slate=results),indent=2))
if __name__=='__main__':
    main()
