"""Verify saved experimental claims without rerunning CAD tools."""
from collections import defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re
import statistics
import sys

study = Path(__file__).resolve().parents[2]
root = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else study
raw = root/'profiling/raw_results'
exp = root/'experiments/results'

def require(ok, label):
    if not ok:
        raise ValueError(label)
    print("PASS",label)

def spef(path):
    digest = hashlib.sha256()
    with path.open('rb') as file:
        for line in file:
            if not line.startswith((b'*DATE ',b'*VERSION ')):
                digest.update(line)
    return digest.hexdigest()

def records(file):
    return [json.loads(x) for x in file.read_text().splitlines()]
matrix = list(csv.DictReader((study/'literature/02_RELATED_WORK_MATRIX.csv').open()))
require(len(matrix)==56 and all(len(r)==14 and all(r.values()) for r in matrix), '56 complete bibliographic rows with 14 fields')
for case in ('gcd','aes','ibex'):
    source = raw/f'native02/rcx-{case}-bench-1/result.spef'
    expected = spef(source)
    if root != study:
        require(expected==spef(study/f'profiling/raw_results/native02/rcx-{case}-bench-1/result.spef'),case+' independent native SPEF')
    others = list((raw/'rc-replay01').glob(case+'-*/result.spef'))
    require(len(others)==9 and all(spef(p)==expected for p in others),case+' 9 relinked SPEFs')
    if case=='gcd':
        with (study/'logs/input_sha256.tsv').open() as manifest:
            gold_row = next(row for row in csv.DictReader(manifest, delimiter='\t')
                            if row['path'].endswith('/45_gcd.spefok'))
        native_gold = study/'experiments/fixtures/openroad/45_gcd.spefok'
        if not native_gold.exists():
            native_gold = Path(gold_row['path'])
        if hashlib.sha256(native_gold.read_bytes()).hexdigest() != gold_row['sha256']:
            raise ValueError('GCD golden input differs from the recorded OpenROAD fixture')
        require(spef(native_gold)==expected,'GCD upstream RC golden')
    checked = records(raw/f'boundary01/{case}.jsonl')
    good = next(x for x in checked[1:] if x['cached'] and x['clip'] and x['halo']==2)
    require(good['missing']==good['extra']==good['xor_dbu2']==0,case+' merged tiled spacing')
    require(records(raw/f'edit01/{case}.jsonl')[-1]['rollback_match'],case+' flat rollback')
    edits = records(exp/f'local01/{case}.jsonl')[1:]
    require(len(edits)==40 and all(x['missing']==x['extra']==0 for x in edits),case+' 10 independent local repairs x 4')
    digest_files=list((exp/'spatial01').glob(case+'-*/digest'))
    require(len(digest_files)>=16 and len({p.read_text() for p in digest_files})==1,case+' sweep/grid exact outputs')
for case in ('gcd','aes'):
    a=(raw/f'sta-oracle01/{case}-fresh/slacks.txt').read_bytes()
    require(a and a==(raw/f'sta-oracle01/{case}-incremental/slacks.txt').read_bytes(),case+' fresh/incremental STA')
for plane in ('hierarchy03','hierarchy04'):
    for case in ('aes','ibex'):
        rows=records(raw/plane/case/'observations.jsonl')
        require(len(rows)==4 and rows[-1]['edit']=='rollback' and rows[-1]['born']==rows[-1]['retired']==0,plane+'/'+case+' hierarchy rollback')
        if root!=study:
            fields=('markers','instances','uses','born','retired')
            archived=records(study/'profiling/raw_results'/plane/case/'observations.jsonl')
            require([[r.get(k) for k in fields] for r in rows]==[[r.get(k) for k in fields] for r in archived],plane+'/'+case+' independent marker counts')
for case in ('alu4','diffeq','clma'):
    require(all('Networks are equivalent' in (raw/f'abc01/{case}-{r}/cec.log').read_text() for r in range(4)),case+' ABC equivalence')
for top,cycles in [('word_run',257),('tile_join',1060)]:
    report=root/f'fpga_architecture/synthesis/hls01/{top}-run/{top}/solution/sim/report/{top}_cosim.rpt'
    require(re.search(r'Verilog\s*\|\s*Pass\s*\|\s*'+str(cycles),report.read_text()),top+' Verilog cosim')
