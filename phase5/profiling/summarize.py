"""Write machine-readable medians; raw directory names encode worker count and repeat."""
import csv
import json
import re
import statistics as s
from collections import defaultdict
from pathlib import Path
base=Path(__file__).resolve().parent
out=base.parent/'results'
rows=[]
def save(name,head,rows):
    with (out/name).open('w') as f:
        w=csv.writer(f);w.writerow(head.split());w.writerows(rows)
for path in sorted((base/'raw').glob('*-bench-*'))+sorted((base/'routes').glob('*-bench-*')):
    usage=(path/'usage').read_text().strip().split()
    if len(usage)<7:raise ValueError(path)
    job=path.name.split('-bench-')[0]
    suffix=path.name.split('-bench-')[1].split('-')
    threads,rep=suffix if len(suffix)==2 else ('1',suffix[0])
    if rep=='0':continue
    stages=re.findall(r'^STAGE (\w+) (\d+)',(path/'stdout').read_text(),re.M)
    for stage,us in stages:rows.append([job,threads,rep,stage,int(us)/1000,*usage[:7]])
save('native_runs.csv','job workers rep stage stage_ms elapsed_s user_s system_s cpu_percent rss_KiB inputs outputs',rows)
groups=defaultdict(list)
for r in rows:groups[tuple([r[0],r[1],r[3]])].append(r)
save('stages.csv','job workers stage median_ms min_ms max_ms process_s rss_KiB',[
    [*key,round(s.median(r[4] for r in vals),3),min(r[4] for r in vals),max(r[4] for r in vals),s.median(float(r[5]) for r in vals),s.median(int(r[9]) for r in vals)] for key,vals in groups.items()])
symbols=[]
for dir in ['raw','routes','graph']:
    for p in (base/dir).glob('*/*.symbols.json'):
        counts=json.loads(p.read_text()); total=sum(v for _,v in counts)
        symbols.extend([[p.parent.name,p.stem.split('.')[0],name,count,total] for name,count in counts[:10]])
save('leaves.csv','job stage leaf ticks total',symbols)
geometry=[]
for method in ['geometry','sweep']:
    for p in sorted(out.glob('*-'+method+'-*.csv')):
        data=list(csv.DictReader(p.open()))
        if method=='geometry':
            columns=['nodes','shapes','rows','intervals','shared','rtree_ms','pack_ms','scan_ms','scatter_ms']
        else:columns=['nodes','events','prepare_ms','kernel_ms','scatter_ms']
        geometry.append([p.name,*[round(sum(float(r[c]) for r in data),5) for c in columns]])
    save(method+'_totals.csv','file '+' '.join(columns),geometry)
    geometry=[]
