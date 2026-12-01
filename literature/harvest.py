"""Resolve the title seeds against publisher-deposited Crossref metadata. Cache exact responses."""
import concurrent.futures,csv,difflib,json,pathlib,re,time,urllib.parse,urllib.request
root=pathlib.Path(__file__).resolve().parent
def norm(x): return ' '.join(re.findall(r'[a-z0-9]+',x.lower()))
def lookup(item):
    key,title=item.split('|',1)
    file=root/'papers'/f'{key}.json'
    if file.exists(): return
    q=urllib.parse.urlencode({'query.title':title,'rows':5})
    for retry in range(3):
        try:
            resp=json.load(urllib.request.urlopen('https://api.crossref.org/works?'+q,timeout=45))
            rows=resp['message']['items']
            for x in rows: x['match']=difflib.SequenceMatcher(None,norm(title),norm(x.get('title',[''])[0])).ratio()
            best=max(rows,key=lambda x:x['match'])
            file.write_text(json.dumps(best,ensure_ascii=False,indent=2))
            return
        except Exception as e: print(key,e);time.sleep(2)
with concurrent.futures.ThreadPoolExecutor(5) as p: list(p.map(lookup,(root/'seeds.txt').read_text().splitlines()))
