"""Carry the fixed multiplier membership and die obligations to another released layout."""
from native import P,DEFAULT,BENCH,ARCH
from pathlib import Path
import json,gzip,time,hashlib
import sys,subprocess
import xml.etree.ElementTree as ET
sys.path.insert(0,str(P/'oracle'))
from inputs import design

for seed in (1,7):
    case=f'C6288-s{seed}'
    rows,pack,loc,folder,raw=design(case)
    out=P/'results/native'/f'C6288-transport-s{seed}'
    out.mkdir()
    (out/'C6288.net').write_bytes(raw('net'))
    root=ET.Element('vpr_constraints',tool_name='vpr')
    parts=ET.SubElement(root,'partition_list')
    for z in (0,1):
        part=ET.SubElement(parts,'partition',name=f'die{z}')
        atoms=[n for n,owners in pack.owners.items() if loc[owners[0].cluster][2]==z]
        atoms.extend(n for n,kind in pack.clusters.items() if kind=='io' and loc[n][2]==z)
        for n in sorted(atoms):
            ET.SubElement(part,'add_atom',name_pattern=n)
        ET.SubElement(part,'add_region',x_low='0',x_high='40',y_low='0',y_high='35',layer_low=str(z),layer_high=str(z))
    ET.ElementTree(root).write(out/'constraints.xml')
    argv=[str(DEFAULT),str(ARCH),str(BENCH/'C6288.blif'),'--place','--route','--analysis','--read_vpr_constraints','constraints.xml',
          '--device','sector_1_1','--route_chan_width','300','--num_workers','1','--seed',str(seed)]
    t=time.monotonic()
    with (out/'console.log').open('wb') as f:
        proc=subprocess.run(['timeout','300',*argv],cwd=out,stdout=f,stderr=subprocess.STDOUT)
    manifest=dict(argv=argv,seconds=time.monotonic()-t,exit=proc.returncode,hashes={})
    for f in out.iterdir():
        d=f.read_bytes()
        manifest['hashes'][f.name]=hashlib.sha256(d).hexdigest()
        (out/(f.name+'.gz')).write_bytes(gzip.compress(d,mtime=0));f.unlink()
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2))
    new=design(out.name)[2]
    assert all(new[n][2]==loc[n][2] for n in loc)
    print(case,proc.returncode,'all layers match',flush=True)
