"""Record native pack/place/route together with the placer free to change die obligations."""
import json,sys
from native import P,run
sys.path.insert(0,str(P/'oracle'))
from domain import Fabric,cases
from integration import joined
from cohort import dev,held
out={}
for seed in (1,7):
    names=dev+held
    for c in (names if seed==1 else names[::-1]):
        for arm in (['sparse','spread'] if seed==1 else ['spread','sparse']):
            folder=run('frac',c,seed,arm+'_fresh')
            r=json.loads((folder/'receipt.json').read_text())
            met={}
            if r['routed']:
                rows=cases('frac',c,seed,folder)
                met=joined('frac',c,seed,folder,rows,arm,Fabric('frac'))
                assert not met.get('wrong_outputs') and not met.get('wrong_inputs')
            out[folder.name]=dict(routed=r['routed'],seconds=r['seconds'],physical=met)
            (P/'results/free-compile.json').write_text(json.dumps(out,indent=2)+'\n')
