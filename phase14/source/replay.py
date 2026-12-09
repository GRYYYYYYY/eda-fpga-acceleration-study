"""Rebuild and run every final trial in a clean checkout; verify physical evidence."""
import argparse,concurrent.futures,gzip,hashlib,json,os,subprocess,sys
from pathlib import Path
P=Path(__file__).resolve().parents[1];ROOT=P.parent
def main(out,build):
    git=lambda *a:subprocess.check_output(['git','-C',str(ROOT),*a],text=True).strip()
    assert not git('status','--porcelain') and not git('diff','--name-only','d5e6cb1','HEAD','--','.',':!phase14')
    out.mkdir(parents=True,exist_ok=False);dest=out/'generated';dest.mkdir();rr=out/'rr';rr.mkdir()
    env=dict(os.environ,P14_OUT=str(dest),P14_BUILD=str(build),P14_RR=str(rr),P14_PERM=str(out/'perm/vpr'),P14_FORWARD=str(out/'forward/vpr'),PYTHONDONTWRITEBYTECODE='1')
    for g in ['frac-sparse','n8-full','n8-remote','n8-sparse']:
        (rr/(g+'.xml')).write_bytes(gzip.decompress((ROOT/'phase12/architectures'/(g+'.xml.gz')).read_bytes()))
    subprocess.run(['sha256sum','-c',str(P/'experiments/inputs.sha256')],check=True,cwd=ROOT,stdout=subprocess.DEVNULL)
    def run(name,path,*args):
        with (out/(name+'.log')).open('wb') as f:
            subprocess.run([sys.executable,'-B',str(path),*map(str,args)],cwd=ROOT,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
        print(name,flush=True)
    def batch(*cmds):
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(cmds)) as pool:
            for task in [pool.submit(run,*cmd) for cmd in cmds]:task.result()
    batch(('perm',ROOT/'phase12/source/build.py',build,out/'perm'),('forward',P/'source/build.py',out/'forward'),('models',P/'architectures/extract.py'),('refs',P/'source/common.py'))
    assert (out/'forward/native.patch').read_bytes()==(P/'source/native.patch').read_bytes()
    batch(('tune',P/'experiments/panel.py','tune'),('ml-tune',P/'experiments/multilevel.py','tune'),('online',P/'experiments/online.py','n10'),('cause',P/'experiments/n8_cause.py'))
    for f in ('selected.json','ml-selected.json'):assert (dest/'experiments'/f).read_bytes()==(P/'experiments'/f).read_bytes()
    batch(('primary',P/'experiments/panel.py','primary'),('ml',P/'experiments/multilevel.py','test'),('n8',P/'experiments/panel.py','n8'),('guard',P/'experiments/guard.py'))
    batch(('atom-balance',P/'experiments/atom_balance.py'),('stock-free',P/'experiments/free_stock.py'),('both',P/'experiments/both.py'),('n8-online',P/'experiments/online.py','n8'),('n8-matched',P/'experiments/n8_matched.py'),('offline',P/'oracle/offline.py'))
    # The stock assertion needs signal attribution, separate from the corrected-flow controls.
    lib=out/'trace.so';subprocess.run(['gcc','-shared','-fPIC',str(P/'source/trace.c'),'-o',lib],check=True)
    expr="from common import *; run('C1908',1,'n8-remote','trace',ROOT/'phase13/partitions/C1908-1-hash.xml','stock',env={'LD_PRELOAD':sys.argv[1]})"
    subprocess.run([sys.executable,'-B','-c',expr,str(lib)],env=dict(env,PYTHONPATH=str(P/'source')+os.pathsep+env.get('PYTHONPATH','')),check=True)
    run('join',P/'source/join.py');run('metrics',P/'source/metrics.py');run('score',P/'source/score.py');run('corpus',P/'source/corpus.py');run('audit',P/'source/audit.py')
    def obj(p):return json.loads(gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes())
    def pairs(pattern):
        a={p.relative_to(P) for p in P.glob(pattern)};b={p.relative_to(dest) for p in dest.glob(pattern)}
        assert a==b,(pattern,a^b)
        for k in sorted(a):yield k,obj(P/k),obj(dest/k)
    stats=dict(source=git('rev-parse','HEAD'),native=0,upstream=0,physical_hashes=0,assignments=0,exact_files=0)
    for k,a,b in pairs('results/native/*/receipt.json'):
        for name in ('c','seed','arm','graph','pack','place','route','cpd','wl','rr','architecture','blif','contract','exit'):assert a[name]==b[name],(k,name,a[name],b[name])
        for n,h in a['files'].items():
            if n.endswith(('.net','.place','.route','.post_routing')) or n=='atoms.tsv':
                assert b['files'].get(n)==h,(k,n);stats['physical_hashes']+=1
        stats['native']+=1
    for k,a,b in pairs('results/native/*/upstream.json'):assert a==b;stats['upstream']+=1
    for k,a,b in pairs('partitioning/assignments/*.json'):
        for v in (a,b):v.pop('seconds');v.setdefault('seed_detail',{})
        assert a==b,k;assert (P/k.with_suffix('.xml')).read_bytes()==(dest/k.with_suffix('.xml')).read_bytes();stats['assignments']+=1
    for k,a,b in pairs('proofs/offline-*.json.gz'):
        a.pop('seconds');b.pop('seconds');assert a==b,k;stats['exact_files']+=1
    for pat in ('architectures/*.json','proofs/native.json','proofs/same-stream.json','proofs/coverage.json'):
        for k,a,b in pairs(pat):assert a==b,k
    assert not git('status','--porcelain');(out/'receipt.json').write_text(json.dumps(stats,indent=2)+'\n');print(stats)
if __name__=='__main__':main(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
