"""Independently follow post-fixup local guarded arcs and routed RR switch triples."""
from collections import Counter,defaultdict
from driver import *
from domain import Fabric,read_trees
from checker import verify
sys.path.insert(0,str(H/'global_model'))
from verify import Inventory
def check(d,r,inv,pb):
    c=r['c'];pos=positions(d,c);lut,ff,_=read_blif(bench(c));assert not ff
    tree=ET.fromstring(read(d/(c+'.net.post_routing.gz')))
    aliases={}
    for b in tree.iter('block'):
        if b.get('instance')=='lut[0]' and b.get('name')!='open':
            old=b.get('name');out=b.findtext('outputs/port')
            if old!=out:
                assert lut[out]=={'inputs':[old],'cover':[['1','1']]},(old,out)
                aliases[old]=out;b.set('name',out)
    cells={aliases.get(n,n):dict(inputs=[aliases.get(v,v) for v in a['inputs']],cover=a['cover']) for n,a in lut.items() if n not in aliases.values()}
    clbs=set();pins={};modes=Counter();local_feedback=0
    for b in tree.findall('block'):
        if not b.get('instance').startswith('clb['):continue
        xyz=pos[b.get('name')][:3];clbs.add(xyz);w=original(b,{});i=dict(atoms={n:cells[n] for n in w['atoms']},ff={},far=[],sinks=dict.fromkeys(w['opins'].values()))
        w['init']=config_bits(i,w);verify(pb,i,w,set(range(20)))
        modes.update(w['modes'].values());local_feedback+=sum('out_local[' in a for a,sw in w['arcs'].values())
        for p,v in {**w['opins'],**w['banks']}.items():pins[xyz,'clb.'+p[1:]]=v
    raw=re.sub(rb'^Net \d+ \([^\n]+\): global net connecting:\n(?:\n|Block [^\n]+\n)*',b'',read(d/(c+'.route.gz')),flags=re.M)
    checks=Counter()
    for n,tr in read_trees(raw).items():
        for node,sw,_ in tr:
            if node.kind in ('OPIN','IPIN') and node.xyz in clbs:
                label=f'clb.O[{node.ptc-40}]' if node.kind=='OPIN' else f'clb.I[{node.ptc}]'
                assert pins[node.xyz,label]==n,(c,node,n)
                checks[node.kind]+=1
    return dict(rr=inv.route(d/(c+'.route.gz')),pb_modes=modes,pin_checks=checks,feedback_arcs=local_feedback,aliases=aliases)
def main():
    by=defaultdict(list)
    for p in sorted((OUT/'results/native').glob('*/receipt.json')):
        r=json.loads(p.read_bytes())
        if r['route']:by[r['graph']].append((p.parent,r))
    out={};n8=json.loads(read(H/'architectures/n8-pb.json.gz'));frac=Fabric('frac').g
    for graph,rows in sorted(by.items()):
        inv=Inventory(CACHE/(graph+'.xml'))
        for d,r in rows:out[d.name]=check(d,r,inv,n8 if graph.startswith('n8') else frac)
    dump(OUT/'results/physical.json',out);print('Verified',len(out),'native completions')
if __name__=='__main__':main()
