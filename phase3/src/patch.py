"""Tight query bounds with the same fragment certificate as the fixed-tile version."""
from collections import defaultdict
from time import perf_counter_ns as clock
from engines import Grid, PITCH, geom, counts, prepare, turn, coalesce
from bisect import bisect_left

def partition(boxes,d):
    patches={}
    for b in boxes:
        for axis in (0,1):
            x,y,u,v=turn(b,axis)
            low=y-d-1;high=v+2
            for i in range(x//PITCH,(u-1)//PITCH+1):
                for j in range(low//PITCH,(high-1)//PITCH+1):
                    bounds=max(x,i*PITCH),min(u,(i+1)*PITCH),max(low,j*PITCH),min(high,(j+1)*PITCH)
                    key=axis,i,j
                    if key in patches:
                        a,h,l,c=patches[key];s,e,bottom,top=bounds
                        bounds=min(s,a),max(h,e),min(l,bottom),max(top,c)
                    patches[key]=bounds
    return patches
class Tight:
    def __init__(self,data,d):
        self.d=d;self.index=Grid(data)
        self.keys=geom(list(data.values()),d,counts())
        self.spans=defaultdict(list)
        for m in sorted(self.keys):self.spans[m[:4]].append(m[4:])
    def read(self,patches,row):
        pieces={}
        for key,limits in patches.items():
            a,h,l,c=limits;t=clock()
            ids=self.index.query(turn((a,l-1,h,c+self.d+1),key[0]))
            boxes=[self.index.data[i] for i in ids];u=clock();row['query_ns']+=u-t
            pieces[key]=geom(boxes,self.d,row,key[0],limits)
            row['geometry_ns']+=clock()-u
        return pieces
    def transaction(self,raw,trace=False):
        t=clock();ops=prepare(raw);row=counts();u=clock();row['convert_ns']=u-t
        boxes=[b for k,v in ops for b in (self.index.data.get(k),v) if b]
        patches=partition(boxes,self.d);row['boundary_ns']=clock()-u
        before=self.read(patches,row)
        t=clock();self.index.update(ops);row['mutation_ns']=clock()-t
        after=self.read(patches,row)
        t=clock();changes=defaultdict(list)
        for key in patches:
            old,new=before[key],after[key]
            for label in {p[:4] for p in old^new}:
                changes[label].append((patches[key][:2],[p[4:] for p in new if p[:4]==label]))
        row['boundary_ns']+=clock()-t
        t=clock();born=set();retired=set()
        for label,items in changes.items():
            runs=self.spans[label]
            # Retain the whole old marker if its remote endpoint crosses the window.
            initial=set(runs)
            for (a,b),parts in sorted(items):
                i=bisect_left(runs,(a,))
                if i and runs[i-1][1]>=a:i-=1
                j=i
                while j<len(runs) and runs[j][0]<=b:j+=1
                for l,h in runs[i:j]:
                    if l<a:parts.append((l,min(a,h)))
                    if h>b:parts.append((max(b,l),h))
                runs[i:j]=coalesce(parts)
            final=set(runs)
            born.update((*label,*v) for v in final-initial)
            retired.update((*label,*v) for v in initial-final)
            if not runs:del self.spans[label]
        self.keys.difference_update(retired);self.keys.update(born)
        row.update(commit_ns=clock()-t,initial=len(boxes),expanded=len(patches),
                   reason='tight support splice',changed_supports=len(changes),
                   descriptor=[(k,v,sorted(before[k]),sorted(after[k])) for k,v in patches.items()] if trace else None)
        return row,born,retired
