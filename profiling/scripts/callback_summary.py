"""Aggregate sampled inclusive callback durations for three warmed extractions."""
import csv
from pathlib import Path
import re
import statistics
import sys

base = Path(sys.argv[1])
with Path(sys.argv[2]).open('x',newline='') as handle:
    writer=csv.writer(handle)
    writer.writerow(['design','site','calls','observed','estimate_median_ms','estimate_min_ms','estimate_max_ms'])
    for case in ('gcd','aes','ibex'):
        by_site={}
        for repeat in (1,2,3):
            directory=base/f'runs/rcx-{case}-bench-{repeat}'
            assert (directory/'digest').is_file()
            for label,calls,observed,ns in re.findall(r'^RC_CALLBACK (\S+) (\d+) (\d+) (\d+)',(directory/'stdout').read_text(),re.M):
                estimate=int(ns)*int(calls)/int(observed)/1e6
                by_site.setdefault(label,[]).append((int(calls),int(observed),estimate))
        assert len(by_site)==4
        for label,rows in by_site.items():
            assert len(rows)==3 and len({r[:2] for r in rows})==1
            estimates=[r[-1] for r in rows]
            writer.writerow([case,label,*rows[0][:2],*[round(f(estimates),4) for f in (statistics.median,min,max)]])
