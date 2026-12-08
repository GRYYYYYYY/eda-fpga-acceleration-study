"""A saturated registered test; both primitive identity and a sparse owner bound are checked."""
import copy,json,sys
from pathlib import Path
import xml.etree.ElementTree as ET
from native import P,run,read
sys.path.insert(0,str(P/'oracle'))
from domain import Fabric,cases,slot
from checker import verify
from integration import joined
def make():
    fixture=P/'fixtures';blif=(fixture/'ten.blif').read_text().replace('.model ten','.model tenff').replace('x5\n.outputs','x5 clk\n.outputs')
    blif='\n'.join(s.replace('y','q') if s.startswith('.outputs') else s for s in blif.splitlines())
    blif=blif.replace('.end',''.join(f'.latch y{j} q{j} re clk 0\n' for j in range(10))+'.end\n')
    (fixture/'tenff.blif').write_text(blif)
    root=ET.parse(fixture/'ten.xml');parts=root.find('partition_list')
    for part in parts:
        if part.get('name')=='atoms':
            for j in range(10):ET.SubElement(part,'add_atom',name_pattern=f'q{j}')
        if part.get('name')=='inputs':ET.SubElement(part,'add_atom',name_pattern='clk')
        for a in part.findall('add_atom'):a.set('name_pattern',a.get('name_pattern').replace('out:y','out:q'))
    root.write(fixture/'tenff.xml')
def check(seed):
    f=Fabric('frac');rows=cases('frac','tenff',seed)
    assert len(rows)==1
    i,w,b=next(iter(rows.values()))
    verify(f.g,i,w,f.mask['direct'])
    wide=[v for v in f.templates.values() if v['k']==6]
    assert len(wide)==len(f.slots)==len(i['atoms'])==len(i['ff'])
    for n,a in i['atoms'].items():
        assert len(a['inputs'])==6 and len(a['cover'])==1 and '-' not in a['cover'][0][0] and len(a['cover'][0][0])==6
    for v in wide:
        s,m=v['slot'],v['mode']
        regs=[p for p,t in f.g['sites'].items() if t['model']=='.latch' and [s,m] in t['guards']]
        assert len(regs)==1
        forward={regs[0]+':Q[0]'};dinput=regs[0]+':D[0]'
        arcs=[(a,b) for a,b,_,guard,_ in f.g['arcs'] if all(v['guards'].get(path)==mode for path,mode in guard)]
        assert sum(b==dinput for a,b in arcs)==1 and next(a for a,b in arcs if b==dinput).startswith(regs[0].rpartition('/')[0]+'/lut')
        # All LUTs are occupied. Without a vacant wire path, Q reaches just
        # its output mux and root pin. Crossbar sinks cannot drive LUT outputs.
        while True:
            dest={b for a,b in arcs if a in forward}|forward
            if forward==dest:break
            forward=dest
        assert {p for p in forward if p.startswith(':O[')}=={f":O[{v['q']}]"}
    assert len(set(i['far']))>sum(v['q'] in f.mask['sparse'] for v in wide)
    for bit in ('edge','init','clock'):
        v=copy.deepcopy(w);n=next(iter(i['ff']));j=copy.deepcopy(i)
        if bit=='edge':v['ff'][n][1]='fe'
        if bit=='init':v['ff'][n][2]='1'
        if bit=='clock':j['ff'][n]['clock']='wrong'
        try:verify(f.g,j,v,f.mask['direct'])
        except (ValueError,AssertionError,KeyError):pass
        else:raise ValueError('accepted bad FF '+bit)
    return rows,f,dict(instance=i,witness=w,wide=len(wide),remote=i['far'],wide_accessible=sum(v['q'] in f.mask['sparse'] for v in wide))
def main():
    make();out={}
    for seed in (1,7):
        d=run('frac','tenff',seed)
        rows,f,r=check(seed)
        for arm in ('direct','sparse','sink','sb'):
            folder=d if arm=='direct' else run('frac','tenff',seed,arm+'_registered',packed=d)
            met=joined('frac','tenff',seed,folder,rows,arm,f)
            assert bool(met)==(arm!='sparse') and not met.get('wrong_outputs') and not met.get('wrong_inputs')
            r[arm]=met
        out[seed]=r
    (P/'proofs/registered.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
