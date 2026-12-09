"""Measure assignment effects again with the physical forwarder available to both arms."""
from panel import *
def trial(job):
    c,s,g,m,b=job
    d=folder(c,s,'n8-sparse' if g.startswith('n8') else g,'reference')
    if m=='free':return run(c,s,g,'free',policy='remote')['route']
    p=OUT/'partitioning/assignments'/f'{c}-{s}-{g}-{m}-{b}.xml'
    if not p.exists():
        assert not (d/(c+'.net.gz')).exists()
        dump(folder(c,s,g,'forwarded-'+m)/'upstream.json',dict(c=c,seed=s,graph=g,arm='forwarded-'+m,route=False,reason='reference_packing_failed'));return False
    return run(c,s,g,'forwarded-'+m,p,'forward')['route']
if __name__=='__main__':
    selected=json.loads((OUT/'experiments/selected.json').read_bytes());selected.update(json.loads((OUT/'experiments/ml-selected.json').read_bytes()))
    methods=['tc','margin','ml-tc','ml-combined']
    jobs=[(c,s,'frac-sparse',m,selected[m]) for s in (1,7) for c in DEV+HIST+HOLD for m in (methods if s==1 else methods[::-1])]+[(c,s,g,'free',0) for c in N8 for s in (1,7) for g in ('n8-full','n8-sparse','n8-remote')]
    with ProcessPoolExecutor(10) as pool:
        for j,ok in zip(jobs,pool.map(trial,jobs)):print(j,ok,flush=True)
