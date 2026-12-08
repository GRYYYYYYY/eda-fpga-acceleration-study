"""Replay the frozen placements with entry matching, or with N8 alternate sinks."""
from driver import *
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,str(H/'global_model'))
from staged import evaluate,loadgraph
def test(job):
    c,s,arm=job
    src='n8-full' if arm=='n8' else 'local'
    pair={k:read(folder(c,s,src)/(c+'.'+k+'.gz')) for k in ('net','place')}
    con=OUT/'partitions'/f"{c}-{s}-{'hash' if arm=='n8' else 'local'}.xml"
    if arm=='n8':
        for graph in ('n8-sparse','n8-remote'):
            run(c,s,graph+'-reload',graph,con,packed=pair)
        return
    g=loadgraph(CACHE/'frac-sparse.xml');start=time.monotonic()
    try:
        ev,changed=evaluate(g,pair['net'],pair['place'],bench(c))
        ev['status']='assessed'
    except (KeyError,AssertionError) as e:
        ev={'status':'INCOMPLETE_MODEL','reason':repr(e)};changed=None
    ev['seconds']=time.monotonic()-start
    if changed:
        pair['net']=changed;pair['place']=re.sub(rb'Netlist_ID: SHA256:[a-f0-9]{64}',b'Netlist_ID: SHA256:'+sha(changed).encode(),pair['place'])
    # Preserve a stock native control even when the relaxation cannot decide.
    ev['native']=run(c,s,'joint',constraints=con,packed=pair)['route']
    dump(OUT/'results'/f'feedback-{c}-{s}.json.gz',ev)
if __name__=='__main__':
    jobs=[(c,s,'n8') for c in ('C1908','C3540','dalu') for s in (1,7)]+[(c,s,'joint') for c in DESIGNS for s in (1,7)]
    with ProcessPoolExecutor(4) as pool:list(pool.map(test,jobs))
