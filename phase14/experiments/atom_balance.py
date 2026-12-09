"""Matched reference LUT and CLB/pad counts per layer on the frozen N10 panel."""
from panel import *
if __name__=='__main__':
    keys=['comm','owner','tc','combined']
    batch([(c,s,'frac-sparse','iso-'+m,24) for s in (1,7) for c in DEV+HIST+HOLD for m in (keys if s==1 else keys[::-1])])
