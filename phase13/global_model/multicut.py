"""Three native wide LUTs, two receiving tracks, one restored outgoing switch."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from driver import *
from collections import defaultdict
sys.path.insert(0,str(H/'global_model'))
from graph import Graph
from verify import Inventory
def main():
    raw=(CACHE/'frac-direct.xml').read_bytes();g=Graph(raw)
    via=defaultdict(dict)
    for xyz,pin in sorted(g.opins):
        if pin!='clb.O[9]' or xyz[2] or min(xyz[:2])<3 or max(xyz[:2])>8:continue
        for e in sorted(g.choices(xyz,[pin])):
            for v in sorted(g.adj[e]):
                if g.nodes[v][0].startswith('CHAN'):via[xyz].setdefault(v,e)
    def choices():
        for a in via:
            for b in sorted(via.keys()-{a}):
                for t in sorted(via[a].keys() & via[b].keys()):
                    for c in sorted(via.keys()-{a,b}):
                        for u in sorted(via[b].keys() & via[c].keys()-{t}):
                            entries=[via[a][t],via[b][t],via[b][u],via[c][u]]
                            if len(set(entries+[t,u]))==6:yield a,b,c,t,u,entries
    a,b,c,t,u,entries=next(choices());x,y,z,h=entries
    exits={x:{t},y:{t},z:{u},h:{u}};tiles={a:{x},b:{y,z},c:{h}}
    alt=next(v for v in sorted(g.adj[x]) if g.nodes[v][0].startswith('CHAN') and v not in set(entries+[t,u]))
    dest=OUT/'fixtures';dest.mkdir(parents=True,exist_ok=True);name='three'
    inputs=[f'x{i}' for i in range(6)];outputs=['a','b','c']
    (dest/'three.blif').write_text('.model three\n.inputs '+' '.join(inputs)+'\n.outputs a b c\n'+''.join('.names '+' '.join(inputs+[n])+'\n'+word+' 1\n' for n,word in zip(outputs,['101010','110101','000101']))+'.end\n')
    root=ET.Element('vpr_constraints',tool_name='vpr');parts=ET.SubElement(root,'partition_list')
    for names,(xx,yy,layer) in [(['a'],a),(['b'],b),(['c'],c),(inputs,(-1,-1,0)),(['out:'+n for n in outputs],(-1,-1,1))]:
        p=ET.SubElement(parts,'partition',name=names[0])
        for n in names:ET.SubElement(p,'add_atom',name_pattern=n)
        ET.SubElement(p,'add_region',x_low=str(max(xx,0)),x_high=str(11 if xx<0 else xx),y_low=str(max(yy,0)),y_high=str(11 if yy<0 else yy),layer_low=str(layer),layer_high=str(layer))
    con=dest/'three.xml';con.write_bytes(ET.tostring(root))
    assert run(name,1,'three-base','frac-direct',con)['route']
    pair={k:read(folder(name,1,'three-base')/(name+'.'+k+'.gz')) for k in ('net','place')}
    pos=positions(folder(name,1,'three-base'),name);report={}
    for positive in (False,True):
        arm='three-'+('positive' if positive else 'negative')
        def prune(m):
            dst,src=map(int,m.groups())
            if src in exits and dst not in exits[src] and not(positive and src==x and dst==alt):return b''
            xyz=g.nodes[src][1]
            if xyz in tiles and dst in g.far.get(src,()) and dst not in tiles[xyz]:return b''
            return m[0]
        data=re.sub(rb'<edge sink_node="(\d+)" src_node="(\d+)" [^>]+>(?:</edge>)?',prune,raw)
        path=CACHE/(arm+'.xml');path.write_bytes(data);ad=OUT/'architectures';ad.mkdir(parents=True,exist_ok=True);(ad/(arm+'.xml.gz')).write_bytes(gzip.compress(data,mtime=0))
        inv=Inventory(path);starts={};ends={};witness={}
        for n in outputs:
            xyz=pos[n][:3];pad=pos['out:'+n];starts[n]=[i for i,(k,_,p,q) in inv.vertices.items() if k=='OPIN' and p==xyz]
            ends[n]=[i for i,(k,_,p,q) in inv.vertices.items() if k=='IPIN' and p==pad[:3] and q==3*pad[3]]
            assert ends[n] and starts[n]
            roots=g.opins[xyz,'clb.O[9]'];q=list(roots);pred={i:None for i in q}
            for i in q:
                if i in ends[n]:break
                for j in inv.adj[i]:
                    if j not in pred:pred[j]=i;q.append(j)
            assert i in ends[n];path_nodes=[]
            while i is not None:path_nodes.append(i);i=pred[i]
            witness[n]=path_nodes[::-1]
        surviving=lambda cut:[n for n in outputs if set(ends[n]) & inv.reach(starts[n],cut)]
        left=surviving({t,u});assert bool(left)==positive,(arm,left,t,u)
        assert surviving({t}) and surviving({u}) and sum(inv.vertices[v][1] for v in (t,u))==2
        r=run(name,1,arm,arm,con,packed=pair)
        assert r['route']==positive,(arm,r['exit'])
        report[arm]=dict(rr=sha(data),starts=starts,ends=ends,single_paths=witness,cut=[t,u],capacity=2,unseparated=left,alternate_switch=[x,alt],routed=r['route'])
    dump(OUT/'certificates/three-cut.json',report)
if __name__=='__main__':main()
