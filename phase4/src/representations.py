"""Measure separately materialized record layouts and their OLD-epoch invalidations."""
from array import array
from collections import Counter,defaultdict
import gzip,json,math,sys
from time import perf_counter_ns as clock
from model import Model,k,edges
from engines import Grid
from pathlib import Path

def q(values,p):
    a=sorted(values);return a[max(0,math.ceil(p*len(a))-1)] if a else 0

def bbox(flat):
    xs=flat[::2];ys=flat[1::2];return min(xs),min(ys),max(xs),max(ys)

class Probe(Model):
    def components(self,left,right):
        self.oldedges=[e for key in left.keys()-right.keys() for e in edges(left[key])]
        self.newedges=[e for key in right.keys()-left.keys() for e in edges(right[key])]
        return super().components(left,right)

def resident(obj,seen):
    if id(obj) in seen:return 0
    seen.add(id(obj));n=sys.getsizeof(obj)
    if isinstance(obj,dict):return n+sum(resident(k,seen)+resident(v,seen) for k,v in obj.items())
    if isinstance(obj,(set,tuple,list)):return n+sum(resident(v,seen) for v in obj)
    if hasattr(obj,'__dict__'):return n+resident(obj.__dict__,seen)
    return n

def run(src,dest):
    cfg=json.loads(src.read_text());raw=cfg['rectangles'];model=Probe(raw,cfg['distance'],'dependency')
    data,coords=model.machine.audit();by_coord={tuple(v):i for i,v in coords.items()}
    assert len(coords)==len(by_coord)
    tables={};potential=Counter(); blockers={};pieces={}
    with gzip.open(dest,'xt') as f:
        def write(row):print(json.dumps(row,separators=(',',':')),file=f)
        for name in 'ABCD':
            start=clock()
            rows=array('i');offset=array('I',[0]);reverse=defaultdict(list);guards={}
            seen=set();duplicates=0;reasons=Counter()
            for a,b,rule,m,blocked,visible in data:
                if name=='B' and not visible:continue
                if name=='C' and m is None:continue
                if name=='D' and visible:continue
                i=len(offset)-1;state=0 if m is None else 1 if visible else 2
                reasons[state]+=1
                ref=[a,b]+(blocked if name in ('B','D') else [])
                if name=='A':values=[rule,a,b]
                elif name=='B':values=[a,b,*m,*blocked]
                elif name=='C':
                    values=[a,b,*m,int(visible)];guards[i]=bbox(m[1:])
                    blockers[i]=len(blocked);pieces[i]=int(tuple(m[1:5]) not in (tuple(coords[a]),tuple(coords[b])) or tuple(m[5:]) not in (tuple(coords[a]),tuple(coords[b])))
                else:values=[rule,a,b,state,*blocked]
                rows.extend(values);offset.append(len(rows))
                for edge in set(ref):reverse[edge].append(i)
                duplicates+=len(ref)-len(set(ref))
            postings=array('I');pointers=array('I',[0])
            for edge in range(max(coords)+1):
                postings.extend(reverse.get(edge,[]));pointers.append(len(postings))
            fan=[len(reverse.get(edge,[])) for edge in coords]
            table=(rows,offset,postings,pointers);tables[name]=(*table,Grid(guards) if guards else None)
            write(dict(model=name,records=len(offset)-1,bytes=sum(a.buffer_info()[1]*a.itemsize for a in table),
                       allocated_python_arrays=sum(sys.getsizeof(a) for a in table),links=len(postings),duplicate_links=duplicates,
                       repeated_edge_refs=len(postings)-sum(v>0 for v in fan),fanout=[q(fan,x) for x in (.5,.95,.99,1)],
                       build_ns=clock()-start,states=reasons,guard_boxes=len(guards),resident_bytes=resident(tables[name],set())))
        def invalid(table,ids,boxes):
            rows,off,posts,ptr,grid=table
            hit=set()
            for e in ids:hit.update(posts[ptr[e]:ptr[e+1]])
            if grid:
                for b in boxes:hit.update(grid.query(b))
            return hit
        for j,(kind,nets,ops) in enumerate(cfg['transactions']):
            model.oldedges=[];model.newedges=[]
            st,_,_=model.transaction(ops)
            ids={by_coord[tuple(e)] for e in model.oldedges if tuple(e) in by_coord}
            boxes=list(map(bbox,model.oldedges+model.newedges))
            results={};c=set()
            for name,table in tables.items():
                t=clock()
                hit=set(range(len(table[1])-1)) if st['fallback'] else invalid(table,ids,boxes)
                results[name]=[len(hit),clock()-t]
                if name=='C':c=hit
            write(dict(index=j,kind=kind,fallback=st['fallback'],invalid=results,
                       blockers=sum(blockers[i] for i in c),fragmented=sum(pieces[i] for i in c),changed_old=len(ids),guard_boxes=len(boxes)))
            model.transaction([(key,raw.get(key)) for key,v in reversed(ops)])
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
