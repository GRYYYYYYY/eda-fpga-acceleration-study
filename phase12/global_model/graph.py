"""Decode the directed RR graph and its physical node capacities."""
from collections import defaultdict,deque
import xml.etree.ElementTree as ET
class Graph:
    def __init__(self,raw):
        xml=ET.fromstring(raw)
        types={int(t.get('id')):{int(p.get('ptc')):p.text for p in t.findall('pin_class/pin')} for t in xml.find('block_types')}
        grid={(int(x.get('x')),int(x.get('y')),int(x.get('layer'))):int(x.get('block_type_id')) for x in xml.find('grid')}
        self.extents={};self.nodes={};self.opins=defaultdict(list);self.far=defaultdict(set);self.adj=defaultdict(list);self.edges=set()
        for n in xml.find('rr_nodes'):
            l=n.find('loc');v=int(n.get('id'));xyz=tuple(int(l.get(k)) for k in ('xlow','ylow','layer'));ptc=int(l.get('ptc'));kind=n.get('type')
            label=types[grid[xyz]].get(ptc,'') if kind in ('IPIN','OPIN') else ''
            self.nodes[v]=(kind,xyz,ptc,label,int(n.get('capacity')),n.get('direction'))
            self.extents[v]=tuple(int(l.get(k)) for k in ('xhigh','yhigh','layer'))
            if kind=='OPIN':self.opins[xyz,label].append(v)
        for e in xml.find('rr_edges'):
            a,b,sw=map(int,(e.get('src_node'),e.get('sink_node'),e.get('switch_id')))
            self.adj[a].append(b);self.edges.add((a,b,sw))
            if self.nodes[a][1][2]!=self.nodes[b][1][2]:self.far[a].add(b)
        self.direct=all(self.nodes[a][0]=='OPIN' and self.nodes[b][0].startswith('CHAN') for a,bs in self.far.items() for b in bs)
    def choices(self,coord,labels):
        return set().union(*(self.far[v] for label in labels for v in self.opins[tuple(coord),label]))
    def tree(self,roots,terminals,blocked=()):
        blocked=set(blocked);left=set(terminals);prev={u:None for u in roots if u not in blocked};q=deque(prev)
        while q and left:
            a=q.popleft()
            for b in self.adj[a]:
                if b in blocked or b in prev:continue
                if b in left:left.remove(b);prev[b]=a
                elif self.nodes[b][0].startswith('CHAN'):prev[b]=a;q.append(b)
        if left:return None
        edges={}
        for t in terminals:
            while t is not None and t not in edges:edges[t]=prev[t];t=prev[t]
        return edges

def allocation(options,capacity):
    """Maximum integral matching on a one-crossing-per-net relaxation; return a Hall cut on failure."""
    owners=defaultdict(list)
    def augment(net,seen,visited):
        if net in visited:return False
        visited.add(net)
        for slot in sorted(options[net]):
            if slot in seen:continue
            seen.add(slot)
            if len(owners[slot])<capacity[slot]:
                owners[slot].append(net);return True
            for j,other in enumerate(owners[slot]):
                if augment(other,seen,visited):
                    owners[slot][j]=net;return True
        return False
    for n in sorted(options,key=lambda k:(len(options[k]),str(k))):
        seen=set();visited=set()
        if not augment(n,seen,visited):
            neighbours=set().union(*(options[k] for k in visited))
            assert sum(capacity[t] for t in neighbours)<len(visited)
            return None,dict(nets=sorted(visited),resources=sorted(neighbours),capacity=sum(capacity[t] for t in neighbours))
    return {n:k for k,ns in owners.items() for n in ns},None
