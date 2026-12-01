from pathlib import Path
import gzip,json,sys
from oracle import full,digest

def flat(data):
    return {k:tuple(v) for k,v in data['rectangles'].items()}

def apply(state,ops):
    for name,value in ops:
        if value is None: state.pop(name)
        else: state[name]=tuple(value)

def reference(fixture,out):
    data=json.loads(fixture.read_text())
    base=flat(data)
    def check(state):
        return full(state.values(),data['distance'],True)
    before,native=check(base)
    with gzip.open(out,'xt') as f:
        def line(**row):print(json.dumps(row,separators=(',',':')),file=f)
        line(base=sorted(before),native=sorted(native),hash=digest(before))
        for i,(kind,nets,ops) in enumerate(data['transactions']):
            state=flat(data);undo=[[key,state.get(key)] for key,_ in ops][::-1]
            apply(state,ops)
            after,euclid=check(state)
            apply(state,undo)
            restored,nrest=check(state)
            assert state==base and restored==before and nrest==native
            line(index=i,kind=kind,born=sorted(after-before),retired=sorted(before-after),
                 hash=digest(after),native_hash=digest(euclid),native_born=sorted(euclid-native),
                 native_retired=sorted(native-euclid),rollback=digest(restored))
if __name__=='__main__':reference(Path(sys.argv[1]),Path(sys.argv[2]))
