import json, random, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'phase3/src'))
from designs import fixture

if __name__=='__main__':
    folder,out=map(Path,sys.argv[1:])
    tmp=out.with_suffix('.base.json')
    fixture(folder,tmp)
    cfg=json.loads(tmp.read_text())
    used={key.removeprefix('added') for kind,_,ops in cfg['transactions'] if kind in ('move','narrow','insert') for key,_ in ops}
    rest=sorted(cfg['rectangles'].keys()-used)
    random.Random(1019).shuffle(rest)
    for key in rest[:320]:
        a,b,c,d=cfg['rectangles'][key]
        if c-a<=d-b:c=a+max(1,(c-a)//2)
        else:d=b+max(1,(d-b)//2)
        cfg['transactions'].append(['extra-narrow',[cfg['objects'][int(key)][0]],[[key,[a,b,c,d]]]])
    with out.open('x') as f:json.dump(cfg,f,separators=(',',':'))
