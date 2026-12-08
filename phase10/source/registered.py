"""Positive and negative controls for a native LUT6 + FF cluster with two live outputs."""
import copy
import gzip
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'oracle'))
from inputs import P,original,STOCK,FULL,parse_pack,placement
from check import config_bits,verify
from pin_graph import solve

def main():
    cases=[]
    for access,mask in [('stock',STOCK),('full',FULL)]:
        case='registered-'+access
        folder=P/'results/native'/case
        raw=lambda ext:gzip.decompress((folder/('registered.'+ext+'.gz')).read_bytes())
        source=(P/'fixtures/registered/registered.blif').read_text().splitlines()
        lut=next(j for j,s in enumerate(source) if s.startswith('.names'))
        desc=source[lut].split()
        _,d,q,edge,clk,init=next(s.split() for s in source if s.startswith('.latch'))
        atoms={desc[-1]:dict(inputs=desc[1:-1],cover=[source[lut+1].split()])}
        regs={q:dict(d=d,clock=clk,edge=edge,init=init)}
        pack=parse_pack(raw('net'))
        pos=placement(raw('place'),pack)
        b=next(b for b in ET.fromstring(raw('net')).findall('block') if b.get('instance').startswith('clb'))
        name=b.get('name')
        i=dict(cluster=name,xyz=pos[name][:3],atoms=atoms,ff=regs,
               sinks={n:sorted({pos[s][2] for s in pack.sinks[n] if s!=name}) for n in [d,q]})
        w=original(b,regs);w['init']=config_bits(i,w);verify(i,w,FULL)
        route=raw('route').decode()
        pins={}
        for n in i['sinks']:
            part=re.search(r'^Net \d+ \('+n+r'\)\s*\n(.*?)(?:^Net |\Z)',route,re.S|re.M)[1]
            hits={int(p) for p in re.findall(r'clb\.O\[(\d+)\]',part)}
            assert len(hits)==1
            pins[n]=hits.pop()
        status,sol=solve(i,mask,forced=pins)
        assert status=='SAT',(case,status)
        verify(i,sol,mask)
        try:
            bogus=copy.deepcopy(sol)
            bogus['ff'][q][1]='fe'
            verify(i,bogus,mask)
        except ValueError: pass
        else: raise AssertionError('FF edge corruption accepted')
        cases.append(dict(case=case,instance=i,mask=mask,native=w,routed=pins,witness=sol))
        print(case,i['sinks'],pins,status,flush=True)
    (P/'results/registered.json.gz').write_bytes(gzip.compress(json.dumps(cases).encode(),mtime=0))

if __name__=='__main__':main()
