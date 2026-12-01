"""Rebuild the CPU sweep, regenerate evidence tables and replay independent geometry."""
from pathlib import Path
import argparse,csv,gzip,hashlib,json,os,subprocess,sys,tempfile
p=Path(__file__).resolve().parents[1]
src=p/'src';res=p/'results';fix=p/'fixtures'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def run(*args):
    subprocess.run([str(x) for x in args],check=True,env=env)
def rows(path):
    with gzip.open(path,'rt') as f:return list(map(json.loads,f))
def same_json(a,b):
    assert rows(a)==rows(b),(a,b)
if __name__=='__main__':
    cli=argparse.ArgumentParser();cli.add_argument('--deep',action='store_true');args=cli.parse_args()
    for line in (p/'SHA256SUMS').read_text().splitlines():
        checksum,name=line.split('  ',1)
        assert sha(p/name)==checksum,name
    with tempfile.TemporaryDirectory(prefix='eda-phase3-verify-') as tmp:
        work=Path(tmp);build=work/'build'
        env=os.environ.copy()
        env['PYTHONPATH']=os.pathsep.join([str(build),str(src),*filter(None,env.get('PYTHONPATH','').split(os.pathsep))])
        env['PYTHONHASHSEED']='307'
        run('bash',src/'build.sh',build)
        for d in ('uart','spi'):
            generated=work/(d+'.json');run(sys.executable,src/'designs.py',fix/(d+'-route01'),generated)
            assert generated.read_bytes()==(fix/generated.name).read_bytes()
        run(sys.executable,src/'extra.py',work/'spi.json',work/'spi-extra.json')
        assert (work/'spi-extra.json').read_bytes()==(fix/'spi-extra.json').read_bytes()
        run(sys.executable,src/'cases.py',work/'cases.json')
        assert (work/'cases.json').read_bytes()==(fix/'adversarial.json').read_bytes()
        run(sys.executable,src/'minimize.py',fix/'adversarial.json',work/'minimum.json')
        assert (work/'minimum.json').read_bytes()==(fix/'minimal-chain.json').read_bytes()
        run(sys.executable,src/'adversary.py',work/'cases.json',work/'adversary.gz',256)
        same_json(work/'adversary.gz',res/'adversary02.jsonl.gz')
        run(sys.executable,src/'metric_cases.py',work/'metric.jsonl')
        assert (work/'metric.jsonl').read_bytes()==(res/'metric01.jsonl').read_bytes()
        run(sys.executable,src/'summarize.py',work/'tables')
        for f in (res/'tables01').iterdir():assert f.read_bytes()==(work/'tables'/f.name).read_bytes(),f
        checks=list(csv.DictReader((work/'tables/checks.csv').open()))
        assert sum(int(r['epochs']) for r in checks)==75040 and all(r['mismatches']=='0' for r in checks)
        for d in (('uart','spi','spi-extra') if args.deep else ('spi',)):
            truth=work/(d+'-truth.gz');run(sys.executable,src/'truth.py',fix/(d+'.json'),truth)
            same_json(truth,res/(d+'-truth01.jsonl.gz'))
            fresh=work/(d+'-validation.gz');run(sys.executable,src/'validate.py',fix/(d+'.json'),truth,fresh)
            same_json(fresh,res/(d+'-validate01.jsonl.gz'))
            if args.deep and d!='spi-extra':
                cover=work/(d+'-cover.gz');run(sys.executable,src/'coverage.py',fix/(d+'.json'),cover)
                fields=('index','kind','inverse','equal','created','retired','delta_by_margin','hash','cut_scope','metal_box_hits')
                saved=rows(res/(d+'-coverage01.jsonl.gz'));new=rows(cover)
                assert len(saved)==len(new) and all(all(a[k]==b[k] for k in fields) for a,b in zip(saved,new))
            print('Verified geometry, every edit, marker sets and inverses:',d,flush=True)
    print('PASS SHA-256, regenerated inputs, fuzz and minimal counterexample, tables and 75040 timed arm-epochs')
