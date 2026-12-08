"""Measure paired end-to-end process plus local artifact publication on identical workloads."""
import json,os,time,statistics
from flow import P,circuits,run
def pair(z):
    c,s=z;out=P/'results/publication'
    cpus=sorted(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpus[0]})
    rows=[]
    for policy in (('stock','hybrid') if s==1 else ('hybrid','stock')):
        t=time.monotonic();r=run(c,s,policy,root=out);wall=time.monotonic()-t
        label=f'{c}-{s}-fixed-sparse-{policy}-128'
        prev=json.loads((P/'results/flows'/label/'receipt.json').read_text())
        for k,v in prev['hashes'].items():
            if k.startswith(c+'.'):assert r['hashes'][k]==v,(label,k)
        rows.append(dict(circuit=c,seed=s,policy=policy,total_s=wall,native_s=r['wall_s'],published_s=r['artifact_prepare_publish_s'],routed=r['routed']))
    return rows
if __name__=='__main__':
    # One pair at a time on a single assigned CPU. Full local publication includes final receipt.
    rows=[r for s in (1,7) for c in (circuits if s==1 else circuits[::-1]) for r in pair((c,s))]
    (P/'results/published-times.json').write_text(json.dumps(rows,indent=2)+'\n')
    for u in ('stock','hybrid'):
        group=[r for r in rows if r['policy']==u];print(u,*[statistics.median(r[k] for r in group) for k in ('total_s','native_s','published_s')])
