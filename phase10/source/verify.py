"""Read-only replay of the delivered primary decisions, controls and evidence hashes."""
from collections import Counter
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'oracle'))
from inputs import P,design,original,STOCK,FULL,validate_routes
from replay import replay
from check import verify,need
from intact import saturated
from validate_integration import validate


def sha(data):return hashlib.sha256(data).hexdigest()


def main():
    for line in (P/'benchmarks/SHA256SUMS').read_text().splitlines():
        digest,name=line.split()
        need(sha((P/'benchmarks'/name).read_bytes())==digest,name)
    stock=next((P/'benchmarks').glob('*.xml')).read_text()
    full=(P/'fixtures/full-access.xml').read_text()
    rebuilt=full.replace('clb.I3 clb.clk</loc>','clb.I3 clb.clk clb.O[9:6]</loc>').replace('clb.I4 clb.clk</loc>','clb.I4 clb.clk clb.O[19:16]</loc>').replace('>clb.O[9:0]</loc>','>clb.O[5:0]</loc>').replace('>clb.O[19:10]</loc>','>clb.O[15:10]</loc>')
    need(rebuilt==stock,'full mask byte isolation')
    checks=0
    for f in [*(P/'results/native').glob('*/manifest.json'),*(P/'results/integration').glob('*/receipt.json')]:
        for name,digest in json.loads(f.read_text())['hashes'].items():
            checks+=1
            need(sha(gzip.decompress((f.parent/(name+'.gz')).read_bytes()))==digest,str(f.parent/name))
    for r in csv.DictReader((P/'results/reproduction/reproduced_hashes.csv').open()):
        src=P/'results/reproduction/evidence'/r['case']/(r['artifact']+'.gz')
        historical=P.parent/'experiments/egress/evidence'/r['case']/src.name
        need(sha(gzip.decompress(src.read_bytes()))==r['sha256']==sha(gzip.decompress(historical.read_bytes())),str(src))
    for n in ('cases.csv','scopes.csv'):
        need((P/'results/reproduction/binding'/n).read_bytes()==(P.parent/'experiments/binding/evidence'/n).read_bytes(),n)
    print('Input, mask, reproduction and native receipt checks passed.',checks,'native artifact hashes',flush=True)
    totals=Counter()
    for f in sorted((P/'results/oracle').glob('*.json.gz')):
        cuts=replay(f)
        published=json.loads((P/'proofs'/(f.stem+'.cuts.json')).read_text())
        need(cuts==published,'published certificate mismatch')
        rs=json.loads(gzip.decompress(f.read_bytes()))
        if 'sector' not in f.name:
            totals.update((r['condition'],r['status']) for r in rs)
        print(f.name,len(cuts),'independent sparse proofs',flush=True)
    need(totals['D','SAT']==708 and totals['C','UNSAT']==26 and totals['C','SAT']==682,'primary rollup')
    for row in json.loads((P/'proofs/intact-residuals.json').read_text()):
        b,i=design(row['case'])[0][row['cluster']]
        need(json.loads(json.dumps(saturated(i,original(b))))==row['proof'],'intact residual')
    for r in json.load(gzip.open(P/'results/minimal.json.gz')):
        i=design(r['case'])[0][r['cluster']][1]
        verify(i,r['witness'],r['mask'])
        for n,rec in r['nets'].items():
            need(r['witness']['opins'][f":O[{rec['routed'][0]}]"]==n,'fixed routed OPIN')
    for r in json.load(gzip.open(P/'results/registered.json.gz')):
        b,i=design(r['case'])[0][r['instance']['cluster']]
        for k,v in r['instance'].items():
            need(json.loads(json.dumps(i[k]))==v,'registered native instance '+k)
        verify(i,r['native'],FULL)
        verify(i,r['witness'],r['mask'])
        for n,p in r['routed'].items():
            need(r['witness']['opins'][f':O[{p}]']==n,'registered output')
    for r in json.load(gzip.open(P/'results/minimal-merge.json.gz')):
        if not r['merges']:
            continue
        rows,pack,loc,_,raw=design(r['case'])
        i=next(iter(rows.values()))[1]
        trees=validate_routes(raw('route'),pack,loc)
        verify(i,r['witness'],STOCK)
        for a,b in r['merges']:
            need(pack.owners[a][0].fle!=pack.owners[b][0].fle,'merge initial locations')
            need(r['bindings'][a]//2==r['bindings'][b]//2,'merge final locations')
        for n,p in r['bindings'].items():
            need(set(trees[n]['pins'])=={p} and r['witness']['opins'][f':O[{p}]']==n,'merge routed identity')
    summary=json.loads((P/'results/physical-route-check.json').read_text())
    for f in sorted((P/'results/integration').glob('*/receipt.json')):
        result=validate(f.parent)
        need(result==summary[f.parent.name],str(f))
        variant=json.loads(f.read_text())['variant']
        if result and variant not in ('full','stock'):
            need(not result['failures'] and result['input_disagreements']==result['output_disagreements']==0,'physical integration')
    for p in P.rglob('*.md'):
        for name in re.findall(r'\[[^\]]+\]\(([^)]+)\)',p.read_text()):
            if not name.startswith(('https://','http://','#')):
                need((p.parent/name.split('#')[0]).exists(),f'{p}:{name}')
    print('PASS: 708 paired primary decisions, references, small controls, strict route joins and local report links.')

if __name__=='__main__':main()
