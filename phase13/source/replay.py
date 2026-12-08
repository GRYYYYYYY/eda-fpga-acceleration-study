"""Replay native evidence outside a clean worktree and compare the physical artifacts."""
import argparse,gzip,json,os,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
P=Path(__file__).resolve().parents[1]
def main(out,build):
    repo=P.parent
    git=lambda *args:subprocess.check_output(['git','-C',str(repo),*args],text=True).strip()
    assert not git('status','--porcelain') and not git('diff','--name-only','ae2acb2','HEAD','--','.',':!phase13')
    out.mkdir(parents=True,exist_ok=False);dest=out/'phase13';dest.mkdir()
    env=dict(os.environ,P13_OUT=str(dest),P13_CACHE=str(out/'rr'),P13_BUILD=str(build),P13_VPR=str(out/'compiler/vpr'),PYTHONDONTWRITEBYTECODE='1')
    def run(label,script,*args):
        with (out/(label+'.log')).open('wb') as f:
            subprocess.run([sys.executable,'-B',str(script),*map(str,args)],cwd=repo,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
        print(label,flush=True)
    def batch(jobs):
        with ThreadPoolExecutor(max_workers=len(jobs)) as pool:
            for task in [pool.submit(run,*job) for job in jobs]:task.result()
    subprocess.run(['sha256sum','-c',str(P/'experiments/inputs.sha256')],cwd=repo,check=True,stdout=subprocess.DEVNULL)
    run('build',repo/'phase12/source/build.py',build,out/'compiler');run('graphs',P/'source/driver.py')
    batch([('baseline',P/'source/study.py','baseline'),('diagnose',P/'source/diagnose.py'),('three',P/'global_model/multicut.py')])
    batch([('methods',P/'source/study.py','methods'),('fabric',P/'source/study.py','fabric'),('extended',P/'source/extended.py')])
    batch([('feedback',P/'source/feedback.py'),('inventory',P/'global_model/discover.py','free','hash','comm','local','local-stock','diag-hybrid-sparse')])
    batch([('physical',P/'source/physical_check.py'),('separator',P/'global_model/check_cut.py'),('tables',P/'source/tables.py'),('hotcuts',P/'global_model/hotcuts.py'),('no-relay',P/'solvers/relay_audit.py')])
    def obj(path):return json.loads(gzip.decompress(path.read_bytes()) if path.suffix=='.gz' else path.read_bytes())
    checks=dict(source=git('rev-parse','HEAD'),native=0,physical_hashes=0,certificates=0,partition_checks=0)
    def pair(pattern):
        a={p.relative_to(P) for p in P.glob(pattern)};b={p.relative_to(dest) for p in dest.glob(pattern)};assert a==b,(pattern,a^b)
        for k in sorted(a):yield k,obj(P/k),obj(dest/k)
    for k,a,b in pair('results/native/*/receipt.json'):
        for field in ('route','exit','arch','rr','partition','blif','pack','place','cpd','wl','util'):assert a[field]==b[field],(k,field,a[field],b[field])
        for name,h in a['files'].items():
            if name.endswith(('.net','.route','.place','.post_routing')):
                assert b['files'].get(name)==h,(k,name);checks['physical_hashes']+=1
        checks['native']+=1
    for pat in ('certificates/*.json*','results/physical.json','results/screens.json','results/hotcuts.json.gz','results/no-relay.json','results/diag-*.json','results/feedback-*.json.gz','partitions/*.json'):
        for k,a,b in pair(pat):
            for v in (a,b):
                if isinstance(v,dict):v.pop('seconds',None)
            assert a==b,k
            if pat.startswith('certificates'):checks['certificates']+=1
            if pat.startswith('partitions'):checks['partition_checks']+=1
    assert not git('status','--porcelain')
    (out/'receipt.json').write_text(json.dumps(checks,indent=2)+'\n');print(checks)
if __name__=='__main__':main(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
