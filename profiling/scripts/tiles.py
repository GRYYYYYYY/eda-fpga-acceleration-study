"""Check native tiled spacing on one layer; compare sets and multiplicities to flat."""
import collections,hashlib,json,os,pathlib,sys,time
import klayout.db as db
f,gap,threads=sys.argv[1:];gap=int(gap);threads=int(threads)
ly=db.Layout();ly.read(f);layer=ly.find_layer(2,0)
def key(ep):
    return tuple(sorted(((e.p1.x,e.p1.y,e.p2.x,e.p2.y) for e in (ep.first,ep.second))))
iter_=ly.top_cell().begin_shapes_rec(layer)
t=time.perf_counter();flat=collections.Counter(key(ep) for ep in db.Region(iter_).space_check(gap).each())
oracle=time.perf_counter()-t
for rep in range(4):
    result=db.EdgePairs();tp=db.TilingProcessor();tp.dbu=ly.dbu
    tp.threads=threads;tp.tile_size(30.,30.);tp.tile_border(2*gap*ly.dbu,2*gap*ly.dbu)
    tp.input('a',ly.top_cell().begin_shapes_rec(layer));tp.output('o',result)
    # Disable output clipping explicitly. Retain overlaps to expose duplicates.
    tp.queue('_output(o, a.space_check('+str(gap)+'), false)')
    t=time.perf_counter();tp.execute('spacing');elapsed=time.perf_counter()-t
    t=time.perf_counter();actual=collections.Counter(key(ep) for ep in result.each())
    print(json.dumps(dict(rep=rep,threads=threads,flat_s=oracle,tiled_s=elapsed,reduce_s=time.perf_counter()-t,
        reference=sum(flat.values()),emitted=sum(actual.values()),missing=len(flat.keys()-actual.keys()),
        extra=len(actual.keys()-flat.keys()),equal_multiset=flat==actual)))
