"""Balanced group exchanges on the driver-to-sink hypergraph."""
import hashlib,random,time
from collections import defaultdict
from driver import *
def assign(c,s,method):
    start=time.monotonic();_,w,groups=physical(folder(c,s,'free'),c)
    owner={a:n for n,atoms in groups.items() for a in atoms};lut,_,users=read_blif(bench(c))
    nets={a:(owner[a],sorted({owner[b] for b in bs if b in owner}-{owner[a]})) for a,bs in sorted(users.items()) if a in owner and (a not in lut or lut[a]['inputs'])}
    nets={a:(n,bs) for a,(n,bs) in nets.items() if bs}
    inc=defaultdict(set)
    for a,(n,bs) in nets.items():
        for k in [n,*bs]:inc[k].add(a)
    rng=random.Random(s);z={};classes=[]
    for sites in [sorted(w),sorted(set(groups)-set(w))]:
        rng.shuffle(sites);classes.append(sites)
        for i,n in enumerate(sites):z[n]=i%2
    def crosses(a):
        n,bs=nets[a];return int(any(z[b]!=z[n] for b in bs))
    state={a:crosses(a) for a in nets};load=defaultdict(int)
    for a,v in state.items():load[nets[a][0]]+=v
    def score():
        return [sum(max(0,load[n]-6) for n in w),sum(state.values())]
    initial=score();moves=[]
    if method!='hash':
        for sweep in range(4):
            moved=0
            for sites in classes:
                for n in sites:
                    choices=[k for k in sites if z[k]!=z[n]];rng.shuffle(choices);best=(0,0);winner=None
                    for k in choices[:24]:
                        touch=inc[n]|inc[k];z[n],z[k]=z[k],z[n]
                        diff=defaultdict(int)
                        for a in touch:diff[nets[a][0]]+=crosses(a)-state[a]
                        z[n],z[k]=z[k],z[n]
                        excess=sum(max(0,load[m]+v-6)-max(0,load[m]-6) for m,v in diff.items() if m in w)
                        key=(excess if method=='local' else 0,sum(diff.values()))
                        if key<best:best=key;winner=k
                    if winner is not None:
                        k=winner;z[n],z[k]=z[k],z[n]
                        for a in inc[n]|inc[k]:
                            v=crosses(a);load[nets[a][0]]+=v-state[a];state[a]=v
                        moves.append([n,k,*best]);moved+=1
            if not moved:break
    path=OUT/'partitions'/f'{c}-{s}-{method}.xml';path.parent.mkdir(parents=True,exist_ok=True)
    root=ET.Element('vpr_constraints',tool_name='vpr');parts=ET.SubElement(root,'partition_list')
    for die in (0,1):
        p=ET.SubElement(parts,'partition',name='die'+str(die))
        for n in sorted(groups):
            if z[n]==die:
                for a in groups[n]:ET.SubElement(p,'add_atom',name_pattern=a)
        ET.SubElement(p,'add_region',x_low='0',x_high='11',y_low='0',y_high='11',layer_low=str(die),layer_high=str(die))
    path.write_bytes(ET.tostring(root));dump(path.with_suffix('.json'),dict(group_layers=z,groups=groups,before=initial,after=score(),exchanges=moves,seconds=time.monotonic()-start));return path
