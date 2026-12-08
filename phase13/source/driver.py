import gzip,hashlib,json,os,re,resource,subprocess,sys,tempfile,time
from pathlib import Path
import xml.etree.ElementTree as ET
P=Path(__file__).resolve().parents[1];ROOT=P.parent;H=ROOT/'phase12'
OUT=Path(os.environ.get('P13_OUT',P)).resolve()
CACHE=Path(os.environ.get('P13_CACHE','/tmp/p13-native-rr'))
BUILD=Path(os.environ.get('P13_BUILD','/tmp/phase9-native-vpr.WG8xVScv'))
STOCK=BUILD/'build/vpr/vpr';PATCH=Path(os.environ.get('P13_VPR','/tmp/p12-vpr-final/vpr'))
DESIGNS='C1908 C2670 alu4 C880 C6288 C1355 cm138a apex4 misex3 ten C3540 dalu i9 apex2'.split()
sys.path[:0]=[str(ROOT/'phase11/oracle'),str(ROOT/'phase11/source')]
from domain import read_blif,original,config_bits
def bench(c):
    return next(p for p in (OUT/"fixtures"/f"{c}.blif",P/"benchmarks"/f'{c}.blif',ROOT/'phase11/benchmarks'/f'{c}.blif',ROOT/'phase11/fixtures'/f'{c}.blif') if p.exists())
def read(path):return gzip.decompress(path.read_bytes())
def dump(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True);raw=json.dumps(obj,sort_keys=True,separators=(',',':')).encode()
    path.write_bytes(gzip.compress(raw,mtime=0) if path.suffix=='.gz' else raw+b'\n')
def sha(raw):return hashlib.sha256(raw).hexdigest()
def init():
    CACHE.mkdir(parents=True,exist_ok=True)
    for name in ('frac-direct','frac-sparse','frac-sb','n8-sparse','n8-full','n8-remote','p12-negative','p12-positive'):
        (CACHE/(name+'.xml')).write_bytes(read(H/'architectures'/(name+'.xml.gz')))
def folder(c,s,arm):return OUT/'results/native'/f'{c}-{s}-{arm}'
def run(c,s,arm,graph='frac-sparse',constraints=None,policy='stock',packed=None):
    out=folder(c,s,arm);out.mkdir(parents=True,exist_ok=True)
    arch=H/'architectures/n8.xml' if graph.startswith('n8') else ROOT/'phase11/architectures/frac.xml'
    rr=CACHE/(graph+'.xml');args=[str(STOCK if policy=='stock' else PATCH),str(arch),str(bench(c)),'--device','stack','--route_chan_width','100','--seed',str(s),'--num_workers','1','--timing_analysis','on','--target_ext_pin_util','clb:1.0,1.0','--allow_unrelated_clustering','on','--read_rr_graph',str(rr),'--generate_rr_node_overuse_report','on']
    if constraints:args+=['--read_vpr_constraints',str(constraints)]
    if not packed:args+=['--pack','--place']
    args+=['--route','--analysis']
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        for ext,raw in (packed or {}).items():(d/(c+'.'+ext)).write_bytes(raw)
        start=time.monotonic()
        with (d/'console.log').open('wb') as f:
            proc=subprocess.Popen(['timeout','120',*args],cwd=d,stdout=f,stderr=subprocess.STDOUT,env=dict(os.environ,P12_POLICY=policy,P12_BUDGET='128',P12_ROLLBACK_TEST='0'))
            _,status,usage=os.wait4(proc.pid,0);proc.returncode=os.waitstatus_to_exitcode(status)
        log=(d/'console.log').read_text(errors='replace')
        r=dict(c=c,seed=s,arm=arm,graph=graph,policy=policy,argv=args,exit=proc.returncode,wall=time.monotonic()-start,rss=usage.ru_maxrss,rr=sha(rr.read_bytes()),arch=sha(arch.read_bytes()),blif=sha(bench(c).read_bytes()),elf=sha(Path(args[0]).read_bytes()),partition=sha(constraints.read_bytes()) if constraints else None,pack=(d/(c+'.net')).exists(),place=(d/(c+'.place')).exists(),route=proc.returncode==0 and 'Completed routing consistency check successfully' in log,files={})
        for k,pat in [('cpd',r'Final critical path delay \(least slack\): (\S+)'),('wl',r'Total wirelength: (\d+)'),('util',r'Maximum routing channel utilization:\s*(\S+)')]:
            x=re.findall(pat,log);r[k]=float(x[-1]) if r['route'] and x else None
        for f in sorted(d.iterdir()):
            if not f.is_file() or re.fullmatch(r'core(?:\.\d+)?',f.name):continue
            data=f.read_bytes();r['files'][f.name]=sha(data);(out/(f.name+'.gz')).write_bytes(gzip.compress(data,compresslevel=4,mtime=0))
    dump(out/'receipt.json',r);return r
def physical(d,c):
    tree=ET.fromstring(read(d/(c+'.net.gz')));blocks={b.get('name'):b for b in tree.findall('block')}
    w={}
    for n,b in blocks.items():
        if not b.get('instance').startswith('clb['):continue
        aliases={}
        for leaf in b.iter('block'):
            if leaf.get('instance')=='lut[0]' and leaf.get('name')!='open':
                net=leaf.find('outputs/port').text
                if net!=leaf.get('name'):
                    aliases[net]=leaf.get('name');leaf.set('name',net)
        w[n]=original(b,{})
        for leaf in b.iter('block'):
            if leaf.get('instance')=='lut[0]' and leaf.get('name') in aliases:leaf.set('name',aliases[leaf.get('name')])
        for signal,atom in aliases.items():w[n]['atoms'][atom]=w[n]['atoms'].pop(signal)

    groups={n:sorted(w[n]['atoms']) if n in w else [n] for n in blocks}
    return tree,w,groups
def positions(d,c):
    return {v[0]:tuple(map(int,(v[1],v[2],v[4],v[3]))) for line in read(d/(c+'.place.gz')).decode().splitlines() if len(v:=line.partition('#')[0].split())==5 and v[-1].isdigit()}
if __name__=='__main__':init()
