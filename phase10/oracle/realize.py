"""Decide a local instance or return an explicit unresolved status."""
import argparse
import json
from pathlib import Path
from inputs import design, original, STOCK, FULL
from check import config_bits,verify
from cut import evaluate
from replay import refute
from search import Model
from pin_graph import solve as graph_solve


def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--case',help='archived native case identifier')
    g.add_argument('--instance',type=Path,help='JSON instance, or a spotlight certificate with instance field')
    p.add_argument('--cluster')
    p.add_argument('--mask',default='stock',help='stock, full, or comma-separated O indices')
    p.add_argument('--timeout',type=float,default=30)
    p.add_argument('--output',type=Path)
    args=p.parse_args()
    mask={'stock':STOCK,'full':FULL}.get(args.mask)
    if mask is None:
        mask=tuple(sorted({int(s) for s in args.mask.split(',') if s}))
    if any(n not in FULL for n in mask) or args.timeout<=0:
        p.error('invalid pin index or timeout')
    w=None
    try:
        if args.case:
            if not args.cluster:p.error('--case requires --cluster')
            b,i=design(args.case)[0][args.cluster]
            w=original(b,i.get('ff'));w['init']=config_bits(i,w)
        else:
            obj=json.loads(args.instance.read_text())
            i=obj.get('instance',obj)
            w=obj.get('full_witness')
        supported={'cluster','xyz','atoms','ff','sinks','pack','place','blif','ideal'}
        if set(i)-supported or any(r['edge']!='re' for r in i.get('ff',{}).values()):
            raise ValueError('INCOMPLETE MODEL unsupported instance feature')
        result=dict(cluster=i['cluster'],mask=mask)
        paired=all((j in mask)==((j^1) in mask) for j in FULL)
        if w:
            verify(i,w,FULL)
            from inputs import remote
            if any(n in remote(i) and int(p[3:-1]) not in mask for p,n in w['opins'].items()):
                w=None
        cert=evaluate(i,mask) if paired and not w and not i.get('ff') else None
        if cert:
            refute(i,mask)
            result.update(status='UNSAT',proof=cert)
        elif not w:
            if i.get('ff') or not paired:
                status,w=graph_solve(i,mask,args.timeout)
            else:
                status,w,stats=Model(i,mask).solve(args.timeout)
                result['search']=stats
            result['status']='UNKNOWN' if status=='UNSAT-unverified' else status
        if w:
            verify(i,w,mask)
            result.update(status='SAT',witness=w)
    except ValueError as exc:
        if 'INCOMPLETE MODEL' not in str(exc):raise
        result=dict(status='INCOMPLETE MODEL',reason=str(exc))
    text=json.dumps(result,indent=2)+'\n'
    if args.output:args.output.write_text(text)
    else:print(text,end='')

if __name__=='__main__':main()
