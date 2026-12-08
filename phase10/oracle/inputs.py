"""Reconstruct atom membership and placed obligations from native data and source BLIF."""
from pathlib import Path
import gzip
import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ET
from functools import lru_cache

P = Path(__file__).resolve().parents[1]
ROOT = P.parent
sys.path.append(str(ROOT / "experiments/binding"))
from packed_endpoints import parse_pack, placement
from route_trees import validate_routes
ARCH = next((P/'benchmarks').glob('3d_limited*.xml'))
STOCK = tuple([*range(6), *range(10,16)])
FULL = tuple(range(20))


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read_blif(path):
    luts = {}
    registers = {}
    consumers = {}
    for raw in path.read_text().replace('\\\n',' ').splitlines():
        words = raw.partition('#')[0].split()
        if not words:
            continue
        if words[0] == '.names':
            key=words[-1]
            assert key not in luts
            luts[key] = dict(inputs=words[1:-1],cover=[])
            for n in words[1:-1]:
                consumers.setdefault(n,set()).add(key)
        elif words[0] == '.latch':
            if len(words) != 6 or words[3] != 're':
                raise ValueError('INCOMPLETE MODEL unsupported latch control')
            _, data, output, edge, clock, initial = words
            registers[output] = dict(d=data, clock=clock, edge=edge, init=initial)
            for signal in (data, clock):
                consumers.setdefault(signal, set()).add(output)
        elif words[0] == '.outputs':
            for n in words[1:]:
                consumers.setdefault(n,set()).add('out:'+n)
        elif words[0] in ('.model','.inputs','.end'):
            continue
        elif words[0].startswith('.'):
            raise ValueError('INCOMPLETE MODEL '+words[0])
        else:
            luts[key]['cover'].append(words)
    return luts,registers,consumers


@lru_cache(None)
def design(case):
    folder = P/'results/reproduction/evidence'/case
    if not folder.exists():
        folder = P/'results/native'/case
    circuit=case.split('-')[0]
    def raw(ext):
        return gzip.decompress((folder/(circuit+'.'+ext+'.gz')).read_bytes())
    blif=P/'benchmarks'/(circuit+'.blif')
    if not blif.exists():
        blif=P/'fixtures'/circuit/(circuit+'.blif')
    arch=P/'fixtures/full-access.xml' if case.endswith('-full') else ARCH
    assert digest(ARCH.read_bytes())=='ee7c87cef9b4047a6fafeac62e8c7d374d3e14f585a6b26b0cd02c5fc8230931'
    net,place=raw('net'),raw('place')
    root=ET.fromstring(net)
    assert root.get('atom_netlist_id')=='SHA256:'+digest(blif.read_bytes())
    assert root.get('architecture_id')=='SHA256:'+digest(arch.read_bytes())
    pack=parse_pack(net)
    loc=placement(place,pack)
    luts,registers,consumers=read_blif(blif)
    global_nets=set(re.findall(rb'^Net \d+ \(([^\n]+)\): global net connecting:',raw('route'),re.M)) if (folder/(circuit+'.route.gz')).exists() else set()
    ideal={n.decode() for n in global_nets}
    clocks={r['clock'] for r in registers.values()}
    assert all(n in clocks or n in luts and not luts[n]['inputs'] for n in ideal),'unqualified global signal'
    owner={n:d[0].cluster for n,d in pack.owners.items()}
    rows={}
    for block in root.findall('block'):
        if not block.get('instance').startswith('clb['):
            continue
        cname=block.get('name')
        atoms=sorted(n for n,c in owner.items() if c==cname)
        for n in atoms:
            assert len(pack.owners[n])==1
            primitive=pack.owners[n][0].primitive
            if not (primitive=='lut' and n in luts or primitive=='ff' and n in registers):
                raise ValueError('INCOMPLETE MODEL unsupported packed primitive '+primitive)
        outs={}
        for n in atoms:
            sinks={owner.get(s,s) for s in consumers.get(n,())} - {cname}
            assert sinks == set(pack.sinks.get(n,()))-{cname}, (cname,n,sinks,pack.sinks.get(n))
            if sinks:
                outs[n]=sorted({loc[s][2] for s in sinks})
        rows[cname]=(block,dict(cluster=cname,xyz=loc[cname][:3],atoms={n:luts[n] for n in atoms if n in luts},
                  sinks=outs,ideal=sorted(ideal.intersection(atoms)),pack=digest(net),place=digest(place),blif=digest(blif.read_bytes())))
        regs={n:registers[n] for n in atoms if n in registers}
        if regs:
            rows[cname][1]['ff']=regs
    return rows,pack,loc,folder,raw


def remote(inst):
    return {n for n,ls in inst['sinks'].items() if n not in inst.get('ideal',[]) and any(z!=inst['xyz'][2] for z in ls)}


def decode_ref(text):
    m=re.fullmatch(r'([\w]+)(?:\[(\d+)\])?\.([\w]+)\[(\d+)\]',text)
    if not m:
        raise ValueError('unknown pin reference '+text)
    return m[1],None if m[2] is None else int(m[2]),m[3],int(m[4])


def original(block,ff=None):
    """Canonical witness retaining every used pin predecessor and atom pin rotation."""
    w=dict(modes={},atoms={},arcs={},banks={},opins={})
    def visit(b,path,parent):
        mode=b.get('mode')
        if mode:
            w['modes'][path]=mode
        if b.get('name')!='open' and path.endswith('/ff[0]'):
            n=b.get('name')
            w.setdefault('ff',{})[n]=[path,ff[n]['edge'],ff[n]['init']]
        if b.get('name')!='open' and path.endswith('/lut[0]'):
            r=b.find('inputs/port_rotation_map')
            bits=r.text.split() if r is not None else ['open']*len(b.find('inputs/port').text.split())
            w['atoms'][b.get('name')]=[path,[None if n=='open' else int(n) for n in bits]]
        for sec in ('inputs','clocks','outputs'):
            for port in b.findall(sec+'/port'):
                for i,tok in enumerate(port.text.split()):
                    if tok=='open':
                        continue
                    pin=f"{path}:{port.get('name')}[{i}]"
                    if '->' not in tok:
                        if path=='':
                            w['banks'][pin]=tok
                        else:
                            assert sec=='outputs' and tok==b.get('name') and path.endswith(('/lut[0]','/ff[0]'))
                        continue
                    ref,sw=tok.split('->')
                    pb,idx,p,j=decode_ref(ref)
                    scope=path if sec=='outputs' else parent
                    if idx is None or (sec=='outputs' and mode=='wire' and ref.split('.')[0]==b.get('instance')):
                        origin=scope
                    else:
                        origin=f'{scope}/{pb}[{idx}]'
                    w['arcs'][pin]=[f'{origin}:{p}[{j}]',sw]
        for ch in b.findall('block'):
            visit(ch,path+'/'+ch.get('instance'),path)
    visit(block,'','')
    for dst in w['arcs']:
        if dst.startswith(':O['):
            p=dst
            while p in w['arcs']:
                p=w['arcs'][p][0]
            n=next((k for k,(path,_) in w['atoms'].items() if p==path+':out[0]'),w['banks'].get(p))
            if n is None:
                n=next((k for k,(path,_,_) in w.get('ff',{}).items() if p==path+':Q[0]'),None)
            assert n is not None
            w['opins'][dst]=n
    return w
