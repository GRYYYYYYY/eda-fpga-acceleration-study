"""Compose the published local PBs with a symmetric two-layer test grid."""
import argparse,copy,hashlib,json
from pathlib import Path
import xml.etree.ElementTree as ET
P=Path(__file__).resolve().parents[1]
def digest(b):return hashlib.sha256(b).hexdigest()
def main(src):
    simple=src/'vtr_flow/arch/multi_die/simple_arch/3d_k4_N4_90nm.xml'
    frac=src/'vtr_flow/arch/timing/k6_frac_N10_40nm.xml'
    sources={}
    for tag,path in [('frac',frac),('simple',simple)]:
        root=ET.parse(path).getroot()
        src_pb=root.find("complexblocklist/pb_type[@name='clb']")
        sources[tag]={'release_path':str(path.relative_to(src)),'source':digest(path.read_bytes()),'local_pb':digest(ET.tostring(src_pb))}
        layout=root.find('layout')
        layout.clear()
        grid=ET.SubElement(layout,'fixed_layout',name='stack',width='12',height='12')
        for z in (0,1):
            layer=ET.SubElement(grid,'layer',die=str(z))
            for shape,typ,pri in [('perimeter','io',100),('corners','EMPTY',101),('fill','clb',10)]:
                ET.SubElement(layer,shape,type=typ,priority=str(pri))
        if tag=='frac':
            cross=ET.parse(simple).getroot()
            for sw in cross.findall('switchlist/switch'):
                if sw.get('name').startswith('inter_die'):root.find('switchlist').append(copy.deepcopy(sw))
            root.find('device/connection_block').set('input_inter_die_switch_name','inter_die_ipin_cblock')
            seg=root.find('segmentlist/segment')
            seg.insert(1,ET.Element('mux_inter_die',name='inter_die_seg_driver'))
        for tile in root.findall('tiles/tile/sub_tile'):
            loc=tile.find('pinlocations');loc.clear();loc.set('pattern','custom')
            ports=[tile.get('name')+'.'+e.get('name') for e in tile if e.tag in ('input','clock','output')]
            for side in (('left','right','top','bottom') if tile.get('name')=='io' else ('right','bottom')):
                ET.SubElement(loc,'loc',side=side,layer_offset='1').text=' '.join(ports)
        tree=ET.ElementTree(root)
        tree.write(P/'architectures'/(tag+'.xml'))
        assert digest(ET.tostring(src_pb))==sources[tag]['local_pb']
        sources[tag]['xml']=digest((P/'architectures'/(tag+'.xml')).read_bytes())
    for c in ('alu4','C880','C6288','apex4','misex3','cm138a','C1355'):
        old=P.parent/'phase10/benchmarks'/(c+'.blif')
        path=old if old.exists() else src/'vtr_flow/benchmarks/blif/6'/(c+'.blif')
        (P/'benchmarks'/path.name).write_bytes(path.read_bytes())
    for name,sites,bits,far in [('ten',10,6,9),('four',4,4,3)]:
        inputs=[f'x{i}' for i in range(bits)]
        atoms=[f'y{i}' for i in range(sites)]
        (P/'fixtures'/(name+'.blif')).write_text('.model '+name+'\n.inputs '+' '.join(inputs)+'\n.outputs '+' '.join(atoms)+'\n'+''.join('.names '+' '.join(inputs+[a])+'\n'+format(i,f'0{bits}b')+' 1\n' for i,a in enumerate(atoms))+'.end\n')
        parts=ET.Element('vpr_constraints',tool_name='vpr');lst=ET.SubElement(parts,'partition_list')
        for group,names,z in [('atoms',atoms,0),('inputs',inputs,0),('near',['out:'+a for a in atoms[far:]],0),('far',['out:'+a for a in atoms[:far]],1)]:
            part=ET.SubElement(lst,'partition',name=group)
            for a in names:ET.SubElement(part,'add_atom',name_pattern=a)
            rect=('5','5','5','5') if group=='atoms' else ('0','11','0','11')
            ET.SubElement(part,'add_region',**dict(zip(('x_low','x_high','y_low','y_high'),rect)),layer_low=str(z),layer_high=str(z))
        ET.ElementTree(parts).write(P/'fixtures'/(name+'.xml'))
    (P/'architectures/provenance.json').write_text(json.dumps(sources,indent=2)+'\n')
if __name__=='__main__':
    import sys
    main(Path(sys.argv[1]))
