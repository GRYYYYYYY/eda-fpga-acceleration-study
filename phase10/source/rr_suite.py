"""Export one native RR graph per measured grid/mask and verify all CLB sites."""
from pathlib import Path
import gzip,json,subprocess,tempfile
from native import ARCH,FULL,BENCH,P,DEFAULT
from rr_audit import audit

for circuit,device in [('pair','auto'),('C880','auto'),('C6288','auto'),('apex4','auto'),('alu4','auto'),('C6288','sector_1_1')]:
    for tag,xml in [('stock',ARCH),('full',FULL)]:
        key=f'{circuit}-{device}-{tag}'
        blif=BENCH/(circuit+'.blif')
        if circuit=='pair':
            blif=P/'fixtures/pair/pair.blif'
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp)
            argv=[str(DEFAULT),str(xml),str(blif),'--device',device,'--num_workers','1','--seed','7','--route_chan_width','300',
                  '--target_ext_pin_util','clb:1.0,1.0','--write_rr_graph','rr.xml']
            with (tmp/'run.log').open('wb') as f:
                proc=subprocess.run(['timeout','300',*argv],cwd=tmp,stdout=f,stderr=subprocess.STDOUT)
            (P/'logs'/('rr-'+key+'.log.gz')).write_bytes(gzip.compress((tmp/'run.log').read_bytes(),mtime=0))
            record=audit(tmp/'rr.xml')
            expect=list(range(20)) if tag=='full' else [*range(6),*range(10,16)]
            assert record['clb_direct_cross']=={','.join(map(str,expect)):record['clb_sites']}
            assert set(record['interlayer'])=={'OPIN->CHANY','OPIN->CHANX'}
            record.update(argv=argv,exit=proc.returncode)
            (P/'results'/('rr-'+key+'.json')).write_text(json.dumps(record,indent=2)+'\n')
        print(key,'verified',flush=True)
