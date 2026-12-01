"""Transplant changed signal routes from two actual consecutive TritonRoute passes."""
import hashlib,re,sys,json,os,random
from pathlib import Path
old,new,dest=map(Path,sys.argv[1:4])
dest.mkdir()
a,b=old.read_text(),new.read_text()
pat=r'(?ms)^    - (\S+) [^;]*?;'
def nets(s):
    region=s[s.index('\nNETS '):s.index('\nEND NETS')]
    return {m[1]:m[0] for m in re.finditer(pat,region)}
left,right=nets(a),nets(b)
assert left.keys()==right.keys()
changed=[n for n in sorted(left) if left[n]!=right[n] and '+ USE SIGNAL' in left[n]]
assert changed
if len(sys.argv)>4:
    from rc_local import load_geo
    ga,gb=map(lambda p:load_geo(Path(p)),sys.argv[4:6])
    changed=[n for n in changed if ga[n]!=gb[n]]
(dest/'base.def').write_text(a)
cases={}
indices={0,len(changed)//2,len(changed)-1}
if 'P2_HELDOUT' in os.environ: indices=set(random.Random(89).sample(sorted(set(range(len(changed)))-indices),12))
for j in sorted(indices):
    n=changed[j]
    assert left[n].split('+ ROUTED')[0]==right[n].split('+ ROUTED')[0]
    val=a.replace(left[n],right[n])
    assert [k for k,v in nets(val).items() if v!=left[k]]==[n]
    stem=f'edit{j}'
    (dest/(stem+'.def')).write_text(val)
    cases[stem]=n
(dest/'edits.json').write_text(json.dumps(dict(source_sha256=[hashlib.sha256(s.encode()).hexdigest() for s in [a,b]],changed=changed,cases=cases),indent=2)+'\n')
