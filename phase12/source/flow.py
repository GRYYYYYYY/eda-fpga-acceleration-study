"""Produce native Packer trial streams and complete comparable one-worker compiles."""
import argparse,csv,gzip,hashlib,json,os,re,subprocess,tempfile,time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import xml.etree.ElementTree as ET
P=Path(__file__).resolve().parents[1]
H=P.parent/'phase11'
CACHE=Path(os.environ.get('P12_RR','/tmp/phase11-rr-cache'))
STOCK=Path(os.environ.get('P12_STOCK',P.parents[2]/'.phase9-cache/native-v9.0.0/bin/vpr')).resolve()
PATCH=Path(os.environ.get('P12_VPR','/tmp/p12-vpr-final/vpr')).resolve()
circuits=['C880','C6288','alu4','ten','cm138a','C1355','apex4','misex3']
def read(p):return gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes()
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def freeze(c,seed):
    if c=='ten':return H/'fixtures/ten.xml'
    d=H/'results/native'/f'frac-{c}-{seed}-direct'
    place={w[0]:int(w[4]) for line in read(d/(c+'.place.gz')).decode().splitlines() if len(w:=line.partition('#')[0].split())==5 and w[4].isdigit()}
    root=ET.Element('vpr_constraints',tool_name='vpr');lst=ET.SubElement(root,'partition_list')
    parts=[ET.SubElement(lst,'partition',name='die'+str(i)) for i in range(2)]
    net=ET.fromstring(read(d/(c+'.net.gz')))
    named=set()
    for cl in net.findall('block'):
        for b in cl.iter('block'):
            n=b.get('name')
            if n!='open' and not b.findall('block') and not b.get('mode')=='wire':
                assert n not in named,n
                named.add(n);ET.SubElement(parts[place[cl.get('name')]],'add_atom',name_pattern=n)
    for i,part in enumerate(parts):
        ET.SubElement(part,'add_region',x_low='0',x_high='11',y_low='0',y_high='11',layer_low=str(i),layer_high=str(i))
    out=P/'experiments'/f'{c}-{seed}.xml'
    if out.exists():assert out.read_bytes()==ET.tostring(root)
    else:out.write_bytes(ET.tostring(root))
    return out
def run(c,seed,policy,arm='sparse',budget=128,contract='fixed',fault=False,root=None,rr=None,blif=None,constraints=None,reload=None,packplace=False):
    root=root or P/'results/flows';name=f'{c}-{seed}-{contract}-{arm}-{policy}-{budget}'+('-abort' if fault else '')
    out=root/name;out.mkdir(parents=True,exist_ok=True)
    if (out/'receipt.json').exists():return json.loads((out/'receipt.json').read_text())
    bench=blif or (H/('fixtures' if c=='ten' else 'benchmarks')/(c+'.blif'))
    graph=rr or CACHE/f'frac-{arm}.xml';arch=H/'architectures/frac.xml'
    exe=STOCK if policy=='stock' else PATCH
    args=[str(exe),str(arch),str(bench),'--device','stack','--seed',str(seed),'--route_chan_width','100','--num_workers','1','--timing_analysis','on',
          '--target_ext_pin_util','clb:1.0,1.0','--allow_unrelated_clustering','on','--read_rr_graph',str(graph)]
    if constraints is None and contract=='fixed':constraints=freeze(c,seed)
    if constraints:args+=['--read_vpr_constraints',str(constraints)]
    args+=['--pack','--place'] if packplace else ['--route','--analysis'] if reload else ['--pack','--place','--route','--analysis']
    env=dict(os.environ,P12_POLICY=policy,P12_BUDGET=str(budget),P12_ROLLBACK_TEST='1' if fault else '0')
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        if reload:
            for ext,raw in reload.items():(d/(c+'.'+ext)).write_bytes(raw)
        start=time.monotonic()
        with (d/'console.log').open('wb') as log:
            proc=subprocess.Popen(['timeout','100',*args],cwd=d,env=env,stdout=log,stderr=subprocess.STDOUT)
            _,status,usage=os.wait4(proc.pid,0);proc.returncode=os.waitstatus_to_exitcode(status)
        publish_start=time.monotonic();wall=publish_start-start;log=(d/'console.log').read_text(errors='replace')
        receipt=dict(circuit=c,seed=seed,policy=policy,arm=arm,budget=budget,contract=contract,rollback_test=fault,argv=args,exit=proc.returncode,
                     wall_s=wall,rss_kib=usage.ru_maxrss,hashes={},rr=digest(graph),blif=digest(bench),arch=digest(arch),binary=digest(exe),
                     constraint_hash=digest(constraints) if constraints else None,cpu=sorted(os.sched_getaffinity(0)))
        for f in d.iterdir():
            if f.name.startswith('panel-') or f.name in ['proposals.tsv','atoms.tsv','console.log'] or f.name in [c+'.'+ext for ext in ('net','place','route','net.post_routing')]:
                raw=f.read_bytes();receipt['hashes'][f.name]=hashlib.sha256(raw).hexdigest()
                (out/(f.name+'.gz')).write_bytes(gzip.compress(raw,compresslevel=5,mtime=0))
        receipt.update(pack=(c+'.net') in receipt['hashes'],place=(c+'.place') in receipt['hashes'],
                       routed=proc.returncode==0 and 'Completed routing consistency check successfully' in log)
        for k,pat in dict(pack_s=r'# Packing took ([\d.]+)',place_s=r'# Placement took ([\d.]+)',route_s=r'# Routing took ([\d.]+)',
                          cpd_ns=r'Final critical path delay \(least slack\): (\S+)',wirelength=r'Total wirelength: (\d+)',
                          peak_channel=r'Maximum routing channel utilization:\s*(\S+)',analysis_s=r'# Analysis took ([\d.]+)').items():
            vals=re.findall(pat,log);receipt[k]=float(vals[-1]) if vals else None
        if receipt['pack']:
            blocks=ET.fromstring((d/(c+'.net')).read_bytes()).findall('block')
            receipt['clbs']=sum(b.get('instance').startswith('clb[') for b in blocks)
    receipt['artifact_prepare_publish_s']=time.monotonic()-publish_start
    (out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(name,receipt['exit'],receipt['routed'],round(wall,2),flush=True);return receipt
def suite(pair):
    c,seed,stage=pair
    cpus=sorted(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpus[(2*circuits.index(c)+int(seed==7))%len(cpus)]})
    policies=['stock','trace','scalar','owner','permute','bounded','hybrid']
    jobs=[(u,'sparse',128,'fixed') for u in policies]+[('stock',a,128,'fixed') for a in ('direct','sb')]
    if c in ('C880','alu4','apex4'):jobs += [('hybrid','sparse',v,'fixed') for v in (16,2048)]+[(u,'sparse',128,'free') for u in ('stock','hybrid')]
    if seed==7:jobs.reverse()
    for u,a,b,f in jobs:run(c,seed,u,a,b,f)
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('stage',choices=['freeze','dev','held','one']);parser.add_argument('args',nargs='*')
    t=parser.parse_args()
    if t.stage=='freeze':
        for c in circuits:
            for s in (1,7):freeze(c,s)
    elif t.stage=='one':run(t.args[0],int(t.args[1]),t.args[2],fault=len(t.args)>3)
    else:
        cs=circuits[:-2] if t.stage=='dev' else circuits[-2:]
        with ProcessPoolExecutor(4) as pool:list(pool.map(suite,[(c,s,t.stage) for s in (1,7) for c in (cs if s==1 else cs[::-1])]))
