from panel import *
def trial(job):
    c,s,g,m=job
    extras={}
    if g.startswith('n8'):
        con=OUT/'partitioning/assignments'/f'{c}-{s}-{g}-margin-{json.loads((OUT/"experiments/selected.json").read_bytes())["margin"]}.xml'
    else:con=ROOT/'phase12/experiments'/f'{c}-{s}.xml'
    if m=='panel14':extras['P12_PANEL_STRIDE']='23'
    if m=='fault':extras.update(P12_ROLLBACK_TEST='1',P14_AUDIT='1')
    policy='hybrid-forward' if m=='fault' else m
    return run(c,s,g,'online-'+m,con,policy,env=extras)['route']
if __name__=='__main__':
    if sys.argv[1]=='n8':
        jobs=[(c,s,g,m) for s in (1,7) for g in ('n8-sparse','n8-remote') for c in N8 for m in ('n8-permute','forward')]
    else:
        policies=['stock','permute','forward','bounded-forward','exact-forward','hybrid-forward']
        jobs=[(c,s,'frac-sparse',m) for s in (1,7) for c in ('C880','apex4','misex3','C6288') for m in (policies if s==1 else policies[::-1])]+[('apex4',1,'frac-sparse','panel14'),('C880',1,'frac-sparse','fault')]
    with ProcessPoolExecutor(8) as pool:
        for j,r in zip(jobs,pool.map(trial,jobs)):print(j,r,flush=True)
