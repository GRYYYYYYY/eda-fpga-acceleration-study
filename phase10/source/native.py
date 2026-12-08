"""Run a fresh native case with frozen options. Use original release paths for Phase 9."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import time
import xml.etree.ElementTree as ET

P = Path(__file__).resolve().parents[1]
BENCH = P / 'benchmarks'
ARCH = next(BENCH.glob('3d_limited_*.xml'))
FULL = P / 'fixtures/full-access.xml'
DEFAULT = P.parents[2] / '.phase9-cache/native-v9.0.0/bin/vpr'


def make_controls():
    text = ARCH.read_text()
    for group, short, wide in [('9:6','5:0','9:0'),('19:16','15:10','19:10')]:
        text = text.replace(' clb.O['+group+']</loc>', '</loc>').replace('>clb.O['+short+']</loc>','>clb.O['+wide+']</loc>')
    FULL.write_text(text)
    for tag, count, remote in [('zero',2,0),('one',2,1),('pair',2,2),('multiple',4,3)]:
        f = P/'fixtures'/tag
        f.mkdir(exist_ok=True)
        names = ['u'+str(i) for i in range(count)]
        pairs = [('a','b'),('a','c'),('d','e'),('d','f')][:count]
        inputs = sorted(set(sum((list(p) for p in pairs),[])))
        (f/(tag+'.blif')).write_text('.model '+tag+'\n.inputs '+' '.join(inputs)+'\n.outputs '+' '.join(names)+'\n'+
            ''.join('.names '+' '.join(pair)+' '+name+'\n11 1\n' for name,pair in zip(names,pairs))+'.end\n')
        doc=ET.Element('vpr_constraints',tool_name='vpr')
        parts=ET.SubElement(doc,'partition_list')
        for layer,atoms in enumerate([inputs+names+['out:'+n for n in names[remote:]],['out:'+n for n in names[:remote]]]):
            if atoms:
                part=ET.SubElement(parts,'partition',name='layer'+str(layer))
                for atom in atoms:
                    ET.SubElement(part,'add_atom',name_pattern=atom)
                ET.SubElement(part,'add_region',x_low='0',x_high='100',y_low='0',y_high='100',layer_low=str(layer),layer_high=str(layer))
        ET.ElementTree(doc).write(f/'constraints.xml')


def run(binary,case,blif,seed,arch=ARCH,constraints=None,extra=(),device='auto'):
    out=P/'results/native'/case
    out.mkdir(parents=True)
    argv=[str(binary.resolve()),str(arch),str(blif),'--pack','--place','--route','--analysis','--device',device,
          '--timing_analysis','on','--route_chan_width','300','--num_workers','1','--seed',str(seed),'--target_ext_pin_util','clb:1.0,1.0']
    if constraints:
        argv+=['--read_vpr_constraints',str(constraints),'--allow_unrelated_clustering','on']
    argv.extend(extra)
    start=time.monotonic()
    with (out/'console.log').open('wb') as f:
        proc=subprocess.run(['timeout','300',*argv],cwd=out,stdout=f,stderr=subprocess.STDOUT)
    meta=dict(argv=argv,seconds=time.monotonic()-start,exit=proc.returncode,hashes={})
    for f in sorted(out.iterdir()):
        data=f.read_bytes()
        meta['hashes'][f.name]=hashlib.sha256(data).hexdigest()
        (out/(f.name+'.gz')).write_bytes(gzip.compress(data,compresslevel=4,mtime=0))
        f.unlink()
    (out/'manifest.json').write_text(json.dumps(meta,indent=2)+'\n')
    print(case,proc.returncode,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('part',choices=['fixtures','dev','holdout'])
    p.add_argument('--binary',type=Path,default=DEFAULT)
    args=p.parse_args()
    if args.part=='fixtures':
        make_controls()
        for name in ('zero','one','pair','multiple'):
            f=P/'fixtures'/name
            for access,arch in [('stock',ARCH),('full',FULL)]:
                run(args.binary,name+'-'+access,f/(name+'.blif'),1,arch,f/'constraints.xml')
    else:
        for name in (['C6288','apex4'] if args.part=='dev' else ['misex3']):
            for seed in (1,7):
                run(args.binary,f'{name}-s{seed}',BENCH/(name+'.blif'),seed)
