"""Measure offline cost once per distinct physical output, outside the native VPR timer."""
import csv,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from work import *
import join
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
def measure(job):
    graph,rows=job;start=time.monotonic()
    inv=join.checker.Inventory(RR/(graph+'.xml'))
    for _,e in native.ET.iterparse(RR/(graph+'.xml'),events=('end',)):
        if e.tag=='block_type' and e.get('name')=='clb':
            inv.labels={int(p.get('ptc')):p.text for p in e.findall('pin_class/pin')};break
    pb=json.loads(read(ROOT/'phase12/architectures/n8-pb.json.gz') if graph.startswith('n8') else (ROOT/'phase11/architectures/frac/local_fabric_graph.json').read_bytes())
    setup=time.monotonic()-start;cache={};results=[];join.checker.bench=bench
    for d,r in rows:
        sig=(r['blif'],*[r['files'][r['c']+'.'+e] for e in ('net','place','route','net.post_routing')])
        source=sig not in cache
        if source:
            t=time.monotonic();check=join.checker.check(d,r,inv,pb);cache[sig]=(d.name,time.monotonic()-t,check)
        ref,elapsed,check=cache[sig];results.append((graph,d.name,ref,round(elapsed,6),round(setup,6),source,check))
    return results
if __name__=='__main__':
    data=defaultdict(list)
    for f in sorted((OUT/'results/native').glob('*/receipt.json')):
        r=json.loads(f.read_bytes())
        if r['route']:data[r['graph']].append((f.parent,r))
    with ProcessPoolExecutor(3) as p:rows=[r for result in p.map(measure,data.items()) for r in result]
    proofs=json.loads((OUT/'proofs/native.json').read_bytes())
    with (OUT/'results/validation-cost.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['graph','run','measured_output','checker_s','graph_setup_s_shared','freshly_measured'])
        for *row,check in rows:
            assert proofs[row[1]]==check
            w.writerow(row)

