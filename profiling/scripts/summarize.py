"""Persist compact machine-readable tables derived only from successful saved measurements."""
from pathlib import Path
import csv,re,statistics as st,json,sys
root=Path(__file__).resolve().parents[2];raw=root/'profiling/raw_results';ex=root/'experiments/results'
dest=Path(sys.argv[1]);dest.mkdir()
def save(name,header,rows):
    with (dest/(name+'.csv')).open('w') as f:
        w=csv.writer(f);w.writerow(header);w.writerows(rows)
def stats(xs):return [round(v,5) for v in [st.median(xs),min(xs),max(xs)]]
def stages(path):return {k:int(v)/1000 for k,v in re.findall(r'^STAGE (\w+) (\d+)',path.read_text(),re.M)}
rows=[];resources=[];hots=[]
for folder,families in [('native02',['route','rcx']),('native03',['sta','grt','place']),('native04',['sta']),('native05',['power']),('layout03',[])]:
    for one in sorted((raw/folder).glob('*-1')):
        if families and one.name.split('-')[0] not in families:continue
        runs=[one.with_name(one.name[:-1]+str(i)) for i in [1,2,3]]
        if any((d/'usage').read_text().startswith('Command') for d in runs):continue
        name=one.name.removesuffix('-1').removesuffix('-bench')
        data=[stages(d/'stdout') for d in runs]
        for k in data[0]:rows.append([name,k,*stats([r[k] for r in data])])
        u=[[float(x.strip('%')) for x in (d/'usage').read_text().split()] for d in runs]
        resources.append([name,*stats([r[0] for r in u]),*[st.median(r[i] for r in u) for i in [1,2,3,4]]])
for ds in ['alu4','diffeq']:
    dirs=[raw/'vpr01'/f'{ds}-{i}' for i in [1,2,3]]
    u=[[float(x.strip('%')) for x in (d/'usage').read_text().split()] for d in dirs]
    resources.append(['vpr-'+ds,*stats([r[0] for r in u]),*[st.median(r[i] for r in u) for i in [1,2,3,4]]])
    for pattern in ['Packing','Placement','Routing','Build Timing Graph','Flow timing analysis']:
        values=[]
        for d in dirs:
            match=re.search(r'^(?:# )?'+re.escape(pattern)+r' took ([.\d]+) seconds',(d/'stdout').read_text(),re.M)
            if match:values.append(float(match[1])*1000)
        if values:rows.append(['vpr-'+ds,pattern,*stats(values)])
save('stages',['workload','stage','median_ms','min_ms','max_ms'],rows)
save('process',['workload','median_s','min_s','max_s','user_s','system_s','cpu_pct','maxrss_KiB'],resources)
for folder in ['native02','native03','native05','ksample01']:
    for p in sorted((raw/folder).glob('*/*.symbols.json')):
        counts=json.loads(p.read_text());n=sum(c for _,c in counts)
        for s,c in counts:hots.append([p.parent.name,p.name.split('.')[0],s,c,n,round(100*c/n,2)])
save('samples',['workload','stage','leaf','ticks','total_ticks','pct'],hots)
rows=[]
for one in sorted((ex/'spatial01').glob('*-1')):
    ds,alg,t,_=one.name.split('-')
    data=[[float(x) for x in (one.with_name(one.name[:-1]+str(i))/'metrics').read_text().split()] for i in [1,2,3]]
    rss=[int((one.with_name(one.name[:-1]+str(i))/'usage').read_text().split()[4]) for i in [1,2,3]]
    rows.append([ds,alg,t,int(data[0][0]),*[st.median(r[i] for r in data) for i in [1,2]],*stats([r[3] for r in data]),st.median(r[4] for r in data),*stats([r[5] for r in data]),*[int(x) for x in data[0][6:]],st.median(rss)])
save('spatial','design algorithm threads rectangles parse_ms index_ms search_ms search_min search_max output_ms total_ms total_min total_max visits euclidean_evals hits index_references max_occupancy maxrss_KiB'.split(),rows)
rows=[]
for p in sorted((ex/'updates01').glob('*.txt')):
    a=p.read_text().splitlines()
    data=[list(map(float,r.split())) for r in a[2:]]
    rows.append([p.stem,float(a[0].split()[1]),*stats([r[2] for r in data]),*stats([r[3] for r in data]),st.median(r[4] for r in data),st.median(r[5] for r in data)])
save('updates','design_batch init_ms edit_med_ms edit_min edit_max full_med_ms full_min full_max add_med delete_med'.split(),rows)
rows=[]
for p in sorted((ex/'updates01').glob('*.jsonl')):
    data=[json.loads(s) for s in p.read_text().splitlines()];meta=data[0]
    for k in sorted(set(r['k'] for r in data[1:])):
        vals=[r for r in data[1:] if r['rep'] and r['k']==k]
        rows.append([p.stem,meta['nodes'],meta['edges'],k,st.median(r['visited'] for r in vals),*stats([r['local_ns']/1000 for r in vals]),*stats([r['full_ns']/1000 for r in vals])])
save('cones','design nodes edges edits visited local_med_us local_min local_max full_med_us full_min full_max'.split(),rows)
rows=[]
for p in sorted((ex/'words01').glob('*.txt')):
    data=[list(map(float,r.split())) for r in p.read_text().splitlines()]
    for alg in [0,1]:
        rows.append([p.stem,alg,int(data[0][2]),*stats([r[3] for r in data if r[1]==alg and r[0]>0])])
save('words','design_threads algorithm queries kernel_med_us kernel_min kernel_max'.split(),rows)
rows=[]
for ds in ['gcd','aes','ibex']:
    for mode in ['control','fast']:
        dirs=sorted((raw/'rc-replay01').glob(f'{ds}-{mode}-*'),key=lambda p:p.stat().st_mtime_ns)
        # Reject first run of each arm as warmup.
        dirs=dirs[1:]
        rows.append([ds,mode,*stats([stages((d/'stdout'))['extract'] for d in dirs]),*stats([float((d/'usage').read_text().split()[0]) for d in dirs])])
save('bitpatch','design arm extract_med_ms extract_min extract_max process_med_s process_min process_max'.split(),rows)
