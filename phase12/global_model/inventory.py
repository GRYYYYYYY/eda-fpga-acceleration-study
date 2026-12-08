"""Compare native RR identities and adjacency from two separate XML readers."""
import json
from verify import Inventory,CACHE,P
from graph import Graph
def main():
    out={}
    for name in json.loads((P/'architectures/rr-hashes.json').read_text()):
        path=CACHE/(name+'.xml');a=Graph(path.read_bytes());b=Inventory(path)
        assert a.nodes.keys()==b.vertices.keys() and a.edges==b.edges
        for k,(kind,xyz,ptc,label,cap,direction) in a.nodes.items():
            assert [kind,cap,xyz,ptc]==b.vertices[k]
            assert a.extents[k]==b.extents[k] and direction==b.direction[k]
        private={}
        for (coord,label) in a.opins:
            if coord[2]==0 and label.startswith('clb.O[') and int(label.split('[')[1][:-1])<10:
                for v in a.choices(coord,[label]):private.setdefault(v,set()).add(coord)
        out[name]=dict(nodes=len(a.nodes),edges=len(a.edges),direct=a.direct,cross_edges=sum(map(len,a.far.values())),
                       wide_first_entries=len(private),shared_wide_entries=sum(len(owners)>1 for owners in private.values()))
        del a,b
    (P/'results/rr-comparison.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
