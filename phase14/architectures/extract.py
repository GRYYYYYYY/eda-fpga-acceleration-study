"""Recover physical sites, guarded resident exits and mandatory source crossing from native exports."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from common import *
from collections import defaultdict,Counter
sys.path.insert(0,str(ROOT/'phase12/global_model'))
from verify import Inventory
def model(g):
    n8=g.startswith('n8')
    pb=json.loads(read(ROOT/'phase12/architectures/n8-pb.json.gz') if n8 else (ROOT/'phase11/architectures/frac/local_fabric_graph.json').read_bytes())
    if 'arcs' not in pb:pb=pb['pb']
    rr=Inventory(CACHE/(g+'.xml'));pairs=Counter();mask=defaultdict(set)
    for u,v,sw in rr.edges:
        k,_,xyz,j=rr.vertices[u];l,_,other,_=rr.vertices[v]
        if xyz[2]==other[2]:continue
        pairs[k+'->'+l]+=1
        if k=='OPIN' and j>=40 and 0<xyz[0]<11 and 0<xyz[1]<11:mask[xyz].add(j-40)
    masks=set(map(tuple,map(sorted,mask.values())));assert len(masks)==1 and len(mask)==200
    visible=set(masks.pop());exits={};adj=defaultdict(list)
    for a,b,sw,guards,_ in pb['arcs']:adj[a].append((b,guards))
    for path,site in pb['sites'].items():
        if site['model']!='.names':continue
        modes=dict(site['guards']);start=path+':out[0]';seen={start};q=[start]
        for pin in q:
            for dest,guards in adj[pin]:
                if dest in seen or not all(modes.get(k)==v for k,v in guards):continue
                if ':in' in dest:continue
                seen.add(dest);q.append(dest)
        exits[path]=sorted(int(p[3:-1]) for p in seen if p.startswith(':O['))
    assert exits and all(exits.values())
    owners={path.split('/')[1] for path,qs in exits.items() if visible.intersection(qs)}
    return dict(mask=sorted(visible),owners=len(owners),exits=exits,crossings=pairs,alternative=any(not k.startswith('OPIN->') for k in pairs),paired_input_union=6 if n8 else 5,rr_sha=sha((CACHE/(g+'.xml')).read_bytes()),pb_source='phase12/architectures/n8-pb.json.gz' if n8 else 'phase11/architectures/frac/local_fabric_graph.json')
if __name__=='__main__':
    for g in ('frac-sparse','n8-sparse','n8-remote','n8-full'):
        out=model(g);dump(OUT/'architectures'/(g+'.json'),out);print(g,out['owners'],out['alternative'])
