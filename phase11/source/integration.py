"""Compare actual complete routes on frozen placements and verify physical source and sink identity."""
from collections import Counter
import argparse,csv,hashlib,json,re,sys,tempfile,time,xml.etree.ElementTree as ET
from pathlib import Path
from native import P,read,save,run
sys.path.insert(0,str(P/'oracle'))
from domain import cases,Fabric,original,config_bits,read_trees
from checker import verify
from serialize import serialize
def joined(tag,c,seed,out,irows,arm,f):
    receipt=json.loads((out/'receipt.json').read_text())
    if not receipt['routed']:return {}
    raw=read(out/(c+'.route.gz'))
    raw=re.sub(rb'^Net \d+ \([^\n]+\): global net connecting:\n(?:\n|Block [^\n]+\n)*',b'',raw,flags=re.M)
    trees=read_trees(raw);pins={};cross=Counter()
    for n,tr in trees.items():
        for j,(node,*_) in enumerate(tr):
            if node.label and node.label.startswith('clb.') and node.kind in ('IPIN','OPIN'):
                assert pins.setdefault((node.xyz,node.label[3:]),n)==n
            if j and tr[j-1][0].kind!='SINK' and tr[j-1][0].xyz[2]!=node.xyz[2]:cross[tr[j-1][0].kind+'->'+node.kind]+=1
    counts=Counter()
    for b in ET.fromstring(read(out/(c+'.net.post_routing.gz'))).findall('block'):
        if b.get('name') not in irows:continue
        i=irows[b.get('name')][0];w=original(b,i['ff']);w['init']=config_bits(i,w)
        verify(f.g,i,w,f.mask['direct' if arm in ('sink','sb') else arm])
        for (xyz,pin),n in pins.items():
            if xyz!=tuple(i['xyz']):continue
            p=':'+pin[1:];output=p.startswith(':O')
            counts['outputs' if output else 'inputs']+=1
            if w['opins' if output else 'banks'].get(p)!=n:counts['wrong_outputs' if output else 'wrong_inputs']+=1
    log=read(out/'console.log.gz').decode()
    def stat(regex):return float(re.search(regex,log)[1])
    return dict(**counts,crossing=dict(cross),cpd_ns=stat(r'Final critical path delay \(least slack\): (\S+)'),
            wirelength=stat(r'Total wirelength: (\d+)'),peak_utilization=stat(r'Maximum routing channel utilization:\s*(\S+)'))
def compare(c,seed,arm,methods):
    tag='frac';f=Fabric(tag);spec=ET.parse(P/'architectures/frac.xml').find(".//complexblocklist/pb_type[@name='clb']")
    base=P/'results/native'/f'{tag}-{c}-{seed}-direct'
    rows=cases(tag,c,seed)
    records={r['cluster']:r for r in json.loads(read(P/'results/local'/f'{tag}-{c}-{seed}-{arm if arm in ("spread","profile") else "sparse"}.json.gz'))}
    dest=P/'results/flows';dest.mkdir(exist_ok=True)
    methods=methods if seed==1 else list(reversed(methods))
    for method in methods:
        direct_exact={}
        if method=='partition':
            direct_exact={r['cluster']:r for r in json.loads(read(P/'results/exact-only'/f'{tag}-{c}-{seed}-sparse.json.gz'))}
        receipt=json.loads((base/'receipt.json').read_text())
        start=time.monotonic();repaired=0;rejections=[]
        archmask=arm if method!='full' else 'direct'
        pack=ET.fromstring(read(base/(c+'.net.gz')))
        searched=0.0
        for b in pack.findall('block'):
            name=b.get('name')
            if name not in rows:continue
            i,w,_=rows[name];r=records[name];m=r['metrics']
            reason=None
            if method=='scalar' and not m['scalar']:reason='scalar'
            if method=='filter' and m['hard_reject']:reason='certified cut'
            if method=='exact' and r['status']!='SAT':reason=r['status']
            if method=='bounded':
                if m['hard_reject']:reason='certified cut'
                elif r['method'] not in ('identity','permutation','bounded'):reason='defer'
            if method=='exact':searched+=m['seconds']
            if method=='bounded':
                searched+=m['filter_seconds']+m.get('permutation_seconds',0)+m.get('bounded',{}).get('seconds',0)
            if method=='filter':searched+=m['filter_seconds']
            if method=='partition':
                r=direct_exact[name];searched+=r['seconds']
                if r['status']=='UNSAT':reason='UNSAT'
            if reason:rejections.append([name,reason]);continue
            if method in ('bounded','exact','partition') and r.get('witness'):
                candidate=serialize(b,r['witness'],i,spec);verify(f.g,i,candidate,f.mask[archmask]);repaired+=1
        info=dict(circuit=c,seed=seed,arm=arm,method=method,repaired=repaired,rejections=rejections,
                  offline_recorded_seconds=searched,prepare_seconds=time.monotonic()-start,original_full_flow_seconds=receipt['seconds'])
        if rejections:info['decision']='reject' if any(r[1] in ('scalar','certified cut','UNSAT') for r in rejections) else 'defer'
        else:
            if method=='full':out=base
            else:
                with tempfile.TemporaryDirectory() as d:
                    d=Path(d)
                    data=ET.tostring(pack)
                    save(d/(c+'.net.gz'),data)
                    place=re.sub(rb'Netlist_ID: SHA256:[a-f0-9]{64}',b'Netlist_ID: SHA256:'+hashlib.sha256(data).hexdigest().encode(),read(base/(c+'.place.gz')))
                    save(d/(c+'.place.gz'),place)
                    out=run(tag,c,seed,archmask+'_'+method,packed=d)
            r0=json.loads((out/'receipt.json').read_text())
            info.update(decision='routed' if r0['routed'] else 'route_failed',native_seconds=r0['seconds'],rss_kib=r0['rss_kib'],
                        pins=joined(tag,c,seed,out,rows,archmask,f))
            if info['pins']:assert not info['pins'].get('wrong_outputs') and not info['pins'].get('wrong_inputs'),info
        (dest/f'{c}-{seed}-{arm}-{method}.json').write_text(json.dumps(info,indent=2)+'\n')
        print(c,seed,arm,method,info['decision'],repaired,flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('arm');a.add_argument('circuits',nargs='+');x=a.parse_args()
    for seed in (1,7):
        for c in (x.circuits if seed==1 else x.circuits[::-1]):
            ms=['stock','scalar','filter','bounded','exact','full'] if x.arm=='sparse' else ['stock'] if x.arm in ('sink','sb') else ['stock','exact']
            compare(c,seed,x.arm,ms)
