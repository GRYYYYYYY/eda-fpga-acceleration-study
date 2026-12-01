"""Flat merged spacing oracle after deletion and rollback on a routed layer."""
import sys
import time
import json
import hashlib
import klayout.db as db

def key(pair):
    return tuple(sorted((edge.p1.x, edge.p1.y, edge.p2.x, edge.p2.y)
                        for edge in (pair.first, pair.second)))

def scan(boxes, skip=None):
    start = time.perf_counter()
    region = db.Region()
    for i, coords in enumerate(boxes):
        if i != skip:
            region.insert(db.Box(*coords))
    polygons = region.merged()
    merged = time.perf_counter()
    pairs = {key(p) for p in polygons.space_check(gap).each()}
    return pairs, merged - start, time.perf_counter() - merged

def near(pair, coords):
    x, y, u, v = coords
    for a,b,c,d in pair:
        if max(a,c) >= x-2*gap and min(a,c) <= u+2*gap and max(b,d) >= y-2*gap and min(b,d) <= v+2*gap:
            return True
    return False

filename, threshold = sys.argv[1:]
gap = int(threshold)
with open(filename) as stream:
    rows = [tuple(map(int, line.split())) for line in stream]
boxes = [r[2:] for r in rows if r[1] == 2]
reference, prep, check = scan(boxes)
print(json.dumps(dict(boxes=len(boxes), reference=len(reference), prep_s=prep, check_key_s=check)), flush=True)
order = sorted(range(len(boxes)), key=lambda i: max(boxes[i][2]-boxes[i][0], boxes[i][3]-boxes[i][1]))
for label, i in [('median',order[len(order)//2]),('longest',order[-1])]:
    edited, prep, check = scan(boxes, i)
    born, retired = edited-reference, reference-edited
    print(json.dumps(dict(edit=label, row=i, box=boxes[i], born=len(born), retired=len(retired),
        outside_2R=sum(not near(p,boxes[i]) for p in born|retired), prep_s=prep, check_key_s=check)),flush=True)
restored, _, _ = scan(boxes)
assert restored == reference
print(json.dumps(dict(rollback_match=True, sha256=hashlib.sha256(repr(sorted(restored)).encode()).hexdigest())))
