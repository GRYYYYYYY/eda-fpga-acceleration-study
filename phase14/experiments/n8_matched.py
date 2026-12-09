from panel import *
def trial(job):
    c,s,m,b,policy=job;g='n8-sparse'
    p=OUT/'partitioning/assignments'/f'{c}-{s}-{g}-{m}-{b}.xml'
    return run(c,s,g,f'matched-{policy}-{m}',p,policy)['route']
if __name__=='__main__':
    sel=json.loads((OUT/'experiments/selected.json').read_bytes());sel['guard']=24
    jobs=[(c,s,m,sel[m],p) for s in (1,7) for c in N8 for m in (['tc','comm','guard','owner','margin'] if s==1 else ['margin','owner','guard','comm','tc']) for p in (['n8-permute','forward'] if s==1 else ['forward','n8-permute'])]
    with ProcessPoolExecutor(10) as pool:
        for j,v in zip(jobs,pool.map(trial,jobs)):print(j,v,flush=True)
