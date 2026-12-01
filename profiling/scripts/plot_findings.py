"""Two independent measurements. Run with matplotlib 3.9 or later and a new output path."""
import csv
import sys
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

root=Path(__file__).resolve().parents[2]
dest=Path(sys.argv[1])
if dest.exists():
    raise FileExistsError(dest)
with (root/'profiling/supplement01/rc_stages.csv').open() as f:
    times={(r['design'],r['stage']):float(r['median_ms']) for r in csv.DictReader(f)}
with (root/'profiling/supplement01/hierarchy.csv').open() as f:
    changes={(r['case'],r['edit']):int(r['born'])+int(r['retired']) for r in csv.DictReader(f) if r['plane']=='li1'}
fig,axes=plt.subplots(1,2,figsize=(10.4,3.5),constrained_layout=True)
ax=axes[0]
stages=[('order','Wire order','#8ba6bf'),('segments','Segment setup','#e3b675'),
        ('context_compute_commit','Coupling search + callbacks','#287c73'),('other','Other','#d7dce0')]
for i,case in enumerate(('aes','ibex')):
    offset=0
    for k,label,color in stages:
        duration=times[case,k] if k!='other' else times[case,'extract']-offset
        ax.barh(i,duration/1000,left=offset/1000,color=color,label=label if i==0 else None)
        if k=='context_compute_commit':
            ax.text((offset+duration/2)/1000,i,f'{duration/1000:.2f} s',ha='center',va='center',color='white')
        offset+=duration
ax.set_yticks([0,1],['AES','Ibex'])
ax.invert_yaxis()
ax.set_xlabel('Extraction wall time (seconds)')
ax.set_title('OpenRCX full extraction',loc='left',weight='bold')
ax.legend(frameon=False,ncols=2,loc='upper center',bbox_to_anchor=(.48,-.25),fontsize=8)
ax=axes[1]
for i,(case,kind) in enumerate((('aes','instance_move'),('aes','master_deletion'),('ibex','instance_move'),('ibex','master_deletion'))):
    count=changes[case,kind]
    ax.barh(i,count,color='#8ba6bf' if kind=='instance_move' else '#7f5183')
    ax.text(count*1.12,i,f'{count:,}',va='center',fontsize=9)
ax.set_xscale('log')
ax.set_xlim(1,180000)
ax.set_yticks(range(4),['AES instance','AES master','Ibex instance','Ibex master'])
ax.invert_yaxis()
ax.set_xlabel('Created + retired markers (log scale)')
ax.set_title('Single Sky130 li1 edit',loc='left',weight='bold')
for ax in axes:
    ax.spines[['top','right']].set_visible(False)
    ax.grid(axis='x',alpha=.15)
    ax.set_axisbelow(True)
fig.savefig(dest,dpi=175,bbox_inches='tight')
