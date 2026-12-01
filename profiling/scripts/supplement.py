"""Summarize secondary runs, retaining all raw inputs. Refuse to replace output."""
from collections import defaultdict
import csv
import json
from pathlib import Path
import re
import statistics as st
import sys

base = Path(__file__).resolve().parents[2]
raw = base/'profiling/raw_results'
results = base/'experiments/results'
dest = Path(sys.argv[1])
dest.mkdir()

def write_table(name, header, rows):
    with (dest/(name+'.csv')).open('x',newline='') as stream:
        writer=csv.writer(stream)
        writer.writerow(header)
        writer.writerows(rows)

def three(values):
    return [round(f(values),6) for f in (st.median,min,max)]

stages=[]
for case in ('gcd','aes','ibex'):
    collected=defaultdict(list)
    for repeat in (1,2,3):
        directory=raw/f'rc-stages01/runs/rcx-{case}-bench-{repeat}'
        log=(directory/'stdout').read_text()
        assert (directory/'digest').exists()
        pending={}
        times=defaultdict(float)
        for state,label,ns in re.findall(r'^RC_CLOCK (start|end) (\w+) (\d+)',log,re.M):
            if state=='start':
                assert label not in pending
                pending[label]=int(ns)
            else:
                times[label]+=(int(ns)-pending.pop(label))*1e-6
        assert not pending and len(times)==7
        extract=float(re.search(r'^STAGE extract (\d+)',log,re.M)[1])/1000
        times['extract']=extract
        times['coupling_other']=times['coupling']-sum(times[k] for k in ('bitmap','track_load','context_compute_commit'))
        times['extract_other']=extract-sum(times[k] for k in ('order','rules','segments','coupling'))
        for k,v in times.items(): collected[k].append(v)
    for k,values in collected.items(): stages.append([case,k,*three(values)])
write_table('rc_stages',['design','stage','median_ms','min_ms','max_ms'],stages)

local=[]
for path in sorted((results/'local01').glob('*.jsonl')):
    rows=[json.loads(x) for x in path.read_text().splitlines()]
    for i,first in enumerate(rows[1::4]):
        group=rows[2+4*i:5+4*i]
        assert len(group)==3 and all(r['index']==first['index'] and r['rep'] and r['missing']==r['extra']==0 for r in group)
        local.append([path.stem,first['label'],first['index'],first['born'],first['retired'],first['neighbor_polygons'],*three([r['local_ms'] for r in group]),first['oracle_ms']])
write_table('local_spacing',['case','selection','row','born','retired','neighbor_polygons','local_median_ms','local_min_ms','local_max_ms','oracle_ms'],local)

parallel=[]
for case in ('aes','ibex'):
    for t in (0,1,4,16):
        rows=[json.loads((raw/f'parallel01/{case}-{t}-{r}.json').read_text()) for r in (1,2,3)]
        usage=[(raw/f'parallel01/{case}-{t}-{r}.usage').read_text().split() for r in (1,2,3)]
        parallel.append([case,'flat' if t==0 else 'tile',max(t,1),rows[0]['unique'],rows[0]['emitted'],
                         *three([r['total_s'] for r in rows]),st.median(r['check_s'] for r in rows),
                         st.median(float(u[3].strip('%')) for u in usage),st.median(int(u[4]) for u in usage)])
write_table('parallel_spacing',['case','method','threads','unique','emitted','total_median_s','total_min_s','total_max_s','check_median_s','process_cpu_pct','peakrss_KiB'],parallel)

hierarchy=[]
for plane in ('hierarchy03','hierarchy04'):
    for case in ('aes','ibex'):
        header,*changes=[json.loads(x) for x in (raw/plane/case/'observations.jsonl').read_text().splitlines()]
        assert changes[-1]['born']==changes[-1]['retired']==0
        for r in changes: hierarchy.append([case,header['plane'],header['instances'],header['markers'],r['master'],r['uses'],r['edit'],r['born'],r['retired'],r['merge_s'],r['check_key_s']])
write_table('hierarchy',['case','plane','instances','base_markers','edited_master','uses','edit','born','retired','merge_s','check_and_materialize_s'],hierarchy)
