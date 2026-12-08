"""Count logical mappings and layer obligations independently of timestamps and run names."""
import hashlib,json,sys,xml.etree.ElementTree as ET
from flow import P,H,read
sys.path.insert(0,str(H/'oracle'));from domain import original,read_blif
def signature(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def main():
    rows=[]
    for receipt in sorted((P/'results/flows').glob('*/receipt.json')):
        d=receipt.parent;r=json.loads(receipt.read_text());c=r['circuit']
        if not r['pack']:continue
        xml=ET.fromstring(read(d/(c+'.net.gz')))
        lut,_,users=read_blif(H/('fixtures' if c=='ten' else 'benchmarks')/(c+'.blif'))
        pack={b.get('name'):original(b,{}) for b in xml.findall('block') if b.get('instance').startswith('clb[')}
        owners={a:k for k,b in pack.items() for a in b['atoms']};groups={k:sorted(b['atoms']) for k,b in pack.items()}
        # Canonical cluster identity is its set of atom names, independent of its root name or block ID.
        membership=sorted(groups.values())
        site=sorted((groups[k],sorted((n,path,rot) for n,(path,rot) in w['atoms'].items())) for k,w in pack.items())
        pins=sorted((groups[k],sorted(w['opins'].items())) for k,w in pack.items())
        layer=None
        if r['place']:
            table={}
            for line in read(d/(c+'.place.gz')).decode().splitlines():
                w=line.partition('#')[0].split()
                if len(w)==5 and w[-1].isdigit():table[w[0]]=int(w[4])
            layer=signature(sorted((n,table[owners.get(n,n)],sorted((u,table[owners.get(u,u)]) for u in consumers if owners.get(u,u) in table)) for n,consumers in users.items() if owners.get(n,n) in table))
        rows.append(dict(run=d.name,circuit=c,policy=r['policy'],contract=r['contract'],rr=r['rr'],membership=signature(membership),sites=signature(site),pins=signature(pins),layers=layer))
    (P/'results/mapping-identities.json').write_text(json.dumps(rows,indent=1)+'\n')
    for policy in ('stock','hybrid'):
        xs=[r for r in rows if r['run'].endswith('-fixed-sparse-'+policy+'-128')]
        print(policy,len(xs),{k:len({r[k] for r in xs if r[k]}) for k in ('membership','sites','pins','layers')})
if __name__=='__main__':main()
