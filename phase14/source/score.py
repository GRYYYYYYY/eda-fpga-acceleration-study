"""Generate decision tables using complete design-seed denominators and paired QoR."""
from common import *
import statistics as st,csv
from collections import Counter
def quart(x):
    x=sorted(i for i in x if i is not None)
    if not x:return '—'
    q=st.quantiles(x,n=4,method='inclusive') if len(x)>1 else x*3
    return f'{st.median(x):.3g} [{q[0]:.3g}, {q[2]:.3g}]'
def main():
    data=json.loads(read(OUT/'results/trials.json.gz'))
    index={(r['graph'],r['arm'],r['c'],r['seed']):r for r in data}
    sel=json.loads((OUT/'experiments/selected.json').read_bytes())|json.loads((OUT/'experiments/ml-selected.json').read_bytes())
    def panel(g,a,cs):
        return [index[g,a,c,s] for c in cs for s in (1,7)]
    def total(rs):return sum(bool(r['route']) for r in rs)
    def q(rs,k):return quart(r.get(k) for r in rs)
    def table(head,rows):return '\n'.join(['| '+' | '.join(map(str,head))+' |','|'+'---|'*len(head)]+['| '+' | '.join(map(str,row))+' |' for row in rows])+'\n'
    n10='frac-sparse';cs=DEV+HIST+HOLD
    arms={'Stock free':'stock-free',**{k:f'{k}-{b}' for k,b in sel.items()},**{k+' + native forwarding':'forwarded-'+k for k in ('tc','margin','ml-tc','ml-combined')}}
    panels={m:panel(n10,a,cs) for m,a in arms.items()}
    def write(name,head,rows):
        (OUT/'results'/(name+'.md')).write_text(table(head,rows))
    write('policy-summary',['Policy','All /22','Holdout /10','Reference + assignment + VPR, s¹','CPD, ns²','Wirelength²','RSS, MiB¹'],[[m,total(rs),total(rs[-10:]),quart(r.get('pipeline_s',r.get('wall')) for r in rs),q(rs,'cpd'),q(rs,'wl'),quart(r['rss']/1024 for r in rs if 'rss'in r)] for m,rs in panels.items()])
    write('by-design',['Design','Cohort',*arms],[[c,'holdout' if c in HOLD else 'dev' if c in DEV else 'historical',*[total(rs[2*i:2*i+2]) for rs in panels.values()]] for i,c in enumerate(cs)])
    iso={m:panel(n10,'iso-'+m+'-24',cs) for m in ('comm','owner','tc','combined')}
    for j in range(len(cs)*2):
        assert len({tuple(rs[j].get('reference_atom_load',[])) for rs in iso.values()})==1
    write('atom-balance',['Matched-LUT policy','All /22','Holdout /10','Predicted cut nets','Predicted owner excess'],[[m,total(rs),total(rs[-10:]),quart(r['proxy']['C'] for r in rs if 'proxy'in r),quart(r['proxy']['A'] for r in rs if 'proxy'in r)] for m,rs in iso.items()])
    columns=['graph','arm','c','seed','pack','place','route','reason','cpd','wl','vertical_transitions','remote_clb_outputs','wire_remote','clbs0','clbs1','atoms0','atoms1','pads0','pads1','partition_s','wall','pipeline_s','rss','candidate_exchanges','accepted_exchanges']
    with (OUT/'results/design-seed.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=columns,extrasaction='ignore',lineterminator='\n');w.writeheader();w.writerows(data)
    paired=[]
    for a,b in [('owner','comm'),('combined','tc'),('ml-combined','ml-tc'),('margin','tc'),('forward','tc'),('ml-combined + native forwarding','ml-tc + native forwarding'),('margin + native forwarding','tc + native forwarding')]:
        x=panels[a];y=panels[b];joint=[(u,v) for u,v in zip(x,y) if u['route'] and v['route']]
        dominates=lambda u,v:all(u[k]<=v[k] for k in ('cpd','wl')) and any(u[k]<v[k] for k in ('cpd','wl'))
        paired.append([a,b,sum(u['route'] and not v['route'] for u,v in zip(x,y)),sum(v['route'] and not u['route'] for u,v in zip(x,y)),len(joint),quart(u['cpd']/v['cpd'] for u,v in joint),quart(u['wl']/v['wl'] for u,v in joint),quart(u['pipeline_s']/v['pipeline_s'] for u,v in zip(x,y) if 'pipeline_s'in u and 'pipeline_s'in v),sum(dominates(u,v) for u,v in joint),sum(dominates(v,u) for u,v in joint)])
    write('paired',['A','B','A alone','B alone','Both','CPD A/B','WL A/B','Pipeline A/B¹','A dominates QoR','B dominates QoR'],paired)
    pareto={}
    for i,c in enumerate(cs):
        for j,s in enumerate((1,7)):
            reached={m:rs[2*i+j] for m,rs in panels.items() if rs[2*i+j]['route']}
            pareto[f'{c}-{s}']=[m for m,r in reached.items() if not any(all(t[k]<=r[k] for k in ('cpd','wl')) and any(t[k]<r[k] for k in ('cpd','wl')) for t in reached.values())]
    dump(OUT/'results/pareto.json',pareto)
    policies=['stock','permute','forward','bounded-forward','exact-forward','hybrid-forward']
    hist=['C880','apex4','misex3','C6288'];pr={m:panel(n10,'online-'+m,hist) for m in policies};rows=[]
    for m,rs in pr.items():
        pp=[r['proposals'] for r in rs if 'proposals'in r];ns=lambda k:quart(p['ns'][k]/1e9 for p in pp)
        rows.append([m,total(rs),quart(r['stage_s']['Packing'] for r in rs),q(rs,'wall'),sum(r.get('wire_remote',0) for r in rs),sum(p['n'] for p in pp) if pp else '—',sum(p['accept'] for p in pp) if pp else '—',sum(p['search_nodes'] for p in pp) if pp else '—',ns('search_ns'),ns('route_ns'),ns('rollback_ns')])
    write('packing',['Fixed contracts','Complete /8','Pack s','Full flow s','Remote wire outputs¹','Proposals','Accepted','Search nodes','Search s','Shadow routing s','Rollback s'],rows)
    rows=[]
    for m in ('comm','tc','owner','margin','guard'):
        arm=f'{m}-{sel.get(m,24)}';rows.append([m,*[total(panel(g,arm,N8)) for g in ['n8-sparse','n8-full','n8-remote']],*[total(panel('n8-sparse','matched-'+pol+'-'+m,N8)) for pol in ('n8-permute','forward')]])
    write('n8',['Assignment','Sparse stock¹ /8','Full stock¹ /8','Remote stock¹ /8','Sparse permutation /8','Sparse forwarding /8'],rows)
    write('balances',['Policy','Predicted cut nets','Owner excess','Compact deficit','Timing proxy, ps incidences','Absolute LUT-count imbalance²','Published remote outputs²','Wire-forwarded remote outputs²','Vertical transitions³'],[[m,*[quart(r['proxy'][k] for r in rs if 'proxy'in r) for k in 'CAFT'],quart(abs(r.get('atoms0',0)-r.get('atoms1',0)) for r in rs if 'membership_hash'in r),q(rs,'remote_clb_outputs'),quart(r.get('wire_remote',0) for r in rs if 'membership_hash'in r),q(rs,'vertical_transitions')] for m,rs in panels.items()])
if __name__=='__main__':main()
