"""Late physical binding via packed XML and singleton external SOURCE classes."""
import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from native import DEFAULT
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'oracle'))
from inputs import P, ARCH, design, original, remote, STOCK, FULL
from check import SPEC, verify, config_bits

def serialize(cluster,w,inst):
    bypath={p:(n,r) for n,(p,r) in w['atoms'].items()}
    # Drop optional path stubs; keep a complete dependency cone for each sink.
    exits={n:p for p,n in w['opins'].items()}
    live=set()
    def mark(pin):
        if pin in live:
            return
        live.add(pin)
        if pin in w['arcs']:
            mark(w['arcs'][pin][0])
        elif pin in w['banks'] and w['banks'][pin] in exits:
            mark(exits[w['banks'][pin]])
    for n in inst['sinks']:
        mark(exits[n])
    for p,(n,rot) in bypath.items():
        mark(p+':out[0]')
        for j,r in enumerate(rot):
            if r is not None:
                mark(f'{p}:in[{j}]')
    def fill(parent,t,path,index,leaf=False):
        tag='lut' if leaf else t.get('name')
        name=next((n for p,(n,_) in bypath.items() if p==path or p.startswith(path+'/')),'open')
        if path:
            block=ET.SubElement(parent,'block',name=name,instance=f'{tag}[{index}]')
        else:
            block=cluster
            for ch in list(block):
                block.remove(ch)
        mode=w['modes'].get(path)
        if not leaf:
            if not mode or (path and not any(p.startswith(path+':') or p.startswith(path+'/') for p in live)):
                return
            block.set('mode',mode)
        if leaf:
            ET.SubElement(block,'attributes')
            ET.SubElement(block,'parameters')
        for sec,kind in [('inputs','input'),('outputs','output'),('clocks','clock')]:
            section=ET.SubElement(block,sec)
            for port in t.findall(kind):
                pn=port.get('name')
                entries=[]
                for j in range(int(port.get('num_pins'))):
                    pin=f'{path}:{pn}[{j}]'
                    if pin not in live:
                        tok='open'
                    elif pin in w['arcs']:
                        src,sw=w['arcs'][pin]
                        pp,bit=src.split(':')
                        scope=path if kind=='output' else path.rpartition('/')[0]
                        if pp==scope:
                            pb=pp.split('/')[-1].split('[')[0] or 'clb'
                            if mode=='wire' and kind=='output':
                                pb=path.split('/')[-1]
                        else:
                            pb=pp.split('/')[-1]
                        tok=pb+'.'+bit+'->'+sw
                    elif pin in w['banks']:
                        tok=w['banks'][pin]
                    else:
                        tok=bypath[path][0]
                    entries.append(tok)
                ET.SubElement(section,'port',name=pn).text=' '.join(entries)
                if leaf and kind=='input':
                    ET.SubElement(section,'port_rotation_map',name=pn).text=' '.join('open' if r is None else str(r) for r in bypath[path][1])
        if leaf:
            return
        if t.get('class')=='lut':
            if mode!='wire':
                fill(block,t,path+'/lut[0]',0,True)
        else:
            scope=t.find(f"mode[@name='{mode}']")
            for ch in (scope if scope is not None else t).findall('pb_type'):
                for k in range(int(ch.get('num_pb'))):
                    fill(block,ch,f"{path}/{ch.get('name')}[{k}]",k)
    fill(None,SPEC,'',0)
    result=original(cluster)
    result['init']=config_bits(inst,result)
    return result


def flow(case,variant):
    rows,_,_,_,raw=design(case)
    circuit=case.split('-')[0]
    out=P/'results/integration'/(case+'-'+variant)
    out.mkdir(parents=True)
    full=variant in ('full','full-bound')
    bound=variant.endswith('bound') or variant in ('oracle','pin-aware','fast','slot','lanes','molecules')
    text=(P/'fixtures/full-access.xml' if full else ARCH).read_bytes()
    if bound:
        needle=b'<output name="O" num_pins="20" equivalent="instance"/>'
        assert text.count(needle)==2
        text=text.replace(needle,needle.replace(b'instance',b'none'))
    xml=out/'device.xml'
    xml.write_bytes(text)
    pack=ET.fromstring(raw('net'))
    pack.set('architecture_id','SHA256:'+hashlib.sha256(text).hexdigest())
    legalize_start=time.monotonic()
    solver_witnesses=0
    if variant in ('oracle','pin-aware','fast','slot','lanes','molecules'):
        rec=json.loads(gzip.decompress((P/'results/oracle'/(case+'.json.gz')).read_bytes()))
        lookup={(r['cluster'],r['condition']):r for r in rec}
        for b in pack.findall('block'):
            name=b.get('name')
            if name not in rows:
                continue
            if variant in ('fast','slot','lanes','molecules'):
                from permutation import permute
                from search import Model
                inst=rows[name][1]
                native=original(b)
                native['init']=config_bits(inst,native)
                if all(n not in remote(inst) or int(p[3:-1]) in STOCK for p,n in native['opins'].items()):
                    continue
                proposed=None
                if variant in ('fast','slot'):
                    proposed,_=permute(native,inst)
                if proposed is None and variant in ('slot','lanes'):
                    (out/'decision.json').write_text(json.dumps(dict(case=case,variant=variant,cluster=name,
                        decision='restricted binding fails',seconds=time.monotonic()-legalize_start),indent=2))
                    return
                if proposed is None:
                    proposed_status,proposed,metrics=Model(inst,STOCK,native,variant=='fast',False).solve(1)
                    if proposed is None:
                        (out/'decision.json').write_text(json.dumps(dict(case=case,variant=variant,
                            cluster=name,decision='no heuristic witness',status=proposed_status,measurements=metrics,
                            seconds=time.monotonic()-legalize_start),indent=2))
                        return
                verify(inst,proposed,STOCK)
                verify(inst,serialize(b,proposed,inst),STOCK)
                solver_witnesses+=1
                continue
            condition='C' if variant=='oracle' else 'B-intact'
            r=lookup[name,condition]
            if r['status']!='SAT':
                (out/'decision.json').write_text(json.dumps(dict(case=case,variant=variant,decision='reject fixed placement',
                      cluster=name,condition=condition,status=r['status'],certificate=r.get('certificate')),indent=2))
                return
            while 'reference' in r:
                r=lookup[name,r['reference']]
            if r['condition']!='D':
                inst=rows[name][1]
                w=serialize(b,r['witness'],inst)
                verify(inst,w,STOCK)
                solver_witnesses+=1
    legalize_seconds=time.monotonic()-legalize_start
    data=ET.tostring(pack)
    (out/(circuit+'.net')).write_bytes(data)
    place=re.sub(rb'Netlist_ID: SHA256:[a-f0-9]{64}',b'Netlist_ID: SHA256:'+hashlib.sha256(data).hexdigest().encode(),raw('place'))
    (out/(circuit+'.place')).write_bytes(place)
    blif=P/'benchmarks'/(circuit+'.blif')
    if not blif.exists():
        blif=P/'fixtures'/circuit/(circuit+'.blif')
    cmd=[str(DEFAULT),str(xml),str(blif),'--route','--analysis','--route_chan_width','300','--num_workers','1','--seed',case.split('-s')[-1] if re.search(r'-s\d+$',case) else '1']
    start=time.monotonic()
    with (out/'console.log').open('wb') as f:
        proc=subprocess.run(['timeout','300',*cmd],cwd=out,stdout=f,stderr=subprocess.STDOUT)
    elapsed=time.monotonic()-start
    log=(out/'console.log').read_text(errors='replace')
    stats={}
    for k,pat in [('cpd_ns',r'Final critical path delay \(least slack\): (\S+) ns'),('wirelength',r'Total wirelength: (\d+),'),('overused',r'Total number of overused nodes: (\d+)'),('iterations',r'Successfully routed after (\d+) routing iterations')]:
        m=re.findall(pat,log)
        stats[k]=m[-1] if m else None
    ok='Completed routing consistency check successfully.' in log and proc.returncode==0
    assert not ok or 'VPR succeeded' in log
    receipt=dict(argv=cmd,case=case,variant=variant,exit=proc.returncode,route_success=ok,solver_witnesses=solver_witnesses,
                 seconds=elapsed,serialization_and_legalization_seconds=legalize_seconds,metrics=stats,hashes={})
    if ok:
        from packed_endpoints import parse_pack
        from route_trees import read_trees
        packed=parse_pack(data)
        route=(out/(circuit+'.route')).read_bytes()
        # Ideal constant records carry no RR tree. They are trailing records in these designs.
        route=re.sub(rb'^Net \d+ \([^\n]+\): global net connecting:\n(?:\n|Block [^\n]+\n)*',b'',route,flags=re.M)
        trees=read_trees(route)
        changed=0
        vertical=set()
        for n,trace in trees.items():
            pins={node.ptc-40 for node,_,_ in trace if node.kind=='OPIN' and (node.label or '').startswith('clb.O')}
            if n in packed.outputs:
                changed+=pins!=set(packed.outputs[n])
            prev=None
            for node,_,_ in trace:
                if prev and prev.kind!='SINK' and prev.xyz[2]!=node.xyz[2]:
                    vertical.add((prev.rr,node.rr))
                prev=node
        assert not bound or changed==0
        stats.update(changed_clb_outputs=changed,vertical_edges=len(vertical))
    for p in out.iterdir():
        d=p.read_bytes()
        receipt['hashes'][p.name]=hashlib.sha256(d).hexdigest()
        (out/(p.name+'.gz')).write_bytes(gzip.compress(d,mtime=0))
        p.unlink()
    (out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(case,variant,ok,proc.returncode,stats,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('cases',nargs='+')
    p.add_argument('--variants',nargs='+',default=['stock','stock-bound','full','full-bound','pin-aware','oracle'])
    args=p.parse_args()
    for case in args.cases:
        for variant in args.variants:
            flow(case,variant)
