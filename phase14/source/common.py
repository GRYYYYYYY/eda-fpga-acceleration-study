"""Native VPR runner and immutable inputs shared across policy arms."""
import sys,os,json,gzip,time,re,hashlib,tempfile,subprocess,resource
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import xml.etree.ElementTree as ET
P=Path(__file__).resolve().parents[1];ROOT=P.parent
OUT=Path(os.environ.get('P14_OUT',P)).resolve()
BUILD=Path(os.environ.get('P14_BUILD','/tmp/phase9-native-vpr.WG8xVScv'))
CACHE=Path(os.environ.get('P14_RR','/tmp/p13-native-rr'))
PATCH=Path(os.environ.get('P14_PERM','/tmp/p12-vpr-final/vpr'))
FORWARD=Path(os.environ.get('P14_FORWARD','/tmp/p14-verified/vpr'))
sys.path.insert(0,str(ROOT/'phase13/source'))
import driver
from driver import read,dump,sha,physical,positions,read_blif
DEV=['C499','alu2','C6288'];HIST=['apex4','misex3','C3540'];HOLD=['C5315','C7552','i10','ex5p','spla']
N8=['C499','C3540','C5315','ex5p']
def bench(c):
    b=P/'benchmarks'/(c+'.blif')
    return b if b.exists() else driver.bench(c)
def arch(g):return ROOT/('phase12/architectures/n8.xml' if g.startswith('n8') else 'phase11/architectures/frac.xml')
def folder(c,s,g,a):return OUT/'results/native'/f'{c}-{s}-{g}-{a}'
def run(c,s,g,a,contract=None,policy='permute',extra=(),env=None,packonly=False,packed=None):
    d=folder(c,s,g,a);d.mkdir(parents=True,exist_ok=True)
    exe=BUILD/'build/vpr/vpr' if policy=='stock' else PATCH if policy=='permute' else FORWARD
    rr=CACHE/(g+'.xml')
    args=[str(exe),str(arch(g)),str(bench(c)),'--device','stack','--route_chan_width','100','--seed',str(s),'--num_workers','1','--timing_analysis','on','--allow_unrelated_clustering','on','--target_ext_pin_util','clb:1.0,1.0','--read_rr_graph',str(rr)]
    if contract:args+=['--read_vpr_constraints',str(contract)]
    args+=(['--pack'] if packonly else ['--route','--analysis'] if packed else ['--pack','--place','--route','--analysis'])+list(extra)
    with tempfile.TemporaryDirectory() as t:
        wd=Path(t)
        for name,data in (packed or {}).items():(wd/name).write_bytes(data)
        ctx=dict(os.environ,P12_POLICY=policy,P12_BUDGET='128',P12_ROLLBACK_TEST='0');ctx.update(env or {})
        start=time.monotonic()
        with (wd/'console.log').open('wb') as log:
            proc=subprocess.Popen(['timeout','120',*args],cwd=wd,env=ctx,stdout=log,stderr=subprocess.STDOUT)
            _,status,usage=os.wait4(proc.pid,0);proc.returncode=os.waitstatus_to_exitcode(status)
        wall=time.monotonic()-start
        msg=(wd/'console.log').read_text(errors='replace')
        def metric(pattern):
            m=re.findall(pattern,msg);return float(m[-1]) if m else None
        ok=proc.returncode==0 and 'Completed routing consistency check successfully' in msg
        r=dict(c=c,seed=s,graph=g,arm=a,policy=policy,argv=args,env=env or {},elf=sha(exe.read_bytes()),rr=sha(rr.read_bytes()),architecture=sha(arch(g).read_bytes()),blif=sha(bench(c).read_bytes()),contract=sha(contract.read_bytes()) if contract else None,wall=wall,rss=usage.ru_maxrss,exit=proc.returncode,pack=(wd/(c+'.net')).exists(),place=(wd/(c+'.place')).exists(),route=ok,cpd=metric(r'Final critical path delay \(least slack\): (\S+)') if ok else None,wl=metric(r'Total wirelength: (\d+)') if ok else None,stage_times={a:metric('# '+a+r' took ([\d.]+) seconds') for a in ['Packing','Placement','Routing','Timing analysis']},files={})
        for f in sorted(wd.iterdir()):
            if not f.is_file() or re.fullmatch(r'core(?:\.\d+)?',f.name):continue
            data=f.read_bytes();r['files'][f.name]=sha(data);(d/(f.name+'.gz')).write_bytes(gzip.compress(data,compresslevel=4,mtime=0))
        dump(d/'receipt.json',r)
    return r
def ref(job):
    c,s,g=job
    return run(c,s,g,'reference',policy='stock',extra=['--timing_report_npaths','1000'],packonly=True)['pack']
if __name__=='__main__':
    jobs=[(c,s,'frac-sparse') for c in DEV+HIST+HOLD for s in (1,7)]+[(c,s,'n8-sparse') for c in N8 for s in (1,7)]
    with ProcessPoolExecutor(10) as pool:print(list(pool.map(ref,jobs)))
