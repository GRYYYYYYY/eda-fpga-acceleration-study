"""Fetch primary material into a local cache. Save metadata and retrieval status."""
import concurrent.futures
import csv
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import urllib.parse
import urllib.request

root = Path(__file__).resolve().parent
cache = Path(os.getenv('P5_PAPER_CACHE', '/tmp/phase5-papers'))
cache.mkdir(exist_ok=True)

def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent':'EDA opportunity research/1.0'})
    with urllib.request.urlopen(req, timeout=35) as response:
        return response.read()

def collect(row):
    key, title, url = row
    result = dict(key=key, requested_title=title, url=url)
    try:
        data = fetch(url)
        result['sha256'] = hashlib.sha256(data).hexdigest()
        if data.lstrip().startswith(b'%PDF'):
            path = cache / (key+'.pdf')
            path.write_bytes(data)
            subprocess.run(['pdftotext','-layout',str(path),str(path.with_suffix('.txt'))], check=True)
            result['access'] = 'program PDF' if key=='speed' else 'PDF retrieved and text extracted'
        else:
            result['access'] = 'HTML response, full manuscript unverified'
    except Exception as exc:
        result['access'] = str(exc)
    try:
        q=urllib.parse.urlencode({'query.bibliographic':title,'rows':3})
        hits=json.loads(fetch('https://api.crossref.org/works?'+q))['message']['items']
        def similarity(hit):
            normalize=lambda s: re.sub(r'[^a-z0-9]','',s.lower())
            return difflib.SequenceMatcher(None,normalize(title),normalize(hit.get('title',[''])[0])).ratio()
        hit=max(hits,key=similarity)
        result['match']=round(similarity(hit),3)
        if similarity(hit)>.84:
            for field in ['DOI','title','published','container-title','author','link']:
                result[field]=hit.get(field)
    except Exception as exc:
        result['metadata_error']=str(exc)
    return result

if __name__=='__main__':
    rows=list(csv.reader((root/'manuscripts.tsv').open(), delimiter='\t'))[1:]
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        results=list(pool.map(collect,rows))
    (root/'access.json').write_text(json.dumps(results,indent=2)+'\n')
