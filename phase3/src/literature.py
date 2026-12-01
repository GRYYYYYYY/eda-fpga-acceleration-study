"""Retrieve published materials to a disposable reading directory; publish access metadata."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib,json,subprocess,sys,urllib.request,urllib.error
sources={
'magic':'https://opencircuitdesign.com/~tim/programs/magic/archive/papers/Magics_Incremental_Design_Rule_Checker.pdf',
'moon':'https://sc.sogang.ac.kr/eecad/file/002.pdf',
'recursive':'https://www.sciencedirect.com/science/article/pii/S0167926008000369/pdfft?isDTMRedir=true&download=true',
'recursive-api':'https://api.elsevier.com/content/article/doi/10.1016/j.vlsi.2008.06.005?httpAccept=text/xml',
'acc':'https://dl.acm.org/doi/pdf/10.1145/3770743.3804092?download=true',
'author-list':'https://imwangkun.github.io/fullpaper.htm',
'acc-metadata':'https://api.openalex.org/works/https://doi.org/10.1145/3770743.3804092',
'dfm':'https://ccds.fzu.edu.cn/info/1148/12088.htm',
'dfm-program':'https://confcats-event-sessions.s3.us-east-1.amazonaws.com/iccad26/uploads/ICCAD_2026_Program_v19.pdf',
'dfm-index':'https://api.crossref.org/works?query.bibliographic=DFMAcc&rows=3',
'e2e':'https://ieeexplore.ieee.org/stampPDF/getPDF.jsp?tp=&arnumber=10473843',
'e2e-metadata':'https://api.openalex.org/works/https://doi.org/10.1109/ASP-DAC58780.2024.10473843',
'e2e-talk':'https://www.aspdac.com/aspdac2024/archive/pdf/4B-2.pdf',
'open':'https://www.cse.cuhk.edu.hk/~byu/papers/C172-DAC2023-OpenDRC.pdf',
'xcheck':'https://personal.hkust-gz.edu.cn/yuzhema/papers/C27-ICCAD2022-GPU-DRC.pdf',
'sina':'https://www.cs.purdue.edu/homes/aref/papers/SINA-Sigmod04.pdf',
'arnold':'https://www2.eecs.berkeley.edu/Pubs/TechRpts/1986/Archive/CSD-86-264.pdf'}
def probe(item):
    key,url=item;row=dict(key=key,url=url)
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
        with urllib.request.urlopen(req,timeout=40) as response:data=response.read();row['status']=response.status
        (cache/key).write_bytes(data);row.update(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
        if data.startswith(b'%PDF'):
            p=cache/(key+'.txt');subprocess.run(['pdftotext','-layout',str(cache/key),str(p)],check=True)
            row['pages']=p.read_text(errors='replace').count('\f')
        if key.endswith('metadata'):row['oa']=json.loads(data)['open_access']
        if key=='dfm-index':row['titles']=[a.get('title') for a in json.loads(data)['message']['items']]
    except Exception as exc:row['error']=str(exc)
    return row
if __name__=='__main__':
    cache=Path(sys.argv[1]);cache.mkdir()
    with ThreadPoolExecutor(8) as ex,Path(sys.argv[2]).open('x') as f:
        for row in ex.map(probe,sources.items()):print(json.dumps(row),file=f,flush=True)
