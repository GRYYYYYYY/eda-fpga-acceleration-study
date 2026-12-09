"""Independently check artifact identity, cell inventory, pinned parent stream and fixed layer loads."""
from common import *
import csv
from collections import Counter
def cells(raw):
    tree=ET.fromstring(raw)
    leaves=Counter(b.get('name') for b in tree.iter('block') if b.get('instance')=='lut[0]' and b.get('name')!='open')
    assert all(n==1 for n in leaves.values())
    pads=sorted(b.get('name') for b in tree.findall('block') if not b.get('instance').startswith('clb['))
    return sorted(leaves),pads
def verify(rows):
    ref,records=rows
    original=cells(read(ref));seen=set();n=files=0
    for rp in records:
        r=json.loads(rp.read_bytes());d=rp.parent
        assert set(r['files'])=={f.name[:-3] for f in d.glob('*.gz')}
        for f,h in r['files'].items():
            assert sha(read(d/(f+'.gz')))==h,(d,f)
            files+=1
        if r['route']:
            for ext in ('.net','.net.post_routing'):
                f=r['c']+ext;h=r['files'][f]
                if h in seen:continue
                out=cells(read(d/(f+'.gz')));assert out==original,(d,f)
                seen.add(h)
            n+=1
    return [len(original[0]),len(original[1]),n,files]
def main():
    results=OUT/'results/native';records={};refs={}
    for rp in sorted(results.glob('*/receipt.json')):
        r=json.loads(rp.read_bytes());c=r['c'];records.setdefault(c,[]).append(rp)
        if r['policy']=='stock' and r['pack'] and not r['arm'].startswith('offline-'):refs[c]=rp.parent/(c+'.net.gz')
    for c in set(records)-refs.keys():
        older=ROOT/'phase13/results/native'/f'{c}-1-free'/(c+'.net.gz')
        if older.exists():refs[c]=older
        else:assert all(not json.loads(p.read_bytes())['route'] for p in records[c]);refs[c]=None
    # Designs exceeding capacity have no legal reference publication. Check their receipts separately.
    with ProcessPoolExecutor(8) as pool:
        groups=sorted(c for c in records if refs[c] is not None)
        counts=dict(zip(groups,pool.map(verify,[(refs[c],records[c]) for c in groups])))
    for c in records.keys()-counts.keys():
        files=0
        for p in records[c]:
            meta=json.loads(p.read_bytes())
            for f,h in meta['files'].items():assert sha(read(p.parent/(f+'.gz')))==h;files+=1
        counts[c]=[None,None,0,files]
    d=folder('apex4',1,'frac-sparse','online-panel14')
    def rows(p):
        with gzip.open(p,'rt') as f:return list(csv.reader(f,delimiter='\t'))
    hd,*raw=rows(d/'proposals.tsv.gz')
    fields=['seq','cluster','before','candidate','domain','far']
    key=lambda row:tuple(row[hd.index(f)] for f in fields)
    source={key(r):r for r in raw};panel={}
    for f in sorted(d.glob('panel-*.tsv.gz')):
        rs=rows(f);assert all(key(r) in source for r in rs)
        panel[f.name]=dict(count=len(rs),accepted=sum(r[7]=='accept' for r in rs),different=sum(r[7]!=source[key(r)][7] for r in rs))
    stock=folder('apex4',1,'frac-sparse','online-stock')
    for f in ('apex4.net.gz','apex4.place.gz'):assert read(d/f)==read(stock/f)
    v=json.loads((OUT/'proofs/native.json').read_bytes());assert len(v)==sum(row[2] for row in counts.values()) and all('error' not in row for row in v.values())
    dump(OUT/'proofs/coverage.json',dict(designs=counts,panel=panel))
if __name__=='__main__':main()
