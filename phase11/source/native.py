"""Run fixed-seed native VPR and preserve inputs, outputs, elapsed time and RSS."""
import argparse,gzip,hashlib,json,os,resource,subprocess,tempfile,time
from pathlib import Path
P=Path(__file__).resolve().parents[1]
CACHE=Path(os.environ.get('P11_CACHE','/tmp/phase11-rr-cache'))
VPR=Path(os.environ.get('P11_VPR',P.parents[2]/'.phase9-cache/native-v9.0.0/bin/vpr')).resolve()
def read(p):return gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes()
def save(p,b):p.write_bytes(gzip.compress(b,compresslevel=4,mtime=0))
def run(tag,c,seed,arm='direct',export=False,packed=None):
    label=f'{tag}-{c}-{seed}-{arm}'+('-export' if export else '')
    out=P/'results/native'/label
    out.mkdir(parents=True)
    arch=P/'architectures'/(tag+'.xml'); bench=P/'benchmarks'/(c+'.blif')
    mapped=P/'benchmarks'/tag/(c+'.blif')
    if mapped.exists():bench=mapped
    if not bench.exists():bench=P/'fixtures'/(c+'.blif')
    args=[str(VPR),str(arch),str(bench),'--device','stack','--seed',str(seed),'--route_chan_width','100','--num_workers','1','--timing_analysis','on']
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        if packed:
            for ext in ('net','place'):(d/(c+'.'+ext)).write_bytes(read(packed/(c+'.'+ext+'.gz')))
        else:
            args+=['--pack','--place','--target_ext_pin_util','clb:1.0,1.0','--allow_unrelated_clustering','on']
            if bench.parent.name=='fixtures':args+=['--read_vpr_constraints',str(bench.with_suffix('.xml'))]
        args+=['--route','--analysis']
        if export:args+=['--write_rr_graph','base.xml','--echo_file','on']
        else:args+=['--read_rr_graph',str(CACHE/(tag+'-'+arm.split('_')[0]+'.xml'))]
        with (d/'console.log').open('wb') as f:
            t=time.monotonic()
            proc=subprocess.Popen(args,cwd=d,stdout=f,stderr=subprocess.STDOUT)
            _,rc,usage=os.wait4(proc.pid,0);proc.returncode=os.waitstatus_to_exitcode(rc)
            duration=time.monotonic()-t
        hashes={}
        for name in ['console.log',*(c+'.'+ext for ext in ('net','place','route','net.post_routing')),*(['base.xml','pb_graph.echo'] if export else [])]:
            src=d/name
            if src.exists():
                data=src.read_bytes();save(out/(name+'.gz'),data);hashes[name]=hashlib.sha256(data).hexdigest()
        log=(d/'console.log').read_text()
        result=dict(argv=args,exit=proc.returncode,seconds=duration,rss_kib=usage.ru_maxrss,hashes=hashes,routed=proc.returncode==0 and 'Completed routing consistency check successfully' in log)
        (out/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
        print(label,proc.returncode,result['routed'],round(duration,3),flush=True)
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('fabric');p.add_argument('circuit');p.add_argument('seed',type=int);p.add_argument('arm');p.add_argument('--export',action='store_true')
    a=p.parse_args();run(a.fabric,a.circuit,a.seed,a.arm,a.export)
