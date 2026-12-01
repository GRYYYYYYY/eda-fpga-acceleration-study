"""Attribute leaf PCs for each stage. Linux PIE and ELF mappings with aligned PT_LOADs."""
import bisect, collections, functools, json, pathlib, re, subprocess, sys
@functools.lru_cache(None)
def symbols(path):
    data = subprocess.run(['nm','-nC',path],capture_output=True,text=True).stdout
    if not data:
        data = subprocess.run(['nm','-DnC',path],capture_output=True,text=True).stdout
    items = [(int(m[1],16),m[2]) for line in data.splitlines()
             if (m:=re.match(r'^([0-9a-f]+) [tTwWiI] (.+)',line))]
    items.sort()
    return [a for a,_ in items], [s for _,s in items]
def decode(pc):
    segments = []
    for line in pathlib.Path(str(pc)+'.maps').read_text().splitlines():
        fields=line.split(maxsplit=5)
        if len(fields)!=6 or 'x' not in fields[1]: continue
        a,b=map(lambda s:int(s,16),fields[0].split('-'))
        segments.append((a,b,int(fields[2],16),fields[5]))
    counts=collections.Counter()
    for line in pc.read_text().splitlines():
        address=int(line,16)
        label='unknown mapping'
        for a,b,off,path in segments:
            if a<=address<b:
                label=pathlib.Path(path).name
                if label in ('openroad','sta','vpr','yosys-abc') or label.startswith(('libklayout','lib_db.','lib_tl.')):
                    addrs,names=symbols(path)
                    i=bisect.bisect_right(addrs,address-a+off)-1
                    if i>=0: label=names[i]
                break
        counts[label]+=1
    return counts.most_common()
if __name__=='__main__':
    for root in sys.argv[1:]:
        for pc in pathlib.Path(root).glob('*/*.pc'):
            pc.with_suffix('.symbols.json').write_text(json.dumps(decode(pc),indent=2))
