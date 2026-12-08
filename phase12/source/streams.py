"""Verify proposal coordinates, obligations and decisions from native files; independently solve the pair panel."""
import csv,gzip,io,json,operator,subprocess,tempfile,sys
from collections import Counter,defaultdict
from functools import reduce
import xml.etree.ElementTree as ET
from flow import P,H,read
def table(path,fields=None):
    with gzip.open(path,'rt') as f:return list(csv.DictReader(f,delimiter='\t',fieldnames=fields))
def ids(s):return [int(i) for i in s.split(',') if i]
def sites(s):return {int(a):int(p) for pair in s.split(',') if pair for a,p in [pair.split(':')]}
def catalog(d,r):
    spec={}
    if r['contract']=='fixed':
        file=H/'fixtures/ten.xml' if r['circuit']=='ten' else P/'experiments'/f"{r['circuit']}-{r['seed']}.xml"
        for part in ET.parse(file).findall('.//partition'):
            dom=set()
            for region in part.findall('add_region'):dom.update(range(int(region.get('layer_low')),int(region.get('layer_high'))+1))
            for atom in part.findall('add_atom'):spec[atom.get('name_pattern')]=sum(1<<z for z in dom)
    atoms={}
    for row in read(d/'atoms.tsv.gz').decode().splitlines():
        a,n,dmask,model,inp,out=row.split('\t')
        assert int(dmask)==spec.get(n,3),(n,dmask,spec.get(n,3))
        fields=out.split(':')
        atoms[int(a)]=dict(mask=int(dmask),inputs=ids(inp),net=int(fields[0]) if out else -1,
                           constant=bool(out and int(fields[1])),sinks=ids(fields[2]) if out else [],model=model)
    return atoms
def main():
    queries={};pending=[];summaries=[];counts=Counter();panel=[]
    def submit(members,atoms,far):
        key=tuple((atoms[a]['net'],int(a in far),tuple(sorted(set(atoms[a]['inputs'])))) for a in sorted(members))
        return queries.setdefault(key,len(queries))
    for folder in ('flows','panel'):
        for d in sorted((P/'results'/folder).iterdir()):
            if not (d/'proposals.tsv.gz').exists():continue
            r=json.loads((d/'receipt.json').read_text());atoms=catalog(d,r)
            parent=table(d/'proposals.tsv.gz');assert parent
            ref={x['seq']:x for x in parent};fields=list(parent[0])
            streams=[(r['policy'],parent)]+[(p.name.split('-')[1].split('.')[0],table(p,fields)) for p in sorted(d.glob('panel-*.tsv.gz'))]
            for policy,stream in streams:
                counter=Counter();cl=set()
                for x in stream:
                    before=sites(x['before']);proposed=ids(x['candidate']);members=list(before)+proposed
                    dom=reduce(operator.and_,(atoms[a]['mask'] for a in members),3);assert dom==int(x['domain'])
                    far={a for a in members if dom and not atoms[a]['constant'] and any(not (atoms[s]['mask']&dom) for s in atoms[a]['sinks'])}
                    assert far==set(ids(x['far']));final=sites(x['final']);assert set(final)==set(members)
                    if x['status']=='reject':assert all(final[a]==v for a,v in before.items()) and all(final[a]<0 for a in proposed)
                    if x['repair']=='rollback':assert x['final']==x['tentative']
                    if x['repair'] in ('permutation','reassignment','exact') and x['status']=='accept':
                        tmp=sites(x['tentative']);assert all(final[a]>=0 for a in members) and all(final[a]//3<6 for a in far)
                        assert len(set(final.values()))==len(final)
                        by=defaultdict(list)
                        for a,v in final.items():by[v//3].append(a)
                        for group in by.values():
                            assert len(group)==1 or len(group)==2 and all(final[a]%3!=2 for a in group) and len(set.union(*(set(atoms[a]['inputs']) for a in group)))<=5
                        assert sum(tmp[a]!=v for a,v in final.items())==int(x['moved']);cl.add(x['cluster'])
                    cut=int(x['cut'])
                    if cut:
                        assert x['status']=='reject' and dom and r['arm']=='sparse'
                        pending.append((submit(members,atoms,far),d.name,policy,int(x['seq']),cut))
                    if folder=='panel' and policy!='panel':
                        stock=ref[x['seq']];assert all(stock[k]==x[k] for k in ('before','candidate','cluster','domain','far'))
                        panel.append([d.name,int(x['seq']),policy,stock['status'],x['status'],cut,x['repair'],submit(members,atoms,far),int(x['total_ns'])])
                    counter['trials']+=1;counter[x['status']]+=1;counter['cut'+str(cut)]+=1;counter['exact_'+x['exact']]+=1;counter[x['repair']]+=1
                    for k,v in x.items():
                        if k.endswith('_ns') or k in ('nodes','backtracks','moved'):counter[k]+=int(v)
                summaries.append(dict(stream=d.name,policy=policy,repaired_cluster_ids=len(cl),**counter))
                if folder=='panel' and policy=='panel':
                    baseline=P/'results/flows'/d.name.replace('-panel-','-stock-')/'receipt.json'
                    expected=json.loads(baseline.read_text())
                    assert all(r['hashes'].get(r['circuit']+'.'+k)==expected['hashes'].get(r['circuit']+'.'+k) for k in ('net','place','route','net.post_routing'))
    with tempfile.TemporaryDirectory() as tmp:
        exe=tmp+'/partition';subprocess.run(['g++','-std=c++17','-O2',str(P/'solvers/partition.cpp'),'-o',exe],check=True)
        data=''.join(str(len(key))+'\n'+''.join(f"{n} {remote} {len(inputs)} "+' '.join(map(str,inputs))+'\n' for n,remote,inputs in key) for key in queries)
        results=[list(map(int,l.split())) for l in subprocess.check_output([exe],input=data,text=True).splitlines()]
    assert len(results)==len(queries)
    for q,*rest in pending:assert results[q][0]==0,rest
    def save(path,data):path.write_bytes(gzip.compress(data.encode(),mtime=0))
    save(P/'proofs/hard-admissions.json.gz',json.dumps(dict(instances=list(queries),checks=pending,status_nodes_ns=results),separators=(',',':')))
    fh=io.StringIO();w=csv.writer(fh);w.writerow(['stream','seq','policy','stock_status','decision','cut','repair','reference_id','transaction_ns','projection_sat','dp_states','dp_ns'])
    for row in panel:w.writerow(row+results[row[-2]])
    save(P/'results/same-stream.csv.gz',fh.getvalue())
    (P/'results/trials.json').write_text(json.dumps(summaries,indent=1)+'\n')
    print('verified',len(summaries),'streams',len(queries),'distinct inputs',len(pending),'hard rejections',len(panel),'paired policy decisions')
if __name__=='__main__':main()
