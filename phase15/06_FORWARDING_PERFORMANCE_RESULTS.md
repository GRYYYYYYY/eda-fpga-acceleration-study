# Runtime and completion at fixed contracts

Eight natural circuits, two seeds and two execution-order repetitions produced 192 full compilations on direct sparse N10 and N8. One VPR worker ran per physical core on a fixed Xeon Gold 6530 host. Each design/seed block used the same core for all policies, reversing order across seeds and repetitions. Cores 12–15 and their SMT siblings were excluded from concurrently launched partition experiments. The environment was shared. Two repetitions permit paired comparisons and have limited power to resolve small effects. [Schedule](experiments/fixed.py) · [Hardware](logs/toolchain.txt)

| Fabric | Policy | Routes per 8 contracts | Median packing s on successes | Median successful VPR wall s | Paired VPR time / full, median [Q1,Q3] | Failed VPR wall s, median |
|---|---|---:|---:|---:|---|---:|
| N10 | Stock | 0 | — | — | — | 3.955 |
| N10 | Permute | 3 | 0.690 | 1.242 | 0.982 [0.973,0.989] | 6.170 |
| N10 | Full shadow | 8 | 1.755 | 2.648 | 1.000 | — |
| N10 | Complete incumbent with full fallback | 8 | 2.300 | 3.175 | 1.199 [0.998,1.735] | — |
| N10 | Selective | 8 | 12.345 | 13.266 | 4.881 [1.134,6.540] | — |
| N10 | Progressive with full fallback | 8 | 3.275 | 4.193 | 1.542 [1.033,2.230] | — |
| N8 | Stock | 0 | — | — | — | 3.537 |
| N8 | Permute | 3 | 0.515 | 0.974 | 0.987 [0.985,0.988] | 4.247 |
| N8 | Full shadow | 8 | 0.785 | 1.532 | 1.000 | — |
| N8 | Complete incumbent with full fallback | 8 | 0.750 | 1.508 | 0.998 [0.986,1.022] | — |
| N8 | Selective | 8 | 1.725 | 2.497 | 1.635 [1.221,2.388] | — |
| N8 | Progressive with full fallback | 8 | 0.955 | 1.714 | 1.104 [1.060,1.187] | — |

Ratios pair the same design, seed and repetition and require both runs to complete. A median over permutation successes covers just three circuits/seeds per fabric. The CSV includes every failed run, peak RSS, search counts, CPU-stage measurements where reported, tree counts, physical usage and native logs. The independent post-route pass is offline and is outside the VPR wall timer. [Full distributions](results/summary.json) · [Design/seed records](results/design-seed.csv)

On N10, complete incumbent reuse skipped 612 shadows and ran 2,170 full attempts over both repetitions. Selective routing found 218,656 initially compatible trees out of 268,866 inspected net entries across proposals. It succeeded at the current sites 11,120 times and deferred 914 times. Full rebuild attempted only 2,630 shadows. The successful selective trial leaves the producer at its current site, so later molecules can trigger another intervention at the same growing cluster. The matched stream isolates same-proposal costs; the free-running measurements include these downstream consequences. A tree initially kept can subsequently be ripped up by the native router.

The last-molecule control preserved packed netlist hashes in all 32 paired runs, bypassing 444 final N10 routing calls and 120 N8 calls over both repetitions. Median full-flow ratios were 0.986 on N10 and 0.988 on N8. This small difference in an auxiliary timing run, partly overlapping its clean replay on the same host, does not establish a production speedup. The primary comparison favors retaining full shadow as the default. Full rebuilding is a robust fallback; successful selective-only runs show that every transaction need not rebuild a PB. [Last-route data](logs/last.log)

An independent timing pass validated 153 distinct physical output tuples representing the 358 successful native trials. Median cold-per-output PB/RR verification time after shared graph setup was 0.730 s. Loading the shared graph took 1.720 s for small N10, 1.262 s for N8 and 4.849 s for large N10. The per-run table names the first measured physical tuple for repeated outcomes. Four time-limited free-die runs left a partial final proposal record in the buffered text stream. Their raw bytes and timeout codes are retained. Candidate metrics use complete records, and the truncated tails are counted explicitly. [Verification costs](results/validation-cost.csv)
