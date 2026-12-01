"""One-deletion queries on a resident flat layout, checked against full KLayout.
Each query forks from the same base epoch. No persistent multi-edit commit is timed.
"""
import collections
import json
import sys
import time
import klayout.db as db

def intersects(a, b):
    return a[0] <= b[2] and a[2] >= b[0] and a[1] <= b[3] and a[3] >= b[1]

def expand(b, r):
    return (b[0]-r, b[1]-r, b[2]+r, b[3]+r)

def envelope(boxes):
    return (min(b[0] for b in boxes), min(b[1] for b in boxes),
            max(b[2] for b in boxes), max(b[3] for b in boxes))

def coords(box):
    return box.left, box.bottom, box.right, box.top

class Index:
    def __init__(self, boxes, side):
        self.boxes = boxes
        self.side = side
        self.bins = collections.defaultdict(list)
        for i, box in enumerate(boxes):
            for tile in self.tiles(box):
                self.bins[tile].append(i)

    def tiles(self, b):
        for x in range(b[0]//self.side, b[2]//self.side + 1):
            for y in range(b[1]//self.side, b[3]//self.side + 1):
                yield x,y

    def query(self, box):
        seen = set()
        for tile in self.tiles(box):
            seen.update(self.bins.get(tile, ()))
        return [i for i in seen if intersects(box, self.boxes[i])]

def marker_key(pair):
    return tuple(sorted((e.p1.x,e.p1.y,e.p2.x,e.p2.y) for e in (pair.first,pair.second)))

def marker_box(key):
    a,b = key
    return min(a[0],a[2],b[0],b[2]),min(a[1],a[3],b[1],b[3]),max(a[0],a[2],b[0],b[2]),max(a[1],a[3],b[1],b[3])

def flat(raw, skip=None):
    region = db.Region()
    for i, box in enumerate(raw):
        if i != skip:
            region.insert(db.Box(*box))
    return region.merged()

def keys(region):
    return {marker_key(pair) for pair in region.space_check(gap).each()}

file, rule = sys.argv[1:]
gap = int(rule)
start = time.perf_counter()
with open(file) as handle:
    raw = [r[2:] for line in handle if (r:=tuple(map(int, line.split())))[1] == 2]
base_material = flat(raw)
polys = list(base_material.each())
base = keys(base_material)
ordered = sorted(base)
side = 16*gap
raw_index = Index(raw,side)
poly_index = Index([coords(p.bbox()) for p in polys],side)
marker_index = Index([marker_box(k) for k in ordered],side)
print(json.dumps(dict(setup_s=time.perf_counter()-start, boxes=len(raw),polys=len(polys),markers=len(base))),flush=True)

def repair(i):
    """Subtract exclusively covered material, then evaluate candidate whole polygons."""
    box = raw[i]
    rect = db.Region(db.Box(*box))
    other = db.Region()
    for j in raw_index.query(box):
        if i != j:
            other.insert(db.Box(*raw[j]))
    unique = rect-other
    if unique.is_empty():
        return set(),set(),0,0,0
    touched = {j for j in poly_index.query(box) if not (db.Region(polys[j]) & unique).is_empty()}
    support = expand(envelope([poly_index.boxes[j] for j in touched]),gap+1)
    neighbors = poly_index.query(expand(support,2*gap+1))
    old = db.Region()
    local = db.Region()
    for j in neighbors:
        (old if j in touched else local).insert(polys[j])
    local += (old-unique).merged()
    new_keys = {k for k in keys(local) if intersects(marker_box(k), support)}
    old_keys = {ordered[j] for j in marker_index.query(support)}
    return new_keys-old_keys,old_keys-new_keys,len(touched),len(neighbors),len(old_keys)

by_length = sorted(range(len(raw)),key=lambda i:max(raw[i][2]-raw[i][0],raw[i][3]-raw[i][1]))
import random
rng = random.Random(20261201)
ids = [('median',by_length[len(raw)//2]),('longest',by_length[-1])]
ids.extend(('seeded',i) for i in rng.sample(range(len(raw)),8))
for label,i in ids:
    start = time.perf_counter()
    oracle = keys(flat(raw,skip=i))
    oracle_s = time.perf_counter()-start
    for repeat in range(4):
        start = time.perf_counter()
        plus,minus,touched,neighbors,old_keys = repair(i)
        elapsed = time.perf_counter()-start
        got = (base-minus)|plus
        print(json.dumps(dict(label=label,index=i,rep=repeat,local_ms=1000*elapsed,oracle_ms=1000*oracle_s,
            missing=len(oracle-got),extra=len(got-oracle),born=len(plus),retired=len(minus),
            touched=touched,neighbor_polygons=neighbors,old_marker_candidates=old_keys)),flush=True)
