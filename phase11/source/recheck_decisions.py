"""Recompute stop dispositions without changing any completed native route."""
import json,shutil
from integration import P,compare
out=P/'results/qualification/first-flow-decisions'
out.mkdir(exist_ok=True)
for file in sorted((P/'results/flows').glob('*.json')):
    x=json.loads(file.read_text())
    if x['decision'] not in ('defer','reject') or x['arm']=='profile':continue
    shutil.copyfile(file,out/file.name)
    compare(x['circuit'],x['seed'],x['arm'],[x['method']])
