# Native partition, placement, routing and timing

All 28 arms per policy completed packing and placement on the same sparse graph and width. Thirteen circuits are natural; ten is the historical synthetic control. Four new circuits were held out at the freeze. Each row includes both fixed seeds.

| Policy | All complete / 28 | Natural / 26 | New holdouts / 8 | Median measured pipeline seconds [Q1, Q3] |
|---|---:|---:|---:|---:|
| Free stock | 3 | 2 | 0 | 3.32 [2.93, 4.46] |
| Balanced hash + permutation | 6 | 4 | 2 | 7.60 [5.12, 10.40] |
| Communication-aware + permutation | 19 | 17 | 6 | 4.63 [4.01, 8.76] |
| Ownership-aware + stock | 0 | 0 | 0 | 7.70 [6.07, 9.80] |
| Ownership-aware + permutation | 27 | 25 | 8 | 4.66 [4.00, 8.60] |
| Ownership-aware + placed matching and stock reload | 27 | 25 | 8 | 5.51 [4.64, 10.16] |

Ownership-aware assignment gained eight completions over communication-only assignment with the same packer, including both seeds of C3540, apex4 and misex3. It lost none of the nineteen completed communication-arm runs. C6288 seed 1 needed an additional exact local repair, evaluated after observing the failure. The 19 paired successes had median CPD and wirelength ratios of 1.00. CPD ratios ranged from 0.872 to 1.031, and wirelength ratios from 0.716 to 1.383. These are conditional paired QoR observations. Apex4's newly feasible routes measured 4.902/4.807 ns at seeds 1/7. [All design–seed records and absolute QoR](results/compilations.json)

The timing column sums measured stages as executed, including acquisition of the free reference grouping by a full native run, partition computation and the new complete VPR invocation. The joint row adds matching decision time and the additional route-only invocation; it omits shared Python RR setup, so it is a lower bound on a cold start. Median partition computation was 0.131 seconds for communication and 0.160 seconds for ownership. Native peak memory, utilization, wirelength, runtime and timing reports accompany each native result. Stage wall times were collected on a shared host with parallel jobs. The comparison establishes completion utility; it provides no isolated production throughput claim. Online permutation can change membership and XY, and group-count balance can differ from atom, area or routed congestion balance. [Raw native outputs](results/native) · [Partition history](partitions)

### Per-design distribution

Entries give completed seeds out of two.

| Circuit | Cohort | Free stock | Hash + permutation | Communication + permutation | Ownership + permutation |
|---|---|---:|---:|---:|---:|
| C1908 | new development | 0 | 0 | 2 | 2 |
| C2670 | new development | 0 | 0 | 1 | 2 |
| C3540 | new holdout | 0 | 0 | 0 | 2 |
| dalu | new holdout | 0 | 0 | 2 | 2 |
| i9 | new holdout | 0 | 2 | 2 | 2 |
| apex2 | new holdout | 0 | 0 | 2 | 2 |
| alu4 | historical circuit | 0 | 0 | 2 | 2 |
| C880 | historical circuit | 1 | 0 | 2 | 2 |
| C6288 | historical circuit | 0 | 0 | 0 | 1 |
| C1355 | historical circuit | 0 | 0 | 2 | 2 |
| cm138a | historical circuit | 1 | 2 | 2 | 2 |
| apex4 | historical circuit | 0 | 0 | 0 | 2 |
| misex3 | historical circuit | 0 | 0 | 0 | 2 |
| ten | historical fixture | 1 | 2 | 2 | 2 |

The new-holdout difference came from C3540 at both seeds. Excluding both the ten fixture and C2670 (which contains absorbed output-buffer aliases) leaves 23/24 ownership versus 16/24 communication completions. Independent cold setup measurements for the staged matching implementation gave a median 1.72 s and 471 MiB peak process RSS over five fresh processes. Adding this setup to a single uncached staged run gives an estimated median near 7.23 s. Reload RSS can include graph memory inherited by the subprocess before exec. [Cold-start measurements](results/cold-graph-setup.json) · [Measurement driver](source/setup_cost.py)
