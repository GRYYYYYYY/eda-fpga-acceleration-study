import os,pathlib,re,subprocess,sys
d=pathlib.Path(sys.argv[1]).resolve();d.mkdir();src=pathlib.Path(os.environ['OR_SRC'])/'test'
binary=pathlib.Path(os.environ['SHARED'])/'ICLR2026/tools/openroad-install-20260909/bin/sta'
script=pathlib.Path(__file__).with_name('sta_clean.tcl').resolve()
for design in ['gcd','aes']:
    original=src/(design+'_nangate45.v');s=original.read_text()
    m=re.search(r'(?m)^  INV_X1 (\w+) \(',s)
    changed=d/(design+'-edit.v')
    changed.write_text(s[:m.start()]+m[0].replace('INV_X1','INV_X2')+s[m.end():])
    for arm in ['incremental','fresh']:
        out=d/(design+'-'+arm);out.mkdir()
        env=dict(os.environ,CASE=design,ARM=arm,TARGET=m[1],NETLIST=str(original if arm=='incremental' else changed))
        with (out/'log').open('w') as log:
            subprocess.run(['taskset','-c','4',binary,'-no_init','-exit',script],cwd=out,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
    a=(d/(design+'-incremental')/'slacks.txt').read_bytes()
    b=(d/(design+'-fresh')/'slacks.txt').read_bytes()
    if not a or a!=b: raise ValueError(design)
    print(design,m[1],len(a.splitlines()),'match')
