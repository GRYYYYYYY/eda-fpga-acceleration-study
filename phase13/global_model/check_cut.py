"""Check a serialized separator using only raw RR XML, native pins and the saved proof."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from driver import *
sys.path.insert(0,str(H/'global_model'))
from verify import Inventory
def main():
    from collections import deque
    cert=json.loads((OUT/'certificates/three-cut.json').read_bytes());graphs={}
    pos=positions(folder('three',1,'three-base'),'three')
    for arm,p in cert.items():
        graph=CACHE/(arm+'.xml');assert sha(graph.read_bytes())==p['rr'];g=Inventory(graph);graphs[arm]=g
        cut=set(p['cut']);assert len(cut)==2 and sum(g.vertices[v][1] for v in cut)==2<3
        survive=[]
        for n in ('a','b','c'):
            xyz=pos[n][:3];pad=pos['out:'+n]
            starts={v for v,(k,cap,pt,j) in g.vertices.items() if k=='OPIN' and pt==xyz}
            ends={v for v,(k,cap,pt,j) in g.vertices.items() if k=='IPIN' and pt==pad[:3] and j==3*pad[3]}
            assert starts==set(p['starts'][n]) and ends==set(p['ends'][n])
            path=p['single_paths'][n];assert path[0] in starts and path[-1] in ends and all(b in g.adj[a] for a,b in zip(path,path[1:]))
            if g.reach(starts,cut)&ends:survive.append(n)
        assert survive==p['unseparated'] and bool(survive)==(arm=='three-positive')
    neg,pos=graphs['three-negative'],graphs['three-positive']
    assert pos.vertices==neg.vertices and not neg.edges-pos.edges
    delta=pos.edges-neg.edges;assert len(delta)==1
    triple=delta.pop();assert list(triple[:2])==cert['three-positive']['alternate_switch']
    print('Three independently reachable nets, separator capacity two, restored RR edge',triple)
if __name__=='__main__':main()
