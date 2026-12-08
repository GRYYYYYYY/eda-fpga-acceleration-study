"""Preserve the native N8 PB and its original tile port correspondence inside the fixed stack."""
import copy,hashlib,json,sys
from pathlib import Path
import xml.etree.ElementTree as ET
P=Path(__file__).resolve().parents[1]
def main(src):
    rel='vtr_flow/arch/timing/fixed_size/fixed_k6_frac_N8_22nm.xml'
    path=src/rel;native=ET.parse(path).getroot()
    root=ET.parse(P.parent/'phase11/architectures/frac.xml').getroot()
    for scope,tag in [('tiles','tile'),('complexblocklist','pb_type')]:
        old=root.find(f"{scope}/{tag}[@name='clb']");new=copy.deepcopy(native.find(f"{scope}/{tag}[@name='clb']"))
        root.find(scope).remove(old);root.find(scope).append(new)
    loc=root.find("tiles/tile[@name='clb']/sub_tile/pinlocations")
    for e in loc:e.set('layer_offset','1')
    arch=P/'architectures/n8.xml';ET.ElementTree(root).write(arch)
    h=lambda raw:hashlib.sha256(raw).hexdigest()
    xml=P/'experiments/eight.xml';con=ET.parse(P.parent/'phase11/fixtures/ten.xml')
    for part in con.findall('.//partition'):
        for el in list(part):
            n=el.get('name_pattern','')
            if n in ('y8','y9','out:y8','out:y9','out:y7'):part.remove(el)
        if part.get('name')=='near':ET.SubElement(part,'add_atom',name_pattern='out:y7')
    con.write(xml)
    inputs=[f'x{i}' for i in range(6)];atoms=[f'y{i}' for i in range(8)]
    b=P/'benchmarks/eight.blif';b.write_text('.model eight\n.inputs '+' '.join(inputs)+'\n.outputs '+' '.join(atoms)+'\n'+''.join('.names '+' '.join(inputs+[a])+'\n'+f'{i:06b} 1\n' for i,a in enumerate(atoms))+'.end\n')
    spec=dict(upstream=rel,upstream_sha256=h(path.read_bytes()),local_pb=h(ET.tostring(root.find("complexblocklist/pb_type[@name='clb']"))),xml=h(arch.read_bytes()),blif=h(b.read_bytes()),constraints=h(xml.read_bytes()),mask=list(range(8)),seeds=[1,7],controls=['full-direct','sparse-direct','sparse-plus-native-remote-IPIN'])
    (P/'experiments/third-freeze.json').write_text(json.dumps(spec,indent=2)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]))
