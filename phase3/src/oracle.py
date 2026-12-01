"""Reconstruct the full merged mask, then sweep its oriented contour crossings.
No raw sweep, tile summaries, indexes, or candidate marker encoding are imported.
"""
from collections import defaultdict
import klayout.db as k
import hashlib
import json

def digest(keys):
    return hashlib.sha256(json.dumps(sorted(keys),separators=(',',':')).encode()).hexdigest()

def full(rectangles, distance, native=False):
    layer=k.Region()
    for xy in rectangles:
        layer.insert(k.Box(*xy))
    layer.merge()
    return contour_oracle(layer,distance,native)

def contour_oracle(layer,distance,native=False):
    out=set()
    for axis in (0,1):
        changes=defaultdict(list)
        for edge in layer.edges().each():
            (u,a),(v,b)=[(p.y,p.x) if axis else (p.x,p.y) for p in (edge.p1,edge.p2)]
            if a!=b: continue
            changes[min(u,v)].append(a)
            changes[max(u,v)].append(a)
        crossings=set()
        pending={}
        for x in sorted(changes):
            for z in changes[x]:
                if z in crossings: crossings.remove(z)
                else: crossings.add(z)
            ys=sorted(crossings)
            assert len(ys)%2==0
            labels={(axis,i%2,y,z) for i,(y,z) in enumerate(zip(ys,ys[1:])) if z-y<distance}
            for key in pending.keys()-labels:
                out.add((*key,pending.pop(key),x))
            for key in labels-pending.keys():
                pending[key]=x
        assert not pending
    if not native: return out
    pairs=set()
    for rule,values in [('w',layer.width_check(distance)),('s',layer.space_check(distance))]:
        for pair in values.each():
            es=sorted((e.p1.x,e.p1.y,e.p2.x,e.p2.y) for e in [pair.first,pair.second])
            pairs.add((rule,*es))
    return out,pairs
