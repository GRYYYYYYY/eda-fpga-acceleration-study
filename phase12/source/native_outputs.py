"""Recover native timing, pin usage, echo and diagnostic files from verified physical replays."""
import argparse,gzip,hashlib,json,os,resource,subprocess,tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from flow import P,H,read
def worker(job):
    receipt,binaries,graphs,store=job
    r=json.loads(receipt.read_text());args=list(r['argv'])
    scope=str(receipt.parent.relative_to(P/'results'));third=scope.startswith('third/')
    circuit='eight' if third else r['circuit']
    arm=receipt.parent.name.split('-')[0] if third else r['arm']
    exe=binaries['stock'] if third or r['policy']=='stock' else binaries['quiet'] if scope.startswith('quiet/') else binaries['main']
    args[0]=str(exe);args[1]=str(P/'architectures/n8.xml' if third else H/'architectures/frac.xml')
    args[2]=str(P/'benchmarks'/f'{circuit}.blif' if circuit in ('pairs','eight') else H/('fixtures' if circuit=='ten' else 'benchmarks')/(circuit+'.blif'))
    if '--read_vpr_constraints' in args:
        j=args.index('--read_vpr_constraints')+1
        args[j]=str(H/'fixtures/ten.xml' if circuit=='ten' else P/'experiments'/Path(args[j]).name)
    if '--read_rr_graph' in args:
        j=args.index('--read_rr_graph')+1
        if third:graph_name='n8-'+arm
        elif circuit=='pairs' and arm!='direct':graph_name='p12-'+('positive' if arm=='joint' else arm)
        else:graph_name='frac-'+arm
        args[j]=str(graphs/(graph_name+'.xml'))
    policy=r.get('policy','stock')
    env=dict(os.environ,P12_POLICY=policy,P12_BUDGET=str(r.get('budget',128)),P12_PANEL_STRIDE='1' if circuit in ('ten','cm138a','C880') else '24',P12_ROLLBACK_TEST='1' if r.get('rollback_test') else '0')
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        if '--pack' not in args:
            for ext in ('net','place'):(work/(circuit+'.'+ext)).write_bytes(read(receipt.parent/(circuit+'.'+ext+'.gz')))
        with (work/'console.log').open('wb') as f:p=subprocess.run(['timeout','120',*args],cwd=work,env=env,stdout=f,stderr=subprocess.STDOUT)
        assert p.returncode==r['exit'],(scope,p.returncode,r['exit'])
        files={};compared=0
        for native in sorted(work.rglob('*')):
            if not native.is_file():continue
            dest=native.relative_to(work).as_posix()
            if dest.startswith('panel-') or dest in ('console.log','proposals.tsv','atoms.tsv'):continue
            h=hashlib.sha256(native.read_bytes()).hexdigest()
            if dest.startswith(circuit+'.') and dest in [circuit+'.'+e for e in ('net','place','route','net.post_routing')]:
                assert hashlib.sha256(read(receipt.parent/(dest+'.gz'))).hexdigest()==h,(scope,dest)
                compared+=1;continue
            target=store/'objects'/(h+'.gz')
            if not target.exists():
                with tempfile.NamedTemporaryFile(dir=target.parent,delete=False) as temp:
                    with gzip.GzipFile(fileobj=temp,mode='wb',compresslevel=4,mtime=0,filename='') as out:
                        with native.open('rb') as src:
                            import shutil
                            shutil.copyfileobj(src,out)
                    tmpname=temp.name
                os.replace(tmpname,target)
            files[dest]=dict(sha256=h,bytes=native.stat().st_size)
        return scope,dict(exit=p.returncode,matched_physical_files=compared,files=files)
def main(build,store):
    import build as compiler
    from quiet import make
    store.mkdir(parents=True);(store/'objects').mkdir()
    with tempfile.TemporaryDirectory() as temp:
        w=Path(temp);graphs=w/'graphs';graphs.mkdir()
        for name in ('frac-direct','frac-sparse','frac-sb','p12-positive','p12-negative','n8-full','n8-sparse','n8-remote'):
            (graphs/(name+'.xml')).write_bytes(read(P/'architectures'/(name+'.xml.gz')))
        compiler.build(build,w/'main');make(build,w/'quiet')
        binaries=dict(stock=build/'build/vpr/vpr',quiet=w/'quiet/vpr',main=w/'main/vpr')
        receipts=[f for k in ('flows','panel','global','staged','alternative','offline/route','quiet','publication','third') for f in sorted((P/'results'/k).rglob('receipt.json'))]
        with ProcessPoolExecutor(6) as pool:
            reports=dict(pool.map(worker,[(f,binaries,graphs,store) for f in receipts],chunksize=1))
        (store/'index.json').write_text(json.dumps(reports,indent=1)+'\n')
        print('native auxiliary outputs',len(reports),'runs',sum(len(v['files']) for v in reports.values()),'file references',sum(v['matched_physical_files'] for v in reports.values()),'matched net/place/route/post files',flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('build',type=Path);a.add_argument('out',type=Path);x=a.parse_args();main(x.build.resolve(),x.out.resolve())
