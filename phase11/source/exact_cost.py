"""Head-to-head with identical full-input and result verification on the uniform mask."""
import csv,gzip,json,sys
from time import monotonic
from native import P,read
sys.path.insert(0,str(P/'oracle'))
from domain import cases,Fabric
from checker import verify
from partition import decide,audit
from study import mismatch
def main():
    f=Fabric('frac');mask=f.mask['sparse'];rows=[]
    directory=P/'results/exact-only';directory.mkdir(exist_ok=True)
    for file in sorted((P/'results/local').glob('frac-*-sparse.json.gz')):
        _,c,ss,_=file.name.split('.')[0].split('-');seed=int(ss)
        records=json.loads(read(file));instances=cases('frac',c,seed);alt=[]
        for r in records:
            i,w,_=instances[r['cluster']]
            t=monotonic();verify(f.g,i,w,f.mask['direct']);cert=None
            if mismatch(i,w,mask):v,cert,stats=decide(f,i,mask)
            else:v=w;stats={'nodes':0}
            if v:verify(f.g,i,v,mask)
            else:audit(f,i,mask,cert)
            duration=monotonic()-t
            assert bool(v)==(r['status']=='SAT')
            moved=sum(v['atoms'][n][0]!=p for n,(p,_) in w['atoms'].items()) if v else None
            rows.append(dict(circuit=c,seed=seed,cluster=i['name'],status=r['status'],exact_seconds=duration,
                        hybrid_seconds=r['metrics']['seconds'],exact_moved=moved,hybrid_moved=r['metrics'].get('moved_atoms'),
                        exact_changed_pins=sum(w['opins'].get(p)!=n for p,n in v['opins'].items()) if v else None,
                        hybrid_changed_pins=r['metrics'].get('changed_bindings'),nodes=stats['nodes']))
            alt.append(dict(cluster=i['name'],status=r['status'],certificate=cert,witness=v if v!=w else None,seconds=duration))
        (directory/file.name).write_bytes(gzip.compress(json.dumps(alt).encode(),mtime=0))
    with (P/'results/exact-cost.csv').open('w') as fp:
        wr=csv.DictWriter(fp,fieldnames=rows[0]);wr.writeheader();wr.writerows(rows)
if __name__=='__main__':main()
