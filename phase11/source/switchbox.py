"""Construct the prespecified edge-only cross-die turn extension of the sparse RR graph."""
import hashlib,json
from native import P,CACHE,save
from rr import inventory
def main():
    raw=(CACHE/'frac-sparse.xml').read_bytes();nodes,root=inventory(raw)
    keys={};at={}
    for n in root.find('rr_nodes'):
        i=int(n.get('id'));kind,xyz,_=nodes[i]
        if kind not in ('CHANX','CHANY'):continue
        l=n.find('loc');key=(kind,n.get('direction'),*(l.get(k) for k in ('xlow','xhigh','ylow','yhigh','ptc')))
        keys[i]=key;at[key,xyz[2]]=i
    sw=next(s.get('id') for s in root.find('switches') if s.get('name')=='inter_die_seg_driver')
    extra=set()
    for e in root.find('rr_edges'):
        a,b=int(e.get('src_node')),int(e.get('sink_node'))
        if a not in keys or b not in keys or keys[a][0]==keys[b][0] or int(keys[a][-1])%10:continue
        z=nodes[a][1][2];assert z==nodes[b][1][2]
        extra.add((a,at[keys[b],1-z]))
    delta=''.join(f'<edge sink_node="{b}" src_node="{a}" switch_id="{sw}"></edge>\n' for a,b in sorted(extra)).encode()
    result=raw.replace(b'</rr_edges>',delta+b'</rr_edges>');assert result!=raw
    (CACHE/'frac-sb.xml').write_bytes(result)
    save(P/'architectures/frac-sb.edges.gz',delta)
    (P/'architectures/frac-sb.json').write_text(json.dumps(dict(parent='frac-sparse',edges_added=len(extra),switch=sw,sha256=hashlib.sha256(result).hexdigest()),indent=2)+'\n')
if __name__=='__main__':main()
