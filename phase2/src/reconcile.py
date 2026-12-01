"""Mirror writable owners' edge replacements to remote SPEF owners by terminal identity."""
import re
from collections import defaultdict,Counter
from decimal import Decimal
from check_rc import parse
def coupled(block):
    if '*CAP\n' not in block:return []
    return [r.split() for r in block.split('*CAP\n',1)[1].split('*RES\n',1)[0].split('*END',1)[0].splitlines() if len(r.split())==4]
def key(row):return tuple(sorted(row[1:3]))
def rewrite(block,obsolete,add):
    pre,body=block.split('*CAP\n',1)
    cap,tail=body.split('*RES\n',1) if '*RES\n' in body else body.split('*END',1)
    split='*RES\n' if '*RES\n' in body else '*END'
    keep=[r.split()[1:] for r in cap.splitlines() if r.strip() and not (len(r.split())==4 and key(r.split()) in obsolete)]
    keep.extend(row[1:] for row in add)
    return pre+'*CAP\n'+''.join(f'{i} '+ ' '.join(row)+'\n' for i,row in enumerate(keep,1))+split+tail
def install(head,base,patch,writable):
    names=dict(re.findall(r'(?m)^(\*\d+) (\S+)\s*$',head))
    terms={}
    for owner,block in base.items():
        for pin in re.findall(r'^\*[IP] (\S+)',block,re.M):terms[pin]=owner
    def owner(node):
        if node in terms:return terms[node]
        prefix,colon,suffix=node.partition(':')
        if colon and suffix.isdigit() and prefix in names:return names[prefix]
        raise ValueError(('terminal',node))
    old=defaultdict(list);new=defaultdict(list)
    for n in writable:
        for src,dst in [(base,old),(patch,new)]:
            for row in coupled(src[n]):
                others={owner(node) for node in row[1:3]}-{n}
                for remote in others-writable:dst[remote].append(row)
    commits={n:patch[n] for n in writable}
    ambiguous=[]
    for remote in old.keys()|new.keys():
        a,b=old[remote],new[remote]
        bag=lambda rows:Counter((key(row),Decimal(row[-1])) for row in rows)
        if bag(a)==bag(b):continue
        if sum(Decimal(r[-1]) for r in a)!=sum(Decimal(r[-1]) for r in b):
            # Native rounding of reported D_NET totals cannot be reconstructed
            # from decimal SPEF when physical capacitance changed. Request fallback.
            ambiguous.append(remote)
        commits[remote]=rewrite(base[remote],{key(row) for row in a},b)
    return head+''.join(commits.get(n,block) for n,block in base.items()),len(commits)-len(writable),ambiguous
