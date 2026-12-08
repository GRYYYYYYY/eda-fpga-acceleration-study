"""Rebuild and replay from a clean checkout. All generated files live outside Git."""
import argparse,csv,gzip,hashlib,json,os,re,shutil,subprocess,sys,tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
P=Path(__file__).resolve().parents[1];repo=P.parent
def main(build,out):
    def git(*args):return subprocess.check_output(['git','-C',str(repo),*args],text=True).strip()
    assert not git('status','--porcelain') and not git('diff','--name-only','02ed68e','HEAD','--','.',':!phase12')
    out.mkdir(parents=True);log=dict(source=git('rev-parse','HEAD'),physical_comparisons=0,receipts=0,trials=0,commands=[])
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp);p=work/'phase12'
        shutil.copytree(P,p,ignore=shutil.ignore_patterns('results','proofs','logs','__pycache__'))
        for sub in ('results','proofs','logs'):(p/sub).mkdir()
        for sub in ('phase11','phase10','experiments','vtr'):(work/sub).symlink_to(repo/sub)
        rr=work/'graphs';rr.mkdir()
        for k,h in json.loads((p/'architectures/rr-hashes.json').read_text()).items():
            data=gzip.decompress((p/'architectures'/(k+'.xml.gz')).read_bytes());assert hashlib.sha256(data).hexdigest()==h
            if k.startswith('frac-'):(rr/(k+'.xml')).write_bytes(data)
        env=dict(os.environ,P12_STOCK=str(build/'build/vpr/vpr'),P12_VPR=str(work/'compiler/vpr'),P12_RR=str(rr),PYTHONDONTWRITEBYTECODE='1')
        def run(name,script,*args):
            cmd=[sys.executable,'-B',str(p/script),*map(str,args)]
            with (out/(name+'.log')).open('wb') as f:subprocess.run(cmd,env=env,cwd=work,stdout=f,stderr=subprocess.STDOUT,check=True)
            log['commands'].append(cmd);print(name,'passed',flush=True)
        run('build','source/build.py',build,work/'compiler')
        assert (work/'compiler/native.patch').read_bytes()==(p/'source/native.patch').read_bytes()
        run('freeze','source/flow.py','freeze')
        for stage in ('dev','held'):
            run(stage,'source/flow.py',stage);run('panel-'+stage,'source/panel.py',stage)
        # The supplementary timings are measured sequentially per policy pair.
        # They can replay concurrently on distinct affinity-selected CPUs.
        with ThreadPoolExecutor(2) as pool:
            pub=pool.submit(run,'publication','source/publication.py')
            quiet=pool.submit(run,'quiet','source/quiet.py',build,work/'quiet-compiler')
            run('n8','source/third.py');run('n8-cut','solvers/check_n8.py')
            pub.result();quiet.result()
        run('rollback','source/flow.py','one','C880',1,'hybrid','fault')
        run('global','global_model/fixture.py');run('cut','global_model/verify.py');run('inventory','global_model/inventory.py')
        run('staged','global_model/staged.py');run('alternative','source/alternative.py');run('offline','source/offline.py')
        run('stream-audit','source/streams.py');run('physical','source/check_routes.py')
        run('endpoints','global_model/endpoints.py');run('mappings','source/mappings.py');run('metrics','source/metrics.py')
        for sub in ('flows','panel','global','staged','alternative','offline','publication','quiet'):
            expected=P/'results'/sub
            generated=p/'results'/sub
            a={x.relative_to(expected) for x in expected.rglob('receipt.json')};b={x.relative_to(generated) for x in generated.rglob('receipt.json')};assert a==b
            for rel in sorted(a):
                r=json.loads((expected/rel).read_text());t=json.loads((generated/rel).read_text())
                for k in ('exit','pack','place','routed','rr','blif','arch','constraint_hash'):assert r[k]==t[k],(rel,k)
                for k in r['hashes']:
                    if k.endswith(('.net','.place','.route','.post_routing')) or k=='atoms.tsv':
                        assert r['hashes'][k]==t['hashes'].get(k),(rel,k);log['physical_comparisons']+=1
                log['receipts']+=1
        for k in ('global-validation.json','rr-comparison.json','route-verification.json','mapping-identities.json'):
            assert json.loads((p/'results'/k).read_text())==json.loads((P/'results'/k).read_text()),k
        for f in (P/'proofs').glob('global-*.json'):assert json.loads(f.read_text())==json.loads((p/'proofs'/f.name).read_text())
        def streams(file):
            return [[v for k,v in row.items() if k not in ('transaction_ns','dp_ns')] for row in csv.DictReader(gzip.open(file,'rt'))]
        a=streams(P/'results/same-stream.csv.gz');assert a==streams(p/'results/same-stream.csv.gz');log['trials']=len(a)
        projected=lambda path:[{k:v for k,v in row.items() if not k.endswith('_ns')} for row in json.loads(path.read_text())]
        assert projected(P/'results/trials.json')==projected(p/'results/trials.json')
        for f in (P/'results/staged').glob('*.json'):
            a=json.loads(f.read_text());b=json.loads((p/'results/staged'/f.name).read_text());assert a.get('evidence')==b.get('evidence')
        def uncompress(path):return gzip.decompress(path.read_bytes())
        assert json.loads(uncompress(P/'results/endpoint-screen.json.gz'))==json.loads(uncompress(p/'results/endpoint-screen.json.gz'))
        assert json.loads((P/'proofs/n8.json').read_text())==json.loads((p/'proofs/n8.json').read_text())
        for f in (P/'results/third').glob('*/*.gz'):
            if f.name in ('console.log.gz','base.xml.gz'):continue
            assert uncompress(f)==uncompress(p/f.relative_to(P)),f
        # Filename provenance in a VPR RR tool_comment is the only path-dependent XML field.
        for name in ['n8-full.xml.gz','n8-sparse.xml.gz','n8-remote.xml.gz']:
            def normalize(raw):
                return re.sub(rb'(?<=tool_comment=")Generated from arch file [^"]+/n8.xml',b'Generated from arch file n8.xml',raw)
            assert normalize(uncompress(P/'architectures'/name))==normalize(uncompress(p/'architectures'/name)),name
        for f in (P/'results/offline').glob('*.json.gz'):
            drop=lambda path:[{k:v for k,v in r.items() if k!='seconds'} for r in json.loads(uncompress(path))]
            assert drop(f)==drop(p/f.relative_to(P)),f
        log['third_fabric_flows']=7
        raw=json.loads(gzip.decompress((P/'proofs/hard-admissions.json.gz').read_bytes()))
        new=json.loads(gzip.decompress((p/'proofs/hard-admissions.json.gz').read_bytes()))
        assert raw['instances']==new['instances'] and raw['checks']==new['checks']
        assert [i[:2] for i in raw['status_nodes_ns']]==[i[:2] for i in new['status_nodes_ns']]
    assert not git('status','--porcelain')
    (out/'receipt.json').write_text(json.dumps(log,indent=2)+'\n');print('PASS',log['receipts'],log['physical_comparisons'],log['trials'])
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('native_build',type=Path);parser.add_argument('output',type=Path);a=parser.parse_args();main(a.native_build.resolve(),a.output.resolve())
