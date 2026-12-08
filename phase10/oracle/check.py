"""Independent certificate verifier. No SAT modules or solver assignment are imported."""
import argparse
from collections import defaultdict
from functools import lru_cache
from itertools import product
import json
import re
import xml.etree.ElementTree as ET
from inputs import ARCH, STOCK, FULL, design, remote


def need(test,message):
    if not test:
        raise ValueError(message)


SPEC=ET.parse(ARCH).find(".//complexblocklist/pb_type[@name='clb']")


def indices(spec,size):
    if spec is None:
        return range(size)
    pair=list(map(int,spec.split(':')))
    need(max(pair)<size,'range outside port')
    return range(min(pair),max(pair)+1)


def graph(modes):
    arcs=defaultdict(list)
    leaves={}
    seen={}
    def add(src,dst,name):
        arcs[dst].append((src,name))
    def expand(typ,path):
        tag=typ.get('name')
        if typ.get('class')=='lut':
            k=int(typ.find('input').get('num_pins'))
            name=modes.get(path)
            if name is None:
                return
            seen[path]=name
            if name=='wire':
                for i in range(k):
                    add(f'{path}:in[{i}]',path+':out[0]','complete:'+tag)
            else:
                need(name==tag,'invalid LUT mode')
                child=path+'/lut[0]'
                leaves[child]=k
                for i in range(k):
                    add(f'{path}:in[{i}]',f'{child}:in[{i}]','direct:'+tag)
                add(child+':out[0]',path+':out[0]','direct:'+tag)
            return
        if typ.get('blif_model') or path not in modes:
            return
        name=modes[path]
        matches=typ.findall(f"mode[@name='{name}']")
        if not matches:
            need(name=='default' and not typ.findall('mode'),'missing native mode')
        scope=matches[0] if matches else typ
        seen[path]=name
        children={c.get('name'):c for c in scope.findall('pb_type')}
        def bits(expr):
            pins=[]
            for term in expr.split():
                match=re.fullmatch(r'(\w+)(?:\[([\d:]+)\])?\.(\w+)(?:\[([\d:]+)\])?',term)
                b,r,p,s=match.groups()
                t=typ if b==tag else children[b]
                port=next(x for x in t if x.tag in ('input','clock','output') and x.get('name')==p)
                instances=[path] if b==tag else [f'{path}/{b}[{i}]' for i in indices(r,int(t.get('num_pb')))]
                pins.extend(f'{sub}:{p}[{bit}]' for sub in instances for bit in indices(s,int(port.get('num_pins'))))
            return pins
        for ic in scope.findall('interconnect/*'):
            inputs,outputs=bits(ic.get('input')),bits(ic.get('output'))
            if ic.tag=='direct':
                need(len(inputs)==len(outputs),'unequal direct widths')
                pairs=zip(inputs,outputs)
            else:
                need(ic.tag in ('mux','complete') and (ic.tag!='mux' or len(outputs)==1),'unsupported switch')
                pairs=product(inputs,outputs)
            for a,b in pairs:
                add(a,b,ic.get('name'))
        for b,c in children.items():
            for i in range(int(c.get('num_pb'))):
                expand(c,f'{path}/{b}[{i}]')
    expand(SPEC,'')
    need(seen==modes,'unreachable block or mode')
    return arcs,leaves


@lru_cache(None)
def init_mask(cover,rotation):
    """Use little-endian physical input index. Respect ON- and OFF-set covers."""
    mask=0
    vals={int(row[-1]) for row in cover}
    need(len(vals)<=1,'mixed-polarity cover')
    polarity=next(iter(vals),1)
    for x in range(1<<len(rotation)):
        logical=['']*sum(i is not None for i in rotation)
        for i,j in enumerate(rotation):
            if j is not None:
                logical[j]=str((x>>i)&1)
        hit=any(all(v=='-' or v==bit for v,bit in zip(row[0] if len(row)>1 else '',logical)) for row in cover)
        mask |= (polarity if hit else 1-polarity)<<x
    return mask


def config_bits(inst,w):
    return {n:hex(init_mask(tuple(map(tuple,inst['atoms'][n]['cover'])),tuple(rot))) for n,(_,rot) in w['atoms'].items()}


def verify(inst,w,mask):
    edges,leaves=graph(w['modes'])
    atoms=w['atoms']
    need(set(atoms)==set(inst['atoms']),'atom set changed')
    need(len({v[0] for v in atoms.values()})==len(atoms),'site collision')
    roots={path+':out[0]':n for n,(path,_) in atoms.items()}
    regs=w.get('ff',{})
    need(regs.keys()==inst.get('ff',{}).keys(),'FF set changed')
    need(len({r[0] for r in regs.values()})==len(regs),'FF site collision')
    drivers=set(atoms)|set(regs)
    for n,(path,edge,init) in regs.items():
        desc=inst['ff'][n]
        need(path.endswith('/ff[0]') and path+':D[0]' in edges and path+':clk[0]' in edges,'invalid FF site')
        need(edge==desc['edge']=='re' and init==desc['init'],'FF transition/init')
        roots[path+':Q[0]']=n
    for dst,src in w['arcs'].items():
        need(tuple(src) in edges.get(dst,()),f'illegal edge {src} -> {dst}')
    for p,n in w['banks'].items():
        need(re.fullmatch(r':I[1-4]\[[0-9]\]|:clk\[0\]',p),'invalid bank pin')
        if n in drivers:
            need(n in w['opins'].values(),'unbound local reentry')
        else:
            need(any(n in a['inputs'] for a in inst['atoms'].values()) or any(n in (r['d'],r['clock']) for r in inst.get('ff',{}).values()),'foreign input')
    def trace(p):
        seen=set()
        while p not in roots:
            need(p not in seen,'cyclic local trace')
            seen.add(p)
            if p in w['banks']:
                n=w['banks'][p]
                if n not in drivers:
                    return n
                p=next(pin for pin,val in w['opins'].items() if val==n)
            else:
                need(p in w['arcs'],'floating '+p)
                p=w['arcs'][p][0]
        return roots[p]
    for n,(path,rot) in atoms.items():
        a=inst['atoms'][n]
        need(leaves.get(path)==len(rot),'mode/primitive mismatch')
        need(sorted(i for i in rot if i is not None)==list(range(len(a['inputs']))),'invalid rotation')
        for i,j in enumerate(rot):
            pin=f'{path}:in[{i}]'
            if j is not None:
                need(trace(pin)==a['inputs'][j],'incorrect LUT input')
        # Independent evaluation in logical index order, checking every physical word.
        init=int(w['init'][n],16)
        need(0<=init<1<<(1<<len(rot)),'INIT width')
        for word in range(1<<len(rot)):
            bits=''.join(str((word>>rot.index(j))&1) for j in range(len(a['inputs'])))
            rows=a['cover']
            default=int(bool(rows) and rows[0][-1]=='0')
            val=default
            for row in rows:
                pattern=row[0] if len(row)>1 else ''
                need(len(pattern)==len(bits),'bad cover length')
                if re.fullmatch(pattern.replace('-','.'),bits):
                    val=int(row[-1])
            need((init>>word)&1==val,'truth table mismatch')
    for n,(path,_,_) in regs.items():
        desc=inst['ff'][n]
        need(trace(path+':D[0]')==desc['d'] and trace(path+':clk[0]')==desc['clock'],'FF data/clock binding')
    need(len(set(w['opins'].values()))==len(w['opins']),'multiple exits per logical net')
    need(set(w['opins'])=={p for p in w['arcs'] if p.startswith(':O[')},'OPIN inventory')
    need(set(inst['sinks'])<=set(w['opins'].values()),'missing external output')
    far=remote(inst)
    for p,n in w['opins'].items():
        need(trace(p)==n and n in drivers,'unrealized output identity')
        need(n not in far or int(p[3:-1]) in mask,'inaccessible output')
    for p in w['arcs']:
        trace(p)
    return True


if __name__=='__main__':
    import gzip
    p=argparse.ArgumentParser()
    p.add_argument('bundle')
    args=p.parse_args()
    data=json.load(gzip.open(args.bundle,'rt'))
    for rec in data:
        if rec.get('witness'):
            inst=design(rec['case'])[0][rec['cluster']][1]
            verify(inst,rec['witness'],rec['mask'])
    print('All serialized witnesses passed.')
