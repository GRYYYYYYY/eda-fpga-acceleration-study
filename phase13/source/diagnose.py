from driver import *
from partition import decide,audit
from domain import Fabric
from checker import verify
from serialize import serialize
from concurrent.futures import ProcessPoolExecutor
def instance(c,block,groups,pos):
    lut,_,users=read_blif(bench(c));owner={a:n for n,atoms in groups.items() for a in atoms}
    atoms=groups[block];ends={a:sorted({owner[u] for u in users.get(a,()) if u in owner}-{block}) for a in atoms}
    return dict(name=block,atoms={a:lut[a] for a in atoms},ff={},sinks={a:v for a,v in ends.items() if v},far=[a for a in atoms if lut[a]['inputs'] and any(pos[u][2]!=pos[block][2] for u in ends[a])])
def reduced(i,names):
    return dict(name=i['name'],atoms={n:i['atoms'][n] for n in names},ff={},sinks={n:['out:'+n] for n in names},far=sorted(set(names)&set(i['far'])))
def lock_fixture(name,i):
    atoms=i['atoms'];pins=sorted({p for a in atoms.values() for p in a['inputs']}-atoms.keys());outputs=sorted(atoms)
    folder=OUT/'fixtures';folder.mkdir(exist_ok=True)
    raw=[f'.model {name}','.inputs '+' '.join(pins),'.outputs '+' '.join(outputs)]
    for n,a in atoms.items():
        raw+=['.names '+' '.join([*a['inputs'],n])]+[' '.join(row) for row in a['cover']]
    (folder/(name+'.blif')).write_text('\n'.join(raw+['.end','']))
    root=ET.Element('vpr_constraints',tool_name='vpr');parts=ET.SubElement(root,'partition_list')
    for lab,items,z in [('logic',atoms,0),('pad',pins,0),('near',['out:'+n for n in atoms if n not in i['far']],0),('far',['out:'+n for n in i['far']],1)]:
        if not items:continue
        part=ET.SubElement(parts,'partition',name=lab)
        for n in sorted(items):ET.SubElement(part,'add_atom',name_pattern=n)
        xy=('5','5') if lab=='logic' else ('0','11')
        ET.SubElement(part,'add_region',x_low=xy[0],x_high=xy[1],y_low=xy[0],y_high=xy[1],layer_low=str(z),layer_high=str(z))
    path=folder/(name+'.xml');path.write_bytes(ET.tostring(root));return path
def analyze(job):
    c,s,policy=job;d=H/'results/flows'/f'{c}-{s}-fixed-sparse-{policy}-128'
    tree,ws,groups=physical(d,c);pos=positions(d,c);f=Fabric('frac');mask=f.mask['sparse']
    pair={ext:read(d/(c+'.'+ext+'.gz')) for ext in ('net','place')}
    con=H/'experiments'/f'{c}-{s}.xml';tag='diag-'+policy
    sparse=run(c,s,tag+'-sparse',constraints=con,packed=pair);full=run(c,s,tag+'-full','frac-direct',constraints=con,packed=pair)
    spec=ET.parse(ROOT/'phase11/architectures/frac.xml').find(".//complexblocklist/pb_type[@name='clb']")
    evidence=[];first=None;missing=[]
    for tile in tree.findall('block'):
        n=tile.get('name')
        if n not in ws:continue
        i=instance(c,n,groups,pos);w=ws[n];w['init']=config_bits(i,w);verify(f.g,i,w,f.mask['direct'])
        blocked=sorted(a for p,a in w['opins'].items() if a in i['far'] and int(p[3:-1]) not in mask)
        if not blocked:trial=w;cert=None
        else:trial,cert,_=decide(f,i,mask)
        if cert:
            audit(f,i,mask,cert)
            if first is None:first=i
        else:
            verify(f.g,i,trial,mask)
            if blocked:serialize(tile,trial,i,spec)
        if blocked:missing.append(n)
        evidence.append(dict(cluster=n,xyz=pos[n],instance=i,blocked=blocked,proof=cert,witness=trial))
    answer=dict(c=c,seed=s,policy=policy,sparse=sparse['route'],full=full['route'],disconnected=missing,unsat=[r['cluster'] for r in evidence if r['proof']])
    if first is None:
        data=ET.tostring(tree);pair['net']=data;pair['place']=re.sub(rb'Netlist_ID: SHA256:[a-f0-9]{64}',b'Netlist_ID: SHA256:'+sha(data).encode(),pair['place'])
        answer['repair']=run(c,s,tag+'-repair',constraints=con,packed=pair)['route']
    if policy=='hybrid':
        if first:
            names=sorted(first['atoms'])
            for a in names[:]:
                reduced_i=reduced(first,[v for v in names if v!=a])
                if decide(f,reduced_i,mask)[1]:names.remove(a)
            i=reduced(first,names);_,cert,_=decide(f,i,mask);audit(f,i,mask,cert)
            for a in names:
                sub=reduced(first,[v for v in names if v!=a]);w,_,_=decide(f,sub,mask);verify(f.g,sub,w,mask)
        elif missing:
            item=next(r for r in evidence if r['blocked']);i=reduced(item['instance'],item['blocked'][:1])
        else:i=None
        if i:
            name=f'min-{c}-{s}';path=lock_fixture(name,i);answer['minimal']=dict(instance=i,kind='deletion-minimal local refutation' if first else 'one stranded binding')
            for arm in ['frac-direct','frac-sparse']:
                answer['minimal'][arm]=run(name,s,arm,arm,path)['route']
    dump(OUT/'certificates'/f'{tag}-{c}-{s}.json.gz',evidence);dump(OUT/'results'/f'{tag}-{c}-{s}.json',answer);print(c,s,policy,len(missing),len(answer['unsat']),full['route'],flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(6) as pool:list(pool.map(analyze,[(c,s,p) for c in ('apex4','misex3') for s in (1,7) for p in ('stock','permute','bounded','hybrid')]))
