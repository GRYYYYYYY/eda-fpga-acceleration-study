"""Check forced use of observed high-contention RR nodes, including pairs."""
from discover import *
def main():
    graph=CACHE/'frac-sparse.xml';g=Inventory(graph)
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp);exe=p/'mandatory';edges=sorted({(u,v) for u,v,_ in g.edges})
        rr=p/'rr';rr.write_text(f'{len(g.vertices)} {len(edges)}\n'+''.join(f'{u} {v}\n' for u,v in edges))
        subprocess.run(['g++','-O2','-std=c++17',str(P/'global_model/mandatory.cpp'),'-o',exe],check=True)
        rows={}
        for cert in sorted((OUT/'certificates').glob('*.json.gz')):
            data=json.loads(read(cert))
            if not isinstance(data,dict) or 'nets' not in data:continue
            candidates=sorted((int(u) for u in data['independent_path_contention'] if g.vertices[int(u)][0].startswith('CHAN')),key=lambda u:(-len(data['independent_path_contention'][str(u)]),u))[:4]
            # All individually reachable nets whose stored witness touches the cut
            # are candidates, including nets with a changed source binding.
            jobs=[];groups=[];nets=data['nets']
            hits=defaultdict(set)
            for n,x in nets.items():
                for path in x['individual_paths']:
                    for u in set(candidates).intersection(path):hits[u].add(n)
            for cut in [[u] for u in candidates]+list(itertools.combinations(candidates,2)):
                members=sorted(set.union(*(hits[u] for u in cut)));group=dict(cut=cut,capacity=sum(g.vertices[u][1] for u in cut),tested=members,forced={})
                groups.append(group)
                for n in members:
                    x=nets[n];dst=sorted(x['ends'])
                    jobs.append((group,n,dst,vector(cut)+' '+vector(x['all_sources'])+' '+str(len(dst))+' '+' '.join(vector(x['ends'][k]) for k in dst)))
            res=subprocess.check_output([exe,rr],input=str(len(jobs))+'\n'+'\n'.join(j[-1] for j in jobs),text=True).splitlines()
            assert len(jobs)==len(res)
            for (group,n,dst,_),val in zip(jobs,res):
                if int(val)<0:continue
                end=dst[int(val)];x=nets[n];assert not g.reach(x['all_sources'],set(group['cut'])).intersection(x['ends'][end]);group['forced'][n]=end
            rows[cert.name[:-8]]=groups
        dump(OUT/'results/hotcuts.json.gz',rows)
        print('placements',len(rows),'cuts',sum(map(len,rows.values())),'forced',sum(len(q['forced']) for gs in rows.values() for q in gs),'deficits',sum(len(q['forced'])>q['capacity'] for gs in rows.values() for q in gs))
if __name__=='__main__':main()
