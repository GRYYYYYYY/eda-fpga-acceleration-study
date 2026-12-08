"""An occupied FF can be the second independent output of a wide BLE."""
from native import P,DEFAULT,ARCH,FULL,run
import xml.etree.ElementTree as ET
folder=P/'fixtures/registered'
folder.mkdir(exist_ok=True)
blif=folder/'registered.blif'
blif.write_text('.model registered\n.inputs a b c d e f clk\n.outputs y q\n.names a b c d e f y\n111111 1\n.latch y q re clk 0\n.end\n')
root=ET.Element('vpr_constraints',tool_name='vpr')
parts=ET.SubElement(root,'partition_list')
for i,names in enumerate([['a','b','c','d','e','f','clk','y','q'],['out:y','out:q']]):
    part=ET.SubElement(parts,'partition',name=f'die{i}')
    for n in names:
        ET.SubElement(part,'add_atom',name_pattern=n)
    ET.SubElement(part,'add_region',x_low='0',y_low='0',x_high='99',y_high='99',layer_low=str(i),layer_high=str(i))
ET.ElementTree(root).write(folder/'constraints.xml')
for tag,arch in [('stock',ARCH),('full',FULL)]:
    run(DEFAULT,'registered-'+tag,blif,1,arch,folder/'constraints.xml')
