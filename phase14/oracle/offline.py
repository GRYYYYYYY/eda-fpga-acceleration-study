"""Exact local decision after native packing/placement; publish a separately labelled native reload."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from common import *
from partition import decide,audit
from domain import Fabric,config_bits
from checker import verify
from serialize import serialize
from collections import defaultdict
def test(job):
    c,s,m,b=job;g='frac-sparse';d=folder(c,s,g,f'{m}-{b}')
    if not (d/(c+'.place.gz')).exists():return
    start=time.monotonic();tree,ws,groups=physical(d,c);pos=positions(d,c);lut,_,_=read_blif(bench(c))
    sinks=defaultdict(set)
    for n,w in ws.items():
        for a in w['banks'].values():sinks[a].add(n)
    for n in groups:
        if n.startswith('out:'):sinks[n[4:]].add(n)
    spec=ET.parse(arch(g)).find(".//complexblocklist/pb_type[@name='clb']");f=Fabric('frac');mask=f.mask['sparse'];rows=[]
    for block in tree.findall('block'):
        n=block.get('name')
        if n not in ws:continue
        w=ws[n];current=w['opins'];far=sorted({a for a in current.values() if any(pos[k][2]!=pos[n][2] for k in sinks[a]) and a in lut and lut[a]['inputs']})
        stranded=[a for p,a in current.items() if a in far and int(p[3:-1]) not in mask]
        if not stranded:continue
        i=dict(name=n,atoms={a:lut[a] for a in groups[n]},ff={},sinks={a:sorted(sinks[a]) for a in current.values()},far=far)
        try:
            w['init']=config_bits(i,w);verify(f.g,i,w,f.mask['direct'])
        except (KeyError,AssertionError) as e:
            rows.append(dict(cluster=n,status='INCOMPLETE_MODEL',error=repr(e)));continue
        trial,proof,metrics=decide(f,i,mask)
        if proof:audit(f,i,mask,proof)
        else:verify(f.g,i,trial,mask);serialize(block,trial,i,spec)
        rows.append(dict(cluster=n,instance=i,initial=w,proof=proof,witness=trial,status='UNSAT' if proof else 'SAT',metrics=metrics))
    rec=dict(rows=rows,seconds=time.monotonic()-start)
    if rows and all(r['status']=='SAT' for r in rows):
        data=ET.tostring(tree);place=re.sub(rb'Netlist_ID: SHA256:[a-f0-9]{64}',b'Netlist_ID: SHA256:'+sha(data).encode(),read(d/(c+'.place.gz')))
        con=OUT/'partitioning/assignments'/f'{c}-{s}-{g}-{m}-{b}.xml'
        rec['native']=run(c,s,g,'offline-'+m,con,'stock',packed={c+'.net':data,c+'.place':place})['route']
    dump(OUT/'proofs'/f'offline-{c}-{s}-{m}.json.gz',rec)
if __name__=='__main__':
    sel=json.loads((OUT/'experiments/selected.json').read_bytes())
    with ProcessPoolExecutor(8) as pool:list(pool.map(test,[(c,s,m,sel[m]) for c in DEV+HIST+HOLD for s in (1,7) for m in ('tc','combined','margin')]))
