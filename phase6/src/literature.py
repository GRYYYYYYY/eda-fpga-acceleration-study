"""Record manuscript discovery attempts without treating failed requests as absence."""
from concurrent.futures import ThreadPoolExecutor
import hashlib,json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request,urlopen
title='SPEED: A Path-Aware Structure-Pruning Sparse Direct Solver for Efficient ECO-Driven Power Grid Analysis'
urls={
    'Crossref':'https://api.crossref.org/works?'+urlencode({'query.bibliographic':title,'rows':5}),
    'DBLP':'https://dblp.org/search/publ/api?'+urlencode({'q':title,'format':'json','h':4}),
    'OpenAlex':'https://api.openalex.org/works?'+urlencode({'search':title,'per_page':3}),
    'SemanticScholar':'https://api.semanticscholar.org/graph/v1/paper/search?'+urlencode({'query':title,'fields':'title,openAccessPdf,url','limit':3}),
    'arXiv':'https://export.arxiv.org/api/query?'+urlencode({'search_query':'ti:"Path-Aware Structure-Pruning"','max_results':5}),
    'ACM':'https://dl.acm.org/action/doSearch?'+urlencode({'AllField':title}),
    'author':'https://zju-idea.github.io/research/',
    'conference':'https://iccad.com/2026/full-program',
}
def fetch(pair):
    k,url=pair
    try:
        with urlopen(Request(url,headers={'User-Agent':'Phase6-publication-audit/1.0'}),timeout=35) as r:
            data=r.read()
            row=dict(source=k,url=url,status=r.status,sha256=hashlib.sha256(data).hexdigest(),bytes=len(data))
        if k=='Crossref':row['titles']=[v.get('title') for v in json.loads(data)['message']['items']]
        elif k=='OpenAlex':row['titles']=[v.get('display_name') for v in json.loads(data)['results']]
        elif k=='DBLP':row['hits']=json.loads(data)['result']['hits']
        elif k=='SemanticScholar':row['hits']=json.loads(data).get('data')
        elif k=='arXiv':row['body_excerpt']=data[:900].decode(errors='replace')
        else:row['title_in_html']=title.lower() in data.decode(errors='replace').lower()
        return row
    except Exception as err:return dict(source=k,url=url,error=str(err))
with ThreadPoolExecutor(6) as pool:rows=list(pool.map(fetch,urls.items()))
(Path(__file__).resolve().parents[1]/'results/speed-access.json').write_text(json.dumps(rows,indent=2)+'\n')
