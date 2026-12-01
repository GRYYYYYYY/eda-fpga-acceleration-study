"""Common rule specification, serialized geometric outputs, and independent layout oracle."""
from collections import defaultdict
import klayout.db as k
import os

LAYERS={'met1':(68,20),'mcon':(67,44)}
TECH_ONLY=os.environ.get("RULE_SET")=="tech"
NANGATE=os.environ.get("RULE_SET")=="nangate"
ASAP=os.environ.get("RULE_SET")=="asap"
WIDTH,SPACE=(72,72) if ASAP else ((140,130) if NANGATE else (140,140))
RADIUS=max(WIDTH,SPACE) if TECH_ONLY or NANGATE or ASAP else 500
def encode(trans):
    master,r,x,y=trans
    return k.Trans(r%4,r>=4,x,y)
def ring(points):
    pts=[(p.x,p.y) for p in points]
    start=min(range(len(pts)),key=pts.__getitem__)
    return tuple(pts[start:]+pts[:start])
def polygon_key(p):
    return (ring(p.each_point_hull()),tuple(sorted(ring(p.each_point_hole(i)) for i in range(p.holes()))))
def edge(e): return (e.p1.x,e.p1.y,e.p2.x,e.p2.y)
RULE_FILTER={"width","spacing","cut"}
def markers(regions,cut_only=False):
    metal,cut=regions
    found=set()
    jobs=[]
    if not cut_only:
        if 'width' in RULE_FILTER: jobs.append(('width'+str(WIDTH),metal.width_check(WIDTH),True))
        if 'spacing' in RULE_FILTER: jobs.append(('space'+str(SPACE),metal.space_check(SPACE),True))
        if 'spacing' in RULE_FILTER and not TECH_ONLY and not NANGATE and not ASAP: jobs.append(('stress500',metal.space_check(500),True))
    if 'cut' in RULE_FILTER and not ASAP and not NANGATE: jobs.append(('enclose30',metal.enclosing_check(cut,30),False))
    for name,pairs,symmetric in jobs:
        for p in pairs.each():
            a,b=edge(p.first),edge(p.second)
            found.add((name,*sorted((a,b))) if symmetric else (name,a,b))
    if 'cut' not in RULE_FILTER: return found
    for p in (cut-metal).merged().each():
        found.add(('uncovered',*polygon_key(p)))
    return found
def anchor(m):
    if m[0]=='uncovered': return m[1][0]
    return m[1][:2]
def logical(cfg):
    return {'route':dict(cfg['routes']),'master':{m:dict(s) for m,s in cfg['masters'].items()},'inst':dict(cfg['instances'])}
def edit(state,ops):
    inverse=[]
    for kind,key,sub,value in ops:
        target=state[kind][key] if kind=='master' else state[kind]
        name=sub if kind=='master' else key
        inverse.append([kind,key,sub,target.get(name)])
        if value is None: del target[name]
        else: target[name]=value
    return inverse[::-1]
def oracle(cfg,ops):
    # A pristine logical hierarchy for every call. No candidate index, marker table,
    # flattened polygon or transformed coordinates cross this boundary.
    state=logical(cfg)
    edit(state,ops)
    layout=k.Layout()
    layout.dbu=.00025 if ASAP else (.0005 if NANGATE else .001)
    layers={l:layout.layer(*v) for l,v in LAYERS.items()}
    def fill(cell,shapes):
        for l,p in shapes.values(): cell.shapes(layers[l]).insert(k.Polygon.from_s(p))
    top=layout.create_cell('TOP')
    fill(top,state['route'])
    cells={}
    for name,shapes in state['master'].items():
        c=layout.create_cell(name);fill(c,shapes);cells[name]=c
    for name,r,x,y in state['inst'].values():
        # D4 table independent of flat engine's transform constructor.
        rot=[k.Trans.R0,k.Trans.R90,k.Trans.R180,k.Trans.R270,k.Trans.M0,k.Trans.M45,k.Trans.M90,k.Trans.M135][r]
        top.insert(k.CellInstArray(cells[name].cell_index(),k.Trans(x,y)*rot))
    # Encode directly from the full checker without using candidate keys or its canonicalizer.
    metal,cut=[k.Region(top.begin_shapes_rec(layers[l])).merged() for l in LAYERS]
    out=set()
    jobs=[('width'+str(WIDTH),metal.width_check(WIDTH)),('space'+str(SPACE),metal.space_check(SPACE))]
    if not ASAP and not NANGATE: jobs.append(('enclose30',metal.enclosing_check(cut,30)))
    if not TECH_ONLY and not NANGATE and not ASAP: jobs.append(('stress500',metal.space_check(500)))
    for label,pairs in jobs:
        for pair in pairs.each():
            edges=[tuple(c for pt in (e.p1,e.p2) for c in (pt.x,pt.y)) for e in (pair.first,pair.second)]
            if label!='enclose30': edges.sort()
            out.add((label,*edges))
    def canonical_loop(it):
        vertices=tuple((pt.x,pt.y) for pt in it)
        return min(vertices[i:]+vertices[:i] for i in range(len(vertices)))
    for poly in (cut-metal).merged().each():
        out.add(('uncovered',canonical_loop(poly.each_point_hull()),tuple(sorted(canonical_loop(poly.each_point_hole(h)) for h in range(poly.holes())))))
    return out
class Flat:
    def __init__(self,cfg):
        self.state=logical(cfg)
        self.refs=defaultdict(set)
        for i,(m,*_) in self.state['inst'].items(): self.refs[m].add(i)
    def keys(self,ops):
        touched=set()
        for kind,key,sub,val in ops:
            if kind=='route': touched.add(('',key))
            elif kind=='master':
                touched.update((i,sub) for i in self.refs[key])
            else:
                masters=[self.state['inst'][key][0]] if key in self.state['inst'] else []
                if val: masters.append(val[0])
                for m in masters: touched.update((key,s) for s in self.state['master'][m])
        return touched
    def get(self,key):
        i,s=key
        if i:
            inst=self.state['inst'].get(i)
            item=self.state['master'][inst[0]].get(s) if inst else None
        else: item=self.state['route'].get(s)
        if item:
            l,p=item
            shape=k.Polygon.from_s(p)
            return (l,shape.transformed(encode(inst)) if i else shape)
    def updates(self,ops):
        before=self.keys(ops)
        for kind,key,_,val in ops:
            if kind=='inst':
                if key in self.state['inst']: self.refs[self.state['inst'][key][0]].discard(key)
                if val: self.refs[val[0]].add(key)
        edit(self.state,ops)
        keys=before|self.keys(ops)
        return {key:self.get(key) for key in keys}
    def all(self):
        keys=[('',s) for s in self.state['route']]
        keys.extend((i,s) for i,(m,*_) in self.state['inst'].items() for s in self.state['master'][m])
        return {key:self.get(key) for key in keys}
