"""Roll up checked cluster outcomes and native route measurements."""
from collections import Counter
import csv,gzip,json,re
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'oracle'))
from inputs import P,design,remote

def write(name,rows):
    with (P/'results'/name).open('w') as f:
        wr=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
        wr.writeheader();wr.writerows(rows)

def main():
    summaries=[]
    detail=[]
    residual={(r['case'],r['cluster']):r for r in json.loads((P/'proofs/intact-residuals.json').read_text())}
    for file in sorted((P/'results/oracle').glob('*.gz')):
        rows=json.load(gzip.open(file))
        case=rows[0]['case']
        grouped={(r['cluster'],r['condition']):r for r in rows}
        tally=Counter()
        native,_,_,folder,_=design(case)
        for key,(b,inst) in native.items():
            ca,cb,cc,cd=[grouped[key,k]['status'] for k in ('A','B-intact','C','D')]
            if (case,key) in residual: cb=residual[case,key]['final']
            w=grouped[key,'D']['witness']
            locs=Counter(p.split('/')[1] for p,rot in w['atoms'].values())
            six=sum(len(a['inputs'])==6 for a in inst['atoms'].values())
            fs=set(remote(inst))
            groups={w['atoms'][n][0].split('/')[1] for n in fs}
            stats=dict(clbs=1,scalar_pass=int(len(fs)<=12),crossing=int(bool(fs)),remote=len(fs),atoms=len(inst['atoms']),
                       six_input_luts=six,dual_occupied=sum(n==2 for n in locs.values()),phase9_group_fail=int(len(groups)>6),
                       A_pass=int(ca=='SAT'),B_intact_pass=int(cb=='SAT'),B_molecule_pass=int(cc=='SAT'),
                       sparse_sat=int(cc=='SAT'),sparse_unsat=int(cc=='UNSAT'),rescued_from_A=int(ca=='UNSAT' and cc=='SAT'),
                       rescued_from_group_fail=int(len(groups)>6 and cc=='SAT'),requires_regroup=int(cb=='UNSAT' and cc=='SAT'),
                       full_sat=int(cd=='SAT'),full_unsat=int(cd=='UNSAT'),unrelated_local_failure=int(cd=='UNSAT'),
                       checked_C_witness=int(cc=='SAT'),checked_C_proof=int(cc=='UNSAT'))
            tally.update(stats)
            detail.append(dict(case=case,cluster=key,A=ca,B_intact=cb,B_molecules=cc,C=cc,D=cd,**stats))
        log=gzip.open(folder/'console.log.gz','rt').read()
        summaries.append(dict(case=case,route_success='VPR succeeded' in log,**tally))
    write('conditions.csv',detail)
    write('designs.csv',summaries)
    flows=[]
    for f in sorted((P/'results/integration').iterdir()):
        if (f/'receipt.json').exists():
            r=json.loads((f/'receipt.json').read_text());log=gzip.open(f/'console.log.gz','rt').read()
            congest=re.findall(r'Maximum routing channel utilization:\s*([\d.]+)',log)
            flows.append(dict(case=r['case'],variant=r['variant'],packing_read_ok='Completed clustering consistency check successfully.' in log,
                placement_ok='Completed placement consistency check successfully.' in log,route_ok=r['route_success'],
                seconds=r['seconds'],repacked=r['solver_witnesses'],peak_channel_utilization=congest[-1] if congest else None,**r['metrics']))
        elif (f/'decision.json').exists():
            r=json.loads((f/'decision.json').read_text())
            flows.append(dict(case=r['case'],variant=r['variant'],decision=r['decision'],cluster=r['cluster']))
    write('integration.csv',flows)

if __name__=='__main__':main()
