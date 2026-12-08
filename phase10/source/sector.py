"""Replicate on the release's 41 x 36 sector layout using the independent multiplier."""
from native import P,BENCH,DEFAULT,run

for seed in (1,7):
    run(DEFAULT,f'C6288-sector-s{seed}',BENCH/'C6288.blif',seed,device='sector_1_1')
