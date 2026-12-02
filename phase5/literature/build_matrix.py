import csv
import json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
U='Unverified'
fields=['Paper title','Authors','Year','Venue','DOI','URL','EDA application','Problem formulation','Algorithm','Platform','Hardware architecture','Benchmark','Dataset scale','Reported performance','Correctness requirements','Complete-flow versus kernel-only measurement','Known limitations','Possible method transfer','Potential research difference','Evidence confidence']
rows={}
def add(vals):rows[vals[0].lower()]=vals
for r in csv.DictReader((root.parent/'literature/02_RELATED_WORK_MATRIX.csv').open()):
    title,authors,year,venue,url,app,algo,hw,arch,bench,perf,limits,transfer,diff=r.values()
    doi=url.split('doi.org/')[-1] if 'doi.org/' in url else U
    scale=bench if any(t in bench.lower() for t in ['million','thousands','100m','four finalized','seven graph']) else U
    domain=(title+' '+app).lower()
    oracle='Workload-specific reference output; original tolerance unverified'
    for names,contract in [
        (['power grid','ir drop'],'Node voltages or grid verification bounds'),
        (['routing','router'],'Legal resources, congestion and downstream routing quality'),
        (['capacitance','parasitic'],'Reference capacitances or consistent extracted network'),
        (['timing','ssta'],'Arrival/slack or statistical timing distribution'),
        (['placement','legaliz'],'Legal displacement or placement quality at matched constraints'),
        (['design rule','design-rule','drc','layout pattern'],'Rule violations or matching geometric patterns'),
        (['satisfiability','sat solver','bcp','cec'],'Satisfiability or equivalence with valid witness/proof'),
        (['gate-level','rtl simulation'],'Observable simulated values at supported event times'),
        (['spatial join'],'Complete matching object pairs')]:
        if any(k in domain for k in names):oracle=contract;break
    scope='Reported algorithm/stage; complete EDA transaction coverage unverified'
    if 'kernel' in perf.lower() or 'overall' in perf.lower():scope='Multiple boundaries; see reported performance'
    if 'Program-level' in bench:scope='Program only: measurement scope unknown'
    add([title,authors,year,venue,doi,url,app,algo+' for '+app,algo,hw,arch,bench,scale,perf,oracle,scope,limits,transfer,diff,'M inherited Phase 1 audit' if 'Program-level' not in bench else 'L program evidence'])
metadata={r['key']:r for r in json.load((root/'literature/access.json').open())}
for r in csv.DictReader((root/'literature/assessments.psv').open(),delimiter='|'):
    m=metadata[r['key']]
    authors=r['authors_override'] or '; '.join(a.get('given','')+' '+a.get('family','') for a in m.get('author',[]))
    add([m['requested_title'],authors,r['year'],r['venue'],r['doi_override'] or m.get('DOI',U),m['url'],*[r[k] for k in ['application','formulation','algorithm','platform','architecture','benchmark','scale','reported performance','correctness','scope','limit','transfer','research difference','confidence']]])
with (root/'01_RELATED_WORK_MATRIX.csv').open('w') as f:
    w=csv.writer(f);w.writerow(fields);w.writerows(rows.values())
with (root/'references.bib').open('w') as f:
    for n,r in enumerate(rows.values(),1):
        esc=lambda s:s.replace('&',r'\&').replace('%',r'\%').replace('_',r'\_')
        items={'title':'{'+esc(r[0])+'}','author':esc(r[1].replace('; ',' and ')),'year':r[2],'howpublished':esc(r[3]),'url':r[5]}
        if r[4]!=U: items['doi']=r[4]
        print('@misc{p5_'+str(n)+',\n'+',\n'.join('  '+k+' = {'+v+'}' for k,v in items.items())+'\n}\n',file=f)
