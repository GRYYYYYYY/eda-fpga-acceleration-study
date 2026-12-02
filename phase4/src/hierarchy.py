"""Historical transactions, including real master transforms, against independent recursive-layout oracle."""
import gzip,json,sys
from pathlib import Path
from model import Model,mask,shape
from native import g
from cases import cases
from adversary import dataset
from bench import digest

def run(cfg,sequences,f,label):
    # Native cross-layer positive 30-DBU enclosure plus uncovered material. Full fallback on edits.
    g.TECH_ONLY=True;g.NANGATE=False;g.ASAP=False;g.WIDTH=g.SPACE=140
    flat=g.Flat(cfg);allraw=flat.all()
    metal={k:str(v[1]) for k,v in allraw.items() if v[0]=='met1'}
    e=Model(metal,140,'dependency')
    def cross():
        return g.markers([mask(p for l,p in allraw.values() if l==tag) for tag in ('met1','mcon')],cut_only=True)
    def assembled():
        return {(('width140' if m[0]==1 else 'space140'),m[1:5],m[5:9]) for m in e.keys}|cross()
    initial=assembled();assert initial==g.oracle(cfg,[])
    for j,seq in enumerate(sequences):
        logical=g.logical(cfg);hist=[];back=[];prev=initial
        for ops in seq:back.append(g.edit(logical,ops))
        for n,ops in enumerate(seq+back[::-1]):
            changes=flat.updates(ops);ed=[]
            for key,v in changes.items():
                old=allraw.pop(key,None)
                if v:allraw[key]=v
                if (old and old[0]=='met1') or (v and v[0]=='met1'):ed.append((key,str(v[1]) if v and v[0]=='met1' else None))
            st,b,r=e.transaction(ed);hist+=ops
            new=assembled();want=g.oracle(cfg,hist)
            # Cross-layer deltas are obtained by set subtraction across the two native fallback epochs.
            def convert(ms):
                return {(('width140' if m[0]==1 else 'space140'),m[1:5],m[5:9]) for m in ms}
            pred_b=convert(b)|{m for m in new-prev if m[0] not in ('width140','space140')}
            pred_r=convert(r)|{m for m in prev-new if m[0] not in ('width140','space140')}
            ok=new==want and pred_b==want-prev and pred_r==prev-want
            print(json.dumps(dict(case=label,transaction=j,step=n,equal=ok,missing=sorted(want-new)[:8],excess=sorted(new-want)[:8],
                  hash=digest(new),flat_updates=len(changes),cross_full=1,created=len(pred_b),retired=len(pred_r))),file=f,flush=True)
            assert ok
            prev=want
        assert prev==initial

def targets():
    cross=[dict(name='double-shield',routes={k:['met1',v] for k,v in {
      'a':[0,0,600,60],'b':[0,175,600,235],'s1':[-10,90,610,99],'s2':[-10,123,610,132]}.items()},
      masters={},instances={},steps=[[['route','s1','',None]],[['route','s2','',None]]])]
    return cases+cross
if __name__=='__main__':
    name=sys.argv[1]
    with gzip.open(sys.argv[2],'xt') as f:
        if name=='minimal-chain':
            for c in json.loads((Path(__file__).resolve().parents[2]/'phase3/fixtures/minimal-chain.json').read_text()):
                cfg,seq=dataset(c);run(cfg,[seq],f,c['name'])
        elif name=='directed':
            for c in targets():
                cfg,seq=dataset(c);run(cfg,[seq],f,c['name'])
        else:
            cfg=json.loads(Path(name).read_text());run(cfg,[[ops] for kind,ops in cfg['transactions']],f,name)
