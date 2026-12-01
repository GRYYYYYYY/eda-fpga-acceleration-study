"""Audit a clean publication using disposable raw and derived directories."""
import argparse,csv,hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[2]
phase=root/'phase2'
p=argparse.ArgumentParser()
p.add_argument('--temporary-parent',type=Path)
args=p.parse_args()
python=sys.executable
with tempfile.TemporaryDirectory(dir=args.temporary_parent) as temp:
    tmp=Path(temp);raw=tmp/'restore'
    subprocess.run([python,str(phase/'src/restore.py'),'--into',str(raw)],check=True)
    env=dict(os.environ,P2_RUNS=str(raw/'runs'))
    for manifest in ['inputs.sha256']:
        for line in (phase/'results/manifests01'/manifest).read_text().splitlines():
            sha,name=line.split('  ',1);assert hashlib.sha256((phase/name).read_bytes()).hexdigest()==sha
    for script,target in [('summarize.py','tables01'),('supplement.py','supplement01')]:
        subprocess.run([python,str(phase/'src'/script),str(tmp/target)],env=env,check=True)
        for f in (phase/'results'/target).glob('*.csv'):
            def canonical_csv(path):
                with path.open() as stream:
                    reader=csv.reader(stream)
                    return next(reader),sorted(reader)
            assert canonical_csv(f)==canonical_csv(tmp/target/f.name),f
print('PASS independent restore, fixture hashes and regenerated CSVs')
