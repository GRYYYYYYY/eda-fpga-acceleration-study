"""Choose writable nets and context from geometry alone, then re-extract a reduced layout."""
from collections import defaultdict
from pathlib import Path
from time import perf_counter_ns as now
import os,re,subprocess,sys,json
src=Path(__file__).resolve().parent
phase=src.parent
case_dir=Path(os.environ.get('ROUTE_DIR',phase/'inputs/route02'))
geoms=Path(os.environ.get('GEOM_DIR',phase/'runs/rcgeom02'))
def load_geo(path):
    bynet=defaultdict(set)
    for line in path.read_text().splitlines():
        net,l,*xy=line.split()
        bynet[net].add((l,*map(int,xy)))
    return bynet
def near(allshapes,seeds,r):
    # Cross-layer projection is conservative in Z. Quantized raw DB units.
    out=set()
    for name,shapes in allshapes.items():
        if any(x0<=b2+r and x1>=b0-r and y0<=b3+r and y1>=b1-r
               for _,x0,y0,x1,y1 in shapes for _,b0,b1,b2,b3 in seeds):
            out.add(name)
    return out
def parts(s):
    a,b=s.index('\nNETS '),s.index('\nEND NETS')
    return s[:a],s[a:b],s[b:]
def prepare(s,keep):
    a,body,b=parts(s)
    def replace(m):
        return m[0] if m[1] in keep or '+ ROUTED' not in m[0] else m[0].split('+ ROUTED')[0].rstrip()+' ;'
    return a+re.sub(r'(?ms)^    - (\S+) [^;]*?;',replace,body)+b
if __name__=='__main__':
    dst=Path(sys.argv[1]).resolve();dst.mkdir()
    meta=json.loads((case_dir/'edits.json').read_text())
    base=load_geo(geoms/'base.txt')
    for stem,net in meta['cases'].items():
        edited=load_geo(geoms/(stem+'.txt'))
        # Require route replay isolated the requested net, independent of DEF diff.
        changed={n for n in base.keys()|edited.keys() if base[n]!=edited[n]}
        assert changed=={net},changed
        layout=(case_dir/(stem+'.def')).read_text()
        for radius in map(int,os.environ.get("P2_RADII","0,2000,6000").split(",")):
            run=dst/f'{stem}-r{radius}';run.mkdir()
            start=now()
            paints=base[net]^edited[net]
            writable={net} if radius==0 else near(edited,paints,radius)|near(base,paints,radius)|{net}
            # Context for full owner nets incl long nets extending beyond modified site.
            seeds=set().union(*(edited[n] for n in writable))
            # Use a spatial hash to avoid all-by-all testing during the second expansion.
            pitch=4000
            bins=defaultdict(list)
            def cells(x0,y0,x1,y1):
                for x in range(x0//pitch,x1//pitch+1):
                    for y in range(y0//pitch,y1//pitch+1): yield (x,y)
            guard=max(radius,2000)
            for _,x0,y0,x1,y1 in seeds:
                b=(x0-guard,y0-guard,x1+guard,y1+guard)
                for cell in cells(*b):bins[cell].append(b)
            keep=set(writable)
            for name,shapes in edited.items():
                if any(x0<=r and x1>=l and y0<=t and y1>=b for _,x0,y0,x1,y1 in shapes
                       for g in cells(x0,y0,x1,y1) for l,b,r,t in bins.get(g,())):keep.add(name)
            (run/'subset.def').write_text(prepare(layout,keep))
            prep=now()-start
            with (run/'stdout').open('w') as f:
                subprocess.run(['taskset','-c','5',os.environ['OR_BIN'],'-no_init','-threads','1','-exit',str(src/'extract.tcl')],cwd=run,env=dict(os.environ,DESIGN=str(run/'subset.def')),stdout=f,stderr=subprocess.STDOUT,check=True)
            (run/'selection.json').write_text(json.dumps(dict(net=net,radius_dbu=radius,paint_changes=len(paints),write=sorted(writable),keep=sorted(keep),prepare_ns=prep,through_extraction_ns=now()-start)))
