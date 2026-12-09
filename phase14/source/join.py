"""Independent replay of final PB modes, LUT bits, physical pins and RR trees."""
from common import *
import physical_check as checker
from collections import defaultdict
checker.bench=bench
def group(job):
    graph,rows=job
    inv=checker.Inventory(CACHE/(graph+'.xml'))
    for _,e in ET.iterparse(CACHE/(graph+'.xml'),events=('end',)):
        if e.tag=='block_type' and e.get('name')=='clb':
            inv.labels={int(p.get('ptc')):p.text for p in e.findall('pin_class/pin')};break
    pb=json.loads(read(ROOT/'phase12/architectures/n8-pb.json.gz') if graph.startswith('n8') else (ROOT/'phase11/architectures/frac/local_fabric_graph.json').read_bytes())
    seen={};out={}
    for d,r in rows:
        key=(r['blif'],*[r['files'][r['c']+'.'+e] for e in ('net','place','route','net.post_routing')])
        if key not in seen:
            try:seen[key]=checker.check(d,r,inv,pb)
            except (AssertionError,KeyError,ValueError) as err:seen[key]={'error':repr(err)}
        out[d.name]=seen[key]
    return out
def main():
    jobs=defaultdict(list)
    for src in sorted((OUT/'results/native').glob('*/receipt.json')):
        r=json.loads(src.read_bytes())
        if r['route']:jobs[r['graph']].append((src.parent,r))
    with ProcessPoolExecutor(4) as pool:results={k:v for rows in pool.map(group,jobs.items()) for k,v in rows.items()}
    dump(OUT/'proofs/native.json',results);print(len(results),sum('error' in r for r in results.values()))
if __name__=='__main__':main()
