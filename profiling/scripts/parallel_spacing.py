"""End-to-end static spacing time on equivalent canonical output."""
import hashlib
import json
import sys
import time
import klayout.db as db

gds, threshold, workers, expected_digest = sys.argv[1:]
gap, threads = int(threshold), int(workers)
start = time.perf_counter()
layout = db.Layout()
layout.read(gds)
layer = layout.find_layer(2,0)
read_done = time.perf_counter()
base = db.Region(layout.top_cell().begin_shapes_rec(layer)).merged()
merge_done = time.perf_counter()
if threads == 0:
    pairs = base.space_check(gap)
else:
    pairs = db.EdgePairs()
    engine = db.TilingProcessor()
    engine.dbu = layout.dbu
    engine.threads = threads
    engine.tile_size(30.,30.)
    engine.tile_border(2*gap*layout.dbu,2*gap*layout.dbu)
    engine.input('material',base)
    engine.output('markers',pairs)
    engine.queue('_output(markers, material.space_check(%d), true)' % gap)
    engine.execute('spacing')
checked = time.perf_counter()
keys = {tuple(sorted((e.p1.x,e.p1.y,e.p2.x,e.p2.y) for e in (p.first,p.second))) for p in pairs.each()}
written = time.perf_counter()
digest = hashlib.sha256(repr(sorted(keys)).encode()).hexdigest()
if digest != expected_digest:
    raise ValueError((digest,expected_digest))
print(json.dumps(dict(threads=threads,read_s=read_done-start,merge_s=merge_done-read_done,check_s=checked-merge_done,
    materialize_s=written-checked,total_s=written-start,emitted=pairs.size(),unique=len(keys),digest=digest)))
