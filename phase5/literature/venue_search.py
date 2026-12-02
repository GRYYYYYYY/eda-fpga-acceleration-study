"""Record ranked Crossref discovery hits; returned venues still require manual checking."""
import concurrent.futures
import json
from pathlib import Path
import urllib.parse
import urllib.request
queries={
'DAC':'power grid incremental verification voltage sensitivity branch conductance',
'ICCAD':'power grid ECO analysis structure pruning sparse solver',
'Design Automation and Test in Europe':'crosstalk aggressor timing windows propagation capacitance extraction',
'Asia and South Pacific Design Automation Conference':'clock tree skew buffer timing optimization',
'International Symposium on Physical Design':'congestion routing track assignment cost GPU incremental repair',
'International Symposium on Field-Programmable Gate Arrays':'spatial joins geometry circuit simulation sparse graph acceleration',
'Field-Programmable Custom Computing Machines':'sparse triangular solve FPGA scientific computing',
'Field Programmable Logic and Applications':'power estimation FPGA activity simulation accelerated',
'IEEE Transactions on Computer-Aided Design of Integrated Circuits and Systems':'electromigration thermal sparse matrix power grid analysis',
'ACM Transactions on Design Automation of Electronic Systems':'technology mapping logic optimization circuit partitioning',
'ACM Transactions on Reconfigurable Technology and Systems':'sparse matrix dataflow FPGA graph processing',
'ACM SIGMOD':'temporal interval join spatial sweep',
'SIAM Journal on Matrix Analysis and Applications':'sparse factor update downdate iterative refinement'}
def lookup(item):
    venue,q=item
    query=urllib.parse.urlencode({'query.container-title':venue,'query.bibliographic':q,'filter':'until-pub-date:2026-12-02','rows':5,'select':'title,DOI,published,container-title'})
    url='https://api.crossref.org/works?'+query
    try:
        records=json.load(urllib.request.urlopen(url,timeout=35))['message']['items']
        return dict(venue=venue,query=q,url=url,hits=records)
    except Exception as exc:return dict(venue=venue,query=q,url=url,error=str(exc))
with concurrent.futures.ThreadPoolExecutor(3) as ex:records=list(ex.map(lookup,queries.items()))
Path(__file__).with_name('venue_hits.json').write_text(json.dumps(records,indent=2)+'\n')
