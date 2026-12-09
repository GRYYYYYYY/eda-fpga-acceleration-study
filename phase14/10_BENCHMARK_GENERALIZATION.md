# Workloads, held-out results and capacity limits

The primary panel contains eleven combinational designs and 22 design–seed observations. C499 and alu2 were new development inputs. The historical arithmetic circuit C6288 also participated in tuning. Apex4, misex3 and C3540 are historical transfers. The five new Phase 14 holdouts were frozen before tuning at commit b88693e. None of the independent holdouts was used for tuning either timing comparator.

| New holdout | BLIF functions | Max logical fanout | Multilevel timing + cut /2 | Added owner pressure /2 | Both policies with native forwarding /2 |
|---|---:|---:|---:|---:|---:|
| C5315 | 423 | 47 | 1 | 2 | 2 |
| C7552 | 560 | 273 | 0 | 1 | 2 |
| i10 | 740 | 97 | 0 | 2 | 2 |
| ex5p | 740 | 380 | 0 | 1 | 2 |
| spla | 3,005 | 1,045 | 0 | 0 | 0 |

The cohorts include arithmetic datapaths, multi-output benchmark logic, logic with large fanout and varying density. Median reference LUT occupancy among the four fitting holdouts ranged from 11 to 12 per CLB with maxima of 14–18. Both spla reference packings requested 273 CLBs on a frozen 200-CLB device; contract-dependent trials are recorded as upstream failures. Stock complete flow failed too. The resource budget was preserved. This result bounds generalization to larger inputs. LUT-only benchmarks supply no heterogeneous primitive or commercial-scale validation. The historical synthetic ten fixture is absent from these statistics. [Input and occupancy census](results/cohort.csv) · [All design-level results](results/by-design.md) · [Freeze](experiments/protocol.md)
