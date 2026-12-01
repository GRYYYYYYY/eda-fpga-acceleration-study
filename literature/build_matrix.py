from pathlib import Path
import csv,html,json,re
p=Path(__file__).resolve().parent
fields=['Paper','Authors','Year','Venue','DOI/URL','EDA problem','Algorithm','Hardware','Architecture','Benchmark','Performance','Limitations','Transfer potential','Our opportunity']
program='https://confcats-event-sessions.s3.us-east-1.amazonaws.com/iccad26/uploads/ICCAD_2026_Program_v18.pdf'
entries=[]
for line in (p/'annotations.psv').read_text().splitlines():
    key,*notes=line.split('|')
    src=p/'papers'/(key+'.verified.json')
    if not src.exists():src=p/'papers'/(key+'.json')
    d=json.loads(src.read_text())
    title=html.unescape(': '.join(d['title']+d.get('subtitle',[])))
    title=re.sub(r'</?su[bp]>', '', title)
    authors='; '.join(' '.join(x for x in (a.get('given'),a.get('family',a.get('name'))) if x) for a in d['author'])
    year=d['issued']['date-parts'][0][0] or {'endpoint':1999}[key]
    entries.append((key,[title,authors,year,html.unescape(d['container-title'][0]),'https://doi.org/'+d['DOI'],*notes]))
for line in (p/'additional.psv').read_text().splitlines():
    key,*row=line.split('|')
    if row[4]=='PROGRAM':row[4]=program
    entries.append((key,row))
with (p/'02_RELATED_WORK_MATRIX.csv').open('w') as f,(p/'references.bib').open('w') as bib:
    w=csv.writer(f);w.writerow(fields)
    for key,r in entries:
        assert len(r)==len(fields),(key,len(r))
        w.writerow(r)
        print('@misc{'+key+',\n  title = {{'+r[0]+'}},\n  author = {'+' and '.join(r[1].split('; '))+'},\n  year = {'+str(r[2])+'},\n  howpublished = {'+r[3].replace('&',r'\&')+'},\n  url = {'+r[4]+'}\n}\n',file=bib)
