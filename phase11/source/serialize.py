"""Physical packed-XML writer adapted from the frozen Phase 10 adapter."""
import xml.etree.ElementTree as ET
from domain import original,config_bits
def serialize(cluster,w,inst,spec):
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
    fill(None,spec,'',0)
    result=original(cluster)
    result['init']=config_bits(inst,result)
    return result

