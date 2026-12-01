"""Record what was actually obtainable from authoritative sources, without redistributing papers."""
import concurrent.futures,hashlib,json,subprocess,tempfile,urllib.request
sources={
'acc-acm':'https://dl.acm.org/doi/pdf/10.1145/3770743.3804092',
'acc-acm-full':'https://dl.acm.org/doi/full/10.1145/3770743.3804092',
'acc-openalex':'https://api.openalex.org/works/https://doi.org/10.1145/3770743.3804092',
'dfm-crossref':'https://api.crossref.org/works?query.title=DFMAcc&rows=2',
'dfm-author':'https://ccds.fzu.edu.cn/info/1148/12088.htm',
'e2e-slides':'https://www.aspdac.com/aspdac2024/archive/pdf/4B-2.pdf',
'e2e-paper':'https://ieeexplore.ieee.org/stamp/stamp.jsp?tp=&arnumber=10473843',
'open':'https://www.cse.cuhk.edu.hk/~byu/papers/C172-DAC2023-OpenDRC.pdf',
'xcheck':'https://www.cse.cuhk.edu.hk/~byu/papers/C149-ICCAD2022-GPU-DRC.pdf',
'magic':'https://opencircuitdesign.com/~tim/programs/magic/archive/papers/Magics_Incremental_Design_Rule_Checker.pdf',
'incre':'https://yibolin.com/publications/papers/TIMING_ICCAD2025_Liu.pdf',
'hetero':'https://arxiv.org/pdf/2511.11660',
'exception':'https://yibolin.com/publications/papers/TIMING_ICCAD2024_Guo.pdf'}
def probe(kv):
    key,url=kv
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
        with urllib.request.urlopen(req,timeout=35) as r: data=r.read()
        row=dict(key=key,url=url,size=len(data),pdf=data.startswith(b'%PDF'),sha256=hashlib.sha256(data).hexdigest())
        if key=='acc-openalex': row['access']=[v.get('pdf_url') for v in json.loads(data)['locations']]
        if key=='dfm-crossref':row['matches']=[(v['title'],v.get('DOI')) for v in json.loads(data)['message']['items']]
        if row['pdf']:
            with tempfile.NamedTemporaryFile() as p:
                p.write(data);p.flush()
                body=subprocess.check_output(['pdftotext','-layout',p.name,'-']).decode()
                row['text_pages']=body.count('\f')
                from pathlib import Path
                Path(tempfile.gettempdir(), 'phase2-paper-'+key+'.txt').write_text(body)
        return row
    except Exception as e:return dict(key=key,url=url,error=str(e))
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
    for x in pool.map(probe,sources.items()):print(json.dumps(x),flush=True)
