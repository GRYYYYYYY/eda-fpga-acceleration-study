"""Compare tile recipes against a flat spacing oracle by edge identity and geometric coverage."""
import collections,json,sys,time
import klayout.db as db
file,gap=sys.argv[1:];gap=int(gap)
ly=db.Layout();ly.read(file); l=ly.find_layer(2,0)
def key(ep):return tuple(sorted(((e.p1.x,e.p1.y,e.p2.x,e.p2.y) for e in (ep.first,ep.second))))
t=time.perf_counter()
merged=db.Region(ly.top_cell().begin_shapes_rec(l)).merged()
flat=merged.space_check(gap)
ref=collections.Counter(key(ep) for ep in flat.each());surface=flat.polygons(1).merged()
print(json.dumps(dict(flat_s=time.perf_counter()-t,reference=len(ref),reference_area=surface.area())),flush=True)
for cached,clip,halo in [(False,False,2),(False,True,2),(False,True,8),(True,True,2),(True,False,2),(True,True,8)]:
    result=db.EdgePairs();tp=db.TilingProcessor();tp.dbu=ly.dbu;tp.threads=4
    tp.tile_size(30.,30.);tp.tile_border(halo*gap*ly.dbu,halo*gap*ly.dbu)
    tp.input('a',merged if cached else ly.top_cell().begin_shapes_rec(l))
    tp.output('o',result)
    tp.queue('_output(o, a.space_check(%d), %s)'%(gap,str(clip).lower()))
    t=time.perf_counter();tp.execute('spacing');elapsed=time.perf_counter()-t
    test=collections.Counter(key(ep) for ep in result.each());surf=result.polygons(1).merged()
    print(json.dumps(dict(cached=cached,clip=clip,halo=halo,seconds=elapsed,emitted=result.size(),
        missing=len(ref.keys()-test.keys()),extra=len(test.keys()-ref.keys()),duplicates=result.size()-len(test),
        xor_dbu2=(surface^surf).area(),flat_only_dbu2=(surface-surf).area(),tile_only_dbu2=(surf-surface).area())),flush=True)
