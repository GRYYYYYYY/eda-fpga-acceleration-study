"""Independently check the saturated-wide cut backwards from N8 tile output pins."""
import gzip,json,re,sys
from pathlib import Path
import xml.etree.ElementTree as ET
P=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(P/'global_model'));from verify import Inventory
import tempfile
def main():
    spec=json.loads((P/'proofs/n8.json').read_text());xml=ET.parse(P/'architectures/n8.xml')
    cl=xml.find(".//complexblocklist/pb_type[@name='clb']");site,=cl.findall('pb_type')
    assert site.get('name')=='ble6' and int(site.get('num_pb'))==8
    scopes={m.get('name'):m for m in site.findall('mode')};assert set(scopes)=={'6ble','5ble'}
    for name,width,count in [('6ble',6,1),('5ble',5,2)]:
        leaf,=[b for b in scopes[name].findall('pb_type') if b.get('blif_model')=='.names']
        assert (int(leaf.find('input').get('num_pins')),int(leaf.get('num_pb')))==(width,count)
    text=(P/'benchmarks/eight.blif').read_text();atoms=re.findall(r'^\.names (.+)\n([01]{6}) 1$',text,re.M)
    assert len(atoms)==8 and len({x[1] for x in atoms})==8
    for header,word in atoms:assert len(set(header.split()[:-1]))==6 and len(word)==6
    outputs=[e for e in cl.findall('interconnect/*') if 'clb.O' in e.get('output')]
    e,=outputs;assert e.tag=='direct' and e.get('input')=='ble6[7:0].out_routing' and e.get('output')=='clb.O'
    drivers=[e for e in scopes['6ble'].findall('interconnect/*') if 'ble6.out_routing' in e.get('output')]
    mux,=drivers;assert mux.tag=='mux' and mux.get('output')=='ble6.out_routing[0:0]' and set(mux.get('input').split())=={'lut6.out','ff.Q'}
    assert cl.find("output[@name='O']").get('num_pins')=='16'
    # No spare compute/forward site or FF atom. Inputs and local feedback cannot
    # feed out_routing through a guard-enabled bypass in the wide mode.
    assert '.latch' not in text
    pins=set()
    for d in (P/'results/third').glob('full-*'):
        checked=json.loads((d/'receipt.json').read_text());assert checked['routed']
    for arm in ('sparse','remote'):
        raw=gzip.decompress((P/'architectures'/('n8-'+arm+'.xml.gz')).read_bytes())
        with tempfile.NamedTemporaryFile() as f:
            f.write(raw);f.flush();g=Inventory(Path(f.name))
        inter=[(u,v) for u,v,sw in g.edges if g.vertices[u][2][2]!=g.vertices[v][2][2]]
        kinds={(g.vertices[u][0],g.vertices[v][0]) for u,v in inter}
        if arm=='sparse':
            assert kinds<={('OPIN','CHANX'),('OPIN','CHANY')}
            pins={g.vertices[u][3]-40 for u,v in inter if g.vertices[u][2]==(5,5,0)}
        else:assert any(v=='IPIN' for u,v in kinds)
    wide={2*i for i in range(8)};assert len(pins)==8 and len(wide & pins)==spec['visible_wide_sites']==4
    far=ET.parse(P/'experiments/eight.xml').findall(".//partition[@name='far']/add_atom")
    assert len({e.get('name_pattern') for e in far})==spec['remote_demand']==7
    assert all(r['remote']['routed'] and any(v=='IPIN' for u,v in r['remote']['crossings']) for r in spec['seeds'].values())
    print('PASS native wide drivers',sorted(wide & pins),'for 7 distinct remote nets; mutant refuted by both native remote-sink trees')
if __name__=='__main__':main()
