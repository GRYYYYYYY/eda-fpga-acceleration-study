"""Fresh-process graph-construction time and high-water RSS for the staged allocator."""
from driver import *
sys.path.insert(0,str(H/'global_model'))
from graph import Graph
if __name__=='__main__':
    if sys.argv[1:]==['worker']:
        start=time.perf_counter();g=Graph((CACHE/'frac-sparse.xml').read_bytes())
        print(json.dumps(dict(seconds=time.perf_counter()-start,peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,nodes=len(g.nodes),edges=len(g.edges))))
    else:
        rows=[json.loads(subprocess.check_output([sys.executable,'-B',__file__,'worker'])) for _ in range(5)]
        dump(OUT/'results/cold-graph-setup.json',rows)
