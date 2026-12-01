"""Fixed-delay combinational .names graph; break sequential arcs at latch outputs."""
import collections,graphlib,heapq,json,pathlib,random,sys,time
ns=time.perf_counter_ns
f=pathlib.Path(sys.argv[1]); t=ns()
pred={}
for line in f.read_text().replace('\\\n',' ').splitlines():
    words=line.split()
    if words[:1]==['.names']:
        pred[words[-1]]=words[1:-1]
order=list(graphlib.TopologicalSorter(pred).static_order())
ids={k:i for i,k in enumerate(order)}
p=[[ids[x] for x in pred.get(name,[])] for name in order];children=[[] for _ in order]
for v,parents in enumerate(p):
    for u in parents:children[u].append(v)
rng=random.Random(811)
weights=[rng.randrange(2,12) for _ in order]
def value(v,a):return max((a[u] for u in p[v]),default=0)+weights[v]
def full():
    a=[0]*len(order)
    for i in range(len(a)): a[i]=value(i,a)
    return a
a=full()
print(json.dumps(dict(nodes=len(a),edges=sum(map(len,p)),build_ns=ns()-t)))
for size in [1,8,max(1,len(a)//10)]:
    for rep in range(8):
        changes=rng.sample(range(len(a)),size)
        for v in changes: weights[v]=2 if weights[v]>2 else 11
        t=ns();dirty=set(changes);q=list(dirty);heapq.heapify(q);visits=edges=0
        while q:
            v=heapq.heappop(q);dirty.remove(v);visits+=1;edges+=len(p[v]);x=value(v,a)
            if x!=a[v]:
                a[v]=x
                for u in children[v]:
                    if u not in dirty:dirty.add(u);heapq.heappush(q,u)
        local=ns()-t;t=ns();ref=full();whole=ns()-t
        if ref!=a:raise ValueError('arrival mismatch')
        print(json.dumps(dict(k=size,rep=rep,visited=visits,edges=edges,local_ns=local,full_ns=whole)))
