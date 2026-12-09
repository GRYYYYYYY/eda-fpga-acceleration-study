"""Replay one projected-driver update from physical pin coordinates."""
import gzip,json,os,struct
from pathlib import Path
def f32(x):return struct.unpack('f',struct.pack('f',x))[0]
def bbox(points):
    x,y=zip(*points);return (min(x),max(x),min(y),max(y))
def main():
    out=Path(os.environ.get('P15_OUT',Path(__file__).resolve().parents[1]))
    prefix=out/'results/native/alu2-1-frac-sparse-bbox-original'
    def rows(p):return [l.rstrip().split('\t') for l in gzip.open(p/'bbox.tsv.gz','rt')]
    orig=rows(prefix);fixed=rows(prefix.with_name(prefix.name.replace('original','fixed')))
    bad=[r for r in orig if abs(float(r[3])-float(r[4]))>1e-10]
    assert bad and not any(abs(float(r[3])-float(r[4]))>1e-10 for r in fixed)
    r=bad[0];assert r[:3]==['2','46','0'];assert r[5]=='moves 22:6,0,0>8,0,0'
    pins=[tuple(map(int,a.split(':')[1].split(','))) for a in r[6].split()[1:]]
    def projected(src):
        return [bbox([src,*[p[:2] for p in pins[1:] if p[2]==z]]) for z in (0,1)]
    old=projected((6,0));correct=projected((8,0));stale=[correct[0],old[1]]
    factors=(1,1,1,1.0828,1.1536,1.2206,1.2823,1.3385)
    def cost(boxes):
        total=0
        for z,(x0,x1,y0,y1) in enumerate(boxes):
            sinks=sum(p[2]==z for p in pins[1:])
            total=(total+(x1-x0+1)*.01+(y1-y0+1)*.01)*f32(factors[sinks])
        return total
    assert abs(cost(correct)-float(r[4]))<1e-14 and abs(cost(stale)-float(r[3]))<1e-14
    data=dict(move=r[5],net=46,old=old,new=correct,stale=stale,full=cost(correct),incremental=cost(stale),original_checks=len(orig),original_mismatches=len(bad),fixed_checks=len(fixed),fixed_mismatches=0)
    (out/'proofs').mkdir(exist_ok=True);(out/'proofs/bbox.json').write_text(json.dumps(data,indent=2)+'\n');print(data)
if __name__=='__main__':main()

