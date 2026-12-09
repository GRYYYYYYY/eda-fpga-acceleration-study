"""Describe the fixed BLIF population and observed reference occupancy."""
from common import *
from collections import Counter
import csv,statistics
def main():
    path=OUT/'results/cohort.csv'
    with path.open('w') as dst:
        wr=csv.writer(dst,lineterminator='\n');wr.writerow(['circuit','cohort','blif_functions','inputs','outputs','maximum_net_fanout','reference_clbs','median_luts_per_clb','maximum_luts_per_clb'])
        for c in DEV+HIST+HOLD:
            lut,ff,uses=read_blif(bench(c));assert not ff
            raw=bench(c).read_text().replace('\\\n',' ')
            ports={kind:len(re.search(r'^\.'+kind+r'\s+(.+)$',raw,flags=re.M)[1].split()) for kind in ('inputs','outputs')}
            d=folder(c,1,'frac-sparse','reference')
            occ=sorted(len(v['atoms']) for v in physical(d,c)[1].values()) if (d/(c+'.net.gz')).exists() else []
            wr.writerow([c,'new holdout' if c in HOLD else 'new development' if c in DEV[:2] else 'historical',len(lut),ports['inputs'],ports['outputs'],max(map(len,uses.values())),len(occ) or None,statistics.median(occ) if occ else None,max(occ,default=None)])
if __name__=='__main__':main()
